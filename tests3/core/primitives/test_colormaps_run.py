"""The colour maps (design plan 21): one registry, every map from a TOML file or matplotlib, no map in Python."""

from __future__ import annotations

from pathlib import Path

import pytest

from plots import plot_style
from core.primitives.errors import HeimdallError

FRAMEWORK = Path(__file__).resolve().parents[3] / "framework"


def test_a_style_layers_maps_are_named_by_its_keys_and_checked():
    style = plot_style.style_of({"colormaps": {"ember": ["#ffffff", "#7f0000"]}, "heat": {"map": "ember_r"}})
    plot_style.check_maps(style, "here")
    assert plot_style.colormap_of(style, "heat.map")(1.0)[:3] == (1.0, 1.0, 1.0)
    plot_style.check_style({"colormaps": {"ember": ["#ffffff", "#7f0000"]}, "heat": {"map": "ember"}}, "here")
    plot_style.check_style({"heat": {"map": "ember"}}, "here")           # another layer may name it: the merge says
    with pytest.raises(HeimdallError, match="is not a colour map"):
        plot_style.check_maps(plot_style.style_of({"heat": {"map": "ember"}}), "here")
    with pytest.raises(HeimdallError, match="is crameri's already"):
        plot_style.check_style({"colormaps": {"batlow": ["#ffffff", "#000000"]}}, "here")
    with pytest.raises(HeimdallError, match="reverse of another"):
        plot_style.check_style({"colormaps": {"mine_r": ["#ffffff", "#000000"]}}, "here")
    with pytest.raises(HeimdallError, match="at least two"):
        plot_style.check_style({"curves": {"colormap": ["#ffffff"]}}, "here")


@pytest.mark.parametrize("value, ok", [([0.0, 1.0], True), ([0.1, 0.85], True), ([0.5, 0.5], False),
                                       ([0.0, 1.2], False), ([0.2], False)])
def test_colormap_range_is_a_part_of_the_map(value, ok):
    if ok:
        plot_style.check_style({"curves": {"colormap_range": value}}, "here")
    else:
        with pytest.raises(HeimdallError):
            plot_style.check_style({"curves": {"colormap_range": value}}, "here")


def test_a_configs_plot_colormaps_is_a_style_layer():
    """[plot.colormaps] passes the schema (plot_style checks it) and is a look key of [plot], not the runner's."""
    from core.errand import schema
    plot = {"colormaps": {"ember": ["#ffffff", "#7f0000"]}, "heat": {"map": "ember"}}
    assert plot_style.look_of(plot)["colormaps"] == plot["colormaps"]
    schema.walk_page(plot, "here", ())
