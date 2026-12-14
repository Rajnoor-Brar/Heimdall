"""The event stream: what a run says while it runs, and who hears it (rank 1).

doc:events (V72). The executor, the stages and the CLI emit **events** onto
one `Bus`; each is a dict with the stream's version `v`, the point and tool it is about (`""` for the run),
the time `t`, and its kind `k`. `KINDS` is the contract: every kind, with the fields it must carry. What they mean:

    run    a run starts (its points, title, header, constants, folder) or finishes (its verdict)
    point  a point starts, or ends done, stopped, failed (cause, msg, res, repeats) or skipped; a stage's too (`stage`)
    tool   a tool starts                       exit   it ends: code, seconds, error
    phase, progress, xsec, log, summary         a tool's own status (src/Status.hh, or its filters); `heartbeat`
                                                stays in the reader. A tool's kind Heimdall does not know is passed on
    line   a tool's latest output line (at most twice a second per tool)
    note   a line for the point's block        say    a line of the run's
    step   a stage's step started, counted or ended (progress.Reporter), its section named by `of`; an ended
           step with no name ends the stage
    parallelism  a live --jobs: from, to
    hello    a watch socket's greeting         dropped  to one watcher, last: it fell too far behind (V181)
    snapshot to a late watcher: `ended`, one record a point already ended (its ending event, with `started`, the
           `t` its start had, None for a skipped one), by index; `run` when they are one run's

Runtime state stays off disk (the user, 2026-10-03), but for the run registry and a worker's log (V182,
runs.py: the user, 2026-10-23). Who hears the bus:
* the view, always (watch.py);
* the **Hub**, while the process lives: an abstract Unix socket `@heimdall-watch-<pid>` (no file, no path
  limit) on Linux, which `heimdall runs -w` finds in /proc/net/unix; elsewhere (macOS has neither) a socket
  file <tmp>/heimdall-watch/heimdall-watch-<pid>, removed when the process ends. The watcher gets a greeting, the current run's
  own events (`run`, its last 50 `say`s, its `step`s), one `snapshot` of the points already ended (a sweep: one a run),
  each running point's events since it started (its messages once each, SIGNALS at most), a tool's progress, σ
  (`xsec`), line and a step's count as their latest, then every event live. What the hub keeps grows with points,
  not events. A sweep of runs is one process, so
  the stream follows from run to run by itself. Only this user's processes may connect (V181:
  SO_PEERCRED on Linux, the 0700 folder elsewhere); when the run ends, every watcher gets its last
  events before the stream ends;
* the **Journal**, only with `--journal`: the same events in records/…/status.jsonl, the last run's only (the runs
  before it in log/status-<t>.jsonl), for replay (`heimdall runs -w --file`) and tests;
* the **RunLog**, always (V202): the job's own account, its launch's `jobs/<id>/events.jsonl` (design 29; an older
  Run's records/…/run.jsonl, appended run after run): every event but a tool's latest line (`line`), and a tool's
  progress, or a step's count, at most once a minute. `heimdall log RECORD` prints it as the plain view would;
  `heimdall runs -w --file` follows it.

A subscriber is called on the emitting thread and must not block; the Hub queues for each client and
drops a client that stops reading (it gets a `dropped` event, then the end). In a sweep of runs, each run emits through a `RunBus`, which adds
`run` (its configuration's key) to every event, since a pipelined sweep's runs overlap (V75).
"""

from __future__ import annotations

import contextlib
import errno
import json
import os
import queue
import socket
import struct
import sys
import tempfile
import threading
import time
from pathlib import Path

from . import fileio
from .paths import runs_folder

VERSION = 1
#: The event contract: each kind and the fields it must carry beyond the envelope (v, point, tool, t, k). `Bus.emit`
#: checks every emit against it when $HEIMDALL_CHECK_EVENTS is set (the tests set it), but a tool's own message,
#: passed on as data (`foreign`): the status protocol lets a tool's kinds grow.
KINDS: dict[str, frozenset[str]] = {
    "run": frozenset({"state"}), "point": frozenset({"state"}), "tool": frozenset({"state"}),
    "exit": frozenset({"code"}), "phase": frozenset({"phase"}), "progress": frozenset({"done"}),
    "xsec": frozenset(), "log": frozenset({"level", "msg"}), "summary": frozenset(), "heartbeat": frozenset(),
    "line": frozenset({"msg"}), "note": frozenset({"msg"}), "say": frozenset({"msg"}),
    "step": frozenset({"stage", "name", "state"}), "parallelism": frozenset({"from", "to"}),
    "hello": frozenset({"pid"}), "snapshot": frozenset({"ended"}), "dropped": frozenset(),
}
CHECK_VAR = "HEIMDALL_CHECK_EVENTS"
_FOREIGN = threading.local()


