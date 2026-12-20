"""A curve on the reference's bins (Transform.hh:198-235, 320-345): rebinned (bin-width weighted, for the statistics)
and weighted (each covered bin by the inverse of its relative variance, mkhtml's rule, for the ratio pad); the ratio
pad's curve, NaN where either is void or the reference is 0 (YODA's safeDiv, as Paint)."""

from __future__ import annotations

import math

from painter.engine import cmath
from painter.engine.series import Series
from painter.engine.transform import close


def log_ends(ratio: dict) -> tuple[list, list]:
    """A log ratio pad's range and limits (the style's ratio table): each end at or below 0, which no log axis has,
    is ratio.log_limits' end (base.toml's own)."""
    fallback = ratio["log_limits"]
    return ([float(v) if v > 0 else float(fallback[k]) for k, v in enumerate(ratio["range"])],
            [float(v) if v > 0 else float(fallback[k]) for k, v in enumerate(ratio["limits"])])


def _covers(lo_i: float, hi_i: float, lo: float, hi: float) -> bool:
    return not (lo_i < lo - 1e-9 * abs(lo) - 1e-12 or hi_i > hi + 1e-9 * abs(hi) + 1e-12)


def rebinned(s: Series, lo: float, hi: float) -> tuple[float, float]:
    """The density on [lo, hi) from the bins it covers, its error in quadrature; NaN when a covered bin is void or the
    span is not covered exactly."""
    total = var = covered = 0.0
    for a, b, y, e in zip(s.lo.tolist(), s.hi.tolist(), s.y.tolist(), s.err.tolist()):
        if not _covers(a, b, lo, hi):
            continue
        if not math.isfinite(y):
            return math.nan, 0.0
        w = b - a
        total += y * w
        var += (e * w) * (e * w)
        covered += w
    if not close(covered, hi - lo):
        return math.nan, 0.0
    return total / covered, cmath.sqrt(var) / covered


def weighted(s: Series, lo: float, hi: float, values=None) -> tuple[float, float]:
    """The mean of the bins covering [lo, hi), each weighted by 1 / (err/y)² (1 without an error or at 0), and its
    error √Σ(w·err)² / Σw; `values` averaged in place of y with the same weights (a band's ends)."""
    total = var = weights = covered = 0.0
    ys, es = s.y.tolist(), s.err.tolist()
    vs = list(values) if values is not None else ys
    for i, (a, b) in enumerate(zip(s.lo.tolist(), s.hi.tolist())):
        if not _covers(a, b, lo, hi):
            continue
        y, v, e = ys[i], vs[i], es[i]
        if not math.isfinite(y) or not math.isfinite(v):
            return math.nan, 0.0
        relative = (e / y) * (e / y) if y != 0 else 0.0
        w = 1.0 / relative if relative > 0 else 1.0
        total += w * v
        var += (w * e) * (w * e)
        weights += w
        covered += b - a
    if not close(covered, hi - lo):
        return math.nan, 0.0
    return total / weights, cmath.sqrt(var) / weights


def ratio_of(curve: Series, reference: Series) -> Series:
    """`curve` over `reference` on the reference's bins, as the ratio pad draws it (what `Paint.exe --dump-ratio` gave): its error
    the weighted error over |the reference|; a band's envelope laid on with the curve's own weights (V69)."""
    ref_lo, ref_hi, ref_y = reference.lo.tolist(), reference.hi.tolist(), reference.y.tolist()
    y, err = [], []
    for lo, hi, r in zip(ref_lo, ref_hi, ref_y):
        value, error = weighted(curve, lo, hi)
        ok = math.isfinite(value) and math.isfinite(r) and r != 0.0
        y.append(value / r if ok else math.nan)
        err.append(error / abs(r) if ok else 0.0)
    band_lo: list = []
    band_hi: list = []
    if curve.band:
        band_lo, band_hi = [math.nan] * len(ref_y), [math.nan] * len(ref_y)
        lows, highs = curve.band_lo.tolist(), curve.band_hi.tolist()
        for i, (lo, hi, r) in enumerate(zip(ref_lo, ref_hi, ref_y)):
            if not math.isfinite(r) or r == 0.0:
                continue
            band_lo[i] = weighted(curve, lo, hi, lows)[0] / r
            band_hi[i] = weighted(curve, lo, hi, highs)[0] / r
            if band_lo[i] > band_hi[i]:
                band_lo[i], band_hi[i] = band_hi[i], band_lo[i]
    return reference.but(y=y, err=err, err_lo=err, err_hi=err, band_lo=band_lo, band_hi=band_hi, data=False, stat_lo=[], stat_hi=[],
                         label=curve.label)


