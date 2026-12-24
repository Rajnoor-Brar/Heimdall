"""`heimdall run <config> [configuration] …` (rank 9, round 62 P6e; design 31 · 01 § The initiator): steps 1–8. It
plans and writes the launch (`core.execution.initiator.initiate`), starts its overseer detached, prints what it
launched, and with `--wait` prints the Run's plain lines until the end (`core.ui.printers.plain`, P9c), exiting 0
only on `done`. On a terminal, without `--wait` or `--detach`, it opens the app on Watch for its Run (06, A16).
`--plan` prints the plan (`core.ui.printers.plan`) and launches nothing, and `--why` what would run and why (P10a). The default stages are today's, all but
`report` (round 64 P10s); the plot checks (`PlotChecks`) run before anything is planned or launched. Round 65 P10d3
carries today's `--show-config`, `--card`, `--overwrite`, `--new-serial` and `--mark` (with the configuration's `mark`
key, which the launch had not given); what else today's took is refused by `core/cli/INVENTORY.toml`."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace

from core.cli import view
from core.cli.strict import Parser
from core.errand import config_imports, schema
from core.execution import initiator
from core.execution import settings
from core.primitives.errors import HeimdallError
from core.tools.request import RunRequest


def _intensity(value: str) -> int:
    """--log-intensity: a level by number or name (design 31 · 03; `--logs` is `--log-intensity verbose`)."""
    from core.logging import catalogue
    try:
        return catalogue.intensity(value if not value.isdigit() else int(value))
    except (HeimdallError, ValueError) as error:
        raise argparse.ArgumentTypeError(str(error)) from None

STAGES = "pre,points,combine,post,stats,plots"     # today's stages.DEFAULT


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


def parser() -> argparse.ArgumentParser:
    out = Parser(prog="heimdall run", description="launch a Run on this machine")
    out.add_argument("config", help="the errand, <A>/<E>, or a Run, <A>/<E>/<R>, as it ran")
    out.add_argument("configuration", nargs="?", help="its configuration (the errand's default when left out)")
    out.add_argument("-D", "--define", dest="overrides", action="append", default=[], metavar="KEY=VALUE",
                     help="override one value for this command (repeatable), in the file's own names: -D errand.events=100")
    out.add_argument("--points", help="the points to run")
    out.add_argument("--stages", default=STAGES, help=f"the stages to run (default {STAGES})")
    from core.cli.parse import add_keep
    add_keep(out)
    out.add_argument("--restat", action="store_true", help="measure every stats set again")
    out.add_argument("--redraw", action="store_true", help="draw every stats drawing again")
    out.add_argument("--rerun", action="store_true", help="run again what is complete")
    out.add_argument("--log-intensity", "--intensity", type=_intensity, default=2, metavar="0-5|NAME",
                     help="what the logs keep: a level, 0–5 or its name (silence, emergencies, standard, debug, verbose, traces); default standard")
    out.add_argument("--log-packaging", "--packaging", default="normal", choices=("throughput", "normal", "archive"),
                     help="how the logs are packed: throughput costs the run least, archive takes the least space")
    out.add_argument("--wait", action="store_true", help="print the run's plain lines until its end")
    out.add_argument("--detach", action="store_true", help="launch and return, opening nothing")
    out.add_argument("--plan", action="store_true", help="print the plan and launch nothing")
    out.add_argument("--why", action="store_true",
                     help="for each point that would run, what changed since it last completed; run nothing")
    out.add_argument("--show-config", action="store_true",
                     help="print each configuration's resolved values and where each came from; run nothing")
    out.add_argument("--card", metavar="TOOL", help="with --plan: that tool's card for the first point, each line with "
                                                   "where its value comes from")
    out.add_argument("--overwrite", action="store_true",
                     help="answers the question a Run with other points asks: overwrite it (its points the config has "
                          "not removed, the config's new ones appended)")
    out.add_argument("--new-serial", action="store_true",
                     help="answers the question a Run with other points asks: a new serial, that Run untouched")
    out.add_argument("--with-needs", action="store_true",
                     help="run first each configuration this one needs (its `needs` key) whose Run is not there yet")
    out.add_argument("--mark", metavar="NAME", help="mark the Run (over the one it has and its configuration's mark): a "
                                                   "letter or digit, then letters, digits, . _ + -, at most 40")
    out.add_argument("--with", dest="scheduler", choices=("direct", "slurm"),
                     help="direct: on this machine; slurm: an overseer job and foreman jobs; default [run] with in "
                          "heimdall.toml or machine.toml, else slurm on a login node (machine.toml has [slurm]), else direct")
    out.add_argument("--workers", choices=("process", "inline"), help=argparse.SUPPRESS)
    out.add_argument("--runs", default="{}", help=argparse.SUPPRESS)      # [runs] over its defaults, as JSON
    return out


#: What `heimdall plan` takes of `run`'s: what says what would run, nothing of how it is launched.
PLANS = ("config", "configuration", "overrides", "points", "stages", "rerun", "why", "show_config", "card", "scheduler", "with_needs", "mark")


def plan_parser() -> argparse.ArgumentParser:
    """`heimdall plan`, the alias of `run --plan`: those of `run`'s own arguments that a plan reads."""
    out = Parser(prog="heimdall plan", description="what heimdall run would do; nothing runs")
    for action in parser()._actions:
        if action.dest in PLANS:
            out._add_action(action)
    return out


