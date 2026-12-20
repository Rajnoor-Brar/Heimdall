"""The engine's symlog and logit (round 23 P1.4): the deleted tests/cxx/test_paint_scale.cc's cases, ticks aside
(matplotlib's)."""

from __future__ import annotations

import math

import pytest

from painter.engine import scales
from painter.engine.series import Series


def near(a, b, tolerance=1e-12):
    return abs(a - b) <= tolerance * max(1.0, abs(b))


def test_symlog_and_logit_round_trip_as_matplotlibs_transforms():
    v = -1e6
    while v <= 1e6:
        assert near(scales.symexp(scales.symlog(v, 1.0), 1.0), v)
        v += 1e-3 if v == 0 else abs(v) * 0.37 + 0.01
    for v in (-5.0, -1.0, -0.5, 0.0, 0.25, 1.0, 3.0, 1e3):
        assert near(scales.symexp(scales.symlog(v, 2.5), 2.5), v)
    assert near(scales.symlog(1.0, 1.0), 1 / 0.9) and near(scales.symlog(10.0, 1.0), 1 / 0.9 + 1)
    assert near(scales.symlog(-100.0, 1.0), -(1 / 0.9 + 2))
    v = 1e-6
    while v < 1 - 1e-6:
        assert near(scales.expit(scales.logit(v)), v, 1e-9)
        v = v * 1.7 if v < 0.5 else 1 - (1 - v) / 1.7
    assert near(scales.logit(0.5), 0.0) and near(scales.logit(0.9), math.log10(9.0))


def test_a_series_scaled_has_its_errors_each_way_and_a_logit_value_outside_is_void():
    symlog, logit = scales.Scale("symlog", 1.0), scales.Scale("logit", 1.0)
    one = Series(lo=[0.0], hi=[1.0], y=[100.0], err=[10.0], err_lo=[10.0], err_hi=[10.0])
    t = scales.scaled(one, scales.Scale(), symlog)
    assert near(t.y[0], scales.symlog(100, 1)) and near(t.err[0], t.y[0] - scales.symlog(90, 1))
    assert near(t.err_hi[0], scales.symlog(110, 1) - t.y[0])
    assert math.isnan(scales.scaled(one.but(y=[1.5]), scales.Scale(), logit).y[0])


@pytest.mark.parametrize("style, log, kind", [("auto", True, "log"), ("auto", False, "linear"), ("symlog", True, "symlog")])
def test_auto_is_the_pages_log_flag(style, log, kind):
    assert scales.scale_of(style, log, 1.0).kind == kind
