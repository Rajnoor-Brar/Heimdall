"""The run's orchestration (rank 5): a request run here (`run_command`: each configuration's stages, `run_one`), after
it is planned and refused (`session_plan`), as a worker of its own or queued (`session_queue`); the queue's commands are
`session_jobs`'. It reads a RunRequest, never the parsed command line, and never imports cli: cli parses, dispatches and
prints."""

from __future__ import annotations

import functools
import json
import os
import threading
import sys
from dataclasses import replace
from pathlib import Path

from . import config as configmod
from . import config_imports, config_model
from . import configure as configuremod
from .configure import given_stages
from . import stages as stagesmod
from . import (
    cluster, job_state, jobqueue, launch, library, paths, plotdoc, progress, record, runs, schema, serials, stopping, tools_check,
    tools_packages, tools_point)
from . import run_phases, runs_recorder
from .errors import HeimdallError
from .request import RunRequest
from .paths import records_root
from .tools import shards_of
from .events import Bus, Hub, Journal, RunBus, RunLog, Writer
from .watch import view
from .stages import draw_run
from .session_plan import (
    Planned, _one_tool_stage, build_plans, configured_plan, crowded, give_mark, header, journal_path, looks, notes_of,
    print_plan, print_why, refusals, run_mark, run_title, shared_by_others, stages_of, writes_snapshot)
from .session_signals import catch_control, catch_pause, catch_signals, control_thread
from .session_queue import background, from_configured, grand_run, live, notify, queue_run, queue_sweep, worker_signals


