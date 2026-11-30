"""The engine's ranges (round 23 P1.3), as Transform.hh:130-206 and main.cc `limited`."""

from __future__ import annotations

import math

from plot.engine import ranges
from plot.engine.series import Series


def test_roots_choice_and_a_logit_axis_inside_zero_to_one():
    assert ranges.root_range(0.0, 10.0, False) == ranges.YRange(0.0, 10.5, 10.0, True)
    assert ranges.root_range(2.0, 2.0, False).lo == 0.0
    curve = Series(lo=[0.0, 0.5], hi=[0.5, 1.0], y=[0.2, 0.6], err=[0, 0], err_lo=[0, 0], err_hi=[0, 0])
    inside = ranges.inside_logit(ranges.Range(0.0, 1.0), [curve], True)
    assert inside == ranges.Range(0.1, 1 - 0.5 * 0.4)


def test_auto_pads_by_whole_bins_full_is_every_edge_and_a_gutter_widens_both_ways():
    s = Series(lo=[0, 1, 2, 3, 4], hi=[1, 2, 3, 4, 5], y=[0, 0, 2, math.nan, 0], err=[0] * 5, err_lo=[0] * 5, err_hi=[0] * 5)
    assert ranges.auto([s], 0) == ranges.Range(2.0, 3.0) and ranges.auto([s], 1) == ranges.Range(1.0, 4.0)
    assert ranges.auto([s], 9) == ranges.Range(0.0, 5.0) and ranges.full([s]) == ranges.Range(0.0, 5.0)
    assert ranges.x_with_gutter(ranges.Range(0.0, 10.0), 0.2, False) == ranges.Range(-1.0, 11.0)
    wide = ranges.x_with_gutter(ranges.Range(1.0, 100.0), 0.5, True)
    assert math.isclose(wide.lo, 10 ** -0.5) and math.isclose(wide.hi, 10 ** 2.5)


def test_explicit_ends_replace_the_calculated_and_must_leave_a_range():
    assert ranges.limited(0.0, 5.0, None, None, False) == (0.0, 5.0, True)
    assert ranges.limited(0.0, 5.0, None, 3.0, False) == (0.0, 3.0, True)
    assert not ranges.limited(0.0, 5.0, 6.0, None, False)[2]
    assert not ranges.limited(1.0, 5.0, 0.0, None, True)[2]