def planned_argv(rest: list[str]) -> list[str]:
    """`heimdall plan REST` as `run` takes it: `--why` and `--show-config` already launch nothing."""
    return ["run", *rest, *([] if {"--why", "--show-config"} & set(rest) else ["--plan"])]


def main(argv: list[str]) -> int:
    given = parser().parse_args(argv)
    if given.mark is not None:                       # refused before anything is planned
        from core.errand import config_model
        config_model.check_mark(given.mark, "--mark")
    if given.card and not given.plan:
        raise HeimdallError("--card goes with --plan", hint="heimdall run CONFIG --plan --card TOOL")
    runs = json.loads(given.runs)
    merged = settings.runs(runs)                     # refuses an unknown key before anything is written
    request = RunRequest(config=given.config, configuration=given.configuration, overrides=tuple(given.overrides),
                         points=given.points, stages=given.stages, rerun=given.rerun, wait=given.wait, mark=given.mark,
                         keep=tuple(word.strip() for item in given.keep for word in item.split(",") if word.strip()), restat=given.restat, redraw=given.redraw,
                         card=given.card, show_config=given.show_config, overwrite=given.overwrite,
                         new_serial=given.new_serial, argv=tuple(argv))
    if given.show_config:
        from core.errand import config as configmod
        errand = configmod.load(given.config, sets=list(given.overrides))
        for line in show_config(errand, errand.runs(given.configuration)):
            print(line)
        return 0
    from core.errand import config as configmod
    errand = configmod.load(given.config, sets=list(given.overrides))
    keys, added, unmet = errand.runs(given.configuration), [], {}
    if any(errand.configurations[key].needs for key in keys):       # design 36, P4
        from core.cli import needs
        keys, added, unmet = needs.arrange(request, errand, keys, with_needs=given.with_needs)
        if not (given.plan or given.why):
            needs.refuse(request, errand, unmet)
    if len(keys) > 1:
        given.scheduler = scheduler_of(given.scheduler)
        return sweep([needs.of_it(request, key) if key in added else replace(request, configuration=key) for key in keys],
                     {"scheduler": given.scheduler, "intensity": given.log_intensity, "packaging": given.log_packaging,
                      "runs": runs, "workers": given.workers, "plan": given.plan, "why": given.why,
                      "detach": given.detach, "wait": given.wait, **({"unmet": unmet} if unmet else {})})
    request = replace(request, configuration=keys[0])
    given.configuration = keys[0]
    if given.why:
        from core.tools import planning
        from core.ui.printers.plan import print_why
        planned = planning.build_plans(request, given.configuration, checks=PlotChecks)
        print_why(planned.errand, planned.configuration, planned.plans, post_plan=planned.post, pre_plan=planned.pre,
                  combined=planned.combined)
        return 0
    given.scheduler = scheduler_of(given.scheduler)
    if given.plan:
        return plan(request, given.configuration, given.scheduler, unmet=unmet)
    made = initiator.initiate(request, given.configuration, argv=["run", *argv], intensity=given.log_intensity,
                              packaging=given.log_packaging, scheduler=given.scheduler,
                              lost_after=float(merged["lost_after"]), checks=PlotChecks,
                              notices=beside_live() if given.scheduler == "direct" else None, say=_say)
    give_mark(request, made.record)
    process = initiator.start(made, runs=runs, workers=given.workers)
    initiator.follow(made, process, wait=False)
    if given.wait:
        from core.ui.printers import plain
        verdict = plain.follow(made.record, attempt=made.attempt, lost_after=float(merged["lost_after"]),
                               gone=lambda: initiator.overseer_gone(process, made))
        if not isinstance(process, str):
            process.wait(float(merged["lost_after"]) + 60)   # its staff gone before we are
        return 0 if verdict == "done" else 1
    shown = "plain" if given.detach else view.view("console", live=True)
    if shown == "dashboard":
        from core.ui.printers import dash
        try:
            return 0 if dash.follow_run(made.record, lost_after=float(merged["lost_after"])) in (None, "done") else 1
        except KeyboardInterrupt:
            pass
    if shown == "console":
        from core.cli.app import open_app
        open_app("watch", made.record)
    if shown != "plain":
        from core.cli import jobs
        for line in jobs.left_run(made.record):
            print(line)
    return 0


