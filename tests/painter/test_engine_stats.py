"""The engine's ratio and statistics (round 23 P1.5): the deleted tests/cxx/test_paint_statistics.cc's cases, and every
golden's `--dump-ratio` and stats.json to 1e-12, NaN for NaN."""

from __future__ import annotations

import json
import math

import pytest

from paint_goldens import answers, page_of, same
from painter.engine import load, page
from painter.engine.series import Series
from painter.engine.stats import statistics

DRAWN = {n: g for n, g in answers().items() if "error" not in (g["ranges"] or {}) and not (g["ranges"] or {}).get("heatmap")}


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


@pytest.mark.parametrize("name", sorted(DRAWN))
def test_the_ratio_and_the_statistics_are_paints(name):
    golden = DRAWN[name]
    numbers = page.numbers(page_of(golden), load.Reader())
    nan = lambda rows: [[math.nan if v is None else v for v in row] for row in rows]
    ratio = numbers.to_ratio()
    assert all(same(a, b, 1e-12) for a, b in zip(nan(ratio["ratio"]), golden["ratio"]["ratio"]))
    assert all(same(a, b, 1e-12) for a, b in zip(nan(ratio["error"]), golden["ratio"]["error"]))
    got, want = json.loads(numbers.to_stats_json()), golden["stats"]
    assert (got["reference"], len(got["curves"])) == (want["reference"], len(want["curves"]))
    assert same(got["x"], want["x"], 1e-12)
    for a, b in zip(got["curves"], want["curves"]):
        for key, value in b.items():
            if key == "measured":
                assert len(a[key]) == len(value) and all(same(nan([x])[0], y, 1e-12) for x, y in zip(a[key], value))
            elif isinstance(value, bool) or isinstance(value, int):
                assert a[key] == value, key
            else:
                assert same([math.nan if a[key] is None else a[key]], [value], 1e-12), (key, a[key], value)
