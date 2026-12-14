"""Running a point: [prelim], the tool groups, supervision, the checks (rank 3).

doc:failures. A FIFO chain fails in two ways a single process does not,
and both are handled here by construction:

* **Deadlock at open (L8).** A FIFO blocks until both ends are open. If the writer dies before
  opening, the reader waits for ever and gets no SIGPIPE. So each tool runs in its own process
  group. The first nonzero exit is the cause, and after a grace period the rest of the group gets
  SIGTERM, then SIGKILL. A tool silent for `stall_after` seconds (no output, status or heartbeat)
  counts as failed.
* **A partial result that looks complete.** If the generator dies mid-stream, Rivet sees end of file
  and exits 0. So a consumer's event count is checked against the producer's sidecar, and a product
  keeps its `.partial` name until every check has passed. `.complete` is written last.

Attribution: the cause is the first process to exit nonzero before the runner sent any signal. A
SIGPIPE death is a consequence (its reader went away), never the cause: the reader is blamed, even
when both exits are seen in the same poll (found by P1's failure injection).

**Points at once** (`parallelism = K`, V36): `run_points` runs up to K points on threads of their
own, each through the same `run_point`. Nothing of a point is shared with another (its folder holds
its FIFOs, logs and products), except the event bus (locked) and a prepare cache entry, which one
point at a time may fill (`_prepare_lock`: a lock in this process and flock across processes).

**What is said** goes onto the run's event bus (events.py, V72): a point's and a tool's start and end,
and every status message. A tool's output is read from a pipe (status.Reader); only a failed tool's last
lines reach the point's <tag>.log (records/<A>/<E>/<R>/logs/<point>/), unless `logs` (--logs) keeps every tool's whole log.

**Logs** (V201): each tool's <tag>.log is its digest, written at its end however it ended (status.Reader); with
`logs` its whole output is <tag>.full.log. A new attempt first moves the last one's logs, with a copy of its cards,
into the point's history/<n>/ (`rotate`), the newest `[run] log` digests (9) keeping their digests and cards and
the newest `full` (3) their whole logs.

**What is kept** (V200): every attempt, however it ends (done, failed, stopped, a [prelim] failure; pre, post and
combined stages too), appends a line to the point's attempts.jsonl (record.append_attempt): its verdict, its
cause (the tool to blame and how: failed, stalled, timeout, count, missing, stopped, prelim) and each tool's
exit, stall (its phase, last line, how long silent and since when), warnings, errors and what it reported
(its `summary`, its last σ). A complete point's provenance.json carries its tools' warnings and reports too.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import shutil
import signal
import stat
import subprocess
import threading
import time
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from pathlib import Path

from . import formats, hepfiles, library, quorum
from .errors import HeimdallError
from .paths import keeping, log_settings, portable, usable_cores
from . import point_live
from .record import (HOLDER_FILE, LOCK_FILE, PointLock, append_attempt, attempts, card_hashes, complete_marker, held_by, holder,
                     is_complete, marker_text, now, stale, provenance, provenance_file, write_identity)
from .fileio import write_atomic
from .status import Reader, ToolState, stall_context, stalled
from .tools_check import check_cards
from .tools_argv import CONTEXT_FILE
from .tools_point import PointPlan, Step, demand
from .quorum import SPARE
from .stopping import REQUEUED, PointStop, Stopper, cause_of
from .execute_prelim import COMMANDS_FILE, HISTORY, MERGE_RECORD, diagnose, full_of, merge_record, prepare, read_count, report_of

GRACE = 2.0                  # after the first failure, before the rest of the group is asked to stop
TERM_GRACE = 5.0             # after SIGTERM, before SIGKILL
POLL = 0.2


@dataclass
class ToolResult:
    tag: str
    exit: int | None = None
    seconds: float = 0.0
    cause: str = ""                      # failed | stalled | timeout | stopped | count | missing
    message: str = ""
    stall: dict | None = None            # a stall's context: phase, last line, silent (s), since (V200)
    warnings: dict = field(default_factory=dict)    # message → [count, first line] (status.Reader.signals)
    errors: dict = field(default_factory=dict)
    reported: dict = field(default_factory=dict)    # its summary and last σ (status.Reader.reported)
    repeats: dict = field(default_factory=dict)     # level → message → count, what the bus was not told (Reader.repeats)
    cache: str = ""                      # a prepare step a cache entry held: the entry

    def kept(self) -> dict:
        """What an attempt keeps of it (V200): only what it has."""
        out = {"exit": self.exit, "seconds": round(self.seconds, 3)}
        for key in ("cause", "message", "stall", "warnings", "errors", "reported", "cache"):
            if value := getattr(self, key):
                out[key] = value
        return out


@dataclass
class PointResult:
    ok: bool
    stopped: bool = False
    held: bool = False                   # skipped, neither done nor failed: another session runs it, or a twin of this run did
    cause: str = ""                      # the tag to blame
    message: str = ""
    tools: dict[str, ToolResult] = field(default_factory=dict)


class _Quiet:
    """A bus no one hears (tests, and a caller that wants no events)."""

    def emit(self, point, tool, message):
        return message


def _bus(bus):
    return bus if bus is not None else _Quiet()


def run_points(plans: list[PointPlan], errand, configuration, *, bus=None, stopper: Stopper,
               rerun: bool, logs: bool = False, wait_held: bool = False) -> tuple[int, int, bool]:
    """Every point not already complete, `configuration.parallelism` at a time, in order: (done,
    failed, halted). A stop (Ctrl-C) starts nothing more and stops the running points through
    their groups' stop ladder; a pause starts nothing more and lets them end, and the run then ends
    halted however many were left (its later stages wait for the rerun). An error of the runner itself is
    raised once the running points have ended. A point another session runs is skipped, or with `wait_held` waited for.
    Points of these plans that share a library entry (a name that differs in a quantity no tool reads) each wait for
    it: one runs it, and the others come from the library (V436).

    A point made of shards (design 22 P4) runs as its shards, each a unit as a point is: the thread that completes
    its last shard merges it (`merge_ready`), and a point whose shards were all complete merges as a unit of its own.
    The counts are of points: one merged is done, one whose shard or merge failed has failed. With spares (V596), see
    quorum: a point merges on its quorum, its other shards stop as spares, and a failed shard may leave it possible."""
    bus = _bus(bus)
    todo: list[tuple[PointPlan, PointPlan | None]] = []         # (the unit, the merged point a shard is of)
    for plan in plans:
        if (merge := quorum.settled(plan, rerun)) is not None:    # merged without its spares, or its quorum complete
            for unit in [*plan.shards, *([] if merge else [plan])]:
                _skipped(bus, unit)
            todo += [(plan, None)] if merge else []
            continue
        left = [s for s in plan.shards if stale(s, rerun)]
        for shard in plan.shards:
            if shard not in left:
                _skipped(bus, shard)
        if left:
            todo += [(shard, plan) for shard in left]
        elif not stale(plan, rerun):
            _skipped(bus, plan)
        else:
            todo.append((plan, None))
    shared = Counter(unit.library for unit, _ in todo if unit.library)
    merging = _Merging(rerun)

    done = 0
    failed: set[str] = set()
    lost, merged_now = Counter(), set()                  # spares: a point's shards failed, and points merged, this run
    stopped = False
    error: BaseException | None = None
    with ThreadPoolExecutor(max_workers=max(Stopper.CEILING, configuration.parallelism),
                            thread_name_prefix="heimdall-point") as pool:
        running: set = set()
        each: dict = {}                                  # future → (its unit, its point, its point's stop)
        while todo or running:
            if stopper.force:                            # `--jobs … --force`: the least advanced over the cap, back to todo
                stopper.force = False
                over = len(running) - stopper.cap(configuration.parallelism)
                for future in sorted(running, key=lambda f: each[f][2].progress())[:max(over, 0)]:
                    each[future][2].shed = True
            while todo and len(running) < stopper.cap(configuration.parallelism) and not stopper.halted and error is None:
                unit, point = todo.pop(0)
                if point is not None and point.point.name in merged_now:
                    _skipped(bus, unit, SPARE)          # a spare of a point merged in this run
                    continue
                twins = shared[unit.library] > 1 if unit.library else False
                own = PointStop(stopper, quorum.unwanted(point, rerun) if point is not None else None)
                future = pool.submit(_run_unit, unit, point, errand, configuration, merging, bus=bus, stopper=own,
                                     logs=logs, wait=wait_held or twins, twins=twins, rerun=rerun)
                each[future] = (unit, point, own)
                running.add(future)
            if not running:
                break
            finished, running = wait(running, timeout=0.5, return_when=FIRST_COMPLETED)   # SIGINT gets in
            for future in finished:
                unit, point, own = each.pop(future)
                try:
                    result, merged = future.result()
                except BaseException as caught:          # the runner's own error, not a tool's
                    error = error or caught
                    continue
                if own.requeued and not result.ok:       # rerun from its start, after the points running now
                    todo.insert(0, (unit, point))
                    continue
                if result.cause == "spare":              # its point merged without it: neither stopped nor failed
                    continue
                stopped |= result.stopped or bool(merged and merged.stopped)
                name = (point or unit).point.name
                if not result.ok and not result.stopped and not result.held and not quorum.survives(point, lost):
                    failed.add(name)
                if merged is not None and merged.ok and point is not None and point.quorum:
                    merged_now.add(name)                 # its shards still running are spares now
                    quorum.spare_out(name, [each[f] for f in running])
                if point is None:
                    done += result.ok
                elif merged is not None:
                    done += merged.ok
                    if not merged.ok and not merged.stopped and not merged.held:
                        failed.add(name)
    if error is not None:
        raise error
    return done, len(failed), stopped or stopper.halted


def _skipped(bus, plan: PointPlan, said: str = "") -> None:
    bus.emit(plan.point.name, "", {"k": "point", "state": "skipped", "index": plan.point.index,
                                   **({"msg": said} if said else {}),
                                   **({"stage": plan.point.stage} if plan.point.stage else {})})


class _Merging:
    """The points this run merged (design 22 P4): under --rerun a point is merged once a run, by the first thread that
    finds its shards complete, not again by each later one."""

    def __init__(self, rerun: bool):
        self.rerun, self.done, self.lock = rerun, set(), threading.Lock()

    def claim(self, point: PointPlan) -> bool:
        with self.lock:
            if point.point.name in self.done:
                return False
            self.done.add(point.point.name)
            return True


def _run_unit(unit: PointPlan, point: PointPlan | None, errand, configuration, merging: _Merging, *, bus, stopper,
              logs: bool, wait: bool, twins: bool, rerun: bool):
    """One unit: a point, a merged point's merges, or a shard and then, if it was its point's last, the point's merges
    (X4). Returns (the unit's result, the merge's or None)."""
    result = run_point(quorum.chosen(unit) if unit.shards else unit, errand, configuration, bus=bus, stopper=stopper,
                       logs=logs, wait=wait, twins=twins, rerun=rerun)
    if point is None or not (result.ok or result.held):
        return result, None
    return result, merge_ready(point, errand, configuration, bus=bus, stopper=getattr(stopper, "run", stopper), logs=logs,
                               rerun=rerun, merging=merging)


def merge_ready(point: PointPlan, errand, configuration, *, bus=None, stopper: Stopper | None = None, logs: bool = False,
                rerun: bool = False, merging: _Merging | None = None) -> PointResult | None:
    """A merged point's merges and what runs once, if its shards are all complete (with spares, its quorum's count:
    the first complete, quorum.chosen) and it is not (design 22 P4, X4, V596): under its lock taken without waiting
    (another holding it merges it), its completeness read again there. None when there is nothing to merge yet, or
    nothing left to; else run_point's result. A worker and the finish job's sweep (`merge_left`) call it too."""
    stopper = stopper or Stopper()
    if stopper.halted or not quorum.ready(point):
        return None
    if rerun and merging is not None and not merging.claim(point):
        return None
    if not rerun and not stale(point, False):
        return None
    return run_point(quorum.chosen(point), errand, configuration, bus=bus, stopper=stopper, logs=logs, wait=False,
                     rerun=rerun)


def merge_left(plans: list[PointPlan], errand, configuration, *, bus=None, stopper: Stopper | None = None,
               logs: bool = False) -> tuple[int, int]:
    """The points whose shards are complete and who are not merged (a worker ended before it could): each merged now,
    in order. (merged, failed)."""
    merged = failed = 0
    for point in [p for p in plans if p.shards]:
        result = merge_ready(point, errand, configuration, bus=bus, stopper=stopper, logs=logs)
        if result is not None:
            merged += result.ok
            failed += not result.ok and not result.held and not result.stopped
    return merged, failed


def auto_parallelism(plans: list[PointPlan]) -> int:
    """`parallelism = "auto"` (V75): the largest P whose weighted demand, by the costliest point, fits the cores this
    process may use (site.usable_cores); at least one."""
    usable, best = usable_cores(), 1
    for at in range(2, usable + 1):
        if max((demand(p, at) for p in plans), default=at) > usable:
            break
        best = at
    return best


_PREPARE_LOCKS: dict[Path, threading.Lock] = {}
_PREPARE_GUARD = threading.Lock()


#: How often a point waiting for a prepare entry another point fills looks again, and at its stopper (K2).
PREPARE_POLL = 1.0


@contextmanager
def _prepare_lock(directory: Path, stopper: Stopper):
    """One point at a time in a prepare cache entry: a lock per entry in this process, and flock on
    <entry>.lock beside it across processes (two heimdall runs), so the entry's own folder stays the tool's. Both are
    polled (K2): a stop (Ctrl-C, or the point shed) ends the wait, and it yields False, the entry untouched. A pause
    waits on: the point is running, and a pause lets it end."""
    with _PREPARE_GUARD:
        lock = _PREPARE_LOCKS.setdefault(directory, threading.Lock())
    while not lock.acquire(timeout=PREPARE_POLL):
        if stopper.requested:
            yield False
            return
    try:
        directory.parent.mkdir(parents=True, exist_ok=True)
        with open(directory.with_name(directory.name + ".lock"), "w", encoding="utf-8") as handle:
            while True:
                try:
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if stopper.requested:
                        yield False
                        return
                    time.sleep(PREPARE_POLL)
            try:
                yield True
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)
    finally:
        lock.release()


# ── one group ──────────────────────────────────────────────────────────────────────────────────

@dataclass
class _Running:
    step: Step
    process: subprocess.Popen
    state: ToolState
    reader: Reader
    fd: int | None
    started: float
    exited_at: float | None = None
    begun: str = ""                      # when it started, for its digest's header


def _signal(entry: _Running, sig: int) -> None:
    try:
        os.killpg(entry.process.pid, sig)
    except (ProcessLookupError, PermissionError):
        pass


def events_of(plan: PointPlan, step: Step) -> int | None:
    """The events a tool makes or reads, for its progress bar when its own lines do not say: a producer
    of events makes the point's; a consumer reads them all, unless a producer deals them among copies."""
    folder, tool = step.folder, step.tool
    consumes = tool.consumes_events if tool.consumes_events is not None else folder.get("tool", "consumes_events", False)
    if folder.get("tool", "produces_events") or (consumes and not plan.deal):
        return plan.events or None
    return None


