"""The overseer (rank 5, round 62 P6a; design 31 · 01 § The overseer, § Leases and fences; 02 § Recovery): one asyncio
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
- Leases expire to `suspect`; a suspect task is kept when its foreman re-announces it in `Hello` (or a beat names it),
  and requeued when its foreman says `Hello` without it.
- `work.db` is published every `publish_every` when it changed, and at the end.

Its records go to `logs/<attempt>/staff/overseer.<seq>.avro`. The end, asks and `.state` are P6c's; the foremen
it hosts (`f00`) are P6b's."""

from __future__ import annotations

import asyncio
import contextlib
import fcntl
import json
import os
import shutil
import socket
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import zmq
import zmq.asyncio

from core.execution import order, quorum, wire, workdb
from core.execution.worker import runs_defaults
from core.logging.stream import Stream, overseer_file
from core.primitives.errors import HeimdallError
from core.primitives.spec import Outcome, decode_spec, encode

LIVE, LOGS = "live", "logs"
LOCK, ENDPOINT = "overseer.lock", "endpoint"


def rundir(run: str) -> Path:
    """`$XDG_RUNTIME_DIR` or `$TMPDIR` (else /tmp), then `heimdall-<run uuid>/`, mode 0700 (01 § The wire)."""
    base = Path(os.environ.get("XDG_RUNTIME_DIR") or os.environ.get("TMPDIR") or "/tmp")
    folder = base / f"heimdall-{run}"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    return folder


def now_ms() -> int:
    return int(time.time() * 1000)


@dataclass
class Parked:
    """A `Want` not yet answered: its socket identity, its sender, the cores it offers."""
    ident: bytes
    sender: str
    cores: int
    since: int