def window(ratios, x_lo: float, x_hi: float, shown: tuple, limits: tuple, log: bool = False) -> tuple[float, float]:
    """The ratio pad's y range (Draw.hh ratioRange): at least `shown` (ratio.range), widened to 0.9 × (r − err) and
    1.1 × (r + err) of each curve's ratio on bins inside x, never past `limits` (ratio.limits, V48). `log` (ratio.scale):
    widened as factors, (r − err) / 1.1 (r / 1.1 where r − err is not above 0) and 1.1 × (r + err), from ratios above
    0 alone; `shown` and `limits` then above 0 (ratio.log_limits' where the style's were not)."""
    lo, hi = float(shown[0]), float(shown[1])
    for r in ratios:
        for a, b, v, e in zip(r.lo.tolist(), r.hi.tolist(), r.y.tolist(), r.err.tolist()):
            if not (math.isfinite(v) and b > x_lo and a < x_hi):
                continue
            if not log:
                lo, hi = min(lo, 0.9 * (v - e)), max(hi, 1.1 * (v + e))
            elif v > 0:
                low = v - e if math.isfinite(e) and v - e > 0 else v
                lo, hi = min(lo, low / 1.1), max(hi, 1.1 * (v + (e if math.isfinite(e) else 0.0)))
    return max(lo, float(limits[0])), min(hi, float(limits[1]))


def difference_of(curve: Series, reference: Series) -> Series:
    """`curve` − `reference` on the reference's bins (a difference pad, round 30): the curve weighted as for a ratio,
    its own error; NaN where either is void."""
    y, err = [], []
    for lo, hi, r in zip(reference.lo.tolist(), reference.hi.tolist(), reference.y.tolist()):
        value, error = weighted(curve, lo, hi)
        ok = math.isfinite(value) and math.isfinite(r)
        y.append(value - r if ok else math.nan)
        err.append(error if ok else 0.0)
    return reference.but(y=y, err=err, err_lo=err, err_hi=err, band_lo=[], band_hi=[], data=False, label=curve.label,
                         stat_lo=[], stat_hi=[])


def pull_of(curve: Series, reference: Series) -> Series:
    """(curve − reference) / √(σc² + σr²) on the reference's bins (a pull pad, round 30): no error of its own; NaN where
    either is void or both errors are 0."""
    y = []
    for lo, hi, r, er in zip(reference.lo.tolist(), reference.hi.tolist(), reference.y.tolist(), reference.err.tolist()):
        value, error = weighted(curve, lo, hi)
        sigma = cmath.sqrt(error * error + er * er)
        ok = math.isfinite(value) and math.isfinite(r) and sigma > 0
        y.append((value - r) / sigma if ok else math.nan)
    zero = [0.0] * len(y)
    return reference.but(y=y, err=zero, err_lo=zero, err_hi=zero, band_lo=[], band_hi=[], data=False, label=curve.label,
                         stat_lo=[], stat_hi=[])


def symmetric_window(series, x_lo: float, x_hi: float, least: float) -> tuple[float, float]:
    """A difference or pull pad's y range: symmetric about 0, at least ±`least`, widened to 1.1 × the largest |v ± err|
    of the series on bins inside x."""
    most = float(least)
    for s in series:
        for a, b, v, e in zip(s.lo.tolist(), s.hi.tolist(), s.y.tolist(), s.err.tolist()):
            if math.isfinite(v) and b > x_lo and a < x_hi:
                most = max(most, 1.1 * (abs(v) + (e if math.isfinite(e) else 0.0)))
    return -most, most