@contextlib.contextmanager
def foreign():
    """What is emitted inside is a tool's own message, passed on as data: not checked against KINDS."""
    _FOREIGN.on = True
    try:
        yield
    finally:
        _FOREIGN.on = False


def check(event: dict) -> None:
    """`event` against KINDS: a kind not there, or a field it must carry missing, raises ValueError."""
    kind = event.get("k")
    if kind not in KINDS:
        raise ValueError(f"an event of an unknown kind {kind!r}: events.KINDS has none")
    if missing := sorted(KINDS[kind] - set(event)):
        raise ValueError(f"a {kind!r} event without {', '.join(missing)}")


SIGNALS = 50                    # distinct warnings (and errors) a tool's attempt keeps (V200), and a watcher is sent
PREFIX = "heimdall-watch-"                     # the socket's name: PREFIX + pid
#: Abstract sockets are Linux's; elsewhere the sockets are files in one folder (a short path: 104 bytes on macOS).
ABSTRACT = sys.platform.startswith("linux")
SOCKETS = Path(tempfile.gettempdir()) / "heimdall-watch"


def address(name: str) -> str:
    """Where the watch socket `name` is: an abstract name on Linux, a file elsewhere."""
    return "\0" + name if ABSTRACT else str(SOCKETS / name)


def pid_of(name: str) -> int | None:
    """The pid a watch socket's name carries: heimdall-watch-<pid>, or heimdall-watch-<pid>-<n> (V181)."""
    head = name[len(PREFIX):].split("-", 1)[0] if name.startswith(PREFIX) else ""
    return int(head) if head.isdigit() else None


def namespace(kind: str) -> str:
    """This process's Linux namespace of a kind ("pid", "net"), as /proc names it; "" elsewhere."""
    try:
        return os.readlink(f"/proc/self/ns/{kind}")
    except OSError:
        return ""


class Bus:
    """Stamps events and hands them to every subscriber, in order, under one lock."""

    def __init__(self):
        self._subscribers: list = []
        self._lock = threading.Lock()

    def subscribe(self, subscriber) -> None:
        """`subscriber(event)`, or an object with `event(event)`."""
        with self._lock:
            self._subscribers.append(getattr(subscriber, "event", subscriber))

    def unsubscribe(self, subscriber) -> None:
        with self._lock:
            target = getattr(subscriber, "event", subscriber)
            self._subscribers = [s for s in self._subscribers if s != target]

    def emit(self, point: str, tool: str, message: dict) -> dict:
        event = {"v": VERSION, "point": point, "tool": tool, "t": round(time.time(), 3), **message}
        if os.environ.get(CHECK_VAR) and not getattr(_FOREIGN, "on", False):
            check(event)
        with self._lock:
            for subscriber in self._subscribers:
                subscriber(event)
        return event

    def say(self, text: str) -> None:
        self.emit("", "", {"k": "say", "msg": text})

    def forward(self, event: dict) -> None:
        """An event another process's bus stamped (a phase's child, run_phases), handed on as it is."""
        with self._lock:
            for subscriber in self._subscribers:
                subscriber(event)


class RunBus:
    """One run's voice on a shared bus (V75): every event it emits says which run it is of. `alone`: the run
    runs by itself (a sequential sweep's), so its start is a fresh start for the watch socket too."""

    def __init__(self, bus: Bus, run: str, *, alone: bool = False):
        self.bus, self.run, self.alone = bus, run, alone

    def emit(self, point: str, tool: str, message: dict) -> dict:
        extra = {"alone": True} if self.alone and message.get("k") == "run" else {}
        return self.bus.emit(point, tool, {**message, "run": self.run, **extra})

    def say(self, text: str) -> None:
        self.emit("", "", {"k": "say", "msg": text})

    def subscribe(self, subscriber) -> None:
        self.bus.subscribe(subscriber)

    def unsubscribe(self, subscriber) -> None:
        self.bus.unsubscribe(subscriber)