def run_command(request: RunRequest) -> int:
    stopper, worker = stopping.Stopper(), request.worker
    if worker:
        worker_signals()
        catch_pause(stopper)                # a p while the worker plans: a pause, never SIGUSR1's default death
        catch_control(stopper)              # a --jobs likewise: never SIGUSR2's
    if worker and request.configured:        # execution: from what configuration wrote
        request = from_configured(request)
    if request.mark is not None:             # refused here, before a worker is started
        config_model.check_mark(request.mark, "--mark")
    errand = configmod.load(request.config, sets=request.overrides)
    keys = errand.runs(request.configuration)
    if request.sweep_member:                 # one configuration of a sweep's chain (queue_sweep)
        keys = [request.sweep_member]
    nothing_runs = looks(request, errand, keys)
    if nothing_runs and request.queued_to and "queued_to" in request.from_file:
        request = replace(request, queued_to=None)            # a look: the file's key passed over, a typed one refused
        print("heimdall: [heimdall.run] queued_to passed over: this command queues nothing", file=sys.stderr)
    if nothing_runs and request.priority and "priority" in request.from_file:
        request = replace(request, priority=False)            # with the file's queued_to: passed over by a look
    if request.priority and not worker and not request.queued_to:
        raise HeimdallError("--priority puts a queued run first in its queue: it needs --queued-to RUN",
                            hint="heimdall run … --queued-to RUN --priority" if "priority" not in request.from_file
                            else "[heimdall.run] priority is taken only beside queued_to")
    if request.grand and not worker and (request.queued_to or request.priority):
        raise HeimdallError("--queue joins the grand queue, and --queued-to (or --priority) a run's own queue: give one",
                            hint="heimdall runs --merge moves a queue's waiting runs into the grand queue")
    if request.grand and not worker and nothing_runs:
        raise HeimdallError("--queue queues a run, and --plan, --why, --show-config and the plot stage alone run nothing",
                            hint="leave --queue out")
    if request.queued_to and not worker and nothing_runs:
        raise HeimdallError("--queued-to queues a run, and --plan, --why, --show-config and the plot stage alone run nothing",
                            hint="leave --queued-to out")
    if request.detach and not worker:
        if nothing_runs:
            raise HeimdallError("--detach starts a job in the background, and --plan, --why, --show-config and the plot stage alone run "
                           "nothing", hint="leave --detach out")
        if os.environ.get("SLURM_JOB_ID") or runs.cluster_job():
            raise HeimdallError("--detach in a Slurm job: its processes end with the job's allocation",
                           hint="heimdall run --with slurm submits it as Slurm jobs; or run it here without --detach")
    configured = None                                       # configuration (doc:run-flow): every refusal before a worker
    if not worker and not nothing_runs:                     # a p (SIGUSR1) while it configures: a pause, nothing begun
        catch_pause(stopper)
        catch_control(stopper)
    if not worker and not request.show_config:
        try:
            configured = configuremod.configure(request, errand, keys, plan=functools.partial(configured_plan, errand=errand),
                                                say=not nothing_runs)
        except serials.Cancelled as cancelled:        # q to its question: nothing runs (a sweep: none of it)
            print(cancelled.message)
            return 0
    if request.queued_to and not worker:
        return queue_run(request, errand, configured)
    if request.grand and not worker:
        return grand_run(request, errand, configured)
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
    if nothing_runs:
        bus, recorder = None, None           # nothing runs: nothing to watch
    elif run_phases.spec() is not None:                # a phase's child: its manager keeps the entry, hub and view
        catch_pause(stopper)
        catch_control(stopper)
        bus = Bus()
        if worker:                                  # a --jobs given meanwhile, and one given while it runs
            _controlled(stopper, worker)
            control_thread(stopper, worker, bus, None)
        try:
            return _runs(request, errand, keys, stopper, bus)
        except HeimdallError as error:
            bus.say(error.render())
            raise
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
        if worker and (request.queued_to or request.grand):     # its turn first: then the run, its entry the same
            fields.update(jobqueue.wait_slot(worker, fields) if request.grand else
                          jobqueue.wait_turn(worker, request.queued_to, fields))
            if fields.get("verdict"):
                return int(fields["code"])
        if configured is not None:                          # accepted here, executed here: its entry begun by commit
            configuremod.commit(configured, [fields], write=writes_snapshot(request))
            entry = configured[0].id if runs.entry(configured[0].id) is not None else None
            print(configuremod.configured_line(configured[0]) if len(configured) == 1 else
                  f"configured: {len(configured)} run(s) · {configuremod.shown(entry)}", flush=True)
        else:                                               # a worker: the entry its command began, taken over
            entry = runs.take_over(worker or runs.new_id(), fields)    # the registry (V182): nothing on a read-only root
        hub = Hub({"config": fields["config"], "run": config_imports.shown_name(errand), "configurations": keys, "id": entry, "log": log,
                   "configuration_serials": configuration_serials,
                   "work": str(work) if work else None, "detached": bool(worker)})
        recorder = runs_recorder.Recorder(
            entry,
            configuration_serials,
            {key: tools_point.label_of(errand.configurations[key]) for key in keys},
        )
        bus.subscribe(hub)
        hub.tell = bus.say
        recording = Writer(recorder, "recorder")            # K4: the registry's writes off the emitting thread
        bus.subscribe(recording)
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
            runs.finish(entry, code, crashed, state="paused" if paused else None,   # every event drained first
                        **{**recording.close(), "records": recorder.records, "verdicts": recorder.verdicts,
                           "counts": recorder.counts()})                                     # before the
            hub.close()                                                                              # stream ends
            notify(errand, code, paused)
            following = [e.id for e in runs.entries() if entry and e.queued_to == entry and e.queued]
            if following:
                print(f"queue: {', '.join(following)} " + ("held: this run was stopped" if code == 6 and not paused
                      else "waits: this run is paused" if paused else "starts now"), flush=True)


def _points_planned(request, planned: Planned) -> int:
    """The configuration points a run will end (run, or skip as complete): none when its stages leave them out."""
    return len(planned.plans) if "points" in stages_of(request) else 0


