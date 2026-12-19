"""`heimdall run <config> [configuration] …` (rank 9, round 62 P6e; design 31 · 01 § The initiator): steps 1–8. It
plans and writes the launch (`core.execution.initiator.initiate`), starts its overseer detached, prints what it
launched, and with `--wait` follows the overseer's state until the end (A13), exiting 0 only on `done`. Until round
64 the default stages are `pre,points,combine,post` (Q3): stats, plot and report still run with today's heimdall."""

from __future__ import annotations

import argparse
import json

from core.execution import initiator
from core.execution import settings
from core.primitives.errors import HeimdallError
from core.tools.request import RunRequest

STAGES = "pre,points,combine,post"
LATER = ("stats", "plot", "report")                # round 64's (Q3 a)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="heimdall run", description="launch a Run on this machine")
    parser.add_argument("config", help="the errand, as today's heimdall names it")
    parser.add_argument("configuration", nargs="?", help="its configuration (the errand's default when left out)")
    parser.add_argument("-D", dest="sets", action="append", default=[], metavar="KEY=VALUE", help="a key set")
    parser.add_argument("--points", help="the points to run")
    parser.add_argument("--stages", default=STAGES, help=f"the stages to run (default {STAGES})")
    parser.add_argument("--rerun", action="store_true", help="run again what is complete")
    parser.add_argument("--intensity", type=int, default=2, choices=range(6), help="the logs' level, 0–5")
    parser.add_argument("--packaging", default="normal", choices=("throughput", "normal", "archive"))
    parser.add_argument("--wait", action="store_true", help="follow the run until its end")
    parser.add_argument("--with", dest="scheduler", choices=("direct", "slurm"), default="direct",
                        help="direct: on this machine (default); slurm: an overseer job and foreman jobs")
    parser.add_argument("--workers", choices=("process", "inline"), help=argparse.SUPPRESS)
    parser.add_argument("--runs", default="{}", help=argparse.SUPPRESS)      # [runs] over its defaults, as JSON
    given = parser.parse_args(argv)
    later = [s for s in given.stages.split(",") if s.strip() in LATER]
    if later:
        raise HeimdallError(f"heimdall run --stages {given.stages}: {', '.join(later)} move into the new tree in "
                            "round 64", hint="run them with today's heimdall")
    runs = json.loads(given.runs)
    merged = settings.runs(runs)                     # refuses an unknown key before anything is written
    request = RunRequest(config=given.config, configuration=given.configuration, overrides=tuple(given.sets),
                         points=given.points, stages=given.stages, rerun=given.rerun, wait=given.wait,
                         argv=tuple(argv))
    made = initiator.initiate(request, given.configuration, argv=["run", *argv], intensity=given.intensity,
                              packaging=given.packaging, scheduler=given.scheduler,
                              lost_after=float(merged["lost_after"]))
    process = initiator.start(made, runs=runs, workers=given.workers)
    verdict = initiator.follow(made, process, wait=given.wait)
    if given.wait and not isinstance(process, str):
        process.wait(float(merged["lost_after"]) + 60)       # its staff gone before we are
    return 0 if verdict in (None, "done") else 1