class Writer:
    """A subscriber that writes off the emitting thread (K4): each event is put on its own queue at once, and a thread
    of its own hands them, in order, to the object it wraps (a Journal, a RunLog, the Recorder), so a slow disk never
    holds the bus's lock, and with it a tool's reader. `close()` drains, joins, then closes what it wraps and returns
    what that returns. An error of the wrapped object is said once on stderr, and the writer goes on."""

    _END = object()

    def __init__(self, wrapped, name: str = ""):
        self.wrapped = wrapped
        self._queue: queue.SimpleQueue = queue.SimpleQueue()
        self._said = False
        self._closed = False
        self._thread = threading.Thread(target=self._drain, name=f"heimdall-writer{'-' + name if name else ''}",
                                        daemon=True)
        self._thread.start()

    def event(self, event: dict) -> None:
        if not self._closed:                        # after close, what it wraps hears nothing more
            self._queue.put_nowait(event)

    def _drain(self) -> None:
        hand = getattr(self.wrapped, "event", self.wrapped)
        while (event := self._queue.get()) is not self._END:
            try:
                hand(event)
            except Exception as error:              # never the run's end: said once
                if not self._said:
                    self._said = True
                    print(f"heimdall: a writer ({type(self.wrapped).__name__}) failed: {type(error).__name__}: {error}; "
                          "it goes on", file=sys.stderr)

    def close(self):
        self._closed = True
        if self._thread.is_alive():
            self._queue.put_nowait(self._END)
            self._thread.join()
        closing = getattr(self.wrapped, "close", None)
        return closing() if closing is not None else None


class Journal:
    """--journal: every event of one run in its status.jsonl, the last run's only (V467): the run before is moved to
    log/status-<when it began>.jsonl beside it first, and log/ keeps `runs - 1` of them (`[run] log.runs`; 0 keeps
    every one). With `run`, only that run's events (a pipelined sweep's runs share one bus, V75)."""

    PREFIX = "status-"

    def __init__(self, path: Path, run: str | None = None, runs: int = 0):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path, self.run = path, run
        try:
            kept_before(path, runs, prefix=self.PREFIX)
        except OSError:
            pass
        self.handle = open(path, "a", encoding="utf-8")

    def event(self, event: dict) -> None:
        if self.run is not None and event.get("run") != self.run:
            return
        self.handle.write(fileio.encode(event) + "\n")
        self.handle.flush()

    def close(self) -> None:
        self.handle.close()


