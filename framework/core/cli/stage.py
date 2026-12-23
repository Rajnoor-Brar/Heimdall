"""`heimdall stage <stage> <AER> --attempt N --fence F` (rank 9, round 62 P5b; design 31 · 01 § The worker, 3): an
internal task's one subprocess, its progress said through the status pipe (`HEIMDALL_STATUS_FD`) as a standard tool
says it. `pack` packs a point's logs; `stats`, `plot` and `report` (round 64 P10s) run today's stages over the Run planned
again from its configs/ (`worker.planned_run`), through `late.py`: the Run's plot document written, then its sets
measured, its pages and compare figures drawn, or its report built; `draw --document` (a Run with none of them) writes
the document alone and says how to draw it. `sync` sends the Run to its Slurm site's clients, as a separate stage job."""

from __future__ import annotations

import argparse
import json
import os
import time

from core.cli.strict import Parser
from core.logging import pack
from core.primitives.errors import HeimdallError
from core.primitives.paths import records_root

STAGES = ("pack", "stats", "plot", "report", "sync")


def status(**message) -> None:
    """One status line to the worker, when it gave a pipe (src/Status.hh's shape)."""
    fd = os.environ.get("HEIMDALL_STATUS_FD")
    if fd is None:
        return
    line = json.dumps({"t": round(time.time(), 3), "v": 1, **message}) + "\n"
    try:
        os.write(int(fd), line.encode("utf-8"))
    except OSError:
        pass


def main(argv: list[str]) -> int:
    parser = Parser(prog="heimdall stage", description="run one internal stage of a Run")
    parser.add_argument("stage")
    parser.add_argument("aer", help="the Run, <A>/<E>/<R>")
    parser.add_argument("--attempt", type=int, required=True)
    parser.add_argument("--fence", type=int, default=0)
    parser.add_argument("--point", help="pack: the point whose logs are packed")
    parser.add_argument("--packaging", default="archive")
    parser.add_argument("--document", action="store_true", help="plot: the Run's plot document alone, nothing drawn")
    given = parser.parse_args(argv)
    if given.stage not in STAGES:
        raise HeimdallError(f"heimdall stage: no stage {given.stage!r}", hint=f"one of {', '.join(STAGES)}")
    if given.stage == "sync":
        from core.offices import site
        status(k="progress", done=0, total=1)
        run = records_root() / given.aer
        code = site.sync(run, attempt=given.attempt, end=lambda: sync_end(run, given.attempt))
        status(k="progress", done=1, total=1)
        return code
    if given.stage != "pack":
        return late_stage(given.stage, given.aer, document=given.document)
    if not given.point:
        raise HeimdallError("heimdall stage pack: name the point (--point P)")
    attempt = records_root() / given.aer / "logs" / f"{given.attempt:03d}"
    status(k="progress", done=0, total=1)
    done = pack.pack_point(attempt, given.point, packaging=given.packaging)
    status(k="progress", done=1, total=1)
    print(f"{given.point}: {done.rows} rows from {done.sources} file(s)"
          + (f", {len(done.mismatched)} mismatched: the .avro kept" if done.mismatched else ""))
    return 1 if done.mismatched else 0


def sync_end(run, attempt: int) -> dict:
    """The attempt's end line as a synced copy holds it: its points' verdict, as the overseer's own will say."""
    from core.execution import workdb
    from core.primitives import fileio
    conn = workdb.read_only(run / "live" / "work.db")
    try:
        return {"format": 1, "kind": "end", "attempt": attempt, "at": fileio.iso(), "verdict": workdb.verdict(conn),
                "points": workdb.counted(conn), "by": "sync"}
    finally:
        conn.close()


def late_stage(stage: str, aer: str, *, document: bool = False) -> int:
    """`stats`, `plot` or `report` over the Run at `aer` (today's `stages.run_stats`, `run_plot`, `run_report`): 1 when
    a set, a page or the report failed. Every point is drawn: a launch's `--points` narrows what runs, not what its
    Run draws, as a run's points from earlier launches are its too. The report is built once every point of the Run is
    finished, whichever launches ran them, and skipped until then. `document`: the plot document alone and the line
    saying how to draw it (today's `stages.say_not_drawn`)."""
    from core.cli import late
    from core.execution.worker import planned_run
    from core.execution.settings import run_options
    from plots import progress
    os.environ[late.RUN_VAR] = aer
    planned = planned_run(records_root() / aer)
    say = progress.Reporter(lambda text: print(text, flush=True), of=aer)
    status(k="progress", done=0, total=1)
    found = late.run_document(planned.errand, planned.configuration, planned.combined or planned.every, say)
    if found is None:
        print(f"{stage}: the Run has no [plot]: nothing to do")
        status(k="progress", done=1, total=1)
        return 0
    if document:
        from core.tools import tools_point
        print(f"plot: not drawn (no plot stage): heimdall draw "
              f"{tools_point.run_dir(planned.errand, planned.configuration)} draws it", flush=True)
        status(k="progress", done=1, total=1)
        return 0
    if stage == "report" and (left := late.unfinished(planned))[0]:       # the launch that finishes the Run builds it
        print(f"report: skipped, {late.not_finished(*left)}", flush=True)
        status(k="progress", done=1, total=1)
        return 0
    options = run_options(records_root() / aer)
    bad = late.on_document(*found, say, {stage}, force=bool(options.get("restat")),
                           redraw=bool(options.get("redraw")))
    if stage == "plot":
        bad += late.draw_compares([found], say)
        across, written = late.plotdoc.write_across(planned.errand) if planned.errand.name is not None else (None, False)
        if across is not None:
            print(f"plot: {'wrote ' + str(across) + ': ' if written else ''}heimdall draw "
                  f"{late.config_name(planned.errand)}/across draws this Run with the others of {across.parent.name}")
    status(k="progress", done=1, total=1)
    print(f"{stage}: {bad} failed" if bad else f"{stage} done")
    return 1 if bad else 0