def _runs(request, errand, keys: list[str], stopper: stopping.Stopper, bus, recorder: runs_recorder.Recorder | None = None,
          ahead: dict | None = None) -> int:
    """The command's runs, each planned before the first starts (`ahead`: as configuration planned them); `recorder`
    is told how many points they plan (the registry's progress, `heimdall runs`)."""
    given = ahead or {}
    if len(keys) == 1:
        planned = given.get(keys[0]) or build_plans(request, keys[0])
        if recorder is not None:
            recorder.plan({"": _points_planned(request, planned)})
        sweep = tuple(errand.runs(request.configuration)) if request.sweep_member else ()   # a queued sweep's member
        if request.worker and run_phases.spec() is None and bus is not None and not looks(request, errand, keys):
            return _managed(request, planned, stopper, bus, recorder)       # its phases, each a process (design 29 P4.2)
        return run_one(request, keys[0], stopper, bus=bus, planned=planned, sweep=sweep)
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
    if "plot" not in stages_of(request, planned.configuration) or planned.configuration.library == "fill_only":
        return None
    target = plotdoc.path_of(tools_point.run_folders(planned.errand, planned.configuration).results)
    if not target.is_file():
        return None
    doc, configuration, members = plotdoc.load(target)
    return (doc, target, configuration, members) if doc.plot else None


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
                  "parallelism": "auto" if configuration.parallelism_auto else configuration.parallelism,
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


def not_run(path: Path | None, title: str, message: str, following: Path | None, bus=None) -> None:
    """A run that could not be planned at its turn still says so: to the watchers, and in its journal
    (--journal), so heimdall runs -w --file moves on."""
    journal = Journal(path, runs=paths.log_settings()["runs"]) if path is not None else None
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


def run_one(request, key: str, stopper: stopping.Stopper, *, number: int = 0, following: Path | None = None,
            planned: Planned | None = None, bus: Bus | None = None, compares: bool = True, sweep: tuple = ()) -> int:
    """One run: its stages walked (stages.run_stages), said on `bus` (V72). In a sweep of runs, `number` is its place
    (a `run NN - <title> -` line first), and `following` is the next run's journal (--journal), named in this one's
    `run finished` event so that heimdall runs -w --file follows on."""
    planned = planned or build_plans(request, key)
    errand, configuration, every, plans = planned.errand, planned.configuration, planned.every, planned.plans
    names, phase = run_names(request, configuration), run_phases.spec()
    title_line = header(number, configuration) if number else ""
    if looks(request, errand, [key]):
        return _shown_or_drawn(request, planned, names, title_line, number)
    if phase is None:                                       # a phase's child: its manager refused for the whole run
        refusals(request, planned)
    if stopper.halted:                       # Ctrl-C or a pause while this run was being planned
        said = f"{title_line + ': ' if title_line else ''}{'paused' if stopper.paused else 'stopped'} before it began: " \
            "nothing run"
        print(said)                          # its view is not up yet: said here, and to a watcher
        if bus is not None:
            bus.say(said)
        return 6
    mark = give_mark(request, errand, configuration)
    bus = bus if bus is not None else Bus()
    if threading.current_thread() is threading.main_thread():
        catch_signals(stopper)
    ctx = stagesmod.Context(planned, stopper, bus, runs_recorder.Tally(), logs=paths.keeping("logs"), rerun=request.rerun,
                         wait_held=request.wait, force=request.restat, redraw=request.redraw, compares=compares, sweep=sweep,
                         narrowed="--points" if request.points else None,
                         names=names, known=record.constants(every, errand, configuration) if every else {})
    ctx.launch = launch.joined() or _launched(request, planned, names)
    if phase is not None:
        run_phases.seed(ctx, phase)                        # where the phase before it left (its carry)
    first = phase is None or not phase.get("carry")         # the run's first process: its notes said once
    record.HOLDER_EXTRA["launch"] = str(ctx.launch)        # its jobs' locks are siblings' (design 29 P2.3)
    ctx.phases = launch.PhaseLock(ctx.launch)
    if "points" in names:
        ctx.phases.points()                                # shared while it runs points (design 29 P4.1)
    outcomes: list = []
    with stagesmod.listening(ctx, _listeners(request, planned, bus, ctx.tally, ctx.launch, names, ctx.stopper), following):
        if number > 1:
            bus.say("")
        bus.emit("", "", stagesmod.started(planned, stopper, mark, title_line, run_title(errand, configuration, plans, mark),
                                        ctx.known))
        if first:
            _say_notes(bus, errand, configuration, plans)
        if (dropped := stagesmod.record_run(ctx, given_stages(planned))) and first:
            bus.say(f"   note: {len(dropped)} point(s) recorded in {tools_point.run_dir(errand, configuration)} are not in the config "
                    f"now ({', '.join(dropped[:4])}{', …' if len(dropped) > 4 else ''}): its snapshot and points.json describe "
                    "the config as it is; give the configuration a serial of its own to keep a run whole")
        if "points" in names:
            if own := library.own_line(every, configuration):
                bus.say(f"   {own}")
            if existing := library.existing_line(every, configuration):
                bus.say(f"   {existing}")
            pool_points(plans, errand, request.rerun is True, bus)
        stagesmod.write_manifest(ctx)
        outcomes = stagesmod.run_stages(ctx, names)
        code = stagesmod.code_of(ctx, outcomes)
        if ctx.finished and run_phases.ends(phase, code):       # a phase's child: the one that ends the chain
            bus.say(ctx.verdict)                 # before end(): the view's thread prints it (V32)
            if failures := ctx.tally.failures(ctx.run):          # V200: which failed, and why
                bus.say("failed:\n" + "\n".join(failures))
        if phase is not None:
            run_phases.write_carry(ctx, phase)
    return code


