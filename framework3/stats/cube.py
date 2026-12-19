"""A stat set's numbers as a cube, and its ensemble (design 20 K6, I7; round 42 S-8, V550).

`values[P, O, M]`: each point's metrics on each observable (NaN where the store has none), from the measured bins of
the store's entries for the set's points and observables. An observable with no data and no fallback has the set's
ensemble as its reference: per bin, the median of the set's other points (leave-one-out, at least `ENSEMBLE_MIN` of
them, else the bin is out and counted), its error their MAD × `MAD_NORMAL`. Its metrics go into `ensemble_values`,
never into `values`: the ensemble is the set's diagnostic, shown and never in a cost (K6). An observable whose points'
totals spread with Sarle's bimodality coefficient above `BIMODAL` is warned of: a median of two clusters is neither.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

#: The fewest other points a bin's ensemble is made of: a median of two is their mean, no consensus.
ENSEMBLE_MIN = 3
#: MAD × 1.4826 is σ for a normal spread (1 / Φ⁻¹(3/4)): the ensemble's error on the scale of a curve's own.
MAD_NORMAL = 1.4826
#: Sarle's bimodality coefficient of a uniform distribution: above it, a spread is more two-peaked than flat.
BIMODAL = 5 / 9


@dataclass
class Cube:
    points: list
    observables: list
    metrics: list
    values: np.ndarray                                  # [P, O, M], NaN where absent
    ensemble_values: np.ndarray                         # [P, O, M]: against the set's ensemble (no data), never a cost
    point_values: dict = field(default_factory=dict)    # {point: {quantity: tag}}
    weights: dict = field(default_factory=dict)         # {observable: weight} (stats.spec.group_weights)
    references: dict = field(default_factory=dict)      # {observable: identity}
    ensemble_out: dict = field(default_factory=dict)    # {observable: bins left out, fewer than ENSEMBLE_MIN others}
    warnings: list = field(default_factory=list)

    def counts(self) -> dict:
        return {"points": len(self.points), "observables": len(self.observables), "metrics": len(self.metrics),
                "measured": int(np.isfinite(self.values).any(axis=2).sum()),
                "ensemble": int(np.isfinite(self.ensemble_values).any(axis=2).sum())}


def _curve(rows, logx: bool, normalised: bool):
    from .bins import Curve
    table = np.array([[np.nan if v is None else v for v in r] for r in rows], dtype=float).reshape(-1, 6)
    return Curve(*(table[:, k] for k in range(6)), logx=logx, normalised=normalised)


def ensemble(curves: dict, point: str) -> tuple[list, int]:
    """`point`'s bins against the median of the others in `curves` ({point: [(lo, hi, y, err), …]}): (lo, hi, y, err,
    median, MAD × MAD_NORMAL) a bin where at least ENSEMBLE_MIN others have it (the same edges, a finite y), and the
    count of its bins left out."""
    out, left = [], 0
    others = {p: {(r[0], r[1]): r[2] for r in rows} for p, rows in curves.items() if p != point}
    for lo, hi, y, err in curves[point]:
        ys = np.array([b[(lo, hi)] for b in others.values() if (lo, hi) in b and b[(lo, hi)] is not None
                       and math.isfinite(b[(lo, hi)])], dtype=float)
        if len(ys) < ENSEMBLE_MIN:
            left += 1
            continue
        median = float(np.median(ys))
        out.append((lo, hi, y, err, median, float(np.median(np.abs(ys - median))) * MAD_NORMAL))
    return out, left


def sarle(values) -> float:
    """Sarle's bimodality coefficient (g² + 1) / (κ + 3(n − 1)² / ((n − 2)(n − 3))), g the sample skewness and κ the
    excess kurtosis; NaN below four values or with no spread."""
    x = np.asarray([v for v in values if v is not None and math.isfinite(v)], dtype=float)
    n = len(x)
    if n < 4:
        return math.nan
    d = x - x.mean()
    m2, m3, m4 = (d ** 2).mean(), (d ** 3).mean(), (d ** 4).mean()
    if m2 <= 0:
        return math.nan
    g = math.sqrt(n * (n - 1)) / (n - 2) * m3 / m2 ** 1.5
    k = (n - 1) / ((n - 2) * (n - 3)) * ((n + 1) * (m4 / m2 ** 2 - 3) + 6)
    return (g * g + 1) / (k + 3 * (n - 1) ** 2 / ((n - 2) * (n - 3)))


def cube_of(entries, metrics_, *, points: list, observables: list, point_values: dict | None = None,
            weights: dict | None = None, logx: bool = False, normalised: bool = False, centres: str = "mid") -> Cube:
    """The cube of a set from the store's `entries` [(point, observable, entry)] for its `points` and `observables`:
    each metric of `metrics_` (intrinsic ones: stats.run_table.intrinsic) from an entry's measured bins into `values`; a
    set-level entry's curve against the set's ensemble into `ensemble_values`. With fewer than ENSEMBLE_MIN + 1 points
    no ensemble is made, and that is said."""
    from . import metrics
    P, O, M = len(points), len(observables), len(metrics_)
    at_p, at_o = {p: i for i, p in enumerate(points)}, {o: j for j, o in enumerate(observables)}
    values, against = np.full((P, O, M), np.nan), np.full((P, O, M), np.nan)
    cube = Cube(list(points), list(observables), list(metrics_), values, against, dict(point_values or {}),
                dict(weights or {}))
    loose: dict = {}
    for point, observable, entry in entries:
        if point not in at_p or observable not in at_o:
            continue
        cube.references.setdefault(observable, entry.get("reference", ""))
        if entry.get("set_level"):
            if "curve" in entry:
                loose.setdefault(observable, {})[point] = (entry["curve"], entry.get("area"))
            continue
        if "measured" not in entry:
            continue
        curve = _curve(entry["measured"], logx, normalised)
        for m, name in enumerate(metrics_):
            values[at_p[point], at_o[observable], m] = metrics.evaluate(name, curve, centres_mode=centres)
    for observable, by_point in loose.items():
        cube.references[observable] = "ensemble"
        if len(by_point) < ENSEMBLE_MIN + 1:
            cube.warnings.append(f"{observable}: no data and {len(by_point)} point(s): no ensemble (it needs "
                                 f"{ENSEMBLE_MIN + 1}, each against {ENSEMBLE_MIN} others)")
            continue
        curves = {p: [tuple(r) for r in c] for p, (c, _) in by_point.items()}
        left = 0
        for point in curves:
            rows, out = ensemble(curves, point)
            left += out
            if not rows:
                continue
            curve = _curve(rows, logx, normalised)
            for m, name in enumerate(metrics_):
                against[at_p[point], at_o[observable], m] = metrics.evaluate(name, curve, centres_mode=centres)
        cube.ensemble_out[observable] = left
        coefficient = sarle([area for _, area in by_point.values()])
        if coefficient > BIMODAL:
            cube.warnings.append(f"{observable}: its points' totals look bimodal (Sarle's {coefficient:.2f} > 5/9): "
                                 "the ensemble's median sits between two clusters")
    return cube
