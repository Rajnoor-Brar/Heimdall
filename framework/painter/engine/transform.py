"""What makes a page readable, before its ranges (Transform.hh:37-128): the void, the data's alignment, the
normalisation and a band's envelope. Each returns new curves; a warning is returned in Paint's words, never printed.

* void: a bin zero in every curve (void_empty), or into which fewer than min_entries raw entries went in any curve,
  is blanked in every curve; decided across the page, and only when the curves share one binning.
* align: the data cut to its longest run of bins whose edges are all MC edges (to 1e-9), or dropped; categorical
  data by its names (round 27).
* normalise: unit area, Σ y·Δx over the finite bins (V68).
* envelope: a band curve's members' min–max, bin by bin (V69).

Sums run in the bins' order, as Paint's loops do, so every number is Paint's to the last bit.
"""

from __future__ import annotations

import math

import numpy as np

from core.primitives.errors import HeimdallError

from painter.engine.series import Series

#: Paint's words for what a page's transforms leave out.
DIFFERENT_BINNINGS = "curves differ in binning; nothing voided"
DATA_DROPPED = "no reference bin lines up with the MC binning; data dropped"
NO_BAND = "a band member's binning differs from its curve's; no band"


def close(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


def same_binning(a: Series, b: Series) -> bool:
    if len(a) != len(b):
        return False
    return all(close(x, y) for x, y in zip(a.lo.tolist(), b.lo.tolist())) and \
        all(close(x, y) for x, y in zip(a.hi.tolist(), b.hi.tolist()))


def void_mask(curves: list[Series], void_empty: bool, min_entries: int) -> list[bool]:
    """Which bins are voided on every curve; [] when nothing is asked, or the curves do not share one binning."""
    if not curves or (not void_empty and min_entries <= 0):
        return []
    if not all(same_binning(c, curves[0]) for c in curves):
        return []
    n = len(curves[0])
    mask = []
    for i in range(n):
        zero = void_empty and all(c.y[i] == 0.0 for c in curves)
        sparse = min_entries > 0 and any(len(c.raw) == n and c.raw[i] < min_entries for c in curves)
        mask.append(bool(zero or sparse))
    return mask


def apply_void(curves: list[Series], mask: list[bool]) -> list[Series]:
    """Each curve of the mask's length with its voided bins NaN, their errors 0."""
    out = []
    for c in curves:
        if len(c) != len(mask) or not any(mask):
            out.append(c)
            continue
        y, err, lo_err, hi_err = c.y.copy(), c.err.copy(), c.err_lo.copy(), c.err_hi.copy()
        for i, voided in enumerate(mask):
            if voided:
                y[i], err[i], lo_err[i], hi_err[i] = math.nan, 0.0, 0.0, 0.0
        out.append(c.but(y=y, err=err, err_lo=lo_err, err_hi=hi_err))
    return out


def align_to(data: Series, mc: Series) -> Series | None:
    """The data's longest run of consecutive bins whose edges are MC edges; None: no bin lines up (it is dropped)."""
    edges = mc.lo.tolist() + (mc.hi.tolist()[-1:] if len(mc.hi) else [])
    is_edge = lambda x: any(close(e, x) for e in edges)
    lo, hi = data.lo.tolist(), data.hi.tolist()
    best_start = best_length = start = length = 0
    for j in range(len(data)):
        ok = is_edge(lo[j]) and is_edge(hi[j])
        continues = ok and length > 0 and close(lo[j], hi[j - 1])
        if ok and (length == 0 or continues):
            if length == 0:
                start = j
            length += 1
        elif ok:
            start, length = j, 1
        else:
            length = 0
        if length > best_length:
            best_start, best_length = start, length
    if best_length == 0:
        return None
    cut = slice(best_start, best_start + best_length)
    n = len(data)
    return data.but(lo=data.lo[cut], hi=data.hi[cut], y=data.y[cut], err=data.err[cut], err_lo=data.err_lo[cut],
                    err_hi=data.err_hi[cut], raw=data.raw[cut] if len(data.raw) == n else data.raw,
                    stat_lo=data.stat_lo[cut] if len(data.stat_lo) else [], stat_hi=data.stat_hi[cut] if len(data.stat_hi) else [])


def align_by_name(data: Series, mc: Series) -> Series | None:
    """A categorical data curve on the MC's categories (round 27): each MC name the data has, its bin at the MC's
    place, in the MC's order; a name the data lacks is left out. None: no name in common (it is dropped)."""
    where = {name: i for i, name in enumerate(data.categories)}
    kept = [(j, where[name]) for j, name in enumerate(mc.categories) if name in where]
    if not kept:
        return None
    at, of = [j for j, _ in kept], [i for _, i in kept]
    pick = lambda a: a[of] if len(a) else a
    return data.but(lo=mc.lo[at], hi=mc.hi[at], y=data.y[of], err=data.err[of], err_lo=data.err_lo[of],
                    err_hi=data.err_hi[of], raw=pick(data.raw), categories=[mc.categories[j] for j in at],
                    stat_lo=pick(data.stat_lo), stat_hi=pick(data.stat_hi))


def named(s: Series, names: list) -> Series:
    """A numeric curve's bins named in order (axes.x.categories, round 27): bin i at i ± ½. Refused when the count
    differs."""
    if len(names) != len(s):
        raise HeimdallError(f"axes.x.categories names {len(names)} bins; the curve has {len(s)}",
                            hint="name every bin of the object, in order")
    at = np.arange(len(s), dtype=np.float64)
    return s.but(lo=at - 0.5, hi=at + 0.5, categories=list(names), integer=False)


def stacked(curves: list[Series]) -> list[Series]:
    """Each curve the sum of the curves up to it, in order (curves.stack, round 28): values added, errors in quadrature,
    a bin void in any so far void. One binning is the caller's to check."""
    out, y, err2 = [], None, None
    for c in curves:
        y = c.y if y is None else y + c.y
        err2 = c.err ** 2 if err2 is None else err2 + c.err ** 2
        e = np.sqrt(err2)
        out.append(c.but(y=y, err=e, err_lo=e, err_hi=e))
    return out


def area_of(s: Series) -> float:
    """Σ y·Δx over the finite bins, in order."""
    area = 0.0
    for y, lo, hi in zip(s.y.tolist(), s.lo.tolist(), s.hi.tolist()):
        if math.isfinite(y):
            area += y * (hi - lo)
    return area


def area_in(s: Series, lo: float, hi: float) -> float:
    """Σ y·Δx over the finite bins lying within [lo, hi]."""
    area = 0.0
    for y, a, b in zip(s.y.tolist(), s.lo.tolist(), s.hi.tolist()):
        if math.isfinite(y) and a >= lo - 1e-12 * abs(lo) and b <= hi + 1e-12 * abs(hi):
            area += y * (b - a)
    return area


def times(s: Series, factor: float) -> Series:
    """The series scaled by `factor`: its values, errors, band and statistical parts; left as it is when the factor
    is not finite and above 0."""
    if not (factor > 0) or not math.isfinite(factor):
        return s
    return s.but(y=s.y * factor, err=s.err * factor, err_lo=s.err_lo * factor, err_hi=s.err_hi * factor,
                 band_lo=s.band_lo * factor, band_hi=s.band_hi * factor, stat_lo=s.stat_lo * factor,
                 stat_hi=s.stat_hi * factor, flow_lo=s.flow_lo * factor, flow_hi=s.flow_hi * factor)


def to_area_of(s: Series, reference: Series) -> Series:
    """`s` scaled so its area over the reference's span is the reference's (curves.normalise "data", "reference")."""
    lo, hi = float(reference.lo.min()), float(reference.hi.max())
    mine = area_in(s, lo, hi)
    return times(s, area_in(reference, lo, hi) / mine) if mine else s


def first_at_one(s: Series) -> Series:
    """`s` divided by its first finite, non-zero bin (curves.normalise "first")."""
    first = next((y for y in s.y.tolist() if math.isfinite(y) and y != 0), None)
    return times(s, 1.0 / first) if first is not None and first > 0 else s


def normalise(s: Series) -> Series:
    """Unit area (V68); a curve with no positive finite area is left as it is."""
    area = area_of(s)
    if not (area > 0) or not math.isfinite(area):
        return s
    return s.but(y=s.y / area, err=s.err / area, err_lo=s.err_lo / area, err_hi=s.err_hi / area,
                 stat_lo=s.stat_lo / area, stat_hi=s.stat_hi / area, flow_lo=s.flow_lo / area, flow_hi=s.flow_hi / area)


def envelope(central: Series, members: list[Series]) -> Series | None:
    """The curve with its members' min–max envelope (a bin not finite in any is NaN in the band); None: a member's
    binning differs, and there is no band."""
    if not all(same_binning(central, m) for m in members):
        return None
    low, high = central.y.tolist(), central.y.tolist()
    for m in members:
        for i, v in enumerate(m.y.tolist()):
            if not math.isfinite(v) or not math.isfinite(low[i]):
                low[i] = high[i] = math.nan
                continue
            low[i], high[i] = min(low[i], v), max(high[i], v)
    return central.but(band_lo=low, band_hi=high)
