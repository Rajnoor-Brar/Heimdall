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
