"""The pre and post stages: tools run once, before every point or after them (rank 4).

doc:run-flow, doc:sweeps (V15). `[cfgs.<name>].post` has the form of
`tools`. It is planned as one more point, named "post", in the configuration's directory:

* it takes no quantities;
* an `input` naming a product of the points (`input = "jets.yoda"`) reads that product of every
  point, spliced into argv by `{inputs}`;
* `{points}` is the points manifest, points.json: every point's values, tags and product paths. A path is relative
  to the Run's folder in its tree (format 3): `products` and `results` to `roots.results`, `output` to
  `roots.records`, which a post tool joins them to (an absolute path, format 2, is as it is);
* its identity hashes its own tools and every point's identity, so it reruns when any point changes,
  and is skipped otherwise, like a point.

It runs only when every point of the configuration is complete: a merge or a fit over a subset
would look like the whole.

`combine = ["replica"]` (V35) plans one more stage per group of points that differ only in the
combined quantities: rivet-merge -e of the group's YODA product into <cfg>/<group>/, a file of the
same name. Each runs once its own points are complete, and the plot stage draws the groups.
"""

from __future__ import annotations

from dataclasses import replace

from . import execute, identity, progress, record, schema, tools, tools_argv, tools_cards, tools_folders, tools_point
from .config_model import Tool
from .errors import HeimdallError
from .sweep import Point, tag_of

NAME = "post"
PRE = "pre"
COMBINED = "combined"            # the group's name when every swept quantity is combined
MERGE_TAG = "combine"


def _plan_stage(errand, configuration, master: dict, point: Point, groups: list, products: dict, manifest,
                upstream: list | None = None) -> tools_point.PointPlan:
    """One stage, planned as a point is (V63): its tool groups, no quantities, `{points}` the manifest, an
    `input` naming a product of the points reads `products`; its identity holds `upstream` (the
    identities it follows), and its seed follows from its identity."""
    stage = replace(configuration, chain=groups, fixed={}, prelim={}, pre=[], post=[], combine=[])
    plan = tools.plan_point(errand, stage, point, master, post={"manifest": manifest, "products": products})
    if upstream is not None:
        plan.upstream = upstream
    plan.identity = identity.identity(plan)
    tools_argv.finalise(plan, identity.seed_of(plan.identity, plan.threads, plan.seed_range))
    return plan


def _run_stage(stage: tools_point.PointPlan, waits_on: list, errand, configuration, *, bus=None, stopper, logs: bool = False,
               rerun: bool, say, missing: str):
    """One stage, once every plan it waits on is complete (V63): its result, or None when it did not run
    (incomplete upstream: `missing`, formatted with the count and the names, is said; or complete)."""
    incomplete = [p.point.name for p in waits_on if not record.is_complete(p)]
    if incomplete:
        say(missing.format(count=len(incomplete), names=", ".join(incomplete[:4]) + (", …" if len(incomplete) > 4 else "")))
        return None
    if not record.stale(stage, rerun):
        if bus is not None:
            bus.emit(stage.point.name, "", {"k": "point", "state": "skipped", "index": stage.point.index,
                                            **({"stage": stage.point.stage} if stage.point.stage else {})})
        return None
    tags = {step.tag for group in stage.groups for step in group}
    if bus is None or not tags:
        return execute.run_point(stage, errand, configuration, bus=bus, stopper=stopper, logs=logs, rerun=rerun)
    report = progress.Reporter(bus=bus, stage=stage.point.stage or stage.point.name,
                               of=str(tools_point.run_dir(errand, configuration)))
    report.step("tools", len(tags), "tool")
    result = execute.run_point(stage, errand, configuration, bus=_Counting(bus, tags, report), stopper=stopper, logs=logs,
                               rerun=rerun)
    report.end("tools")
    report.close("ok" if result.ok else "FAILED")
    return result