def plan(request, key: str | None, scheduler: str, *, chained: list[str] = (), unmet: dict | None = None) -> int:
    """`--plan`: the plan printed, with how many workers and why (P0d), its tasks and what each waits for, and nothing
    written. `chained`: the configurations of the same command; `unmet`: `needs.arrange`'s."""
    from core.execution.initiator import workers_of
    from core.tools import planning, tools_point
    from core.ui.printers.plan import print_plan
    planned = planning.build_plans(request, key, checks=PlotChecks)
    if request.card:
        from core.tools import tools_check
        if not planned.plans:
            raise HeimdallError("--card: no point to show", hint="--points picks one")
        for line in tools_check.card_view(planned.plans[0], request.card):
            print(line)
        return 0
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
               combined=planned.combined, rerun=request.rerun, every=planned.every, workers=staffing["how"], at=at,
               mark=run_mark(request, planned.errand, planned.configuration,
                             tools_point.run_folders(planned.errand, planned.configuration).record))
    if planned.configuration.needs:
        from core.cli import needs
        for line in needs.lines(planned.errand, planned.configuration.key, chained, unmet or {}):
            print(line)
    if planned.every:
        from core.ui.printers.plan import graph_lines
        for line in graph_lines(initiator.graph_of(request, planned, slurm).tasks):
            print(line)
    return 0


def scheduler_of(typed: str | None) -> str:
    """How the points run (design 19 D10, today's `cli._via`): `--with`; else `[run] with` (heimdall.toml over
    machine.toml); else slurm on a Slurm login node, said; else direct. Inside a Slurm job the role is compute: direct."""
    from core.offices import site
    from core.primitives import paths
    if typed:
        return typed
    if setting := paths.run_with():
        print(f"[run] with is {setting}" + ("; --with direct runs it on this machine" if setting == "slurm" else ""),
              file=sys.stderr)
        return setting
    if site.role() == "login":
        print("this is a Slurm login node ([slurm] in machine.toml): the points go to Slurm (heimdall run --with slurm); "
              "--with direct runs them on this node", file=sys.stderr)
        return "slurm"
    return "direct"


def _say(line: str) -> None:
    """What a launch says while it waits, on stderr: at once, a pipe or not."""
    print(line, file=sys.stderr, flush=True)


def beside_live() -> list[dict]:
    """A direct launch's Warning for each other direct Run live on this machine (Q4 a): until a local queue is
    built, nothing waits for another, so the two share the cores. Found as `runs` finds them; one line each on stderr."""
    import socket
    from core.watcher import find, runs as found
    out = []
    for entry in found.scan():
        if not entry.live:
            continue
        begun = [line for line in find.attempts(entry.record) if line.get("kind") == "begin"
                 and line.get("attempt") == entry.attempt]
        if begun and begun[-1].get("host") == socket.gethostname() and begun[-1].get("scheduler") == "direct":
            print(f"{entry.aer} runs on this machine too: its points and these share its cores", file=sys.stderr)
            out.append({"code": "run.beside_live", "crit": 2, "args": {"aer": entry.aer}})
    return out


