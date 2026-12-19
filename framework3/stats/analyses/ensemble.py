"""`ensemble` (round 44 P1.6, S-16): how central each point's curves sit among the set's, by modified band depth
(López-Pintado and Romo, J = 2), a board (stratum) apart.

On an observable, a point's depth is the mean over its bins of the share of the board's pairs of curves whose band, at
that bin, holds its value: by ranks, [C(n, 2) − C(a, 2) − C(c, 2)] / C(n, 2), with n the curves that have the bin, a
those strictly below and c strictly above; a bin fewer than `ENSEMBLE_MIN` curves have is left out. A point's depth is
the median over its observables'; the points under the board's 5th percentile of it are flagged, at least the least
deep. `ensemble/<o>`: the band, each bin's median over the set's curves and their MAD × `MAD_NORMAL` (the cube's), and
the band as a ratio to the median (1 ∓ MAD / median); `ensemble/<o>.curves`: each point's curve as a ratio to the band's
median, bin by bin, flagged or not (`consensus` draws them)."""

from __future__ import annotations

import math

from ..cube import ENSEMBLE_MIN, MAD_NORMAL

COLUMNS = ("point", "stratum", "depth", "flagged", "observables")
BAND = ("lo", "hi", "median", "mad", "curves", "ratio_lo", "ratio_hi")
CURVES = ("point", "stratum", "flagged", "lo", "hi", "y", "ratio")
FLAGGED = 5                                          # the percentile under which a point is flagged


def pairs(n: int) -> int:
    return n * (n - 1) // 2


def depths(curves: dict) -> dict:
    """{point: its modified band depth} over `curves` ({point: {(lo, hi): y}}), by ranks; a point with no bin counted
    is absent."""
    import numpy as np
    bins = list(dict.fromkeys(b for c in curves.values() for b in c))
    points = list(curves)
    held = {p: [0.0, 0] for p in points}
    for b in bins:
        have = [(p, curves[p][b]) for p in points if b in curves[p] and curves[p][b] is not None
                and math.isfinite(curves[p][b])]
        n = len(have)
        if n < ENSEMBLE_MIN:
            continue
        ys = np.sort([y for _, y in have])
        for p, y in have:
            a = int(np.searchsorted(ys, y, "left"))
            c = n - int(np.searchsorted(ys, y, "right"))
            held[p][0] += (pairs(n) - pairs(a) - pairs(c)) / pairs(n)
            held[p][1] += 1
    return {p: s / k for p, (s, k) in held.items() if k}


def band(curves: dict) -> list[dict]:
    """Each bin's median over `curves` and their MAD × MAD_NORMAL, where at least ENSEMBLE_MIN have it."""
    import numpy as np
    out = []
    for lo, hi in sorted(dict.fromkeys(b for c in curves.values() for b in c)):
        ys = np.array([c[lo, hi] for c in curves.values() if (lo, hi) in c and c[lo, hi] is not None
                       and math.isfinite(c[lo, hi])], dtype=float)
        if len(ys) < ENSEMBLE_MIN:
            continue
        median = float(np.median(ys))
        mad = float(np.median(np.abs(ys - median))) * MAD_NORMAL
        out.append({"lo": lo, "hi": hi, "median": median, "mad": mad, "curves": len(ys),
                    "ratio_lo": 1 - mad / median if median else None, "ratio_hi": 1 + mad / median if median else None})
    return out


def flagged(depth: dict) -> set:
    """The points under the 5th percentile of `depth`'s values, at least the least deep."""
    import numpy as np
    if not depth:
        return set()
    cut = float(np.percentile(list(depth.values()), FLAGGED))
    under = {p for p, d in depth.items() if d < cut}
    least = min(depth.values())
    return under or {p for p, d in depth.items() if d == least}


def run(i):
    import numpy as np
    from . import Result, Table
    stratum = {p.point: p.stratum for p in i.ranked.points}
    observables = list(i.curves)
    per: dict = {}                                       # (point, stratum) → {observable: depth}
    tables = {}
    for o in observables:
        boards: dict = {}
        for p, bins in i.curves[o].items():
            if p in stratum:
                boards.setdefault(stratum[p], {})[p] = {(lo, hi): y for lo, hi, y in bins}
        for c, curves in boards.items():
            for p, d in depths(curves).items():
                per.setdefault((p, c), {})[o] = d
        tables[o] = Table(BAND, band({p: {(lo, hi): y for lo, hi, y in bins} for p, bins in i.curves[o].items()}))
    medians = {k: float(np.median(list(v.values()))) for k, v in per.items()}
    marked = set()
    for c in dict.fromkeys(stratum.values()):
        marked |= flagged({k: d for k, d in medians.items() if k[1] == c})
    rows = [{"point": p.point, "stratum": p.stratum, "depth": medians.get((p.point, p.stratum)),
             "flagged": (p.point, p.stratum) in marked if (p.point, p.stratum) in medians else None,
             "observables": len(per.get((p.point, p.stratum), {})), **per.get((p.point, p.stratum), {})}
            for p in i.ranked.points]
    for o in observables:
        medians_of = {(b["lo"], b["hi"]): b["median"] for b in tables[o].rows}
        tables[f"{o}.curves"] = Table(CURVES, [
            {"point": p, "stratum": stratum[p], "flagged": (p, stratum[p]) in marked, "lo": lo, "hi": hi, "y": y,
             "ratio": y / medians_of[lo, hi] if medians_of.get((lo, hi)) and y is not None else None}
            for p, bins in i.curves[o].items() if p in stratum for lo, hi, y in bins])
    shown = [o for o in observables if any(o in v for v in per.values())]
    choices = (("flagged", f"under the {FLAGGED}th percentile of the board's depths, at least the least deep: "
                           + (", ".join(sorted(p for p, _ in marked)) or "none")),) if marked else ()
    return Result({"": Table((*COLUMNS, *shown), rows), **tables}, choices)