class _Counting:
    """A stage's bus, as the bus it wraps, that counts the stage's tools as each exits: the count is emitted after the
    exit, not from a subscriber (a bus holds its lock while its subscribers hear an event)."""

    def __init__(self, bus, tags: set[str], report: progress.Reporter):
        self.bus, self.tags, self.report, self.exited = bus, tags, report, set()

    def emit(self, point: str, tool: str, message: dict) -> dict:
        event = self.bus.emit(point, tool, message)
        if message.get("k") == "exit" and tool in self.tags and tool not in self.exited:
            self.exited.add(tool)
            self.report.count("tools", len(self.exited))
        return event

    def say(self, text: str) -> None:
        self.bus.say(text)

    def subscribe(self, subscriber) -> None:
        self.bus.subscribe(subscriber)

    def unsubscribe(self, subscriber) -> None:
        self.bus.unsubscribe(subscriber)


def _reserved(errand, configuration, names, name: str, stage: str) -> None:
    if name in names:
        raise HeimdallError(f"a point is named '{name}', which is where the {stage} stage lives",
                       where=f"{errand.path}: {schema.key_path('cfgs', configuration.key)}", hint="give that value another tag")


def plan_pre(errand, configuration, master: dict, points: list) -> tools_point.PointPlan | None:
    """The pre stage: once, before every point, in <cfg>/pre/. No quantities; `{points}` is the
    manifest. Its products are inputs every point may name, and its identity is in theirs."""
    if not configuration.pre:
        return None
    _reserved(errand, configuration, {p.name for p in points}, PRE, "pre")
    manifest = tools_point.run_folders(errand, configuration).manifest
    return _plan_stage(errand, configuration, master, Point(index=-1, name=PRE, stage=PRE), configuration.pre, {}, manifest)


def run_pre(pre: tools_point.PointPlan | None, errand, configuration, *, bus=None, stopper, logs: bool = False, rerun: bool) -> bool:
    """True unless the pre stage ran and failed (the points then do not run)."""
    if pre is None:
        return True
    result = _run_stage(pre, [], errand, configuration, bus=bus, stopper=stopper, logs=logs,
                        rerun=rerun, say=print, missing="")
    return result is None or result.ok


def _no_merger(errand, configuration) -> None:
    """One merge a job (the developer's choice, 2026-12-13): a merger in post would merge every point, which combine
    does in the record and a set's merge at drawing; refused, naming both."""
    for tag in (t for group in configuration.post for t in group if not t.startswith("@") and t in errand.tools):
        folder = tools_folders.folder_of(errand.tools[tag])
        if folder.get("tool", "category") == tools_folders.MERGER:
            raise HeimdallError(f"[tools.{tag}] is {errand.tools[tag].uses}, a merger, in post: the points are merged by "
                                "combine, or at drawing by a set", where=f"{errand.path}: {schema.key_path('cfgs', configuration.key, 'post')}",
                                hint='combine = ["<quantity>"] merges its points in the record (rivet-merge -e); '
                                     '[plot.sets.<s>] merge = { <quantity> = "all", how = "combine" } at drawing')


def plan(errand, configuration, master: dict, plans: list) -> tools_point.PointPlan | None:
    if not configuration.post:
        return None
    _no_merger(errand, configuration)
    _reserved(errand, configuration, {p.point.name for p in plans}, NAME, "post")
    products: dict[str, list] = {}                  # name → [(point, path)], in point order
    for p in plans:
        for interface in p.interfaces.values():
            if interface.kind == "product" and not interface.copy:
                products.setdefault(interface.name, []).append((p.point.name, interface.path))
    return _plan_stage(errand, configuration, master, Point(index=0, name=NAME, stage=NAME), configuration.post, products,
                       record.manifest_file(plans), upstream=[p.identity for p in plans])