def run_names(request, configuration) -> frozenset:
    """The stages a run of `configuration` walks: its own (stages_of), a fill_only library's pre and points alone, an
    existing_only one's no pre."""
    names = stages_of(request, configuration) & ({"pre", "points"} if configuration.library == "fill_only" else set(stagesmod.STAGES))
    return names - {"pre"} if configuration.library == "existing_only" else names


def _managed(request, planned: Planned, stopper: stopping.Stopper, bus, recorder) -> int:
    """A worker's run as its run manager (run_phases): refused and launched here, its phases each a child, heard on
    this process's bus through the manager's view and journal."""
    names = run_names(request, planned.configuration)
    names = names - {"pre"} if planned.pre is None else names    # no pre tools: no pre phase, no process for it
    refusals(request, planned)
    if stopper.halted:
        said = f"{'paused' if stopper.paused else 'stopped'} before it began: nothing run"
        print(said)
        bus.say(said)
        return 6
    joined = launch.joined()
    resume = joined is not None and bool(launch.read(joined).get("entry"))     # a dead manager's launch, resumed
    if resume:
        launch.note(joined, entry=request.worker)             # its manager now (launch.of_entry)
    folder = joined if resume else _launched(request, planned, names, manager=request.worker)
    shown = view(request.plain, every=paths.log_settings()["worker_every"])
    journal = Writer(Journal(planned.plans[0].folders.journal, run=getattr(bus, "run", None), runs=paths.log_settings()["runs"]),
                     "journal") if planned.plans and paths.keeping("journal") else None
    heard = [shown, *([journal] if journal else [])]
    for each in heard:
        bus.subscribe(each)
    try:
        return run_phases.manage(request, request.worker, folder, names, bus, stopper, recorder, resume=resume)
    finally:
        for each in heard:
            bus.unsubscribe(each)
        shown.end()
        if journal is not None:
            journal.close()


def _controlled(stopper: stopping.Stopper, run_id: str) -> None:
    """A `--jobs` its run was given before this child began: its cap, quietly (its manager's entry says it)."""
    try:
        stopper.set_parallelism(runs.read_control(run_id)["parallelism"])
    except (ValueError, KeyError, TypeError):
        pass