def run_group(plan: PointPlan, group: list[Step], *, bus, stopper: Stopper,
              results: dict[str, ToolResult], logs: bool = False, attempt: int = 0) -> tuple[bool, str, str]:
    """Run one group to the end. Returns (ok, blamed tag, message). Each tool's digest is written at its end
    (V201)."""
    bus = _bus(bus)
    running: list[_Running] = []
    settings = log_settings()
    for step in group:
        step.log.parent.mkdir(parents=True, exist_ok=True)
        out_read, out_write = os.pipe()
        env = dict(os.environ)
        env.update(step.env)
        env["HEIMDALL_CONTEXT"] = str(plan.out / CONTEXT_FILE)         # every tool's card and config (doc:connections)
        env.pop("HEIMDALL_STATUS_FD", None)
        read_fd = write_fd = None
        if step.status == "standard":
            read_fd, write_fd = os.pipe()
            env["HEIMDALL_STATUS_FD"] = str(write_fd)
        try:
            process = subprocess.Popen(step.argv, cwd=step.cwd or plan.out, env=env, stdin=subprocess.DEVNULL,
                                       stdout=out_write, stderr=subprocess.STDOUT, start_new_session=True,
                                       pass_fds=(write_fd,) if write_fd is not None else ())
        except OSError as error:
            for entry in running:
                _signal(entry, signal.SIGKILL)
            os.close(out_read)
            if read_fd is not None:
                os.close(read_fd)
            raise HeimdallError(f"cannot start {step.tag}: {error}", where=" ".join(step.argv[:2]))
        finally:
            os.close(out_write)
            if write_fd is not None:
                os.close(write_fd)
        state = ToolState(point=plan.point.name, tag=step.tag)
        stopper.track(state)                                            # its point's progress (V484)
        bus.emit(plan.point.name, step.tag, {"k": "tool", "state": "started"})
        entry = _Running(step, process, state, Reader(state, fd=read_fd, out=out_read, rules=step.filters, bus=bus,
                                                      log=full_of(step.log) if logs and step.log else None, keep=logs,
                                                      total=events_of(plan, step), head=settings["head"],
                                                      tail=settings["tail"]),
                         read_fd, time.monotonic(), begun=now())
        running.append(entry)

    failure: tuple[str, str, str] | None = None      # (tag, cause, message)
    stall: dict | None = None
    failed_at = 0.0
    termed = killed = interrupted = False
    exits: list[_Running] = []
    while True:
        for entry in running:
            if entry.exited_at is None and entry.process.poll() is not None:
                entry.exited_at = time.monotonic()
                entry.reader.join(0.5)                # its last status and lines
                entry.state.running, entry.state.exit = False, entry.process.returncode
                exits.append(entry)
                results[entry.step.tag] = ToolResult(entry.step.tag, entry.process.returncode,
                                                     entry.exited_at - entry.started)
                bus.emit(plan.point.name, entry.step.tag, {"k": "exit", "code": entry.process.returncode,
                                                           "seconds": round(entry.exited_at - entry.started, 3)})
        alive = [e for e in running if e.exited_at is None]
        clock = time.monotonic()

        if failure is None:
            failed = [e for e in exits if e.process.returncode != 0]
            if failed:
                # A SIGPIPE death is a consequence (the reader went away), never the cause: blame the
                # first real failure, else the process that left first, even if it exited 0.
                real = [e for e in failed if e.process.returncode != -signal.SIGPIPE]
                blamed = real[0] if real else exits[0]
                piped = [e.step.tag for e in failed if e.process.returncode == -signal.SIGPIPE]
                message = f"{blamed.step.tag} exited with {_describe(blamed.process.returncode)}"
                if blamed.reader.reasons:                       # what its rules say it is down to (V203)
                    message += f": {blamed.reader.reasons[-1]}"
                if piped and blamed.step.tag not in piped:
                    message += f"; {', '.join(piped)} then lost its pipe"
                failure, failed_at = (blamed.step.tag, "failed", message), clock
        if failure is None:
            for entry in alive:
                if clock - entry.state.last_activity > entry.step.stall_after:
                    failure = (entry.step.tag, "stalled", stalled(entry.step.tag, entry.step.stall_after, entry.state, clock))
                    stall = stall_context(entry.step.stall_after, entry.state, clock)
                elif entry.step.timeout and clock - entry.started > entry.step.timeout:
                    failure = (entry.step.tag, "timeout", f"{entry.step.tag} ran past its timeout of {entry.step.timeout:.0f} s")
                if failure:
                    failed_at = clock
                    break
        if failure is None and stopper.requested:
            said = SPARE if getattr(stopper, "spare", False) is True else REQUEUED if getattr(stopper, "requeued", False) \
                else "stopped by the user"
            failure, failed_at = ("", "stopped", said), clock
            for entry in alive:
                _signal(entry, signal.SIGINT)
            interrupted = True
        if stopper.hard and not killed and alive:               # a second Ctrl-C: no graces (V181)
            for entry in alive:
                _signal(entry, signal.SIGKILL)
            killed = termed = True

        if not alive:
            break
        if failure is not None:
            waited = clock - failed_at
            if not termed and waited >= GRACE:
                for entry in alive:
                    _signal(entry, signal.SIGTERM)
                termed = True
            elif termed and not killed and waited >= GRACE + TERM_GRACE:
                for entry in alive:
                    _signal(entry, signal.SIGKILL)
                killed = True
        time.sleep(POLL)

    for entry in running:
        entry.reader.join()
        kept = results.setdefault(entry.step.tag, ToolResult(entry.step.tag, entry.process.returncode))
        kept.warnings, kept.errors = entry.reader.signals("warn"), entry.reader.signals("error")
        kept.reported = entry.reader.reported()
        kept.repeats = {level: said for level in ("warn", "error") if (said := entry.reader.repeats(level))}
        if entry.step.log is not None:                                                          # V201
            entry.reader.write_digest(entry.step.log, {"tag": entry.step.tag, "attempt": attempt or "",
                                                       "started": entry.begun, "exit": entry.process.returncode})
    if failure is None:
        return True, "", ""
    tag, cause, message = failure
    if tag and tag in results:
        failing = next(e for e in running if e.step.tag == tag)
        if cause == "failed" and (said := diagnose(plan, failing.step, failing.process.returncode)):
            message += f"; asked again: {said}"                         # V203
        results[tag].cause, results[tag].message = cause, message
        if cause == "stalled":
            results[tag].stall = stall
    if interrupted:
        return False, "", message
    return False, tag, message