def run(post: tools_point.PointPlan | None, every: list, errand, configuration, *, bus=None, stopper, logs: bool = False,
        rerun: bool, say) -> bool:
    """True unless the post stage ran and failed. It runs only when every point is complete."""
    if post is None:
        return True
    result = _run_stage(post, every, errand, configuration, bus=bus, stopper=stopper, logs=logs,
                        rerun=rerun, say=say, missing="post: not run, {count} point(s) incomplete ({names})")
    return result is None or result.ok


# ── combine: the points that differ only in the combined quantities, merged (V35) ──────────────

def _yoda_product(plan) -> tuple[str, object] | None:
    suffixes = tools_cards.combiner()[1]
    for interface in plan.interfaces.values():
        if interface.kind == "product" and not interface.copy and interface.path.suffix in suffixes:
            return interface.name, interface.path
    return None


def plan_combined(errand, configuration, master: dict, plans: list) -> list[tools_point.PointPlan]:
    """One stage per group, planned like post in <cfg>/<group>/: the merge folder (rivet-merge -e) of
    the group's YODA product into a file of the same name. The group is named by its other swept
    quantities' tags, "combined" when there are none, and its point carries their choice, so the
    plot stage draws the groups as it would draw points."""
    if not configuration.combine:
        return []
    where = f"{errand.path}: {schema.key_path('cfgs', configuration.key, 'combine')}"
    if MERGE_TAG in errand.tools:
        raise HeimdallError(f"[tools.{MERGE_TAG}] is the name combine uses for its merges", where=where,
                       hint="rename that table")
    combined = set(configuration.combine)
    kept = [name for entry in configuration.vary for name in (entry if isinstance(entry, list) else [entry])
            if name not in combined]
    groups: dict[tuple, list] = {}
    for p in plans:
        groups.setdefault(tuple(p.point.choice.get(name, -1) for name in kept), []).append(p)   # a listed row may leave one out
    taken = {p.point.name for p in plans} | {NAME, PRE}
    manifest = record.manifest_file(plans)
    out = []
    for number, (key, members) in enumerate(groups.items(), start=1):
        choice = {q: i for q, i in zip(kept, key) if i != -1}
        name = "_".join(tag_of(errand.quantities[q], choice[q]) for q in kept if q in choice and not errand.quantities[q].silent) or COMBINED
        if name in taken:
            raise HeimdallError(f"the combined group '{name}' would share a directory with a point or stage", where=where,
                           hint="give the swept quantities distinct tags (see C11)")
        found = [_yoda_product(m) for m in members]
        if not all(found):
            raise HeimdallError("combine merges the points' YODA product, and these points have none", where=where)
        product = found[0][0]
        source = f"{product} of the combined points"           # not the product's own name: the output is
        stage_run = replace(errand, tools={**errand.tools, MERGE_TAG: Tool(tag=MERGE_TAG, uses=tools_cards.combiner()[0], input=[source],
                                                                      output=[product])})
        plan = _plan_stage(stage_run, configuration, master, Point(index=number, name=name, stage=COMBINED), [[MERGE_TAG]],
                           {source: [(m.point.name, f[1]) for m, f in zip(members, found)]}, manifest,
                           upstream=[m.identity for m in members])
        plan.point = replace(plan.point, choice=choice)
        out.append(plan)
    return out


def run_combined(groups: list, every: list, errand, configuration, *, bus=None, stopper, logs: bool = False, rerun: bool,
                 say) -> int:
    """Each group once its own points are complete; the number that failed. A pause begins no more of them."""
    failed = 0
    for group in groups:
        if stopper.pausing:
            break
        members = [p for p in every if p.identity in set(group.upstream)]
        result = _run_stage(group, members, errand, configuration, bus=bus, stopper=stopper, logs=logs,
                            rerun=rerun, say=say, missing=f"combine: {group.point.name} not merged, {{count}} of its points incomplete")
        if result is None:
            continue
        if result.stopped or stopper.requested:
            return failed + 1
        failed += not result.ok
    return failed