class Overseer:
    """`record`: the Run's records folder; `attempt`: the launch it oversees. `desk`, `beats`: the endpoints it binds
    (`inproc://` beside its own `f00`, `ipc://` in its rundir for process workers). `workdir`: its working copy's
    folder (its rundir by default). `complete(spec)`: whether a task's unit holds its identity on disk (Recovery's
    steps 1 and 2; by default the Run planned from its `configs/`, as a worker plans it). `clock`: epoch ms."""

    def __init__(self, record: Path, attempt: int, *, desk: str, beats: str, context=None, settings: dict | None = None,
                 workdir: Path | None = None, level: int = 2, packaging: str = "normal",
                 complete: Callable | None = None, places: tuple[str, ...] = ("overseer", "foremen", "stage"),
                 clock: Callable[[], int] = now_ms):
        self.record, self.attempt = Path(record), attempt
        self.desk_at, self.beats_at = desk, beats
        self.context = context or zmq.asyncio.Context.instance()
        self.settings = {**runs_defaults(), **(settings or {})}
        self.workdir, self.level, self.packaging = workdir, level, packaging
        self.complete = complete or self._complete
        self.now = clock                               # epoch ms: the overseer's clock (a test's own)
        self.places = places
        self.parked: list[Parked] = []
        self.idents: dict[str, bytes] = {}            # a worker's or foreman's address → its ROUTER identity
        self.known: set[bytes] = set()                # the connections that said Hello to this overseer
        self.outbox: list[tuple[bytes, wire.Message, str]] = []
        self.stopped = False
        self._lock_fd: int | None = None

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
        self.log = Stream(overseer_file(logs, self.seq), staff="overseer", level=self.level, packaging=self.packaging,
                          metadata={"run": self.run, "attempt": self.attempt, "host": socket.gethostname(),
                                    "pid": os.getpid(), "seq": self.seq})
        check = self.conn.execute("PRAGMA quick_check").fetchone()[0]
        if check != "ok":
            self.log.log(4, "overseer.workdb_corrupt", check=check)
            raise HeimdallError(f"{live / 'work.db'} failed its check: {check}", where=str(live / "work.db"))
        self.sender = wire.Sender(self.run, "overseer")
        self.publisher = workdb.Publisher(self.conn, live)
        self.published_at = time.monotonic()
        with workdb.transaction(self.conn):
            self.reconcile()
            self.conn.execute("""INSERT INTO staff(staff, launch, kind, seq, host, pid, state, began)
                                 VALUES ('overseer', ?, 'overseer', ?, ?, ?, 'up', ?)
                                 ON CONFLICT(launch, staff) DO UPDATE SET seq = excluded.seq, host = excluded.host,
                                   pid = excluded.pid, state = 'up', began = excluded.began""",
                              (self.attempt, self.seq, socket.gethostname(), os.getpid(), self.now()))
        self.desk = wire.socket(self.context, zmq.ROUTER)
        self.desk.bind(self.desk_at)
        self.beats = wire.socket(self.context, zmq.PULL)
        self.beats.bind(self.beats_at)
        self._desk = zmq.Socket.shadow(self.desk.underlying)      # a turn's reads and sends, never waiting
        self._beats = zmq.Socket.shadow(self.beats.underlying)
        self.write_endpoint()
        self.publish(force=True)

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
            self.publisher.publish()
            self.published_at = time.monotonic()

    # ── Recovery (02) ────────────────────────────────────────────────────────────────────────────────────────

    def _complete(self, spec) -> bool | None:
        """Whether a task's unit holds its identity on disk; None for a task with no `.complete` (an internal one)."""
        if spec.kind != "chain":
            return None
        from core.execution import point
        from core.execution.worker import planned_run
        from core.tools import record
        unit = point.unit_of(planned_run(self.record), spec)
        return None if unit is None else record.is_complete(unit)

    def reconcile(self) -> None:
        """02's four steps, inside the caller's transaction."""
        rows = self.conn.execute("SELECT task, name, state, fence, spec FROM tasks ORDER BY task").fetchall()
        for task, name, state, fence, blob in rows:
            if state in ("spared", "cancelled") or (state == "failed"):
                continue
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
        self._ready_all()

    # ── the loop ─────────────────────────────────────────────────────────────────────────────────────────────

    async def serve(self) -> None:
        """Turns until `stop()`; then the working copy published."""
        poller = zmq.asyncio.Poller()
        poller.register(self.desk, zmq.POLLIN)
        poller.register(self.beats, zmq.POLLIN)
        try:
            while not self.stopped:
                await poller.poll(timeout=self._timeout_ms())
                self.turn()
                self.flush()
                self.publish()
        finally:
            self.publish(force=True)

    def stop(self) -> None:
        self.stopped = True

    def close(self) -> None:
        self.desk.close()
        self.beats.close()
        self.log.close()
        self.conn.close()
        if self._lock_fd is not None:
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
            self._serve_parked()

    def flush(self) -> None:
        """The replies and down messages queued, sent after their turn's commit (a ROUTER's send never waits)."""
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
        least = self.conn.execute("SELECT min(cores) FROM tasks WHERE place = 'foremen'").fetchone()[0]
        settings = {**self.settings, "id_widths": widths, "min_cores": least or 1, "level": self.level,
                    "packaging": self.packaging, "attempt": self.attempt}
        return wire.Welcome(who=who, settings=settings, keep=keep, abandon=abandon)

    def _number(self, widths: dict) -> str:
        """A new foreman's number (01 § Names): one past the attempt's highest, from 1; never reused."""
        taken = [int(s[1:]) for (s,) in self.conn.execute(
            "SELECT staff FROM staff WHERE launch = ? AND kind = 'foreman'", (self.attempt,)) if s[1:].isdigit()]
        return f"f{max([0, *taken]) + 1:0{int(widths.get('foreman', 2))}d}"

    def _on_Want(self, body: wire.Want, sender: str, ident: bytes):
        self.parked = [p for p in self.parked if p.sender != sender]        # a repeat replaces the first
        self.parked.append(Parked(ident, sender, body.cores, self.now()))
        return None                                    # served by `_serve_parked`, in this turn or a later one

    def _on_Started(self, body: wire.Started, sender: str, ident: bytes):
        row = self._task(body.task)
        if row is not None and row["fence"] == body.fence and row["state"] == "leased":
            workdb.transition(self.conn, row["task"], "running", body.fence)
        return wire.Ack()

    def _on_Busy(self, body: wire.Busy, sender: str, ident: bytes):
        row = self._task(body.task)
        if row is not None and row["fence"] == body.fence and row["state"] in ("leased", "running"):
            self._end_try(row["task"], body.fence, "busy", "busy")
            workdb.transition(self.conn, row["task"], "ready", body.fence, cause=workdb.BUSY,
                              not_before=self.now() + int(float(self.settings["busy_wait"]) * 1000))
            self.log.log(1, "task.busy", task=body.task, fence=body.fence, observed_by=sender, key=body.key)
        return wire.Ack()

    def _on_Commit(self, body: wire.Commit, sender: str, ident: bytes):
        row = self._task(body.task)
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
        row = self._task(body.task)
        if row is None or row["fence"] != body.fence or row["state"] not in ("leased", "running", "committing"):
            return wire.Ack()
        if row["state"] == "leased":
            workdb.transition(self.conn, row["task"], "running", body.fence)
        cause = body.outcome.cause if body.outcome.cause in workdb.OWN else "failed"
        self.conn.execute("UPDATE tasks SET outcome = ? WHERE task = ?", (encode(body.outcome), row["task"]))
        self._end_try(row["task"], body.fence, "failed", cause, body.outcome)
        reached = workdb.transition(self.conn, row["task"], "ready", body.fence, cause=cause)
        if reached == "failed":
            self.log.log(3, "task.failed", task=body.task, fence=body.fence, tool=body.outcome.blamed, cause=cause,
                         exit=_exit_of(body.outcome))
            self._failed(row, cause)
        else:
            tries, max_tries = self.conn.execute("SELECT tries, max_tries FROM tasks WHERE task = ?",
                                                (row["task"],)).fetchone()
            self.log.log(2, "task.retry", task=body.task, fence=body.fence, tries=tries, max_tries=max_tries, cause=cause)
        return wire.Ack()

    def _on_Cancelled(self, body: wire.Cancelled, sender: str, ident: bytes):
        row = self._task(body.task)
        if row is not None and row["fence"] == body.fence and row["state"] in ("leased", "running"):
            self._end_try(row["task"], body.fence, "cancelled", None)
            workdb.transition(self.conn, row["task"], "cancelled", body.fence)
        return wire.Ack()

    def _on_Requeue(self, body: wire.Requeue, sender: str, ident: bytes):
        row = self._task(body.task)
        if row is not None and row["fence"] == body.fence and row["state"] in ("leased", "running", "committing"):
            self._end_try(row["task"], body.fence, "requeued", body.cause)
            workdb.transition(self.conn, row["task"], "ready", body.fence, cause=body.cause)
        return wire.Ack()

    def _on_Bye(self, body: wire.Bye, sender: str, ident: bytes):
        self.parked = [p for p in self.parked if p.sender != sender]
        self.conn.execute("UPDATE staff SET state = 'gone', ended = ? WHERE launch = ? AND staff = ?",
                          (self.now(), self.attempt, sender))
        return None

    # ── beats, leases, the parked wants ──────────────────────────────────────────────────────────────────────

    def _beat(self, beat) -> None:
        if isinstance(beat, wire.ForemanBeat):
            self.conn.execute("UPDATE staff SET last_heard = ?, slots = ? WHERE launch = ? AND staff = ?",
                              (self.now(), beat.slots, self.attempt, beat.who))
            for one in beat.workers:
                self._beat(one)
            return
        if isinstance(beat, wire.WorkerBeat) and beat.task:
            row = self._task(beat.task)
            if row is not None and row["fence"] == beat.fence:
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

    def _serve_parked(self) -> None:
        waiting, self.parked = self.parked, []
        for want in waiting:
            task = order.pick(self.conn, want.cores, self.now(), order=self.settings["order"], places=self.places)
            if task is not None:
                self._reply(want.ident, self._lease(task, want.sender), want.sender)
            elif not self._pending():
                self._reply(want.ident, wire.NoWork(retry_after_s=float(self.settings["beat_max"])), want.sender)
            else:
                self.parked.append(want)

    def _pending(self) -> bool:
        """Whether any task may yet be handed out: one blocked, ready or held."""
        return bool(self.conn.execute("SELECT count(*) FROM tasks WHERE state IN "
                                      "('blocked','ready','leased','running','committing','suspect')").fetchone()[0])

    def _lease(self, task: int, holder: str) -> wire.Assign:
        name, fence, blob = self.conn.execute("SELECT name, fence, spec FROM tasks WHERE task = ?", (task,)).fetchone()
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
        self._ready_all()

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

    def _ready_all(self) -> None:
        """Every blocked task whose needs are done (a merge: at its quorum) made ready."""
        for task, fence in self.conn.execute("SELECT task, fence FROM tasks WHERE state = 'blocked' ORDER BY task"
                                             ).fetchall():
            with contextlib.suppress(HeimdallError):
                workdb.transition(self.conn, task, "ready", fence)

    def _failed(self, row: dict, cause: str) -> None:
        """A task failed for good: its point failed when it can no longer complete, and what needs it failed."""
        point = row["point"]
        if point is not None and row["shard"] is not None:
            quorum_, shards, lost = self.conn.execute(
                """SELECT quorum, shards, (SELECT count(*) FROM tasks WHERE point = points.point AND stage = 'points'
                                            AND state IN ('failed','cancelled'))
                   FROM points WHERE point = ?""", (point,)).fetchone()
            if shards - lost >= quorum_:
                return                                  # its spares may yet make the quorum
        if point is not None:
            self.conn.execute("UPDATE points SET state = 'failed' WHERE point = ?", (point,))
            self.log.log(3, "point.failed", task=row["name"], point=point, cause=cause)
        failing = [row["task"]]
        while failing:
            need = failing.pop()
            for task, name, fence in self.conn.execute(
                    """SELECT t.task, t.name, t.fence FROM deps JOIN tasks t ON t.task = deps.task
                       WHERE deps.needs = ? AND t.state IN ('blocked','ready')""", (need,)).fetchall():
                workdb.transition(self.conn, task, "failed", fence, cause="upstream")
                failing.append(task)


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
