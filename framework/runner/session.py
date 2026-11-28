"""The run's orchestration: a request planned (build_plans), configured and refused before anything is written
(configured_plan, refusals), then run here (run_command: each configuration's stages, run_one), as a worker of its
own (background, follow_worker), or queued behind another run (queue_run, queue_sweep); and the queue's own commands
(cancel, forget, dispatch, prioritise). It reads a RunRequest, never the parsed command line, and never imports
cli: cli parses, dispatches and prints."""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import threading
import time
import sys
from dataclasses import dataclass, replace
from pathlib import Path

from . import config as configmod
from . import configure as configuremod
from .configure import given_stages
from . import stages as stagesmod
from . import execute, house, jobqueue, library, paths, plot, plotdoc, post, progress, record, runs, serials, sweep, tools
from .errors import HeimdallError, did_you_mean
from .request import RunRequest
from .paths import records_root
from .quantities import load_master
from .events import Bus, Hub, Journal, RunBus, RunLog
from .watch import view
from .stages import draw_run


#: The forms of a job's name, said once (doc:run-queue): every option naming a job takes them (job_ref), as JOB.
JOB_FORMS = "N, pid:N or id:<tail>"


RUN_FORMS = f"a job is {JOB_FORMS}"


def job_form(text: str) -> bool:
    """Whether `text` has a job's form (run_ref resolves it): digits, `pid:N` or `p:N`, `id:<t>`, or text holding a letter
    or a dash that is neither `pidN` nor holds a colon."""
    if re.fullmatch(r"\d+|(?:pid|p):\d+|id:.+", text):
        return True
    return ":" not in text and bool(re.search(r"[A-Za-z-]", text)) and not re.fullmatch(r"(?:pid|p)\d+", text)


@dataclass
class Planned:
    """One run, planned: what `heimdall run CONFIG CONFIGURATION` executes."""
    errand: configmod.Errand
    configuration: configmod.Configuration
    every: list                                    # every point's plan
    plans: list                                    # the points to run (--points)
    post: object                                   # the post stage's plan, or None
    pre: object                                    # the pre stage's plan, or None
    combined: list                                 # the combined groups (V35)
    written: bool = False                          # its config/ written at acceptance (configure.commit)


def build_plans(request, key: str | None, ask: bool = False) -> Planned:
    errand, configuration = configmod.for_configuration(configmod.load(request.config, sets=request.overrides), key)   # V179
    plot.validate(errand)                    # before anything is planned (V54): a [plot] typo costs no planning
    master = load_master(errand.assignment, errand.master_toml, errand.folder)
    points = sweep.points(errand, configuration)
    chosen = {p.index for p in sweep.select_points(errand, configuration, points, request.points)}
    into = request.into          # a worker's: the Run configuration chose, its config/ what it wrote
    if into is not None and into.name.split("_", 1)[0].isdigit():
        configuration.serial = int(into.name.split("_", 1)[0])
        configuration.serial_note = f"folder {configuration.serial:02d}: as configured"
    elif configuration.serial_auto:              # the Run by its recorded baseline, before one plan (auto-serial)
        serials.choose(errand, configuration)
    if into is None:                             # that Run with other points: its question (`ask`: configuration's)
        serials.approve(request, errand, configuration, ask=ask)
    pre_plan, plans = _planned_points(errand, configuration, master, points)
    if into is None and configuration.serial_auto and (changed := serials.changed_line(configuration, plans)):
        configuration.serial_lines.append(changed)
    serials.check_names(errand, plans)           # a point's folder in its Run's config/ (auto-serial)
    again = request.rerun and "points" in stages_of(request, configuration)   # the points run anew
    record.assign_seeds(plans, frozenset(p.point.name for p in plans if again and p.point.index in chosen
                                         and record.stale(p, request.rerun)))
    covering = {id(p) for p in tools.covering_points(plans)} if plans and into is None else set()
    for plan in plans:
        tools.finalise(plan, plan.seed)
        if into is not None:                     # as configured: checked there or at its start; changed, not run
            given = record.given_of(plan)
            plan.card_checked = bool(given.get("card_checked"))
            if given and given.get("identity") != plan.identity:
                plan.changed = CHANGED.format(config=request.configured_config or request.config)
        elif id(plan) in covering:
            tools.check_cards(plan)              # the tools read their cards (V59), cached by text
        else:                                    # every value's lines are read in the covering points: the rest at its start
            plan.card_checked = False
    if configuration.parallelism_auto:           # "auto" (V75): from the plans' cores
        configuration.parallelism = execute.auto_parallelism(plans)
    plot.check_texts(errand, plans)              # a placeholder typo costs no point run (V66) …
    plot.check_figures(errand, configuration)    # … nor a band's (V69), nor what a figure merges (V82)
    return Planned(errand, configuration, plans, [p for p in plans if p.point.index in chosen],
                   post.plan(errand, configuration, master, plans), pre_plan,
                   post.plan_combined(errand, configuration, master, plans))


def _planned_points(errand, configuration, master, points):
    """The pre stage and every point, planned in the configuration's folder, with their identities."""
    pre_plan = post.plan_pre(errand, configuration, master, points)
    plans = []
    for point in points:
        plan = tools.plan_point(errand, configuration, point, master, pre=pre_plan)
        plan.identity = record.identity(plan)
        if (configuration.library and not library.own_folder(plan)) or library.linked(plan):
            # the points library (points-library P4), but for a folder of the Run's own; or an adopted Run's point
            plan.library = library.key(plan)
        plans.append(plan)
    return pre_plan, plans


def overwrites(planned: Planned, stages=None) -> list:
    """What running would replace that was made from other inputs, under a serial the file sets (doc:errand-file):
    the pre stage and the chosen points, as the stages run them."""
    if planned.configuration.serial_auto:
        return []
    stages = stagesmod.STAGES if stages is None else stages
    return record.overwritten([s for s in ([planned.pre] if "pre" in stages and planned.pre is not None else [])
                               + (planned.plans if "points" in stages else [])])


def refusals(request, planned: Planned, *, alone: bool = True) -> None:
    """What refuses a run of `planned` before it executes: the one stage --stages names (pre or post) when it has not that stage (`alone`:
    in a sweep of runs it is skipped instead), a pre stage its points need, a set serial's promise (refuse_overwrites).
    Configuration says them, before anything detaches or queues."""
    errand, configuration, post_plan, pre_plan = planned.errand, planned.configuration, planned.post, planned.pre
    stages = stages_of(request, configuration)
    if configuration.library == "only":
        stages = stages & {"pre", "points"}
    if request.restat and "stats" not in stages:
        raise HeimdallError("--restat measures again, and this job's stages have no stats",
                            hint="leave --restat out, or name stats in --stages")
    if alone and stages == {"post"} and post_plan is None:
        raise HeimdallError(f"configuration '{configuration.key}' has no post tools", where=f"{errand.path}: [errand.cfgs.{configuration.key}].post")
    if alone and stages == {"pre"} and pre_plan is None:
        raise HeimdallError(f"configuration '{configuration.key}' has no pre tools", where=f"{errand.path}: [errand.cfgs.{configuration.key}].pre")
    if "points" in stages and "pre" not in stages and pre_plan is not None and not record.is_complete(pre_plan):
        raise HeimdallError(f"configuration '{configuration.key}': the pre stage is not complete, and the points need it",
                       hint="run --stages pre first (heimdall cluster's pre job does), or leave --stages out")
    refuse_overwrites(planned, request, stages)


def looks(request) -> bool:
    """Whether this `heimdall run` only looks (--plan, --why, --show-config, --stages plot): configured, nothing written."""
    return bool(request.why or request.plan or stages_of(request) == {"plot"} or request.show_config)


def configured_plan(request, key: str, alone: bool = True) -> Planned:
    """One configuration, configured: its plan and, for a run that executes, what would refuse it (`alone`: the
    command's one configuration)."""
    planned = build_plans(request, key, ask=not looks(request))
    if not looks(request):
        refusals(request, planned, alone=alone)
    return planned


def refuse_overwrites(planned: Planned, request, stages=None) -> None:
    """A set serial's promise: a changed configuration never overwrites what it made, unless --rerun says to."""
    changed = [] if request.rerun else overwrites(planned, stages)
    if changed:
        c = planned.configuration
        names = ", ".join(s.point.name if hasattr(s, "point") else "pre" for s in changed[:4]) + (", …" if len(changed) > 4 else "")
        where = c.origins.get("serial", "[errand]").replace("[errand.cfgs.", "[cfgs.")   # a v3 file: its own names
        raise HeimdallError(f"configuration '{c.key}': {len(changed)} of its points in {tools.run_dir(planned.errand, c)} were "
                       f"made from other inputs ({names}); running would overwrite them",
                       where=f"{planned.errand.path}: {where}",
                       hint=f"serial = {c.serial + 1} gives a fresh folder; or leave serial out and the runner numbers it; "
                            f"--rerun replaces them; --why says what changed")


def journal_path(errand, configuration) -> Path:
    """records/<A>/<E>/<R>/status.jsonl: a --journal run's events, which heimdall watch --file follows."""
    return tools.run_folders(errand, configuration).journal


