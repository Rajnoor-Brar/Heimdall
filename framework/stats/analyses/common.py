"""What the new analyses share (round 42 P5.2): the scored points, a point's prior, a prior-weighted mean, the varied
quantities."""

from __future__ import annotations

import math

from ..chain import point_weight
from .marginals import varied


def scored(ranked) -> list:
    """The points an average reads: each with a finite loss, not vetoed (as the marginals read them)."""
    return [p for p in ranked.points if not p.vetoed and p.loss == p.loss and math.isfinite(p.loss)]


def weighted_mean(pairs) -> float:
    """Σ w·x / Σ w over (x, w) with x finite; NaN when none."""
    have = [(x, w) for x, w in pairs if x == x and math.isfinite(x) and w > 0]
    total = sum(w for _, w in have)
    return sum(x * w for x, w in have) / total if total else math.nan


def prior(i, point: str) -> float:
    """A point's prior weight (`[ranking] priors`, 1 where none): where points are averaged, never a point's loss."""
    return point_weight(i.values.get(point, {}), i.settings.priors)


def quantities(i) -> dict[str, list[str]]:
    """The quantities two values or more of which the scored points have: {quantity: its values}."""
    return varied(i.values, {p.point for p in scored(i.ranked)})


def spread(column: list[float]) -> tuple[float, float, float]:
    """(best, mean, worst) of finite values, lower being better; NaNs when none."""
    have = [x for x in column if x == x]
    return (min(have), sum(have) / len(have), max(have)) if have else (math.nan, math.nan, math.nan)
