"""The worker (rank 5, round 62 P5b; design 31 · 01 § The worker): one task at a time, over a DEALER to its foreman's
desk and a PUSH to its beats.

1. `Want` → `Assign{task, fence, spec}`, then `Started`.
2. **Prep**: the Run planned from its own `configs/` (Q1 a: `HEIMDALL_CONFIGS` there, `into` the Run, as today's
   `--as-configured` worker; once per `configs/` digest), the spec's unit found in it and refused with cause
   `changed` unless its identity is the spec's; the point's lock taken without waiting (held: `Busy`, R5, F5); its
   folder made ready, its `[prelim]` and its prepare steps (`core.execution.point`).
3. **Compute**: each group through the supervisor, each tool's output into its capture
   (`logs/<attempt>/points/<p>/[<shard>/]<tool>.<fence>.avro`); then today's settle and empty-analysis notes. An
   `internal` task is one subprocess, `heimdall stage <stage> <AER> … --attempt N --fence F`.
4. **Wrap**: `merge.json` for a merged point, `provenance.json`; `Commit{outcome}`.
5. `CommitOk`: `identity.json`, then `.complete` last, fsynced; `Committed`. `CommitDenied`: nothing more written, a
   Notice `task.commit_denied`.
6. A failure: each failed tool's tail into `<tool>.<fence>.log` (its capture), `Failed{outcome}`.
7. `Cancel`: the group killed, `Cancelled`.

The same class runs as a process (`python -m core.execution.worker`) or as a coroutine of its foreman over
`inproc://` (`[runs] workers`, Q4): planning runs in a thread under one lock a process, since `HEIMDALL_CONFIGS` is
the process's."""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import fcntl
import os
import socket
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import zmq
import zmq.asyncio

from core.execution import point as pointmod
from core.execution import settings as runs_settings
from core.execution import supervisor, wire
from core.logging.capture import Capture
from core.logging.stream import Stream, tool_file
from core.primitives import paths
from core.primitives.errors import HeimdallError
from core.primitives.spec import Outcome, TaskSpec, ToolOutcome
from core.tools import planning, record_snapshot
from core.tools.request import RunRequest

FRAMEWORK3 = Path(__file__).resolve().parents[2]


# ── planning the Run from its configs/ (Q1 a) ──────────────────────────────────────────────────────────────

_PLANNING = threading.Lock()
_PLANNED: dict[tuple[str, str], object] = {}


def planned_run(record: Path, options: dict | None = None):
    """The Run at `record` planned as its launch planned it: its snapshot's config, configuration and sets, with
    configs/ at the Run's own (V158) and `into` it. Kept per `configs/` digest: one planning a launch a process.
    `options`: the launch's `run_options`, when its overseer gave them; else they are read from `live/work.db`."""
    from core.execution.initiator import configs_digest
    folder = record / "configs"
    with _PLANNING:
        paths.ask_keep((runs_settings.run_options(record) if options is None else options).get("keep", []))
        key = (str(record), configs_digest(folder))
        if key not in _PLANNED:
            snap = record_snapshot.read_snapshot(record)
            request = RunRequest(config=snap["config"], configuration=snap["configuration"],
                                 overrides=tuple(snap.get("sets", [])), into=record, as_configured=True)
            with paths.configs_at(folder):
                paths.forget_work()
                _PLANNED.clear()
                _PLANNED[key] = planning.build_plans(request, snap["configuration"])
        return _PLANNED[key]


# ── a task's state, as the worker holds it ─────────────────────────────────────────────────────────────────

class Cancelled(Exception):
    pass


@dataclass
class Running:
    task: str
    fence: int
    spec: TaskSpec
    attempt: int
    phase: str = "prep"
    group: int = 0
    groups: int = 0
    current: supervisor.Group | None = None
    cancelled: str | None = None
    captures: dict = field(default_factory=dict)
    waits: wire.ToolBeat | None = None             # what it waits for, shown as a tool's row: a prepare's lock
    started: float = field(default_factory=time.monotonic)