def header(number: int, configuration) -> str:
    """'run 02 - Beam energies -': a run's place in a sweep of runs, and its title (V38)."""
    return f"run {number:02d} - {configuration.title} -"


def _print_stage(title: str, stage, errand) -> None:
    print(f"{title}   identity {stage.identity[:12]}")
    for line in tools.describe(stage, errand)[1:]:
        print(line)
    print(f"  results {stage.res}   ({'complete' if record.is_complete(stage) else 'to run'})")


def run_title(errand, configuration, plans, tag: str | None = None) -> str:
    """A run's title, two lines (the user's form, 2026-10-26):

        zeus_validation · 12  ·  generator_pdf [nlo]
           - 16 point(s), 1000000 events, 1 threads, 19 at once (~38 of 24 cores)

    the run's name, its record's serial (none when the folder has none) and the configuration, with its tag when
    it has one; then its size."""
    serial = re.match(r"(\d+)_", tools.run_dir(errand, configuration).name)
    own = configmod.run_name(errand, configuration)
    head = f"{own} · {serial.group(1)}  ·  {configuration.key}" if serial else f"{own}  ·  {configuration.key}"
    head += f" [{tag}]" if tag else ""
    return (f"{head}\n   - {len(plans)} point(s), {configuration.event_count} events, {configuration.threads} threads"
            + parallel_note(configuration, plans))


def parallel_note(configuration, plans) -> str:
    """', 4 at once (~52 of 24 cores)' for the title and --plan; nothing when one at a time (V36)."""
    if configuration.parallelism <= 1 or not plans:
        return ""
    each = max(execute.cores(p) for p in plans)
    return f", {configuration.parallelism} at once (~{configuration.parallelism * each} of {os.cpu_count()} cores)"


def crowded(configuration, plans) -> str:
    """A warning when the points at once want more cores than the machine has."""
    if configuration.parallelism <= 1 or not plans:
        return ""
    each = max(execute.cores(p) for p in plans)
    if configuration.parallelism * each <= (os.cpu_count() or 1):
        return ""
    return (f"parallelism {configuration.parallelism} × ~{each} cores a point is more than the {os.cpu_count()} "
            f"here: lower threads, shards or parallelism, or accept the oversubscription")


def totality_pages(errand, configuration, points: list) -> tuple[int, str]:
    """The pages per object the totality set draws (V195: its own axes, not plot_points'), and what other sets
    the configuration draws, for --plan's plot line."""
    try:
        spec = sweep.set_entries({sweep.TOTALITY: sweep.totality(configuration, points)}, sweep.TOTALITY)[0]
        count = len(sweep.set_cells(errand, points, spec)[0])
    except Exception:                    # a count never stops a plan (listed points' KeyError): plot_points'
        count = len(sweep.pages(configuration, points))
    drawn = configuration.draw
    others = ([s for s in drawn if s != sweep.TOTALITY] if isinstance(drawn, list)
              else [s for s in (errand.plot or {}).get("sets", {}) if s != sweep.TOTALITY] if "plot" in configuration.stages else [])
    return count, f", and {len(others)} more set(s) ({', '.join(others)})" if others else ""


def print_plan(errand, configuration, plans, post_plan=None, pre_plan=None, combined=(), tag=(None, ""), rerun=False) -> None:
    print(f"run {configmod.run_name(errand, configuration)} ({errand.path}) · configuration {configuration.key}: {len(plans)} point(s), "
          f"{configuration.event_count} events, {configuration.threads} threads" + parallel_note(configuration, plans))
    if tag[0]:
        print(f"tag: {tag[0]} ({tag[1]})")
    if crowded(configuration, plans):
        print(f"note: {crowded(configuration, plans)}")
    for note in notes_of(plans):
        print(f"note: {note}")
    if own := library.own_line(plans, configuration):
        print(own)
    for line in rerun_lines(plans) if rerun else ():
        print(line)
    for warning in tools.meta_notes(errand):                    # V97
        print(f"warning: {warning}")
    if configuration.serial_note:
        print(f"note: {configuration.serial_note} (no serial set: the runner numbers the folder)")
    for line in configuration.serial_lines:
        print(line)
    if not configuration.serial_auto:
        changed = record.overwritten([s for s in (pre_plan, *plans) if s is not None])
        if changed:
            print(f"warning: {len(changed)} of these were made from other inputs: running refuses to overwrite them "
                  f"(serial = {configuration.serial + 1}, or --rerun)")
    if configuration.seed_type != "identity":
        print(f"seeds: {configuration.seed_type}")
    if configuration.manual_seed is not None and configuration.seed_type != "manual":
        print(f"note: manual_seed = {configuration.manual_seed} is unused: seed_type is '{configuration.seed_type}'")
    if pre_plan is not None:
        _print_stage("pre (before every point)", pre_plan, errand)
    for plan in plans:
        state = "complete" if record.is_complete(plan) else "to run"
        if plan.library:
            state += f"; library {plan.library[:16]}" + (f", first by {first}" if (first := library.first(plan)) else "")
        for line in tools.describe(plan, errand):
            print(line)
        print(f"  output  {plan.out}\n  results {plan.res}   ({state})")
    for group in combined:
        _print_stage(f"combined {group.point.name} (merges {len(group.upstream)} points: "
                     f"{', '.join(configuration.combine)})", group, errand)
    if post_plan is not None:
        _print_stage("post (after every point)", post_plan, errand)
    if errand.plot and plans:
        count, more = totality_pages(errand, configuration, [p.point for p in plans])
        print(f"plot ({', '.join(plot.backends(errand.plot))}): {count} page(s) per object in totality{more}, "
              f"{', '.join(plot.formats_of(errand.plot))} → {plans[0].folders.plots}")


def print_why(errand, configuration, plans, post_plan=None, pre_plan=None, combined=()) -> None:
    """--why (V57): each point and stage that would run, and what changed since it last completed."""
    stages = [*([pre_plan] if pre_plan else []), *plans, *combined, *([post_plan] if post_plan else [])]
    todo = [p for p in stages if not record.is_complete(p)]
    print(f"run {configmod.run_name(errand, configuration)} · configuration {configuration.key}: {len(todo)} of {len(stages)} to run")
    if line := serials.nearest(errand, configuration):              # no Run of its baseline: the nearest, and why
        print(line)
    for plan in stages:
        if plan.library and record.is_complete(plan):
            print(f"{plan.point.name}   from the library (first by {library.first(plan) or '?'})")
    for plan in todo:
        print(f"{plan.point.name}   identity {plan.identity[:12]}")
        for line in record.why(plan):
            print(f"  {line}")


def notes_of(plans) -> list[str]:
    """What the plans say once (V59): a base card's line the runner overrides, …; each note once."""
    return list(dict.fromkeys(note for plan in plans for note in plan.notes))


def catch_signals(stopper: execute.Stopper) -> dict:
    """Ctrl-C (SIGINT), SIGTERM and SIGHUP ask the run to stop (V181): the first cleanly (each point ends, its
    partial outputs kept, a rerun resumes); the second hard (the tools killed at once, the stop still
    recorded); the third is the default behaviour, at once. SIGHUP, the terminal gone, also points the
    output at /dev/null; a SIGHUP ignored when the run began (nohup) stays ignored. After a pause the
    first is a stop, as ever, recorded so: after a force pause (already hard) it does not kill the run, the next
    does. Returns the handlers it replaced."""
    def on_signal(signum, frame):
        if signum == signal.SIGHUP:
            _quiet()
        if stopper.hard and not stopper.paused:
            signal.signal(signum, signal.SIG_DFL)
            os.kill(os.getpid(), signum)
            return
        stopper.hard = stopper.requested
        stopper.requested = True
        stopper.paused = False

    previous = {}
    for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        if signum == signal.SIGHUP and signal.getsignal(signum) is signal.SIG_IGN:
            continue
        previous[signum] = signal.signal(signum, on_signal)
    return previous


def catch_pause(stopper: execute.Stopper):
    """SIGUSR1, a `p` in a watch or in the run's own view: the first a pause (`pausing`: no point, stage
    or run is begun any more, the running points run to their end, then the run quits without its later stages,
    exit 6, recorded paused); the second a force pause (`requested` and `hard`, as a hard stop: the running
    points' tools killed at once, recorded stopped, their partial outputs kept; the run still paused). A stop
    stays a stop. Returns the handler it replaced."""
    def on_pause(signum, frame):
        if stopper.requested and not stopper.paused:
            return
        if stopper.pausing:
            stopper.requested = stopper.hard = True
        stopper.pausing = stopper.paused = True

    return signal.signal(signal.SIGUSR1, on_pause)


def catch_control(stopper: execute.Stopper) -> None:
    """SIGUSR2, a `heimdall runs --jobs JOB M`: the control file is to be read. The handler only says so
    (`stopper.control`); `control_thread` does the rest, never inside a handler (the bus has locks)."""
    signal.signal(signal.SIGUSR2, lambda signum, frame: stopper.control.set())


