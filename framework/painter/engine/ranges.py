"""A page's axes' ranges (Transform.hh:130-206, main.cc `limited`): the x span of the filled bins padded by whole bins
(or every bin), widened by x_gutter; y from 0 (or the smallest value) to (1 + y_gutter) × the largest drawn value, or
ROOT's own choice with no gutter; explicit ends over them; a logit axis kept inside (0, 1).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from painter.engine import cmath
from painter.engine.series import Series

INF = math.inf


@dataclass(frozen=True)
class Range:
    lo: float
    hi: float


@dataclass(frozen=True)
class YRange:
    lo: float
    hi: float
    largest: float
    tool: bool = False            # ROOT's own choice (no gutter): another backend may choose its own


def auto(curves: list[Series], pad: int) -> Range:
    """The x span of the bins that carry content (finite, not 0) over every series, padded by `pad` whole bins of each."""
    lo, hi = INF, -INF
    for s in curves:
        filled = [i for i, v in enumerate(s.y.tolist()) if math.isfinite(v) and v != 0.0]
        if not filled:
            continue
        first = filled[0] - pad if filled[0] >= pad else 0
        last = min(filled[-1] + pad, len(s) - 1)
        lo, hi = min(lo, float(s.lo[first])), max(hi, float(s.hi[last]))
    return Range(lo, hi)


def full(curves: list[Series]) -> Range:
    lo, hi = INF, -INF
    for s in curves:
        if len(s):
            lo, hi = min(lo, float(s.lo[0])), max(hi, float(s.hi[-1]))
    return Range(lo, hi)


def x_with_gutter(x: Range, gutter: float | None, logx: bool) -> Range:
    """x widened symmetrically: its span (1 + g) × itself, in decades on a log axis; None keeps it."""
    if gutter is None:
        return x
    if logx and x.lo > 0:
        lo, hi = cmath.log10(x.lo), cmath.log10(x.hi)
        extra = (hi - lo) * gutter / 2
        return Range(cmath.pow(10, lo - extra), cmath.pow(10, hi + extra))
    extra = (x.hi - x.lo) * gutter / 2
    return Range(x.lo - extra, x.hi + extra)


def root_range(smallest: float, largest: float, logy: bool) -> YRange:
    """ROOT's choice for a histogram drawn alone (THistPainter::PaintInit, HIST, gStyle's 5% top margin)."""
    margin = 0.05
    lo, hi = smallest, largest
    if logy:
        if lo <= 0:
            lo = max(0.005, hi * 1e-10) if hi >= 1 else 0.001 * hi
        if hi <= 0:
            return YRange(0.01, 10.0, largest, True)
        if lo >= hi:
            lo = 0.001 * hi
        return YRange(lo * 0.5, hi * 2 * (0.9 / 0.95), largest, True)
    if lo >= hi:
        if lo > 0:
            lo, hi = 0.0, hi * 2
        elif lo < 0:
            hi, lo = 0.0, lo * 2
        else:
            lo, hi = 0.0, 1.0
    below = margin * (hi - lo)
    lo = 0.0 if (lo >= 0 and lo - below <= 0) else lo - below
    hi += margin * (hi - lo)
    return YRange(lo, hi, largest, True)


def y_range(curves: list[Series], x: Range, gutter: float | None, logy: bool) -> YRange:
    """y over the values inside x: 0 (or the smallest) to (1 + g) × the largest, the same fraction of the decades on a
    log axis; no gutter: ROOT's choice."""
    largest, smallest, smallest_positive = -INF, INF, INF
    for s in curves:
        for v, lo, hi in zip(s.y.tolist(), s.lo.tolist(), s.hi.tolist()):
            if not math.isfinite(v) or hi <= x.lo or lo >= x.hi:
                continue
            largest, smallest = max(largest, v), min(smallest, v)
            if v > 0:
                smallest_positive = min(smallest_positive, v)
    if not math.isfinite(largest):
        return YRange(0.0, 1.0, 0.0, gutter is None)
    if gutter is None:
        return root_range(smallest, largest, logy)
    g = 1.0 + gutter
    if logy:
        low = smallest_positive / 2 if math.isfinite(smallest_positive) else largest / 1e3
        decades = cmath.log10(largest) - cmath.log10(low) if largest > 0 else math.nan
        return YRange(low, largest * cmath.pow(10, decades * gutter), largest)
    low = 0.0 if smallest >= 0 else smallest * g
    return YRange(low, largest * g if largest > 0 else 1.0, largest)


def limited(lo: float, hi: float, given_lo: float | None, given_hi: float | None, log: bool) -> tuple[float, float, bool]:
    """An axis's explicit ends over its calculated ones: (lo, hi, ok); not ok when they leave no increasing range, or
    set a lower end ≤ 0 on a log axis. An axis with no explicit end is not checked."""
    if given_lo is None and given_hi is None:
        return lo, hi, True
    lo = given_lo if given_lo is not None else lo
    hi = given_hi if given_hi is not None else hi
    return lo, hi, lo < hi and not (log and given_lo is not None and given_lo <= 0)


def inside_logit(r: Range, curves: list[Series], y: bool) -> Range:
    """A logit axis's range within (0, 1): an end at or past 0 or 1 moves half the way from the series' nearest value
    (values for y, bin edges for x) to it."""
    least, most = 1.0, 0.0
    for s in curves:
        for i in range(len(s)):
            for v in ([float(s.y[i])] if y else [float(s.lo[i]), float(s.hi[i])]):
                if math.isfinite(v) and 0 < v < 1:
                    least, most = min(least, v), max(most, v)
    if least > most:
        least, most = 0.01, 0.99
    lo, hi = r.lo, r.hi
    if not lo > 0:
        lo = 0.5 * least
    if not hi < 1:
        hi = 1 - 0.5 * (1 - most)
    return Range(lo, hi)