class Worker:
    """`who`: its id (`w_<NN>_<MMM>`); `desk`, `beats`: its foreman's endpoints; `run`: the Run's uuid; `record`: its
    records folder. `context`: a zmq.asyncio Context to share (an inline worker's, its foreman's), else its own.
    `settings`: `[runs]` over its defaults; `level`, `packaging`: the launch's logs."""

    def __init__(self, who: str, *, desk: str, beats: str, run: str, record: Path, context=None,
                 settings: dict | None = None, level: int = 2, packaging: str = "normal", cores: int = 1,
                 part: int = 1, foreman_pid: int | None = None):
        self.who, self.desk_at, self.beats_at, self.run, self.record = who, desk, beats, run, Path(record)
        self.settings = {**runs_settings.runs(), **(settings or {})}
        self.level, self.packaging, self.cores, self.part = level, packaging, cores, part
        self.context = context or zmq.asyncio.Context.instance()
        self.sender = wire.Sender(run, who)
        self.running: Running | None = None
        self.draining = False
        self.quit = False
        self._replies: asyncio.Queue = asyncio.Queue()
        self._beat_at = 0.0
        self._log: Stream | None = None
        self._plan: tuple[int, object] | None = None   # its attempt, whose configs/ do not change, and the Run planned
        self.foreman_pid = foreman_pid                 # a process worker's foreman: gone, the worker quits
        self.orphaned = False

    # ── the loop ─────────────────────────────────────────────────────────────────────────────────────────────

    async def serve(self) -> int:
        """Tasks until `Drain` or `Quit`; then `Bye`. Its exit code."""
        supervisor.become_subreaper()
        self.desk = wire.socket(self.context, zmq.DEALER, identity=self.who)
        self.desk.connect(self.desk_at)
        self.beats = wire.socket(self.context, zmq.PUSH)
        self.beats.connect(self.beats_at)
        reader = asyncio.ensure_future(self._read())
        beater = asyncio.ensure_future(self._beat_loop())
        try:
            while not (self.quit or self.draining):
                reply = await self.request(wire.Want())
                if isinstance(reply, wire.NoWork):
                    await self._idle(reply.retry_after_s)
                    continue
                if isinstance(reply, wire.Assign):
                    await self.run_task(reply)
            if not self.orphaned:                      # no one is left to hear it (a send would wait for ever)
                await self._send(wire.Bye(reason="quit" if self.quit else "drained"))
            return 0
        finally:
            reader.cancel()
            beater.cancel()
            if self._log is not None:
                self._log.close()
            self.desk.close(linger=0 if self.orphaned else None)
            self.beats.close(linger=0 if self.orphaned else None)

    async def _idle(self, seconds: float) -> None:
        """Waits out a `NoWork`, ended early by a `Drain` or `Quit`."""
        end = time.monotonic() + seconds
        while not (self.quit or self.draining) and (left := end - time.monotonic()) > 0:
            await asyncio.sleep(min(left, 0.2))

    async def _read(self) -> None:
        """Every message from the desk: an unasked one handled here, a reply handed to `request`."""
        while True:
            body = wire.decode(await self.desk.recv()).body
            if isinstance(body, wire.Cancel):
                held = self.running
                if held is not None and (held.task, held.fence) == (body.task, body.fence):
                    held.cancelled = body.why or "cancelled"
                    if held.current is not None:
                        held.current.cancel(held.cancelled)
            elif isinstance(body, wire.Drain):
                self.draining = True
                if self.running is None:
                    self._replies.put_nowait(None)     # a Want in hand is answered by the Drain
            elif isinstance(body, wire.Quit):
                self.quit = True
                if self.running is None:
                    self._replies.put_nowait(None)
                if self.running is not None:
                    self.running.cancelled = "quit"
                    if self.running.current is not None:
                        self.running.current.cancel("quit")
            elif isinstance(body, wire.UNASKED):
                pass                                   # Pause, Resume: the foreman's (P6)
            else:
                self._replies.put_nowait(body)

    async def _send(self, body: wire.Message) -> None:
        await self.desk.send(self.sender.wrap(body))

    async def request(self, body: wire.Message):
        """A request and its reply (one at a time: a worker has one task); None once orphaned."""
        if self.orphaned:
            return None
        await self._send(body)
        return await self._replies.get()

    # ── beats ────────────────────────────────────────────────────────────────────────────────────────────────

    def beat(self, *, force: bool = False) -> None:
        """A `WorkerBeat` now, unless one went within `beat_min` (a lifecycle change: `force`). Dropped when the
        queue is full: the next replaces it."""
        clock = time.monotonic()
        if not force and clock - self._beat_at < float(self.settings["beat_min"]):
            return
        self._beat_at = clock
        held = self.running
        tools = []
        if held is not None:
            if held.waits is not None:
                tools.append(held.waits)
            for tag, capture in held.captures.items():
                p = capture.progress
                tools.append(wire.ToolBeat(tag=tag, phase=p.phase, count=p.count, total=p.total, line=p.last_line or "",
                                           line_ms=int((p.last_line_at or 0) * 1000)))
        body = wire.WorkerBeat(who=self.who, task=held.task if held else "", fence=held.fence if held else 0,
                               phase=held.phase if held else "idle", group=held.group if held else 0,
                               groups=held.groups if held else 0, tools=tools)
        try:
            self.beats.send(self.sender.wrap(body), zmq.NOBLOCK)
        except zmq.Again:
            pass

    async def _beat_loop(self) -> None:
        while True:
            await asyncio.sleep(float(self.settings["beat_max"]))
            self.beat()
            if self.foreman_pid is not None and not self.quit and not _alive(self.foreman_pid):
                self._orphaned()

    def _orphaned(self) -> None:
        """Its foreman is dead (an overseer hosting `f00` killed with it): no one can take its outcome, and a later
        launch's foreman binds its endpoints, so it quits, its tool stopped, as on `Quit`."""
        self.stream(self.running.attempt if self.running else 1).log(
            2, "worker.orphaned", worker=self.who, pid=self.foreman_pid)
        self.quit = self.orphaned = True
        self._replies.put_nowait(None)                 # a request waiting has its answer: none will come
        if self.running is not None:
            self.running.cancelled = "foreman gone"
            if self.running.current is not None:
                self.running.current.cancel("foreman gone")

    def _phase(self, phase: str) -> None:
        self.running.phase = phase
        self.beat(force=True)

    # ── a task ───────────────────────────────────────────────────────────────────────────────────────────────

    def logs(self, attempt: int) -> Path:
        return self.record / "logs" / f"{attempt:03d}"

    def stream(self, attempt: int) -> Stream:
        """The worker's own records: `logs/<attempt>/staff/f<NN>/w_<NN>_<MMM>.avro`; a respawned worker's
        `w_<NN>_<MMM>.<part>.avro` (01 § Names)."""
        if self._log is None or self._log_attempt != attempt:
            if self._log is not None:
                self._log.close()
            foreman = f"f{self.who.split('_')[1]}" if self.who.count("_") == 2 else "f00"
            folder = self.logs(attempt) / "staff" / foreman
            folder.mkdir(parents=True, exist_ok=True)
            name = f"{self.who}.avro" if self.part == 1 else f"{self.who}.{self.part}.avro"
            self._log = Stream(folder / name, staff=self.who, level=self.level,
                               packaging=self.packaging,
                               metadata={"run": self.run, "attempt": attempt, "host": socket.gethostname(),
                                         "pid": os.getpid()})
            self._log_attempt = attempt
        return self._log

    def point_logs(self, held: Running) -> Path:
        """`logs/<attempt>/points/<p>/[<shard>/]`: a task's tools' files; an internal stage's in
        `logs/<attempt>/stages/<stage>/[<p>/]`, outside the points' folders a `pack` packs."""
        spec = held.spec
        if spec.kind == "internal":
            folder = self.logs(held.attempt) / "stages" / spec.stage
            return folder / spec.point if spec.point else folder
        folder = self.logs(held.attempt) / "points" / (spec.point or spec.stage)
        return folder / spec.shard if spec.shard else folder

    async def run_task(self, assign: wire.Assign) -> None:
        held = self.running = Running(assign.task, assign.fence, assign.spec, assign.attempt)
        log = self.stream(assign.attempt)
        await self.request(wire.Started(task=held.task, fence=held.fence))
        log.log(0, "task.started", task=held.task, fence=held.fence)
        self.beat(force=True)
        try:
            if held.spec.kind == "internal":
                reply = await self._internal(held)
            else:
                reply = await self._chain(held)
            if reply is not None:
                await self.request(reply)
        finally:
            self.running = None
            self.beat(force=True)

    def _outcome(self, held: Running, verdict: str, results: dict, failure: pointmod.Failure | None = None) -> Outcome:
        tools = {tag: ToolOutcome(exit=r.exit if r.exit is None or r.exit >= 0 else None,
                                  signal=-r.exit if r.exit is not None and r.exit < 0 else None,
                                  seconds=round(r.seconds, 3), count=r.count,
                                  sigma=(r.reported.get("xsec_pb") or [None])[0] if getattr(r, "reported", None) else None,
                                  warnings=[(text, v[0]) for text, v in r.warnings.items()],
                                  errors=[(text, v[0]) for text, v in r.errors.items()], oom=r.oom)
                 for tag, r in results.items()}
        return Outcome(verdict=verdict, cause=failure.cause if failure else "", blamed=failure.blamed if failure else "",
                       message=failure.message if failure else "", seconds=round(time.monotonic() - held.started, 3),
                       tools=tools, counts={t: r.count for t, r in results.items() if r.count is not None})

    def _handed_back(self, held: Running, plan) -> wire.Busy:
        """A task that only waited, back in the queue: no try is counted, and the next launch hands it out."""
        key = plan.library or plan.point.name
        self.stream(held.attempt).log(1, "task.busy", task=held.task, fence=held.fence, key=key)
        return wire.Busy(task=held.task, fence=held.fence, key=key)

    def _failed(self, held: Running, results: dict, failure: pointmod.Failure):
        """The end of a failed or cancelled try: its captures closed (a failed tool's tail written), its message."""
        for capture in held.captures.values():
            capture.end(failed=True)
        held.captures.clear()
        if failure.cause == "cancelled" or held.cancelled is not None:
            self.stream(held.attempt).log(1, "task.cancelled", task=held.task, fence=held.fence,
                                          why=held.cancelled or failure.message)
            return wire.Cancelled(task=held.task, fence=held.fence)
        self.stream(held.attempt).log(3, "task.failed", task=held.task, fence=held.fence, cause=failure.cause,
                                      tool=failure.blamed, exit=results[failure.blamed].exit
                                      if failure.blamed in results else None, message=failure.message)
        return wire.Failed(task=held.task, fence=held.fence, outcome=self._outcome(held, "failed", results, failure))

    def _captures(self, held: Running, group: list) -> dict:
        folder = self.point_logs(held)
        folder.mkdir(parents=True, exist_ok=True)
        made = {}
        for step in group:
            stream = Stream(tool_file(folder, step.tag, held.fence), staff=self.who, level=self.level,
                            packaging=self.packaging, metadata={"run": self.run, "attempt": held.attempt})
            made[step.tag] = Capture(step.tag, held.fence, stream=stream, rules=list(step.filters), folder=folder,
                                     task=held.task, level=self.level, packaging=self.packaging)
            made[step.tag].progress.phase = _doing(step)
        return made

    async def _group(self, held: Running, tools: list, group: list, results: dict, plan) -> pointmod.Failure | None:
        """One group through the supervisor, its captures closed; its Failure or None."""
        captures = self._captures(held, group)
        held.captures = captures
        if held.cancelled is not None:
            return pointmod.Failure("cancelled", message=held.cancelled)
        run = supervisor.Group(tools, captures=captures, cores=held.spec.cores,
                               kill_grace=float(self.settings["kill_grace"]),
                               first_line=float(self.settings["first_line"]))
        held.current = run
        try:
            ended = await run.run()
        finally:
            held.current = None
        failure = pointmod.ended(results, ended, captures)
        step = next((s for s in group if s.tag == failure.blamed), None) if failure is not None else None
        if failure is not None and failure.cause == "failed" and getattr(step, "folder", None) is not None:
            said = await asyncio.to_thread(pointmod.diagnose, plan, step, ended.tools[step.tag].exit,
                                           self.point_logs(held))
            if said:                                   # a failed tool asked again (V203)
                failure.message += f"; asked again: {said}"
                results[step.tag].message = failure.message
        if failure is None:
            for capture in captures.values():
                capture.end(failed=False)
            held.captures = {}
        return failure

    def _planned(self, attempt: int):
        """The Run planned, once an attempt: a shared disk is read once, however many tries follow."""
        if self._plan is None or self._plan[0] != attempt:
            self._plan = attempt, planned_run(self.record, self.settings.get("run_options"))
        return self._plan[1]

    def _rerun_since(self) -> float:
        """When the launch at work was asked to run again what is complete (`--rerun`); 0 when it was not."""
        options = self.settings.get("run_options")
        return float((runs_settings.run_options(self.record) if options is None else options).get("rerun_since") or 0)

    async def _chain(self, held: Running):
        spec, results = held.spec, {}
        log = self.stream(held.attempt)
        # 2. prep
        try:
            planned = await asyncio.to_thread(self._planned, held.attempt)
        except HeimdallError as error:
            return self._failed(held, results, pointmod.Failure("plan", message=error.render()))
        plan = pointmod.unit_of(planned, spec)
        if plan is None:
            return self._failed(held, results, pointmod.Failure("changed", message=f"the Run's plan has no {spec.name}"))
        if plan.identity != spec.identity:
            return self._failed(held, results, pointmod.Failure(
                "changed", message=f"{spec.name}: its identity is {plan.identity[:12]} in the Run's configs/, "
                                   f"{spec.identity[:12]} in its task"))
        if spec.stage == "prepare":
            return await self._entry(held, plan, results)
        lock = pointmod.lock(plan)
        if lock is None:
            key = plan.library or plan.point.name
            log.log(1, "task.busy", task=held.task, fence=held.fence, key=key)
            return wire.Busy(task=held.task, fence=held.fence, key=key)
        try:
            await asyncio.to_thread(pointmod.enter, plan)
            if plan.library and await asyncio.to_thread(pointmod.held_already, plan, self._rerun_since()):
                await asyncio.to_thread(pointmod.taken, plan, planned.errand)
                log.log(1, "task.shared", task=held.task, fence=held.fence, key=plan.library[:16])
                return await self._ended(held, results)
            return await self._locked(held, plan, planned, results)
        finally:
            lock.release()

    async def _locked(self, held: Running, plan, planned, results: dict):
        started = pointmod.now()
        failure = pointmod.checked(plan)
        if failure is None:
            try:
                await asyncio.to_thread(pointmod.prepare, plan, self.point_logs(held))
            except HeimdallError as error:
                failure = pointmod.Failure("prelim", message=error.render())
        if failure is None:
            failure = await self._prepares(held, plan, results)
        if failure is not None:
            pointmod.cleanup(plan)
            return self._handed_back(held, plan) if failure.cause == "busy" else self._failed(held, results, failure)
        # 3. compute
        self._phase("compute")
        held.groups = len(plan.groups)
        for number, group in enumerate(plan.groups, 1):
            held.group = number
            failure = await self._group(held, pointmod.tools_of(plan, group), group, results, plan)
            if failure is None:
                failure = await asyncio.to_thread(pointmod.settle, group, results)
            if failure is not None:
                pointmod.cleanup(plan)
                return self._failed(held, results, failure)
            for tag, note in pointmod.empty_analyses(group):
                kept = results.setdefault(tag, pointmod.ToolResult(tag)).warnings
                kept[note] = [kept.get(note, [0, None])[0] + 1, None]
        # 4. wrap
        self._phase("wrap")
        failure = await asyncio.to_thread(pointmod.wrap, plan, planned.errand, planned.configuration, started, results)
        if failure is not None:
            return self._failed(held, results, failure)
        self._phase("commit")
        reply = await self.request(wire.Commit(task=held.task, fence=held.fence,
                                               outcome=self._outcome(held, "done", results)))
        if not isinstance(reply, wire.CommitOk):           # 5. nothing more is written (denied, or orphaned)
            if isinstance(reply, wire.CommitDenied):
                self.stream(held.attempt).log(1, "task.commit_denied", task=held.task, fence=held.fence,
                                              why=reply.why)
            return None
        await asyncio.to_thread(pointmod.commit, plan, planned.errand)
        self.stream(held.attempt).log(0, "task.done", task=held.task, fence=held.fence,
                                      elapsed_s=round(time.monotonic() - held.started, 3))
        return wire.Committed(task=held.task, fence=held.fence)

    async def _ended(self, held: Running, results: dict):
        """A task with nothing more to write: its Commit, and Committed once the overseer takes it."""
        self._phase("commit")
        reply = await self.request(wire.Commit(task=held.task, fence=held.fence,
                                               outcome=self._outcome(held, "done", results)))
        if not isinstance(reply, wire.CommitOk):       # another worker's now, or orphaned
            if isinstance(reply, wire.CommitDenied):
                self.stream(held.attempt).log(1, "task.commit_denied", task=held.task, fence=held.fence,
                                              why=reply.why)
            return None
        self.stream(held.attempt).log(0, "task.done", task=held.task, fence=held.fence,
                                      elapsed_s=round(time.monotonic() - held.started, 3))
        return wire.Committed(task=held.task, fence=held.fence)

    async def _entry(self, held: Running, plan, results: dict):
        """A prepare that is a task of its own: its entry filled, for the units that wait for it. It takes no unit's lock
        and writes in no unit's folder; the entry's flock keeps another Run out."""
        failure = pointmod.checked(plan) or await self._prepares(held, plan, results, only=held.spec.prepare[0].dir)
        if failure is not None:
            return self._handed_back(held, plan) if failure.cause == "busy" else self._failed(held, results, failure)
        return await self._ended(held, results)        # denied, the entry is filled all the same

    async def _prepares(self, held: Running, plan, results: dict, only: str = "") -> pointmod.Failure | None:
        """Today's `run_prepares`: a stamped entry is a hit; else under its cross-run flock, filled and stamped. A unit
        finds its entries filled by their tasks, and fills one itself when it is gone since. `only`: that one entry, for
        a task of its own."""
        for step, tag, stamp in pointmod.prepares(plan):
            if only and str(step.prepare_dir) != only:
                continue
            if stamp.exists():
                results[tag] = pointmod.ToolResult(tag, exit=0, message=f"cache hit {step.prepare_dir.name}",
                                                   cache=str(step.prepare_dir))
                continue
            def waiting(entry=step.prepare_dir.name, tag=tag) -> None:
                held.waits = wire.ToolBeat(tag=tag, phase="waiting", line=f"another Run or task makes {entry}")
                self.beat(force=True)
            async with prepare_lock(step.prepare_dir, held, leaving=lambda: self.draining, waiting=waiting) as had:
                held.waits = None
                if not had:
                    if held.cancelled is None:         # a stop: what only waits is as good as not begun
                        return pointmod.Failure("busy", message=f"stopped while it waited for {step.prepare_dir.name}")
                    return pointmod.Failure("cancelled", message=held.cancelled)
                if stamp.exists():
                    results[tag] = pointmod.ToolResult(tag, exit=0, message=f"cache hit {step.prepare_dir.name}",
                                                       cache=str(step.prepare_dir))
                    continue
                step.prepare_dir.mkdir(parents=True, exist_ok=True)
                source = plan
                if only:
                    source, step = await asyncio.to_thread(pointmod.apart, plan, step)
                failure = await self._group(held, [pointmod.prepare_job(source, step, tag)], [_Tagged(tag, step, step.filters, "preparing")], results, plan)
                if failure is not None:
                    return failure
                log = self.point_logs(held) / f"{tag}.{held.fence}.log"
                failure = pointmod.prepared(plan, step, tag, stamp, results[tag].seconds, log)
                if failure is not None:
                    return failure
        return None

    async def _internal(self, held: Running):
        """An internal task: `heimdall stage …` as one standard-status tool, run like a chain's."""
        spec = held.spec
        argv = list(spec.argv)
        if argv and argv[0] == "heimdall":
            argv = [sys.executable, "-P", "-m", "core.cli", *argv[1:]]
        argv += ["--attempt", str(held.attempt), "--fence", str(held.fence)]
        env = {"PYTHONPATH": os.pathsep.join(filter(None, [str(FRAMEWORK3), os.environ.get("PYTHONPATH")]))}
        tool = supervisor.Tool(spec.stage, argv, self.record, env=env, status="standard",
                               stall_after=spec.stall_after, timeout=spec.timeout)
        self._phase("compute")
        held.groups = held.group = 1
        results: dict = {}
        failure = await self._group(held, [tool], [_Tagged(spec.stage)], results, None)
        if failure is not None:
            return self._failed(held, results, failure)
        return await self._ended(held, results)


