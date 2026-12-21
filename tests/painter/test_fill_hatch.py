"""Fills' hatching (round 47): a hatch's own colour, alpha and width; a solid fill under a hatch; the shading between
two curves and the error bands drawn as a fill is. Checked where the config is read, then read back from the drawn
figure's collections and legend."""

from __future__ import annotations

import matplotlib.colors as mc
import pytest

from helpers import parse, raw
from plots import plot_checks
from core.primitives.errors import HeimdallError
from core.errand.sweep_sets import check_curve_style, fill_style_ok
from test_mpl_drawing import _fills_of, curve, histogram, page

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")


# ── the keys ─────────────────────────────────────────────────────────────────────────────────────

def test_check_a_fill_style_takes_solid_under_a_hatch():
    assert all(fill_style_ok(v) for v in ("solid", "outline", "hatch://", "solid+hatch:x", "solid+hatch:/\\"))
    assert not any(fill_style_ok(v) for v in ("solid+hatch:", "solid+outline", "hatch:q", "outline+hatch:x", 3))


def test_check_a_curve_style_takes_a_hatchs_colour_alpha_and_width():
    check_curve_style({"fill_style": "solid+hatch:x", "hatch_colour": "#112233", "hatch_alpha": 0.5, "hatch_width": 2.0}, "s")
    for key, wrong in (("hatch_colour", "red"), ("hatch_alpha", 1.5), ("hatch_width", 0), ("hatch_width", "thick")):
        with pytest.raises(HeimdallError, match=f"style {key}"):
            check_curve_style({key: wrong}, "s")


def test_check_plot_curves_takes_a_hatch_width_and_a_band_style(scratch):
    plot_checks.validate(parse(raw(plot={"curves": {"hatch_width": 2.5, "band_style": "solid+hatch:x"}}), scratch))
    for key, wrong in (("hatch_width", -1), ("band_style", "stripes")):
        with pytest.raises(HeimdallError, match=f"curves.{key}"):
            plot_checks.validate(parse(raw(plot={"curves": {key: wrong}}), scratch))


def test_check_a_between_entry_takes_a_fill_style_and_its_hatch(scratch):
    entry = {"from": {"pdf": "MSTW08lo"}, "to": {"pdf": "NNPDF23lo"}, "fill_style": "hatch:x", "hatch_colour": "#112233",
             "hatch_alpha": 0.4, "hatch_width": 2.0}
    plot_checks.validate(parse(raw(errand__cfgs__one__sweeps=["pdf"], plot={"curves": {"between": [entry]}}), scratch))
    for key, wrong in (("fill_style", "stripes"), ("hatch_colour", "red"), ("hatch_alpha", 2), ("hatch_width", 0)):
        with pytest.raises(HeimdallError, match=key):
            plot_checks.validate(parse(raw(errand__cfgs__one__sweeps=["pdf"],
                                           plot={"curves": {"between": [{**entry, key: wrong}]}}), scratch))


# ── the drawing ──────────────────────────────────────────────────────────────────────────────────

def _drawn(scratch, monkeypatch, name: str, curves: list, style: dict, between: list | None = None):
    """The page drawn by mpl: its figure."""
    from plots import plot_figures
    made = page(scratch, name, curves, style={"legend": {"position": "top-right"}, **style})
    if between is not None:
        made.document["fill_between"] = between
    backend, figures = plot_figures.mpl(), []
    real = backend._figure
    monkeypatch.setattr(backend, "_figure", lambda *args: figures.append(real(*args)) or figures[-1])
    backend._page(made, {})
    return figures[0]


def _legend_patches(fig):
    """The boxes the legend draws, each layer of a tuple's (`legend_handles` keeps a tuple's first alone)."""
    from matplotlib.patches import Rectangle
    fig.canvas.draw()
    box = fig.axes[0].get_legend()
    return [r for r in box.findobj(Rectangle) if r is not box.legendPatch]


def test_a_hatch_takes_its_own_colour_alpha_and_width(scratch, monkeypatch):
    a = histogram(scratch, "ha", [4.0, 3.0, 2.0, 1.0])
    look = {"colour": "#ff0000", "fill_style": "hatch:x", "hatch_colour": "#00ff00", "hatch_alpha": 0.4, "hatch_width": 3.0}
    fig = _drawn(scratch, monkeypatch, "hown", [curve(a, "a", style=look)], {"curves": {"fill": "zero"}})
    (hatched,) = _fills_of(fig)
    assert hatched.get_hatch() == "x" and mc.to_hex(hatched.get_hatchcolor()[0]) == "#00ff00"
    assert hatched.get_hatch_linewidth() == 3.0 and hatched.get_alpha() == 0.4
    (box,) = _legend_patches(fig)
    assert box.get_hatch() == "x" and box.get_hatch_linewidth() == 3.0


