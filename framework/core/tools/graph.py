"""The task graph (rank 3, design 31 · 01 step 3, 02 § work.db): one configuration's plans as tasks, their
dependencies and their specs, with no I/O.

Read for its rules, never imported: today's `session_plan` (what runs), `stages` (the stages in order), `post` (the
pre and post stages), `quorum` (a point with spares), `configure` and `request`. One task a unit:

- a plain point: `<point>`, stage `points`;
- a merged point's shard: `<point>/shards/<tag>`, stage `points`, and its merges and what runs once: `<point>/merge`,
  stage `combine`, priority 1 (so a point closes early: G19), needing every shard task. With spares the overseer
  readies the merge at its quorum (02 § Recovery 4) and spares the rest; the graph records the quorum on the point
  and marks the shards past it (`spare`);
- a prepare entry not filled yet: `<point>/prepare/<tool>`, stage `prepare`, needed by every unit that reads the entry,
  of whichever point, and named for the first of them. A point with `[errand] commands` prepares inside itself: they
  run in its folder first, and may write what the prepare reads;
- the run-level stages: `pre` and `post` (chain tasks of their tools), then `stats`, `plot` and `report`, internal
  tasks (a `heimdall stage` subprocess, R6). Each needs every task of the stages before it, but a sharded point's
  shards: its merge stands for them, and the overseer keeps the later stages until no shard runs. A Run of points and post
  with none of them (and not `library = "fill_only"`) has `document`, stage `plot`: its plot document written and how
  to draw it said, nothing drawn (today's `stages.say_not_drawn`; docs/stable/guide/plots.md).

Merges are enqueued when the points stage runs, as today's points stage runs them (units_of: shards, then the point).
`pack` and `sync` are round 62's (they need a launch's packaging level).

What is complete is not enqueued: `done(plan)` says so, the initiator passing today's skip (`record.stale`, a point
with spares as `quorum.settled` reads it). Left out, nothing is complete, and the graph reads no file.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from core.primitives import paths
from core.primitives.spec import Prepare, Step, TaskSpec, Weights
from . import tools_point

#: The stages in order (today's stages.STAGES) and those a task runs as `heimdall stage` (02's CHECK on `kind`).
STAGES = ("pre", "prepare", "points", "combine", "post", "stats", "plot", "report", "pack", "sync")
INTERNAL = frozenset({"stats", "plot", "report", "pack", "sync"})
RUN_LEVEL = ("pre", "post", "stats", "plot", "report")
MERGE_PRIORITY = 1


@dataclass
class Task:
    """A row of 02's `tasks`, before it has a number: its columns, what it needs (by name) and its spec."""
    name: str
    stage: str
    kind: str
    place: str
    point: str | None
    shard: str | None
    cores: int
    events: int
    cost: float
    priority: int
    max_tries: int
    max_requeues: int
    spec: TaskSpec
    needs: list[str] = field(default_factory=list)
    rules: dict[str, str] = field(default_factory=dict)      # a need's rule where it is not `done` (02's deps.rule)
    spare: bool = False                            # a shard past its point's quorum: it waits (core.execution.quorum)


@dataclass
class PointRow:
    """A row of 02's `points`."""
    point: str
    identity: str
    events: int
    quorum: int
    shards: int
    library: str | None
    state: str                                     # open | complete | absent


@dataclass
class Graph:
    tasks: list[Task]
    points: list[PointRow]

    def by_name(self) -> dict[str, Task]:
        return {t.name: t for t in self.tasks}

    @property
    def deps(self) -> list[tuple[str, str]]:
        return [(t.name, n) for t in self.tasks for n in t.needs]