def _doing(step) -> str:
    """A tool's word until its own lines name a phase: a chain's step's from its tool folder, a `_Tagged`'s its own."""
    return step.doing if isinstance(step, _Tagged) else str(step.folder.get("tool", "doing") or "")


@dataclass
class _Tagged:
    """What `_captures` needs of a step that is not a chain's: its tag, a prepare's tool's filters, and its word until
    its lines name a phase."""
    tag: str
    step: object = None
    filters: list | tuple = ()
    doing: str = ""


@contextlib.asynccontextmanager
async def prepare_lock(directory: Path, held: Running, poll: float = 0.5, leaving=lambda: False,
                       waiting=lambda: None):
    """Today's `stopping.prepare_lock`: one try at a time in a prepare cache entry, by `flock` on `<entry>.lock`
    across processes (and so across this process's inline workers, each its own open file). A cancel ends the
    wait, and so does `leaving` (the worker told to drain), though the lock came free as it was told: False, the entry
    untouched. `waiting` is called once, when another has it."""
    directory.parent.mkdir(parents=True, exist_ok=True)
    with open(directory.with_name(directory.name + ".lock"), "w", encoding="utf-8") as handle:
        waited = False
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if held.cancelled is not None or leaving():
                    yield False
                    return
                if not waited:
                    waiting()
                waited = True
                await asyncio.sleep(poll)
        try:
            yield not (waited and leaving())
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


# ── as a process ───────────────────────────────────────────────────────────────────────────────────────────

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m core.execution.worker")
    parser.add_argument("who")
    parser.add_argument("--desk", required=True)
    parser.add_argument("--beats", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--record", type=Path, required=True)
    parser.add_argument("--cores", type=int, default=1)
    parser.add_argument("--level", type=int, default=2)
    parser.add_argument("--packaging", default="normal")
    given = parser.parse_args(argv)
    worker = Worker(given.who, desk=given.desk, beats=given.beats, run=given.run, record=given.record,
                    cores=given.cores, level=given.level, packaging=given.packaging)
    return asyncio.run(worker.serve())


if __name__ == "__main__":
    raise SystemExit(main())


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True
