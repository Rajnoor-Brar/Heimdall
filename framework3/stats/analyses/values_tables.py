"""The `values` analysis' tables beside its metrics (round 44 P4): `values/quantities` (each point's value of each
varied quantity, what the views join to a point: `parallel`, `metric`) and `values/bins` (each ranking metric over the
set's points, binned: `distribution`'s, V558: its bins the analysis's, never the drawer's).

The bins: `BINS` equal bins from a metric's least to its greatest finite point value (its median over the point's
observables, as values.csv holds it), in log where all are above 0 and they span more than a factor 100; each with its
count and the metric's (good, bad) thresholds as ranked."""

from __future__ import annotations

import math

BINS = 20
BIN_COLUMNS = ("metric", "lo", "hi", "count", "good", "bad", "log")


def quantities(i) -> tuple[tuple, list]:
    """(columns, rows): a point's stratum and its value of each varied quantity."""
    from .marginals import varied
    names = list(varied(i.values, {p.point for p in i.ranked.points}))
    rows = [{"point": p.point, "stratum": p.stratum, **{q: i.values.get(p.point, {}).get(q) for q in names}}
            for p in i.ranked.points]
    return ("point", "stratum", *names), rows


def edges(values: list[float]) -> tuple[list[float], bool]:
    """BINS + 1 edges over `values` and whether in log; one value: a bin ±10 % about it (±0.5 about 0)."""
    import numpy as np
    lo, hi = min(values), max(values)
    log = lo > 0 and hi > 100 * lo
    if lo == hi:
        half = 0.1 * abs(lo) if lo else 0.5
        return [lo - half, hi + half], False
    return ([float(e) for e in np.geomspace(lo, hi, BINS + 1)] if log else [float(e) for e in np.linspace(lo, hi, BINS + 1)],
            log)


def bins(i) -> list[dict]:
    """Each ranking metric's bins over the points' values: metric, lo, hi, count, good, bad, log."""
    import numpy as np
    rows = []
    for name in i.settings.metrics:
        have = [v for v in (p.values.get(name) for p in i.ranked.points) if isinstance(v, (int, float)) and math.isfinite(v)]
        if not have:
            continue
        e, log = edges(have)
        counts, _ = np.histogram(have, bins=e)
        good, bad = i.settings.thresholds_of(name) or (None, None)
        rows += [{"metric": name, "lo": lo, "hi": hi, "count": int(n), "good": good, "bad": bad, "log": log}
                 for lo, hi, n in zip(e, e[1:], counts)]
    return rows
