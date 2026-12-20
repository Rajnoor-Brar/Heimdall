"""The looks' vocabulary (round 41 P3, V544): framework/schema/look.toml, each owner's keys and their kinds, the
grammars kept in code, and a style layer checked by it."""

from __future__ import annotations

from pathlib import Path

import pytest

from plots import look
from plots import plot_figures
from plots import plot_style
from core.errand import schema
from core.primitives.errors import HeimdallError
from core.errand.sweep_sets import CURVE_FILLS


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
    vocabulary = tmp_path / "framework3" / "schemas"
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


def test_the_density_choices_are_the_levels_documents_toml_sets():
    from documents import tex
    assert look.choices("stats")["summary.density"] == tuple(tex.DENSITY)


# ── resolve, the [stats] branch, [stats] formats (P3.2) ──────────────────────────────────────────────

def test_resolve_is_the_owners_defaults_with_each_layer_over_them():
    plain = look.resolve("stats")
    assert plain == look.defaults("stats") and plain["colours"]["ink"] == "#0b0b0b"
    over = look.resolve("stats", {"colours": {"ink": "#101010"}}, {"colours": {"ink": "#202020"}, "page": {"body": "default"}})
    assert over["colours"]["ink"] == "#202020" and over["page"]["body"] == plain["page"]["body"]
    with pytest.raises(HeimdallError, match="style 'colours.ink' = 'black' is not a colour"):
        look.resolve("stats", {"colours": {"ink": "black"}})
    with pytest.raises(HeimdallError, match="the style has no key 'colours.inc'") as caught:
        look.resolve("stats", {"colours": {"inc": "#000000"}})
    assert "ink" in caught.value.hint


def test_resolve_plot_is_style_of_unchanged():
    layer = {"legend": {"gap": 7.0}, "axes": {"x": {"ticks": {"count": 4}}}}
    assert plot_style.style_of(layer) == plot_style.merge_style(plot_style.base_style(), layer)


@pytest.fixture
def house(tmp_path, monkeypatch):
    """A work dir of the test's own, its style.toml written by the test (never a real one)."""
    from core.primitives import paths
    monkeypatch.setattr(paths, "find_work", lambda: tmp_path)
    return tmp_path / "style.toml"


def test_branch_a_style_tomls_stats_table_is_stats_and_the_rest_plots(house):
    house.write_text('[legend]\ngap = 7.5\n\n[stats.colours]\nink = "#123456"\n', encoding="utf-8")
    plot_house = plot_style.house_style()
    assert plot_house == {"legend": {"gap": 7.5}}
    assert plot_style.house_stats() == {"colours": {"ink": "#123456"}}
    assert plot_style.stats_look()["colours"]["ink"] == "#123456"
    assert plot_style.style_of(plot_house)["legend"]["gap"] == 7.5 and "colours" not in plot_style.style_of(plot_house)


def test_branch_a_bad_stats_key_is_refused_naming_its_branch(house):
    house.write_text('[stats.colours]\nink = "dark"\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="is not a colour") as caught:
        plot_style.house_stats()
    assert caught.value.where.endswith("style.toml: [stats]")
    house.write_text('[stats]\ncolours = "dark"\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="must be a table"):
        plot_style.house_stats()


def test_branch_the_errands_look_keys_are_stats_last_layer(house):
    house.write_text('[stats.landscape]\nmap = "magma"\n', encoding="utf-8")
    assert plot_style.stats_look({})["landscape"]["map"] == "magma"
    assert plot_style.stats_look({"landscape_map": "default"})["landscape"]["map"] == "magma"
    got = plot_style.stats_look({"landscape_map": "cividis", "summary": {"density": "roomy"}})
    assert got["landscape"]["map"] == "cividis" and got["summary"]["density"] == "roomy"


def test_layout_a_house_sets_the_views_sizes_and_a_wrong_kind_is_refused(house):
    """[stats.layout] in a house style.toml sizes every view (round 52 P1.2); a size that is no length is refused."""
    house.write_text('[stats.layout]\nfigure_width = 9.0\n\n[stats.layout.text]\ncell = 8.0\n', encoding="utf-8")
    got = plot_style.stats_look()["layout"]
    assert got["figure_width"] == 9.0 and got["text"]["cell"] == 8.0 and got["panel"] == look.defaults("stats")["layout"]["panel"]
    house.write_text('[stats.layout]\nfigure_width = "wide"\n', encoding="utf-8")
    with pytest.raises(HeimdallError) as caught:
        plot_style.house_stats()
    assert caught.value.where.endswith("style.toml: [stats]")


def test_formats_stats_drawings_take_stats_formats_else_plots():
    from types import SimpleNamespace
    assert plot_style.stats_formats(SimpleNamespace(plot={"output": {"formats": ["pdf", "png"]}}, stats={})) == ["pdf", "png"]
    assert plot_style.stats_formats(SimpleNamespace(plot={"output": {"formats": ["pdf"]}}, stats={"formats": ["svg"]})) == ["svg"]


# ── stats' drawings take their look (P3.3) ───────────────────────────────────────────────────────────

#: The modules under framework/plot/figures/ that may read palettes.toml or name its [report]: none. The report's own
#: path (runner/report_*.py) reads [report] and hands the drawings its look (report.report_look).
REPORT_READERS: set[str] = set()


def test_no_stats_drawing_reads_the_palettes_or_report():
    import re
    figures = Path(look.__file__).resolve().parents[1] / "plot" / "figures"
    reading = {path.name for path in figures.glob("*.py")
               if re.search(r"load_palettes|runner\.palettes|palettes\.load|\[report\]|\.report\b", path.read_text(encoding="utf-8"))}
    assert reading == REPORT_READERS


def test_a_look_paints_the_models_roles_and_the_report_keeps_its_own():
    from documents import model as dm
    from reports import report
    from plots import statstable
    drawer = statstable.summary()
    stats = look.resolve("stats", {"colours": {"ink": "#123456"}, "summary": {"map": ["#000000", "#ffffff"]}})
    scale = drawer.scale.Scale(stats)
    assert scale.paint(dm.INK) == "#123456" and scale.paint("white") == "white"
    assert scale.paint(dm.Paint("map", 0.5)) == (0.5, 0.5, 0.5)
    assert scale.colour_of(1.0, 2.0, 100.0, dm.SERIES, None) == stats["colours"]["series"]
    assert scale.colour_of(-1e9, 2.0, 100.0) == stats["colours"]["bar_wild"][1]
    from core.primitives.palettes import load
    own = drawer.scale.Scale(report.report_look("#2a78d6"))
    assert own.ACCENT == "#2a78d6" and own.INK == load().report["ink"] and own.maps["map"] == load().report["scale"]