def apply_control(stopper: execute.Stopper, run_id: str, bus, recorder) -> None:
    """The request `runs/<id>.control.json` holds, applied: the cap changes (execute.Stopper.set_parallelism), the entry
    says it, `run.jsonl` and the views hear a `parallelism` event. A missing or bad file is ignored with a note in the
    log, and a cap above the ceiling is refused."""
    try:
        request = runs.read_control(run_id)
    except ValueError as error:
        bus.say(f"   note: a --jobs request was ignored: {error}")
        return
    count = request["parallelism"]
    if count > execute.Stopper.CEILING:
        bus.say(f"   note: a --jobs request was ignored: {count} is more than the {execute.Stopper.CEILING} at once it can take")
        return
    before = recorder.parallelism if recorder is not None else stopper.parallelism
    stopper.set_parallelism(count)
    if recorder is not None:
        recorder.set_parallelism(count)
    bus.emit("", "", {"k": "parallelism", "from": before, "to": count, **({"by": request["by"]} if request.get("by") else {})})


def control_thread(stopper: execute.Stopper, run_id: str, bus, recorder) -> threading.Thread:
    """A daemon thread that applies a control request each time SIGUSR2 sets `stopper.control` (one that came before it
    started is waiting)."""
    def loop() -> None:
        while True:
            stopper.control.wait()
            stopper.control.clear()
            try:
                apply_control(stopper, run_id, bus, recorder)
            except Exception as error:                      # never the run's end
                bus.say(f"   note: a --jobs request failed: {error}")

    thread = threading.Thread(target=loop, name="heimdall-control", daemon=True)
    thread.start()
    return thread


def _quiet() -> None:
    """The terminal is gone (SIGHUP): what the run still prints goes nowhere, not to an error."""
    try:
        null = os.open(os.devnull, os.O_WRONLY)
        os.dup2(null, 1)
        os.dup2(null, 2)
        os.close(null)
    except OSError:
        pass


def stages_of(request, configuration=None) -> frozenset[str]:
    """The stages this `heimdall run` runs: `--stages`'s list, else the configuration's `stages` (all but the report
    when none is given)."""
    given = request.stages
    if given is None:
        return frozenset(configuration.stages) if configuration is not None else stagesmod.DEFAULT
    return stage_list(given)


def _one_tool_stage(request, configuration) -> str | None:
    """`pre` or `post` when `--stages` names that stage alone (a sweep's configurations without its tools are
    skipped), else None."""
    names = stages_of(request, configuration)
    return next(iter(names)) if names in ({"pre"}, {"post"}) else None


def stage_list(given: str) -> frozenset[str]:
    """A `--stages` list, each name a stage."""
    named = [s.strip() for s in given.split(",") if s.strip()]
    for stage in named:
        if stage not in stagesmod.STAGES:
            raise HeimdallError(f"--stages: '{stage}' is not a stage",
                                hint=did_you_mean(stage, stagesmod.STAGES) or ", ".join(stagesmod.STAGES))
    if not named:
        raise HeimdallError("--stages names no stage", hint=", ".join(stagesmod.STAGES))
    return frozenset(named)


def run_tag(request, errand, configuration) -> tuple[str | None, str]:
    """A run's tag (V223) and where it comes from: --tag, else the one its folder's record has (a folder run again
    keeps what heimdall tag gave it), else its configuration's `tag` key; (None, "") for none."""
    if request.tag:
        return request.tag, "--tag"
    if (kept := record.run_tag(tools.run_folders(errand, configuration).record)) is not None:
        return kept or None, "its folder's"                    # "": cleared by heimdall tag, the key no more
    if configuration.tag:
        origin = configuration.origins.get("tag", "the configuration")
        return configuration.tag, origin.replace(f"[errand.{configmod.CFGS}.", "[cfgs.")
    return None, ""


def give_tag(request, errand, configuration) -> str | None:
    """The run's tag written into its folder's record (records/<A>/<E>/<R>/tag), the plot document's [source].tag
    being written from it; nothing for an untagged run."""
    tag, _ = run_tag(request, errand, configuration)
    folders = tools.run_folders(errand, configuration)
    if tag and tag != record.run_tag(folders.record):
        record.write_run_tag(folders.record, tag)
        if (document := plotdoc.path_of(folders.results)).is_file():
            plotdoc.write_tag(document, tag, record.run_labels(folders.record))       # drawn across before its plot stage: the new tag
    return tag


def run_command(request: RunRequest) -> int:
    stopper, worker = execute.Stopper(), request.worker
    if worker:
        worker_signals()
        catch_pause(stopper)                # a p while the worker plans: a pause, never SIGUSR1's default death
        catch_control(stopper)              # a --jobs likewise: never SIGUSR2's
    if worker and request.configured:        # execution: from what configuration wrote
        request = from_configured(request)
    if request.tag is not None:              # refused here, before a worker is started
        configmod.check_tag(request.tag, "--tag")
    errand = configmod.load(request.config, sets=request.overrides)
    keys = errand.runs(request.configuration)
    if request.sweep_member:                 # one configuration of a sweep's chain (queue_sweep)
        keys = [request.sweep_member]
    nothing_runs = looks(request)
    if nothing_runs and request.queued_to and "queued_to" in request.from_file:
        request = replace(request, queued_to=None)            # a look: the file's key passed over, a typed one refused
        print("heimdall: [heimdall.run] queued_to passed over: this command queues nothing", file=sys.stderr)
    if nothing_runs and request.priority and "priority" in request.from_file:
        request = replace(request, priority=False)            # with the file's queued_to: passed over by a look
    if request.priority and not worker and not request.queued_to:
        raise HeimdallError("--priority puts a queued run first in its queue: it needs --queued-to RUN",
                            hint="heimdall run … --queued-to RUN --priority" if "priority" not in request.from_file
                            else "[heimdall.run] priority is taken only beside queued_to")
    if request.queued_to and not worker and nothing_runs:
        raise HeimdallError("--queued-to queues a run, and --plan, --why, --show-config and --stages plot run nothing",
                            hint="leave --queued-to out")
    if request.detach and not worker:
        if nothing_runs:
            raise HeimdallError("--detach starts a job in the background, and --plan, --why, --show-config and --stages plot run "
                           "nothing", hint="leave --detach out")
        if os.environ.get("SLURM_JOB_ID") or runs.cluster_job():
            raise HeimdallError("--detach in a Slurm job: its processes end with the job's allocation",
                           hint="heimdall cluster submits it as Slurm jobs; or run it here without --detach")
    configured = None                                       # configuration (doc:run-flow): every refusal before a worker
    if not worker and not nothing_runs:                     # a p (SIGUSR1) while it configures: a pause, nothing begun
        catch_pause(stopper)
        catch_control(stopper)
    if not worker and not request.show_config:
        try:
            configured = configuremod.configure(request, errand, keys, plan=configured_plan, say=not nothing_runs)
        except serials.Cancelled as cancelled:        # q to its question: nothing runs (a sweep: none of it)
            print(cancelled.message)
            return 0
    if request.queued_to and not worker:
        return queue_run(request, errand, configured)
    if request.detach and not worker:
        return queue_sweep(request, errand, configured, None, attach=False) if len(keys) > 1 \
            else background(request, errand, configured, attach=False)
    if not worker and not nothing_runs and live(request):
        return queue_sweep(request, errand, configured, None, attach=True) if len(keys) > 1 \
            else background(request, errand, configured, attach=True)
    if request.show_config:
        for line in show_config(errand, keys):
            print(line)
        return 0
    if request.why or request.plan or stages_of(request) == {"plot"}:
        bus, recorder = None, None           # nothing runs: nothing to watch
    else:                                    # one stream for the whole process, served while it lives (V72)
        catch_pause(stopper)
        catch_control(stopper)
        bus = Bus()
        worker = request.worker
        opened = runs.log_of(worker) if worker else None    # the log its parent opened, wherever it is
        log = str(opened) if opened else None
        fields = configuremod.entry_fields(request, errand, keys, detached=bool(worker), log=log, configured=configured)
        if request.configured_config:        # executed from its Run's config/: named as it was typed
            fields["config"] = request.configured_config
        work, configuration_serials = fields["work"], fields["configuration_serials"]
        if worker and request.queued_to:     # its turn first: then the run, its entry the same
            fields.update(jobqueue.wait_turn(worker, request.queued_to, fields))
            if fields.get("verdict"):
                return int(fields["code"])
        if configured is not None:                          # accepted here, executed here: its entry begun by commit
            configuremod.commit(configured, [fields], write=stages_of(request) != {"points"})
            entry = configured[0].id if runs.entry(configured[0].id) is not None else None
            print(configuremod.configured_line(configured[0]) if len(configured) == 1 else
                  f"configured: {len(configured)} run(s) · {configuremod.shown(entry)}", flush=True)
        else:                                               # a worker: the entry its command began, taken over
            entry = runs.take_over(worker or runs.new_id(), fields)    # the registry (V182): nothing on a read-only root
        hub = Hub({"config": fields["config"], "run": configmod.shown_name(errand), "configurations": keys, "id": entry, "log": log,
                   "configuration_serials": configuration_serials,
                   "work": str(work) if work else None, "detached": bool(worker)})
        recorder = runs.Recorder(
            entry,
            configuration_serials,
            {key: errand.configurations[key].label for key in keys},
        )
        bus.subscribe(hub)
        bus.subscribe(recorder)
        if entry:
            control_thread(stopper, entry, bus, recorder)
    code, crashed = 2, None
    try:
        try:
            code = _runs(request, errand, keys, stopper, bus, recorder=recorder,
                         ahead={c.key: c.planned for c in configured} if configured else None)
        except HeimdallError as error:            # what main() prints, for a watcher too (V181)
            if bus is not None:
                bus.say(error.render())
            raise
        except KeyboardInterrupt:
            code, stopper.paused = 6, False
            raise
        except Exception as error:           # the runner itself failed: said, and recorded
            crashed = f"the runner failed: {type(error).__name__}: {error}"
            if bus is not None:
                bus.say(crashed + (f" (its log: {log})" if log else ""))
            raise
        return code
    finally:
        if bus is not None:
            paused = code == 6 and stopper.paused and crashed is None
            runs.finish(entry, code, crashed, state="paused" if paused else None,
                        **{**recorder.close(), "records": recorder.records, "verdicts": recorder.verdicts,
                           "counts": recorder.counts()})                                     # before the
            hub.close()                                                                              # stream ends
            notify(errand, code, paused)
            following = [e.id for e in runs.entries() if entry and e.queued_to == entry and e.queued]
            if following:
                print(f"queue: {', '.join(following)} " + ("held: this run was stopped" if code == 6 and not paused
                      else "waits: this run is paused" if paused else "starts now"), flush=True)


