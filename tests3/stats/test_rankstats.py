"""Rank statistics (round 44 P1.1): ρ and τ-b equal their brute-force definitions with ties, duplicated columns give
ρ = 1, two pairs merge first, and the linkage is scipy's average linkage."""

from __future__ import annotations

import itertools
import math

import numpy as np

from stats.analyses import rankstats


def brute_spearman(x, y):
    rx, ry = rankstats.ranks(x), rankstats.ranks(y)
    return float(np.corrcoef(rx, ry)[0, 1])


def brute_kendall_b(x, y):
    concordant = discordant = tx = ty = 0
    for i, j in itertools.combinations(range(len(x)), 2):
        dx, dy = np.sign(x[i] - x[j]), np.sign(y[i] - y[j])
        if dx == 0 and dy == 0:
            continue
        if dx == 0:
            tx += 1
        elif dy == 0:
            ty += 1
        elif dx == dy:
            concordant += 1
        else:
            discordant += 1
    return (concordant - discordant) / math.sqrt((concordant + discordant + tx) * (concordant + discordant + ty))


def test_rho_and_tau_b_equal_their_definitions_with_ties():
    rng = np.random.default_rng(7)
    for _ in range(50):
        n = int(rng.integers(5, 30))
        x, y = rng.integers(0, 6, n).astype(float), rng.integers(0, 6, n).astype(float)
        if x.min() == x.max() or y.min() == y.max():
            continue
        assert abs(rankstats.spearman(x, y)[0] - brute_spearman(x, y)) < 1e-12
        assert abs(rankstats.kendall_b(x, y)[0] - brute_kendall_b(x, y)) < 1e-12


def test_pairwise_complete_with_its_n_and_a_constant_is_nan():
    x, y = [1.0, 2.0, math.nan, 4.0, 5.0], [2.0, 4.0, 6.0, math.nan, 10.0]
    rho, n = rankstats.spearman(x, y)
    assert n == 3 and rho == 1.0
    assert math.isnan(rankstats.spearman([1, 1, 1, 1], [1, 2, 3, 4])[0])
    assert rankstats.spearman([3, 1, 2, 5], [3, 1, 2, 5]) == (1.0, 4)


def test_two_pairs_merge_first_in_the_leaves_order():
    rows, order = rankstats.average_linkage([[0, 0.1, 0.9, 0.9], [0.1, 0, 0.9, 0.9], [0.9, 0.9, 0, 0.2],
                                             [0.9, 0.9, 0.2, 0]])
    first, second = {c for p, c, _ in rows if p == 4}, {c for p, c, _ in rows if p == 5}
    assert first == {0, 1} and second == {2, 3}
    assert [h for p, _, h in rows if p == 6][0] == 0.9
    assert set(order[:2]) in ({0, 1}, {2, 3})


def test_average_linkage_is_scipys():
    from scipy.cluster.hierarchy import linkage
    from scipy.spatial.distance import pdist, squareform
    pts = np.random.default_rng(3).normal(size=(12, 3))
    d = squareform(pdist(pts))
    rows, _ = rankstats.average_linkage(d)
    z = linkage(pdist(pts), method="average")
    assert [h for p, c, h in rows][::2] == [float(v) for v in z[:, 2]]
