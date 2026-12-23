"""`heimdall run … --plan` (rank 8, round 63 P9c): the plan printed and nothing launched. Today's
`runner/session_plan.print_plan` and the helpers it prints with, copied (`COPIED.toml`), over the new tree's modules.

Changed from today's: the cores lines speak of `[local] workers` (P0d, V663: `core.execution.sizing`), not of
`parallelism`, and the workers line says how many and why (`initiator.workers_of`). The plot line is today's (round 64
P10s, with the plot stage)."""

from __future__ import annotations

import os

from core.errand import config_imports, config_model, sweep, sweep_sets
from core.primitives import paths
from core.primitives.paths import records_root
from core.tools import library, record, tools, tools_check, tools_packages, tools_point
from core.ui import formatting as fmt


def _print_stage(title: str, stage, errand) -> None:
    print(f"{title}   identity {stage.identity[:12]}")
    for line in tools_check.describe(stage, errand)[1:]:
        print(line)
    print(f"  results {stage.res}   ({'complete' if record.is_complete(stage) else 'to run'})")


def parallel_note(configuration, plans, at: int = 1) -> str:
    """', 4 at once (~6 of 24 usable cores)' for the title and --plan; nothing when one at a time (V36): the costliest
    point's weighted demand at `at` workers (tools_point.demand)."""
    if at <= 1 or not plans:
        return ""
    need = tools_point.demand(tools_point.costliest(plans, at), at)
    return f", {at} at once (~{need} of {paths.usable_cores()} usable cores)"


def cores_line(configuration, plans, at: int = 1, how: str = "") -> str:
    """--plan's account of the cores the points at once need (doc:scale): each table's terms of the
    costliest point's busiest group; nothing when one at a time."""
    if at <= 1 or not plans:
        return ""
    worst = tools_point.costliest(plans, at)
    terms = " + ".join(term.said(at) for term in tools_point.cores_parts(worst))
    how = how or f"[local] workers {at}"
    return (f"cores: {tools_point.demand(worst, at)} of {paths.usable_cores()} usable ({how}), the costliest point's "
            f"busiest group, ⌈at once × instances × cores × weight⌉ a table: {terms}")


def threads_note(configuration) -> str:
    """G2: `threads = 0` is the machine's count, in each identity, though this process may use fewer."""
    usable, machine = paths.usable_cores(), os.cpu_count() or 1
    if not configuration.threads_auto or usable >= machine:
        return ""
    return f"threads = 0 is this machine's {machine} cores; this process may use {usable} (taskset)"


def crowded(configuration, plans, at: int = 1) -> str:
    """A warning when the points at once want more cores than this process may use."""
    if at <= 1 or not plans:
        return ""
    usable = paths.usable_cores()
    need = tools_point.demand(tools_point.costliest(plans, at), at)
    if need <= usable:
        return ""
    return (f"{at} workers need ~{need} cores, more than the {usable} usable here: lower threads, copies or "
            f"[local] workers, or accept the oversubscription")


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
              f"({fmt.spares(len(plan.shards) - plan.quorum)}, waiting)") if plan.quorum else ""         # V596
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
               every=None, workers: str = "", at: int = 1) -> None:
    units = tools.shards_of(plans)              # a shard counts its cores as a point does (design 22 item 6)
    print(f"run {config_imports.run_name(errand, configuration)} ({errand.path}) · configuration {configuration.key}: {len(plans)} point(s)"
          f"{shards_said(plans)}, {configuration.events} events, {configuration.threads} threads" + parallel_note(configuration, units, at))
    print(writes_line(len(tools.units_of(plans)), configuration, paths.keep()))
    if mark[0]:
        print(f"mark: {mark[0]} ({mark[1]})")
    if line := cores_line(configuration, units, at, workers):
        print(line)
    if workers and at <= 1:
        print(f"workers: {workers}")
    if said := crowded(configuration, units, at):
        print(f"note: {said}")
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
        from plots import plot_figures
        count, more = totality_pages(errand, configuration, [p.point for p in plans])
        print(f"plot: {count} page(s) per object in totality{more}, "
              f"{', '.join(plot_figures.formats_of(errand.plot))} → {plans[0].folders.plots}")


def graph_lines(tasks) -> list[str]:
    """--plan's account of the task graph (design 36): each kind of task a launch would make, how many, and the kinds it
    waits for, as `graph.build` has them."""
    if not tasks:
        return ["tasks: none, all is complete"]
    kind = {t.name: "shards" if t.shard else {"combine": "merge"}.get(t.stage, t.stage) if t.point else t.stage for t in tasks}
    said = {"quorum": "enough {}", "ended": "{}, however they end"}
    count: dict[str, int] = {}
    after: dict[str, dict[str, None]] = {}
    for t in tasks:
        count[kind[t.name]] = count.get(kind[t.name], 0) + 1
        for need in t.needs:
            if need in kind:
                after.setdefault(kind[t.name], {})[said.get(t.rules.get(need, ""), "{}").format(kind[need])] = None
    spares = sum(bool(getattr(t, "spare", 0)) for t in tasks)
    return [f"tasks: {len(tasks)}"] + [
        f"  {name:8s} {n:>6,}" + (f" ({spares} spare)" if name == "shards" and spares else "")
        + (f"   after {', '.join(after[name])}" if name in after else "") for name, n in count.items()]


def print_why(errand, configuration, plans, post_plan=None, pre_plan=None, combined=()) -> None:
    """--why (V57): each point and stage that would run, and what changed since it last completed (today's, round 64
    P10a)."""
    from core.tools import serials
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
