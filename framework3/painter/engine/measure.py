"""One curve measured against its reference through a lens, with no page (design 20 A1, C2, C5; round 42 S-2).

`measure(series, reference, lens)` applies the lens in a fixed order, the order a page applies the same keys in
(page.numbers): the voids (over the curve and a point reference; data is never voided), the data aligned to the
curve's edges, the normalisation, the window, then `stats.statistics`. So a number depends on the curve, its
reference and the lens alone, never on what else a page holds (C2). A lens has no stack (C5).

`rebin = "nested"` also compares where the reference is the finer: its bins are summed onto each curve bin they tile.
A reference bin in the window that neither rule can cover is left out and counted (`Statistics.left_out`), never
interpolated."""

from __future__ import annotations

import math
from dataclasses import replace

from painter.engine import ranges, transform
from painter.engine.ratio import rebinned
from painter.engine.series import Series
from painter.engine.stats import Statistics, inside, statistics


def measure(series: Series, reference: Series | None, lens) -> Statistics:
    """`series` measured against `reference` (None: its area alone) through `lens` (stats.lens.Lens)."""
    curve, ref = series, reference
    mask = transform.void_mask([curve] + ([ref] if ref is not None and not ref.data else []),
                               bool(lens.void_empty), int(lens.min_entries))
    curve = transform.apply_void([curve], mask)[0]
    if ref is not None and not ref.data:
        ref = transform.apply_void([ref], mask)[0]
    dropped: list = []                                # (lo, hi) of data bins no rule lines up with the curve's
    if ref is not None and ref.data:
        if lens.rebin == "nested" and not ref.categories and not _tiles(curve, ref):
            ref, dropped = _onto(ref, curve), _unused(ref, _onto(ref, curve))   # the finer: summed onto the curve's bins
        else:
            by_name = bool(ref.categories) and bool(curve.categories)
            aligned = transform.align_by_name(ref, curve) if by_name else transform.align_to(ref, curve)
            kept = set(zip(aligned.lo.tolist(), aligned.hi.tolist())) if aligned is not None else set()
            dropped = [(a, b) for a, b, r in zip(ref.lo.tolist(), ref.hi.tolist(), ref.y.tolist())
                       if math.isfinite(r) and (a, b) not in kept]
            ref = aligned
    rule = lens.normalise
    if rule == "area":
        curve = transform.normalise(curve)
        ref = transform.normalise(ref) if ref is not None else None
    elif rule in ("data", "reference") and ref is not None:
        curve = transform.to_area_of(curve, ref)
    elif rule == "first":
        curve = transform.first_at_one(curve)
        ref = transform.first_at_one(ref) if ref is not None else None
    lo, hi = window(curve, ref, lens)
    left = sum(inside(a, b, lo, hi) for a, b in dropped)
    if ref is None:
        found = statistics(curve, _empty(curve), lo, hi, bool(lens.logx))
        return replace(found, left_out=left) if left else found
    if lens.rebin == "nested" and not ref.data and not _tiles(curve, ref):
        projected = _onto(ref, curve)
        left += sum(inside(a, b, lo, hi) for a, b in _unused(ref, projected))
        ref = projected
    for a, b, r in zip(ref.lo.tolist(), ref.hi.tolist(), ref.y.tolist()):
        if math.isfinite(r) and inside(a, b, lo, hi) and not _covered(curve, a, b):
            left += 1
    found = statistics(curve, ref, lo, hi, bool(lens.logx))
    return replace(found, left_out=left) if left else found


def window(curve: Series, ref: Series | None, lens) -> tuple[float, float]:
    """The x window measured: (lo, hi) as given; "full", every bin of the curve and its reference; "reference", the
    reference's filled bins, `pad` of its bins either side (the curve's own when there is no reference)."""
    if isinstance(lens.window, tuple):
        return lens.window
    if lens.window == "full":
        span = ranges.full([curve] + ([ref] if ref is not None else []))
    else:
        span = ranges.auto([ref if ref is not None else curve], int(lens.pad))
    if not (math.isfinite(span.lo) and math.isfinite(span.hi)):
        span = ranges.full([curve] + ([ref] if ref is not None else []))
    return span.lo, span.hi


def _empty(s: Series) -> Series:
    none: list = []
    return Series(none, none, none, none, none, none)


def _covered(s: Series, lo: float, hi: float) -> bool:
    """The curve's bins tile [lo, hi) exactly (void or not: a void bin is the void's, not left out)."""
    covered = sum(b - a for a, b in zip(s.lo.tolist(), s.hi.tolist()) if _within(a, b, lo, hi))
    return transform.close(covered, hi - lo)


def _within(a: float, b: float, lo: float, hi: float) -> bool:
    eps = 1e-9 * max(1.0, abs(lo), abs(hi))
    return a >= lo - eps and b <= hi + eps


def _tiles(curve: Series, ref: Series) -> bool:
    """Every reference bin the curve spans is tiled by the curve's bins (the exact rule already covers it)."""
    return all(_covered(curve, a, b) for a, b in zip(ref.lo.tolist(), ref.hi.tolist())
               if a >= float(curve.lo[0]) and b <= float(curve.hi[-1]))


def _unused(ref: Series, projected: Series) -> list:
    """The reference's finite bins that lie in no bin the projection could fill: (lo, hi) each."""
    filled = [(a, b) for a, b, y in zip(projected.lo.tolist(), projected.hi.tolist(), projected.y.tolist()) if math.isfinite(y)]
    return [(a, b) for a, b, r in zip(ref.lo.tolist(), ref.hi.tolist(), ref.y.tolist())
            if math.isfinite(r) and not any(_within(a, b, lo, hi) for lo, hi in filled)]


def _onto(ref: Series, curve: Series) -> Series:
    """The reference on the curve's bins, each curve bin's density from the reference bins that tile it (NaN where
    they do not), as `ratio.rebinned` takes a curve onto a reference bin."""
    ys, es = [], []
    for a, b in zip(curve.lo.tolist(), curve.hi.tolist()):
        y, e = rebinned(ref, a, b)
        ys.append(y)
        es.append(e)
    return Series(curve.lo, curve.hi, ys, es, es, es, label=ref.label, data=ref.data)
