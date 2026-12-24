"""The foreman (rank 5, round 62 P6b; design 31 · 01 § The foreman, 04 § Beats): one asyncio process, or `f00` inside
the overseer, between the overseer and its workers. Slurm's parts (walltime, `sacct`) are round 63's.

- **Joins**: reads `live/endpoint` (or is given the overseer's endpoints, as `f00` is), says `Hello` with the tasks it
  still runs, and takes `Welcome`'s number, id widths, settings and keep and abandon lists.
- **Spawns** a fixed number of workers (round 63 P0d, V663), each running one task at a time: `slots` when given (a
  Slurm foreman's `--slots`, `sizing.slots` of its job's CPUs), else `Welcome`'s (`f00`'s `[local] workers`).
  Processes by `forkserver` (`[runs] workers = "process"`) or coroutines on `inproc://` (`"inline"`), each
  `w_<NN>_<MMM>` padded to the widths.
- **Brokers**: a waiting worker's `Want` goes up, one at a time (no prefetch); any other request goes up unchanged
  (its envelope names the worker); a reply comes down to the worker its `to` names; an unasked `Cancel` to the worker
  holding the task.
- **Beats**: its workers' beats folded into a `ForemanBeat`, sent by 04's throttle (`Throttle`).
- **Respawns** a dead worker in its slot (its log's next part), at most `[runs] respawn` times, then closes the slot
  (`worker.slot_closed`); the dead worker's task goes back with `Requeue` (cause `worker`, no try).
- **Loses the overseer**: keeps its tasks running and holds every request without a reply; re-reads `live/endpoint`
  each `beat_max`, and on a new `seq` says `Hello` again and sends what it held. After `orphan_after` unheard, it
  quits its workers and fails `foreman.orphaned` (exit 3).

- **Walltime** (Slurm, round 63 P7c; F3): on `SIGUSR1` (`--signal=B:USR1@<stop_before>`), or when
  `SLURM_JOB_END_TIME − now < stop_before`, it wants no more. A running task whose ETA fits the time left runs on; one
  that does not is cancelled here and sent back with `Requeue` (cause `requeued`, no try), after a `Leaving`, so the
  overseer gives none of it back here; one that is committing is let finish. Then its workers drain,
  and it says `Bye` and exits 0.

- **Writes** `live/foremen/<who>.state` (02's `ForemanState`) each `state_every` when it moved, and once more as it
  ends, before its `Bye`: the overseer moves the folder into `logs/<attempt>/state/` once every foreman has left."""

from __future__ import annotations

import asyncio
import multiprocessing
import os
import socket
import time
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import zmq
import zmq.asyncio

from core.execution import measures, wire
from core.execution import settings as runs_settings
from core.execution.worker import Worker
from core.logging import state as statemod
from core.logging.rate import Bema, summed, task_eta
from core.logging.stream import Stream
from core.primitives.errors import HeimdallError

ORPHANED = 3                                       # its exit code
BYE_WAIT = 2.0                                     # seconds a worker that exited 0 has for its Bye to be read


class Throttle:
    """04 § Beats, at the sender: a beat when `beat_max` has passed, or on a change once `beat_min` has; a change
    inside `beat_min` schedules one trailing beat at `last + beat_min`, which carries the newest state (`send` reads
    it when it runs). `later(delay, fn)`: the loop's `call_later` (a test's own scheduler)."""

    def __init__(self, beat_min: float, beat_max: float, send: Callable[[], None], *,
                 clock: Callable[[], float] = time.monotonic, later: Callable | None = None):
        self.beat_min, self.beat_max, self.send = float(beat_min), float(beat_max), send
        self.clock, self.later = clock, later
        self.last = float("-inf")
        self.pending = None
        self.sent = 0
        self.stopped = False

    def stop(self) -> None:
        """No beat from here on: the sockets close, and with them goes the trailing one."""
        self.stopped = True
        if self.pending is not None:
            self.pending.cancel()
            self.pending = None

    def changed(self) -> None:
        if self.stopped:
            return
        now = self.clock()
        if now - self.last >= self.beat_min:
            self._send()
        elif self.pending is None:
            later = self.later or asyncio.get_running_loop().call_later
            self.pending = later(self.last + self.beat_min - now, self._trail)

    def tick(self) -> None:
        if not self.stopped and self.clock() - self.last >= self.beat_max:
            self._send()

    def _trail(self) -> None:
        self.pending = None
        self._send()

    def _send(self) -> None:
        if self.pending is not None:
            self.pending.cancel()
            self.pending = None
        self.last = self.clock()
        self.sent += 1
        self.send()