def _describe(code: int) -> str:
    if code < 0:
        try:
            return f"signal {signal.Signals(-code).name}"
        except ValueError:
            return f"signal {-code}"
    return f"exit code {code}"


# ── one point ──────────────────────────────────────────────────────────────────────────────────

def run_point(plan: PointPlan, errand, configuration, *, bus=None, stopper: Stopper | None = None,
              logs: bool = False, wait: bool = False, twins: bool = False, rerun=False) -> PointResult:
    """One point, under its lock: a point another session runs is skipped, naming who runs it,
    or (`wait`) waited for. Once the lock is had, completeness is read again (K1): a point another session completed
    since run_points read it is skipped, unless `rerun` (record.stale). `twins`: another point of this run has its
    library entry, so one completed by the time the lock is had came from the library, even under --rerun."""
    bus = _bus(bus)
    stopper = stopper or Stopper()
    if not isinstance(stopper, PointStop):            # its tools' states tracked: its live.json (design 29 P1.2)
        stopper = PointStop(stopper)
    lock = PointLock(plan)
    stage = {"stage": plan.point.stage} if plan.point.stage else {}
    if not lock.acquire(wait=wait, stopper=stopper):
        if stopper.halted:
            return PointResult(False, stopped=stopper.requested, held=not stopper.requested)
        who = holder(plan)
        message = f"running in another session ({held_by(who)}): skipped" if who else "running in another session: skipped"
        bus.emit(plan.point.name, "", {"k": "point", "state": "skipped", "index": plan.point.index, "msg": message, **stage})
        return PointResult(False, held=True, message=message)
    try:
        if (twins and is_complete(plan)) or not stale(plan, rerun):   # completed meanwhile, by a twin or another session
            said = {"msg": "from the library: another point of this run ran its entry" if twins
                    else "completed in another session: skipped"}
            if plan.library:
                library.link(plan)
            bus.emit(plan.point.name, "", {"k": "point", "state": "skipped", "index": plan.point.index, **said, **stage})
            return PointResult(False, held=True, message=said.get("msg", ""))
        if plan.library:                               # idempotent: the Run's links into the library (a cluster job's too)
            library.link(plan)
        return _run_point(plan, errand, configuration, bus=bus, stopper=stopper, logs=logs)
    finally:
        point_live.close(plan)                         # an error of the runner's own: no live.json left behind
        lock.release()