class RunLog:
    """A job's account (V202): its launch's jobs/<id>/events.jsonl (design 29), or a run.jsonl (`rotate`), always written, the last run's only: every event of the
    run (with `run`, that run's alone) but its tools' latest lines, and a tool's progress and running σ (`xsec`) at
    most once every PROGRESS seconds each, the latest held one written before the tool's `exit`; a final σ always. With `rotate`, the run before is moved to log/<when it began>.jsonl beside it first, and log/ keeps `runs - 1`
    of them (`[run] log.runs`; 0 keeps every one). With `compact` (`[run] log.compact`), a run whose points all ended
    done or skipped is rewritten at its `run finished` to three parts: its `run started`, a line a point (its ending
    event, with its index, `started` and `tools`: each exit's tool, code and seconds), its `run finished`. A run with a
    failed or stopped point, or with no end, keeps every event. A write that fails is passed over: the log never
    stops a run."""

    PROGRESS = 60.0

    def __init__(self, path: Path, run: str | None = None, runs: int = 0, compact: bool = False, rotate: bool = True):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path, self.run, self.compact = path, run, compact
        self._began: dict | None = None                 # the run's `run started`
        self._points: dict[str, dict] = {}              # a point's start: its index and time; at its end, its record
        self._exits: dict[str, list[dict]] = {}         # a point's tools' exits, until it ends
        self._clean = True                              # no point failed or stopped
        try:
            if rotate:                                  # a Slurm worker's own file is never moved (round 47 P1)
                kept_before(path, runs)
        except OSError:
            pass
        self.handle = open(path, "a", encoding="utf-8")
        self._last: dict[tuple, float] = {}
        self._held: dict[tuple, dict] = {}              # (point, tool, kind) → its latest progress or σ not written

    def event(self, event: dict) -> None:
        if self.run is not None and event.get("run") != self.run:
            return
        kind = event.get("k")
        if kind == "line":
            return
        if self.compact:
            self._note(event)
        running = kind == "progress" or (kind == "xsec" and not event.get("final"))
        if running or (kind == "step" and event.get("state") == "counted"):
            key, at = (event.get("point", ""), event.get("tool", ""), kind), event.get("t", time.time())
            if at - self._last.get(key, float("-inf")) < self.PROGRESS:
                if running:
                    self._held[key] = event                 # the latest not written, for the tool's exit
                return
            self._last[key] = at
        if kind in ("progress", "xsec"):
            self._held.pop((event.get("point", ""), event.get("tool", ""), kind), None)
        if kind == "exit":                                  # the tool's latest progress and σ, before its exit
            for held in ("progress", "xsec"):
                if (last := self._held.pop((event.get("point", ""), event.get("tool", ""), held), None)) is not None:
                    self._write(last)
        self._write(event)
        if self.compact and kind == "run" and event.get("state") == "finished" and self._clean and self._began:
            self._compacted(event)

    def _write(self, event: dict) -> None:
        try:
            self.handle.write(fileio.encode(event) + "\n")
            self.handle.flush()
        except (OSError, ValueError):
            pass

    def _note(self, event: dict) -> None:
        """What compacting keeps: no more than the compacted file."""
        kind, point, state = event.get("k"), event.get("point", ""), event.get("state")
        if kind == "run" and state == "started":
            self._began, self._points, self._exits, self._clean = event, {}, {}, True
        elif kind == "exit" and point:
            self._exits.setdefault(point, []).append({"tool": event.get("tool", ""), "code": event.get("code"),
                                                      "seconds": event.get("seconds")})
        elif kind == "point" and state == "started":
            self._points[point] = {"index": event.get("index"), "started": event.get("t")}
        elif kind == "point" and state == "requeued":        # back in the run's todo (V484): it starts again later
            self._points.pop(point, None)
            self._exits.pop(point, None)
        elif kind == "point":
            if state not in ("done", "skipped"):
                self._clean = False
            began = self._points.pop(point, {"index": event.get("index"), "started": None})
            self._points[point] = {**event, "index": event.get("index", began["index"]), "started": began["started"],
                                   "tools": self._exits.pop(point, [])}

    def _compacted(self, finished: dict) -> None:
        """The run's file as its start, a line a point by index, its end: written beside it, then put in its place."""
        ended = sorted((r for r in self._points.values() if "k" in r), key=lambda r: r.get("index") or 0)
        try:
            text = "".join(fileio.encode(e) + "\n" for e in (self._began, *ended, finished))
            self.handle.close()
            fileio.write_atomic(self.path, text)
        except (OSError, ValueError):
            pass
        try:
            self.handle = open(self.path, "a", encoding="utf-8")
        except OSError:
            pass

    def close(self) -> None:
        self.handle.close()


def earlier_runs(path: Path) -> Path:
    """Where a run.jsonl's earlier runs are kept: log/ beside it."""
    return path.parent / "log"


def kept_before(path: Path, runs: int, prefix: str = "") -> Path | None:
    """`path` (a run.jsonl, or with `prefix` "status-" a status.jsonl), when it holds a run, moved to
    log/<prefix><t>.jsonl, <t> its first event's time (local, %Y%m%d-%H%M%S; -2, -3, … when taken); then log/'s files
    of that prefix cut to the newest `runs - 1` (`runs` counts the run starting; 0 keeps every one). A file of many
    runs, written before one file was a run's, moves whole. Where it went."""
    if not path.is_file() or path.stat().st_size == 0:
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            began = float(json.loads(handle.readline()).get("t"))
    except (ValueError, TypeError, AttributeError):
        began = path.stat().st_mtime
    folder = earlier_runs(path)
    folder.mkdir(exist_ok=True)
    stem = time.strftime("%Y%m%d-%H%M%S", time.localtime(began))
    target, number = folder / f"{prefix}{stem}.jsonl", 1
    while target.exists():
        number += 1
        target = folder / f"{prefix}{stem}-{number}.jsonl"
    os.replace(path, target)
    if runs > 0:
        for old in kept_runs(path, prefix)[:-(runs - 1) or None]:
            old.unlink(missing_ok=True)
    return target


