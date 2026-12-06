"""A colour scale's range (round 44 P2.1, K11, V557): plot/scale.range_of, R42's worked table and each rule beside it."""

from __future__ import annotations

import math

import pytest

from plot import scale


def at(r: scale.Range, v: float) -> float:
    return (v - r.lo) / (r.hi - r.lo)


@pytest.mark.parametrize("spread, lo, hi, a, b", [(None, 98.14, 98.15, 0.0, 1.0), (0.5, 97.895, 98.395, 0.49, 0.51),
                                                   ("1%", 97.654, 98.636, 0.495, 0.505)])
def test_r42s_worked_table(spread, lo, hi, a, b):
    r = scale.range_of([98.14, 98.15], "loss", spread)
    assert (round(r.lo, 3), round(r.hi, 3)) == (lo, hi)
    assert (round(at(r, 98.14), 3), round(at(r, 98.15), 3)) == (a, b)
    assert r.widened == (spread is not None)


def test_a_widened_scale_says_so_in_the_footers_words():
    assert scale.range_of([98.14, 98.15], "loss", "1%").said == (
        "colour scale widened to its least spread, 0.9815 = 1 % of 98.15; the values span 0.01")
    assert scale.range_of([1.0, 3.0], "loss", "1%") == scale.Range(1.0, 3.0)          # wider than the floor: untouched


def test_each_kind_is_clipped_shifting_while_it_fits():
    loss = scale.range_of([0.0, 0.01], "loss", 0.5)
    assert (loss.lo, loss.hi) == (0.0, 0.5)                                        # never below 0: shifted up
    share = scale.range_of([0.97, 0.99], "share", 0.1)
    assert share.lo == pytest.approx(0.9) and share.hi == 1.0                      # within 0–1: shifted down
    assert (scale.range_of([0.2, 0.3], "share", 3.0).lo, scale.range_of([0.2, 0.3], "share", 3.0).hi) == (0.0, 1.0)
    cost = scale.range_of([0.02, 0.02], "cost")
    assert cost.lo == pytest.approx(0.018) and cost.hi == pytest.approx(0.022)
    value = scale.range_of([-0.01, 0.0], "value", 1.0)
    assert (value.lo, value.hi) == (-0.505, 0.495)                                 # a value: no bound


def test_a_diverging_scale_widens_symmetrically_about_its_centre():
    rho = scale.range_of([0.1, 0.3], "correlation")
    assert (rho.lo, rho.hi) == (-0.3, 0.3) and not rho.widened
    assert (scale.range_of([0.1, 0.12], "correlation", 0.5).lo, scale.range_of([0.1, 0.12], "correlation", 0.5).hi) == (-0.25, 0.25)
    assert (scale.range_of([0.9, 1.0], "correlation", 3.0).lo, scale.range_of([0.9, 1.0], "correlation", 3.0).hi) == (-1.0, 1.0)
    shifted = scale.range_of([5.0, 7.0], "value", centre=4.0)
    assert (shifted.lo, shifted.hi) == (1.0, 7.0)


def test_a_log_scales_percentage_is_a_factor_and_an_absolute_one_is_refused():
    r = scale.range_of([100.0, 100.5], "loss", "10%", log=True)
    assert r.hi / r.lo == pytest.approx(1.1) and math.sqrt(r.lo * r.hi) == pytest.approx(math.sqrt(100 * 100.5))
    assert "a factor 1.1" in r.said
    assert scale.range_of([1.0, 1000.0], "loss", "10%", log=True) == scale.Range(1.0, 1000.0)
    with pytest.raises(ValueError, match="percentage"):
        scale.range_of([1.0, 2.0], "loss", 0.5, log=True)


def test_equal_values_with_no_floor_are_ten_percent_either_way():
    r = scale.range_of([4.0, 4.0], "value")
    assert (r.lo, r.hi) == (pytest.approx(3.6), pytest.approx(4.4)) and r.said == (
        "colour scale widened ±10 %: the values are all 4")
    assert (scale.range_of([0.0], "value").lo, scale.range_of([0.0], "value").hi) == (-1.0, 1.0)
    assert (scale.range_of([0.0], "loss").lo, scale.range_of([0.0], "loss").hi) == (0.0, 2.0)
    assert scale.range_of([0.0, 0.0], "value", "1%").said.endswith("the values are all 0")      # 1 % of 0 widens nothing
    log = scale.range_of([2.0, 2.0], "value", log=True)
    assert (log.lo, log.hi) == (pytest.approx(2 / 1.1), pytest.approx(2.2))