def _run_point(plan: PointPlan, errand, configuration, *, bus, stopper: Stopper, logs: bool) -> PointResult:
    started = now()
    attempt = len(attempts(plan)) + 1                 # this attempt's number (V200, V201)
    results: dict[str, ToolResult] = {}
    point_live.open_for(plan, getattr(stopper, "states", []), attempt, started)
    bus.emit(plan.point.name, "", {"k": "point", "state": "started", "index": plan.point.index,
                                   **({"stage": plan.point.stage} if plan.point.stage else {})})
    if plan.changed:                                  # its inputs differ from what configuration recorded: not run
        result = PointResult(False, cause="changed", message=plan.changed)
        _finished(plan, result, bus, started)
        return result
    if not plan.card_checked:                         # not among configuration's covering points: its cards now
        try:
            check_cards(plan)
            plan.card_checked = True
        except HeimdallError as error:
            result = PointResult(False, cause="card", message=error.render())
            _finished(plan, result, bus, started)
            return result
    try:
        prepare(plan, logs, attempt)
    except HeimdallError as error:
        result = PointResult(False, cause="prelim", message=error.render())
        _finished(plan, result, bus, started)
        return result

    ok, blamed, message = run_prepares(plan, bus=bus, stopper=stopper, results=results, logs=logs, attempt=attempt)
    if not ok:
        result = PointResult(False, stopped=stopper.requested, cause=cause_of(stopper, blamed), message=message,
                             tools=results)
        _cleanup(plan)
        _finished(plan, result, bus, started)
        return result

    for group in plan.groups:
        ok, blamed, message = run_group(plan, group, bus=bus, stopper=stopper, results=results, logs=logs,
                                        attempt=attempt)
        if not ok:
            result = PointResult(False, stopped=stopper.requested, cause=cause_of(stopper, blamed), message=message,
                                 tools=results)
            _cleanup(plan)
            _finished(plan, result, bus, started)
            return result
        # a group's products are checked and take their final names before the next group reads them
        failure = _settle(group, results)
        if failure is not None:
            _cleanup(plan)
            _finished(plan, failure, bus, started)
            return failure
        for tag, note in empty_analyses(group):              # a warning, recorded (V200)
            kept = results.setdefault(tag, ToolResult(tag)).warnings
            kept[note] = [kept.get(note, [0, None])[0] + 1, None]
            bus.emit(plan.point.name, tag, {"k": "log", "level": "warn", "msg": note})

    if plan.shards:                                   # a merged point: its counts checked and its record (design 22 P4)
        merged, wrong = merge_record(plan)
        write_atomic(provenance_file(plan).with_name(MERGE_RECORD), json.dumps(merged, indent=1, default=str) + "\n")
        if wrong:
            result = PointResult(False, cause="count", message=f"its merges' count check: {wrong}", tools=results)
            _cleanup(plan)
            _finished(plan, result, bus, started)
            return result
    _cleanup(plan)
    record = provenance(plan, errand, configuration, started, now(),
                        {tag: {"exit": r.exit, "seconds": round(r.seconds, 3), "note": r.message,
                               **{k: v for k, v in (("warnings", r.warnings), ("errors", r.errors),
                                                    ("reported", r.reported)) if v}}
                         for tag, r in results.items()})
    write_atomic(provenance_file(plan), json.dumps(record, indent=1, default=str) + "\n")
    write_identity(plan)                          # what it ran with, for --why (V57)
    write_atomic(complete_marker(plan), marker_text(plan) + "\n")
    if plan.library:                              # the library's index: made here, or made again
        library.note(plan, errand, "rerun" if plan.library in library.entries(plan.folders.assignment) else "created")
    _tidy(plan)
    result = PointResult(True, tools=results)
    _finished(plan, result, bus, started)
    return result


