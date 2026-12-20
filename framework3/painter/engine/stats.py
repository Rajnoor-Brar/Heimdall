"""A curve's numbers as it is drawn (Transform.hh:352-395, V160, V175), over the page's x span: its area and that area's
error; against the reference, on the reference's bins the curve covers exactly (rebinned): the reference's area, the
curve's area there, Σ|y − y_ref|·Δx, χ² over the bins with an error (ndf their number), the ratio pad's area about one
and its own Σ y/y_ref·Δx and width (Δx in log10 x on a log-x page); and `measured`, those compared bins themselves.

Sums run in the bins' order, as Paint's loops do."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from painter.engine import cmath
from painter.engine.ratio import rebinned
from painter.engine.series import Series


@dataclass(frozen=True)
class Statistics:
    bins: int = 0
    area: float = 0.0
    area_err: float = 0.0
    ref_area: float = 0.0
    cmp_area: float = 0.0
    abs_area: float = 0.0
    chi2: float = 0.0
    ratio_area: float = 0.0
    ratio_sum: float = 0.0
    ratio_width: float = 0.0
    ndf: int = 0
    compared: int = 0
    measured: tuple = field(default_factory=tuple)     # (lo, hi, curve y, curve err, reference y, reference err) a bin
    left_out: int = 0                                  # reference bins in the span no rebin rule covers (engine.measure)


def inside(lo: float, hi: float, start: float, end: float) -> bool:
    eps = 1e-9 * max(1.0, abs(start), abs(end))
    return lo >= start - eps and hi <= end + eps


def statistics(s: Series, ref: Series, start: float, end: float, logx: bool = False) -> Statistics:
    area = var = 0.0
    bins = 0
    for lo, hi, y, e in zip(s.lo.tolist(), s.hi.tolist(), s.y.tolist(), s.err.tolist()):
        if not math.isfinite(y) or not inside(lo, hi, start, end):
            continue
        w = hi - lo
        area += y * w
        var += (e * w) * (e * w)
        bins += 1
    ref_area = cmp_area = abs_area = chi2 = ratio_area = ratio_sum = ratio_width = 0.0
    ndf = compared = 0
    measured = []
    for lo, hi, r, re in zip(ref.lo.tolist(), ref.hi.tolist(), ref.y.tolist(), ref.err.tolist()):
        if not math.isfinite(r) or not inside(lo, hi, start, end):
            continue
        value, error = rebinned(s, lo, hi)
        if not math.isfinite(value):
            continue
        w, d = hi - lo, value - r
        ref_area += r * w
        cmp_area += value * w
        abs_area += abs(d) * w
        compared += 1
        measured.append((lo, hi, value, error, r, re))
        drawn = (cmath.log10(hi / lo) if lo > 0 else 0.0) if logx else w
        if r != 0 and drawn > 0:
            ratio = value / r
            ratio_area += abs(ratio - 1) * drawn
            ratio_sum += ratio * drawn
            ratio_width += drawn
        sigma2 = error * error + re * re
        if sigma2 > 0:
            chi2 += d * d / sigma2
            ndf += 1
    return Statistics(bins, area, cmath.sqrt(var), ref_area, cmp_area, abs_area, chi2, ratio_area, ratio_sum, ratio_width,
                      ndf, compared, tuple(measured))
