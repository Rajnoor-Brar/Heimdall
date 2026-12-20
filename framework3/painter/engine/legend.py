"""legend.position = "auto" (Transform.hh:260-318): rivet-mkhtml's rule (YODA's plotting.utils.legendDefaults) over the
reference (the data, else the first curve) on the drawn axes, one of nine places. "best" is matplotlib's own
loc="best" (design 16 Q7), so it is not computed here."""

from __future__ import annotations

import math

from painter.engine import cmath
from painter.engine.ranges import Range
from painter.engine.series import Series

NAMES = ("top-left", "top-center", "top-right", "middle-left", "center", "middle-right",
         "bottom-left", "bottom-center", "bottom-right")


def _split(lo: float, hi: float, n: int, log: bool, index: int) -> float:
    a, b = (cmath.log10(lo), cmath.log10(hi)) if log else (lo, hi)
    d = ((n - 1 - index) * a + (1 + index) * b) / n
    return cmath.pow(10.0, d) if log else d


def auto(ref: Series, x: Range, y: Range, logx: bool, logy: bool) -> str:
    """One point: top-right, or bottom-right above the y axis's middle; two: bottom-right when one is above the middle,
    else top-left when the last is, else top-right. More: the x axis in thirds, each third's points' mean ± standard
    deviation against the y axis in thirds marks the empty patches, smoothed by [0.5, 1, 0.5]; the emptiest, the first
    in reading order. A void bin is left out."""
    xs, ys = [], []
    for lo, hi, v in zip(ref.lo.tolist(), ref.hi.tolist(), ref.y.tolist()):
        if math.isfinite(v):
            xs.append(0.5 * (lo + hi))
            ys.append(v)
    ymid = _split(y.lo, y.hi, 2, logy, 0)
    if not ys:
        return "top-right"
    if len(ys) == 1:
        return "bottom-right" if ys[0] > ymid else "top-right"
    if len(ys) == 2:
        if (ys[0] > ymid) + (ys[1] > ymid) == 1:
            return "bottom-right"
        return "top-left" if ys[1] > ymid else "top-right"
    xlo, xhi = _split(x.lo, x.hi, 3, logx, 0), _split(x.lo, x.hi, 3, logx, 1)
    seg: list[list[float]] = [[], [], []]
    for xv, yv in zip(xs, ys):
        if xv < xlo:
            seg[0].append(yv)
        elif xlo < xv < xhi:
            seg[1].append(yv)
        elif xhi < xv:
            seg[2].append(yv)
    if not seg[0]:
        seg[0].append(ys[0])
    if not seg[1]:
        xmid = _split(x.lo, x.hi, 2, logx, 0)
        best = 0
        for i in range(1, len(xs)):
            if abs(xs[i] - xmid) < abs(xs[best] - xmid):
                best = i
        seg[1].append(ys[best])
    if not seg[2]:
        seg[2].append(ys[-1])
    ylo, yhi = _split(y.lo, y.hi, 3, logy, 0), _split(y.lo, y.hi, 3, logy, 1)
    free = [[0.0] * 3 for _ in range(3)]
    for c in range(3):
        mean = 0.0
        for v in seg[c]:
            mean += v
        mean /= float(len(seg[c]))
        var = 0.0
        for v in seg[c]:
            var += (v - mean) * (v - mean)
        sd = cmath.sqrt(var / float(len(seg[c])))
        free[0][c] = float(mean + sd < yhi)
        free[1][c] = float(mean + sd < ylo or yhi < mean - sd)
        free[2][c] = float(ylo < mean - sd)
    at = lambda r, c: 0.0 if r < 0 or r > 2 or c < 0 or c > 2 else free[r][c]
    loc, most = 0, -1.0
    for r in range(3):
        for c in range(3):
            v = 0.5 * at(r - 1, c) + at(r, c) + 0.5 * at(r + 1, c) + 0.5 * at(r, c - 1) + at(r, c) + 0.5 * at(r, c + 1)
            if v > most:
                most, loc = v, 3 * r + c
    return NAMES[loc]