def run_mark(request, errand, configuration, record) -> tuple[str | None, str]:
    """A Run's mark (V223) and where it comes from: --mark, else the one its record has (a folder run again keeps what
    heimdall mark gave it), else its configuration's `mark` key; (None, "") for none. Today's `session_plan`'s."""
    from core.errand import config_chain
    from core.tools import record_snapshot
    if request.mark:
        return request.mark, "--mark"
    if (kept := record_snapshot.run_mark(record)) is not None:
        return kept or None, "its folder's"                    # "": cleared by heimdall mark, the key no more
    if configuration.mark:
        origin = configuration.origins.get("mark", "the configuration")
        return configuration.mark, origin.replace(f"[errand.{config_chain.CFGS}.", "[cfgs.")
    return None, ""


def give_mark(request, record) -> str | None:
    """The launched Run's mark written into its record (records/<A>/<E>/<R>/mark) and its plot document's [source].mark,
    before its overseer starts; nothing for an unmarked Run. Today's `session_plan.give_mark`, which the new launch
    lacked (round 65 P10d3: a configuration's `mark` key was never given)."""
    from core.errand import config as configmod
    from core.primitives.paths import records_root, results_root
    from core.tools import record_snapshot
    from plots import plotdoc
    errand, configuration = configmod.for_configuration(configmod.load(request.config, sets=request.overrides),
                                                        request.configuration)
    mark, _ = run_mark(request, errand, configuration, record)
    if mark and mark != record_snapshot.run_mark(record):
        record_snapshot.write_run_mark(record, mark)
        document = plotdoc.path_of(results_root() / record.relative_to(records_root()))
        if document.is_file():
            plotdoc.write_mark(document, mark, record_snapshot.run_labels(record))
    return mark


def show_config(errand, keys: list[str]) -> list[str]:
    """--show-config (V56): every resolved value of each configuration with the layer it came from (its
    own table, one it extends, [errand], the schema's default), each fixed quantity with where it was
    fixed, the interfaces (inferred from the chain), then every quantity and tool table with the file it came from,
    and each key of [stats], [ranking], [report] and [plot] a preset gave, in the file's own names."""
    order = [k for k in schema.keys("cfg") if k not in ("extends", "fixed")] + ["interfaces"]
    width = max(map(len, order)) + 2
    lines = []
    for key in keys:
        configuration = errand.configurations[key]
        lines.append(f"run {config_imports.run_name(errand, configuration)} ({errand.path}) · configuration {key}")
        fields = {"serial": configuration.serial, "name": configuration.run_folder, "folder": configuration.folder,
                  "title": configuration.title, "description": configuration.description, "mark": configuration.mark,
                  "events": configuration.events, "threads": configuration.threads,
                  "seed": configuration.seed,
                  "vary": configuration.vary, "plot_points": configuration.plot_points,
                  "combine": configuration.combine, "chain": configuration.chain, "pre": configuration.pre,
                  "post": configuration.post, "generate_cards": configuration.generate_cards,
                  "interfaces": configuration.prelim, "cluster": configuration.cluster}
        own = errand.raw.get("cfgs", {}).get(key, {})
        for name in order:
            value = fields.get(name)
            if value in (None, [], {}, "") and name not in configuration.origins:
                continue
            if name == "interfaces":
                origin = "inferred from the chain"
            else:
                origin = configuration.origins.get(name, f"[cfgs.{key}]" if name in own else "default")
            lines.append(f"  {name:{width}s} = {json.dumps(value, default=str):40s} {origin}")
        mine = own.get("fixed", {}) if isinstance(own.get("fixed"), dict) else {}
        for quantity, tag in configuration.fixed.items():
            if quantity in mine:
                origin = f"[cfgs.{key}].fixed"
            elif f"quantities.{quantity}" in errand.included and "fixed" not in errand.raw.get("quantities", {}).get(quantity, {}):
                origin = f"included from {errand.included[f'quantities.{quantity}']}"
            else:
                origin = f"[quantities.{quantity}].fixed"
            label = f"fixed {quantity}"
            lines.append(f"  {label:{width}s} = {json.dumps(tag, default=str):40s} {origin}")
    for quantity, q in errand.quantities.items():
        source = f"included from {errand.included[f'quantities.{quantity}']}" if f"quantities.{quantity}" in errand.included else "this file"
        lines.append(f"  quantity {quantity}: {len(q.values)} point(s){' (a compound field)' if q.silent else ''}   {source}")
    for tag, tool in errand.tools.items():
        source = f"included from {errand.included[f'tools.{tag}']}" if f"tools.{tag}" in errand.included else "this file"
        lines.append(f"  tool {tag} ({tool.uses})   {source}")
    for key, preset in errand.included.items():                       # what a preset gave: [stats], [ranking], …
        if key.split(".")[0] in config_imports.PRESET_TABLES:
            lines.append(f"  {key}   from {preset}")
    return lines


