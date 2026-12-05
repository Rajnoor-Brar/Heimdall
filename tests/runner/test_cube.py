"""stats/cube.py (round 42 P3.2, S-8, V550): a set's cube from the store's entries, and its ensemble: a leave-one-out
median, never in `values`."""

from __future__ import annotations

import math

import numpy as np

from stats import cube, metrics

EDGES = [(0.0, 1.0), (1.0, 2.0), (2.0, 3.0)]
YS = {"p0": [1.0, 2.0, 3.0], "p1": [2.0, 2.0, 2.0], "p2": [3.0, 1.0, 4.0], "p3": [4.0, 5.0, 1.0], "p4": [10.0, 3.0, 2.0]}


def data_entry(ys):
    """A store entry against data, as measures.measure_point writes it (its numbers made up, its shape the real one)."""
    rows = [[lo, hi, y, 0.1, 2.0, 0.2] for (lo, hi), y in zip(EDGES, ys)]
    return {"key": "k", "reference": "data:/d.yoda#/REF/ana/d01-x01-y01", "bins": 3, "area": sum(ys), "chi2": 1.0,
            "ndf": 3, "compared": 3, "measured": rows}


def loose_entry(ys):
    return {"key": "k", "reference": "ensemble:all", "set_level": True, "bins": 3, "area": float(sum(ys)),
            "curve": [[lo, hi, y, 0.1] for (lo, hi), y in zip(EDGES, ys)]}


def entries():
    out = [(p, "ana/d01-x01-y01", data_entry(ys)) for p, ys in YS.items()]
    return out + [(p, "ana/d02-x01-y01", loose_entry(ys)) for p, ys in YS.items()]


def made(points=tuple(YS)):
    return cube.cube_of(entries(), ["log_dev_shrunk", "chi2_ndf"], points=list(points),
                        observables=["ana/d01-x01-y01", "ana/d02-x01-y01"])


def test_the_ensemble_is_the_others_median_by_hand():
    rows, left = cube.ensemble({p: [(lo, hi, y, 0.1) for (lo, hi), y in zip(EDGES, ys)] for p, ys in YS.items()}, "p0")
    # p0's others, bin by bin: [2, 3, 4, 10], [2, 1, 5, 3], [2, 4, 1, 2]
    assert left == 0
    assert [r[4] for r in rows] == [3.5, 2.5, 2.0]
    assert [r[5] for r in rows] == [1.0 * cube.MAD_NORMAL, 1.0 * cube.MAD_NORMAL, 0.5 * cube.MAD_NORMAL]


def test_an_observable_with_no_data_is_in_ensemble_values_never_in_values():
    c = made()
    assert c.values.shape == (5, 2, 2)
    assert np.isfinite(c.values[:, 0, :]).all() and np.isnan(c.values[:, 1, :]).all()
    assert np.isfinite(c.ensemble_values[:, 1, 0]).all() and np.isnan(c.ensemble_values[:, 0, :]).all()
    curve = cube._curve(cube.ensemble({p: [(lo, hi, y, 0.1) for (lo, hi), y in zip(EDGES, ys)] for p, ys in YS.items()},
                                      "p0")[0], False, False)
    assert c.ensemble_values[0, 1, 0] == metrics.evaluate("log_dev_shrunk", curve)
    assert c.references["ana/d02-x01-y01"] == "ensemble" and c.counts()["ensemble"] == 5


def test_too_few_points_make_no_ensemble_and_it_is_said():
    c = made(points=("p0", "p1", "p2"))
    assert np.isnan(c.ensemble_values).all() and "no ensemble" in c.warnings[0]


def test_a_bin_fewer_than_three_others_have_is_left_out_and_counted():
    curves = {"a": [(0.0, 1.0, 1.0, 0.1), (1.0, 2.0, 1.0, 0.1)], "b": [(0.0, 1.0, 2.0, 0.1)], "c": [(0.0, 1.0, 3.0, 0.1)],
              "d": [(0.0, 1.0, 4.0, 0.1), (1.0, 2.0, 5.0, 0.1)]}
    rows, left = cube.ensemble(curves, "a")
    assert (len(rows), left) == (1, 1)


def test_a_two_cluster_spread_is_warned_of():
    """Twenty points in two clusters (Sarle's coefficient corrects for small samples: eight would read 0.48)."""
    ys = {f"p{i}": [v, v, v] for i, v in enumerate([1.0, 1.1, 0.9, 1.0, 1.05] * 2 + [10.0, 10.1, 9.9, 10.0, 10.05] * 2)}
    found = cube.cube_of([(p, "ana/d02-x01-y01", loose_entry(y)) for p, y in ys.items()], ["chi2_ndf"], points=list(ys),
                         observables=["ana/d02-x01-y01"])
    assert any("bimodal" in w for w in found.warnings) and cube.sarle([3.0 * v[0] for v in ys.values()]) > 5 / 9
    assert not math.isnan(cube.sarle([1.0, 2.0, 3.0, 4.0, 5.0])) and cube.sarle([1.0, 2.0, 3.0, 4.0, 5.0]) < 5 / 9
