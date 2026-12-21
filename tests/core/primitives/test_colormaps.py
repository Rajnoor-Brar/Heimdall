"""The colour maps (design plan 21): one registry, every map from a TOML file or matplotlib, no map in Python."""

from __future__ import annotations

import ast
import re
import tomllib
from pathlib import Path

import pytest

from core.primitives import colormaps
from core.primitives.errors import HeimdallError

FRAMEWORK = Path(__file__).resolve().parents[3] / "framework"


def test_the_shipped_files_hold_matplotlibs_names_crameris_tables_and_heimdalls_own():
    shipped = colormaps.shipped()
    assert shipped["matplotlib"].keys() == set(colormaps.matplotlib_names()), "run `make colormaps`"
    assert {"batlow", "lajolla", "lapaz", "vik", "roma", "romaO"} <= shipped["crameri"].keys()
    assert {"berlin", "managua", "vanimo"} <= shipped["matplotlib"].keys()        # Crameri's, in matplotlib since 3.10
    assert all(len(stops) == 256 for stops in shipped["crameri"].values())
    assert {"report_scale", "report_ratio"} <= shipped["heimdall"].keys()
    names = [n for source in shipped.values() for n in source]
    assert len(names) == len(set(names)), "a name in two sources"


def test_crameris_tables_are_his_colours():
    """Two ends of batlow, as Scientific colour maps 8.0 publishes them (batlow.txt's first and last rows, as #rrggbb)."""
    batlow = colormaps.shipped()["crameri"]["batlow"]
    assert (batlow[0], batlow[-1]) == ("#011959", "#faccfa")


def test_a_name_with_r_is_its_reverse_and_stops_are_placed():
    assert colormaps.stops("batlow_r")[0] == (0.0, "#faccfa") and colormaps.stops("batlow_r")[-1] == (1.0, "#011959")
    assert colormaps.stops_of(["#ff0000", {"0.3": "#ff2200"}, "#ff7700"], "x") == [
        (0.0, "#ff0000"), (0.3, "#ff2200"), (1.0, "#ff7700")]
    placed = colormaps.stops_of(["#000000", "#444444", {"0.8": "#ff0000"}, "#ffffff"], "x")
    assert [p for p, _ in placed] == pytest.approx([0.0, 0.4, 0.8, 1.0])
    assert colormaps.stops("viridis") is None                      # matplotlib's own


def test_each_kind_resolves_to_a_matplotlib_colour_map():
    import matplotlib as mpl
    assert colormaps.colormap("magma").name == "magma" and colormaps.colormap("magma")(0.5) == mpl.colormaps["magma"](0.5)
    assert colormaps.colormap("batlow").N == 256 and colormaps.colormap("vik_r")(0.0) == colormaps.colormap("vik")(1.0)
    mine = colormaps.colormap(["#ff0000", {"0.5": "#00ff00"}, "#0000ff"])
    assert mine(0.0)[:3] == (1.0, 0.0, 0.0) and mine(1.0)[:3] == (0.0, 0.0, 1.0)
    user = {"ember": ["#ffffff", "#7f0000"]}
    assert colormaps.colormap("ember_r", user)(0.0)[:3] == pytest.approx((127 / 255, 0.0, 0.0))


def test_sample_is_exact_between_two_stops():
    """The report's shades as before plan 21: a linear mix of two stops, not matplotlib's 256-entry table."""
    assert colormaps.sample(["#000000", "#ffffff"], 0.3) == pytest.approx((0.3, 0.3, 0.3))
    assert colormaps.sample("report_ratio", 0.5) == colormaps.rgb("#f0f0ee")


@pytest.mark.parametrize("value, said", [
    (["#ffffff"], "at least two"),
    ("#ffffff", "is not a colour map"),
    (["#ffffff", "white"], "'white' is not a colour"),
    (["#ffffff", {"1.5": "#000000"}, "#000000"], "is not from 0 to 1"),
    (["#ffffff", {"0.6": "#000000"}, {"0.3": "#ff0000"}], "positions fall"),
    (["#ffffff", {"0": {"3": "#ff2200"}}, "#000000"], "must be quoted"),          # TOML's {0.3 = …}
    (["#ffffff", {"x": "#000000"}], "is not a number"),
    ("pastels", "is not a colour map"),
])
def test_a_bad_map_is_refused_naming_its_key(value, said):
    with pytest.raises(HeimdallError, match=re.escape(said)):
        colormaps.check("heat.map", value, "here")


def test_tomls_unquoted_position_is_the_dotted_key_the_refusal_names():
    parsed = tomllib.loads('map = ["#ff0000", {0.3 = "#ff2200"}, "#ff7700"]')["map"]
    with pytest.raises(HeimdallError, match="must be quoted"):
        colormaps.stops_of(parsed, "heat.map")


def test_stats_landscape_map_is_checked_by_the_schema():
    from core.errand import schema
    entry = schema.keys("stats")["landscape_map"]
    schema.check_value("landscape_map", "batlow_r", entry, "here")
    schema.check_value("landscape_map", ["#ffffff", {"0.4": "#ff8800"}, "#000000"], entry, "here")
    with pytest.raises(HeimdallError, match="is not a colour map"):
        schema.check_value("landscape_map", "pastels", entry, "here")
    assert entry["default"] == "default"                     # the look's file owns the map's default
    schema.check_value("landscape_map", "default", entry, "here")


def test_no_colour_map_is_named_in_the_drawing_code():
    """Every map's name is a TOML file's or matplotlib's: no string that is a shipped map's name in the drawing code
    (framework/plot/, and the runner's colour and style modules; a word such as "flag" elsewhere is not a map)."""
    names = {n for source in colormaps.shipped().values() for n in source if len(n) > 3}
    names |= {f"{n}_r" for n in names}
    found = []
    drawing = [FRAMEWORK / name for name in ("core/primitives/colormaps.py", "core/primitives/palettes.py",
               "plots/plot_style.py", "plots/plot_figures.py", "plots/statstable.py", "plots/measure.py")]
    for path in sorted([*drawing, *FRAMEWORK.glob("painter/**/*.py")]):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in names:
                found.append(f"{path.relative_to(FRAMEWORK)}:{node.lineno}: {node.value}")
    assert not found, "colour maps named in the code:\n  " + "\n  ".join(found)