@dataclass
class Slot:
    """A worker's place: its number, id, log part and respawns; its process or coroutine; the task it holds; its
    latest beat; its request without a reply (the envelope's bytes, and when it went)."""
    number: int
    who: str
    part: int = 1
    respawns: int = 0
    process: object = None
    task: tuple[str, int] | None = None
    beat: wire.WorkerBeat | None = None
    wanting: bool = False                          # its Want waits for an Assign
    outstanding: bytes | None = None               # any other request without a reply
    asked: wire.Message | None = None
    sent_at: float = 0.0
    sender: wire.Sender | None = None              # its Wants, said up by the foreman
    ended: bool = False                            # said Bye, or its slot closed
    closed: bool = False
    committing: bool = False                       # its Commit went up: what ends the task is on its way
    began: float | None = None                     # when its task was given to it here (monotonic)
    tool_rates: dict[str, Bema] = field(default_factory=dict)   # its task's tools' rates, from its beats
    returned: tuple[str, int] | None = None        # the task handed back as the foreman leaves, until its worker lets go


def start_server() -> None:
    """The server every process worker is forked from, with the environment it is started in. Its first worker would
    start it; an overseer does so before it plans the Run again in a thread, which holds $HEIMDALL_CONFIGS at the Run's
    own configs/ for the whole process."""
    from multiprocessing import forkserver
    forkserver.ensure_running()


def _worker_process(who: str, desk: str, beats: str, run: str, record: str, cores: int, level: int, packaging: str,
                    settings: dict, part: int, foreman_pid: int) -> None:
    """A process worker's body, started by `forkserver`; it quits when its foreman's process is gone."""
    worker = Worker(who, desk=desk, beats=beats, run=run, record=Path(record), cores=cores, level=level,
                    packaging=packaging, settings=settings, part=part, foreman_pid=foreman_pid)
    raise SystemExit(asyncio.run(worker.serve()))


