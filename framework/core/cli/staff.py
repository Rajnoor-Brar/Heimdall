"""`heimdall staff overseer|foreman <AER> …` (rank 9, round 62 P6e; design 31 · 01 § The overseer, § The foreman): a
launch's staff as processes. The initiator starts `staff overseer` (step 7), which hosts its own foreman `f00` over
`inproc://`; on Slurm (round 63) each job runs `staff foreman`. The event loop is uvloop's where it is installed."""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import os
import shutil
import signal
from pathlib import Path

from core.cli.strict import Parser
from core.execution import settings as runs_settings
from core.execution import workdb
from core.execution.foreman import Foreman, start_server
from core.execution.overseer import Overseer, keep_states, rundir
from core.primitives.errors import HeimdallError
from core.primitives.paths import records_root, usable_cores


def _loop_factory():
    try:
        import uvloop
    except ImportError:
        return None
    return uvloop.new_event_loop


def _run(coroutine) -> int:
    factory = _loop_factory()
    with asyncio.Runner(loop_factory=factory) as runner:
        return runner.run(coroutine)


def _record(aer: str) -> Path:
    record = records_root() / aer
    if not (record / "live" / "work.db").is_file():
        raise HeimdallError(f"{aer}: no live/work.db", where=str(record), hint="a Run is launched by heimdall run")
    return record


def settle(local: dict) -> int | None:
    """A direct run's `[local]` (P0d), at the overseer's start: its CPUs as this process's affinity, which every process
    it starts inherits (`sizing.cpus` kept them within the usable ones), and its niceness; f00's cores. None on Slurm."""
    if not local:
        return None
    usable = os.sched_getaffinity(0)
    cpus = [c for c in local.get("cpus", []) if c in usable]   # a launch from a wider taskset: never widened here
    if cpus:
        os.sched_setaffinity(0, cpus)
    if int(local.get("nice", 0)) > os.nice(0):
        os.nice(int(local["nice"]) - os.nice(0))
    return len(cpus) or None


def binds(merged: dict | None, folder: Path) -> tuple[str, str]:
    """The overseer's desk and beats. Direct (`merged` None): `ipc://` in its rundir, no TCP port (RD5). Slurm:
    `tcp://*:<[slurm] port>` and the port after it, or ephemeral ports."""
    if merged is None:
        return f"ipc://{folder}/overseer.desk", f"ipc://{folder}/overseer.beats"
    port = int(merged.get("port") or 0)
    return (f"tcp://*:{port}", f"tcp://*:{port + 1}") if port else ("tcp://*:*", "tcp://*:*")


def overseer(record: Path, attempt: int, *, settings: dict, workers: str | None, cores: int | None) -> int:
    """The overseer and `f00` until the run's end, or its job's (handed over); 0 when it ended `done` or handed over,
    else 1."""
    conn = workdb.read_only(record / "live" / "work.db")
    try:
        meta = workdb.meta(conn)
        run = meta["run"]
        local = json.loads(meta.get("local") or "{}")
        found = conn.execute("SELECT intensity, packaging, scheduler FROM launches WHERE launch = ?",
                             (attempt,)).fetchone()
    finally:
        conn.close()
    if found is None:
        raise HeimdallError(f"{record}: no launch {attempt} in its work.db")
    from core.watcher import find
    if find.end_line(record, attempt) is not None:      # ended: by `runs -s`, or by an overseer Slurm then requeued
        print(f"{record}: launch {attempt} has ended: nothing to oversee")
        (record / "live" / "endpoint").unlink(missing_ok=True)
        if (record / "live" / "overseer.state").exists():
            keep_states(record, attempt)
        return 0
    from core.execution import chain
    if chain.not_started(record, attempt, meta.get("aer", record.name), by="overseer"):    # a chain's, its turn come on Slurm
        return 1
    intensity, packaging, scheduler = found
    folder = rundir(run)
    slurm = scheduler == "slurm"
    merged = json.loads((record / "run" / "slurm.json").read_text(encoding="utf-8")) if slurm else None
    desk, beats = binds(merged, folder)
    if slurm:                                          # its job's CPUs, one its own; TCP with CURVE (P7b)
        cores = cores or max(usable_cores() - 1, 1)
    else:
        cores = cores or settle(local)
    boss = Overseer(record, attempt, desk=desk, beats=beats, settings=settings, level=intensity, packaging=packaging,
                    secure=slurm, advertise=str(merged.get("advertise", "")) if slurm else "")

    if (workers or boss.settings["workers"]) == "process":
        start_server()                                 # before the overseer plans the Run again, in a thread

    async def both() -> int:
        boss.start()
        f00 = Foreman(record, who="f00", cores=cores, workers=workers, settings=settings, context=boss.context,
                      rundir=folder, up=boss.inner, slots=cores if slurm else None, secure=slurm)
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, boss.stop)
        if slurm:                                        # its job's time is nearly out: the Run handed over
            loop.add_signal_handler(signal.SIGUSR1, boss.walltime)
            boss.on_handover = f00.leave
        foreman = asyncio.ensure_future(f00.serve(run=boss.run))
        try:
            await boss.serve()
            if not foreman.done():                       # stopped by a signal: f00 goes with its overseer
                f00.quit()
            with contextlib.suppress(asyncio.TimeoutError, asyncio.CancelledError):
                await asyncio.wait_for(asyncio.shield(foreman), float(boss.settings["kill_grace"]) + 5)
        finally:
            foreman.cancel()
            with contextlib.suppress(BaseException):
                await foreman
            boss.close()
            if boss.ended:                               # the working copy and the sockets' folder go with the run
                boss.keep_states()                       # a last write of f00's after the overseer's end
                shutil.rmtree(folder, ignore_errors=True)
            elif boss.successor:                         # a foreman on this node keeps its sockets there
                for left in folder.glob("work.db*"):
                    left.unlink(missing_ok=True)
        return 0 if boss.verdict == "done" or boss.successor else 1

    return _run(both())


