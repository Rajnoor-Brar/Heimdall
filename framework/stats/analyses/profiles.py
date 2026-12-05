"""`profiles` (round 42 P5.2, S-15): one quantity at a time, each of its values' best, mean and worst over the rest (the
points with that value), of the loss, of each category's cost and of each metric's value (its median over the point's
observables); the mean weighted by the points' priors, and for the loss and a cost its mean in ln(δ + L) as the
marginals average (`log_mean`), which one far-off point does not swamp. A `given` value of another quantity is a filter on the rows of
`duets`, which hold each pair's strata."""

from __future__ import annotations

import math

from .. import metrics
from .common import log_mean, prior, quantities, scored, weighted_mean

COLUMNS = ("of", "value", "best", "mean", "log_mean", "worst", "best_point", "points")


def run(i):
    from . import Result, Table
    points = scored(i.ranked)
    used = [k for k in metrics.CATEGORIES if any(k in p.categories for p in points)]
    shown = list(dict.fromkeys(n for p in points for n in p.values))
    tables = {}
    for q, tags in quantities(i).items():
        rows = []
        for of in ("loss", *used, *shown):
            for tag in tags:
                mine = [p for p in points if str(i.values.get(p.point, {}).get(q)) == tag]
                column = [_of(p, of, used) for p in mine]
                have = [(x, p) for x, p in zip(column, mine) if x == x]
                key = _better(of, used)
                ordered = sorted(have, key=lambda h: key(h[0])) if key else []
                rows.append({"of": metrics.CATEGORIES[of] if of in used else of, "value": tag,
                             "best": ordered[0][0] if ordered else math.nan,
                             "mean": weighted_mean((x, prior(i, p.point)) for x, p in have),
                             "log_mean": log_mean((x, prior(i, p.point)) for x, p in have) if of == "loss" or of in used
                             else math.nan,
                             "worst": ordered[-1][0] if ordered else math.nan,
                             "best_point": ordered[0][1].point if ordered else "", "points": len(have)})
        tables[q] = Table(COLUMNS, rows)
    return Result(tables)


def _of(p, of: str, used: list) -> float:
    nan = float("nan")
    return p.loss if of == "loss" else p.categories.get(of, nan) if of in used else p.values.get(of, nan)


def _better(of: str, used: list):
    """What orders a column best first: the value for the loss and a cost, a metric's oriented excess (its polarity);
    None for a descriptor, which has no best."""
    if of == "loss" or of in used:
        return lambda x: x
    m = metrics.REGISTRY.get(of)
    if m is None or m.polarity == "descriptor":
        return None
    return lambda x: (lambda q: math.inf if q != q else q)(m.oriented(x))
