"""The rank statistics the analyses share (round 44 P1.1, V556), one job: ranks, Spearman's ρ, Kendall's τ-b and
average-linkage clustering, each over pairwise-complete entries and with its n. scipy computes them (round 44 P1.0
installed it), imported inside each function so that importing stats/ stays numpy's and the standard library's."""

from __future__ import annotations

import math


def _complete(x, y):
    import numpy as np
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    keep = np.isfinite(x) & np.isfinite(y)
    return x[keep], y[keep]


def ranks(x):
    """Average ranks (1 … n) of ties; any NaN makes every rank NaN (scipy's `propagate`): pass complete entries."""
    import numpy as np
    from scipy.stats import rankdata
    return rankdata(np.asarray(x, dtype=float), method="average", nan_policy="propagate")


def spearman(x, y) -> tuple[float, int]:
    """(ρ, n) over the entries both have; NaN when n < 3 or either is constant there."""
    from scipy.stats import spearmanr
    a, b = _complete(x, y)
    if len(a) < 3 or a.min() == a.max() or b.min() == b.max():
        return math.nan, len(a)
    return float(spearmanr(a, b).statistic), len(a)


def kendall_b(x, y) -> tuple[float, int]:
    """(τ-b, n) over the entries both have; NaN when n < 2 or either is constant there."""
    from scipy.stats import kendalltau
    a, b = _complete(x, y)
    if len(a) < 2 or a.min() == a.max() or b.min() == b.max():
        return math.nan, len(a)
    return float(kendalltau(a, b, variant="b").statistic), len(a)


def average_linkage(d) -> tuple[list[tuple[int, int, float]], list[int]]:
    """Average linkage over a square distance matrix `d` (here 1 − |ρ|, NaN read as 1: unrelated): the merges as rows
    (parent, child, height), a leaf i's id i and the k-th merge's n + k, each merge two rows; and the leaves' order
    (scipy's dendrogram leaves). One leaf: no merge."""
    import numpy as np
    from scipy.cluster.hierarchy import leaves_list, linkage
    from scipy.spatial.distance import squareform
    d = np.array(d, dtype=float)
    n = len(d)
    if n < 2:
        return [], list(range(n))
    d = np.where(np.isfinite(d), d, 1.0)
    np.fill_diagonal(d, 0.0)
    z = linkage(squareform((d + d.T) / 2, checks=False), method="average")
    rows = []
    for k, (a, b, h, _) in enumerate(z):
        rows += [(n + k, int(a), float(h)), (n + k, int(b), float(h))]
    return rows, [int(i) for i in leaves_list(z)]
