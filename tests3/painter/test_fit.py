"""Text measured, nothing clipped (round 52 P2, plot/figures/forms/fit.py, doc:plots-style)."""

from __future__ import annotations

import copy

import pytest

from painter.figures.forms import fit
from painter.figures.forms.compose import compose


@pytest.fixture(scope="module")
def look():
    from plots import plot_style
    return plot_style.stats_look()


def _bars(rows):
    return {"composition": "layer", "forms": [{"form": "bars", "encoding": {"row": "name", "length": "score"}}]}, \
        {"": rows}


def test_every_text_takes_its_size_from_the_look(look):
    sized = copy.deepcopy(look)
    sized["layout"]["text"].update(tick=5.5, label=7.25)
    spec, tables = _bars([{"name": "a", "score": 1.0}, {"name": "b", "score": 2.0}])
    spec["forms"][0]["encoding"]["labels"] = {"score": "the score"}
    [out] = compose(spec, tables, sized)
    ax = out.figure.axes[0]
    assert {t.get_fontsize() for t in ax.get_yticklabels() + ax.get_xticklabels()} == {5.5}
    assert ax.xaxis.label.get_fontsize() == 7.25 or ax.yaxis.label.get_fontsize() == 7.25


def test_long_labels_keep_the_plot_its_share_whole_or_wrapped(look):
    long = "a very long observable name that would take most of the page"
    spec, tables = _bars([{"name": f"{long} {k}", "score": float(k)} for k in range(1, 4)])
    [out] = compose(spec, tables, look)
    fig = out.figure
    fig.draw_without_rendering()
    share = fig.axes[0].get_position().width
    assert share >= look["layout"]["plot_share"] - 1e-6
    assert fig.get_size_inches()[0] <= look["layout"]["width_most"] + 1e-9
    shown = [t.get_text() for t in fig.axes[0].get_yticklabels()]
    assert all(t.count("\n") < look["layout"]["wrap"] for t in shown)
    assert not any(n.startswith("text clipped") for n in out.notes)


def test_past_every_rule_a_label_is_cut_and_said(look):
    narrow = copy.deepcopy(look)
    narrow["layout"].update(figure_width=2.0, width_most=2.0, wrap=1)
    spec, tables = _bars([{"name": "word" * 30, "score": 1.0}])
    [out] = compose(spec, tables, narrow)
    [label] = [t.get_text() for t in out.figure.axes[0].get_yticklabels()]
    assert label.endswith(fit.ELLIPSIS) and any("cut" in n for n in out.notes)


def test_a_text_past_the_edge_is_found_and_one_inside_is_not(look):
    from painter.figures import forms
    fig = forms.figure(look, (2.0, 2.0))
    ax = fig.add_subplot()
    ax.text(0.5, 0.5, "inside", transform=ax.transAxes)
    assert fit.clipped(fig) == []
    fig.text(0.9, 0.5, "this runs well past the right edge")
    assert fit.clipped(fig) == ['text clipped: "this runs well past the right edge"']


def test_a_cut_never_leaves_half_a_formula():
    from painter.figures.forms.fit import _shorter
    line = r"NNPDF 4.0 LO, $\hat{p}_{T}^{\mathrm{min}}$"
    out = _shorter(line)
    assert out == "NNPDF 4.0 LO," and out.count("$") % 2 == 0            # the span dropped whole (round 52)
    assert _shorter("abcdef") == "abcd"
