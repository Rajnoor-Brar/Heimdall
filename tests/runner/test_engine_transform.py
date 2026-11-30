"""The engine's void, alignment, normalisation and envelope (round 23 P1.2), as Transform.hh:37-128."""

from __future__ import annotations

import math

import pytest

from paint_goldens import answers, page_of
from plot.engine import load, transform
from plot.engine.series import Series


def s(values, edges=(0.0, 1.0, 2.0, 3.0, 4.0), raw=()):
    return Series(lo=edges[:-1], hi=edges[1:], y=values, err=[0.1] * len(values), err_lo=[0.1] * len(values),
                  err_hi=[0.1] * len(values), raw=raw)


def test_a_bin_empty_in_every_curve_or_sparse_in_any_is_voided_in_all():
    a, b = s([5.0, 0.0, 0.0, 2.0], raw=[50, 0, 0, 20]), s([4.0, 0.0, 3.0, 1.0], raw=[40, 0, 3, 10])
    assert transform.void_mask([a, b], True, 0) == [False, True, False, False]
    assert transform.void_mask([a, b], True, 25) == [False, True, True, True]
    assert transform.void_mask([a, b], False, 0) == []
    voided = transform.apply_void([a, b], [False, True, False, False])
    assert math.isnan(voided[0].y[1]) and voided[0].err[1] == 0.0 and voided[1].y[0] == 4.0


def test_curves_of_different_binnings_void_nothing_and_paint_says_so():
    coarse = s([3.0, 4.0], edges=(0.0, 2.0, 4.0))
    assert transform.void_mask([s([5.0, 0.0, 0.0, 2.0]), coarse], True, 0) == []
    assert "nothing voided" in transform.DIFFERENT_BINNINGS


def test_data_is_cut_to_its_longest_run_of_mc_edges_or_dropped():
    mc = s([1.0, 2.0, 1.5, 1.0])
    kept = transform.align_to(s([1.0, 2.0, 3.0], edges=(0.5, 1.0, 2.0, 3.0)), mc)
    assert kept.lo.tolist() == [1.0, 2.0] and kept.y.tolist() == [2.0, 3.0]
    assert transform.align_to(s([1.0, 2.0], edges=(0.1, 0.9, 1.7)), mc) is None


def test_normalise_is_unit_area_over_the_finite_bins_and_leaves_no_area_alone():
    n = transform.normalise(s([1.0, math.nan, 3.0, 4.0]))
    assert transform.area_of(n) == pytest.approx(1.0) and n.err[0] == pytest.approx(0.1 / 8)
    zero = s([0.0, 0.0, 0.0, 0.0])
    assert transform.normalise(zero) is zero


def test_a_band_is_the_members_min_max_and_another_binning_gives_none():
    band = transform.envelope(s([2.0, 2.0, 2.0, 2.0]), [s([3.0, 1.0, math.nan, 2.0]), s([1.0, 4.0, 2.0, 2.0])])
    assert band.band_lo.tolist()[:2] == [1.0, 1.0] and band.band_hi.tolist()[:2] == [3.0, 4.0]
    assert math.isnan(band.band_lo[2]) and math.isnan(band.band_hi[2])
    assert transform.envelope(s([1.0] * 4), [s([1.0, 1.0], edges=(0.0, 2.0, 4.0))]) is None


@pytest.mark.parametrize("name", [n for n, g in answers().items() if "error" not in (g["ranges"] or {}) and not (g["ranges"] or {}).get("heatmap")])
def test_the_voided_bins_and_the_datas_alignment_are_paints(name):
    from plot.engine import page
    golden = answers()[name]
    numbers = page.numbers(page_of(golden), load.Reader())
    assert [i + 1 for i in numbers.voided] == golden["ranges"]["voided"]
    assert numbers.data_bins == golden["ranges"]["data_bins"]
    if numbers.data_bins:
        assert list(numbers.data_x) == pytest.approx(golden["ranges"]["data_x"], rel=1e-9)
