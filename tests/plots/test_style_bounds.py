"""The style values no drawing can use are refused at `check`, naming their key (Paint refused them at its
drawing; since round 24 matplotlib draws, and nothing else would)."""

from __future__ import annotations

import pytest

from plots import plot_style
from core.primitives.errors import HeimdallError


@pytest.mark.parametrize("layer, key", [
    ({"axes": {"frame_width": 0}}, "axes.frame_width"),
    ({"axes": {"frame_width": -0.5}}, "axes.frame_width"),
    ({"output": {"dpi": 0}}, "output.dpi"),
    ({"output": {"size": [0, 4.0]}}, "output.size"),
    ({"output": {"size": [4.0, -1]}}, "output.size"),
    ({"ratio": {"heights": [2.0, 0]}}, "ratio.heights"),
    ({"ratio": {"gap": -1.0}}, "ratio.gap"),
])
def test_a_value_no_drawing_can_use_is_refused_naming_its_key(layer, key):
    with pytest.raises(HeimdallError, match=rf"style '{key}'"):
        plot_style.check_style(layer, "here")


def test_the_bounds_take_their_edges_and_the_defaults():
    plot_style.check_style({"ratio": {"gap": 0.0, "heights": [3, 1]}, "output": {"size": [4.0, "auto"], "dpi": 72},
                            "axes": {"frame_width": 0.1}}, "here")
    import copy
    base = copy.deepcopy(plot_style.base_style())                          # all a style may set: base.toml's own out
    for dotted in plot_style.BASE_ONLY:
        *parents, last = dotted.split(".")
        table = base
        for part in parents:
            table = table[part]
        table.pop(last)
    plot_style.check_style(base, "here")
