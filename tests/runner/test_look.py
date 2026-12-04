"""The looks' vocabulary (round 41 P3, V544): framework/schema/look.toml, each owner's keys and their kinds, the
grammars kept in code, and a style layer checked by it."""

from __future__ import annotations

import pytest

from runner import look, plot_figures, plot_style, schema
from runner.errors import HeimdallError
from runner.sweep_sets import CURVE_FILLS


# ── the vocabulary (P3.1) ───────────────────────────────────────────────────────────────────────────

def test_every_key_of_base_toml_is_a_plot_look_key_and_the_reverse():
    assert set(look.keys("plot")) == set(schema.style_keys())


def test_a_leaf_name_two_owners_use_has_one_kind():
    """S1: one name, one meaning. A leaf (the last part of a dotted key) shared by owners is of one kind in each."""
    kinds: dict[str, dict[str, set]] = {}
    for owner in look.vocabulary()["keys"]:
        for key, spec in look.keys(owner).items():
            kinds.setdefault(key.rpartition(".")[2], {}).setdefault(owner, set()).add(spec["kind"])
    shared = {leaf: by for leaf, by in kinds.items() if len(by) > 1}
    clash = {leaf: by for leaf, by in shared.items() if len(set().union(*by.values())) > 1}
    assert not clash, clash


def test_every_check_a_kind_names_is_a_grammar_in_code():
    named = {k["check"] for k in look.vocabulary()["kinds"].values() if "check" in k}
    assert named <= set(look.CHECKS) and set(look.CHECKS) <= named


def test_the_named_choices_are_the_code_s_where_others_read_them():
    """legend.position's, the axes' scales' and curves.fill's choices are also read as constants: one list."""
    choices = look.choices("plot")
    assert choices["legend.position"] == plot_figures.LEGENDS
    assert choices["axes.x.scale"] == choices["axes.y.scale"] == plot_figures.AXIS_SCALES
    assert choices["curves.fill"] == CURVE_FILLS
    assert tuple(look.vocabulary()["kinds"]["lines"]["names"]) == plot_figures.CURVE_LINES
    assert plot_figures.STYLE_CHOICES == choices and plot_figures.STYLE_RANGES == look.ranges("plot")


def test_a_check_that_names_no_grammar_is_refused_when_read(monkeypatch, tmp_path):
    vocabulary = tmp_path / "framework" / "schema"
    vocabulary.mkdir(parents=True)
    (vocabulary / "look.toml").write_text('[kinds.odd]\ntype = "str"\ncheck = "tickz"\n', encoding="utf-8")
    monkeypatch.setattr(look, "heimdall_root", lambda: tmp_path)
    look.vocabulary.cache_clear()
    try:
        with pytest.raises(HeimdallError, match="names the check 'tickz', which is none") as caught:
            look.vocabulary()
        assert "ticks" in caught.value.hint
    finally:
        look.vocabulary.cache_clear()


@pytest.mark.parametrize("layer, words", [
    ({"curves": {"width": "thick"}}, "is not of the kind base.toml gives it (0.8)"),
    ({"axes": {"frame_width": 0}}, "must be above 0 points"),
    ({"curves": {"alpha": 1.5}}, "must be from 0 to 1"),
    ({"output": {"font": "comic"}}, "must be one of palatino, serif, sans, mono, not 'comic'"),
    ({"curves": {"lines": ["wavy"]}}, "takes solid, dashed, dashdot, dotted"),
    ({"axes": {"x": {"ticks": 5}}}, "is not \"auto\", { count = N }"),
    ({"legend": {"header_gap": -1}}, "is not of the kind"),
    ({"curvs": {}}, "the style has no key 'curvs'"),
])
def test_a_layer_is_refused_in_the_style_s_words(layer, words):
    with pytest.raises(HeimdallError, match=__import__("re").escape(words)):
        plot_style.check_style(layer, "w")


def test_auto_and_default_are_taken_where_they_are():
    plot_style.check_style({"legend": {"header_gap": "auto"}, "output": {"aspect": "auto", "dpi": "default"}}, "w")
