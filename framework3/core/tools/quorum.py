"""A point with spare shards (V596, round 54): which of its shards it merges, the merges for them, and when a shard is
no longer wanted (rank 3).

A plain split with `spares = K` plans N + K shards and a quorum of N (tools.units, tools.plan_unit). The point merges once
N are complete, the first N complete in shard order (`chosen`): its merges are rebuilt to read only theirs (`merged_for`),
its identity the plan's (every shard, and K), so `stale` compares like with like. A shard still running once its point
is merged is a spare: run_points stops it at once in its own process, and a worker in another (on Slurm) sees the point's
marker (`unwanted`, read at most every SPARE_POLL seconds). A point without spares has a quorum of every shard, and each
function here gives what it gave before."""

from __future__ import annotations

import copy
import time
from dataclasses import replace

from core.tools.record import complete_marker, is_complete, stale

#: How often a running shard's worker reads whether its point was merged without it (another process merged it).
SPARE_POLL = 30.0
#: A spare's attempt: its message (its cause is "spare").
SPARE = "a spare: its point merged without it"


def tag_of(shard) -> str:
    """A shard's tag: the last part of its name, `shard3`."""
    return shard.point.name.rsplit("/", 1)[1]


def quorum_of(point) -> int:
    """How many of its shards a merged point merges: its quorum with spares, else every one."""
    return point.quorum or len(point.shards)


def complete_shards(point) -> list:
    """A merged point's complete shards, in shard order."""
    return [s for s in point.shards if is_complete(s)]


def ready(point) -> bool:
    """Whether a merged point has the shards it merges complete."""
    return len(complete_shards(point)) >= quorum_of(point)


def possible(point, failed: int) -> bool:
    """Whether a merged point can still be merged with `failed` of its shards failed in this run (the rest may complete)."""
    return len(point.shards) - failed >= quorum_of(point)


def settled(point, rerun: bool) -> bool | None:
    """How run_points takes a point with spares: None, its shards run as a point's do; else none of them runs, and True:
    the point is left to merge (its quorum is complete), False: it is complete (merged without its spares)."""
    if not point.quorum or (stale(point, rerun) and (rerun or not ready(point))):
        return None
    return stale(point, rerun)


def survives(point, lost) -> bool:
    """A shard of `point` failed: whether its point can still be merged. A point without spares cannot; one with counts
    the failure in `lost` (its name → its shards failed in this run) against its spares."""
    if point is None or not point.quorum:
        return False
    lost[point.point.name] += 1
    return possible(point, lost[point.point.name])


def spare_out(name: str, running: list) -> None:
    """Point `name` merged: each of its shards still running, among `running`'s (unit, point, its stop), stops as a spare."""
    for _, point, stop in running:
        if point is not None and point.point.name == name:
            stop.spare = True


def chosen(point):
    """The plan that merges a point: with spares, its first quorum's count of complete shards (merged_for); else itself."""
    if not point.quorum:
        return point
    return merged_for(point, complete_shards(point)[:point.quorum])


def merged_for(point, used: list):
    """A merged point's plan whose merges read only the `used` shards' products, in shard order. The copy keeps the
    plan's identity, tree and shards; `used` names the shards merged. Neither the plan nor its steps are changed."""
    names = {tag_of(s) for s in used}
    merging = {m["tag"] for level in point.tree for m in level["merges"]}
    plan = copy.copy(point)
    rendered = dict(point.rendered)
    interfaces = dict(point.interfaces)
    for tag in merging:
        step = copy.copy(point.rendered[tag])
        dropped: set[str] = set()
        inputs = []
        for interface in step.inputs:
            if interface.kind == "points" and interface.names:
                pairs = [(n, p) for n, p in zip(interface.names, interface.paths) if n in names]
                dropped |= {a for n, p in zip(interface.names, interface.paths) if n not in names for a in (str(p), f"{n}={p}")}
                interface = interfaces[interface.name] = replace(interface, path=pairs[0][1] if pairs else interface.path,
                                                                 paths=[p for _, p in pairs], names=[n for n, _ in pairs])
            inputs.append(interface)
        step.inputs = inputs
        step.argv = [a for a in step.argv if a not in dropped]
        rendered[tag] = step
    plan.rendered, plan.interfaces = rendered, interfaces
    plan.groups = [[rendered[s.tag] for s in group] for group in point.groups]
    plan.used = [tag_of(s) for s in point.shards if tag_of(s) in names]
    return plan


def unwanted(point, rerun: bool):
    """For a shard of `point`, a question its point's stop asks while it runs: has the point been merged without it?
    True once the point's marker is there (under --rerun, one written after this shard began), read at most every
    SPARE_POLL seconds. None for a point without spares."""
    if not point.quorum:
        return None
    began, last, said = time.time(), [0.0], [False]

    def ask() -> bool:
        if said[0]:
            return True
        clock = time.monotonic()
        if clock - last[0] < SPARE_POLL:
            return False
        last[0] = clock
        if is_complete(point):
            said[0] = not rerun or complete_marker(point).stat().st_mtime >= began
        return said[0]
    return ask