def foreman(record: Path, *, settings: dict, workers: str | None, cores: int | None, job: str = "",
            slots: int | None = None, who: str = "", stage: str = "", stop_before: float | None = None) -> int:
    """A foreman joining by `live/endpoint` until its workers have left; its exit code (3: orphaned). On Slurm, SIGUSR1
    is its walltime (F3), SIGTERM its end."""
    boss = Foreman(record, who=who, job=job, cores=cores, workers=workers, settings=settings, slots=slots, stage=stage,
                   stop_before=stop_before)

    async def go() -> int:
        loop = asyncio.get_running_loop()
        loop.add_signal_handler(signal.SIGUSR1, boss.walltime)
        loop.add_signal_handler(signal.SIGTERM, boss.leave)
        return await boss.serve()

    return _run(go())


def main(argv: list[str]) -> int:
    parser = Parser(prog="heimdall staff", description="run one of a launch's staff")
    parser.add_argument("kind", choices=("overseer", "foreman", "chain"))
    parser.add_argument("aer", help="the Run, <A>/<E>/<R>")
    parser.add_argument("--manifest", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--attempt", type=int, help="overseer: the launch it oversees")
    parser.add_argument("--cores", type=int, help="its foreman's cores (the usable cores by default)")
    parser.add_argument("--workers", choices=("process", "inline"), help="over [runs] workers")
    parser.add_argument("--job", default="", help="foreman: its Slurm job")
    parser.add_argument("--slots", type=int, help="foreman: its workers (a Slurm job's, from its script)")
    parser.add_argument("--who", default="", help="foreman: its id, given by the overseer that submitted it")
    parser.add_argument("--stage", default="", help="foreman: the stage of a stage foreman")
    parser.add_argument("--stop-before", type=float, help="foreman: seconds before its job's end it takes no more")
    parser.add_argument("--runs", default="{}", help="[runs] over its defaults, as JSON")
    given = parser.parse_args(argv)
    if given.kind == "chain":
        if given.manifest is None:
            raise HeimdallError("heimdall staff chain: name its manifest (--manifest FILE)")
        from core.execution import chain
        from core.cli.run import sweep
        requests, options = chain.load(given.manifest)
        return sweep(requests, options)
    record = _record(given.aer)
    settings = json.loads(given.runs)
    runs_settings.runs(settings)                     # an unknown or mistyped key refused here
    if given.kind == "overseer":
        if given.attempt is None:
            raise HeimdallError("heimdall staff overseer: name the attempt (--attempt N)")
        return overseer(record, given.attempt, settings=settings, workers=given.workers, cores=given.cores)
    return foreman(record, settings=settings, workers=given.workers, cores=given.cores, job=given.job,
                   slots=given.slots, who=given.who, stage=given.stage, stop_before=given.stop_before)
