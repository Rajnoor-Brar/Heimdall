"""A run planned and shown (rank 5): the request's points built (`build_plans`), configured and refused before anything is
written (`configured_plan`, `refusals`, the overwrite checks), and the printed plan with its stages, totals and marks."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from . import (
    config_chain, config_imports, config_model, execute, identity, library, paths, plot_checks, plot_figures, plotdoc, post,
    record, runs, schema, serials, sweep, tools, tools_argv, tools_check, tools_packages, tools_point)
from . import cluster, record_snapshot, site, sweep_sets
from . import config as configmod
from . import stages as stagesmod
from .errors import HeimdallError, did_you_mean
from .paths import records_root
from .quantities import load_master


def job_form(text: str) -> bool:
    """Whether `text` has a job's form (run_ref resolves it): digits, `pid:N` or `p:N`, `id:<t>`, or text holding a letter
    or a dash that is neither `pidN` nor holds a colon."""
    if re.fullmatch(r"\d+|(?:pid|p):\d+|id:.+", text):
        return True
    return ":" not in text and bool(re.search(r"[A-Za-z-]", text)) and not re.fullmatch(r"(?:pid|p)\d+", text)


@dataclass
class Planned:
    """One run, planned: what `heimdall run CONFIG CONFIGURATION` executes."""
    errand: config_model.Errand
    configuration: config_model.Configuration
    every: list                                    # every point's plan
    plans: list                                    # the points to run (--points)
    post: object                                   # the post stage's plan, or None
    pre: object                                    # the pre stage's plan, or None
    combined: list                                 # the combined groups (V35)
    written: bool = False                          # its config/ written at acceptance (configure.commit)


def build_plans(request, key: str | None, ask: bool = False) -> Planned:
    errand, configuration = configmod.for_configuration(configmod.load(request.config, sets=request.overrides), key)   # V179
    plot_checks.validate(errand)                    # before anything is planned (V54): a [plot] typo costs no planning
    master = load_master(errand.assignment, errand.master_toml, errand.folder)
    points = sweep.points(errand, configuration)
    merged = tools.units(errand, configuration, points) if tools.sharded(configuration) else None
    chosen = {p.index for p in sweep.select_points(errand, configuration, [u.point for u in merged] if merged else points,
                                                   request.points)}
    into = request.into          # a worker's: the Run configuration chose, its config/ what it wrote
    if into is not None and into.name.split("_", 1)[0].isdigit():
        configuration.serial = int(into.name.split("_", 1)[0])
        configuration.serial_note = f"folder {configuration.serial:02d}: as configured"
    elif configuration.serial_auto:              # the Run by its recorded baseline, before one plan (auto-serial)
        serials.choose(errand, configuration)
    if into is None:                             # that Run with other points: its question (`ask`: configuration's)
        serials.approve(request, errand, configuration, ask=ask)
    pre_plan, plans = _planned_points(errand, configuration, master, points, merged)
    if into is None and configuration.serial_auto and (changed := serials.changed_line(configuration, plans)):
        configuration.serial_lines.append(changed)
    serials.check_names(errand, plans)           # a point's folder in its Run's config/ (auto-serial)
    again = request.rerun and "points" in stages_of(request, configuration)   # the points run anew
    seeded = tools.shards_of(plans)             # a merged point's shards are seeded as points; the point is not
    record.assign_seeds(seeded, frozenset(p.point.name for p in seeded if again and p.point.index in chosen
                                          and record.stale(p, request.rerun)))
    covering = {id(p) for p in tools_check.covering_points(seeded)} if plans and into is None else set()
    for plan in [*seeded, *(p for p in plans if p.shards)]:
        if plan.shards:                          # its merges and what runs once: seeded from its identity, as a stage
            plan.seed = identity.seed_of(plan.identity, plan.threads, plan.seed_range)
        tools_argv.finalise(plan, plan.seed)
        if into is not None:                     # as configured: checked there or at its start; changed, not run
            given = record_snapshot.given_of(plan)
            plan.card_checked = bool(given.get("card_checked"))
            if given and given.get("identity") != plan.identity:
                plan.changed = CHANGED.format(config=request.configured_config or request.config)
        elif id(plan) in covering:
            tools_check.check_cards(plan)              # the tools read their cards (V59), cached by text
        else:                                    # every value's lines are read in the covering points: the rest at its start
            plan.card_checked = False
    if configuration.parallelism_auto or os.environ.get(cluster.WORKER_VAR):   # "auto" (V75), or a Slurm worker's
        # allocation (design 19 P2): from the plans' cores, a shard's (design 22 item 6)
        configuration.parallelism = execute.auto_parallelism(seeded)
    plot_checks.check_texts(errand, plans)              # a placeholder typo costs no point run (V66) …
    plot_checks.check_plot_from(errand, configuration, plans)   # … nor a plot_from naming no point's YODA (round 49)
    plot_checks.check_figures(errand, configuration)    # … nor a band's (V69)
    present = _present(request, errand, configuration, plans)
    return Planned(errand, configuration, plans, [p for p in present if p.point.index in chosen],
                   post.plan(errand, configuration, master, present), pre_plan, [])


def _present(request, errand, configuration, plans: list) -> list:
    """The points a run takes: all of them; under `library = "existing_only"`, those the library holds, each other one
    marked absent (planned, recorded "not in the library", never run). Refused: --rerun there (it would generate), and a
    configuration none of whose points the library holds."""
    if configuration.library != "existing_only":
        return plans
    where = f"{errand.path}: {schema.key_path('cfgs', configuration.key, 'library')}"
    if request.rerun:
        raise HeimdallError("--rerun runs points again, and library = \"existing_only\" generates nothing", where=where,
                            hint="library = true runs what is missing and --rerun what is there")
    for plan in plans:
        plan.absent = "" if library.present(plan) else library.ABSENT
    found = [p for p in plans if not p.absent]
    if not found:
        raise HeimdallError(f"configuration '{configuration.key}': none of its {len(plans)} point(s) is in the library, "
                            "and library = \"existing_only\" generates nothing", where=where,
                            hint="library = true runs them into the library")
    return found


def _planned_points(errand, configuration, master, points, merged=None):
    """The pre stage and every point, planned in the configuration's folder, with their identities. `merged`: a sharded
    configuration's points (tools.units), each planned as its shards and its merges (design 22)."""
    pre_plan = post.plan_pre(errand, configuration, master, points)
    plans = []
    for point in points if merged is None else []:
        plan = tools.plan_point(errand, configuration, point, master, pre=pre_plan)
        _identified(configuration, plan)
        plans.append(plan)
    for unit in merged or []:
        plan = tools.plan_unit(errand, configuration, unit, master, pre=pre_plan)
        for shard in plan.shards:
            _identified(configuration, shard)
        plan.identity = identity.identity(plan)
        plans.append(plan)
    return pre_plan, plans