def run_prepares(plan: PointPlan, *, bus=None, stopper: Stopper, results: dict[str, ToolResult],
                 logs: bool = False, attempt: int = 0) -> tuple[bool, str, str]:
    """[prepare] steps (Herwig's read, Sherpa's integration), each in its cache entry, before the
    groups. An entry with a `.prepared` stamp is a hit and runs nothing; the stamp is written only
    after the step exited 0 and left its marker, so an interrupted integration is redone."""
    for step in plan.rendered.values():
        if step.prepare_dir is None or not step.prepare_needed:
            continue
        tag = f"{step.tag}:prepare"
        stamp = step.prepare_dir / ".prepared"
        if stamp.exists():
            results[tag] = ToolResult(tag, exit=0, message=f"cache hit {step.prepare_dir.name}", cache=str(step.prepare_dir))
            _hit_log(results[tag], step.prepare_dir)
            _bus(bus).emit(plan.point.name, "", {"k": "note", "msg": f"   {tag}: cached ({step.prepare_dir})"})
            continue
        with _prepare_lock(step.prepare_dir, stopper) as had:   # another point may be filling it (V36)
            if not had or stopper.requested:
                return False, step.tag, "stopped before its prepare step"
            if stamp.exists():
                results[tag] = ToolResult(tag, exit=0, message=f"cache hit {step.prepare_dir.name}",
                                          cache=str(step.prepare_dir))
                _hit_log(results[tag], step.prepare_dir)
                _bus(bus).emit(plan.point.name, "", {"k": "note", "msg": f"   {tag}: cached, made by a point running "
                                                                         f"beside it ({step.prepare_dir})"})
                continue
            ok, blamed, message = _prepare(plan, step, tag, stamp, bus=bus, stopper=stopper, results=results, logs=logs,
                                           attempt=attempt)
            if not ok:
                return False, blamed, message
    return True, "", ""