def read_endpoint(record: Path) -> dict | None:
    """`live/endpoint` as a table, or None while there is none."""
    try:
        return tomllib.loads((Path(record) / "live" / "endpoint").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class Foreman:
    """`record`: the Run's records folder. `who`: `f00` for the overseer's own, else "" (the overseer numbers it).
    `up`: the overseer's (desk, beats) when given (`f00`'s `inproc://`), else read from `live/endpoint`. `cores`: its
    usable cores (the machine's by default), shared among its workers. `slots`: its workers (P0d; None: `Welcome`'s).
    `workers`: `"process"` or `"inline"`, over `[runs] workers`. `rundir`: where its `ipc://` endpoints live (the
    Run's rundir by default)."""

    def __init__(self, record: Path, *, who: str = "", job: str = "", cores: int | None = None,
                 workers: str | None = None, settings: dict | None = None, context=None, rundir: Path | None = None,
                 up: tuple[str, str] | None = None, slots: int | None = None, stage: str = "",
                 stop_before: float | None = None, secure: bool = False):
        self.record = Path(record)
        self.who, self.job = who, job
        self.cores = cores or len(os.sched_getaffinity(0))
        self.count = slots
        self.stage, self.stop_before = stage, stop_before
        self.secure = secure
        self.walltime_said = False
        self.leaving = ""                              # why it leaves, once it does
        self.unstarted: Exception | None = None        # why a worker could not be started
        self.settings = {**runs_settings.runs(), **(settings or {})}
        self.kind = workers or self.settings["workers"]
        if self.kind not in ("process", "inline"):
            raise HeimdallError(f"[runs] workers = {self.kind!r}: one of \"process\", \"inline\"")
        self.context = context or zmq.asyncio.Context.instance()
        self.rundir, self.given_up = rundir, up
        self.slots: list[Slot] = []
        self.seq: int | None = None                # the endpoint's seq it joined
        self.endpoint: dict | None = None
        self.joined = False
        self.heard = time.monotonic()              # the overseer last heard
        self.lost_since: float | None = None
        self.ending = False
        self.code = 0
        self.welcome: wire.Welcome | None = None
        self.watchers: list[Callable[[str, str, wire.Message], None]] = []
        self.log: Stream | None = None
        self._done = asyncio.Event()
        self.asking: Slot | None = None                # the one slot whose Want is up (01: no prefetch)
        self.rates: dict[str, Bema] = {}               # a running task's rate, from its beats
        self.finished = self.tries_failed = 0          # the tasks its workers committed, the tries that failed
        self.state_file: statemod.StateFile | None = None

    # ── joining ──────────────────────────────────────────────────────────────────────────────────────────────

    def _connect(self) -> None:
        if self.given_up is not None:
            desk, beats = self.given_up
        else:
            desk, beats = self.endpoint["desk"], self.endpoint["beats"]
        self.up = wire.socket(self.context, zmq.DEALER)
        self.up_beats = wire.socket(self.context, zmq.PUSH)
        if self.secure or desk.startswith("tcp://"):   # a Slurm launch: the Run's CURVE client (P7b)
            from core.execution import keys
            keys.client(self.up, self.record)
            keys.client(self.up_beats, self.record)
        self.up.connect(desk)
        self.up_beats.connect(beats)
        self._up_now = zmq.Socket.shadow(self.up.underlying)           # sends that never wait
        self._beats_now = zmq.Socket.shadow(self.up_beats.underlying)

    def _disconnect(self) -> None:
        for sock in (self.up, self.up_beats):
            sock.setsockopt(zmq.LINGER, 0)             # what was queued for the lost overseer goes with it
            sock.close()

    async def _hello(self) -> wire.Welcome:
        """`Hello` with the tasks its workers hold, until `Welcome` (each `lost_after` the endpoint read again)."""
        running = [s.task for s in self.slots if s.task is not None]
        hello = wire.Hello(who=self.who, job=self.job, host=socket.gethostname(), pid=os.getpid(), cores=self.cores,
                           slots=len(self.slots), running=running)
        sender = wire.Sender(self.run, self.who or f"?{os.getpid()}")
        await self.up.send(sender.wrap(hello))
        while True:
            if await self.up.poll(int(float(self.settings["lost_after"]) * 1000)):
                body = wire.decode(await self.up.recv()).body
                if isinstance(body, wire.Welcome):
                    return body
                continue                               # a stale reply to the last overseer's request
            if self._orphaned():
                raise _Orphaned()
            if self.given_up is None:
                found = read_endpoint(self.record)
                if found is not None and found.get("seq") != self.seq:
                    self.endpoint, self.seq = found, found.get("seq")
                    self._disconnect()
                    self._connect()
                    await self.up.send(sender.wrap(hello))

    async def _join(self) -> None:
        if self.given_up is None:
            began = time.monotonic()
            while (found := read_endpoint(self.record)) is None:
                if time.monotonic() - began > float(self.settings["orphan_after"]):
                    raise _Orphaned()
                await asyncio.sleep(float(self.settings["beat_max"]))
            self.endpoint, self.seq = found, found.get("seq")
            self.run = found["run"]
            self.lost_since = time.monotonic()         # until it answers: the endpoint may be a gone overseer's
        self._connect()
        welcome = await self._hello()
        self._welcomed(welcome)

    def _welcomed(self, welcome: wire.Welcome) -> None:
        self.welcome, self.who = welcome, welcome.who
        self.settings = {**self.settings, **{k: v for k, v in welcome.settings.items()
                                              if k not in ("id_widths", "slots", "level", "packaging",
                                                           "attempt")}}
        self.widths = welcome.settings.get("id_widths") or {"foreman": 2, "worker": 3}
        if self.count is None:
            self.count = int(welcome.settings.get("slots") or self.cores)
        self.level = int(welcome.settings.get("level", 2))
        self.packaging = welcome.settings.get("packaging", "normal")
        self.attempt = int(welcome.settings.get("attempt", 1))
        self.sender = wire.Sender(self.run, self.who)
        self.joined, self.heard, self.lost_since = True, time.monotonic(), None
        for slot in self.slots:                        # what the overseer gave up: stopped here too
            if slot.task is not None and slot.task[0] in welcome.abandon:
                self._down(slot, wire.Cancel(task=slot.task[0], fence=slot.task[1], why="abandoned"))

    # ── the run ──────────────────────────────────────────────────────────────────────────────────────────────

    async def serve(self, run: str | None = None) -> int:
        """Until its workers have all said `Bye` (after `Quit` or `Drain`) or it is orphaned; its exit code."""
        self.run = run or ""
        try:
            await self._join()
        except _Orphaned:
            return ORPHANED
        logs = self.record / "logs" / f"{self.attempt:03d}" / "staff" / self.who
        logs.mkdir(parents=True, exist_ok=True)
        self.log = Stream(logs / "foreman.avro", staff=self.who, level=self.level, packaging=self.packaging,
                          metadata={"run": self.run, "attempt": self.attempt, "host": socket.gethostname(),
                                    "pid": os.getpid(), "job": self.job})
        self._bind()
        self.throttle = Throttle(self.settings["beat_min"], self.settings["beat_max"], self._beat_up)
        self.slots = [Slot(n, self.worker_id(n)) for n in range(1, max(int(self.count), 1) + 1)]
        self.state_file = statemod.StateFile(self.record / "live" / "foremen" / f"{self.who}.state")
        self._loops = {f.__name__: asyncio.ensure_future(f())
                       for f in (self._start_all, self._from_up, self._from_workers, self._beats_in, self._watch, self._states)}
        try:
            await self._done.wait()
            if self.unstarted is not None:
                raise self.unstarted
        finally:
            for loop in self._loops.values():
                loop.cancel()
            await asyncio.gather(*self._loops.values(), return_exceptions=True)
            self._close()
        return self.code

    def worker_id(self, number: int) -> str:
        return f"w_{self.who[1:]}_{number:0{int(self.widths.get('worker', 3))}d}"

    def _bind(self) -> None:
        if self.kind == "inline":
            base = f"inproc://{self.who}-{id(self)}"
            self.desk_at, self.beats_at = f"{base}.desk", f"{base}.beats"
        else:
            from core.execution.overseer import rundir
            folder = Path(self.rundir) if self.rundir else rundir(self.run)
            base = f"ipc://{folder}/{self.who}.{self.attempt}"           # an attempt's own: never a leftover's
            self.desk_at, self.beats_at = f"{base}.desk", f"{base}.beats"
        self.desk = wire.socket(self.context, zmq.ROUTER)
        self.desk.bind(self.desk_at)
        self._desk_now = zmq.Socket.shadow(self.desk.underlying)
        self.beats = wire.socket(self.context, zmq.PULL)
        self.beats.bind(self.beats_at)

    def _close(self) -> None:
        """Its last state and its `Bye` first, so the overseer's end need not wait on a process's exit; then its
        worker processes reaped, all within one `kill_grace`, the rest killed."""
        if self.state_file is not None:
            with _quiet():
                self._write_state(self.snapshot(ended=True))
        with _quiet():
            self._send_up(wire.Bye(reason="orphaned" if self.code == ORPHANED else "ended"))
        deadline = time.monotonic() + float(self.settings["kill_grace"])
        for slot in self.slots:
            if self.kind == "process" and slot.process is not None:
                with _quiet():
                    asyncio.get_event_loop().remove_reader(slot.process.sentinel)
                slot.process.join(timeout=max(deadline - time.monotonic(), 0))
                if slot.process.is_alive():
                    slot.process.kill()
                    slot.process.join()
        self.throttle.stop()
        for sock in (self.desk, self.beats, self.up, self.up_beats):
            sock.close()
        if self.log is not None:
            self.log.close()

    # ── workers ──────────────────────────────────────────────────────────────────────────────────────────────

    async def _start_all(self) -> None:
        """Its workers, one after another, `start_every` apart; none once it was told to end."""
        for number, slot in enumerate(self.slots):
            if number and not self.ending:
                await asyncio.sleep(float(self.settings["start_every"]))
            if self.ending:
                slot.ended = slot.closed = True
                continue
            try:
                self._spawn(slot)
            except Exception as error:                 # no process to be had: `serve` ends with it
                self.unstarted = error
                self._done.set()
                return
        if self.ending:
            self._check_end()

    def _spawn(self, slot: Slot) -> None:
        cores = max(self.cores // len(self.slots), 1)
        args = (slot.who, self.desk_at, self.beats_at, self.run, str(self.record), cores, self.level,
                self.packaging, dict(self.settings), slot.part)
        if self.kind == "process":
            args += (os.getpid(),)
            process = multiprocessing.get_context("forkserver").Process(target=_worker_process, args=args,
                                                                        name=slot.who)
            process.start()
            slot.process = process
            asyncio.get_running_loop().add_reader(process.sentinel, self._died, slot, process)
        else:
            worker = Worker(slot.who, desk=self.desk_at, beats=self.beats_at, run=self.run, record=self.record,
                            context=self.context, settings=dict(self.settings), level=self.level,
                            packaging=self.packaging, cores=cores, part=slot.part)
            task = asyncio.ensure_future(worker.serve())
            slot.process = task
            task.add_done_callback(lambda t, s=slot: self._inline_ended(s, t))

    def _inline_ended(self, slot: Slot, task: asyncio.Task) -> None:
        """An inline worker's coroutine returned (it said `Bye`) or raised (it died)."""
        if task.cancelled():
            return
        if task.exception() is None:
            slot.ended = True
            self._check_end()
            return
        self._lost_worker(slot, f"raised {task.exception()!r}")

    def _died(self, slot: Slot, process) -> None:
        asyncio.get_running_loop().remove_reader(process.sentinel)
        process.join()
        if slot.ended:                                 # it said Bye: its end, not a death
            return
        code = process.exitcode
        if code == 0:                                  # it left by itself: its Bye may still be on its way
            asyncio.get_running_loop().call_later(BYE_WAIT, self._no_bye, slot, process)
            return
        self._lost_worker(slot, f"signal {-code}" if code is not None and code < 0 else f"exit {code}")

    def _no_bye(self, slot: Slot, process) -> None:
        """`BYE_WAIT` after an exit 0: a death when its `Bye` has not come."""
        if not slot.ended and slot.process is process and not self._done.is_set():
            self._lost_worker(slot, "exit 0")

    def _lost_worker(self, slot: Slot, how: str) -> None:
        """A worker gone without `Bye`: its task back to the overseer (cause `worker`), the slot respawned or closed."""
        self.log.log(5, "worker.died", observed_by=self.who, how=how, worker=slot.who,
                     task=slot.task[0] if slot.task else None, fence=slot.task[1] if slot.task else None)
        if slot.task is not None:
            self._send_up(wire.Requeue(task=slot.task[0], fence=slot.task[1], cause="worker"))
        slot.task, slot.outstanding, slot.asked, slot.beat = None, None, None, None
        slot.committing = False
        self._unwant(slot)
        if self.joined:                                # its Want, if the overseer holds one, dropped
            self._now_up(wire.Sender(self.run, slot.who).wrap(wire.Bye(reason="died")))
        self._ask()
        if self.ending or slot.respawns >= int(self.settings["respawn"]):
            slot.closed = slot.ended = True
            if not self.ending:
                self.log.log(4, "worker.slot_closed", observed_by=self.who, worker=slot.who,
                             reason=f"died {slot.respawns + 1} times")
            self._check_end()
            return
        slot.respawns += 1
        slot.part += 1
        self._spawn(slot)

    def _check_end(self) -> None:
        if self.slots and all(s.ended for s in self.slots):
            self._done.set()

    def slot_of(self, who: str) -> Slot | None:
        return next((s for s in self.slots if s.who == who), None)

    # ── brokering ────────────────────────────────────────────────────────────────────────────────────────────

    def _notify(self, direction: str, who: str, body: wire.Message) -> None:
        for watcher in self.watchers:
            watcher(direction, who, body)

    def _send_up(self, body: wire.Message) -> None:
        if self.joined:
            self._now_up(self.sender.wrap(body))

    def _now_up(self, data: bytes) -> None:
        try:
            self._up_now.send(data, zmq.NOBLOCK)
        finally:
            _rearm(self.up)

    async def _from_workers(self) -> None:
        while True:
            ident, data = await self.desk.recv_multipart()
            envelope = wire.decode(data)
            slot = self.slot_of(ident.decode())
            if slot is None:
                continue
            body = envelope.body
            self._notify("up", slot.who, body)
            if isinstance(body, wire.Bye):             # a task still in its slot is requeued by the overseer
                slot.ended = True
                slot.task = slot.outstanding = slot.asked = None
                self._unwant(slot)
                if self.joined:
                    await self.up.send(data)               # the overseer drops a Want it holds for this worker
                self._check_end()
                continue
            if isinstance(body, wire.Want):
                if self.ending:                        # it joined, or its task ended, after its foreman was told to end
                    self._down(slot, wire.Drain(why="its foreman ends"))
                    continue
                slot.wanting = True
                self._ask()
                continue
            if isinstance(body, (wire.Committed, wire.Failed, wire.Cancelled, wire.Busy)):
                if slot.task is not None:
                    self.finished += isinstance(body, wire.Committed)
                    self.tries_failed += isinstance(body, wire.Failed)
                self._release(slot)
            elif isinstance(body, wire.Commit):
                slot.committing = True
            if isinstance(body, wire.Cancelled) and slot.returned == (body.task, body.fence):
                # handed back, not cancelled: said again, since an overseer gone meanwhile never heard the first
                body = wire.Requeue(task=body.task, fence=body.fence, cause="requeued")
                slot.sender = slot.sender or wire.Sender(self.run, slot.who)
                data = slot.sender.wrap(body)
            slot.outstanding, slot.asked, slot.sent_at = data, body, time.monotonic()
            if self.joined:
                await self.up.send(data)

    async def _from_up(self) -> None:
        while True:
            data = await self.up.recv()
            self.heard, self.lost_since = time.monotonic(), None
            envelope = wire.decode(data)
            body = envelope.body
            if isinstance(body, wire.Quit):
                self.ending = True
                for slot in self.slots:
                    if not slot.ended:
                        self._down(slot, body)
                continue
            if isinstance(body, (wire.Drain, wire.Pause, wire.Resume)):
                for slot in self.slots:
                    if not slot.ended:
                        self._down(slot, body)
                self.ending = self.ending or isinstance(body, wire.Drain)
                continue
            slot = self.slot_of(envelope.to)
            if slot is None:
                if isinstance(body, wire.Cancel):      # by its task, when the overseer named the foreman
                    slot = next((s for s in self.slots if s.task == (body.task, body.fence)), None)
                if slot is None:
                    continue                           # its own Ack (a Requeue's), or a worker gone since
            if isinstance(body, wire.UNASKED):
                self._down(slot, body)
                continue
            if isinstance(body, (wire.Assign, wire.NoWork)):
                if not slot.wanting:
                    if isinstance(body, wire.Assign):  # given to a worker that died meanwhile: back, at no try
                        self._send_up(wire.Requeue(task=body.task, fence=body.fence, cause="worker"))
                    continue
                self._unwant(slot)
                if isinstance(body, wire.Assign):
                    slot.task, slot.began, slot.tool_rates = (body.task, body.fence), time.monotonic(), {}
                self._down(slot, body, data)
                self._ask()
                continue
            if slot.outstanding is None:
                continue                               # a second answer to a request resent across a change
            if isinstance(body, wire.CommitDenied):
                self._release(slot)
            slot.outstanding, slot.asked = None, None
            self._down(slot, body, data)

    # ── asking for work: one Want at a time ───────────────────────────────────────────────────────────────────

    def _ask(self) -> None:
        """The first waiting worker's `Want` up, while no other's is (01: no prefetch). A worker runs one task, whatever
        its cores (P0d): the workers were counted for the costliest task."""
        if not self.joined or self.ending:
            return
        if self.asking is not None and not self.asking.wanting:
            self.asking = None
        if self.asking is not None:
            return
        slot = next((s for s in self.slots if s.wanting and not s.ended), None)
        if slot is None:
            return
        self.asking = slot
        slot.sender = slot.sender or wire.Sender(self.run, slot.who)
        self._now_up(slot.sender.wrap(wire.Want()))

    def _unwant(self, slot: Slot) -> None:
        slot.wanting = False
        if self.asking is slot:
            self.asking = None

    def _release(self, slot: Slot) -> None:
        """Its task ended: the worker is free."""
        slot.task, slot.committing = None, False
        self._ask()

    def _down(self, slot: Slot, body: wire.Message, data: bytes | None = None) -> None:
        self._notify("down", slot.who, body)
        try:
            self._desk_now.send_multipart([slot.who.encode(), data or self.sender.wrap(body, to=slot.who)], zmq.NOBLOCK)
        finally:
            _rearm(self.desk)

    def walltime(self) -> None:
        """The job's time is nearly out (F3): no more work; a task whose ETA does not fit the time left is cancelled
        and requeued (no try); the workers drain, then the foreman ends."""
        if self.walltime_said or not self.joined:
            return
        left = time_left()
        left = left if left is not None else float(self.stop_before or 0)
        requeued = self._hand_back(left, "walltime")
        if self.log is not None:
            self.log.log(2, "foreman.walltime", observed_by=self.who, requeued=requeued, left_s=round(left, 1))

    def leave(self) -> None:
        """Slurm's SIGTERM (a `scancel`, a preemption, the time limit): SIGKILL is seconds away, and the Run goes on
        without this job, so every task it holds is requeued (no try), whatever its ETA."""
        if not self.joined:                            # nothing held yet
            self.quit()
            return
        requeued = self._hand_back(0.0, "its job was ended")
        if self.log is not None:
            self.log.log(2, "foreman.told_to_go", observed_by=self.who, requeued=requeued)

    def _hand_back(self, left: float, why: str) -> int:
        """No more work, which the overseer hears first; each task that does not fit `left` seconds cancelled and
        requeued, but one that is committing; the workers drained."""
        self.walltime_said, self.ending, self.leaving = True, True, why
        self._send_up(wire.Leaving(why=why))
        requeued = 0
        for slot in self.slots:
            if slot.task is None or slot.ended or slot.committing:
                continue
            name, fence = slot.task
            beat = slot.beat if slot.beat is not None and slot.beat.task == name else None
            eta = None
            if beat is not None and name in self.rates:
                totals = [t.total for t in beat.tools if t.total]
                eta = task_eta(measures.done(beat) or 0, min(totals) if totals else None, self.rates[name].rate()).seconds
            if eta is not None and eta < left:
                continue                               # it fits: it runs on
            slot.returned = slot.task
            self._send_up(wire.Requeue(task=name, fence=fence, cause="requeued"))
            self._down(slot, wire.Cancel(task=name, fence=fence, why=why))
            requeued += 1
        for slot in self.slots:
            if not slot.ended:
                self._down(slot, wire.Drain(why=why))
        return requeued

    def quit(self) -> None:
        """Its workers told `Quit`; it ends when each has said `Bye`."""
        self.ending = True
        for slot in self.slots:
            if not slot.ended:
                self._down(slot, wire.Quit())

    # ── beats ────────────────────────────────────────────────────────────────────────────────────────────────

    async def _beats_in(self) -> None:
        while True:
            body = wire.decode(await self.beats.recv()).body
            if isinstance(body, wire.WorkerBeat) and (slot := self.slot_of(body.who)) is not None:
                slot.beat = body
                if body.task and (counted := measures.done(body)) is not None:
                    self.rates.setdefault(body.task, self._bema()).add(time.monotonic(), counted)
                if slot.task is not None and slot.task[0] == body.task:
                    for tool in body.tools:
                        if tool.count is not None:
                            slot.tool_rates.setdefault(tool.tag, self._bema()).add(time.monotonic(), tool.count)
                self.throttle.changed()

    def _bema(self) -> Bema:
        return Bema(float(self.settings["rate_alpha"]), float(self.settings["beat_max"]), int(self.settings["rate_min_samples"]))

    def state(self) -> wire.ForemanBeat:
        live = [s for s in self.slots if not s.closed]
        return wire.ForemanBeat(who=self.who, state="draining" if self.ending else "working", slots=len(live),
                                busy=sum(1 for s in live if s.task is not None),
                                workers=[s.beat for s in live if s.beat is not None])

    async def _states(self) -> None:
        while True:
            self._write_state(self.snapshot())
            await asyncio.sleep(float(self.settings["state_every"]))

    def _write_state(self, state: statemod.ForemanState) -> None:
        """Its `.state`, while the Run has an endpoint: once its overseer has kept `live/`'s files, a late write would
        make the watcher take an ended Run for a live one."""
        if (self.record / "live" / "endpoint").exists():
            self.state_file.write(state)

    def snapshot(self, *, ended: bool = False) -> statemod.ForemanState:
        """02's `ForemanState`: its slots and each worker's beat, progress and rate."""
        workers, rates = [], []
        for slot in self.slots:
            beat = slot.beat if slot.task is not None else None
            rate = self.rates[beat.task].rate() if beat is not None and beat.task in self.rates else None
            if rate is not None:
                rates.append(rate)
            workers.append(statemod.WorkerRow(
                worker=slot.who, pid=getattr(slot.process, "pid", None),
                state="dead" if slot.closed else beat.phase if beat is not None else "idle",
                task=slot.task[0] if slot.task else None, fence=slot.task[1] if slot.task else None,
                elapsed_s=time.monotonic() - slot.began if slot.task is not None and slot.began is not None else None,
                progress=measures.progress(beat, None) if beat is not None else None, rate=rate,
                tools=[self._tool_row(slot, beat.group, t) for t in beat.tools] if beat is not None else []))
        live = [s for s in self.slots if not s.closed]
        return statemod.ForemanState(
            foreman=self.who, job=self.job or None, host=socket.gethostname(), pid=os.getpid(), cores=self.cores,
            slots=len(live), state="ended" if ended else "draining" if self.ending else "working",
            overseer_heard_age_s=round(time.monotonic() - self.heard, 1),
            totals=statemod.Count(done=self.finished, failed=self.tries_failed, total=len(self.slots),
                                  running=sum(s.task is not None for s in live)),
            rate=summed(rates, what="workers"), workers=workers)

    @staticmethod
    def _tool_row(slot: Slot, group: int, tool: wire.ToolBeat) -> statemod.ToolRow:
        """A tool's count, its rate from its beats, and what its count has left over that rate."""
        rate = slot.tool_rates[tool.tag].rate() if tool.tag in slot.tool_rates else None
        eta = task_eta(tool.count or 0, tool.total, rate).seconds if rate is not None else None
        return statemod.ToolRow(tag=tool.tag, group=group, phase=tool.phase, count=tool.count, total=tool.total, state="running", rate=rate, eta_s=eta,
                                line=tool.line)

    def _beat_up(self) -> None:
        if not self.joined:
            return
        try:
            self._beats_now.send(self.sender.wrap(self.state()), zmq.NOBLOCK)
        except zmq.Again:
            pass

    # ── the overseer lost ────────────────────────────────────────────────────────────────────────────────────

    def _orphaned(self) -> bool:
        return self.lost_since is not None and time.monotonic() - self.lost_since > float(self.settings["orphan_after"])

    async def _watch(self) -> None:
        """Each `beat_max`: a beat if none went; the overseer's liveness; a new endpoint's `Hello`; orphaned."""
        unheard_said = False
        while True:
            await asyncio.sleep(float(self.settings["beat_max"]))
            self.throttle.tick()
            if self.stop_before is not None and (left := time_left()) is not None and left < self.stop_before:
                self.walltime()
            now = time.monotonic()
            waiting = [s.sent_at for s in self.slots if s.outstanding is not None]
            gone = False
            if self.given_up is None:
                found = read_endpoint(self.record)
                if found is not None and found.get("seq") != self.seq:
                    try:
                        await self._rejoin(found)
                    except _Orphaned:                  # that one never answered either
                        await self._orphan()
                        return
                    unheard_said = False
                    continue
                if found is not None and found.get("host") == socket.gethostname():
                    gone = not _alive(int(found.get("pid", 0)))
            if gone or (waiting and now - min(waiting) > float(self.settings["lost_after"])):
                if self.lost_since is None:
                    self.lost_since = now
                if not unheard_said:
                    self.log.log(2, "overseer.unheard", age_s=round(now - self.heard, 1))
                    unheard_said = True
            if self._orphaned():
                await self._orphan()
                return

    async def _orphan(self) -> None:
        self.log.log(4, "foreman.orphaned", age_s=round(time.monotonic() - self.lost_since, 1))
        self.code, self.ending = ORPHANED, True
        for slot in self.slots:
            if not slot.ended:
                self._down(slot, wire.Quit())
        await self._ended_or(float(self.settings["kill_grace"]))
        self._done.set()

    async def _ended_or(self, seconds: float) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end and not all(s.ended for s in self.slots):
            await asyncio.sleep(0.1)

    async def _rejoin(self, found: dict) -> None:
        """A new overseer: `Hello` again with the running tasks, then every request held without a reply."""
        self.joined = False
        self.lost_since = self.lost_since or time.monotonic()      # until it answers
        self.endpoint, self.seq = found, found.get("seq")
        reader = self._loops["_from_up"]
        reader.cancel()
        await asyncio.gather(reader, return_exceptions=True)
        self._disconnect()
        self._connect()
        welcome = await self._hello()
        self._welcomed(welcome)
        self._loops["_from_up"] = asyncio.ensure_future(self._from_up())
        if self.leaving:                               # its Hello made it one that works
            self._send_up(wire.Leaving(why=self.leaving))
        for slot in self.slots:
            if slot.outstanding is not None:
                slot.sent_at = time.monotonic()
                await self.up.send(slot.outstanding)
        self.asking = None
        self._ask()


def _rearm(sock: zmq.asyncio.Socket) -> None:
    """After a send on a second handle of `sock`: ZeroMQ signals a new message once, on the socket's descriptor, and
    any call on the socket reads that signal, so a message that landed just before the send would never wake the
    coroutine that waits on `sock`. Reading the events through pyzmq's own handle schedules what is left."""
    sock.get(zmq.EVENTS)


def time_left() -> float | None:
    """Seconds to this Slurm job's end (`SLURM_JOB_END_TIME`, epoch s); None outside a job that says it."""
    end = os.environ.get("SLURM_JOB_END_TIME", "")
    return float(end) - time.time() if end.isdigit() else None


class _Orphaned(Exception):
    pass


class _quiet:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return exc[0] is not None and issubclass(exc[0], Exception)