def from_configured(request: RunRequest) -> RunRequest:
    """A worker's execution from its Run's config/ (doc:run-flow), never from today's configs/: the Run its command's
    entry names (`records`), read as `heimdall run <A>/<E>/<R>` reads one (configs/ at its config/, its config, its
    -D overrides), into that Run (`request.into`: build_plans keeps its serial and compares each point with its
    point.toml). The request unchanged, and today's configs, for an entry that names no Run with a snapshot (a command
    from before)."""
    got = runs.entry(request.configured)
    named = [r for r in (got.records or []) if isinstance(r, str)] if got else []
    folder = Path(named[-1]) if named else None
    if folder is None or not (folder / "config" / record.SNAPSHOT).is_file():
        return request
    if request.serial_seen and serials.seen(serials.held(folder)) != request.serial_seen:
        raise HeimdallError(f"serial: {folder.name} changed since it was configured: heimdall run {got.config} asks again",
                            hint="another command changed the Run between its question and this run's start")
    snap = record.read_snapshot(folder)
    os.environ[paths.CONFIGS_VAR] = str(folder / "config")
    request = replace(request, configured_config=got.config, config=snap["config"],
                      overrides=tuple(snap.get("sets", [])), into=folder,
                      configuration=request.configuration if request.sweep_member else snap["configuration"])
    print(f"executing what was configured: {folder.relative_to(records_root()) if folder.is_relative_to(records_root()) else folder}"
          f" ({folder / 'config'})", flush=True)
    return request


CHANGED = "inputs changed since configuration: heimdall run {config} configures it again"


def live(args, stdin=None, stdout=None, environ=None) -> bool:
    """Whether this `heimdall run` is a live one (V183): a terminal in and out, in its foreground (not `… &`),
    not --plain, not a worker, not in a Slurm job, and HEIMDALL_DETACH not "never". Then the run is a worker of its
    own, followed here, and `d` leaves it running."""
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    environ = os.environ if environ is None else environ
    if getattr(args, "plain", False) or getattr(args, "worker", None) or environ.get("HEIMDALL_DETACH") == "never":
        return False
    if environ.get("SLURM_JOB_ID") or environ.get(runs.CLUSTER_VAR):
        return False
    try:
        import termios  # noqa: F401
        return stdin.isatty() and stdout.isatty() and os.tcgetpgrp(stdin.fileno()) == os.getpgrp()
    except (ImportError, OSError, ValueError, AttributeError):
        return False


def worker_signals() -> None:
    """A worker until its run's own handler is in (V183): SIGINT, SIGTERM and SIGHUP are a KeyboardInterrupt
    (exit 6), whatever it inherited."""
    def interrupt(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGINT, signal.default_int_handler)
    signal.signal(signal.SIGTERM, interrupt)
    signal.signal(signal.SIGHUP, interrupt)


#: Options of `heimdall run` that take no value: _with_option removes them alone.
SWITCHES = ("--detach", "--overwrite", "--new-serial", "--priority")


def _with_option(argv: list[str], flag: str, value: str | None) -> list[str]:
    """`argv` with `flag`'s value replaced by `value` (`--flag X` or `--flag=X`), or the flag removed when None (a switch,
    SWITCHES, alone), or added when it is not there."""
    out, skip, found = [], False, False
    for arg in argv:
        if skip:
            skip = False
            continue
        if arg == flag or arg.startswith(flag + "="):
            skip, found = arg == flag and flag not in SWITCHES, True
            if value is not None:
                out += [flag, value]
            continue
        out.append(arg)
    return out if found or value is None else [*out, flag, value]


def queue_run(request, errand, configured: list) -> int:
    """`heimdall run CONFIG [cfg] --queued-to ID|N`: the run configured now (a config error refuses it), accepted (its
    config/, its entry queued), then started detached as a worker that waits for that run to end (wait_turn). Refused
    after a run that ended (it would start at once: run it so) and after a cluster submission."""
    try:
        target, state, number = run_ref(request.queued_to)
    except HeimdallError as e:
        if "queued_to" not in request.from_file:
            raise
        raise HeimdallError(f"[heimdall.run] queued_to = {request.queued_to} names no live run: {e.message}",
                            hint="-D heimdall.run.queued_to=false runs it now") from None
    shown = f"[{number}] {target.id}" if number else target.id
    if target.cluster:
        raise HeimdallError(f"{shown} is a cluster submission: a job here is not queued behind Slurm's jobs")
    if target.finished is not None and not runs.paused(target) or state.word == "lost":
        raise HeimdallError(f"{shown} has ended ({state}): a job behind it would start at once",
                            hint="run it now: leave --queued-to out")
    if len(configured) > 1:                                 # a sweep: its chain, its head queued to that run
        return queue_sweep(request, errand, configured, target.id, attach=False)
    keys = [each.key for each in configured]
    given = os.environ.pop(runs.ID_VAR, "")                 # heimdall runs --resume-queue's new run
    run_id = given if runs.ID.fullmatch(given) and runs.entry(given) is None else runs.new_id()
    log = runs.log_file(run_id)
    configured[0].id = run_id
    first = request.priority
    with runs.queue_lock():                                 # its place: read and written under one lock
        if first:
            last, behind = jobqueue.first_of(target.id)
            if last is None:
                raise HeimdallError(f"{shown}'s queue has no live head: it would start at once", hint="run it now: leave --queued-to out")
        else:
            last, behind = jobqueue.last_of(target.id), []
        argv = _with_option(_with_option(_with_option(list(request.argv), "--queued-to", last), "--detach", None),
                            "--priority", None)
        configuremod.commit(configured, [{**configuremod.entry_fields(request, errand, keys, detached=True, log=str(log),
                                                                         configured=configured),
                                          "argv": argv, **jobqueue.queued_fields(last)}], write=stages_of(request) != {"points"})
        for waiter in behind:                               # after the new entry: the run that was next waits for this one
            runs.ask_queue(waiter, "behind", to=run_id)
    if first:
        shown = f"{last}, first in {shown}'s queue" + (f" (before {', '.join(behind)})" if behind else "")
    elif last != target.id:
        shown = f"{last}, last in {shown}'s queue"
    proc = runs.spawn(_answered(_with_option(argv, "--configured", run_id), configured[0]), run_id, log)
    failed = begun(proc, run_id, log, lambda e: e is not None and e.pid == proc.pid and e.queued, queued=True)
    if failed is not None:
        return failed
    print(f"{configuremod.configured_line(configured[0])} queued behind {shown}")
    print(f"queued: {configmod.shown_name(errand)} · {', '.join(keys)} ({run_id}, pid {proc.pid}), behind {shown}\n"
          f"  heimdall runs lists the queue · heimdall runs --dispatch {run_id} starts it now\n  log {log}")
    return 0


def _answered(argv: list[str], each) -> list[str]:
    """A worker's argv with configuration's answer to its Run's question (`--overwrite`, `--new-serial`) and the points
    that Run holds as configured (`--serial-seen`), so the worker asks nothing and refuses a Run changed since."""
    if not each.answer:
        return argv
    flag = "--overwrite" if each.answer == "o" else "--new-serial"
    argv = argv if flag in argv else [*argv, flag]
    return _with_option(argv, "--serial-seen", serials.seen(p.point.name for p in each.planned.every))


def never_began(run_id: str, proc, code: int | None) -> None:
    """An entry configuration began whose worker ended before taking it over: finished, never left to look lost."""
    got = runs.entry(run_id)
    if got is not None and got.finished is None and got.pid != proc.pid:
        runs.finish(run_id, code or 1, "its worker never began", queued=False)