def sweep(requests: list[RunRequest], options: dict) -> int:
    """All configurations checked before writing launches; direct chains and Slurm afterany dependencies (P1b)."""
    import os
    from core.execution import chain, slurm
    from core.tools import planning, graph, tools_point
    from core.primitives.paths import records_root
    scheduler = options["scheduler"]
    needed: dict[str, dict[str, str]] = {}             # each configuration's `needs`
    for request in requests:
        if request.points:
            raise HeimdallError("--points does not select a sweep of configurations", hint="name one configuration")
        planned = planning.build_plans(request, request.configuration, checks=PlotChecks)
        needed[request.configuration] = planned.configuration.needs
        planning.refusals(request, planned)
        if not planned.every:
            raise HeimdallError(f"{request.configuration}: no point to run")
        if scheduler == "slurm":
            merged = slurm.settings(planned.configuration)
            staffing = initiator.workers_of(planned, merged)
            built = graph.build(planned, planning.stages_of(request, planned.configuration),
                                aer=tools_point.run_folders(planned.errand, planned.configuration).record.relative_to(
                                    records_root()).as_posix(),
                                overseer_cpus=initiator.overseer_cpus(merged))
            slurm.refuse_too_large(built.tasks, [int(size) for size in staffing["workers"]])
    if options.get("plan") or options.get("why"):
        from core.ui.printers.plan import print_why
        for request in requests:
            if options.get("plan"):
                plan(request, request.configuration, scheduler, chained=list(needed), unmet=options.get("unmet"))
            else:
                planned = planning.build_plans(request, request.configuration, checks=PlotChecks)
                print_why(planned.errand, planned.configuration, planned.plans, post_plan=planned.post,
                          pre_plan=planned.pre, combined=planned.combined)
        return 0
    if scheduler == "direct" and options.get("detach"):
        return chain.detach(requests, {**options, "detach": False})
    runs = options.get("runs", {})
    lost_after = float(settings.runs(runs)["lost_after"])
    beside = beside_live() if scheduler == "direct" else None      # before the chain's own Runs begin
    made: list = []
    begun: dict[str, initiator.Run] = {}
    submitted = []
    with chain.ending(made):
        for request in requests:
            run = initiator.initiate(request, request.configuration, argv=["run", *request.argv], scheduler=scheduler,
                                     intensity=options["intensity"], packaging=options["packaging"], checks=PlotChecks,
                                     lost_after=lost_after, notices=None if made else beside, chain_pid=os.getpid(), say=_say,
                                     needs=[{"aer": begun[name].aer, "attempt": begun[name].attempt, "rule": rule}
                                            for name, rule in needed[request.configuration].items() if name in begun])
            made.append(run)
            begun[request.configuration] = run
            give_mark(request, run.record)
        if scheduler == "direct":
            return chain.execute(made, runs=runs, workers=options.get("workers"))
        previous = None
        for run in made:
            if chain.stopped(run):                     # asked while the ones before it were submitted
                continue
            previous = initiator.submit(run, runs=runs, dependency=previous)
            submitted.append((run, previous))
            initiator.follow(run, previous, wait=False)
    if options.get("wait"):
        from core.ui.printers import plain
        verdicts = [(run.aer, plain.follow(run.record, attempt=run.attempt, lost_after=lost_after,
                                           gone=lambda run=run, job=job: initiator.overseer_gone(job, run))) for run, job in submitted]
        print("chain: " + "; ".join(f"{aer} {verdict}" for aer, verdict in verdicts))
        return 0 if all(verdict == "done" for _, verdict in verdicts) else 1
    return 0