def _launched(request, planned: Planned, names, manager: str | None = None) -> Path:
    """A local run's launch (design 29 P2.1): its Run's launches/<stamp>/launch.json, its one job each phase's (a run
    manager's, `<phase>-<its id>`, its `entry` its id)."""
    rerun = request.rerun is True
    phases = launch.phases_of(names)
    made = launch.fields(planned, "local", phases, {phase: {f"{phase}-{manager}" if manager else job_id(request, names): 1}
                                                     for phase in phases},
                           units=shards_of(planned.plans), todo=[p for p in planned.plans if rerun or not record.is_complete(p)],
                           sets=request.overrides, rerun=rerun)
    run = records_root() / tools_point.run_dir(planned.errand, planned.configuration)
    launch.prune(run, max(0, paths.log_settings()["runs"] - 1))         # [run] log runs: the runs kept, this one with them
    return launch.begin(run, {**made, **({"entry": manager} if manager else {})})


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
            for line in tools_check.card_view(plans[0], request.card):
                print(line)
            return 0
        print_plan(errand, configuration, plans, planned.post, planned.pre, planned.combined,
                   mark=run_mark(request, errand, configuration),
                   rerun=request.rerun is True and "points" in stages_of(request, configuration), every=every)
        return 0
    give_mark(request, errand, configuration)
    return 1 if draw_run(errand, configuration, planned.combined or every, print,
                         narrowed="--points" if request.points else None) else 0


def job_id(request, names) -> str:
    """This job's id in its launch (design 29 P2.2): a Slurm worker's `<label>-<job>_<task>` (its event file's), another
    Slurm job's `<phases>-<job>`, locally the registry id (`local` for a run typed in the terminal)."""
    if (phase := run_phases.spec()) is not None:
        return str(phase["job"])
    label, array, task, job = (os.environ.get(cluster.WORKER_VAR), os.environ.get("SLURM_ARRAY_JOB_ID"),
                               os.environ.get("SLURM_ARRAY_TASK_ID"), os.environ.get("SLURM_JOB_ID"))
    if label:
        return f"{'worker' if label == '1' else label}-" + (f"{array}_{task}" if array and task else job or f"pid{os.getpid()}")
    if job:
        return f"{'-'.join(launch.phases_of(names)) or 'job'}-{job}"
    return request.worker or "local"


def _listeners(request, planned: Planned, bus, tally, launched: Path | None = None, names=(), stopper=None) -> list:
    """A run's listeners, the view first: the view (a worker's: a progress line each [run] log worker_every seconds,
    V202), the tally (the verdict's counts and failures, V200), the run log (always, V202), the journal (--journal),
    the job's state.json in its launch (design 29 P2.2)."""
    errand, configuration, plans = planned.errand, planned.configuration, planned.plans
    phase, relayed = run_phases.spec(), run_phases.relay()
    shown = run_phases.Quiet() if phase is not None else \
        view(request.plain, every=paths.log_settings()["worker_every"] if request.worker else 5.0)
    job_name = job_id(request, names)                   # its account: the job's own, in its launch (design 29, gate 5)
    account = launched / job_state.JOBS / job_name / launch.EVENTS if launched is not None \
        else tools_point.run_folders(errand, configuration).run_log
    whole = bool(os.environ.get(cluster.WORKER_VAR))    # a Slurm worker's whole (round 47 P1)
    run_log = Writer(RunLog(account, run=getattr(bus, "run", None), runs=paths.log_settings()["runs"],
                            compact=not whole and paths.log_settings()["compact"], rotate=launched is None), "runlog")
    journal = Writer(Journal(plans[0].folders.journal, run=getattr(bus, "run", None), runs=paths.log_settings()["runs"]),
                     "journal") if plans and paths.keeping("journal") and phase is None else None
    job = Writer(job_state.JobState(launched, job_name, sorted(names, key=stagesmod.STAGES.index),
                                    stopper=stopper, say=bus.say).start(), "job") if launched is not None else None
    return [shown, tally, run_log, *([journal] if journal else []), *([job] if job else []),
            *([Writer(relayed, "relay")] if relayed is not None else [])]


def _say_notes(bus, errand, configuration, plans) -> None:
    """The notes a run says before its points: crowding, the plans' notes, the stack's warnings (V97), the serial chosen."""
    if crowded(configuration, plans):
        bus.say(f"   note: {crowded(configuration, plans)}")
    for note in notes_of(plans):
        bus.say(f"   note: {note}")
    for warning in tools_packages.meta_notes(errand):                    # V97
        bus.say(f"   warning: {warning}")
    for line in configuration.serial_lines:                     # the Run chosen by its baseline (auto-serial)
        bus.say(f"   {line}")