def begun(proc, run_id: str, log: Path, ready, *, queued: bool) -> int | None:
    """None once a spawned worker has taken its entry over (`ready(entry)`: its pid there); else, once it has ended by itself or
    runs.BEGIN_WAIT seconds have gone by, its log's tail said and an exit code. A worker still there is ended, never left
    to begin later as a run no one waits for: a queued one asked to cancel its run (it leaves unrun, its entry its own),
    then stopped (SIGTERM) if it has not ended within two of its looks."""
    until = time.monotonic() + runs.BEGIN_WAIT
    while time.monotonic() < until and proc.poll() is None and not ready(runs.entry(run_id)):
        time.sleep(0.05)
    if ready(runs.entry(run_id)):
        return None
    code = proc.poll()
    if code is None:
        if queued:
            runs.ask_queue(run_id, "cancel")
            try:
                proc.wait(2 * runs.QUEUE_POLL + 1)
            except subprocess.TimeoutExpired:
                pass
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        print(f"{run_id} had not begun after {runs.BEGIN_WAIT:g} s: it was ended", file=sys.stderr)
    never_began(run_id, proc, proc.poll())
    from .watch import tail
    print("\n".join(tail(log)), file=sys.stderr)
    return code if code else 1


def queue_sweep(request, errand, configured: list, after: str | None, *, attach: bool) -> int:
    """A sweep of runs ([errand].sweep_runs) as a queue: every configuration configured first (a config error anywhere
    refuses it, nothing started), each accepted (its config/, its entry: the first live, or queued `after` a run, each
    next queued to the one before), then a worker for each (`--sweep-member KEY`), in turn (wait_turn): its own run,
    entry, [N] and log. `attach`: this terminal follows each in turn; `d` leaves them all going, and a run stopped holds
    the rest."""
    base = _with_option(_with_option(_with_option(list(request.argv), "--detach", None), "--queued-to", None),
                        "--priority", None)
    with runs.queue_lock():                                 # its head's place in `after`'s queue: read and written under one lock
        behind: list[str] = []
        if after and request.priority:      # first: behind the head, the run that was next behind its last
            after, behind = jobqueue.first_of(after)
            if after is None:
                raise HeimdallError("the queue has no live head: the sweep would start at once", hint="run it now: leave --queued-to out")
        elif after:
            after = jobqueue.last_of(after)
        fields, argvs, logs, before, queue = [], [], [], after, None
        for each in configured:
            each.id = runs.new_id()
            log = runs.log_file(each.id)
            argv = _with_option(base, "--sweep-member", each.key)
            argv = _with_option(argv, "--queued-to", before) if before else argv
            given = {**configuremod.entry_fields(request, errand, [each.key], detached=True, log=str(log), configured=[each]),
                     "argv": argv}
            if before:
                queue = queue or jobqueue.queued_fields(before)["queue"]
                given.update(queue=queue, queued_to=before, queued=True)
            else:
                queue = each.id                                # the head: the runs after it are in its queue
            fields.append(given)
            argvs.append(argv)
            logs.append(log)
            before = each.id
        configuremod.commit(configured, fields, write=stages_of(request) != {"points"})
        for waiter in behind:
            runs.ask_queue(waiter, "behind", to=before)
    chain: list[tuple[str, object, Path, str]] = []
    for n, each in enumerate(configured):
        queued = after is not None or n > 0
        proc = runs.spawn(_answered(_with_option(argvs[n], "--configured", each.id), each), each.id, logs[n])
        failed = begun(proc, each.id, logs[n], lambda e, pid=proc.pid, q=queued: e is not None and e.pid == pid
                        and (e.queued or not q), queued=queued)
        if failed is not None:                          # it never began: the ones queued so far are cancelled
            for queued_id, *_ in chain[1:] if after is None else chain:
                runs.ask_queue(queued_id, "cancel")
            for rest in configured[n + 1:]:             # and those not started: never begun
                runs.finish(rest.id, 2, "not run: a run before it in the sweep never began", queued=False)
            if chain and after is None:
                print(f"the sweep's first run, {chain[0][3]} ({chain[0][0]}, pid {chain[0][1].pid}), runs on: "
                      f"heimdall stop pid:{chain[0][1].pid} stops it", file=sys.stderr)
            return failed
        chain.append((each.id, proc, logs[n], each.key))
    print(f"configured: {len(configured)} run(s): {', '.join(configuremod.shown(each.id) for each in configured)}")
    head = chain[0][0]
    print(f"a sweep of {len(chain)} runs, queued one after another (queue {head if after is None else runs.entry(head).queue_id}):")
    for n, (run_id, proc, log, key) in enumerate(chain, 1):
        print(f"  {n}. {key}: {run_id} (pid {proc.pid})" + ("" if n > 1 or after else " running") + f"   log {log}")
    print("  heimdall runs lists them · heimdall runs --dispatch ID starts one before its turn")
    if not attach:
        return 0
    code = 0
    for run_id, proc, log, key in chain:
        while proc.poll() is None and (got := runs.entry(run_id)) is not None and got.queued:
            if got.held:
                print(f"queue held: {key} ({run_id}) is held until a dispatch\n"
                      f"  heimdall runs --dispatch {run_id} starts it · heimdall runs --cancel {run_id} cancels it")
                return code or 6
            time.sleep(0.5)
        outcome, code = follow_worker(proc, run_id, log, f"{configmod.run_name(errand, errand.configurations[key])} · {key}", request.plain)
        if outcome != "ended":
            print("  the jobs behind it start in turn: heimdall runs lists them")
            return 0
    return code


def background(request, errand, configured: list, *, attach: bool) -> int:
    """The run, configured and accepted here (its config/, its entry), as a worker of its own (V183): this command
    again with --worker <id> --configured <id>, in a session of its own, its output in the registry's <id>.log, which
    takes the entry over. `attach`: followed here as heimdall watch does (`d` leaves it running; `p` pauses it, twice
    discards its running points; `s` stops it, once cleanly, twice hard; Ctrl-C leaves it running, as `d` does); else
    (--detach) left once it has taken its
    entry over. Its id is $HEIMDALL_RUN_ID when that is a free one (`heimdall runs --resume` gives it), taken out of the
    environment its worker inherits."""
    given = os.environ.pop(runs.ID_VAR, "")                 # heimdall runs --resume's new run
    run_id = given if runs.ID.fullmatch(given) and runs.entry(given) is None else runs.new_id()
    log = runs.log_file(run_id)
    keys = [each.key for each in configured]
    configured[0].id = run_id
    configuremod.commit(configured, [configuremod.entry_fields(request, errand, keys, detached=True, log=str(log),
                                                               configured=configured)],
                        write=stages_of(request) != {"points"})
    proc = runs.spawn(_answered(_with_option(list(request.argv), "--configured", run_id), configured[0]),
                      run_id, log)
    what = f"{configmod.shown_name(errand)} · {', '.join(keys)}"
    if not attach:
        failed = begun(proc, run_id, log, lambda e: e is not None and e.pid == proc.pid, queued=False)
        if failed is not None:
            return failed
        print(configuremod.configured_line(configured[0]))
        print(f"running in the background: {what} (pid {proc.pid}, {run_id})")
        say_left(proc, log, what)
        return 0
    print(configuremod.configured_line(configured[0]), flush=True)
    outcome, code = follow_worker(proc, run_id, log, what, request.plain)
    if outcome == "ended":
        never_began(run_id, proc, code)
    return code


def say_left(proc, log: Path, what: str) -> None:
    print(f"left running: {what} (pid {proc.pid})\n  heimdall watch pid:{proc.pid}   follow it again\n"
          f"  heimdall stop pid:{proc.pid}    stop it\n  log {log}")


def _ended(proc, run_id: str) -> int:
    code = proc.wait()
    if code < 0:                                         # killed: the worker could not say so itself
        runs.finish(run_id, 128 - code, f"killed by signal {-code}")
        code = 128 - code
    return code


#: What a `p` (or `heimdall runs --resume`) says to a plot job: it has no points to finish and continue from.
NOTHING_TO_RESUME = "a drawing has nothing to resume: heimdall runs --again {} draws it again"


