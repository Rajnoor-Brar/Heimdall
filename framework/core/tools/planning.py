"""A run's points planned (rank 3, round 61): what `heimdall run --plan` plans, for the task graph and the initiator.

Today's `session_plan.build_plans`, `post.plan_pre`, `post.plan` and their `_plan_stage`, written here because the new
tree has no rank-5 planner to import them from (design 31 · 05: they are read for their rules, never imported).
The plot checks (`plot_checks.validate`, `check_texts`, `check_plot_from`, `check_figures`) are `plots/`', a rank above:
the caller hands them in as `checks` (`run` does, round 64 P10s), called where today's calls them. One part of
`build_plans` is not here, on purpose:

* `parallelism = "auto"` (`execute.auto_parallelism`) and a Slurm worker's allocation: how many points run at once is
  the staff's to decide (rounds 62-63), and it is in no identity.

What is planned is held against today's code by tests/golden/test_plans.py, configuration by configuration.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from core.errand import config as configmod
from core.errand import schema, sweep
from core.errand.config_model import Errand, Configuration
from core.errand.quantities import load_master
from core.errand.sweep import Point
from core.primitives.errors import HeimdallError, did_you_mean
from . import identity, library, old_runs, record, record_snapshot, serials, tools, tools_argv, tools_check, tools_point

#: The stages a run may run, in order (today's stages.STAGES), and those it runs when none is named.
STAGES = ("pre", "points", "combine", "post", "stats", "plot", "report")
DEFAULT = frozenset(STAGES) - {"report"}
#: The pre and post stages' points (today's post.PRE, post.NAME).
PRE, POST = "pre", "post"
CHANGED = "inputs changed since configuration: heimdall run {config} configures it again"


@dataclass
class Planned:
    """One run, planned: what `heimdall run CONFIG CONFIGURATION` executes (today's session_plan.Planned)."""
    errand: Errand
    configuration: Configuration
    every: list                                    # every point's plan
    plans: list                                    # the points to run (--points)
    post: object                                   # the post stage's plan, or None
    pre: object                                    # the pre stage's plan, or None
    combined: list                                 # the combined groups (V35)
    written: bool = False


def build_plans(request, key: str | None, ask: bool = False, checks=None, split: int | None = None) -> Planned:
    """A configuration's points, planned and identified, as today's `session_plan.build_plans` (but the automatic
    parallelism: the module's docstring). `checks`: the plot checks, `before(errand)` ahead of any planning (V54) and
    `after(errand, configuration, plans)` once the points are planned (V66, V69, round 49); left out, none. `split`: of a split's shards, plan the first so
    many (`heimdall check`: they differ in their seed and share of the events alone); left out, all."""
    errand, configuration = configmod.for_configuration(configmod.load(request.config, sets=request.overrides), key)
    if checks is not None:
        checks.before(errand)                      # a [plot] typo costs no planning
    master = load_master(errand.assignment, errand.master_toml, errand.folder)
    points = sweep.points(errand, configuration)
    merged = tools.units(errand, configuration, points) if tools.sharded(configuration) else None
    if merged and split:
        merged = [tools.shortened(unit, split) for unit in merged]
    chosen = {p.index for p in sweep.select_points(errand, configuration, [u.point for u in merged] if merged else points,
                                                   request.points)}
    into = request.into
    if into is not None and into.name.split("_", 1)[0].isdigit():
        configuration.serial = int(into.name.split("_", 1)[0])
        configuration.serial_note = f"folder {configuration.serial:02d}: as configured"
    elif configuration.serial_auto:
        serials.choose(errand, configuration)
    if into is None:
        serials.approve(request, errand, configuration, ask=ask)
    pre_plan, plans = _planned_points(errand, configuration, master, points, merged)
    if into is None and configuration.serial_auto and (changed := serials.changed_line(configuration, plans)):
        configuration.serial_lines.append(changed)
    serials.check_names(errand, plans)
    again = request.rerun and "points" in stages_of(request, configuration)
    seeded = tools.shards_of(plans)
    record.assign_seeds(seeded, frozenset(p.point.name for p in seeded if again and p.point.index in chosen
                                          and record.stale(p, request.rerun)),
                        given=record_snapshot.given_seeds(into / "configs") if into is not None else {})
    covering = {id(p) for p in tools_check.covering_points(seeded)} if plans and into is None else set()
    for plan in [*seeded, *(p for p in plans if p.shards)]:
        if plan.shards:
            plan.seed = identity.seed_of(plan.identity, plan.threads, plan.seed_range)
        tools_argv.finalise(plan, plan.seed)
        if into is not None:
            given = record_snapshot.given_of(plan)
            plan.card_checked = bool(given.get("card_checked"))
            if given and given.get("identity") != plan.identity:
                plan.changed = CHANGED.format(config=request.configured_config or request.config)
        elif id(plan) in covering:
            tools_check.check_cards(plan)
        else:
            plan.card_checked = False
    if checks is not None:
        checks.after(errand, configuration, plans)   # a placeholder, plot_from or band typo costs no point run
    present = _present(request, errand, configuration, plans)
    return Planned(errand, configuration, plans, [p for p in present if p.point.index in chosen],
                   plan_post(errand, configuration, master, present), pre_plan, [])


def _present(request, errand, configuration, plans: list) -> list:
    """The points a run takes: all of them; under `library = "existing_only"`, those the library holds."""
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
    """The pre stage and every point (or merged point, its shards each planned as a point), with their identities."""
    pre_plan = plan_pre(errand, configuration, master, points)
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
    plan.identity = identity.identity(plan)
    if (configuration.library and not library.own_folder(plan)) or library.linked(plan):
        plan.library = library.key(plan)


# ── the pre and post stages (today's post.plan_pre, post.plan) ─────────────────────────────────────────────

def _plan_stage(errand, configuration, master: dict, point: Point, groups: list, products: dict, manifest,
                upstream: list | None = None) -> tools_point.PointPlan:
    stage = replace(configuration, chain=groups, fixed={}, prelim={}, pre=[], post=[], combine=[])
    plan = tools.plan_point(errand, stage, point, master, post={"manifest": manifest, "products": products})
    if upstream is not None:
        plan.upstream = upstream
    plan.identity = identity.identity(plan)
    tools_argv.finalise(plan, identity.seed_of(plan.identity, plan.threads, plan.seed_range))
    return plan


def _reserved(errand, configuration, names, name: str, stage: str) -> None:
    if name in names:
        raise HeimdallError(f"a point is named '{name}', which is where the {stage} stage lives",
                            where=f"{errand.path}: {schema.key_path('cfgs', configuration.key)}",
                            hint="give that value another tag")


def plan_pre(errand, configuration, master: dict, points: list) -> tools_point.PointPlan | None:
    """The pre stage: once, before every point, in <cfg>/pre/; its identity is in theirs."""
    if not configuration.pre:
        return None
    _reserved(errand, configuration, {p.name for p in points}, PRE, "pre")
    manifest = tools_point.run_folders(errand, configuration).manifest
    return _plan_stage(errand, configuration, master, Point(index=-1, name=PRE, stage=PRE), configuration.pre, {}, manifest)


def plan_post(errand, configuration, master: dict, plans: list) -> tools_point.PointPlan | None:
    """The post stage: once every point is complete, reading their products; its identity holds theirs."""
    if not configuration.post:
        return None
    _reserved(errand, configuration, {p.point.name for p in plans}, POST, "post")
    products: dict[str, list] = {}
    for p in plans:
        for interface in p.interfaces.values():
            if interface.kind == "product" and not interface.copy:
                products.setdefault(interface.name, []).append((p.point.name, interface.path))
    return _plan_stage(errand, configuration, master, Point(index=0, name=POST, stage=POST), configuration.post, products,
                       record.manifest_file(plans), upstream=[p.identity for p in plans])


def given_stages(planned: Planned) -> list:
    """The stages a Run's configs/ records beside its points (today's configure.given_stages): (folder, plan) of pre,
    post and each combined group."""
    return [*((("pre", planned.pre),) if planned.pre is not None else ()),
            *((("post", planned.post),) if planned.post is not None else ()),
            *((group.point.name, group) for group in planned.combined)]


# ── the stages a request runs (today's session_plan.stages_of, stage_list) ─────────────────────────────────

def stages_of(request, configuration=None) -> frozenset[str]:
    """`--stages`'s list, else the configuration's `stages` (all but the report when none is given)."""
    if request.stages is None:
        return frozenset(configuration.stages) if configuration is not None else DEFAULT
    return stage_list(request.stages)


def stage_list(given: str) -> frozenset[str]:
    """The stages a list names; `plots`, as `heimdall draw` says it, is the stage `plot`."""
    named = ["plot" if s.strip() == "plots" else s.strip() for s in given.split(",") if s.strip()]
    for stage in named:
        if stage not in STAGES:
            raise HeimdallError(f"--stages: '{stage}' is not a stage", hint=did_you_mean(stage, STAGES) or ", ".join(STAGES))
    if not named:
        raise HeimdallError("--stages names no stage", hint=", ".join(STAGES))
    return frozenset(named)



# ── what refuses a launch before anything is written (today's session_plan.refusals, round 65 P10d5) ─────────

def overwrites(planned: Planned, stages=None) -> list:
    """What running would replace that was made from other inputs, under a serial the file sets (doc:errand-file):
    the pre stage and the chosen points, as the stages run them."""
    if planned.configuration.serial_auto:
        return []
    stages = STAGES if stages is None else stages
    return record.overwritten([s for s in ([planned.pre] if "pre" in stages and planned.pre is not None else [])
                               + (planned.plans if "points" in stages else [])])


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


def refusals(request, planned: Planned) -> None:
    """What refuses a launch of `planned` before anything is written: a sweep of runs (`run` makes a chain of it, one launch a configuration); the one
    stage --stages names (pre or post) when the configuration has not that stage, a pre stage its points need, a set
    serial's promise (refuse_overwrites).
    Today's `session_plan.refusals` but its --restat, --redraw and --here beside a live submission."""
    errand, configuration, post_plan, pre_plan = planned.errand, planned.configuration, planned.post, planned.pre
    old_runs.refuse(tools_point.run_folders(errand, configuration).record)      # a set serial may name one
    keys = errand.runs(request.configuration)
    if len(keys) > 1:                                        # today's sweep of runs (V38): never one of them quietly
        raise HeimdallError(f"[errand] runs {len(keys)} configurations in turn: {', '.join(keys)}",
                            where=f"{errand.path}: [errand].sweep_runs",
                            hint=f"name one, e.g. heimdall run {request.config} {keys[0]}: a Run is one configuration")
    stages = stages_of(request, configuration)
    if configuration.library == "fill_only":
        stages = stages & {"pre", "points"}
    elif configuration.library == "existing_only":           # nothing generated: no pre stage
        stages = stages - {"pre"}
    if stages == {"post"} and post_plan is None:
        raise HeimdallError(f"configuration '{configuration.key}' has no post tools",
                            where=f"{errand.path}: {schema.key_path('cfgs', configuration.key, 'chain')}",
                            hint='the chain\'s last entry: { after = ["merge"] }')
    if stages == {"pre"} and pre_plan is None:
        raise HeimdallError(f"configuration '{configuration.key}' has no pre tools",
                            where=f"{errand.path}: {schema.key_path('cfgs', configuration.key, 'chain')}",
                            hint='the chain\'s first entry: { before = ["fetch"] }')
    if "points" in stages and "pre" not in stages and pre_plan is not None and not record.is_complete(pre_plan):
        raise HeimdallError(f"configuration '{configuration.key}': the pre stage is not complete, and the points need it",
                            hint="run --stages pre first, or leave --stages out")
    refuse_overwrites(planned, request, stages)
