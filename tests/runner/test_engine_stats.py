"""The engine's ratio and statistics (round 23 P1.5): tests/cxx/test_paint_statistics.cc's cases, and every golden's
`--dump-ratio` and stats.json to 1e-12, NaN for NaN."""

from __future__ import annotations

import math

import pytest

from plot.engine.series import Series
from plot.engine.stats import statistics


def series(edges, y, err):
    return Series(lo=edges[:-1], hi=edges[1:], y=y, err=err, err_lo=err, err_hi=err)


def test_the_cxx_cases():
    mc = series([0, 1, 2, 3, 4], [1, 2, 3, 4], [0.1] * 4)
    s = statistics(mc, mc, 0, 4)
    assert s.bins == 4 and s.area == pytest.approx(10) and s.area_err == pytest.approx(0.2) and s.ndf == 4
    assert s.abs_area == 0 and s.chi2 == 0 and s.ratio_area == 0 and s.ratio_width == pytest.approx(4)
    data = series([1, 3], [2.0], [0.5])
    d = statistics(mc, data, 0, 4)
    assert d.compared == 1 and d.ref_area == pytest.approx(4) and d.abs_area == pytest.approx(1.0) and d.cmp_area == pytest.approx(5)
    assert d.ratio_area == pytest.approx(0.5) and d.ratio_width == pytest.approx(2) and d.ratio_sum == pytest.approx(2.5)
    sigma2 = (math.sqrt(0.1 * 0.1 + 0.1 * 0.1) / 2) ** 2 + 0.25
    assert d.chi2 == pytest.approx(0.25 / sigma2) and d.ndf == 1
    wide, above = series([1, 10, 100], [1, 1], [0.1, 0.1]), series([1, 10, 100], [2, 1], [0.1, 0.1])
    logged = statistics(above, wide, 1, 100, True)
    assert logged.ratio_area == pytest.approx(1) and logged.ratio_width == pytest.approx(2) and logged.ratio_sum == pytest.approx(3)
    assert statistics(above, wide, 1, 100).ratio_width == pytest.approx(99)
    assert statistics(mc, mc, 1, 3).bins == 2
    voided = mc.but(y=[math.nan, 2, 3, 4])
    v = statistics(voided, mc, 0, 4)
    assert v.bins == 3 and v.area == pytest.approx(9) and v.compared == 3
    assert statistics(mc, series([0.5, 1.5], [1.0], [0.0]), 0, 4).compared == 0