def follow_worker(proc, run_id: str, log: Path, what: str, plain: bool, drawing_only: bool = False) -> tuple[str, int]:
    """A worker followed here as heimdall watch does (`d` or Ctrl-C leaves it running; `p` pauses it, twice discards its
    running points; `s` stops it, once cleanly, twice hard, a third time killed): (how it was left: "detached",
    "dropped" or "ended", its code). `drawing_only`: a plot job's, which `p` does not pause (NOTHING_TO_RESUME)."""
    from .watch import follow, socket_of, tail

    asked, pausing = [], []
    rest = "d or Ctrl-C: leave it running · s: stop it"

    def on_key(key: str, shown) -> str | None:
        if key in "dD":
            return "detached"
        if key in "sS":
            stop(shown)
        elif key in "pP":
            if drawing_only:
                shown.say(NOTHING_TO_RESUME.format(run_id))
            elif asked:
                shown.say("already stopping: a stop is not made a pause")
            else:
                pause_key(proc.pid, shown, pausing, rest)
        return None

    def stop(shown) -> None:                                # s: once cleanly, twice hard, then killed
        asked.append(True)
        os.kill(proc.pid, signal.SIGINT)
        shown.keys({1: "stopping: each point ends cleanly (s again: a hard stop)",
                    2: "stopping hard: the tools are killed (s again: at once)"}.get(len(asked), "killing it"))

    from .watch import Keys
    with Keys(sys.stdin) as keys_in:
        outcome = follow(socket_of(proc.pid), plain=plain, keys=keys_in.fd, on_key=on_key,
                         on_interrupt=lambda shown: "detached", proc=proc,      # Ctrl-C leaves it, as d does
                         hint="d or Ctrl-C: leave it drawing · s: stop it" if drawing_only
                         else "d or Ctrl-C: leave it running · p: pause it · s: stop it")
    if outcome == "detached":
        say_left(proc, log, what)
        return "detached", 0
    if outcome == "dropped":
        print(f"this terminal fell behind the run: heimdall watch pid:{proc.pid} follows it again", file=sys.stderr)
        say_left(proc, log, what)
        return "dropped", 0
    if outcome == "gone":
        print("\n".join(tail(log)), file=sys.stderr)
    return "ended", _ended(proc, run_id)


def pause_key(pid: int, shown, pausing: list, rest: str) -> None:
    """`p` in a watch or in the run's own view: the run's process sent SIGUSR1. The first press a pause
    (its running points end first, none more is started), the second a force pause (they are stopped at once);
    a third sends nothing. Each says what it did, then the keys left (`rest`)."""
    if len(pausing) >= 2:
        shown.say("already pausing: its running points are being stopped")
        return
    running = len(shown.state.running())
    pausing.append(True)
    os.kill(pid, signal.SIGUSR1)
    if len(pausing) == 1:
        shown.keys(f"pausing: {running} running point{'' if running == 1 else 's'} end first, no more start; "
                   f"p again discards them · {rest}")
    else:
        shown.keys(f"pausing now: the running points are discarded (stopped, partial outputs kept; a rerun runs them "
                   f"again) · {rest}")


