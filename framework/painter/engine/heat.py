"""A heat map's axes (Draw.hh heatmapRefusal, heatmapAs): its object's edges, why its x_range or y_range cannot be
drawn, and the range each axis shows, its ends widened to the whole bins holding them (ROOT's SetRangeUser)."""

from __future__ import annotations

import bisect

from painter.engine.load import Reader


def edges(reader: Reader, yoda_file, path: str) -> tuple[list[float], list[float]]:
    """The 2D object's x and y bin edges (a Histo2D or an Estimate2D)."""
    made = reader.get(yoda_file, path)
    return [float(v) for v in made.xEdges()], [float(v) for v in made.yEdges()]


def _one(edges_: list[float], lo_given, hi_given, log: bool, key: str) -> str:
    if lo_given is None and hi_given is None:
        return ""
    lo = lo_given if lo_given is not None else edges_[0]
    hi = hi_given if hi_given is not None else edges_[-1]
    if not lo < hi or (log and lo_given is not None and lo_given <= 0):
        return f"[page].{key} must leave an increasing range (positive on a log axis)"
    if hi > edges_[0] and lo < edges_[-1]:
        return ""
    return f"[page].{key} [{lo:g}, {hi:g}] misses the heat map's {edges_[0]:g} to {edges_[-1]:g}"


def refusal(xs: list[float], ys: list[float], x_ends: tuple, y_ends: tuple, logx: bool, logy: bool) -> str:
    """Why the page's explicit ends cannot be drawn ("" when they can): no increasing range, a lower end <= 0 on a log
    axis, or a range that misses the object; x first, as Paint."""
    return _one(xs, *x_ends, logx, "x_range") or _one(ys, *y_ends, logy, "y_range")


def span(edges_: list[float], lo_given=None, hi_given=None, whole: bool = True) -> tuple[float, float]:
    """An axis's shown range: each given end widened to the bin holding it (`whole`, heat.whole_bins), else as given,
    within the object's edges; None: the object's end."""
    lo, hi = edges_[0], edges_[-1]
    if not whole:
        return (lo if lo_given is None else max(lo_given, lo)), (hi if hi_given is None else min(hi_given, hi))
    if lo_given is not None:
        lo = edges_[max(bisect.bisect_right(edges_, max(lo_given, edges_[0])) - 1, 0)]
    if hi_given is not None:
        hi = edges_[min(bisect.bisect_left(edges_, min(hi_given, edges_[-1])), len(edges_) - 1)]
    return lo, hi