def build(planned, stages, *, aer: str, done: Callable | None = None, filled: Callable | None = None,
          overseer_cpus: int | None = None,
          max_tries: int = 1, max_requeues: int = 5, sync: bool = False) -> Graph:
    """The graph of `planned` (core.tools.planning.Planned) for `stages` (the request's). `aer`: the Run's
    `<A>/<E>/<R>`, for an internal task's argv. `overseer_cpus`: `[slurm.overseer] cpus` on a Slurm launch, None on a
    direct one (every run-level task in f00's slots). On Slurm a run-level task is placed on the overseer when its
    cores are at most `cpus − 1`, f00's slots, else on a stage foreman. `filled(folder)`: whether a prepare entry is
    there already; left out, none is."""
    done = done or (lambda plan: False)
    filled = filled or (lambda folder: False)
    conf = planned.configuration
    limits = dict(max_tries=max_tries, max_requeues=max_requeues)
    tasks: list[Task] = []
    rows: list[PointRow] = []
    before: list[str] = []                         # the tasks of the stages so far: what the next stage needs

    def run_level(stage: str, plan=None, *, name: str | None = None, more: tuple = ()) -> None:
        name = name or stage
        cores = tools_point.cores(plan) if plan is not None else 1
        fits = overseer_cpus is None or cores <= overseer_cpus - 1      # f00 has cpus − 1 slots
        if stage in INTERNAL:
            spec = TaskSpec(kind="internal", name=name, stage=stage, cores=cores,
                            argv=["heimdall", "stage", stage, aer, *more])
        else:
            spec = _chain_spec(plan, stage, stage, None, None, conf)
        task = Task(name, stage, "internal" if stage in INTERNAL else "chain", "overseer" if fits else "stage", None,
                    None, cores, plan.events if plan is not None else 0, _cost(plan, cores), 0, spec=spec,
                    needs=list(before), **limits)
        tasks.append(task)
        before.append(task.name)

    if "pre" in stages and planned.pre is not None and not done(planned.pre):
        run_level("pre", planned.pre)
    if "points" in stages:
        level: list[Task] = []
        units: list[tuple] = []                            # (plan, task) of each point and shard to run
        chosen = {id(p) for p in planned.plans}            # --points: the rest are rows, never tasks
        rows.extend(_row(plan, done) for plan in planned.every)
        for plan in planned.every:
            if id(plan) not in chosen or plan.absent or done(plan):
                continue
            if not plan.shards:
                level.append(_point_task(plan, "points", plan.point.name, None, before, limits, conf=conf))
                units.append((plan, level[-1]))
                continue
            left = [s for s in plan.shards if not done(s)]
            shards = [_point_task(s, "points", f"{plan.point.name}/shards/{_tag(s)}", _tag(s), before, limits,
                                  point=plan.point.name, conf=conf) for s in left]
            units += zip(left, shards)
            if plan.quorum:                        # those past what the quorum still needs wait as spares
                for spare in shards[max(plan.quorum - (len(plan.shards) - len(shards)), 0):]:
                    spare.spare = True
            merge = _point_task(plan, "combine", f"{plan.point.name}/merge", None, [s.name for s in shards], limits,
                                priority=MERGE_PRIORITY, conf=conf)
            merge.rules = {s.name: "quorum" for s in shards}
            if not shards:                         # the quorum complete: the merge alone, ready at once
                merge.needs = list(before)
            level += [*shards, merge]
        prepares = _prepares(units, before, limits, conf, filled)
        for task in level:                             # each before the unit that names it: the sweep's order
            tasks += [*prepares.get(task.name, ()), task]
        # a sharded point by its merge: of its shards a spare is never done, nor one that failed and was covered
        before = before + [t.name for t in level if t.shard is None]
    if "post" in stages and planned.post is not None and not done(planned.post):
        run_level("post", planned.post)
    for stage in ("stats", "plot", "report"):
        if stage in stages:
            run_level(stage)
    if {"points", "post"} <= set(stages) and not set(stages) & {"stats", "plot", "report"} \
            and getattr(conf, "library", False) != "fill_only":
        run_level("plot", name="document", more=("--document",))
    if sync:
        run_level("sync")
        tasks[-1].rules = {name: "ended" for name in tasks[-1].needs}      # a mirror of what there is
        tasks[-1].place = "stage"                  # sync always has its own Slurm job
    return Graph(tasks, rows)


def _prepares(units: list[tuple], before: list[str], limits: dict, conf, filled) -> dict[str, list[Task]]:
    """A task for each prepare entry the units read that is not filled, by the first unit that reads it; the units made to
    need them. It has that unit's cores and cost, as it runs in its place."""
    first: dict[str, list[Task]] = {}
    entries: dict[Path, Task] = {}
    empty: dict[Path, bool] = {}
    names: set[str] = set()
    for plan, unit in units:
        if plan.prelim.get("commands"):
            continue
        for step in _to_prepare(plan):
            folder = step.prepare_dir
            if folder not in empty:
                empty[folder] = not filled(folder)
            if not empty[folder]:
                continue
            if folder not in entries:
                name = f"{unit.point}/prepare/{step.tag}"
                if name in names:                      # a point's shards may differ in their cards
                    name += f"-{folder.name[:6]}"
                names.add(name)
                entries[folder] = Task(name, "prepare", "chain", "foremen", unit.point, None, unit.cores, 0, unit.cost,
                                       0, spec=_prepare_spec(plan, step, name, unit.point, conf), needs=list(before),
                                       **limits)
                first.setdefault(unit.name, []).append(entries[folder])
            unit.needs.append(entries[folder].name)
    return first