def notify(errand, code: int, paused: bool = False) -> bool:
    """[errand] notify = "desktop" (V76): a notify-send when the command ends, for runs of hours. Never
    fails the run: no notify-send, or no desktop, and it says nothing."""
    if errand.raw.get("errand", {}).get("notify", "none") != "desktop" or not shutil.which("notify-send"):
        return False
    verdict = "paused" if paused else {0: "done", 1: "a point failed", 2: "a config error", 6: "stopped"}.get(code, f"exit {code}")
    try:
        subprocess.Popen(["notify-send", "--app-name=heimdall", f"heimdall run {configmod.shown_name(errand)}", f"{errand.path.name}: {verdict}"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        return False
    return True


def _points_planned(request, planned: Planned) -> int:
    """The configuration points a run will end (run, or skip as complete): none when its stages leave them out."""
    return len(planned.plans) if "points" in stages_of(request) else 0


def _runs(request, errand, keys: list[str], stopper: execute.Stopper, bus, recorder: runs.Recorder | None = None,
          ahead: dict | None = None) -> int:
    """The command's runs, each planned before the first starts (`ahead`: as configuration planned them); `recorder`
    is told how many points they plan (the registry's progress, `heimdall runs`)."""
    given = ahead or {}
    if len(keys) == 1:
        planned = given.get(keys[0]) or build_plans(request, keys[0])
        if recorder is not None:
            recorder.plan({"": _points_planned(request, planned)})
        return run_one(request, keys[0], stopper, bus=bus, planned=planned)
    if request.points:
        raise HeimdallError("--points picks points of one configuration, and this sweep runs several",
                       where=f"{errand.path}: [errand].sweep_runs", hint=f"name it: heimdall run {request.config} <configuration> --points …")
    skipped, ahead = {}, {}
    stamp = errand.path.stat().st_mtime_ns
    for key in keys:
        try:
            ahead[key] = planned = given.get(key) or build_plans(request, key)
        except HeimdallError as error:
            error.message = f"configuration '{key}': {error.message}"
            raise
        if (alone := _one_tool_stage(request, planned.configuration)) and getattr(planned, alone) is None:
            skipped[key] = f"   no {alone} tools: skipped"
    if len(skipped) == len(keys):
        raise HeimdallError(f"no configuration of this sweep has {_one_tool_stage(request, None)} tools",
                            where=f"{errand.path}: [errand].sweep_runs")
    if recorder is not None:
        recorder.plan({key: 0 if key in skipped else _points_planned(request, ahead[key]) for key in keys})
    failed = False
    for number, key in enumerate(keys, 1):
        if stopper.halted:                   # a stop or a pause: no more runs begun
            return 6
        following = next((journal_path(ahead[k].errand, ahead[k].configuration) for k in keys[number:] if k not in skipped),
                         None) \
            if paths.keeping("journal") else None
        if key in skipped:
            print(("\n" if number > 1 else "") + header(number, errand.configurations[key]))
            print(skipped[key])
            if bus is not None:                  # a watcher hears it too (V181)
                bus.say(f"{header(number, errand.configurations[key])}\n{skipped[key]}")
            continue
        voice = RunBus(bus, key, alone=True) if bus is not None else None      # each run's events say which run (V75)
        try:                                 # planned again only if the TOML was edited meanwhile (V38, V54)
            unchanged = errand.path.stat().st_mtime_ns == stamp
            code = run_one(request, key, stopper, number=number, following=following,
                           planned=ahead[key] if unchanged else None, bus=voice, compares=False)
        except HeimdallError as error:            # the TOML was edited since the check: this run fails alone
            print(("\n" if number > 1 else "") + header(number, errand.configurations[key]))
            print(error.render(), file=sys.stderr)
            if voice is not None:
                voice.say(f"{header(number, errand.configurations[key])}\n{error.render()}")
            not_run(journal_path(errand, errand.configurations[key]) if paths.keeping("journal") else None,
                    header(number, errand.configurations[key]), error.message, following, voice)
            code = 2
        if code == 6:
            return 6
        failed = failed or code != 0
    drawn = [found for key in keys if key not in skipped and (found := _drawn_document(request, ahead[key]))]
    if drawn and stagesmod.draw_compares(drawn, progress.of(bus.say if bus is not None else print)):
        failed = True
    return 1 if failed else 0


def _drawn_document(request, planned: Planned) -> tuple | None:
    """A sweep member's plot document as its plot stage left it, when that stage was one of its stages: (doc, target,
    configuration, members), else None."""
    if "plot" not in stages_of(request, planned.configuration) or planned.configuration.library == "only":
        return None
    target = plotdoc.path_of(tools.run_folders(planned.errand, planned.configuration).results)
    if not target.is_file():
        return None
    doc, configuration, members = plotdoc.load(target)
    return (doc, target, configuration, members) if doc.plot else None


def show_config(errand, keys: list[str]) -> list[str]:
    """--show-config (V56): every resolved value of each configuration with the layer it came from (its
    own table, one it extends, [errand], the schema's default), each fixed quantity with where it was
    fixed, the interfaces (inferred from the chain), then every quantity and tool table with the file it came from,
    and each key of [stats], [ranking], [report] and [plot] a preset gave, in the file's own names."""
    from . import schema
    names = {"event_count": "events", "tools": "chain", "sweeps": "vary", "label": "folder", "prelim": "interfaces"}
    order = [k for k in schema.keys("configuration") if k not in ("extends", "static", "manual_seed")]
    lines = []

    def place(origin: str) -> str:
        return origin.replace("[errand.cfgs.", "[cfgs.")

    for key in keys:
        configuration = errand.configurations[key]
        lines.append(f"run {configmod.run_name(errand, configuration)} ({errand.path}) · configuration {key}")
        seed = configuration.manual_seed if configuration.seed_type == "manual" else configuration.seed_type
        fields = {"serial": configuration.serial, "name": configuration.run_folder, "label": configuration.label,
                  "title": configuration.title, "description": configuration.description, "tag": configuration.tag,
                  "event_count": configuration.event_count, "threads": configuration.threads,
                  "parallelism": "auto" if configuration.parallelism_auto else configuration.parallelism,
                  "swept": configuration.swept, "seed_type": seed,
                  "sweeps": configuration.sweeps, "plot_points": configuration.plot_points,
                  "combine": configuration.combine, "tools": configuration.tools, "pre": configuration.pre,
                  "post": configuration.post, "generate_cards": configuration.generate_cards,
                  "prelim": configuration.prelim, "cluster": configuration.cluster}
        width = max(len(names.get(n, "seed" if n == "seed_type" else n)) for n in order) + 2
        own = errand.raw.get("errand", {}).get("cfgs", {}).get(key, {})
        for name in order:
            value = fields.get(name)
            if value in (None, [], {}, "") and name not in configuration.origins:
                continue
            shown = names.get(name, "seed" if name == "seed_type" else name)
            if name == "prelim":
                origin = "inferred from the chain"
            else:
                origin = place(configuration.origins.get(name, f"[errand.cfgs.{key}]" if name in own else "default"))
            lines.append(f"  {shown:{width}s} = {json.dumps(value, default=str):40s} {origin}")
        mine = own.get("static", {}) if isinstance(own.get("static"), dict) else {}
        for quantity, tag in configuration.static.items():
            if quantity in mine:
                origin = f"[cfgs.{key}].fixed"
            elif f"quantities.{quantity}" in errand.included and quantity not in errand.raw.get("static", {}):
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
        lines.append(f"  tool {tag} ({tool.tool})   {source}")
    for key, preset in errand.included.items():                       # what a preset gave: [stats], [ranking], …
        if key.split(".")[0] in configmod.PRESET_TABLES:
            lines.append(f"  {key}   from {preset}")
    return lines


def not_run(path: Path | None, title: str, message: str, following: Path | None, bus=None) -> None:
    """A run that could not be planned at its turn still says so: to the watchers, and in its journal
    (--journal), so heimdall watch --file moves on."""
    journal = Journal(path) if path is not None else None
    for event in ({"k": "run", "state": "started", "points": 0, "title": title, "header": title},
                  {"k": "run", "state": "finished", "verdict": f"not run: {message}",
                   **({"next": str(following)} if following else {})}):
        if bus is not None:
            bus.emit("", "", event)
        if journal is not None:
            journal.event({"v": 1, "point": "", "tool": "", **event})
    if journal is not None:
        journal.close()


def pool_points(plans: list, errand, rerun, bus) -> None:
    """The points library at a run's start (points-library P4): each pooled point of this run is linked into it
    (`library.link`), a Run that links an entry the index does not yet name for it is noted (`used`), and what the
    library gives and what `--rerun` replaces is said: the Runs a rerun entry serves are named."""
    pooled = [p for p in plans if p.library]
    if not pooled:
        return
    entries = library.entries(pooled[0].folders.assignment)
    here = str(pooled[0].folders.record.relative_to(records_root()))
    hits = []
    for plan in pooled:
        library.link(plan)
        known = entries.get(plan.library)
        complete = record.is_complete(plan)
        if known and here not in known["runs"] and (complete or rerun):
            library.note(plan, errand, "used")
        if complete and not rerun:
            hits.append((plan, known))
    replaced = {plan.point.name: others for plan, others in shared_by_others(pooled, entries)} if rerun else {}
    if hits:
        first = sorted({k["first_run"] for _, k in hits if k and k.get("first_run")})
        bus.say(f"   note: {len(hits)} point(s) come from the library, not run again"
                + (f" (first made by {', '.join(first[:3])}{', …' if len(first) > 3 else ''})" if first else ""))
    for name, others in replaced.items():
        bus.say(f"   note: --rerun replaces the library point {name} for every Run that links it: "
                f"{', '.join(others[:4])}{', …' if len(others) > 4 else ''}")


def shared_by_others(plans: list, entries: dict | None = None) -> list:
    """The pooled points among `plans` whose entries other Runs link too, by the library's index: (plan, those Runs), which
    a --rerun of them replaces as well (G8)."""
    pooled = [p for p in plans if p.library]
    if not pooled:
        return []
    entries = library.entries(pooled[0].folders.assignment) if entries is None else entries
    here = str(pooled[0].folders.record.relative_to(records_root()))
    shared = []
    for plan in pooled:
        others = [r for r in (entries.get(plan.library) or {}).get("runs", []) if r != here]
        if others:
            shared.append((plan, others))
    return shared


def rerun_lines(plans: list) -> list[str]:
    """--rerun --plan: the library points this rerun replaces for other Runs too, an entry a line (its key's 16 digits)."""
    shared = shared_by_others(plans)
    if not shared:
        return []
    return [f"rerun pools: {len(shared)} library point(s) that other Runs link too, replaced for them as well:",
            *(f"  {plan.library[:16]}  linked by {', '.join(others)}" for plan, others in shared)]


def run_one(request, key: str, stopper: execute.Stopper, *, number: int = 0, following: Path | None = None,
            planned: Planned | None = None, bus: Bus | None = None, compares: bool = True) -> int:
    """One run: its stages walked (stages.run_stages), said on `bus` (V72). In a sweep of runs, `number` is its place
    (a `run NN - <title> -` line first), and `following` is the next run's journal (--journal), named in this one's
    `run finished` event so that heimdall watch --file follows on."""
    planned = planned or build_plans(request, key)
    errand, configuration, every, plans = planned.errand, planned.configuration, planned.every, planned.plans
    names = stages_of(request, configuration) & ({"pre", "points"} if configuration.library == "only" else set(stagesmod.STAGES))
    title_line = header(number, configuration) if number else ""
    if request.why or request.plan or names == {"plot"}:
        return _shown_or_drawn(request, planned, names, title_line, number)
    refusals(request, planned)
    if stopper.halted:                       # Ctrl-C or a pause while this run was being planned
        said = f"{title_line + ': ' if title_line else ''}{'paused' if stopper.paused else 'stopped'} before it began: " \
            "nothing run"
        print(said)                          # its view is not up yet: said here, and to a watcher
        if bus is not None:
            bus.say(said)
        return 6
    tag = give_tag(request, errand, configuration)
    bus = bus if bus is not None else Bus()
    if threading.current_thread() is threading.main_thread():
        catch_signals(stopper)
    ctx = stagesmod.Context(planned, stopper, bus, runs.Tally(), logs=paths.keeping("logs"), rerun=request.rerun,
                         wait_held=request.wait, force=request.restat, compares=compares,
                         narrowed="--points" if request.points else None,
                         names=names, known=record.constants(every, errand, configuration) if every else {})
    outcomes: list = []
    with stagesmod.listening(ctx, _listeners(request, planned, bus, ctx.tally), following):
        if number > 1:
            bus.say("")
        bus.emit("", "", stagesmod.started(planned, stopper, tag, title_line, run_title(errand, configuration, plans, tag),
                                        ctx.known))
        _say_notes(bus, errand, configuration, plans)
        if dropped := stagesmod.record_run(ctx, given_stages(planned)):
            bus.say(f"   note: {len(dropped)} point(s) recorded in {tools.run_dir(errand, configuration)} are not in the config "
                    f"now ({', '.join(dropped[:4])}{', …' if len(dropped) > 4 else ''}): its snapshot and points.json describe "
                    "the config as it is; give the configuration a serial of its own to keep a run whole")
        if "points" in names:
            if own := library.own_line(every, configuration):
                bus.say(f"   {own}")
            pool_points(plans, errand, request.rerun is True, bus)
        stagesmod.write_manifest(ctx)
        outcomes = stagesmod.run_stages(ctx, names)
        if ctx.finished:
            bus.say(ctx.verdict)                 # before end(): the view's thread prints it (V32)
            if failures := ctx.tally.failures(ctx.run):          # V200: which failed, and why
                bus.say("failed:\n" + "\n".join(failures))
    return stagesmod.code_of(ctx, outcomes)


def _shown_or_drawn(request, planned: Planned, names: frozenset, title_line: str, number: int) -> int:
    """`--why`, `--plan` (or `--card`), or a run of the plot stage alone: said or drawn, with no job around it."""
    errand, configuration, every, plans = planned.errand, planned.configuration, planned.every, planned.plans
    if title_line:
        print(("\n" if number > 1 else "") + title_line)
    if request.why:
        print_why(errand, configuration, plans, planned.post, planned.pre, planned.combined)
        return 0
    if request.plan:
        if request.card:
            if not plans:
                raise HeimdallError("--card: no point to show", hint="--points picks one")
            for line in tools.card_view(plans[0], request.card):
                print(line)
            return 0
        print_plan(errand, configuration, plans, planned.post, planned.pre, planned.combined,
                   tag=run_tag(request, errand, configuration),
                   rerun=request.rerun is True and "points" in stages_of(request, configuration))
        return 0
    give_tag(request, errand, configuration)
    return 1 if draw_run(errand, configuration, planned.combined or every, print,
                         narrowed="--points" if request.points else None) else 0


def _listeners(request, planned: Planned, bus, tally) -> list:
    """A run's listeners, the view first: the view (a worker's: a progress line each [run] log worker_every seconds,
    V202), the tally (the verdict's counts and failures, V200), the run log (always, V202), the journal (--journal)."""
    errand, configuration, plans = planned.errand, planned.configuration, planned.plans
    shown = view(request.plain, every=paths.log_settings()["worker_every"] if request.worker else 5.0)
    run_log = RunLog(tools.run_folders(errand, configuration).run_log, run=getattr(bus, "run", None),
                     runs=paths.log_settings()["runs"], compact=paths.log_settings()["compact"])
    journal = Journal(plans[0].folders.journal, run=getattr(bus, "run", None)) \
        if plans and paths.keeping("journal") else None
    return [shown, tally, run_log, *([journal] if journal else [])]


def _say_notes(bus, errand, configuration, plans) -> None:
    """The notes a run says before its points: crowding, the plans' notes, the stack's warnings (V97), the serial chosen."""
    if crowded(configuration, plans):
        bus.say(f"   note: {crowded(configuration, plans)}")
    for note in notes_of(plans):
        bus.say(f"   note: {note}")
    for warning in tools.meta_notes(errand):                    # V97
        bus.say(f"   warning: {warning}")
    for line in configuration.serial_lines:                     # the Run chosen by its baseline (auto-serial)
        bus.say(f"   {line}")


def refuse_newer(entry: runs.RunEntry | None) -> None:
    """An entry a newer Heimdall wrote is listed and never acted on: its fields may mean something this one does not know."""
    if entry is not None and entry.newer:
        raise HeimdallError("this entry is from a newer Heimdall", hint="act on it from the checkout that started it")


#: Why a worker in a container's PID namespace is not signalled from here, said once.
OTHER_NAMESPACE = "is another PID namespace's (a container's): a signal from here could reach another process"


def other_namespace(pidns: str | None) -> bool:
    """Whether a worker's PID namespace (its entry's or its greeting's `pidns`) is not this process's."""
    from .events import namespace
    return bool(pidns) and bool(namespace("pid")) and pidns != namespace("pid")


def refuse_unreachable(entry: runs.RunEntry | None, shown: str, hello: dict | None = None, *, act: bool = True,
                       signal_it: bool = True) -> None:
    """A job this process cannot reach, refused, each in one text: a cluster submission (its jobs are on Slurm's nodes);
    with `act` (the job is changed), an entry of a newer Heimdall; with `signal_it` (its worker is signalled), a worker
    in a PID namespace not this process's, read from its entry or else its watch socket's greeting `hello`."""
    if act:
        refuse_newer(entry)
    if entry is not None and entry.cluster:
        raise HeimdallError(f"{shown} is a cluster submission: its jobs are on Slurm's nodes",
                            hint="heimdall runs names its heimdall cluster … --status")
    pidns = (entry.pidns if entry is not None else None) or (hello or {}).get("pidns")
    if signal_it and other_namespace(pidns):
        pid = entry.pid if entry is not None and entry.pid else (hello or {}).get("pid")
        raise HeimdallError(f"{shown} (pid {pid}) {OTHER_NAMESPACE}", hint="act on it from where it runs")


def live_at(index: int, live: list | None = None) -> tuple[runs.RunEntry, runs.RunState]:
    """The job [index] of the current list, `heimdall runs` (house.live_entries: the same list, made again now, over
    `live`, the watch sockets' answer, asked here when not given), or refused, naming the list's runs."""
    listed = house.live_entries(runs.entries(), house.live_runs() if live is None else live)
    if not 1 <= index <= len(listed):
        there = "; ".join(house.live_line(n, e, s) for n, (e, s) in enumerate(listed, 1))
        raise HeimdallError(f"no run [{index}] in the current list: " + (f"it holds {len(listed)}" if listed else "it is empty"),
                            hint=f"the current list: {there}" if listed else "heimdall runs --5 lists the latest, of any state")
    return listed[index - 1]


def run_ref(ref: str | int, live: list | None = None) -> tuple[runs.RunEntry, runs.RunState, int | None]:
    """A job named by its form alone (job_form, doc:run-queue), never by its size or by what is live: digits are the
    live [N] of `heimdall runs`; `pid:N` or `p:N` the live run of that worker; `id:<t>`, or text holding a letter or a
    dash, the run whose id is <t> or ends in it. Anything else is refused with the forms. `live`: the watch sockets'
    answer (house.live_runs), asked once here when not given. (entry, state, its live number or None)."""
    text = str(ref).strip()
    live = house.live_runs() if live is None else live
    if re.fullmatch(r"\d+", text):
        try:
            entry, state = live_at(int(text), live)
        except HeimdallError as e:
            tails = [x.id for x in runs.entries() if x.id.endswith(text)]
            named = f"id:{text} is the run {tails[0]}" if len(tails) == 1 else \
                f"id:{text} matches {len(tails)} runs; name more of it" if tails else None
            if named:                                       # beside the current list, never instead of it
                e.hint = f"{named}; {e.hint}" if e.hint else named
            raise
        return entry, state, int(text)
    pid = re.fullmatch(r"(?:pid|p):(\d+)", text)
    if pid:
        listed = house.live_entries(runs.entries(), live)
        found = [(n, e, s) for n, (e, s) in enumerate(listed, 1) if e.pid == int(pid[1])]
        if not found:
            raise HeimdallError(f"no run of pid {pid[1]} in the current list",
                                hint="heimdall runs shows the current list, each run with its pid")
        number, entry, state = found[0]
        if runs.paused(entry):
            raise HeimdallError(f"[{number}] {entry.id} is paused: a paused run has no worker",
                                hint=f"heimdall runs shows its [N]: {number}")
        return entry, state, number
    named = re.fullmatch(r"id:(.+)", text)
    if not job_form(text):
        raise HeimdallError(f"'{text}' names no job: {RUN_FORMS}",
                            hint="heimdall runs shows each live run's [N] and pid, and its id")
    tail = named[1] if named else text
    entries = runs.entries()
    found = [e for e in entries if e.id == tail] or [e for e in entries if e.id.endswith(tail)]
    if len(found) != 1:
        raise HeimdallError(f"no run '{tail}'" if not found else f"{len(found)} runs match '{tail}': "
                            + ", ".join(e.id for e in found[:5]),
                            hint="name more of it" if found else "its id as heimdall runs --week shows it, or its live [N]")
    entry = found[0]
    by_pid = {hello.get("pid"): hello for _, hello in live}
    numbers = {id(e): n for n, (e, _) in enumerate(house.live_entries(entries, live), 1)}
    return entry, house._states([entry], by_pid)[0][1], numbers.get(id(entry))


def cancel_run(ref: str | int) -> int:
    """`heimdall runs --cancel N|ID`: a queued or held job out of its queue, unrun (its waiting worker ends it
    `cancelled`: wait_turn), the run after it then waiting for the one before it."""
    entry, state, number = run_ref(ref)
    refuse_newer(entry)
    index = number or entry.id
    if state.word not in ("queued", "held"):
        raise HeimdallError(f"[{index}] is {state}, not queued: only a queued or held job is cancelled",
                            hint=f"heimdall stop pid:{entry.pid} stops a running one" if state.word == "live"
                            else "heimdall runs shows the current list")
    jobqueue.ask_cancel(entry)
    print(f"cancelling: [{index}] {entry.id} leaves its queue unrun"
          + (f"; the job behind it is now behind {entry.queued_to}" if entry.queued_to else ""))
    return 0


def forget_run(ref: str | int) -> int:
    """`heimdall runs --forget N|ID`: a paused job out of the current list, its entry kept. A queued or held one is
    cancelled, not forgotten (cancel_run)."""
    entry, state, number = run_ref(ref)
    refuse_newer(entry)
    index = number or entry.id
    if state.word in ("queued", "held"):
        raise HeimdallError(f"[{index}] is {state.word}: a queued job is cancelled, not forgotten",
                            hint=f"heimdall runs --cancel {entry.id}")
    if not runs.paused(entry):
        raise HeimdallError(f"[{index}] is {state}, not paused: only a paused job is forgotten",
                            hint="heimdall runs shows the current list")
    runs.update(entry.id, forgotten=round(time.time(), 3))
    print(f"forgotten: [{index}] {entry.id} (its entry kept: heimdall runs --week lists it)")
    return 0


def dispatch_run(ref: str | int) -> int:
    """`heimdall runs --dispatch ID|N`: a queued or held run started now (its waiting worker asked: wait_turn), heading
    a queue of its own with the runs after it."""
    entry, state, number = run_ref(ref)
    shown = f"[{number}] {entry.id}" if number else entry.id
    refuse_unreachable(entry, shown, signal_it=False)                 # an ask file, read by the worker: no signal
    if state.word not in ("queued", "held"):
        raise HeimdallError(f"{shown} is {state}, not queued: only a queued or held run is dispatched",
                            hint="heimdall runs lists the queues")
    jobqueue.ask_dispatch(entry)
    print(f"dispatched: {shown} starts now (within {runs.QUEUE_POLL:g} s), heading a queue of its own; "
          f"heimdall watch pid:{entry.pid} follows it")
    return 0


def prioritise_run(ref: str | int) -> int:
    """`heimdall runs --prioritise ID|N`: a queued or held run moved next after its queue's head (jobqueue.prioritise:
    the waiting workers asked), and the queue's order once they apply it."""
    entry, state, number = run_ref(ref)
    refuse_newer(entry)
    shown = f"[{number}] {entry.id}" if number else entry.id
    if state.word not in ("queued", "held"):
        raise HeimdallError(f"{shown} is {state}, not queued: only a queued or held run is moved in its queue",
                            hint="heimdall runs lists the queues")
    order = jobqueue.prioritise(entry)
    print(f"prioritised: {shown} is first, behind the head (within {runs.QUEUE_POLL:g} s); the queue: {' → '.join(order)}")
    return 0
