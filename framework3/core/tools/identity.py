"""One job: what a point's identity and its seeds hash (rank 2). Frozen: a change reruns every point it touches, and is
the developer's to order (docs/rules/invariants.md). doc:identity.

The identity of a point hashes everything that decides its result: each tool's binary, cards (before seeds), argv,
extracted config, analyses and files, plus threads and events. It is computed before the seeds are written into the
cards, and the seeds are then derived from it (`seed_basis`, `seed_of`); `record.assign_seeds` deals them across a plan.
"""

from __future__ import annotations

import hashlib
import json

from core.primitives.errors import HeimdallError
from .tools_point import DEFAULT_SEED_RANGE, PointPlan


def identity(plan: PointPlan) -> str:
    text = json.dumps(identity_parts(plan), sort_keys=True, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def identity_parts(plan: PointPlan) -> dict:
    """What the identity hashes, as a table: written beside .complete as identity.json (V57), so a later
    plan can say what changed (`--why`)."""
    parts = {
        "threads": plan.threads,
        "events": plan.events,
        "tools": [plan.rendered[tag].identity_parts for tag in sorted(plan.rendered)],
        "groups": [[s.tag for s in group] for group in plan.groups],
        "prelim": {k: v for k, v in plan.prelim.items() if v},   # an empty list is none (v3 infers, V130)
        "seeds": seed_rule(plan),        # the seed rule: changing it must rerun what it decided
    }
    if plan.upstream:                    # post: it changes when any point does
        parts["upstream"] = plan.upstream
    if plan.products:                    # generate_cards' products: what the context file gives (doc:connections)
        parts["products"] = plan.products
    if plan.shards:                      # a merged point (design 22, gate item 1): its shards in order and its merge tree
        parts["shards"] = [s.identity for s in plan.shards]
        parts["tree"] = [{k: v for k, v in level.items()} for level in plan.tree]
        if plan.quorum:                  # spares (V596): how many beside the merged; which merged is recorded, not hashed
            parts["spares"] = len(plan.shards) - plan.quorum
    return parts


def seed_rule(plan: PointPlan):
    """What the identity says about the seeds: "generator" (the default: the seeds follow from the
    rest, so this is what every identity said before V39), ["manual", seed] or "random"."""
    if plan.seed_type == "manual":
        return ["manual", manual_seed_of(plan)]
    return "random" if plan.seed_type == "random" else "generator"


def manual_seed_of(plan: PointPlan) -> int:
    """A "manual" seed: the value of the quantity targeting <tool>/seed, else the integer `seed` (the plan's manual_seed)."""
    values = list(dict.fromkeys(v for step in plan.rendered.values() for v in step.identity_parts.get("replica", [])))
    where = f"point {plan.point.name}"
    if len(values) > 1:
        raise HeimdallError(f"two seed quantities give this point the seeds {values}", where=where,
                       hint="a point has one seed: target <tool>/seed from one quantity")
    seed = values[0] if values else plan.manual_seed
    if seed is None:
        raise HeimdallError('seed is "manual" but this point has no seed', where=where,
                       hint='give [errand] or [cfgs.<name>] an integer seed, or vary a quantity with to = { "<tool>/seed" = true }')
    lo, hi = plan.seed_range
    if isinstance(seed, bool) or not isinstance(seed, int) or not lo <= seed <= hi - plan.threads:
        raise HeimdallError(f"the seed {seed!r} is not an integer from {lo:,} to {hi - plan.threads:,}", where=where,
                       hint=f"with threads = {plan.threads} the point uses seed … seed + {plan.threads - 1}; the range is "
                            "its generators' [card] seed_range")
    return seed


def seed_of(identity_hex: str, threads: int, seed_range: tuple[int, int] = DEFAULT_SEED_RANGE) -> int:
    lo, hi = seed_range
    return lo + int(identity_hex[:12], 16) % (hi - lo + 1 - threads)


def seed_basis(plan: PointPlan, replica: bool = True) -> str:
    """What the seeds follow: the identity of the event generators (`produces_events`), without their
    argv (which names this point's FIFOs), whether they run or are only exported to
    an integrated program. A detector simulation downstream does not move the generator's seeds.
    Without `replica`, the generator setup alone (what a manual seed is checked against)."""
    seeded = []
    for _, step in sorted(plan.rendered.items()):
        if not step.folder.get("tool", "produces_events"):      # the generators, not Delphes
            continue
        parts = {k: v for k, v in step.identity_parts.items() if k != "argv" and (replica or k != "replica")}
        seeded.append(parts)
    if not seeded:
        return plan.identity
    text = json.dumps({"threads": plan.threads, "events": plan.events, "generators": seeded}, sort_keys=True, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
