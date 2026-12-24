"""One job: the overseer (rank 5, round 62 P6a; design 31 · 01 § The overseer, § Leases and fences; 02 § Recovery): one asyncio
process that owns a Run's `work.db` while a launch runs.

- **Start**: `live/overseer.lock` taken (flock, non-blocking); `live/work.db` copied to a node-local working copy and
  checked (`PRAGMA quick_check`: a Failure `overseer.workdb_corrupt`); Recovery's four steps in one transaction; its
  desk (ROUTER) and beats (PULL) bound; `live/endpoint` written with `seq` one past the last overseer's.
- **A turn**: every message waiting is handled in one transaction, then the replies are sent (no reply before its
  change is committed). A `Want` with nothing to hand out is parked, and answered when a task becomes ready or a
  `not_before` passes (no polling); `NoWork` only when nothing is left that a slot could ever take.
- **Commit** in two steps: the fence and state checked, `committing`, `CommitOk`; `Committed` makes it `done`. A shard
  done at its point's quorum readies the merge, spares the queued shards and cancels the running ones
  (`core.execution.quorum`). A task's own failure costs a try (`tries`); a staff requeue does not (`requeues`, R4);
  `Busy` waits `busy_wait`, costing neither. A task failed for good fails its dependants (cause `upstream`).
- Every request is answered from `work.db` as the first time when it is repeated (the same task and fence).
- Leases expire to `suspect`; a suspect task is kept when its foreman re-announces it in `Hello`, a beat names it, or
  its holder sends a `Commit`, `Failed`, `Cancelled` or `Requeue` with its live fence; it is requeued when its foreman
  says `Hello` without it.
- `work.db` is published every `publish_every` when it changed, and at the end.
- **Handover** (a Slurm launch): at SIGUSR1, or `[slurm.overseer] stop_before` its job's end, its own script is submitted
  again and it leaves; the successor starts as a requeued overseer does (`Overseer.hand_over`).

Its records go to `logs/<attempt>/staff/overseer.<seq>.avro`. The end, asks and `.state` are P6c's; the foremen
it hosts (`f00`) are P6b's."""

from __future__ import annotations

import asyncio
import contextlib
import fcntl
import json
import os
import queue
import random
import shutil
import socket
import threading
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import zmq
import zmq.asyncio

from core.execution import asks, measures, order, quorum, wire, workdb
from core.execution import settings as runs_settings
from core.logging import state as statemod
from core.logging.progress import Fraction, Unit, point_progress, run_progress, stage_fraction
from core.logging.rate import Bema, run_eta, summed, task_eta
from core.logging.stream import Stream, overseer_file
from core.primitives import fileio
from core.primitives.errors import HeimdallError
from core.primitives.spec import Outcome, TaskSpec, decode_spec, encode

LIVE, LOGS = "live", "logs"
LOCK, ENDPOINT = "overseer.lock", "endpoint"
STATE, FOREMEN = "overseer.state", "foremen"
ALERTS = 20                                        # the last records ≥ Warning kept in the state (02, [ui] alerts)
OUT = ("failed", "spared", "cancelled")
PLANNING_MS = 100                                  # a turn at least this often while the manifest is planned, or a handover
HANDOVER_RETRY = 15.0                              # a successor's refused `sbatch` tried again after these seconds
HANDOVER_SPARE = 10.0                              # the last seconds of the job, kept for leaving


def rundir(run: str) -> Path:
    """`heimdall-<run uuid>/`, mode 0700 (01 § The wire), in the first of `$XDG_RUNTIME_DIR`, `$TMPDIR` and /tmp that is
    here to write in: a Slurm job's environment names the submitting node's."""
    given = [os.environ.get("XDG_RUNTIME_DIR"), os.environ.get("TMPDIR")]
    base = next((Path(b) for b in given if b and os.path.isdir(b) and os.access(b, os.W_OK | os.X_OK)), Path("/tmp"))
    folder = base / f"heimdall-{run}"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    return folder


def now_ms() -> int:
    return int(time.time() * 1000)


@dataclass
class Parked:
    """A `Want` not yet answered: its socket identity, its sender, when it came."""
    ident: bytes
    sender: str
    since: int


@dataclass
class Handover:
    """The successor's submission: by when it must be in, its `sbatch` in its thread, the job once Slurm took it."""
    until: float                                       # monotonic
    answers: queue.SimpleQueue
    busy: bool = False
    next_at: float = 0.0
    tries: int = 0
    job: str = ""
    said: str = ""                                     # Slurm's words at the last refusal
    not_apart: str = ""                                # why `slurm.apart` kept it off no node
    beside: str = ""                                   # why it is tried without that exclusion