def _hit_log(result: ToolResult, entry: Path) -> None:
    """A cache hit names the log that filled the entry, when the entry kept one (V201)."""
    if (entry / PREPARE_LOG).is_file():
        result.message += f" (its log: {entry / PREPARE_LOG})"


#: A prepare cache entry's copy of the digest of the step that filled it (V201).
PREPARE_LOG = "prepare.log"


def _prepare(plan: PointPlan, step: Step, tag: str, stamp: Path, *, bus, stopper: Stopper,
             results: dict[str, ToolResult], logs: bool = False, attempt: int = 0) -> tuple[bool, str, str]:
    """One prepare step into its (locked) cache entry; the stamp only after it exited 0 with its marker: what ran,
    how long, the card's sha256, the record and point that filled it, and the step's digest in the entry
    (prepare.log). A stamp of the older shape is a hit all the same: only its being there counts."""
    step.prepare_dir.mkdir(parents=True, exist_ok=True)
    job = replace(step, tag=tag, argv=step.prepare_argv, cwd=step.prepare_dir, inputs=[], outputs=[], products=[],
                  count_check=None, sidecar=None, sidecar_written=None, log=plan.out / f"{step.tag}.prepare.log",
                  stall_after=max(step.stall_after, 3600.0))
    ok, blamed, message = run_group(plan, [job], bus=bus, stopper=stopper, results=results, logs=logs, attempt=attempt)
    if not ok:
        return False, step.tag, message
    marker = step.folder.spec["prepare"].get("marker")
    if marker and not (step.prepare_dir / marker).exists():
        return False, step.tag, f"{tag} exited 0 but left no {marker} in {step.prepare_dir}"
    card = step.prepare_card or step.card_combined                 # the card it read: on disk, else as planned
    text = card.read_bytes() if card is not None and card.is_file() else plan.writes.get(card, "").encode("utf-8")
    sha = hashlib.sha256(text).hexdigest() if card is not None else ""
    if job.log is not None and job.log.is_file():
        shutil.copyfile(job.log, step.prepare_dir / PREPARE_LOG)
    write_atomic(stamp, json.dumps({"argv": job.argv, "finished": now(), "seconds": round(results[tag].seconds, 3),
                                    "card_sha256": sha, "record": portable(plan.folders.record) if plan.folders else "",
                                    "point": plan.point.name}, indent=1, default=str) + "\n")
    return True, "", ""


