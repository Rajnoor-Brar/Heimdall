"""The engine's page (round 23 P1.7): every golden's page in, Paint's files out, field for field."""

from __future__ import annotations

import json

import pytest

from paint_goldens import answers, array, page_of, same
from plot.engine import load, page
from runner.errors import HeimdallError

ALL = answers()


def test_a_heat_map_is_said_as_paint_says_it_and_refused_as_paint_refuses_it():
    """Round 23 P2.4: heatmapRefusal's words; the shown range each end widened to the whole bin holding it."""
    for name in ("heat", "heat_ranged", "heat_wide"):
        numbers = page.numbers(page_of(ALL[name]), load.Reader())
        assert numbers.heatmap and numbers.to_ranges_json() == '{"heatmap": true}' == json.dumps(ALL[name]["ranges"])
        assert ALL[name]["drawn"]["code"] == 0
    shown = page.numbers(page_of(ALL["heat_ranged"]), load.Reader())          # x [0.5, 2.5], y ["default", 2]
    assert (shown.x.lo, shown.x.hi, shown.y.lo, shown.y.hi) == (0.0, 3.0, 0.0, 2.0)
    wide = page.numbers(page_of(ALL["heat_wide"]), load.Reader())             # x [-3, 10]: within the object
    assert (wide.x.lo, wide.x.hi) == (0.0, 4.0)
    with pytest.raises(HeimdallError) as refused:
        page.numbers(page_of(ALL["heat_refused"]), load.Reader())
    assert "error: " + refused.value.message == ALL["heat_refused"]["drawn"]["error"]


def test_the_files_hold_paints_fields_and_paints_numbers():
    """ranges.json: Paint's keys, its flags and voids exactly, its numbers to 1e-9 (both written at 10 digits); a NaN
    Paint printed as `-nan` (not JSON) the engine writes null."""
    for name, golden in ALL.items():
        want = golden["ranges"] or {}
        if "error" in want or want.get("heatmap"):
            continue
        got = json.loads(page.numbers(page_of(golden), load.Reader()).to_ranges_json())
        assert set(got) == set(want) - {"raw"}, name
        for key in ("voided", "data_bins", "x_tool", "y_tool"):
            assert got[key] == want[key], (name, key)
        if golden["style"].get("legend", {}).get("position") != "best":
            assert got["legend"] == want["legend"], name
        for key in ("x", "y", "data_x", "largest"):
            assert same(array(got[key] if key != "largest" else [got[key]]),
                        want[key] if key != "largest" else [want[key]], 1e-9), (name, key)


def test_the_method_names_each_choice():
    numbers = page.numbers(page_of(ALL["legacy_d01"]), load.Reader())
    assert numbers.method["void"]["voided"] == ALL["legacy_d01"]["ranges"]["voided"]
    assert numbers.method["align"] == "kept" and numbers.method["x"]["rule"] == "auto_range"
    assert page.numbers(page_of(ALL["data_trimmed"]), load.Reader()).method["align"] == "trimmed"
    assert numbers.method["legend"] == {"position": "auto", "placed": ALL["legacy_d01"]["ranges"]["legend"]}
    dropped = page.numbers(page_of(ALL["data_dropped"]), load.Reader())
    assert dropped.method["align"] == "dropped" and "no reference bin lines up with the MC binning; data dropped" in dropped.warnings


def test_a_nan_paint_printed_is_null():
    numbers = page.numbers(page_of(ALL["zero_mc_log_y_gutter"]), load.Reader())
    assert json.loads(numbers.to_ranges_json())["y"] == [0, None]


def _discrete_file(where, name, axis, values):
    yoda = pytest.importorskip("yoda")
    h = yoda.BinnedHisto1D(list(axis), "/d")
    for edge, value in zip(axis, values):
        h.fill(edge, value)
    target = where / f"{name}.yoda"
    yoda.write([h], str(target))
    return str(target)


def _discrete_page(curves, data=None, **settings):
    from types import SimpleNamespace
    document = {"page": {"name": "p", **settings}, "curve": [{"yoda": c, "path": "/d", "label": ""} for c in curves]}
    if data:
        document["data"] = {"yoda": data, "path": "/d", "label": "data"}
    return SimpleNamespace(name="p", document=document, style={})