def _identified(configuration, plan) -> None:
    """A point's identity, and its library key when it is pooled."""
    plan.identity = identity.identity(plan)
    if (configuration.library and not library.own_folder(plan)) or library.linked(plan):
        # the points library (points-library P4), but for a folder of the Run's own; or an adopted Run's point
        plan.library = library.key(plan)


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
    in a sweep of runs it is skipped instead), a pre stage its points need, a --here run of points on a login node beside
    its latest submission's live jobs (K7, unless --force), a set serial's promise (refuse_overwrites).
    Configuration says them, before anything detaches or queues."""
    errand, configuration, post_plan, pre_plan = planned.errand, planned.configuration, planned.post, planned.pre
    stages = stages_of(request, configuration)
    if configuration.library == "fill_only":
        stages = stages & {"pre", "points"}
    elif configuration.library == "existing_only":           # nothing generated: no pre stage
        stages = stages - {"pre"}
    if request.restat and "stats" not in stages:
        raise HeimdallError("--restat measures again, and this job's stages have no stats",
                            hint="leave --restat out, or name stats in --stages")
    if request.redraw and "stats" not in stages:
        raise HeimdallError("--redraw draws stats' drawings again, and this job's stages have no stats",
                            hint="leave --redraw out, or name stats in --stages")
    if alone and stages == {"post"} and post_plan is None:
        raise HeimdallError(f"configuration '{configuration.key}' has no post tools", where=f"{errand.path}: {schema.key_path('cfgs', configuration.key, 'chain')}",
                            hint='the chain\'s last entry: { after = ["merge"] }')
    if alone and stages == {"pre"} and pre_plan is None:
        raise HeimdallError(f"configuration '{configuration.key}' has no pre tools", where=f"{errand.path}: {schema.key_path('cfgs', configuration.key, 'chain')}",
                            hint='the chain\'s first entry: { before = ["fetch"] }')
    if "points" in stages and "pre" not in stages and pre_plan is not None and not record.is_complete(pre_plan):
        raise HeimdallError(f"configuration '{configuration.key}': the pre stage is not complete, and the points need it",
                       hint="run --stages pre first (heimdall run --with slurm's pre job does), or leave --stages out")
    if request.here and "points" in stages and site.role() == "login":
        cluster.live_submission(planned, request.force, "--here would run the same points beside them, with locks that "
                                "do not meet across nodes (V516)",
                                hint=f"heimdall runs {tools_point.run_dir(planned.errand, configuration).as_posix()}; or --force",
                                force_hint="--force runs it here anyway")
    refuse_overwrites(planned, request, stages)


def looks(request, errand=None, keys=()) -> bool:
    """Whether this `heimdall run` only looks: --plan, --why, --show-config, or the plot stage alone, by --stages or by
    each of `keys`' [errand] stages (`errand` read). The one place it is decided: a look is configured, never a job,
    and writes nothing."""
    if request.why or request.plan or request.show_config:
        return True
    if request.stages is not None or errand is None or not keys:
        return stages_of(request) == {"plot"}
    return all(stages_of(request, configmod.for_configuration(errand, key)[1]) == {"plot"} for key in keys)


def configured_plan(request, key: str, alone: bool = True, errand=None) -> Planned:
    """One configuration, configured: its plan and, for a run that executes, what would refuse it (`alone`: the
    command's one configuration; `errand`: the file as read, else read here)."""
    look = looks(request, errand if errand is not None else configmod.load(request.config, sets=request.overrides), [key])
    planned = build_plans(request, key, ask=not look)
    if not look:
        refusals(request, planned, alone=alone)
    return planned


def refuse_overwrites(planned: Planned, request, stages=None) -> None:
    """A set serial's promise: a changed configuration never overwrites what it made, unless --rerun says to."""
    c = planned.configuration
    changed = [] if request.rerun or (request.overwrite and not c.numbered) else overwrites(planned, stages)
    if changed:
        names = ", ".join(s.point.name if hasattr(s, "point") else "pre" for s in changed[:4]) + (", …" if len(changed) > 4 else "")
        where = c.origins.get("serial", "[errand]")
        raise HeimdallError(f"configuration '{c.key}': {len(changed)} of its points in {tools_point.run_dir(planned.errand, c)} were "
                       f"made from other inputs ({names}); running would overwrite them",
                       where=f"{planned.errand.path}: {where}",
                       hint=f"{_fresh(c)}; --rerun replaces them; --why says what changed")


def _fresh(configuration) -> str:
    """What gives a configuration's changed points a folder of their own: another serial, or one in its name."""
    if not configuration.numbered:
        return 'prefix = ["serial"] numbers its folders, one for each baseline; --overwrite replaces the points'
    return f"serial = {configuration.serial + 1} gives a fresh folder; or leave serial out and the runner numbers it"


def journal_path(errand, configuration) -> Path:
    """records/<A>/<E>/<R>/status.jsonl: a --journal run's events, which heimdall runs -w --file follows."""
    return tools_point.run_folders(errand, configuration).journal


def header(number: int, configuration) -> str:
    """'run 02 - Beam energies -': a run's place in a sweep of runs, and its title (V38)."""
    return f"run {number:02d} - {configuration.title} -"


def _print_stage(title: str, stage, errand) -> None:
    print(f"{title}   identity {stage.identity[:12]}")
    for line in tools_check.describe(stage, errand)[1:]:
        print(line)
    print(f"  results {stage.res}   ({'complete' if record.is_complete(stage) else 'to run'})")


def run_title(errand, configuration, plans, mark: str | None = None) -> str:
    """A run's title, two lines (the user's form, 2026-10-26):

        zeus_validation · 12  ·  generator_pdf [nlo]
           - 16 point(s), 1000000 events, 1 threads, 19 at once (~38 of 24 usable cores)

    the run's name, its serial (none when it has none) and the configuration, with its tag when it has one; then its
    size."""
    own = config_imports.run_name(errand, configuration)
    serial = configuration.serial
    head = f"{own} · {serial:02d}  ·  {configuration.key}" if serial is not None else f"{own}  ·  {configuration.key}"
    head += f" [{mark}]" if mark else ""
    return (f"{head}\n   - {len(plans)} point(s){shards_said(plans)}, {configuration.events} events, "
            f"{configuration.threads} threads" + parallel_note(configuration, tools.shards_of(plans)))


def parallel_note(configuration, plans) -> str:
    """', 4 at once (~6 of 24 usable cores)' for the title and --plan; nothing when one at a time (V36): the costliest
    point's weighted demand at that parallelism (tools_point.demand)."""
    if configuration.parallelism <= 1 or not plans:
        return ""
    at = configuration.parallelism
    need = tools_point.demand(tools_point.costliest(plans, at), at)
    return f", {at} at once (~{need} of {paths.usable_cores()} usable cores)"


def cores_line(configuration, plans) -> str:
    """--plan's account of the cores the points at once need (doc:scale): each table's terms of the
    costliest point's busiest group; nothing when one at a time."""
    if configuration.parallelism <= 1 or not plans:
        return ""
    at = configuration.parallelism
    worst = tools_point.costliest(plans, at)
    terms = " + ".join(term.said(at) for term in tools_point.cores_parts(worst))
    how = "parallelism \"auto\": the most whose need fits" if configuration.parallelism_auto else f"parallelism {at}"
    return (f"cores: {tools_point.demand(worst, at)} of {paths.usable_cores()} usable ({how}), the costliest point's "
            f"busiest group, ⌈at once × instances × cores × weight⌉ a table: {terms}")


def threads_note(configuration) -> str:
    """G2: `threads = 0` is the machine's count, in each identity, though this process may use fewer."""
    usable, machine = paths.usable_cores(), os.cpu_count() or 1
    if not configuration.threads_auto or usable >= machine:
        return ""
    return f"threads = 0 is this machine's {machine} cores; this process may use {usable} (taskset)"


def crowded(configuration, plans) -> str:
    """A warning when the points at once want more cores than this process may use."""
    if configuration.parallelism <= 1 or not plans:
        return ""
    at, usable = configuration.parallelism, paths.usable_cores()
    need = tools_point.demand(tools_point.costliest(plans, at), at)
    if need <= usable:
        return ""
    return (f"parallelism {at} needs ~{need} cores, more than the {usable} usable here: lower threads, copies or "
            f"parallelism, or accept the oversubscription")


def totality_pages(errand, configuration, points: list) -> tuple[int, str]:
    """The pages per object the totality set draws (V195: its own axes, not plot_points'), and what other sets
    the configuration draws, for --plan's plot line."""
    try:
        spec = sweep_sets.set_entries({sweep_sets.TOTALITY: sweep_sets.totality(configuration, points)}, sweep_sets.TOTALITY)[0]
        count = len(sweep_sets.set_batches(errand, points, spec)[0])
    except Exception:                    # a count never stops a plan (listed points' KeyError): plot_points'
        count = len(sweep.pages(configuration, points))
    raw_draw, across = sweep_sets.effective_draw(errand, configuration, errand.plot or {})
    drawn = (sweep_sets.drawn_names(raw_draw, across=across) or []) if "plot" in configuration.stages else []
    others = [s for s in drawn if s != sweep_sets.TOTALITY]
    note = f" ({found})" if "plot" in configuration.stages and (
        found := sweep_sets.omitted_draw_note((errand.plot or {}).get("sets"), raw_draw, across=across)) else ""
    return count, (f", and {len(others)} more set(s) ({', '.join(others)})" if others else "") + note


def writes_line(points: int, configuration, kept: set[str]) -> str:
    """What `points` points of `configuration` write to records/ by default, and with `logs` and `journal` kept
    (doc:provenance): stated, never refused."""
    line = (f"records and logs: about {paths.human_size(points * record.RECORD_BYTES)} in "
            f"{points * record.RECORD_FILES:,} files")
    if "logs" in kept:
        line += ", and each tool's whole output"
    if "journal" in kept:
        events = configuration.events if isinstance(configuration.events, int) else 0
        size = points * events // 100 // max(1, configuration.threads or 1) * record.JOURNAL_LINE
        line += f"; the journal: about {paths.human_size(size)} for a Pythia chain"
    return line


def shards_said(plans) -> str:
    """' (12 shards)' after a count of points made of shards (design 22), else nothing."""
    count = sum(len(p.shards) for p in plans)
    return f" ({count} shard{'s' if count != 1 else ''})" if count else ""


def tree_lines(plan, errand) -> list[str]:
    """--plan's tree of a point made of shards (design 22 P3.4): the point; each shard with its tag, events, seed and
    state (`library <key16>`, complete or to run); each merge with its level, mode and argv; then what runs once."""
    modes = ", ".join(f"{level['mode']} {'+'.join(level['combines'])}" for level in plan.tree)
    spares = (f", {plan.quorum} of them merged: the first {plan.quorum} complete of {len(plan.shards)} "
              f"({len(plan.shards) - plan.quorum} spare)") if plan.quorum else ""         # V596
    lines = [f"point {plan.point.index} {plan.point.name}   identity {plan.identity[:12]}   {plan.events:,} events, "
             f"{len(plan.shards)} shards ({modes}){spares}"]
    for k, shard in enumerate(plan.shards):
        state = f"library {shard.library[:16]}" if shard.library else ""
        state = ", ".join(s for s in (state, "complete" if record.is_complete(shard) else "to run") if s)
        state = f"spare: {state}" if plan.quorum and k >= plan.quorum else state
        lines.append(f"  shard {shard.point.name.rsplit('/', 1)[1]:14s} {shard.events:>12,} events   seed {shard.seed}   ({state})")
    merging = {m["tag"] for level in plan.tree for m in level["merges"]}
    for level in plan.tree:
        for merge in level["merges"]:
            step = plan.rendered[merge["tag"]]
            reads = sum(len(i.paths) if i.kind == "points" else 1 for i in step.inputs)     # shards, or the merges before
            lines.append(f"  merge {level['level']} {level['mode']} ({reads}): {' '.join(step.argv)}")
    once = [s.tag for group in plan.groups for s in group if s.tag not in merging]
    if once:
        lines.append(f"  once  {', '.join(once)}")
        for group in plan.groups:
            for step in group:
                if step.tag not in merging:
                    lines.append(f"    {step.tag}: {' '.join(step.argv)}")
    return lines


def print_plan(errand, configuration, plans, post_plan=None, pre_plan=None, combined=(), mark=(None, ""), rerun=False,
               every=None) -> None:
    units = tools.shards_of(plans)              # a shard counts its cores as a point does (design 22 item 6)
    print(f"run {config_imports.run_name(errand, configuration)} ({errand.path}) · configuration {configuration.key}: {len(plans)} point(s)"
          f"{shards_said(plans)}, {configuration.events} events, {configuration.threads} threads" + parallel_note(configuration, units))
    print(writes_line(len(tools.units_of(plans)), configuration, paths.keep()))
    if mark[0]:
        print(f"mark: {mark[0]} ({mark[1]})")
    if line := cores_line(configuration, units):
        print(line)
    if crowded(configuration, units):
        print(f"note: {crowded(configuration, units)}")
    if note := threads_note(configuration):
        print(f"note: {note}")
    if configuration.shard_note:
        print(f"note: {configuration.shard_note}")
    for note in notes_of(units):
        print(f"note: {note}")
    if own := library.own_line(units, configuration):
        print(own)
    if existing := library.existing_line(tools.shards_of(every or plans), configuration):
        print(existing)
    for line in rerun_lines(units) if rerun else ():
        print(line)
    for warning in tools_packages.meta_notes(errand):                    # V97
        print(f"warning: {warning}")
    if configuration.serial_note:
        print(f"note: {configuration.serial_note} (no serial set: the runner numbers the folder)")
    for line in configuration.serial_lines:
        print(line)
    for note in configuration.appendix_notes:                        # the appendixes (doc:errand-file)
        print(f"note: {note}")
    if not configuration.serial_auto:
        changed = record.overwritten([s for s in (pre_plan, *tools.units_of(plans)) if s is not None])
        if changed:
            fresh = f"serial = {configuration.serial + 1}" if configuration.numbered else 'prefix = ["serial"], --overwrite'
            print(f"warning: {len(changed)} of these were made from other inputs: running refuses to overwrite them "
                  f"({fresh}, or --rerun)")
    if configuration.seed != "identity":
        print(f"seeds: {config_model.seed_parts(configuration.seed)[0]}")
    if pre_plan is not None and configuration.library != "existing_only":
        _print_stage("pre (before every point)", pre_plan, errand)
    for plan in plans:
        state = "complete" if record.is_complete(plan) else "to run"
        if plan.shards:
            for line in tree_lines(plan, errand):
                print(line)
            print(f"  output  {plan.out}\n  results {plan.res}   ({state})")
            continue
        if plan.library:
            state += f"; library {plan.library[:16]}" + (f", first by {first}" if (first := library.first(plan)) else "")
        for line in tools_check.describe(plan, errand):
            print(line)
        print(f"  output  {plan.out}\n  results {plan.res}   ({state})")
    for group in combined:
        _print_stage(f"combined {group.point.name} (merges {len(group.upstream)} points: "
                     f"{', '.join(configuration.combine)})", group, errand)
    if post_plan is not None:
        _print_stage("post (after every point)", post_plan, errand)
    if errand.plot and plans:
        count, more = totality_pages(errand, configuration, [p.point for p in plans])
        print(f"plot: {count} page(s) per object in totality{more}, "
              f"{', '.join(plot_figures.formats_of(errand.plot))} → {plans[0].folders.plots}")


def print_why(errand, configuration, plans, post_plan=None, pre_plan=None, combined=()) -> None:
    """--why (V57): each point and stage that would run, and what changed since it last completed."""
    stages = [*([pre_plan] if pre_plan else []), *tools.units_of(plans), *combined, *([post_plan] if post_plan else [])]
    todo = [p for p in stages if not record.is_complete(p)]
    print(f"run {config_imports.run_name(errand, configuration)} · configuration {configuration.key}: {len(todo)} of {len(stages)} to run")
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


def writes_snapshot(request) -> bool:
    """Whether this run writes its Run's config/ (configure.commit's `write`): every run does, `--stages points` too,
    so it claims its number; a cluster's points task does not (runs.cluster_job), as its submission wrote it and its
    tasks would race to write it again."""
    return stages_of(request) != {"points"} or not runs.cluster_job()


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


def run_mark(request, errand, configuration) -> tuple[str | None, str]:
    """A run's mark (V223) and where it comes from: --mark, else the one its folder's record has (a folder run again
    keeps what heimdall u-rec mark gave it), else its configuration's `mark` key; (None, "") for none."""
    if request.mark:
        return request.mark, "--mark"
    if (kept := record_snapshot.run_mark(tools_point.run_folders(errand, configuration).record)) is not None:
        return kept or None, "its folder's"                    # "": cleared by heimdall u-rec mark, the key no more
    if configuration.mark:
        origin = configuration.origins.get("mark", "the configuration")
        return configuration.mark, origin.replace(f"[errand.{config_chain.CFGS}.", "[cfgs.")
    return None, ""


def give_mark(request, errand, configuration) -> str | None:
    """The run's mark written into its folder's record (records/<A>/<E>/<R>/mark), the plot document's [source].mark
    being written from it; nothing for an unmarked run."""
    mark, _ = run_mark(request, errand, configuration)
    folders = tools_point.run_folders(errand, configuration)
    if mark and mark != record_snapshot.run_mark(folders.record):
        record_snapshot.write_run_mark(folders.record, mark)
        if (document := plotdoc.path_of(folders.results)).is_file():
            plotdoc.write_mark(document, mark, record_snapshot.run_labels(folders.record))      # drawn across before its plot stage: the new mark
    return mark


CHANGED = "inputs changed since configuration: heimdall run {config} configures it again"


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
