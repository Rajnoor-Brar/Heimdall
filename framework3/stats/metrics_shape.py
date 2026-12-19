"""The opt-in metrics of round 50 (R42 § Phase 7, A13): a shift, the sign runs, the largest bump, and the band depth.

Each is a function of one `bins.Curve` (the band depth of the page's curves too, `pool=`), registered in metrics.py's
REGISTRY with its category, polarity, thresholds and their why; a file of its own because metrics.py is near its size.
Their thresholds come by V254's method: 10⁴ draws of a true curve as noisy as its reference, the test spectrum's
(tests/runner/test_stats_metrics.py: 40 bins, a falling exponential, Poisson at 100 counts a unit), seed 20261208.
"""

from __future__ import annotations

import math

import numpy as np

from .bins import Curve

#: A z beyond which a p-value is under the float's least: bump_z says this rather than infinity.
Z_MOST = 37.5


def _shapes(c: Curve):
    """(p, q, a, b): the curve's and the reference's yield per bin, each normalised to 1, and the bins' drawn edges,
    over the bins both have; None when either has no yield."""
    a, b = c.edges
    use = np.isfinite(c.y) & np.isfinite(c.ref_y) & np.isfinite(a) & np.isfinite(b)
    p, q = np.maximum(c.y[use], 0) * c.width[use], np.maximum(c.ref_y[use], 0) * c.width[use]
    if not use.any() or p.sum() <= 0 or q.sum() <= 0:
        return None
    return p / p.sum(), q / q.sum(), a[use], b[use]


def w1_shift(c: Curve, **_) -> float:
    """W₁ / span: the Wasserstein-1 distance between the two normalised shapes, ∫ |F_c − F_r| dx over the axis as drawn,
    over its span. Each shape spread evenly in its bins, so F is linear in a bin and the integral is exact. A copy moved
    by d reads d / span: how far, as a share of the axis, the curve's yield sits from the reference's. Blind to
    normalisation, and to a change of shape that keeps the yield where it was (a narrower peak at the same place)."""
    shapes = _shapes(c)
    if shapes is None:
        return math.nan
    p, q, a, b = shapes
    gap = np.concatenate(([0.0], np.cumsum(p - q)))          # F_c − F_r at each edge
    lo, hi, width = gap[:-1], gap[1:], b - a
    same = lo * hi >= 0
    with np.errstate(divide="ignore", invalid="ignore"):
        crossing = (lo ** 2 + hi ** 2) / (2 * (np.abs(lo) + np.abs(hi)))
    area = np.where(same, (np.abs(lo) + np.abs(hi)) / 2, np.nan_to_num(crossing)) * width
    span = float(b[-1] - a[0])
    return float(np.sum(area)) / span if span > 0 else math.nan


def runs_z(c: Curve, **_) -> float:
    """The Wald–Wolfowitz runs test of the residuals' signs, sign(y − ref) over the bins with one, as z = (R − μ) / σ,
    μ = 2 n₊ n₋ / N + 1, σ² = (μ − 1)(μ − 2) / (N − 1). Negative: fewer runs than chance, the curve on one side of the
    reference for stretches (a systematic, whatever the χ²); positive: more, signs that alternate bin to bin. At most
    its bound when every sign alternates. NaN under 8 bins, or when every residual has one sign: a curve wholly above
    or below is a normalisation, which `log_yield_ratio` sees. Blind to how big the residuals are."""
    d = c.y - c.ref_y
    s = np.sign(d[np.isfinite(d) & (d != 0)])
    n = len(s)
    plus, minus = int(np.sum(s > 0)), int(np.sum(s < 0))
    if n < 8 or not plus or not minus:
        return math.nan
    runs = 1 + int(np.sum(s[1:] != s[:-1]))
    mu = 2.0 * plus * minus / n + 1.0
    var = (mu - 1.0) * (mu - 2.0) / (n - 1.0)
    return (runs - mu) / math.sqrt(var) if var > 0 else math.nan