def kept_runs(path: Path, prefix: str = "") -> list[Path]:
    """A run.jsonl's earlier runs in log/ (with `prefix` "status-", a status.jsonl's), oldest first."""
    folder = earlier_runs(path)

    def when(file: Path) -> tuple:                  # [<prefix>]<date>-<time>[-<n>]: by the time, then the n
        parts = file.stem[len(prefix):].split("-")
        return "-".join(parts[:2]), int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 1
    return sorted(folder.glob(f"{prefix}[0-9]*.jsonl"), key=when) if folder.is_dir() else []


def last_run(path: Path) -> tuple[int, float]:
    """Where an appended events file's last run begins: the byte offset of its last `run started` and when that
    run started; (0, 0.0) when there is none."""
    offset, found = 0, (0, 0.0)
    with open(path, "rb") as handle:
        for line in handle:
            if b'"k": "run"' in line and b'"started"' in line:
                try:
                    event = json.loads(line)
                except ValueError:
                    event = {}
                if event.get("k") == "run" and event.get("state") == "started":
                    found = (offset, float(event.get("t", 0.0)))
            offset += len(line)
    return found


class Hub:
    """The watch socket of this process (V72): a greeting, what the current run has said (`backlog`: one snapshot of
    its ended points), then the live events, to every client of this user that connects. A client that falls 10,000 events behind is
    dropped, and told so (V181). The greeting says who and where: pid, uid, host, its PID namespace and
    its address, the registry it writes (`registry`, V445), and what the CLI adds (config, run, configurations; the registry's id, log, work dir)."""

    #: The run's `say` events a late watcher is sent: the last ones only.
    SAYS = 50

    def __init__(self, greeting: dict, name: str | None = None, *, depth: int = 10000):
        self._depth = depth
        self.tell = None                                # a `say` of the bus it hears (the run's log), set by its owner
        self._run: list[dict] = []                      # the current run's own events: run, its last SAYS says, step
        self._running: dict[tuple, list[dict]] = {}     # (run, point) → a running point's events since it started
        self._ended: dict[tuple, dict] = {}             # (run, point) → an ended point's ending event, with "started"
        self._latest: dict[tuple, dict] = {}            # (run, point, tool, kind) → a tool's latest progress, σ or line
        self._said: dict[tuple, set] = {}               # (run, point) → a running point's messages kept: (tool, level, msg)
        self._clients: list[queue.Queue] = []
        self._dropped: set[int] = set()                 # ids of the clients cut off, still being drained
        self._threads: list[threading.Thread] = []
        self._lock = threading.Lock()
        self._server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        if not ABSTRACT:
            SOCKETS.mkdir(mode=0o700, exist_ok=True)
        self.name = self._bind(name)
        self.greeting = {"k": "hello", "v": VERSION, "pid": os.getpid(), "started": round(time.time(), 3),
                         "uid": os.getuid(), "host": socket.gethostname(), "pidns": namespace("pid"),
                         "address": address(self.name), "registry": str(runs_folder().resolve()), **greeting}
        self._server.listen(8)
        self._closed = False
        threading.Thread(target=self._accept, name="heimdall-watch-hub", daemon=True).start()

    def _bind(self, name: str | None) -> str:
        """Its name: heimdall-watch-<pid>, or with a suffix when another PID namespace's process of the same pid
        holds that one (two containers sharing the network, V181)."""
        names = [name] if name else [f"{PREFIX}{os.getpid()}"] + [f"{PREFIX}{os.getpid()}-{n}" for n in range(1, 10)]
        for candidate in names:
            if not ABSTRACT:
                Path(address(candidate)).unlink(missing_ok=True)    # a dead process's, with this pid
            try:
                self._server.bind(address(candidate))
                return candidate
            except OSError as error:
                if error.errno != errno.EADDRINUSE or candidate == names[-1]:
                    raise
        raise AssertionError("unreachable")

    def event(self, event: dict) -> None:
        with self._lock:
            self._keep(event)
            for client in list(self._clients):
                try:
                    client.put_nowait(event)
                except queue.Full:                    # it stopped reading: cut off, told when drained
                    self._clients.remove(client)
                    self._dropped.add(id(client))

    def _keep(self, event: dict) -> None:
        """What a late watcher will need of `event` (under the lock): one record a point once it ends."""
        kind, run, point = event.get("k"), event.get("run"), event.get("point", "")
        if kind == "run" and event.get("state") == "started" and (not run or event.get("alone")):
            self._run, self._running, self._ended, self._latest = [], {}, {}, {}   # a run alone: all a watcher needs
            self._said = {}
        if kind in ("progress", "xsec", "line") or (kind == "step" and event.get("state") == "counted"):
            self._latest[(run, point, event.get("tool", ""), kind)] = event
        elif kind in ("run", "step", "say") or not point:
            self._run.append(event)
            if kind == "say" and sum(e.get("k") == "say" for e in self._run) > self.SAYS:
                self._run.remove(next(e for e in self._run if e.get("k") == "say"))
        elif kind == "point" and event.get("state") == "started":
            self._running[(run, point)] = [event]
            self._said[(run, point)] = set()
        elif kind == "point" and event.get("state") == "requeued":     # V484: not ended, said to a late watcher
            self._running.pop((run, point), None)
            self._latest = {k: e for k, e in self._latest.items() if k[:2] != (run, point)}
            self._said.pop((run, point), None)
            self._run.append(event)
        elif kind == "point":                           # done, failed, stopped, skipped: one record
            began = self._running.pop((run, point), None)
            self._ended[(run, point)] = {**event, "started": began[0].get("t") if began else None}
            self._latest = {k: e for k, e in self._latest.items() if k[:2] != (run, point)}
            self._said.pop((run, point), None)
        elif kind == "log" and (run, point) in self._running:     # each message once, SIGNALS of them at most
            said, key = self._said.setdefault((run, point), set()), (event.get("tool", ""), event.get("level"), event.get("msg"))
            if key not in said and len(said) < SIGNALS:
                said.add(key)
                self._running[(run, point)].append(event)
        elif (run, point) in self._running:
            self._running[(run, point)].append(event)
        elif (run, point) not in self._ended:           # a point's event before its start (a stage's prepare)
            self._run.append(event)

    def backlog(self) -> list[dict]:
        """What a late watcher is sent before the live events (under the lock): the greeting, the run's own events,
        a snapshot of the ended points a run, each running point's events, and the latest counts."""
        runs: dict = {}
        for (run, _), record in self._ended.items():
            runs.setdefault(run, []).append(record)
        now = round(time.time(), 3)
        snapshots = [{"k": "snapshot", "v": VERSION, "t": now, **({"run": run} if run else {}),
                      "ended": sorted(records, key=lambda r: r.get("index") or 0)} for run, records in runs.items()]
        running = sorted(self._running.values(), key=lambda events: events[0].get("index") or 0)
        return [self.greeting, *self._run, *snapshots, *(e for events in running for e in events), *self._latest.values()]

    def _accept(self) -> None:
        while not self._closed:
            try:
                connection, _ = self._server.accept()
            except OSError:
                return
            if not _ours(connection):                     # another user's process (V181)
                connection.close()
                continue
            with self._lock:
                backlog = self.backlog()
                client: queue.Queue = queue.Queue(maxsize=self._depth)
                self._clients.append(client)
                thread = threading.Thread(target=self._serve, args=(connection, backlog, client), daemon=True)
                self._threads = [t for t in self._threads if t.is_alive()] + [thread]
            thread.start()

    def _serve(self, connection: socket.socket, backlog: list, client: queue.Queue) -> None:
        try:
            with connection:
                for event in backlog:
                    connection.sendall((fileio.encode(event) + "\n").encode())
                while True:
                    try:
                        event = client.get(timeout=0.5)
                    except queue.Empty:
                        if id(client) in self._dropped:   # drained after being cut off: say so, then end
                            connection.sendall((fileio.encode({"k": "dropped", "v": VERSION, "t": round(time.time(), 3)})
                                                + "\n").encode())
                            return
                        continue
                    if event is None:
                        return
                    connection.sendall((fileio.encode(event) + "\n").encode())
        except OSError:                                 # the watcher went away
            pass
        except Exception as error:                      # anything else ends this watcher, never the run: said
            said = f"a watcher's stream ended: {type(error).__name__}: {error}"
            if self.tell is not None:
                self.tell(said)
            else:
                print(f"heimdall: {said}", file=sys.stderr)
        finally:
            with self._lock:
                if client in self._clients:
                    self._clients.remove(client)
                self._dropped.discard(id(client))

    def close(self, linger: float = 2.0) -> None:
        """The process is ending: every client gets the end of the stream, after the events it has not been
        sent yet (at most `linger` seconds for all of them, V181)."""
        self._closed = True
        with self._lock:
            for client in self._clients:
                try:
                    client.put_nowait(None)
                except queue.Full:
                    self._dropped.add(id(client))
            threads = list(self._threads)
        deadline = time.monotonic() + linger
        for thread in threads:
            thread.join(max(0.0, deadline - time.monotonic()))
        try:                                            # shutdown wakes the accept(); close alone does not
            self._server.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self._server.close()
        except OSError:
            pass
        if not ABSTRACT:
            Path(address(self.name)).unlink(missing_ok=True)