def _to_prepare(plan) -> list:
    return [s for s in plan.rendered.values() if s.prepare_needed and s.prepare_dir is not None]


def shard_names(plan) -> set[str]:
    """The names of the tasks that make a point: its shards', or its own when it has none."""
    return {f"{plan.point.name}/shards/{_tag(s)}" for s in plan.shards} or {plan.point.name}


def _tag(shard) -> str:
    return shard.point.name.rsplit("/", 1)[1]


def _row(plan, done) -> PointRow:
    shards = len(plan.shards) or 1
    state = "absent" if plan.absent else "complete" if done(plan) else "open"
    return PointRow(plan.point.name, plan.identity, plan.events, plan.quorum or shards, shards, plan.library or None,
                    state)


def _cost(plan, cores: int) -> float:
    """Expected relative cost: events × cores, by 1 where a task has no events (04: weighted by events)."""
    return float(max(plan.events if plan is not None else 0, 1) * max(cores, 1))


def _point_task(plan, stage: str, name: str, shard, needs, limits, *, point: str | None = None,
                priority: int = 0, conf) -> Task:
    cores = tools_point.cores(plan)
    point = point or plan.point.name
    events = 0 if stage == "combine" else plan.events
    return Task(name, stage, "chain", "foremen", point, shard, cores, events, _cost(plan if events else None, cores),
                priority, spec=_chain_spec(plan, stage, name, point, shard, conf), needs=list(needs), **limits)


def _relative(path: Path | None, root: Path) -> str:
    if path is None:
        return ""
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)


def _chain_spec(plan, stage: str, name: str, point, shard, conf) -> TaskSpec:
    """A chain task's spec: every group of `plan` as it runs, with its prelim, prepare steps and expected counts, and
    its progress weights from `conf`'s `[errand.task_weights]` and `[errand.chain_weights]` (design 31 · 04)."""
    chain = [[_step(s) for s in group] for group in plan.groups]
    steps = [s for group in plan.groups for s in group]
    return TaskSpec(
        kind="chain", name=name, stage=stage, point=point, shard=shard,
        out=_relative(plan.out, paths.records_root()), res=_relative(plan.res, paths.results_root()),
        cores=tools_point.cores(plan), threads=plan.threads, events=plan.events, chain=chain,
        prelim={k: [str(v) for v in (vs if isinstance(vs, list) else [vs])] for k, vs in plan.prelim.items()},
        prepare=[_prepare(s) for s in _to_prepare(plan)],
        weights=task_weights(conf.task_weights),
        group_weights=[group_weight(group[0], conf.chain_weights) for group in chain],
        counts={s.tag: plan.events for s in steps if s.count_check is not None},
        stall_after=max((s.stall_after for s in steps), default=300.0),
        timeout=max((s.timeout for s in steps), default=0.0),
        identity=plan.identity)


def _prepare(step) -> Prepare:
    return Prepare(tag=step.tag, dir=str(step.prepare_dir), argv=list(step.prepare_argv),
                   card=str(step.prepare_card) if step.prepare_card else None)


def _prepare_spec(plan, step, name: str, point: str, conf) -> TaskSpec:
    """A prepare task's spec: that one step of the unit `plan`, whose identity says which unit's cards it reads."""
    return TaskSpec(kind="chain", name=name, stage="prepare", point=point, cores=tools_point.cores(plan),
                    threads=plan.threads, prepare=[_prepare(step)], weights=task_weights(conf.task_weights),
                    stall_after=max(step.stall_after, 3600.0), timeout=step.timeout, identity=plan.identity)


def task_weights(weights: dict) -> Weights:
    """`[errand.task_weights]` as shares of their sum (04: prep, compute, wrap summing to 1)."""
    if not weights:
        return Weights()
    total = sum(weights.values())
    return Weights(**{k: v / total for k, v in weights.items()})


def group_weight(first: Step, chain_weights: dict) -> float:
    """A group's weight (04): its first listed tool's in `[errand.chain_weights]`; else 0 for a `flash_fast` tool, 1
    for any other."""
    return float(chain_weights.get(first.tag, 0.0 if first.flash_fast else 1.0))


def _step(step) -> Step:
    return Step(tag=step.tag, tool=step.folder.name, argv=[str(a) for a in step.argv],
                env={k: str(v) for k, v in step.env.items()}, cwd=str(step.cwd) if step.cwd else None,
                status=step.status, filters=list(step.filters),
                flash_fast=bool(step.folder.get("tool", "flash_fast") or False), display=step.tag,
                stall_after=step.stall_after, timeout=step.timeout)
