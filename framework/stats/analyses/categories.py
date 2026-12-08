"""`categories` (round 42 P5.2, S-15): each point's cost per category, and its share of the squared loss."""

from __future__ import annotations

from .. import metrics


def run(i):
    from . import Result, Table
    used = [k for k in metrics.CATEGORIES if any(k in p.categories for p in i.ranked.points)]
    names = [metrics.CATEGORIES[k] for k in used]
    rows = [{"point": p.point, "stratum": p.stratum, **{metrics.CATEGORIES[k]: p.categories.get(k) for k in used},
             **{f"{metrics.CATEGORIES[k]} share": p.shares.get(k) for k in used}} for p in i.ranked.points]
    return Result({"": Table(("point", "stratum", *names, *(f"{n} share" for n in names)), rows)})