def _counts(c: Curve):
    """(curve, reference) as unweighted counts a bin: content × width × s, s the reference's counts per unit of content,
    (ref / σ_ref)² / (ref·Δx), 1 where σ_ref is not known (as metrics.deviance); the usable bins only."""
    use = np.isfinite(c.y) & np.isfinite(c.ref_y) & (c.width > 0) & (c.ref_y > 0)
    ref, dx = c.ref_y[use], c.width[use]
    ref_err = np.nan_to_num(c.ref_err[use])
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.where(ref_err > 0, (ref / ref_err) ** 2 / (ref * dx), 1.0)
    s = np.where(np.isfinite(s) & (s > 0), s, 1.0)
    return np.maximum(c.y[use], 0.0) * dx * s, ref * dx * s


def bump_z(c: Curve, **_) -> float:
    """The largest excess over any run of adjacent bins, as a one-sided z: each run's observed counts against the
    reference's, a Poisson tail P(N ≥ n | μ) (the regularised lower gamma, continuous in n); the least p over the
    N(N + 1)/2 runs, Šidák-corrected for them (the trials factor), as Φ⁻¹(1 − p). Finds a bump two or five bins wide
    that no one bin shows; a curve high overall is one long bump, so it counts a normalisation too. Excesses only: a dip
    is `peak_deviance`'s. The reference's own noise is not in the tail, so
    a true curve as noisy as its reference reads above 0 (the thresholds hold that). Within ±37.5 (p under 1e-308);
    −37.5 when no run is above its expectation."""
    from scipy import special, stats
    n_c, n_r = _counts(c)
    if len(n_c) < 2:
        return math.nan
    at_c, at_r = np.concatenate(([0.0], np.cumsum(n_c))), np.concatenate(([0.0], np.cumsum(n_r)))
    i, j = np.triu_indices(len(n_c) + 1, k=1)
    seen, expected = at_c[j] - at_c[i], at_r[j] - at_r[i]
    over = seen > expected
    if not over.any():
        return -Z_MOST                                       # no run above its expectation: no bump at all
    tail = special.gammainc(seen[over], expected[over])      # P(N ≥ n | μ) for a Poisson N, n continuous
    least = float(np.min(tail))
    trials = len(seen)
    p = -math.expm1(trials * math.log1p(-least)) if least < 1.0 else 1.0
    return max(-Z_MOST, min(float(stats.norm.isf(p)), Z_MOST)) if p > 0 else Z_MOST


def band_depth(c: Curve, pool: list | None = None, **_) -> float:
    """The modified band depth of the curve among the pool (the set's points on an observable, itself among them),
    López-Pintado and Romo: over its bins, the share of the pool's pairs whose band, min to max of the two, holds the
    curve, C(n,2) − C(below,2) − C(above,2) of C(n,2) a bin, averaged. A curve central in every bin reads about ½, one
    outside the rest 2/n. Bins matched by edges, each held by at least three curves; NaN with fewer. Pooled: it ranks a
    point against the set's others, so adding a point moves every value. Blind to how far outside an outlier is."""
    if not pool or len(pool) < 3:
        return math.nan
    held: dict = {}
    for other in pool:
        for lo, hi, y in zip(other.lo, other.hi, other.y):
            if np.isfinite(y):
                held.setdefault((float(lo), float(hi)), []).append(float(y))
    shares = []
    for lo, hi, y in zip(c.lo, c.hi, c.y):
        values = held.get((float(lo), float(hi)), [])
        n = len(values)
        if n < 3 or not np.isfinite(y):
            continue
        below = sum(v < y for v in values)
        above = sum(v > y for v in values)
        pairs = n * (n - 1) / 2
        shares.append((pairs - below * (below - 1) / 2 - above * (above - 1) / 2) / pairs)
    return float(np.mean(shares)) if shares else math.nan