class Overseer:
    """`record`: the Run's records folder; `attempt`: the launch it oversees. `desk`, `beats`: the endpoints it binds
    (`inproc://` beside its own `f00`, `ipc://` in its rundir for process workers). `workdir`: its working copy's
    folder (its rundir by default). `complete(spec)`: whether a task's unit holds its identity on disk (Recovery's
    steps 1 and 2; by default the Run planned from its `configs/`, as a worker plans it). `clock`: epoch ms."""

    def __init__(self, record: Path, attempt: int, *, desk: str, beats: str, context=None, settings: dict | None = None,
                 workdir: Path | None = None, level: int = 2, packaging: str = "normal",
                 complete: Callable | None = None, places: tuple[str, ...] = ("overseer", "foremen", "stage"),
                 clock: Callable[[], int] = now_ms, uid: int | None = None, secure: bool = False,
                 advertise: str = ""):
        self.record, self.attempt = Path(record), attempt
        self.desk_at, self.beats_at = desk, beats
        self.context = context or zmq.asyncio.Context.instance()
        self.settings = {**runs_settings.runs(), **(settings or {})}
        self.order = order.DEFAULT                     # [local] or [slurm] task_order, the launch's (`start`)
        self.workdir, self.level, self.packaging = workdir, level, packaging
        self.complete = complete or self._complete
        self.now = clock                               # epoch ms: the overseer's clock (a test's own)
        self.places = places
        self.fails: list[int] = []                 # when the tries of the last minute failed (`_spread`)
        self.drained: set[str] = set()             # the foremen told to leave by `drain`
        self.parked: list[Parked] = []
        self.idents: dict[str, bytes] = {}            # a worker's or foreman's address → its ROUTER identity
        self.known: set[bytes] = set()                # the connections that said Hello to this overseer
        self.outbox: list[tuple[bytes, wire.Message, str]] = []
        self.stopped = False
        self._lock_fd: int | None = None
        self.uid = os.getuid() if uid is None else uid    # the one owner whose asks are applied
        self.phase, self.verdict = "starting", None
        self.publish_first = False
        self.fell: set[str] = set()                    # the points a shard's try ended in, not done: their spares counted again
        self.stopping: str | None = None               # "stop" or "kill" once asked
        self.paused = False
        self.ended = False
        self.packs_added = False
        self.manifest_written = False          # points.json, once the points are through (this launch)
        self.look_again = False                # a task ended, not done: it may be what the later stages waited for
        self.planning: threading.Thread | None = None   # write_manifest in its thread, from its start until it is said
        self.unwritten = ""                             # why it could not
        self.heard: dict[str, tuple[wire.ForemanBeat, float]] = {}     # a foreman's last beat, at our monotonic
        self.rates: dict[str, Bema] = {}                                # a running task's rate
        self.alerts: deque = deque(maxlen=ALERTS)
        self.asked: list[statemod.AskRow] = []
        self.publish_ms: float | None = None
        self.state_at = 0.0
        self.scheduler = "direct"
        self.errand = None                              # the Run's errand, as write_manifest planned it
        self.submitter = None                          # a Slurm launch's (P7a)
        self.kinds: dict[str, str] = {}               # a foreman's kind: 'foreman' or 'stage'
        self.secure, self.advertise = secure, advertise   # a Slurm launch's TCP binds, CURVE and ZAP (P7b)
        self.gate = None
        self.stop_before = 0                           # Slurm: seconds before its job's end it hands over; 0: never
        self.warned = False                            # SIGUSR1 came
        self.handover: Handover | None = None
        self.successor: str | None = None              # its job, once handed over
        self.on_handover: Callable[[], None] = lambda: None    # f00 told to leave

    # ── start ────────────────────────────────────────────────────────────────────────────────────────────────

    def start(self) -> None:
        live = self.record / LIVE
        self._lock_fd = os.open(live / LOCK, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(self._lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(self._lock_fd)
            self._lock_fd = None
            raise HeimdallError(f"another overseer holds {live / LOCK}", hint="heimdall runs -s <AER>") from None
        discarded = workdb.discard_unpublished(live)                # a killed predecessor may have left VACUUM files
        for partial in live.glob(f"{STATE}.*.tmp"):
            if partial.name[len(STATE) + 1:-4].isdigit():
                partial.unlink(missing_ok=True)         # the lock excludes a predecessor still writing its snapshot
        published = workdb.read_only(live / "work.db")
        self.run = workdb.meta(published)["run"]
        published.close()
        self.workdir = Path(self.workdir) if self.workdir else rundir(self.run)
        self.workdir.mkdir(parents=True, exist_ok=True)
        local = self.workdir / "work.db"
        for leftover in (local, local.with_name("work.db-wal"), local.with_name("work.db-shm")):
            leftover.unlink(missing_ok=True)
        shutil.copyfile(live / "work.db", local)
        self.conn = workdb.open_db(local)
        self.seq = self._next_seq()
        logs = self.record / LOGS / f"{self.attempt:03d}" / "staff"
        logs.mkdir(parents=True, exist_ok=True)
        self.log = _Alerting(Stream(overseer_file(logs, self.seq), staff="overseer", level=self.level,
                                    packaging=self.packaging,
                                    metadata={"run": self.run, "attempt": self.attempt, "host": socket.gethostname(),
                                              "pid": os.getpid(), "seq": self.seq}), self.alerts, self.now)
        for partial in discarded:
            self.log.log(0, "run.leftover_removed", path=str(partial))
        self.began_ms = self.now()
        for key in runs_settings.retired():            # today's [runs] keys, which mean nothing here (A14)
            self.log.log(1, "settings.retired", key=f"[runs] {key}", where=str(runs_settings.paths.machine_file()))
        self.order = workdb.meta(self.conn).get("task_order", order.DEFAULT)
        for notice in json.loads(workdb.meta(self.conn).get("notices", "[]")):   # the initiator's (P0d)
            self.log.log(notice.get("crit", 1), notice["code"], **notice["args"])
        self.state_file = statemod.StateFile(live / STATE)
        check = self.conn.execute("PRAGMA quick_check").fetchone()[0]
        if check != "ok":
            self.log.log(4, "overseer.workdb_corrupt", check=check)
            raise HeimdallError(f"{live / 'work.db'} failed its check: {check}", where=str(live / "work.db"))
        self.sender = wire.Sender(self.run, "overseer")
        self.publisher = workdb.Publisher(self.conn, live)
        self.published_at = time.monotonic()
        found = self.conn.execute("SELECT scheduler FROM launches WHERE launch = ?", (self.attempt,)).fetchone()
        self.scheduler = found[0] if found else "direct"
        if self.scheduler == "slurm":
            self._slurm()
        with workdb.transaction(self.conn):
            self.reconcile()
            self.conn.execute("""INSERT INTO staff(staff, launch, kind, seq, host, pid, state, began)
                                 VALUES ('overseer', ?, 'overseer', ?, ?, ?, 'up', ?)
                                 ON CONFLICT(launch, staff) DO UPDATE SET seq = excluded.seq, host = excluded.host,
                                   pid = excluded.pid, state = 'up', ended = NULL""",
                              (self.attempt, self.seq, socket.gethostname(), os.getpid(), self.now()))
            self.began_ms = self.conn.execute("SELECT began FROM staff WHERE launch = ? AND staff = 'overseer'",
                                              (self.attempt,)).fetchone()[0]     # the attempt's first overseer's
        self.desk = wire.socket(self.context, zmq.ROUTER)
        self.beats = wire.socket(self.context, zmq.PULL)
        if self.secure:                                # CURVE server, only the Run's client key admitted (P7b)
            from core.execution import keys
            self.gate = keys.gate(self.context, self.record, self._refused)
            keys.server(self.desk, self.record)
            keys.server(self.beats, self.record)
        self.desk.bind(self.desk_at)
        self.beats.bind(self.beats_at)
        if self.secure:                                # what live/endpoint names: the advertised address, the port bound
            from core.execution import keys
            address = keys.advertise(self.advertise)
            self.desk_at = _advertised(self.desk.getsockopt_string(zmq.LAST_ENDPOINT), address)
            self.beats_at = _advertised(self.beats.getsockopt_string(zmq.LAST_ENDPOINT), address)
        self.inner = self.desk_at, self.beats_at       # f00's, in this process (01): inproc:// beside the ipc://
        if not self.desk_at.startswith("inproc://"):
            self.inner = f"inproc://overseer-{self.run}.desk", f"inproc://overseer-{self.run}.beats"
            self.desk.bind(self.inner[0])
            self.beats.bind(self.inner[1])
        self._desk = zmq.Socket.shadow(self.desk.underlying)      # a turn's reads and sends, never waiting
        self._beats = zmq.Socket.shadow(self.beats.underlying)
        self.write_endpoint()
        self.phase = "running"
        self.publish(force=True)
        self.write_state()

    def _slurm(self) -> None:
        """A Slurm launch (P7a): f00 takes the run's own tasks alone; foremen and stage foremen are submitted by a
        `Submitter` over `run/slurm.json` and `meta.workers`, a predecessor's jobs adopted from `staff`."""
        from core.execution import slurm, submitter
        merged = json.loads((self.record / "run" / "slurm.json").read_text(encoding="utf-8"))
        self.stop_before = slurm.overseer_stop_before(merged)
        with contextlib.suppress(FileNotFoundError):   # its own line, by who submitted it
            for line in fileio.read_lines(self.record / LOGS / "attempts.jsonl")[0]:
                if line.get("not_apart") and (line.get("overseer") or {}).get("job") == os.environ.get("SLURM_JOB_ID"):
                    self.log.log(2, "overseer.not_apart", why=line["not_apart"])
        asked = json.loads(workdb.meta(self.conn).get("asked_jobs", "null"))      # a predecessor's `foremen` ask
        if asked and asked[0] == self.attempt:
            merged["max_jobs"] = asked[1]
        with workdb.transaction(self.conn):
            # an sbatch its predecessor had not heard back from; and nobody could be heard while there was no overseer
            self.conn.execute("UPDATE staff SET state = 'gone', ended = ?, reason = 'never submitted' WHERE launch = ? "
                              "AND kind IN ('foreman','stage') AND state = 'submitted' AND job IS NULL",
                              (self.now(), self.attempt))
            self.conn.execute("UPDATE staff SET last_heard = ? WHERE launch = ? AND kind IN ('foreman','stage') "
                              "AND state IN ('up','draining')", (self.now(), self.attempt))
        self.submitter = submitter.Submitter(self.record, merged, slurm.workers_at(workdb.meta(self.conn)), run=self.run)
        self.submitter.adopt(self.conn.execute(
            "SELECT staff, kind, size, job FROM staff WHERE launch = ? AND kind IN ('foreman','stage') AND staff != 'f00' "
            "AND state IN ('submitted','up','draining')", (self.attempt,)).fetchall())
        self.submitter.adopt_closed(s for (s,) in self.conn.execute(
            "SELECT DISTINCT size FROM staff WHERE launch = ? AND kind = 'foreman' AND state = 'gone' AND reason LIKE ?",
            (self.attempt, f"retired: {submitter.NO_NODE}%")))
        self.places = ("overseer",)

    def _refused(self, address: str) -> None:
        self.log.log(2, "wire.refused", peer=address or "?")

    def _next_seq(self) -> int:
        row = self.conn.execute("SELECT max(seq) FROM staff WHERE kind = 'overseer'").fetchone()
        return (row[0] or 0) + 1

    def write_endpoint(self) -> None:
        """`live/endpoint` (02): written whole to a tmp and renamed in."""
        widths = workdb.meta(self.conn).get("id_widths", "{}")
        text = "\n".join([
            "format   = 1", f'run      = "{self.run}"', f'host     = "{socket.gethostname()}"', f"pid      = {os.getpid()}",
            f'desk     = "{self.desk_at}"', f'beats    = "{self.beats_at}"',
            f'began    = "{time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}"', f"seq      = {self.seq}",
            "id_widths = { " + ", ".join(f"{k} = {v}" for k, v in json.loads(widths).items()) + " }", ""])
        path = self.record / LIVE / ENDPOINT
        tmp = path.with_name(f"{ENDPOINT}.{os.getpid()}.tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)

    def publish(self, *, force: bool = False) -> None:
        if force or time.monotonic() - self.published_at >= float(self.settings["publish_every"]):
            cost = self.publisher.publish()
            self.publish_ms = cost if cost is not None else self.publish_ms
            self.published_at = time.monotonic()

    # ── Recovery (02) ────────────────────────────────────────────────────────────────────────────────────────

    def _complete(self, spec) -> bool | None:
        """Whether a task's unit holds its identity on disk; None for a task with no `.complete` (an internal one)."""
        if spec.kind != "chain":
            return None
        from core.execution import point
        if spec.stage == "prepare":                    # no unit's: its entry's stamp; one gone since is its units' to fill
            return Path(spec.prepare[0].dir, point.STAMP).exists() or None
        from core.execution.worker import planned_run
        from core.tools import record
        unit = point.unit_of(planned_run(self.record), spec)
        return None if unit is None else record.is_complete(unit)

    def reconcile(self) -> None:
        """02's four steps, inside the caller's transaction."""
        rows = self.conn.execute("SELECT task, name, state, fence, spec FROM tasks ORDER BY task").fetchall()
        argv = self.conn.execute("SELECT argv FROM launches WHERE launch = ?", (self.attempt,)).fetchone()
        rerun = argv is not None and "--rerun" in json.loads(argv[0])
        tried = {t for (t,) in self.conn.execute("SELECT DISTINCT task FROM tries WHERE launch = ?", (self.attempt,))}
        for task, name, state, fence, blob in rows:
            if state in ("spared", "cancelled") or (state == "failed"):
                continue
            if rerun and task not in tried and state != "done":
                continue                       # --rerun enqueued it complete: its old .complete is not this launch's
            complete = self.complete(decode_spec(blob))
            if state == "done" and complete is False:                                    # 1.
                workdb.transition(self.conn, task, "ready", fence, cause=workdb.UNMARKED)
                self.log.log(2, "task.unmarked", task=name)
            elif state != "done" and complete:                                           # 2.
                if state in workdb.HELD:
                    continue                                   # its holder may yet commit: step 3 decides
                workdb.transition(self.conn, task, "done", fence, cause=workdb.FOUND)
                self.log.log(1, "task.found_done", task=name)
        for task, fence in self.conn.execute("SELECT task, fence FROM tasks WHERE state IN "      # 3.
                                             "('leased','running','committing')").fetchall():
            workdb.transition(self.conn, task, "suspect", fence)
        self.conn.execute("""UPDATE points SET shards_done = (SELECT count(*) FROM tasks           -- 4.
                               WHERE tasks.point = points.point AND stage = 'points' AND state = 'done')""")
        for (point,) in self.conn.execute("SELECT point FROM points WHERE state = 'open'").fetchall():
            if self.conn.execute("SELECT count(*) FROM tasks WHERE point = ? AND stage = 'combine'",
                                 (point,)).fetchone()[0]:
                self._quorum(point)
        self.fell.update(p for (p,) in self.conn.execute("SELECT DISTINCT point FROM tasks WHERE spare = 1"))
        self._step_in()
        self._ready_all()

    # ── the loop ─────────────────────────────────────────────────────────────────────────────────────────────

    async def serve(self) -> None:
        """Turns until `stop()`; then the working copy published."""
        poller = zmq.asyncio.Poller()
        poller.register(self.desk, zmq.POLLIN)
        poller.register(self.beats, zmq.POLLIN)
        try:
            while not self.stopped:
                await self._round(poller, self._timeout_ms())
                done = self.finished()
                if self.handover is not None and (done or self.stopping):
                    await self._keep(poller)
                if done:
                    await self.end(poller)
                    return
                self.hand_over()
        finally:
            if not self.ended:
                self.publish(force=True)

    async def _round(self, poller, timeout: int) -> None:
        await poller.poll(timeout=timeout)
        self.turn()
        self.flush()
        self.publish()
        if time.monotonic() - self.state_at >= float(self.settings["state_every"]):
            self.tend()

    def stop(self) -> None:
        self.stopped = True

    def close(self) -> None:
        self.desk.close()
        self.beats.close()
        if self.gate is not None:
            self.gate.stop()
        self.log.close()
        self.conn.close()
        if self._lock_fd is not None:
            if self.ended:                             # live/ keeps work.db alone (02)
                (self.record / LIVE / LOCK).unlink(missing_ok=True)
            fcntl.flock(self._lock_fd, fcntl.LOCK_UN)
            os.close(self._lock_fd)
            self._lock_fd = None

    def _timeout_ms(self) -> int:
        """Until the next thing due: a lease's end, a `not_before`, the next publish; at most `beat_max`."""
        now = self.now()
        due = [now + int(float(self.settings["beat_max"]) * 1000)]
        lease = self.conn.execute("SELECT min(lease_until) FROM tasks WHERE state IN "
                                  "('leased','running','committing')").fetchone()[0]
        if lease is not None:
            due.append(lease)
        if self.parked and (wait := order.next_wait(self.conn, now)) is not None:
            due.append(wait)
        due.append(now + int(max(float(self.settings["publish_every"]) - (time.monotonic() - self.published_at), 0)
                              * 1000))
        due.append(now + int(max(float(self.settings["state_every"]) - (time.monotonic() - self.state_at), 0) * 1000))
        if self.planning is not None or self.handover is not None:
            due.append(now + PLANNING_MS)
        return max(min(due) - now, 0) + 1

    def turn(self) -> None:
        """Every waiting message handled in one transaction, the replies queued; leases checked; parked wants served."""
        with workdb.transaction(self.conn):
            while True:
                try:
                    ident, data = self._desk.recv_multipart(zmq.NOBLOCK)
                except zmq.Again:
                    break
                self._request(ident, wire.decode(data))
            while True:
                try:
                    data = self._beats.recv(zmq.NOBLOCK)
                except zmq.Again:
                    break
                self._beat(wire.decode(data).body)
            self._expire()
            if self.planning is not None and self._planned():
                self.manifest_written = True
                self._ready_all()
            self._serve_parked()
            if self.look_again:
                self.look_again = False
                self._ready_all()
                self._serve_parked()

    def flush(self) -> None:
        """The replies and down messages queued, sent after their turn's commit (a ROUTER's send never waits); the
        working copy published first when a sync was handed out, which sends `live/work.db`."""
        if self.publish_first:
            self.publish_first = False
            self.publish(force=True)
        sent, self.outbox = self.outbox, []
        for ident, body, to in sent:
            self._desk.send_multipart([ident, self.sender.wrap(body, to=to)], zmq.NOBLOCK)

    def _reply(self, ident: bytes, body: wire.Message, to: str) -> None:
        self.outbox.append((ident, body, to))

    def send(self, holder: str, body: wire.Message) -> None:
        """A message down to `holder` (a worker's or foreman's address), through the socket it last spoke on."""
        ident = self.idents.get(holder) or self.idents.get(_foreman_of(holder))
        if ident is not None:
            self.outbox.append((ident, body, holder))

    # ── requests ─────────────────────────────────────────────────────────────────────────────────────────────

    def _request(self, ident: bytes, envelope: wire.Envelope) -> None:
        body, sender = envelope.body, envelope.sender
        if envelope.run != self.run:                  # another Run's staff: never answered (01 § The wire)
            self.log.log(2, "wire.refused", peer=sender, run=envelope.run)
            return
        if ident not in self.known and not isinstance(body, wire.Hello):
            return                                     # sent to a predecessor, resent after its foreman's Hello
        self.idents[sender] = ident
        handler = getattr(self, f"_on_{type(body).__name__}", None)
        if handler is None:
            self.log.log(2, "wire.refused", peer=sender, what=type(body).__name__)
            return
        reply = handler(body, sender, ident)
        if reply is not None:
            self._reply(ident, reply, sender)

    def _task(self, name: str) -> dict | None:
        row = self.conn.execute("""SELECT task, name, state, fence, stage, point, shard, holder, kind, spec
                                   FROM tasks WHERE name = ?""", (name,)).fetchone()
        keys = ("task", "name", "state", "fence", "stage", "point", "shard", "holder", "kind", "spec")
        return dict(zip(keys, row)) if row else None

    def _on_Hello(self, body: wire.Hello, sender: str, ident: bytes):
        widths = json.loads(workdb.meta(self.conn).get("id_widths", "{}"))
        who = body.who if body.who.startswith("f") else self._number(widths)     # a new foreman: the next number
        self.idents[who] = ident
        self.known.add(ident)
        keep, abandon = [], []
        for name, fence in body.running:
            row = self._task(name)
            if row is not None and row["fence"] == fence and row["state"] in workdb.HELD:
                if row["state"] == "suspect":
                    workdb.transition(self.conn, row["task"], "running", fence, cause=workdb.KEPT)
                workdb.renew(self.conn, row["task"], fence, self.now() + self._lease_ms())
                keep.append(name)
            else:
                abandon.append(name)
        lost = 0
        for task, name, fence, holder in self.conn.execute(
                "SELECT task, name, fence, holder FROM tasks WHERE state = 'suspect'").fetchall():
            if _foreman_of(holder) == who and name not in keep:             # its foreman says Hello without it
                self._end_try(task, fence, "requeued", "lost")
                workdb.transition(self.conn, task, "ready", fence)
                lost += 1
        if lost:
            self.log.log(2, "foreman.requeued_tasks", observed_by=who, tasks=lost)
        self.conn.execute("""INSERT INTO staff(staff, launch, kind, host, pid, slots, state, began, last_heard)
                             VALUES (?, ?, 'foreman', ?, ?, ?, 'up', ?, ?)
                             ON CONFLICT(launch, staff) DO UPDATE SET host = excluded.host, pid = excluded.pid,
                               slots = excluded.slots, state = 'up', last_heard = excluded.last_heard""",
                          (who, self.attempt, body.host, body.pid, body.slots, self.now(), self.now()))
        if body.job:
            self.conn.execute("UPDATE staff SET job = ? WHERE launch = ? AND staff = ?", (body.job, self.attempt, who))
        self.log.log(0, "staff.joined", observed_by=who, host=body.host, slots=body.slots)
        settings = {**self.settings, "id_widths": widths, "level": self.level, "packaging": self.packaging,
                    "attempt": self.attempt,       # and what each worker would read from work.db on the shared disk
                    "run_options": json.loads(workdb.meta(self.conn).get("run_options", "{}"))}
        workers = json.loads(workdb.meta(self.conn).get("workers", "null"))
        if who == "f00" and isinstance(workers, int):  # a direct run's f00: [local] workers (P0d)
            settings["slots"] = workers
        return wire.Welcome(who=who, settings=settings, keep=keep, abandon=abandon)

    def _number(self, widths: dict) -> str:
        """A new foreman's number (01 § Names): one past the attempt's highest, from 1; never reused."""
        taken = [int(s[1:]) for (s,) in self.conn.execute(
            "SELECT staff FROM staff WHERE launch = ? AND kind IN ('foreman','stage')", (self.attempt,))
            if s[1:].isdigit()]
        return f"f{max([0, *taken]) + 1:0{int(widths.get('foreman', 2))}d}"

    def _on_Want(self, body: wire.Want, sender: str, ident: bytes):
        self.parked = [p for p in self.parked if p.sender != sender]        # a repeat replaces the first
        if not self._is_leaving(_foreman_of(sender)):
            self.parked.append(Parked(ident, sender, self.now()))
        return None                                    # served by `_serve_parked`, in this turn or a later one

    def _is_leaving(self, who: str) -> bool:
        return self.conn.execute("SELECT 1 FROM staff WHERE launch = ? AND staff = ? AND state = 'draining'",
                                 (self.attempt, who)).fetchone() is not None

    def _on_Leaving(self, body: wire.Leaving, sender: str, ident: bytes):
        """A foreman leaves: its workers' Wants are dropped, so what it hands back next is another's."""
        self.conn.execute("UPDATE staff SET state = 'draining' WHERE launch = ? AND staff = ? AND state = 'up'",
                          (self.attempt, sender))
        self.parked = [p for p in self.parked if _foreman_of(p.sender) != sender]
        return None

    def drain(self, who: str, *, leaving: bool = False) -> None:
        """A foreman told, once, to leave when its tasks end. `leaving`: at once `draining`, as though it had said so:
        it is given nothing more."""
        if who in self.drained or (ident := self.idents.get(who)) is None:
            return
        self.drained.add(who)
        if leaving:
            self._on_Leaving(None, who, ident)
        self.outbox.append((ident, wire.Drain(why="no work is left for it" if leaving else "stop asked"), who))

    def _on_Started(self, body: wire.Started, sender: str, ident: bytes):
        row = self._task(body.task)
        if row is not None and row["fence"] == body.fence and row["state"] == "leased":
            workdb.transition(self.conn, row["task"], "running", body.fence)
        return wire.Ack()

    def _on_Busy(self, body: wire.Busy, sender: str, ident: bytes):
        row = self._live(body.task, body.fence)
        if row is not None and row["fence"] == body.fence and row["state"] in ("leased", "running"):
            self._end_try(row["task"], body.fence, "busy", "busy")
            workdb.transition(self.conn, row["task"], "ready", body.fence, cause=workdb.BUSY,
                              not_before=self.now() + int(float(self.settings["busy_wait"]) * 1000))
            self.log.log(1, "task.busy", task=body.task, fence=body.fence, observed_by=sender, key=body.key)
        return wire.Ack()

    def _live(self, name: str, fence: int) -> dict | None:
        """The task, when `fence` is its live one; a suspect task first runs again (01 § Leases: a message with the
        live fence from a suspect task's holder is proof the holder lives)."""
        row = self._task(name)
        if row is not None and row["fence"] == fence and row["state"] == "suspect":
            workdb.transition(self.conn, row["task"], "running", fence, cause=workdb.KEPT)
            workdb.renew(self.conn, row["task"], fence, self.now() + self._lease_ms())
            row["state"] = "running"
        return row

    def _on_Commit(self, body: wire.Commit, sender: str, ident: bytes):
        row = self._live(body.task, body.fence)
        if row is None or row["fence"] != body.fence or row["state"] not in ("leased", "running", "committing", "done"):
            self.log.log(1, "task.duplicate", task=body.task, fence=body.fence, observed_by=sender)
            return wire.CommitDenied(task=body.task, fence=body.fence,
                                     why="no such task" if row is None else
                                     f"fence {body.fence} is not the live one ({row['fence']}, {row['state']})")
        if row["state"] == "leased":                   # its Started lost on the way: it ran
            workdb.transition(self.conn, row["task"], "running", body.fence)
            row["state"] = "running"
        if row["state"] == "running":
            workdb.transition(self.conn, row["task"], "committing", body.fence)
            self.conn.execute("UPDATE tasks SET outcome = ? WHERE task = ?", (encode(body.outcome), row["task"]))
            self.conn.execute("UPDATE tries SET outcome = ? WHERE task = ? AND fence = ?",
                              (encode(body.outcome), row["task"], body.fence))
        return wire.CommitOk(task=body.task, fence=body.fence)    # a repeat: answered as the first time

    def _on_Committed(self, body: wire.Committed, sender: str, ident: bytes):
        row = self._task(body.task)
        if row is not None and row["fence"] == body.fence and row["state"] == "committing":
            workdb.transition(self.conn, row["task"], "done", body.fence)
            self._end_try(row["task"], body.fence, "done", None)
            self._done(row)
        return wire.Ack()

    def _on_Failed(self, body: wire.Failed, sender: str, ident: bytes):
        row = self._live(body.task, body.fence)
        if row is None or row["fence"] != body.fence or row["state"] not in ("leased", "running", "committing"):
            return wire.Ack()
        if row["state"] == "leased":
            workdb.transition(self.conn, row["task"], "running", body.fence)
        cause = body.outcome.cause if body.outcome.cause in workdb.OWN else "failed"
        self.conn.execute("UPDATE tasks SET outcome = ? WHERE task = ?", (encode(body.outcome), row["task"]))
        self._end_try(row["task"], body.fence, "failed", cause, body.outcome)
        wait = self._spread()
        reached = workdb.transition(self.conn, row["task"], "ready", body.fence, cause=cause,
                                    not_before=self.now() + wait if wait else None)
        if reached == "failed":
            self.log.log(3, "task.failed", task=body.task, fence=body.fence, tool=body.outcome.blamed, cause=cause,
                         exit=_exit_of(body.outcome))
            self._failed(row, cause)
        else:
            tries, max_tries = self.conn.execute("SELECT tries, max_tries FROM tasks WHERE task = ?",
                                                (row["task"],)).fetchone()
            self.log.log(2, "task.retry", task=body.task, fence=body.fence, tries=tries, max_tries=max_tries, cause=cause)
        return wire.Ack()

    def _spread(self) -> int:
        """How long, in ms, the try that failed now waits before the next: tries that fail together, as on a disk that
        does not answer, would else start together and fail again (`[runs] retry_spread`)."""
        self.fails = [at for at in self.fails if self.now() - at < 60_000] + [self.now()]
        most = min((len(self.fails) - 1) * float(self.settings["retry_spread"]), 60.0)
        return round(random.uniform(0, most) * 1000)

    def _on_Cancelled(self, body: wire.Cancelled, sender: str, ident: bytes):
        row = self._live(body.task, body.fence)
        if row is not None and row["fence"] == body.fence and row["state"] in ("leased", "running"):
            self._end_try(row["task"], body.fence, "cancelled", None)
            workdb.transition(self.conn, row["task"], "cancelled", body.fence)
            if not self.stopping and (row["shard"] is None or self._wanted(row["point"])):   # by an ask, not a spare's end
                self._failed(row, "cancelled")
        return wire.Ack()

    def _on_Requeue(self, body: wire.Requeue, sender: str, ident: bytes):
        row = self._live(body.task, body.fence)
        if row is not None and row["fence"] == body.fence and row["state"] in ("leased", "running", "committing"):
            self._end_try(row["task"], body.fence, "requeued", body.cause)
            if workdb.transition(self.conn, row["task"], "ready", body.fence, cause=body.cause) == "failed":
                self._failed_requeues(row["task"], body.task)
        return wire.Ack()

    def _on_Bye(self, body: wire.Bye, sender: str, ident: bytes):
        """A worker or a foreman has left: a task it, or a foreman's worker, still holds goes back, at no try (one given to
        a worker as it left)."""
        self.parked = [p for p in self.parked if sender not in (p.sender, _foreman_of(p.sender))]
        self._requeue_held(sender, "requeued")
        self.conn.execute("UPDATE staff SET state = 'gone', ended = ? WHERE launch = ? AND staff = ?",
                          (self.now(), self.attempt, sender))
        return None

    # ── beats, leases, the parked wants ──────────────────────────────────────────────────────────────────────

    def _beat(self, beat) -> None:
        if isinstance(beat, wire.ForemanBeat):
            self.conn.execute("UPDATE staff SET last_heard = ?, slots = ? WHERE launch = ? AND staff = ?",
                              (self.now(), beat.slots, self.attempt, beat.who))
            self.heard[beat.who] = (beat, time.monotonic())
            for one in beat.workers:
                self._beat(one)
            return
        if isinstance(beat, wire.WorkerBeat) and beat.task:
            row = self._task(beat.task)
            if row is not None and row["fence"] == beat.fence:
                if (x := measures.done(beat)) is not None:
                    self.rates.setdefault(beat.task, Bema(float(self.settings["rate_alpha"]),
                                                          float(self.settings["beat_max"]),
                                                          int(self.settings["rate_min_samples"]))
                                          ).add(time.monotonic(), x)
                if row["state"] == "suspect":                   # its holder alive after all
                    workdb.transition(self.conn, row["task"], "running", beat.fence, cause=workdb.KEPT)
                workdb.renew(self.conn, row["task"], beat.fence, self.now() + self._lease_ms())

    def _lease_ms(self) -> int:
        return int(float(self.settings["lease"]) * 1000)

    def _expire(self) -> None:
        for task, fence in self.conn.execute("SELECT task, fence FROM tasks WHERE state IN "
                                             "('leased','running','committing') AND lease_until < ?",
                                             (self.now(),)).fetchall():
            workdb.transition(self.conn, task, "suspect", fence)

    def _step_in(self) -> None:
        """Each point a shard was lost in: its spares step in, as `quorum.step_in` counts, or, past its quorum, the shard
        is spared; before anything is handed out."""
        fell, self.fell = self.fell, set()
        for point in sorted(fell):
            for name in quorum.late(self.conn, point):
                self.log.log(1, "shard.spared", task=name)
            for spare, lost in quorum.step_in(self.conn, point):
                self.log.log(1, "shard.stepped_in", task=spare, point=point, failed=lost)

    def _serve_parked(self) -> None:
        self._step_in()
        waiting, self.parked = self.parked, []
        for want in waiting:
            if self.paused or self.stopping or self.handover is not None:
                self.parked.append(want)
                continue
            foreman = _foreman_of(want.sender)
            places = self.places if foreman == "f00" else ("stage",) if self._kind(foreman) == "stage" else ("foremen",)
            task = order.pick(self.conn, self.now(), order=self.order, places=places,
                              spares=self.settings["spares"])
            if task is not None:
                self._reply(want.ident, self._lease(task, want.sender), want.sender)
            elif not self._pending():
                self._reply(want.ident, wire.NoWork(retry_after_s=float(self.settings["beat_max"])), want.sender)
            else:
                self.parked.append(want)

    def _kind(self, who: str) -> str:
        if who not in self.kinds:
            row = self.conn.execute("SELECT kind FROM staff WHERE launch = ? AND staff = ?", (self.attempt, who)).fetchone()
            if row is None:
                return "foreman"
            self.kinds[who] = row[0]
        return self.kinds[who]

    def _pending(self) -> bool:
        """Whether any task may yet be handed out: one blocked, ready or held; under `[runs] spares = "on_failure"` not a
        spare that waits."""
        return bool(self.conn.execute("""SELECT count(*) FROM tasks WHERE state IN ('leased','running','committing','suspect')
                                           OR (state IN ('blocked','ready') AND (spare = 0 OR ?))""",
                                      (self.settings["spares"] == "last",)).fetchone()[0])

    def _lease(self, task: int, holder: str) -> wire.Assign:
        name, fence, blob, stage = self.conn.execute("SELECT name, fence, spec, stage FROM tasks WHERE task = ?",
                                                     (task,)).fetchone()
        self.publish_first = self.publish_first or stage == "sync"
        now = self.now()
        workdb.transition(self.conn, task, "leased", fence, holder=holder, lease_until=now + self._lease_ms(), now=now)
        self.conn.execute("INSERT INTO tries(task, fence, launch, holder, host, began) VALUES (?, ?, ?, ?, ?, ?)",
                          (task, fence + 1, self.attempt, holder, socket.gethostname(), now))
        return wire.Assign(task=name, fence=fence + 1, spec=decode_spec(blob), attempt=self.attempt)

    def _end_try(self, task: int, fence: int, verdict: str, cause: str | None, outcome: Outcome | None = None) -> None:
        self.conn.execute("""UPDATE tries SET ended = ?, verdict = ?, cause = ?, blamed = ?,
                               outcome = coalesce(?, outcome) WHERE task = ? AND fence = ?""",
                          (self.now(), verdict, cause, outcome.blamed if outcome else None,
                           encode(outcome) if outcome else None, task, fence))
        self.look_again = self.look_again or verdict != "done"
        if verdict != "done" and not self.stopping:
            self.fell.update(p for (p,) in self.conn.execute(
                "SELECT point FROM tasks WHERE task = ? AND shard IS NOT NULL AND stage = 'points'", (task,)))

    # ── what a task's end does to the rest ───────────────────────────────────────────────────────────────────

    def _done(self, row: dict) -> None:
        if row["stage"] == "points" and row["shard"] is not None:
            self._quorum(row["point"])
        elif row["point"] is not None and row["stage"] in ("points", "combine"):
            self.conn.execute("UPDATE points SET state = 'complete' WHERE point = ?", (row["point"],))
        began = self.conn.execute("SELECT began FROM tries WHERE task = ? AND fence = ?",
                                 (row["task"], row["fence"])).fetchone()
        self.log.log(0, "task.done", task=row["name"], fence=row["fence"],
                     elapsed_s=round((self.now() - began[0]) / 1000, 1) if began else None)
        self._ready_all(behind=row["task"])

    def _wanted(self, point: str) -> bool:
        """Whether a point's shards are still wanted: once it merges, or has, one cancelled is a spare's end."""
        return self.conn.execute("SELECT state FROM points WHERE point = ?",
                                                  (point,)).fetchone()[0] not in ("merging", "complete")

    def write_manifest(self, final: bool = False) -> None:
        """In a thread of its own (`_plan`): a large Run plans for seconds, and the turns go on. The Run's points.json (today's `stages.write_manifest`, round 64 P10a): every point's values, products and
        state and the Run's constants, of the Run planned again from its configs/, for post tools and the readers.
        Written once the points are through and again at the end (`final`); a failure is said, never the run's. A
        `library = "fill_only"` Run keeps none: its points are the library's, and at its end its links go."""
        from core.execution.worker import planned_run
        from core.primitives import paths
        from core.tools import record, record_snapshot
        if not (self.record / "configs").is_dir():         # a Run with no inputs (a test's bare graph): no points
            return
        try:
            planned = planned_run(self.record)
            if not planned.every:
                return
            self.errand = planned.errand
            if planned.configuration.library == "fill_only":
                if final:
                    from core.tools import library
                    library.unlink_run(planned.plans)
                return
            data = record.points_manifest(planned.every, planned.errand, planned.configuration)
            given = paths.configs_root() / f"{record_snapshot.read_snapshot(self.record)['config']}.toml"
            if given.is_file():                         # the work dir's errand file, as today's names it, not configs/'s copy
                data["config_file"] = paths.portable(given)
            fileio.write_atomic(record.manifest_file(planned.every), json.dumps(data, indent=1, default=str) + "\n")
        except Exception as error:                         # of any kind: nobody else hears a thread's
            self.unwritten = str(getattr(error, "message", None) or error)

    def _plan(self, final: bool = False) -> None:
        """write_manifest begun. Until `_planned` says it ended, `tend` sends Slurm nothing: the planning holds
        $HEIMDALL_CONFIGS at the Run's own configs/, and a job takes this process's environment."""
        self.planning = threading.Thread(target=self.write_manifest, args=(final,), name="manifest", daemon=True)
        self.planning.start()

    def _planned(self) -> bool:
        """Whether no manifest is being written; one that ended just now is said."""
        if self.planning is not None and self.planning.is_alive():
            return False
        if self.unwritten:
            self.log.log(3, "run.manifest_unwritten", why=self.unwritten)
        self.planning, self.unwritten = None, ""
        return True

    def _quorum(self, point: str) -> None:
        at = quorum.reached(self.conn, point)
        if at is None:
            return
        for task in at.spared:
            name = self.conn.execute("SELECT name FROM tasks WHERE task = ?", (task,)).fetchone()[0]
            self.log.log(1, "shard.spared", task=name)
        for task, fence, holder in at.cancel:
            name = self.conn.execute("SELECT name FROM tasks WHERE task = ?", (task,)).fetchone()[0]
            self.log.log(1, "shard.spared", task=name, fence=fence)
            self.send(holder, wire.Cancel(task=name, fence=fence, why="its point's quorum is met"))

    def _ready_all(self, behind: int | None = None) -> None:
        """Every blocked task whose needs meet their rules made ready, or, once a task is done, those `behind` it; once the points are through, no
        shard running, the manifest written first, as a post tool reads it: what is blocked still waits for its thread,
        and until then only points and merges are readied. In a handover, the successor's to do."""
        if self.handover is not None:
            return
        through = self.manifest_written or not self.conn.execute(
            "SELECT EXISTS (SELECT 1 FROM tasks WHERE stage IN ('prepare','points','combine') "
            "AND state NOT IN ('done','failed','cancelled','spared'))").fetchone()[0]
        if through and not self.manifest_written:
            if (self.record / "configs").is_dir():
                if self.planning is None:
                    self._plan()
                return                                     # `turn` comes back here once it is written
            self.manifest_written, behind = True, None          # what waited for the manifest, whatever it needs
        for task, fence in workdb.openable(self.conn, behind=behind,
                                           stages=None if through else ("prepare", "points", "combine")):
            with contextlib.suppress(HeimdallError):             # a merge short of its quorum
                workdb.transition(self.conn, task, "ready", fence)

    def _failed(self, row: dict, cause: str) -> None:
        """A task that will not be done: its point failed when it can no longer complete, and what needs it failed, as
        each need's rule says (`workdb.fail_behind`)."""
        self.look_again = True                         # a sync waits for its end, whatever it came to
        point = row["point"]
        if point is not None and row["shard"] is not None and workdb.makeable(self.conn, point):
            return                                     # its spares may yet make the quorum (_step_in)
        fell = workdb.fail_behind(self.conn, row["task"])
        if point is not None and row["stage"] in ("points", "combine"):
            self.conn.execute("UPDATE points SET state = 'failed' WHERE point = ?", (point,))
            fell = [point]
        for name in fell if row["stage"] != "pre" else ():     # a failed pre fails every point: its own line says so
            self.log.log(3, "point.failed", task=row["name"], point=name, cause=cause)

    # ── asks, the state (02) ─────────────────────────────────────────────────────────────────────────────────

    def tend(self) -> None:
        """Each `state_every`: the asks waiting applied, then `overseer.state` written when it moved."""
        with workdb.transaction(self.conn):
            self.apply_asks()
            if self.submitter is not None and self.planning is None and self.phase != "draining":
                self.submitter.tend(self)
                if self.handover is None:
                    self._ask_slurm()
        self.flush()
        self.write_state()
        self.state_at = time.monotonic()

    def apply_asks(self) -> None:
        for ask in asks.waiting(self.record):
            if self.handover is not None and ask.verb not in ("stop", "kill"):
                continue                               # the successor's: what it asks for would end with this job
            now = self.now()
            if ask.uid != self.uid:
                result, where = f"refused: owned by uid {ask.uid}, not this Run's {self.uid}", asks.REFUSED
            elif ask.verb not in asks.VERBS:
                result, where = "refused: not an ask this overseer reads", asks.REFUSED
            else:
                result = self._apply(ask)
                where = asks.REFUSED if result.startswith("refused") else asks.DONE
            if where == asks.REFUSED:
                self.log.log(2, "ask.refused", file=ask.path.name, why=result)
            else:
                self.log.log(1, "ask.applied", verb=ask.verb, result=result)
            if ask.verb in asks.VERBS:
                self.conn.execute("""INSERT INTO asks(file, verb, args, by_uid, at, applied, result)
                                     VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(file) DO NOTHING""",
                                  (ask.path.name, ask.verb, json.dumps(ask.args), ask.uid, ask.at_ms, now, result))
            self.asked.append(statemod.AskRow(verb=ask.verb, at_ms=ask.at_ms, applied_ms=now, result=result))
            asks.file_away(ask, where)

    def _apply(self, ask: asks.Ask) -> str:
        held = self.conn.execute("SELECT name, fence, holder FROM tasks WHERE state IN "
                                 "('leased','running','committing')").fetchall()
        if ask.verb == "stop":
            self.stopping = self.stopping or "stop"
            self._to_foremen(wire.Drain(why="stop asked"))
            return f"stopping: {len(held)} running tasks end, none starts"
        if ask.verb == "kill":
            self.stopping = "kill"
            for name, fence, holder in held:
                self.send(holder, wire.Cancel(task=name, fence=fence, why="kill asked"))
            self._to_foremen(wire.Drain(why="kill asked"))
            return f"killing: {len(held)} running tasks cancelled"
        if ask.verb == "pause":
            self.paused = True
            return "paused: no task starts until resume"
        if ask.verb == "resume":
            self.paused = False
            return "resumed"
        if ask.verb == "cancel":
            name = str(ask.args.get("task", ""))
            for task, fence, holder in held:
                if task == name:
                    self.send(holder, wire.Cancel(task=task, fence=fence, why="cancel asked"))
                    return f"cancelling {name}"
            return f"refused: {name or 'no task named'} is not running"
        if self.submitter is None:
            return "refused: a direct run has one foreman, f00; more foremen are Slurm's"
        try:
            jobs = int(ask.args.get("jobs", ask.args.get("n", -1)))
        except (TypeError, ValueError):
            jobs = -1
        if jobs < 0:
            return "refused: foremen takes a number of jobs, 0 or more"
        self.submitter.merged["max_jobs"] = jobs
        workdb.set_meta(self.conn, asked_jobs=[self.attempt, jobs])
        return f"foremen: at most {jobs} foreman job(s) from now" if jobs else "foremen: no limit from now"

    # ── Slurm's word on a foreman (P7c; 01 § Leases) ─────────────────────────────────────────────────────────

    def _ask_slurm(self) -> None:
        """Slurm asked about each foreman job that holds a suspect task, that is unheard past `lost_after`, or that was
        leaving under the last overseer and has not joined this one: its `Bye` found nobody, and there will be no other
        (at most once a minute a job, in a thread: `Submitter.ask`)."""
        lost_after = int(float(self.settings["lost_after"]) * 1000)
        whose = {_foreman_of(h) for (h,) in self.conn.execute("SELECT holder FROM tasks WHERE state = 'suspect'")}
        for who, heard, state in self.conn.execute(
                "SELECT staff, last_heard, state FROM staff WHERE launch = ? AND kind IN ('foreman','stage') "
                "AND staff != 'f00' AND state IN ('submitted','up','draining')", (self.attempt,)).fetchall():
            unheard = state != "submitted" and (heard is None or self.now() - heard > lost_after)
            if who in whose or unheard or state == "draining" and who not in self.idents:
                self.submitter.ask(who)

    def slurm_said(self, job, state: str, reason: str) -> None:
        """Slurm's answer about `job` (a `submitter.Job`), in the overseer's turn. Ended: the foreman is `lost` (an Error
        `foreman.lost`), each task it held goes back to `ready` (cause `lost`, no try; a suspect one with fence + 1), and a replacement
        is counted; one retired before it started is `gone` (a Notice `foreman.retired`), and counts nothing. Running but unheard past `lost_after`: `scancel`led first; its tasks wait for Slurm's word that it
        ended."""
        from core.execution import slurm
        if not state:
            return
        row = self.conn.execute("SELECT state, host, last_heard FROM staff WHERE launch = ? AND staff = ?",
                                (self.attempt, job.who)).fetchone()
        if row is None or row[0] in ("gone", "lost", "failed"):      # answered already: its row says why it went
            return
        self.conn.execute("UPDATE staff SET slurm = ?, reason = ? WHERE launch = ? AND staff = ?",
                          (state, reason[:200] or None, self.attempt, job.who))
        if state in slurm.ENDED and job.retiring and row[0] == "submitted":
            self.conn.execute("UPDATE staff SET state = 'gone', ended = ?, reason = ? WHERE launch = ? AND staff = ?",
                              (self.now(), f"retired: {job.retiring}"[:200], self.attempt, job.who))
            self.log.log(1, "foreman.retired", observed_by=job.who, why=job.retiring)
            return
        unanswered = job.adopted and job.who not in self.idents and (row[0] != "submitted" or state != "CANCELLED")
        if state in slurm.ENDED and unanswered:
            requeued = self._requeue_held(job.who, "requeued")     # it had no overseer to say Bye to: no loss
            self.conn.execute("UPDATE staff SET state = 'gone', ended = ? WHERE launch = ? AND staff = ?",
                              (self.now(), self.attempt, job.who))
            self.log.log(1, "foreman.ended_away", observed_by=job.who, tasks=requeued, slurm=f"{state} {reason}".strip())
            return
        if state in slurm.ENDED:
            requeued = self._requeue_held(job.who, "lost")
            self.conn.execute("UPDATE staff SET state = 'lost', ended = ? WHERE launch = ? AND staff = ?",
                              (self.now(), self.attempt, job.who))
            self.log.log(3, "foreman.lost", observed_by=job.who, host=row[1] or "?", tasks=requeued, last_line="",
                         slurm=f"{state} {reason}".strip())
            self.parked = [p for p in self.parked if _foreman_of(p.sender) != job.who]
            if self._pending() and job.kind == "foreman":      # a stage's job: `Submitter._stages` counts its own
                self.submitter.lost_one(self, job.size)
            self._serve_parked()
            return
        lost_after = int(float(self.settings["lost_after"]) * 1000)
        if row[0] != "submitted" and (row[2] is None or self.now() - row[2] > lost_after):
            self.submitter.cancel(job.who)            # its tasks wait for Slurm's word that it ended

    def _requeue_held(self, who: str, cause: str) -> int:
        """Each task `who` (a worker) or its workers (a foreman) held, back to `ready`: a staff requeue (cause `lost` or
        `requeued`), costing no try."""
        count = 0
        for task, name, fence, state, holder in self.conn.execute(
                "SELECT task, name, fence, state, holder FROM tasks WHERE state IN "
                "('leased','running','committing','suspect')").fetchall():
            if who not in (holder, _foreman_of(holder)):
                continue
            self._end_try(task, fence, "requeued", cause)
            if state == "suspect":
                reached = workdb.transition(self.conn, task, "ready", fence)
            else:
                reached = workdb.transition(self.conn, task, "ready", fence, cause=cause)
            if reached == "failed":
                self._failed_requeues(task, name)
            count += 1
        return count

    def _failed_requeues(self, task: int, name: str) -> None:
        """A task requeued past its `max_requeues` ([runs] requeues): failed, cause `requeues`."""
        row = self._task(name)
        self.conn.execute("UPDATE tries SET cause = 'requeues' WHERE task = ? AND fence = ?", (task, row["fence"]))
        self.log.log(3, "task.failed", task=name, fence=row["fence"], tool=None, cause="requeues", exit=None)
        self._failed(row, "requeues")

    def _to_foremen(self, body: wire.Message) -> None:
        for (who,) in self.conn.execute("SELECT staff FROM staff WHERE launch = ? AND kind IN ('foreman','stage') "
                                        "AND state IN ('up','draining')", (self.attempt,)).fetchall():
            if (ident := self.idents.get(who)) is not None:
                self.outbox.append((ident, body, who))

    def write_state(self) -> bool:
        return self.state_file.write(self.snapshot())

    def snapshot(self) -> statemod.OverseerState:
        """02's `OverseerState` from `work.db` and the beats, each number with its method (04)."""
        meta = workdb.meta(self.conn)
        weights = json.loads(meta.get("stage_weights") or "{}") or _stage_defaults()
        beats = {b.task: b for beat, _ in self.heard.values() for b in beat.workers if b.task}
        rows = self.conn.execute("""SELECT name, stage, point, shard, state, events, holder, spec,
                                           spare = 1 AND state IN ('blocked','ready') FROM tasks
                                    ORDER BY task""").fetchall()
        progress: dict[str, Fraction] = {}
        for name, stage, point, shard, state, events, holder, blob, _ in rows:
            if state == "done":
                progress[name] = Fraction(value=1.0, method="done")
            elif state in workdb.HELD and name in beats:
                progress[name] = measures.progress(beats[name], decode_spec(blob))
            else:
                progress[name] = Fraction(value=0.0, method=state)
        stages, fractions = [], {}
        for stage in statemod_stages(rows):
            mine = [r for r in rows if r[1] == stage]
            count = _count([r[4] for r in mine])
            units = [Unit(r[5], progress[r[0]].value, "running" if r[4] not in OUT else r[4]) for r in mine]
            fractions[stage] = stage_fraction(units)
            state = ("done" if count.done + count.spared == count.total else
                     "failed" if count.failed and not (count.running or count.queued or count.held) else
                     "running" if count.running or count.held else "waiting")
            stages.append(statemod.StageRow(stage=stage, weight=float(weights.get(stage, 0.0)),
                                            progress=fractions[stage], state=state, count=count))
        preparing = {p for (p,) in self.conn.execute(
            """SELECT DISTINCT t.point FROM tasks n JOIN deps d ON d.needs = n.task JOIN tasks t ON t.task = d.task
               WHERE n.stage = 'prepare' AND n.state IN ('leased','running','committing','suspect')
                 AND t.state = 'blocked'""")}
        point_rows = []
        for point, state, events, needed, shards in self.conn.execute(
                "SELECT point, state, events, quorum, shards FROM points ORDER BY point").fetchall():
            mine = [r for r in rows if r[2] == point and r[1] == "points"]
            merge = next((r for r in rows if r[2] == point and r[1] == "combine"), None)
            if merge is not None or len(mine) > 1 or any(r[3] for r in mine):
                fraction = point_progress([progress[r[0]].value for r in mine if r[4] not in OUT], needed,
                                          merged=merge is not None and merge[4] == "done")
            else:
                fraction = progress[mine[0][0]] if mine else Fraction(value=1.0 if state == "complete" else 0.0,
                                                                      method=state)
            holder = next((r[6] for r in mine if r[6]), None)
            outside = not mine and merge is None and state != "complete"      # left out of this launch: no total
            point_rows.append(statemod.PointRow(
                point=point, state=state, progress=fraction,
                events=statemod.Events(done=int(events * fraction.value), total=events),
                shards=statemod.Shards(done=sum(r[4] == "done" for r in mine), quorum=needed, total=shards,
                                       running=sum(r[4] in workdb.HELD for r in mine),
                                       spared=sum(r[4] == "spared" for r in mine),
                                       waiting=sum(r[8] for r in mine)),
                holder=holder, in_launch=not outside, preparing=point in preparing))
        running = {r[0]: self.rates[r[0]].rate() for r in rows if r[0] in self.rates and r[4] in workdb.HELD}
        fleet = summed(list(running.values()), what="running tasks")
        etas = {name: task_eta(measures.done(beats[name]) or 0, _total(beats[name]), rate)
                for name, rate in running.items() if name in beats}
        left = sum(r[5] * (1 - progress[r[0]].value) for r in rows if r[1] == "points" and r[4] not in OUT and not r[8])
        later = tuple(s for s in ("combine", "post", "stats", "plot") if s in fractions and fractions[s].value == 0)
        foremen = []
        for who, job, host, slots, state, submitted, said, reason in self.conn.execute(
                "SELECT staff, job, host, slots, state, submitted, slurm, reason FROM staff WHERE launch = ? AND kind IN ('foreman','stage') ORDER BY staff",
                (self.attempt,)).fetchall():
            beat, at = self.heard.get(who, (None, None))
            age = None if at is None else round(time.monotonic() - at, 1)
            waits = state == "submitted" and said in (None, "PENDING")
            health = ("" if state in ("gone", "submitted") else "lost" if state == "lost" else "unheard" if age is None or age > float(
                self.settings["lost_after"]) else "slow" if age > 2 * float(self.settings["beat_max"]) else "ok")
            foremen.append(statemod.ForemanRow(foreman=who, job=job, host=host, slots=slots or 0,
                                               busy=beat.busy if beat else 0, state=state, heard_age_s=age,
                                               health=health, pending=(reason or "") if waits else None,
                                               waited_s=round((self.now() - submitted) / 1000) if waits and submitted
                                               else None))
        tasks = _count([r[4] for r in rows])
        return statemod.OverseerState(
            run=self.run, aer=meta.get("aer", ""), attempt=self.attempt, host=socket.gethostname(), pid=os.getpid(),
            scheduler=self.scheduler, job=os.environ.get("SLURM_JOB_ID") if self.scheduler == "slurm" else None,
            phase=self.phase, successor=self.successor, verdict=self.verdict, began_ms=self.began_ms,
            elapsed_s=round((self.now() - self.began_ms) / 1000, 1), publish_ms=self.publish_ms,
            id_widths=json.loads(meta.get("id_widths", "{}")), stages=stages,
            totals=statemod.Totals(points=_count([r.state for r in point_rows if r.in_launch], points=True),
                                   shards=_count([r[4] for r in rows if r[3]]), tasks=tasks,
                                   events=statemod.Events(done=sum(r.events.done for r in point_rows if r.in_launch),
                                                          total=sum(r.events.total for r in point_rows
                                                                    if r.in_launch))),
            progress=run_progress(fractions, weights) if fractions else Fraction(value=0.0, method="no stage"),
            rate=fleet, eta=run_eta(left, fleet, etas, foremen=len(foremen), later=later, now_ms=self.now(),
                                    prepares=sum(r[1] == "prepare" and r[4] not in OUT and r[4] != "done" for r in rows)),
            foremen=foremen, points=point_rows, alerts=list(self.alerts), asks=list(self.asked))

    # ── the handover at its job's time limit (round 67 P0a1) ──────────────────────────────────────────────────

    def walltime(self) -> None:
        """SIGUSR1: `stop_before` is left of its job."""
        self.warned = True

    def hand_over(self) -> None:
        """One turn of the handover, begun `stop_before` the end of its job, unless a stop or a pause is asked. Nothing more
        is given out or submitted; `f00` leaves, its tasks back at no try; `run/overseer.sbatch` is submitted again, which
        `--dependency=singleton` holds until this job ends, a refused one again each `HANDOVER_RETRY`; then `work.db` is
        published and `serve` returns. The foremen go on, and join the successor by `live/endpoint`."""
        if self.scheduler != "slurm" or self.stopping or self.stopped:
            return
        if self.handover is None:
            if self.paused or not self._near_end():
                return
            left = _time_left()
            left = left if left is not None and left > 0 else float(self.stop_before)    # past: its limit was raised
            self.handover = Handover(until=time.monotonic() + left - min(HANDOVER_SPARE, left / 4),
                                     answers=queue.SimpleQueue())
            self.phase = "handing over"
            self.log.log(1, "overseer.handing_over", left_s=round(left))
            self.on_handover()
        self._handover_said()
        now, one = time.monotonic(), self.handover
        if one.job:
            if now >= one.until or not (one.busy or self.submitter.busy() or self._f00_there()):
                self._handed(one.job)
            return
        if now >= one.until:
            self.phase = "no successor"
            self.log.log(4, "overseer.no_successor", tries=one.tries, stderr=one.said[-300:] or "sbatch did not answer")
            self.write_state()
            self.stopped = True
        elif not one.busy and now >= one.next_at and self.planning is None:    # a job takes this environment: `_plan`
            one.busy, one.tries = True, one.tries + 1
            threading.Thread(target=self._submit_successor, args=(one,), daemon=True, name="slurm-successor").start()

    def _near_end(self) -> bool:
        left = _time_left() if self.stop_before else None
        return self.warned or left is not None and left < self.stop_before

    def _f00_there(self) -> bool:
        """Until its `Bye`: its workers' last requests are answered, and nothing it held is left."""
        return self.conn.execute("SELECT 1 FROM staff WHERE launch = ? AND staff = 'f00' AND state IN ('up','draining')",
                                 (self.attempt,)).fetchone() is not None

    def _submit_successor(self, one: Handover) -> None:
        """In its thread: the same script, off the nodes the launch's own `sbatch` was kept off, unless that was refused;
        then what waited for this job made to wait for the new one. A successor Slurm has already is the one: an `sbatch`
        that failed may have been taken, and this overseer may be one Slurm requeued beside its successor."""
        from core.execution import slurm
        off, why, mine = (), [one.beside] if one.beside else [], os.environ.get("SLURM_JOB_ID")
        try:
            there = [job for job in slurm.overseers(self.run, pending=True) if job != mine]
            if there:
                job = there[-1]
            else:
                if not one.beside:
                    off, why = slurm.apart(self.submitter.merged)
                job = slurm.sbatch(self.record / slurm.RUN / "overseer.sbatch", options=off)
        except Exception as error:                     # of any kind: nobody else hears a thread's
            said = str(getattr(error, "message", None) or error)
            if off:
                one.beside = f"refused off the nodes of your other jobs ({said[-200:]}): the overseer may share one"
            one.answers.put(("refused", said))
            return
        one.not_apart = "; ".join(why)                 # before the answer that has it read
        one.answers.put(("submitted", job))
        said = []
        if mine:
            with contextlib.suppress(Exception):
                said = slurm.follow_on(mine, job)
        one.answers.put(("followed", "; ".join(said)))

    def _handover_said(self) -> None:
        """What the successor's thread answered."""
        one = self.handover
        while True:
            try:
                kind, value = one.answers.get_nowait()
            except queue.Empty:
                return
            if kind == "submitted":
                one.job = value
                if self.stopping:                      # to be cancelled: never said as the Run's overseer
                    continue
                fileio.append_line(self.record / LOGS / "attempts.jsonl", {
                    "format": 1, "kind": "submitted", "attempt": self.attempt, "at": fileio.iso(),
                    "overseer": {"job": value, "host": socket.gethostname()}, "by": "overseer",
                    **({"not_apart": one.not_apart} if one.not_apart else {})}, lock=True)
                continue
            one.busy = False
            if kind == "refused":
                one.said, one.next_at = value, time.monotonic() + HANDOVER_RETRY
                self.log.log(2, "overseer.handover_retry", tries=one.tries, after_s=HANDOVER_RETRY, stderr=value[-300:])
            elif value:
                self.log.log(2, "overseer.follow_on", why=value[-300:])

    async def _keep(self, poller) -> None:
        """A stop asked in the handover, or its last task done: the Run ends here, and no successor starts."""
        from core.execution import slurm
        while self.handover.busy:
            await self._round(poller, PLANNING_MS)
            self._handover_said()
        job, self.handover, self.phase = self.handover.job, None, "running"
        if job:
            if mine := os.environ.get("SLURM_JOB_ID"):       # a sweep's next Run waits for this job again
                await asyncio.to_thread(slurm.follow_on, job, mine)
            await asyncio.to_thread(slurm.scancel, job)

    def _handed(self, job: str) -> None:
        self.log.log(1, "overseer.handed_over", job=job)
        with workdb.transaction(self.conn):
            self.conn.execute("UPDATE staff SET state = 'gone', ended = ? WHERE launch = ? AND staff = 'overseer'",
                              (self.now(), self.attempt))
        self.publish(force=True)
        self.phase, self.successor = "handed over", job
        self.write_state()
        self.stopped = True

    # ── the end (01) ─────────────────────────────────────────────────────────────────────────────────────────

    def finished(self) -> bool:
        """Every task done, failed, spared or cancelled; or a stop, once no task is held. Under ARCHIVE each point's
        `pack` is enqueued first (it weighs 0)."""
        held = self.conn.execute("SELECT count(*) FROM tasks WHERE state IN "
                                 "('leased','running','committing','suspect')").fetchone()[0]
        if self.stopping:
            return not held
        if self._pending():
            return False
        if self.packaging == "archive" and not self.packs_added:
            self.packs_added = True
            with workdb.transaction(self.conn):
                added = self._add_packs()
            if added:
                self._serve_parked()
                self.flush()
                return False
        return True

    def _add_packs(self) -> int:
        aer = workdb.meta(self.conn).get("aer", "")
        folder = self.record / LOGS / f"{self.attempt:03d}" / "points"
        added = 0
        for (point,) in self.conn.execute("SELECT point FROM points ORDER BY point").fetchall():
            if not (folder / point).is_dir():
                continue
            name = f"{point}/pack"
            spec = TaskSpec(kind="internal", name=name, stage="pack", point=point,
                            argv=["heimdall", "stage", "pack", aer, "--point", point])
            if self.conn.execute("SELECT 1 FROM tasks WHERE name = ?", (name,)).fetchone() is None:
                self.conn.execute("""INSERT INTO tasks(name, stage, kind, point, launch, cores, cost, place, spec,
                                                       state, max_tries, max_requeues)
                                     VALUES (?, 'pack', 'internal', ?, ?, 1, 1e-3, 'overseer', ?, 'ready', 1, 5)""",
                                  (name, point, self.attempt, encode(spec)))
                added += 1
        return added

    async def end(self, poller) -> None:
        """The foremen told `Quit` and heard leave (at most `lost_after`); the verdict into `work.db` and the `end`
        line into `attempts.jsonl`; published; `live/endpoint` removed, the `.state` files and asks moved into
        `logs/<attempt>/`. `close()` then leaves `live/` with `work.db` alone."""
        self.phase = "draining"
        self._to_foremen(wire.Quit())
        if self.submitter is not None:                # a foreman job never started: cancelled, it has nothing to do
            for (who,) in self.conn.execute("SELECT staff FROM staff WHERE launch = ? AND state = 'submitted'",
                                            (self.attempt,)).fetchall():
                self.submitter.cancel(who)
            with workdb.transaction(self.conn):
                self.conn.execute("UPDATE staff SET state = 'gone', ended = ? WHERE launch = ? AND state = 'submitted'",
                                  (self.now(), self.attempt))
        self.flush()
        deadline = time.monotonic() + float(self.settings["lost_after"])
        while time.monotonic() < deadline and (self.conn.execute(
                "SELECT count(*) FROM staff WHERE launch = ? AND kind IN ('foreman','stage') AND state IN "
                "('up','draining')", (self.attempt,)).fetchone()[0] or self.submitter is not None and self.submitter.leaving(self)):
            await poller.poll(timeout=100)
            self.turn()
            self.flush()
        if self.submitter is not None:
            await self.submitter.strays(self)
        while not self._planned():                    # the points' manifest, begun as the last of them ended
            await self._round(poller, PLANNING_MS)
        self._plan(final=True)
        while not self._planned():
            await self._round(poller, PLANNING_MS)
        self.verdict = "stopped" if self.stopping else workdb.verdict(self.conn)
        now = self.now()
        with workdb.transaction(self.conn):
            self.conn.execute("UPDATE launches SET ended = ?, verdict = ? WHERE launch = ?",
                              (now, self.verdict, self.attempt))
            self.conn.execute("UPDATE staff SET state = 'gone', ended = ? WHERE launch = ? AND staff = 'overseer'",
                              (now, self.attempt))
        self.phase = "ended"
        if self.scheduler == "direct" and self.errand is not None:
            notify(self.errand, self.verdict)
        self.write_state()
        self.publish(force=True)
        logs = self.record / LOGS
        fileio.append_line(logs / "attempts.jsonl", {
            "format": 1, "kind": "end", "attempt": self.attempt, "at": fileio.iso(), "verdict": self.verdict,
            "points": workdb.counted(self.conn),
            "elapsed_s": round((now - self.began_ms) / 1000, 1), "by": "overseer"}, lock=True)
        live, kept = self.record / LIVE, logs / f"{self.attempt:03d}"
        (live / ENDPOINT).unlink(missing_ok=True)
        self.keep_states()
        if (live / asks.FOLDER).is_dir():
            shutil.move(str(live / asks.FOLDER), str(kept / f"asks.{self.seq}"))
        self.ended = True
        self.stopped = True

    def keep_states(self) -> None:
        keep_states(self.record, self.attempt)


def keep_states(record: Path, attempt: int) -> None:
    """`live/`'s `.state` files into `logs/<attempt>/state/`, laid out as in `live/` (the overseer's, `foremen/`): the
    Run's last view (06 § The end). At the end, again by `staff` once f00 has ended, and by `runs -s` for a Run that
    waits for its overseer."""
    live, kept = Path(record) / LIVE, Path(record) / LOGS / f"{attempt:03d}" / "state"
    (kept / FOREMEN).mkdir(parents=True, exist_ok=True)
    if (live / STATE).exists():
        os.replace(live / STATE, kept / STATE)
    for state in sorted((live / FOREMEN).glob("*.state")):
        os.replace(state, kept / FOREMEN / state.name)
    shutil.rmtree(live / FOREMEN, ignore_errors=True)


class _Alerting:
    """The overseer's stream, keeping its records of Warning and above for the state's `alerts` (02)."""

    def __init__(self, stream: Stream, alerts: deque, clock: Callable[[], int]):
        self.stream, self.alerts, self.clock = stream, alerts, clock

    def log(self, crit: int, code: str, *, task: str | None = None, **args) -> bool:
        if crit >= 2:
            self.alerts.append(statemod.LogRow(ts_ms=self.clock(), crit=crit, code=code, staff="overseer", task=task,
                                               args={k: str(v) for k, v in args.items() if k != "fence"}))
        return self.stream.log(crit, code, task=task, **args)

    def close(self) -> None:
        self.stream.close()


def statemod_stages(rows) -> list[str]:
    """The stages present, in 04's order."""
    from core.logging.progress import STAGES
    present = {r[1] for r in rows}
    return [s for s in STAGES if s in present]


def _count(states: list[str], *, points: bool = False) -> statemod.Count:
    count = statemod.Count(total=len(states))
    for state in states:
        if state in ("done", "complete"):
            count.done += 1
        elif state == "failed":
            count.failed += 1
        elif state in ("running", "committing", "merging"):
            count.running += 1
        elif state in ("leased", "suspect"):
            count.held += 1
        elif state in ("spared", "cancelled", "absent"):
            count.spared += 1
        else:
            count.queued += 1
    return count


def _total(beat: wire.WorkerBeat) -> int | None:
    totals = [t.total for t in beat.tools if t.total]
    return min(totals) if totals else None


def notify(errand, verdict: str) -> bool:
    """[errand] notify = "desktop" (V76, today's `session_queue.notify`): a notify-send when a direct Run ends, for
    runs of hours. Never fails the Run: no notify-send, or no desktop, and it says nothing."""
    import subprocess
    from core.errand import config_imports
    if errand.raw.get("errand", {}).get("notify", "none") != "desktop" or not shutil.which("notify-send"):
        return False
    said = {"done": "done", "failed": "a point failed", "stopped": "stopped"}.get(verdict, verdict)
    try:
        subprocess.Popen(["notify-send", "--app-name=heimdall", f"heimdall run {config_imports.shown_name(errand)}",
                          f"{errand.path.name}: {said}"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        return False
    return True


def _time_left() -> float | None:
    from core.execution.foreman import time_left
    return time_left()


def _stage_defaults() -> dict:
    from core.errand import schema
    return dict(schema.default("errand", "stage_weights") or {})


def _advertised(bound: str, address: str) -> str:
    """`tcp://0.0.0.0:41234` as a peer reaches it: `tcp://<address>:41234`."""
    return f"tcp://{address}:{bound.rsplit(':', 1)[1]}"


def _foreman_of(holder: str | None) -> str:
    """A worker's foreman, by its id (`w_03_017` → `f03`); a foreman's own id stays."""
    if holder and holder.startswith("w_") and holder.count("_") == 2:
        return f"f{holder.split('_')[1]}"
    return holder or ""


def _exit_of(outcome: Outcome) -> int | None:
    tool = outcome.tools.get(outcome.blamed)
    return tool.exit if tool is not None else None


def main(argv: list[str] | None = None) -> int:
    """`python -m core.execution.overseer <record> --attempt N --desk … --beats …`: an overseer as its own process,
    until a signal (its entry, `heimdall run`'s, is P6e's)."""
    import argparse
    import signal
    parser = argparse.ArgumentParser(prog="python -m core.execution.overseer")
    parser.add_argument("record", type=Path)
    parser.add_argument("--attempt", type=int, required=True)
    parser.add_argument("--desk", required=True)
    parser.add_argument("--beats", required=True)
    parser.add_argument("--workdir", type=Path)
    parser.add_argument("--settings", default="{}", help="[runs] over its defaults, as JSON")
    parser.add_argument("--level", type=int, default=2)
    given = parser.parse_args(argv)
    overseer = Overseer(given.record, given.attempt, desk=given.desk, beats=given.beats, workdir=given.workdir,
                        settings=json.loads(given.settings), level=given.level)

    async def run() -> None:
        overseer.start()
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, overseer.stop)
        try:
            await overseer.serve()
        finally:
            overseer.close()

    asyncio.run(run())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