def _settle(group: list[Step], results: dict[str, ToolResult]) -> PointResult | None:
    """After a group succeeded: the count checks, then partial → final names. None when all is well."""
    for step in group:                           # [outputs] written = "requested": exit 0 means all of it
        if step.sidecar_written is not None and step.sidecar is not None:
            write_atomic(step.sidecar, json.dumps({"written": step.sidecar_written, "source": "requested",
                                                   "tool": step.tag}) + "\n")
    for step in group:
        if step.count_check is None:
            continue
        product, sidecar, reader, key = step.count_check
        counted = read_count(product, reader)
        try:
            data = json.loads(sidecar.read_text(encoding="utf-8"))
            written = data["written_per_output"][key] if key else data["written"]   # a copy: its own share
        except (OSError, ValueError, KeyError, TypeError):
            written = None
        if counted is None or written is None or round(counted) != written:
            share = f" to {Path(key).name}" if key else ""
            message = (f"{step.tag} analysed {counted if counted is None else round(counted)} events; "
                       f"the producer wrote {written}{share} ({sidecar.name})")
            results.setdefault(step.tag, ToolResult(step.tag)).cause = "count"
            return PointResult(False, cause=step.tag, message=message, tools=results)
        results[step.tag].message = f"count ok: {written} events"
    for step in group:
        for final, partial in step.products:
            if report_of(partial).exists():          # a report travels with its product
                report_of(partial).replace(report_of(final))
            if partial.exists():
                partial.replace(final)
            elif not final.exists():
                results.setdefault(step.tag, ToolResult(step.tag)).cause = "missing"
                return PointResult(False, cause=step.tag, message=f"{step.tag} did not write {final.name}", tools=results)
    return None