def test_a_shared_scale_is_the_union_then_the_floor():
    panels = [[98.14], [98.15], [math.nan]]
    assert scale.range_of([v for p in panels for v in p], "loss", 0.5) == scale.range_of([98.14, 98.15], "loss", 0.5)


@pytest.mark.parametrize("bad", ["x%", "-1%", -0.5, "1", "%"])
def test_a_spread_is_a_number_or_a_percentage(bad):
    with pytest.raises(ValueError, match="min_spread"):
        scale.spread_of(bad)


def test_off_is_none_false_or_zero_and_no_value_is_zero_to_one():
    assert scale.spread_of(None) is scale.spread_of(False) is scale.spread_of(0) is scale.spread_of("0%") is None
    assert scale.range_of([], "loss") == scale.Range(0.0, 1.0)
    assert scale.range_of([math.nan, -1.0], "loss", log=True) == scale.Range(0.1, 1.0)


# ── its keys (P2.2) ──────────────────────────────────────────────────────────────────────────────

def test_plots_least_spreads_are_off_by_default():
    from runner import plot_style
    base = plot_style.base_style()
    assert base["heat"]["min_spread"] is False and base["curves"]["min_spread"] is False


def test_stats_look_resolves_a_least_spread_per_kind():
    from runner import plot_style
    look = plot_style.stats_look()
    assert [scale.least_of(look, k) for k in scale.KINDS] == ["1%", 0.1, False, 0.05, False]
    assert scale.least_of({"scale": {"min_spread": 0.2, "kind": {"value": {"min_spread": False}}}}, "value") == 0.2


@pytest.mark.parametrize("owner, layer, key", [("plot", {"heat": {"min_spread": "x%"}}, "heat.min_spread"),
                                               ("plot", {"curves": {"min_spread": -1}}, "curves.min_spread"),
                                               ("stats", {"scale": {"kind": {"loss": {"min_spread": "1"}}}},
                                                "scale.kind.loss.min_spread")])
def test_a_spread_not_a_number_or_percentage_is_refused_naming_its_key(owner, layer, key):
    from runner import look
    from runner.errors import HeimdallError
    with pytest.raises(HeimdallError, match=key.replace(".", r"\.")):
        look.check(owner, layer, "here", look.defaults(owner))


def test_a_number_on_a_log_heat_map_is_refused_a_percentage_taken():
    from runner import plot_style
    from runner.errors import HeimdallError
    log = plot_style.merge_style(plot_style.base_style(), {"axes": {"z": {"scale": "log"}}, "heat": {"min_spread": 0.5}})
    with pytest.raises(HeimdallError, match="heat.min_spread"):
        plot_style.check_spreads(log, "here")
    plot_style.check_spreads(plot_style.merge_style(log, {"heat": {"min_spread": "1%"}}), "here")
    plot_style.check_spreads(plot_style.merge_style(plot_style.base_style(), {"heat": {"min_spread": 0.5}}), "here")


# ── the three on it (P2.3) ───────────────────────────────────────────────────────────────────────

def test_a_sweep_of_one_value_is_ten_percent_either_way_and_its_floor_read():
    from plot.mpl import backend
    from runner import plot_style
    style = plot_style.base_style()
    norm, _ = backend._sweep_scale({"values": [2.0], "numeric": True}, style)
    assert (norm.vmin, norm.vmax) == (pytest.approx(1.8), pytest.approx(2.2))            # ±1 before V557
    norm, _ = backend._sweep_scale({"values": [1.0, 2.0], "numeric": True}, style)
    assert (norm.vmin, norm.vmax) == (1.0, 2.0)
    floored = plot_style.merge_style(style, {"curves": {"min_spread": 100.0}})
    norm, _ = backend._sweep_scale({"values": [1.0, 2.0], "numeric": True}, floored)
    assert (norm.vmin, norm.vmax) == (-48.5, 51.5)


def test_a_log_sweeps_absolute_floor_is_refused_naming_the_key():
    from plot.mpl import backend
    from runner import plot_style
    from runner.errors import HeimdallError
    floored = plot_style.merge_style(plot_style.base_style(), {"curves": {"min_spread": 0.5}})
    with pytest.raises(HeimdallError, match="curves.min_spread"):
        backend._sweep_scale({"values": [1.0, 1000.0], "numeric": True}, floored)


def test_the_landscapes_equal_losses_are_ten_percent_either_way():
    from plot.figures import landscape
    norm = landscape._norm([2.0, 2.0])
    assert (norm.vmin, norm.vmax) == (pytest.approx(1.8), pytest.approx(2.2))            # +1 before V557
    assert (landscape._norm([0.5, 3.0]).vmin, landscape._norm([0.5, 3.0]).vmax) == (0.5, 3.0)