def _ours(connection: socket.socket) -> bool:
    """Whether the connecting process is this user's (SO_PEERCRED, Linux); elsewhere the sockets' 0700
    folder keeps others out."""
    if not hasattr(socket, "SO_PEERCRED"):
        return True
    try:
        _, uid, _ = struct.unpack("3i", connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")))
    except OSError:
        return False
    return uid == os.getuid()


def hubs() -> list[str]:
    """The watch sockets on this machine: their names, from /proc/net/unix (Linux) or the sockets' folder."""
    if not ABSTRACT:
        found = []
        for path in sorted(SOCKETS.glob(PREFIX + "*")):
            pid = pid_of(path.name)
            try:
                if pid is not None:
                    os.kill(pid, 0)
            except ProcessLookupError:
                path.unlink(missing_ok=True)                # its process is gone
                continue
            except PermissionError:                         # another user's process
                pass
            found.append(path.name)
        return found
    found = []
    try:
        with open("/proc/net/unix", encoding="utf-8", errors="replace") as table:
            for line in table:
                path = line.split()[-1] if line.split() else ""
                if path.startswith("@" + PREFIX) and path[1:] not in found:
                    found.append(path[1:])
    except OSError:
        pass
    return found


def open_stream(where: str, timeout: float = 2.0) -> socket.socket:
    """A connected watch socket, by its name (heimdall-watch-<pid>) or its address (a greeting's, an entry's: the
    one way to a macOS socket file under another session's $TMPDIR). Blocking once connected."""
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    client.settimeout(timeout)
    try:
        client.connect(where if where.startswith(("\0", "/")) else address(where))
    except OSError:
        client.close()
        raise
    client.settimeout(None)
    return client


class Lines:
    """Newline-delimited JSON, decoded as the bytes come: feed() returns the events complete so far."""

    def __init__(self):
        self._buffer = b""

    def feed(self, data: bytes) -> list[dict]:
        self._buffer += data
        *complete, self._buffer = self._buffer.split(b"\n")
        out = []
        for line in complete:
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
        return out


def connect(name: str, timeout: float = 2.0):
    """A watch socket's events, as they come; the first is its greeting. Ends when the run's process does."""
    with open_stream(name, timeout) as client:
        lines = Lines()
        while True:
            data = client.recv(65536)
            if not data:
                return
            yield from lines.feed(data)


def greeting(name: str, timeout: float = 1.0) -> dict | None:
    """A watch socket's greeting, or None if it does not answer (in `timeout` seconds, the reading too)."""
    try:
        with open_stream(name, timeout) as client:
            client.settimeout(timeout)
            lines, got = Lines(), []
            while not got:
                data = client.recv(65536)
                if not data:
                    return None
                got = lines.feed(data)
            return got[0] if got[0].get("k") == "hello" else None
    except OSError:
        return None