def test_a_hatch_left_alone_is_the_fills_colour_the_lines_alpha_and_curves_hatch_width(scratch, monkeypatch):
    a = histogram(scratch, "hb", [4.0, 3.0, 2.0, 1.0])
    fig = _drawn(scratch, monkeypatch, "hdef", [curve(a, "a", style={"colour": "#ff0000", "alpha": 0.7})],
                 {"curves": {"fill": "zero", "fill_style": "hatch://", "hatch_width": 2.0}})
    (hatched,) = _fills_of(fig)
    assert mc.to_hex(hatched.get_hatchcolor()[0]) == "#ff0000" and hatched.get_alpha() == 0.7
    assert hatched.get_hatch_linewidth() == 2.0


def test_solid_under_a_hatch_draws_both_and_a_legend_box_of_both(scratch, monkeypatch):
    a = histogram(scratch, "hc", [4.0, 3.0, 2.0, 1.0])
    look = {"colour": "#0000ff", "fill_style": "solid+hatch:/", "hatch_colour": "#000000", "fill_alpha": 0.3}
    fig = _drawn(scratch, monkeypatch, "hboth", [curve(a, "a", style=look)], {"curves": {"fill": "zero"}})
    solid, hatched = _fills_of(fig)
    assert mc.to_hex(solid.get_facecolor()[0]) == "#0000ff" and solid.get_alpha() == 0.3 and not solid.get_hatch()
    assert hatched.get_hatch() == "/" and mc.to_hex(hatched.get_hatchcolor()[0]) == "#000000"
    assert [bool(p.get_hatch()) for p in _legend_patches(fig)] == [False, True]          # the two overlaid


def test_a_between_shading_is_drawn_as_its_fill_style_says(scratch, monkeypatch):
    a = histogram(scratch, "bu", [4.0, 3.0, 2.0, 1.0])
    b = histogram(scratch, "bd", [2.0, 1.0, 1.0, 0.5])
    between = [{"from": 0, "to": 1, "colour": "#ff0000", "label": "spread", "fill_style": "solid+hatch:x",
                "hatch_colour": "#0000ff", "hatch_alpha": 0.6, "hatch_width": 1.5}]
    fig = _drawn(scratch, monkeypatch, "hbet", [curve(a, "a"), curve(b, "b")], {"curves": {"errors": "none"}}, between)
    solid, hatched = _fills_of(fig)
    assert mc.to_hex(solid.get_facecolor()[0]) == "#ff0000" and not solid.get_hatch()
    assert hatched.get_hatch() == "x" and mc.to_hex(hatched.get_hatchcolor()[0]) == "#0000ff"
    assert hatched.get_alpha() == 0.6 and hatched.get_hatch_linewidth() == 1.5
    assert [bool(p.get_hatch()) for p in _legend_patches(fig)] == [False, True]


def test_a_band_is_drawn_as_curves_band_style_says(scratch, monkeypatch):
    a = histogram(scratch, "ba", [4.0, 3.0, 2.0, 1.0])
    fig = _drawn(scratch, monkeypatch, "hband", [curve(a, "a", style={"colour": "#ff0000"})],
                 {"curves": {"errors": "band", "band_style": "hatch:\\\\", "hatch_width": 2.0}})
    (band,) = _fills_of(fig)
    assert band.get_hatch() == "\\\\" and mc.to_hex(band.get_hatchcolor()[0]) == "#ff0000"
    assert band.get_hatch_linewidth() == 2.0


def test_a_solid_band_and_fill_are_as_before(scratch, monkeypatch):
    """The defaults draw what they drew: one solid collection each, no hatch."""
    a = histogram(scratch, "bs", [4.0, 3.0, 2.0, 1.0])
    fig = _drawn(scratch, monkeypatch, "hsolid", [curve(a, "a", style={"colour": "#ff0000"})],
                 {"curves": {"errors": "band", "fill": "zero"}})
    assert [bool(c.get_hatch()) for c in _fills_of(fig)] == [False, False]