def empty_analyses(group: list[Step]) -> list[tuple[str, str]]:
    """A tool folder's `[checks] filled` (V195): its products' histograms with any entry. None filled is said, never
    failed: the analysis vetoed every event the producer wrote (the count check counts what it saw). (tag, what to
    say) each: a warning of the tool's, recorded with its attempt (V200)."""
    notes = []
    for step in group:
        kind, _, prefix = str(step.folder.get("checks", "filled", "")).partition(":")
        if kind != "yoda":
            continue
        for final, _partial in step.products:
            got = hepfiles.filled(final, prefix or "/RAW/") if formats.is_yoda(final) else None
            if got is not None and got[1] and not got[0]:
                notes.append((step.tag, f"no histogram filled (0 of {got[1]}) in {final.name}: every event was vetoed"))
    return notes


def _finished(plan: PointPlan, result: PointResult, bus, started: str = "") -> None:
    """A point ended: its live.json gone, its attempt recorded (V200), then said."""
    point_live.close(plan)
    verdict = "ok" if result.ok else "stopped" if result.stopped else "failed"
    blamed, cause = blame(result)
    said = result.cause if result.stopped and result.cause in ("requeued", "spare") else verdict      # V484, V596
    try:
        append_attempt(plan, {"started": started, "finished": now(), "identity": plan.identity, "cards": card_hashes(plan),
                              "verdict": verdict, "cause": cause, "blamed": blamed, "message": result.message,
                              "tools": {tag: r.kept() for tag, r in result.tools.items()}})
    except OSError as error:                       # a record that cannot be written: said, never the run's end
        bus.emit(plan.point.name, "", {"k": "note", "msg": f"   its attempt could not be recorded: {error}"})
    repeats: dict = {}
    for tag, tool in result.tools.items():                 # the messages said once, counted (doc:events)
        for level, counted in tool.repeats.items():
            repeats.setdefault(level, {})[tag] = counted
    bus.emit(plan.point.name, "", {"k": "point", "state": "done" if result.ok else said, "cause": result.cause,
                                   "msg": result.message, "res": str(plan.res), **({"repeats": repeats} if repeats else {}),
                                   **({"stage": plan.point.stage} if plan.point.stage else {})})


def blame(result: PointResult) -> tuple[str, str]:
    """(the tool to blame, how it ended) for an attempt (V200): ("", "") when it went well, ("", "stopped") when
    the user stopped it, ("", "requeued") for a point a `--jobs … --force` put back (V484), ("", "prelim") for [prelim], ("", "card") for a card its tool rejected at the point's start,
    ("", "changed") for a point whose inputs changed since configuration; a prepare step's failure blames "<tag>:prepare"."""
    if result.ok:
        return "", ""
    if result.stopped:
        return "", result.cause if result.cause in ("requeued", "spare") else "stopped"
    if result.cause in ("prelim", "card", "changed"):
        return "", result.cause
    tag = result.cause
    for candidate in (f"{tag}:prepare", tag):          # a prepare step's run is under its own tag
        tool = result.tools.get(candidate)
        if tool is not None and (tool.cause or tool.exit not in (0, None)):
            return candidate, tool.cause or "failed"
    return tag, "failed"


def _tidy(plan: PointPlan) -> None:
    """A finished point's working folder keeps its cards/ and config/ and the logs written there
    (<tag>.log, V157); its scratch files, copies and what its tools left go, unless the run keeps `work`
    (V149). The lock stays: another session may hold it. Never outside its configuration's logs/."""
    if keeping("work") or plan.folders is None or plan.out.parent != plan.folders.logs or not plan.out.is_dir():
        return
    for entry in plan.out.iterdir():
        if entry.name in ("cards", "config", HISTORY, LOCK_FILE, HOLDER_FILE, COMMANDS_FILE, CONTEXT_FILE) or (entry.suffix == ".log" and entry.is_file()):
            continue
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry)
        else:
            entry.unlink(missing_ok=True)


def _cleanup(plan: PointPlan) -> None:
    """FIFOs are removed when the point ends (doc:chains); files are kept, the context file too (V187: every tool's
    card and config, the point's record)."""
    for interface in plan.interfaces.values():
        if interface.kind == "fifo" and interface.path.exists() and stat.S_ISFIFO(interface.path.stat().st_mode):
            interface.path.unlink()
