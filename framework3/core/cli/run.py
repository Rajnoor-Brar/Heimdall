"""`heimdall run <config> [configuration] …` (rank 9, round 62 P6e; design 31 · 01 § The initiator): steps 1–8. It
plans and writes the launch (`core.execution.initiator.initiate`), starts its overseer detached, prints what it
launched, and with `--wait` prints the Run's plain lines until the end (`core.ui.printers.plain`, P9c), exiting 0
only on `done`. On a terminal, without `--wait` or `--detach`, it opens the app on Watch for its Run (06, A16).
`--plan` prints the plan (`core.ui.printers.plan`) and launches nothing, and `--why` what would run and why (P10a). The default stages are today's, all but
`report` (round 64 P10s); the plot checks (`PlotChecks`) run before anything is planned or launched."""

from __future__ import annotations

import argparse
import json
import sys

from core.execution import initiator
from core.execution import settings
from core.tools.request import RunRequest

STAGES = "pre,points,combine,post,stats,plot"     # today's stages.DEFAULT


class PlotChecks:
    """`plots.plot_checks` for `planning.build_plans` (its `checks`), as today's `session_plan` calls them."""

    @staticmethod
    def before(errand) -> None:
        from plots import plot_checks
        plot_checks.validate(errand)

    @staticmethod
    def after(errand, configuration, plans: list) -> None:
        from plots import plot_checks
        plot_checks.check_texts(errand, plans)
        plot_checks.check_plot_from(errand, configuration, plans)
        plot_checks.check_figures(errand, configuration)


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
    parser.add_argument("--wait", action="store_true", help="print the run's plain lines until its end")
    parser.add_argument("--detach", action="store_true", help="launch and return, opening nothing")
    parser.add_argument("--plan", action="store_true", help="print the plan and launch nothing")
    parser.add_argument("--why", action="store_true",
                        help="for each point that would run, what changed since it last completed; run nothing")
    parser.add_argument("--with", dest="scheduler", choices=("direct", "slurm"), default="direct",
                        help="direct: on this machine (default); slurm: an overseer job and foreman jobs")
    parser.add_argument("--workers", choices=("process", "inline"), help=argparse.SUPPRESS)
    parser.add_argument("--runs", default="{}", help=argparse.SUPPRESS)      # [runs] over its defaults, as JSON
    given = parser.parse_args(argv)
    runs = json.loads(given.runs)
    merged = settings.runs(runs)                     # refuses an unknown key before anything is written
    request = RunRequest(config=given.config, configuration=given.configuration, overrides=tuple(given.sets),
                         points=given.points, stages=given.stages, rerun=given.rerun, wait=given.wait,
                         argv=tuple(argv))
    if given.why:
        from core.tools import planning
        from core.ui.printers.plan import print_why
        planned = planning.build_plans(request, given.configuration, checks=PlotChecks)
        print_why(planned.errand, planned.configuration, planned.plans, post_plan=planned.post, pre_plan=planned.pre,
                  combined=planned.combined)
        return 0
    if given.plan:
        return plan(request, given.configuration, given.scheduler)
    made = initiator.initiate(request, given.configuration, argv=["run", *argv], intensity=given.intensity,
                              packaging=given.packaging, scheduler=given.scheduler,
                              lost_after=float(merged["lost_after"]), checks=PlotChecks)
    process = initiator.start(made, runs=runs, workers=given.workers)
    initiator.follow(made, process, wait=False)
    if given.wait:
        from core.ui.printers import plain
        verdict = plain.follow(made.record, lost_after=float(merged["lost_after"]),
                               gone=lambda: initiator.overseer_gone(process))
        if not isinstance(process, str):
            process.wait(float(merged["lost_after"]) + 60)   # its staff gone before we are
        return 0 if verdict == "done" else 1
    if not given.detach and sys.stdin.isatty() and sys.stdout.isatty():
        from core.ui.app import open_app
        return open_app("watch", made.record)
    return 0


def plan(request, key: str | None, scheduler: str) -> int:
    """`--plan`: the plan printed, with how many workers and why (P0d), and nothing written."""
    from core.execution.initiator import workers_of
    from core.tools import planning
    from core.ui.printers.plan import print_plan
    planned = planning.build_plans(request, key, checks=PlotChecks)
    slurm = None
    if scheduler == "slurm":
        from core.execution import slurm as slurmmod
        slurm = slurmmod.settings(planned.configuration)
    staffing = workers_of(planned, slurm)
    from core.logging import catalogue
    for notice in staffing["notices"]:
        print(f"note: {catalogue.render({'code': notice['code'], 'args': notice.get('args', {})})}")
    at = staffing["workers"] if isinstance(staffing["workers"], int) else 1
    print_plan(planned.errand, planned.configuration, planned.plans, post_plan=planned.post, pre_plan=planned.pre,
               combined=planned.combined, rerun=request.rerun, every=planned.every, workers=staffing["how"], at=at)
    return 0
