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

from core.execution import settings as runs_settings
from core.execution import workdb
from core.execution.foreman import Foreman
from core.execution.overseer import Overseer, rundir
from core.primitives.errors import HeimdallError
from core.primitives.paths import records_root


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


def overseer(record: Path, attempt: int, *, settings: dict, workers: str | None, cores: int | None) -> int:
    """The overseer and `f00` until the run's end; 0 when it ended `done`, else 1."""
    conn = workdb.read_only(record / "live" / "work.db")
    try:
        meta = workdb.meta(conn)
        run = meta["run"]
        local = json.loads(meta.get("local") or "{}")
        found = conn.execute("SELECT intensity, packaging FROM launches WHERE launch = ?", (attempt,)).fetchone()
    finally:
        conn.close()
    if found is None:
        raise HeimdallError(f"{record}: no launch {attempt} in its work.db")
    intensity, packaging = found
    cores = cores or settle(local)
    folder = rundir(run)
    desk, beats = f"ipc://{folder}/overseer.desk", f"ipc://{folder}/overseer.beats"
    boss = Overseer(record, attempt, desk=desk, beats=beats, settings=settings, level=intensity, packaging=packaging)

    async def both() -> int:
        boss.start()
        f00 = Foreman(record, who="f00", cores=cores, workers=workers, settings=settings, context=boss.context,
                      rundir=folder, up=boss.inner)
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, boss.stop)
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
                shutil.rmtree(folder, ignore_errors=True)
        return 0 if boss.verdict == "done" else 1

    return _run(both())


def foreman(record: Path, *, settings: dict, workers: str | None, cores: int | None, job: str = "",
            slots: int | None = None) -> int:
    """A foreman joining by `live/endpoint` until its workers have left; its exit code (3: orphaned)."""
    return _run(Foreman(record, job=job, cores=cores, workers=workers, settings=settings, slots=slots).serve())


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="heimdall staff", description="run one of a launch's staff")
    parser.add_argument("kind", choices=("overseer", "foreman"))
    parser.add_argument("aer", help="the Run, <A>/<E>/<R>")
    parser.add_argument("--attempt", type=int, help="overseer: the launch it oversees")
    parser.add_argument("--cores", type=int, help="its foreman's cores (the usable cores by default)")
    parser.add_argument("--workers", choices=("process", "inline"), help="over [runs] workers")
    parser.add_argument("--job", default="", help="foreman: its Slurm job")
    parser.add_argument("--slots", type=int, help="foreman: its workers (a Slurm job's, from its script)")
    parser.add_argument("--runs", default="{}", help="[runs] over its defaults, as JSON")
    given = parser.parse_args(argv)
    record = _record(given.aer)
    settings = json.loads(given.runs)
    runs_settings.runs(settings)                     # an unknown or mistyped key refused here
    if given.kind == "overseer":
        if given.attempt is None:
            raise HeimdallError("heimdall staff overseer: name the attempt (--attempt N)")
        return overseer(record, given.attempt, settings=settings, workers=given.workers, cores=given.cores)
    return foreman(record, settings=settings, workers=given.workers, cores=given.cores, job=given.job,
                   slots=given.slots)