def test_categorical_data_aligns_by_name_and_its_ratio_is_per_category(scratch):
    """Round 27 P5a.3: data whose names are in another order, one the MC lacks, one it has not, sits at the MC's
    places by name; the ratio is per category."""
    mc = _discrete_file(scratch, "mc", ["pp", "pA", "AA"], [2.0, 4.0, 8.0])
    data = _discrete_file(scratch, "data", ["AA", "Xe", "pp"], [4.0, 9.0, 1.0])
    numbers = page.numbers(_discrete_page([mc], data), load.Reader())
    assert numbers.data.categories == ("pp", "AA") and numbers.data.lo.tolist() == [-0.5, 1.5]
    assert numbers.data.y.tolist() == [1.0, 4.0] and numbers.ratios[0].y.tolist() == [2.0, 2.0]
    assert numbers.method["align"] == "trimmed" and numbers.method["categories"] == ["pp", "pA", "AA"]


def test_categories_name_a_numeric_objects_bins_and_are_refused_when_the_count_differs():
    """axes.x.categories names a numeric object's bins in order, bin i at i ± ½; a count that differs is refused."""
    golden = page_of(ALL["void_empty"])
    bins = len(page.numbers(golden, load.Reader()).curves[0])
    golden.document["page"]["categories"] = [f"c{i}" for i in range(bins)]
    named = page.numbers(golden, load.Reader())
    assert named.curves[0].categories == tuple(f"c{i}" for i in range(bins))
    assert named.curves[0].lo.tolist() == [i - 0.5 for i in range(bins)]
    golden.document["page"]["categories"] = ["one"]
    with pytest.raises(HeimdallError, match=f"names 1 bins; the curve has {bins}"):
        page.numbers(golden, load.Reader())


@pytest.mark.parametrize("key, value", [("x_range", [0, 1]), ("x_gutter", 0.1)])
def test_a_categorical_axis_refuses_a_number_range_and_a_gutter(scratch, key, value):
    mc = _discrete_file(scratch, "mc", ["a", "b"], [1.0, 2.0])
    with pytest.raises(HeimdallError, match="refused on a categorical x axis"):
        page.numbers(_discrete_page([mc], **{key: value}), load.Reader())


def test_a_categorical_axis_refuses_a_log_x_asked_and_draws_the_plots_own_linear(scratch):
    mc = _discrete_file(scratch, "mc", ["a", "b"], [1.0, 2.0])
    asked = _discrete_page([mc])
    asked.style = {"axes": {"x": {"scale": "log"}}}
    with pytest.raises(HeimdallError, match="drawn linear"):
        page.numbers(asked, load.Reader())
    own = page.numbers(_discrete_page([mc], logx=True), load.Reader())
    assert not own.logx and page.CATEGORIES_LINEAR in own.warnings


def test_a_stack_sums_the_curves_in_order_and_measures_its_total(scratch):
    """Round 28 P5b.3: curves.stack: each curve the sum of those up to it, errors in quadrature; the top one, the total,
    is what the ratio and the statistics take."""
    a = _discrete_file(scratch, "a", ["x", "y"], [1.0, 2.0])
    b = _discrete_file(scratch, "b", ["x", "y"], [3.0, 4.0])
    data = _discrete_file(scratch, "data", ["x", "y"], [4.0, 6.0])
    stacked = _discrete_page([a, b], data)
    stacked.style = {"curves": {"stack": True}}
    numbers = page.numbers(stacked, load.Reader())
    assert numbers.curves[0].y.tolist() == [1.0, 2.0] and numbers.curves[1].y.tolist() == [4.0, 6.0]
    assert numbers.curves[1].err.tolist() == pytest.approx([(1 + 9) ** 0.5, (4 + 16) ** 0.5])
    assert numbers.ratios[1].y.tolist() == [1.0, 1.0] and numbers.statistics[1].chi2 == 0.0
    assert numbers.method["stack"] is True
    alone = page.numbers(_discrete_page([a, b], data), load.Reader())
    assert alone.curves[1].y.tolist() == [3.0, 4.0] and alone.method["stack"] is False


def test_a_stack_of_curves_on_different_bins_is_refused(scratch):
    a = _discrete_file(scratch, "a", ["x", "y"], [1.0, 2.0])
    b = _discrete_file(scratch, "b", ["x", "y", "z"], [3.0, 4.0, 5.0])
    stacked = _discrete_page([a, b])
    stacked.style = {"curves": {"stack": True}}
    with pytest.raises(HeimdallError, match="curves.stack needs the curves on one binning"):
        page.numbers(stacked, load.Reader())
