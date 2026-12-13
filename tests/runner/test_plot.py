"""The plot stage's plan-time checks and translations (P3 S2 row 5, V11), and the style layers over
framework/plot/style/base.toml."""

from __future__ import annotations

from pathlib import Path

import pytest

from runner import hepfiles, labels, plot, plot_checks, plot_figures, plot_pages, plot_style, stages
from runner.record import FORMAT
from runner.errors import HeimdallError

from helpers import parse, raw

REPO = Path(__file__).resolve().parents[2]


def validated(scratch, **plot_table):
    errand = parse(raw(plot=plot_table), scratch)
    plot_checks.validate(errand)
    return errand


def test_a_valid_plot_table_passes(scratch):
    validated(scratch, output={"formats": ["pdf", "png", "svg"], "dpi": 300},
              axes={"range_pad": 1, "x": {"range": ["default", 100]}, "y": {"gutter": 1.5, "range": [0, "default"]}},
              data={"file": "jets_data.yoda", "legend": "ZEUS", "map": {"d01-x01-y01": "/REF/X/d01-x01-y01"}},
              legend={"position": "top-left"},
              figures={"f": {"objects": ["d04-*"], "ratio": {"show": True}, "legend": {"position": [0.5, 0.9]}}})


@pytest.mark.parametrize("table, message", [
    ({"lgend": "top-right"}, "lgend"),                                   # the schema: an unknown key
    ({"output": {"formats": ["jpg"]}}, "formats"),
    ({"legend": "top-left"}, "'legend' must be a table"),               # a table of the tree
    ({"curves": {"colour": "red"}}, "colour"),
    ({"text": {"titel": 12}}, "titel"),
    ({"output": {"dpi": "high"}}, "dpi"),
    ({"legend": {"position": "middle"}}, "position"),
    ({"ratio": {"range": [0.5]}}, "range"),
    ({"text": 10}, "table"),
    ({"style_file": "/nowhere/talk.toml"}, "no style file"),
    ({"figures": {"f": {"objects": ["d01*"], "LegendXPos": 0.5}}}, "LegendXPos"),         # v1 parsed it and dropped it
    ({"figures": {"f": {"objects": ["d01*"], "legend": "centre"}}}, "legend"),
    ({"axes": {"y": {"gutter": -1}}}, "gutter"),
    ({"axes": {"x": {"gutter": "auto"}}}, "gutter"),
    ({"axes": {"x": {"range": [1]}}}, "2 entries"),
    ({"axes": {"y": {"range": [0, "auto"]}}}, "one of default"),
    ({"axes": {"x": {"range": ["default", "default", 3]}}}, "2 entries"),
    ({"axes": {"y": {"range": [2, 1]}}}, "less than its maximum"),
    ({"axes": {"y": {"range": [1, 1]}}}, "less than its maximum"),
    ({"axes": {"y": {"range": [float("nan"), 1]}}}, "finite"),          # TOML's nan: no comparison refuses it
    ({"axes": {"x": {"range": ["default", float("inf")]}}}, "finite"),
    ({"figures": {"f": {"objects": ["d01*"], "axes": {"x": {"range": [float("-inf"), "default"]}}}}}, "finite"),
    ({"figures": {"f": {"objects": ["d01*"], "axes": {"y": {"gutter": -0.5}}}}}, "gutter"),
    ({"data": {"file": "jets_data.yoda"}}, "no map"),                     # L18: explicit only
    ({"data": {"map": {"d01-x01-y01": "/REF/X/d01"}}}, "no file"),
])
def test_keys_no_backend_honours_are_errors(scratch, table, message):
    with pytest.raises(HeimdallError, match=message):
        validated(scratch, **table)


def test_a_title_s_lines_each_close_their_math():
    assert labels.lines_of(r"$a \newline b$") == ["$a$", "$b$"]
    assert labels.lines_of(r"$a$ x\newline$b$") == ["$a$ x", "$b$"]
    assert labels.lines_of("no break") == ["no break"]


def test_objects_skip_raw_tmp_and_the_counters():
    found = hepfiles.objects(REPO / "tests" / "reference" / "legacy_run" / "mini_27x920_ep_MSTW.yoda")
    assert sorted(found) == [f"/photo_eic/d{n:02d}-x01-y01" for n in range(1, 18)]


def test_labels_come_from_the_rivet_plot_file_for_every_variant(work_built):
    plain, variant = labels.labels_of("/photo_eic/d01-x01-y01"), labels.labels_of("/photo_eic:R=0.7/d01-x01-y01")
    assert plain == variant
    assert plain["LogY"] == "1" and "E_T" in plain["XLabel"]


# ── the mpl backend on the engine's numbers (round 23 P2.2) ──────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def mpl():
    """framework/plot/mpl/backend.py, which draws the engine's numbers."""
    return plot_figures.mpl()


def numbers(x, y, x_tool=False, y_tool=False):
    from types import SimpleNamespace
    from plot.engine.ranges import Range
    return SimpleNamespace(x=Range(*map(float, x)), y=Range(*map(float, y)), x_tool=x_tool, y_tool=y_tool)


@pytest.mark.parametrize("root, latex", [
    ("MSTW 2008 LO", "MSTW 2008 LO"),
    ("5x41 GeV (#sqrt{s} = 28.6 GeV)", r"5x41 GeV $(\sqrt{\mathrm{s}}$ = 28.6 GeV)"),   # upright, as TLatex drew it
    ("p_{T0}^{ref} = 3.0 GeV", r"$\mathrm{p}_{\mathrm{T0}}^{\mathrm{ref}}$ = 3.0 GeV"),
    ("#hat{p}_{T} > 2 GeV", r"$\hat{\mathrm{p}}_{\mathrm{T}}$ $>$ 2 GeV"),
    ("R: 0.4", "R  0.4"),                                                 # ':' separates mkhtml's options
    ("PDF4LHC21_40_pdfas", "PDF4LHC21_40_pdfas"),                        # TLatex's rule: a bare _ is itself
    ("E_T jets", "E_T jets"),
    (r"PDF4LHC21\_40", "PDF4LHC21_40"),                                  # the escapes are the characters
    (r"\#1 \^2", "#1 ^2"),
    (r"x_1\_a_{2}", r"$\mathrm{x}\_1\_\mathrm{a}_{2}$"),                 # literal underscores inside math
    ("E_{T} > 5", r"$\mathrm{E}_{\mathrm{T}}$ $>$ 5"),                    # V51: > in LaTeX's text font is ¿
])
def test_a_tlatex_label_is_read_as_latex_and_mkhtml_gets_it(root, latex):
    """V65: one label language. A TLatex label is converted on reading."""
    from runner import labels
    assert labels.mathtext(labels.canonical(root)) == latex


def test_a_backslash_in_a_double_quoted_label_says_how_to_write_it(scratch):
    from runner import config
    path = scratch / "bad.toml"
    path.write_text('[errand]\nname = "x"\n[quantities.pdf]\nlabels = ["PDF4LHC21\\_40"]\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="not valid TOML") as caught:
        config.load(str(path))
    assert "single quotes" in caught.value.hint


@pytest.mark.parametrize("colour, taken", [("#1f77b4", True), ("#1f77b480", True), ("kBlue", False), ("4", False),
                                           ("#1f77b", False), ("red", False)])
def test_every_drawn_colour_is_rrggbb_or_rrggbbaa(scratch, colour, taken):
    """Round 08 P2.5: a palette entry, data.colour, a curve style's colour and fill_colour, a look and a curves.between
    colour take "#rrggbb" or "#rrggbbaa"; anything else is refused, by the key that holds it, with one hint."""
    places = {"curves.palette": {"curves": {"palette": ["#112233", colour]}},
              "data.colour": {"data": {"colour": colour}},
              "figure": {"figures": {"f": {"objects": ["d01*"], "data": {"colour": colour}}}},
              "curves.between": {"curves": {"between": [{"from": {"pdf": "MSTW08lo"}, "to": {"pdf": "NNPDF23lo"}, "colour": colour}]}},
              "looks": {"looks": {"pdf": {"MSTW08lo": colour}}}}
    checked = [raw(errand__cfgs__one__sweeps=["pdf"], plot=plot_) for plot_ in places.values()]
    checked += [raw(plot={"output": {"dpi": 100}}, quantities__pdf__styles=[style, {}])
                for style in ({"colour": colour}, {"fill_colour": colour})]
    for where, text in zip([*places, "styles.colour", "styles.fill_colour"], checked):
        if taken:
            plot_checks.validate(parse(text, scratch))
            continue
        with pytest.raises(HeimdallError) as caught:                  # when the config is read, or at plan time
            plot_checks.validate(parse(text, scratch))
        assert '"#rrggbbaa" with an alpha' in caught.value.hint, where


def test_data_marker_is_a_name_each_backend_draws_its_own_way(scratch):
    """Round 08 P2.5: data.marker takes a name of markers.toml ("circle" by default), matplotlib's marker ("o"); a
    number or an unknown name is refused. The style's files are framework/plot/style's (round 24 P3.1), with no ROOT
    column."""
    names = plot_style.markers()
    assert plot_style.base_style()["data"]["marker"] == "circle" and names["circle"] == {"mpl": "o"}
    assert names["open-circle"] == {"mpl": "o", "filled": False}
    assert sorted(p.name for p in (REPO / "framework" / "plot" / "style").glob("*.toml")) == ["base.toml", "markers.toml"]
    validated(scratch, data={"marker": "square"})
    for wrong in (21, "squre"):
        with pytest.raises(HeimdallError, match="data.marker"):
            validated(scratch, data={"marker": wrong})


def test_no_gutter_leaves_the_tool_its_own_range(mpl, scratch):
    validated(scratch, axes={"y": {"gutter": "default"}, "x": {"gutter": 0}},
              figures={"f": {"objects": ["d04*"], "axes": {"y": {"gutter": "default"}}}})
    assert mpl._limits(numbers((0, 1), (0, 2), y_tool=True)) == ((0.0, 1.0), (None, None))


def test_explicit_ranges_are_handed_to_mpl_even_when_data_exceed_them(mpl):
    assert mpl._limits(numbers((0, 1), (-2, 1))) == ((0.0, 1.0), (-2.0, 1.0))


def test_a_style_file_and_look_keys_are_read_together(scratch):
    """Round 24: matplotlib draws every page; [plot] has no backend to name (test_config: an unknown key)."""
    (scratch / "talk.toml").write_text("[text]\ntitle = 12\n", encoding="utf-8")
    validated(scratch, style_file=str(scratch / "talk.toml"), text={"legend": 9}, legend={"position": [0.5, 0.9]})
    assert not hasattr(plot_figures, "backends") and not hasattr(plot_figures, "BACKENDS")


# ── the style layers ──────────────────────────────────────────────────────────────────────────

def test_a_style_file_goes_under_plots_own_look_keys(scratch):
    (scratch / "talk.toml").write_text('[text]\ntitle = 14\nlegend = 12\n[output]\ndpi = 300\n', encoding="utf-8")
    errand = validated(scratch, style_file=str(scratch / "talk"), text={"legend": 9})   # .toml optional
    assert plot_style.errand_style(errand) == {"text": {"title": 14, "legend": 9}, "output": {"dpi": 300}}
    whole = plot_style.merge_style(plot_style.base_style(), plot_style.errand_style(errand))
    assert whole["text"]["labels"] == plot_style.base_style()["text"]["labels"] and whole["output"]["size"] == [4.67, "auto"]


def test_a_style_file_is_checked_like_plots_look_keys(scratch):
    (scratch / "bad.toml").write_text('[legend]\nplace = "top-left"\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="place") as error:
        validated(scratch, style_file=str(scratch / "bad.toml"))
    assert "position" in error.value.hint                                  # the nearest spelling


# ── "default": keep it as it is (V55): a child's is its parent's; [plot]'s sets nothing ──────────

DRAWING = {"objects": "default", "style_file": "default", "output": {"formats": "default"},
           "ratio": {"show": "default"}, "axes": {"auto_range": "default", "range_pad": "default",
                                                  "x": {"gutter": "default"}, "y": {"gutter": "default"}},
           "curves": {"void_empty": "default", "min_entries": "default"}}


def test_every_drawing_option_takes_default(scratch):
    errand = validated(scratch, **DRAWING)
    assert plot_figures.formats_of(errand.plot) == ["pdf"]
    assert plot_style.errand_style(errand) == {}                             # no style file


def page(settings, path="/photo_eic/d01-x01-y01", with_data=True, child=None):
    return plot_checks.page_settings(settings, path, "d01", Path("/tmp/x"), with_data, child=child)[0]


def test_titles_lay_over_each_other_slot_by_slot():
    """[plot.titles], a set's over it, a figure's over both: each slot from the most specific that sets it; the file's
    texts at titles.file_native's places where none does; "default" in a figure is the layer below's."""
    below = {"titles": {"top_center": "every page", "top_right": "Pythia 8", "right_up": "up"}}
    here = plot_pages.layered(below, {"titles": {"top_right": "the set's"}})
    assert here["titles"] == {"top_center": "every page", "top_right": "the set's", "right_up": "up"}
    shown = page(here, child={"titles": {"top_center": "mine", "right_up": "default"}})
    assert shown["titles"] == {"top_center": "mine", "top_right": "the set's", "right_up": "up",
                               "top_left": r"$-3.5 < \eta < 3.5, k_T$ alg"}     # the .plot's LegendTitle, no Title: first
    assert shown["legend_header"] == ""
    assert plot_style.titles_of(({"titles": {"right_up": "default"}}, here), {}) == {
        "top_left": "", "top_center": "every page", "top_right": "the set's", "right_up": "up", "right_middle": "",
        "right_bottom": "", "right_ratio": ""}
    assert plot_style.titles_of(({}, {}), {"top_left": "the .plot's"}) == {**dict.fromkeys(plot_figures.TITLE_SLOTS, ""),
                                                                           "top_left": "the .plot's"}


@pytest.mark.parametrize("layers, places", [
    (({}, {}), ["top_left", "right_up"]),                                          # the default (2026-12-09)
    (({}, {"titles": {"file_native": "top-right"}}), ["top_right"]),               # one place, dashed as written
    (({"titles": {"file_native": ["right_up"]}}, {"titles": {"file_native": "top_center"}}), ["right_up"]),  # a figure's
    (({"titles": {"file_native": "default"}}, {"titles": {"file_native": ["top_right", "legend"]}}),
     ["top_right", "legend"]),                                                    # "default": below's
    (({}, {"titles": {"file_native": "native"}}), ["top_center", "legend"]),       # "native": mkhtml's
])
def test_the_files_texts_places_are_titles_file_natives(layers, places):
    """The developer's, 2026-12-09: titles.file_native, a place or a list of them, a configurable default as any key."""
    assert plot_style.file_places(layers) == places


@pytest.mark.parametrize("labels, settings, slots, header", [
    ({"Title": "T", "LegendTitle": "L"}, {}, {"top_left": "T", "right_up": "L"}, ""),     # each its place, in order
    ({"LegendTitle": "L"}, {}, {"top_left": "L"}, ""),                         # one text: the first place
    ({"Title": "T", "LegendTitle": "L"}, {"titles": {"file_native": ["top_right", "legend", "right_up"]}},
     {"top_right": "T"}, "L"),                                                 # a place past the texts ignored
    ({"Title": "T", "LegendTitle": "L"}, {"titles": {"file_native": "top_right"}}, {"top_right": "T"}, ""),  # L past
    ({"Title": "T", "LegendTitle": "L"}, {"titles": {"file_native": ["none", "legend"]}}, {}, "L"),
    ({"Title": "T", "LegendTitle": "L"}, {"legend": {"header": "mine"}, "titles": {"file_native": ["top_left", "legend"]}},
     {"top_left": "T"}, "mine"),                                               # legend.header set wins
    ({"LegendTitle": "L"}, {"titles": {"top_left": "set"}}, {"top_left": "set"}, ""),   # its slot set: the layer's
])
def test_the_analysiss_own_texts_go_to_their_places_in_order(monkeypatch, labels, settings, slots, header):
    """The developer's, 2026-12-09: the texts an analysis gives a histogram, its Title then its LegendTitle, those it
    has, at titles.file_native's places in order (top_left, right_up unless set); what a layer sets wins."""
    monkeypatch.setattr(plot_checks, "labels_of", lambda path: labels)
    shown = page(settings)
    assert shown["titles"] == slots and shown["legend_header"] == header


@pytest.mark.parametrize("titles, match", [
    ({"top_centre": "x"}, r"titles has no slot 'top_centre'"),
    ("x", r"'titles' must be a table|titles is a table of the slots around the frame"),
    ({"right_up": 3}, r"titles\.right_up is text"),
    ({"file_native": ["top_left", "top_centre"]}, r"titles\.file_native: 'top_centre' is no place"),
    ({"native": "top_center"}, r"titles\.native is titles\.file_native now"),
])
def test_titles_are_checked_at_every_level(scratch, titles, match):
    for table in ({"titles": titles}, {"sets": {"s": {"pages": "none", "titles": titles}}},
                  {"figures": {"f": {"objects": ["d01-*"], "titles": titles}}}):
        with pytest.raises(HeimdallError, match=match) as error:
            validated(scratch, **table)
        if isinstance(titles, dict) and "top_centre" in titles:
            assert "top_center" in error.value.hint
    validated(scratch, titles={slot: "" for slot in plot_figures.TITLE_SLOTS} | {"file_native": "none"})


def test_default_is_what_the_tool_does_by_itself():
    ours = page({})                                                    # nothing set: the runner's defaults
    native = page({"ratio": {"show": "default"}, "axes": {"auto_range": "default", "y": {"gutter": "default"}},
                   "curves": {"void_empty": "default", "min_entries": "default"}})
    assert ours["auto_range"] and not native["auto_range"]             # the tool's own range
    assert (native["void_empty"], native["min_entries"]) == (False, 0)
    assert native["logy"] and native["y_gutter"] == "default"          # photo_eic's .plot says LogY=1
    assert native["ratio"] and not page({"ratio": {"show": "default"}}, with_data=False)["ratio"]   # mkhtml's rule
    assert ours["x_range"] == ours["y_range"] == ["default", "default"]


def ranges(x=None, y=None) -> dict:
    """[plot.axes]' ranges: {"axes": {"x": {"range": x}, "y": {"range": y}}}, an axis left out when None."""
    return {"axes": {a: {"range": r} for a, r in (("x", x), ("y", y)) if r is not None}}


def test_each_end_of_a_range_is_the_layer_belows_when_default():
    """"default" at one end is the layer below's end: a figure's over a set's over [plot]'s; at the bottom,
    "default", the range Paint calculates."""
    assert page({})["x_range"] == page({})["y_range"] == ["default", "default"]
    assert page(ranges(y=["default", 1e4]))["y_range"] == ["default", 1e4]
    here = plot_pages.layered(ranges([1, 5], [0.1, "default"]), ranges(["default", 4]))
    assert here["axes"]["x"]["range"] == [1, 4] and here["axes"]["y"]["range"] == [0.1, "default"]   # a set's over [plot]'s
    assert page(here, child=ranges([2, "default"]))["x_range"] == [2, 4]
    assert plot_pages.layered({"ratio": {"show": True}}, ranges(["default", 3]))["axes"]["x"]["range"] == ["default", 3]


def test_a_heat_map_and_a_statistic_figure_take_only_their_own_ranges():
    """[plot]'s and a set's ranges are a 1D page's (a heat map's y is not theirs; a statistic figure's x is its
    curves); their own figure's still hold, each end over nothing."""
    settings = ranges([1, 5], [0.1, 1e4])
    own = lambda child=None: plot_checks.page_settings(settings, "/photo_eic/d01-x01-y01", "d01", Path("/tmp/x"), False,
                                                child=child, own_ranges=True)[0]
    assert own()["x_range"] == own()["y_range"] == ["default", "default"]
    assert own(ranges(["default", 3]))["x_range"] == ["default", 3]
    assert page(settings)["x_range"] == [1, 5]


def test_an_entry_choice_alone_is_an_enum_in_the_editor_schema():
    """item_choices on a list of strings: its strings are those choices, and nothing else (the build crashed)."""
    from runner import schema
    assert schema._json_key({"type": "list", "items": "str", "item_choices": ["default"]})["items"] == {"enum": ["default"]}
    ranged = schema._json_key(schema.keys("axes_y")["range"])
    assert ranged["items"] == {"anyOf": [{"type": "number"}, {"enum": ["default"]}]}
    assert ranged["minItems"] == ranged["maxItems"] == 2


def test_an_objects_default_keeps_what_plot_says():
    """V55: "default" in a child is its parent's value; only at the top level does the tool decide."""
    settings = {"ratio": {"show": False}, "titles": {"top_center": "every page"}}
    shown = page(settings, child={"objects": ["d01-*"], "ratio": {"show": "default"}, "titles": {"top_center": "default"}})
    assert shown["ratio"] is False and shown["titles"]["top_center"] == "every page"   # [plot]'s, inherited
    assert page({}, child={"ratio": {"show": "default"}})["ratio"] == page({})["ratio"]   # no parent: as if absent


def test_a_figure_overrides_every_page_key_of_plot(scratch):
    """Every [plot] key and table marked `page` in the schema is a figure's too, meaning the same for its pages; what
    concerns the whole Run is [plot]'s alone."""
    from runner import schema
    figure = set(schema.keys("figure"))
    assert {"axes", "curves", "data", "ratio", "legend", "output", "text", "heat", "titles"} <= figure
    assert not {"backend", "style_file", "across", "looks", "draw"} & figure
    assert set(schema.keys("data", page=True)) == {"use"} and "formats" not in schema.keys("output", page=True)
    settings = {"axes": {"auto_range": True}, "curves": {"min_entries": 5}}
    shown = page(settings, child={"axes": {"auto_range": False, "range_pad": 2},
                                  "curves": {"min_entries": "default", "void_empty": True}})
    assert (shown["auto_range"], shown["min_entries"], shown["range_pad"], shown["void_empty"]) == (False, 5, 2, True)
    ranged = page(ranges([1, 5]), child=ranges(["default", 4], [-2, "default"]))
    assert ranged["x_range"] == [1, 4] and ranged["y_range"] == [-2, "default"]       # each end its own (V131)
    overlay = {"objects": ["d01-*"], "ratio": {"show": True, "range": [0.8, 1.1]}, "data": {"use": False}}
    validated(scratch, ratio={"show": False},
              figures={"f": {**overlay, "class": "overlay"}, "g": {"objects": ["d03-*"], "curves": {"min_entries": 3}},
                       "h": {"objects": ["d02-*"], "data": {"use": False}, "curves": {"band": []}}})
    with pytest.raises(HeimdallError, match="unknown key 'file'"):
        validated(scratch, figures={"f": {"objects": ["d01-*"], "data": {"file": "jets_data.yoda"}}})


def test_a_figure_band_must_be_a_curve_axis_too(scratch):
    from helpers import plan
    errand, conf, _ = plan(raw(errand__cfgs__one__sweeps=["pdf"], errand__cfgs__one__plot_points=["pdf"],
                               plot={"figures": {"f": {"objects": ["d01-*"], "curves": {"band": ["pdf"]}}}}), scratch)
    with pytest.raises(HeimdallError, match=r"\[plot.figures.f\].curves.band names pdf"):
        plot_checks.check_figures(errand, conf)


def test_a_merged_figure_merges_curve_axes_it_does_not_band(scratch):
    """V82: over names curve axes, checked at plan time, and is not banded too."""
    from helpers import plan
    errand, conf, _ = plan(raw(errand__cfgs__one__sweeps=["pdf"], errand__cfgs__one__plot_points=["pdf"],
                               plot={"figures": {"m": {"class": "merged", "objects": ["d01-*"], "over": ["pdf"]}}}), scratch)
    with pytest.raises(HeimdallError, match=r"\[plot.figures.m\].over names pdf, which is not a curve axis"):
        plot_checks.check_figures(errand, conf)
    errand, conf, _ = plan(raw(errand__cfgs__one__sweeps=["pdf"],
                               plot={"figures": {"m": {"class": "merged", "objects": ["d01-*"], "over": ["pdf"], "curves": {"band": ["pdf"]}}}}), scratch)
    with pytest.raises(HeimdallError, match="both merges and bands pdf"):
        plot_checks.check_figures(errand, conf)
    errand.plot["figures"]["m"].pop("curves")
    plot_checks.check_figures(errand, conf)


def test_a_compare_figure_pairs_configurations_of_one_shape(scratch):
    """V83: two configurations or more, the sweep_runs ones by default, each with the same axes."""
    from helpers import plan
    figure = {"class": "compare", "objects": ["d01-*"]}
    errand, conf, _ = plan(raw(errand__cfgs__one__sweeps=["pdf"], plot={"figures": {"c": figure}}), scratch)
    with pytest.raises(HeimdallError, match="needs two configurations or more"):
        plot_checks.check_figures(errand, conf)
    errand, conf, _ = plan(raw(errand__cfgs__one__sweeps=["pdf"], errand__cfgs__two={"tools": ["pythia"], "sweeps": []},
                               plot={"figures": {"c": {**figure, "configurations": ["one", "two"]}}}), scratch)
    with pytest.raises(HeimdallError, match=r"differ in their axes: one \(pages: none; curves: pdf\), two \(pages: none; curves: none\)"):
        plot_checks.check_figures(errand, conf)
    from helpers import parse
    errand = parse(raw(errand__sweep_runs=True, errand__configuration=None, errand__cfgs__one__sweeps=["pdf"],
                       errand__cfgs__two={"tools": ["pythia"], "sweeps": ["pdf"]}, plot={"figures": {"c": figure}}), scratch)
    assert [c.ref for c in plot_checks.compared(errand, plot_figures.figures(errand)[0])] == ["one", "two"]


@pytest.mark.parametrize("figure, message", [
    ({"class": "overlay"}, "a figure needs objects"),
    ({"objects": ["d01-*"], "labels": ["a"]}, "a defined figure takes no labels"),
    ({"objects": ["d01-*"], "name": "x"}, "a defined figure takes no name"),
    ({"class": "overlay", "objects": ["d01-*", "d02-*"], "labels": ["a"]}, "one label per object"),
    ({"class": "stacked", "objects": ["d01-*"]}, "class must be one of defined, overlay"),
    ({"objects": ["d01-*"], "formats": ["png"]}, "unknown key 'formats'"),
    ({"class": "merged", "objects": ["d01-*"]}, "is a merged figure's, and it needs one"),
    ({"class": "merged", "objects": ["d01-*"], "over": ["pdf"], "labels": ["a"]}, "a merged figure takes no labels"),
    ({"class": "overlay", "objects": ["d01-*"], "over": ["pdf"]}, "an overlay figure merges nothing"),
    ({"objects": ["d01-*"], "configurations": ["a", "b"]}, "configurations is a compare figure's"),
    ({"class": "derived", "objects": ["d01-*", "d05-*"]}, "is a derived figure's, and it needs one"),
    ({"objects": ["d01-*"], "op": "ratio"}, "a defined figure derives nothing"),
    ({"class": "derived", "op": "ratio", "objects": ["d01-*"]}, 'op = "ratio" takes 2 objects, not 1'),
    ({"class": "derived", "op": "projection-x", "objects": ["a", "b"]}, 'takes 1 object, not 2'),
    ({"class": "derived", "op": "quotient", "objects": ["a", "b"]}, "op must be one of ratio"),
    ({"class": "scan", "x": "pdf"}, "a scan figure needs x, and y one of"),
    ({"class": "scan", "x": "pdf", "y": "median", "objects": ["d01-*"]}, "not 'median'"),
    ({"class": "scan", "x": "pdf", "y": "bin:2"}, "a figure needs objects"),
    ({"class": "scan", "x": "pdf", "y": "sigma", "objects": ["a", "b"]}, 'y = "sigma" reads one object'),
    ({"objects": ["d01-*"], "x": "pdf"}, "x and y are a scan figure's"),
    ({"class": "sheet"}, "a sheet needs pages"),
    ({"class": "sheet", "pages": ["*/d01*"], "ratio": {"show": True}}, "a sheet takes no ratio"),
    ({"objects": ["d01-*"], "columns": 2}, "pages and columns are a sheet's"),
    ({"class": "compare", "objects": ["d01-*"], "configurations": ["a", "b"], "labels": ["x"]}, "one label per configuration"),
])
def test_a_figure_is_checked_when_the_file_is_read(scratch, figure, message):
    with pytest.raises(HeimdallError, match=message):
        validated(scratch, figures={"f": figure})


def test_the_figures_of_a_run_in_file_order(scratch):
    errand = validated(scratch, figures={"tails": {"objects": ["d04-*"], "ratio": {"show": True}},
                                         "eta": {"class": "overlay", "objects": ["d02-*", "d03-*"], "name": "algorithms"}})
    shown = [(f.key, f.kind, f.name, f.objects, f.table) for f in plot_figures.figures(errand)]
    assert shown == [("tails", "defined", "tails", ("d04-*",), {"ratio": {"show": True}}),
                     ("eta", "overlay", "algorithms", ("d02-*", "d03-*"), {})]


def test_a_figures_weight_is_its_own_not_a_page_key(scratch):
    errand = validated(scratch, figures={"tails": {"objects": ["d04-*"], "weight": 3.0}, "rest": {"objects": ["d05-*"]}})
    assert [(f.key, f.weight, "weight" in f.table) for f in plot_figures.figures(errand)] == [("tails", 3.0, False), ("rest", None, False)]


def test_a_style_default_falls_through_to_the_layer_below():
    plot_style.check_style({"legend": {"position": "default"}, "ratio": {"ticks": "default"}}, "here")
    merged = plot_style.merge_style({"legend": {"position": "top-left"}}, {"legend": {"position": "default"}})
    assert merged == {"legend": {"position": "top-left"}}
    assert plot_style.merge_style({}, {"legend": {"position": "default"}}) == {"legend": {}}


def test_an_object_value_of_the_wrong_kind_is_refused(scratch):
    with pytest.raises(HeimdallError, match="must be true or false"):
        validated(scratch, figures={"f": {"objects": ["d01-*"], "ratio": {"show": "yes"}}})
    validated(scratch, figures={"f": {"objects": ["d01-*"], "curves": {"void_empty": "default"}, "ratio": {"show": True}}})


def test_the_mpl_backend_has_nothing_to_honour_in_a_default(scratch):
    validated(scratch, legend={"position": "default"}, output={"dpi": "default"})


def test_macros_are_expanded_by_us_in_and_out_of_math():
    """V48: Rivet's own \\GeV needs \\xspace, which matplotlib's LaTeX does not define."""
    assert labels.macros(r"$Q^2<1\ \GeV^2$ in \GeV, \pT") == r"$Q^2<1\ \mathrm{GeV}^2$ in GeV, $p_\mathrm{T}$"


@pytest.mark.parametrize("curves, expected", [
    ([[(0, 1, 1.0, 0.0), (1, 2, 1.0, 0.0)]], (0.5, 1.5)),                   # all near 1: the range
    ([[(0, 1, 2.0, 0.1), (1, 2, 1.0, 0.0)]], (0.5, 1.1 * 2.1)),             # widened, with Paint's 10 %
    ([[(0, 1, 8.0, 0.0)]], (0.5, 3.0)),                                     # never past the limits
    ([[(5, 6, 9.0, 0.0)]], (0.5, 1.5)),                                     # a bin outside x is not looked at
])
def test_the_mpl_ratio_window_is_paint_s(curves, expected):
    """Draw.hh ratioRange, the engine's: each curve's ratio over the reference (here already the ratios)."""
    from plot.engine import ratio
    from plot.engine.series import Series
    ratios = [Series(lo=[b[0] for b in c], hi=[b[1] for b in c], y=[b[2] for b in c], err=[b[3] for b in c],
                     err_lo=[b[3] for b in c], err_hi=[b[3] for b in c]) for c in curves]
    assert ratio.window(ratios, 0, 2, (0.5, 1.5), (0.0, 3.0)) == pytest.approx(expected)


@pytest.mark.parametrize("curves, expected", [
    ([[(0, 1, 1.0, 0.0), (1, 2, 1.0, 0.0)]], (0.5, 1.5)),                   # all near 1: the range
    ([[(0, 1, 0.2, 0.1), (1, 2, 1.0, 0.0)]], (0.1 / 1.1, 1.5)),             # widened as a factor
    ([[(0, 1, 0.0011, 0.0001), (1, 2, 1.0, 0.0)]], (0.001, 1.5)),           # to the floor
    ([[(0, 1, 0.3, 0.1)]], (0.2 / 1.1, 1.5)),                               # (r − err) / 1.1
    ([[(0, 1, 0.2, 0.3)]], (0.2 / 1.1, 1.5)),                               # r − err not above 0: r alone
    ([[(0, 1, -1.0, 0.1), (1, 2, 0.0, 0.0)]], (0.5, 1.5)),                  # no ratio above 0: nothing widens
    ([[(0, 1, 2.0, 0.1)]], (0.5, 1.1 * 2.1)),                               # above, as linear
])
def test_a_log_ratio_window_widens_as_factors_and_stays_above_0(curves, expected):
    """ratio.scale = "log" (the developer's word, round 25): the window from ratios above 0, as factors, within limits
    above 0 (base.toml's [0.0, 3.0] with ratio.log_limits' 0.001 for its 0)."""
    from plot.engine import ratio
    from plot.engine.series import Series
    ratios = [Series(lo=[b[0] for b in c], hi=[b[1] for b in c], y=[b[2] for b in c], err=[b[3] for b in c],
                     err_lo=[b[3] for b in c], err_hi=[b[3] for b in c]) for c in curves]
    shown, limits = plot_style.log_ratio_ends(plot_style.style_of()["ratio"])
    lo, hi = ratio.window(ratios, 0, 2, shown, limits, log=True)
    assert lo > 0 and (lo, hi) == pytest.approx(expected)


def test_a_log_ratio_pads_ends_at_or_below_0_fall_back_to_log_limits(scratch):
    """The developer's word: ratio.log_limits, base.toml's own, is the end a log pad takes for any end of ratio.range
    or ratio.limits at or below 0; no style sets it."""
    ratio_ = plot_style.style_of({"ratio": {"scale": "log", "range": [0.0, 1.5], "limits": [-1.0, 0.0]}})["ratio"]
    low, high = ratio_["log_limits"]
    assert plot_style.log_ratio_ends(ratio_) == ([low, 1.5], [low, high])
    assert plot_style.log_ratio_ends(plot_style.style_of({"ratio": {"range": [0.8, 1.25], "limits": [0.5, 2.0]}})["ratio"]) \
        == ([0.8, 1.25], [0.5, 2.0])                                     # above 0: as given
    with pytest.raises(HeimdallError, match=r"'ratio.log_limits' is base.toml's own"):
        validated(scratch, ratio={"log_limits": [0.01, 100.0]})


def test_a_best_legend_is_matplotlibs_own(mpl):
    """Q7: legend.position = "best" is matplotlib's loc="best", not a place Paint chose."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    style = plot_style.base_style()
    style["legend"]["position"] = "best"
    fig, ax = plt.subplots()
    line, = ax.plot([0, 1], [0, 1])
    legend = mpl._legend(fig, ax, [line], ["a"], "", style, "best")
    assert legend._loc == 0                                              # matplotlib's code for "best"
    plt.close(fig)


def test_the_ratio_pad_ticks_step_by_roots_rule(mpl):
    """ratio.divisions: the smallest 1, 2 or 5 × 10^k at least the width (ROOT's choice for n divisions)."""
    assert [mpl._step(w) for w in (0.15, 0.2, 0.21, 0.5, 0.51, 1.0, 1.01)] == [0.2, 0.2, 0.5, 0.5, 1.0, 1.0, 2.0]


def test_mpl_takes_the_page_and_its_text_from_the_style():
    """Round 08 P1.2: matplotlib's settings come from the page's style: its font, every text size (V50: the
    legend's title from text.header), the ticks and the curves' width."""
    style = plot_style.style_of({"output": {"font": "sans"}, "text": {"legend": 7.0, "header": 8.5}, "axes": {"tick_length": 4.0}})
    rc = plot_figures.mpl()._rc(style)
    assert rc["font.family"] == "sans-serif" and rc["legend.fontsize"] == 7.0 and rc["legend.title_fontsize"] == 8.5
    assert rc["axes.labelsize"] == style["text"]["title"] and rc["xtick.labelsize"] == style["text"]["labels"]
    assert rc["ytick.major.size"] == 4.0 and rc["ytick.minor.size"] == 2.0 and rc["xtick.top"] is True
    assert rc["lines.linewidth"] == style["curves"]["width"]


def test_a_page_text_cites_the_points():
    """V66: {batch}, {q:…} and a folder's texts are filled before the text is read as LaTeX."""
    fill = plot_checks.filler([{"batch": "18x275", "opt:ETMIN": "17"}] * 2, "here")
    shown = plot_checks.page_settings({"legend": {"header": "$E_T > {opt:ETMIN}$ GeV"}, "titles": {"top_center": "{batch}"}},
                               "/photo_eic/d01-x01-y01", "d01", Path("/tmp/x"), True, fill=fill)[0]
    assert shown["legend_header"] == "$E_T > 17$ GeV" and shown["titles"]["top_center"] == "18x275"
    assert fill(r"$\mathrm{d}\sigma/\mathrm{d}E_T$") == r"$\mathrm{d}\sigma/\mathrm{d}E_T$"   # LaTeX groups untouched


def test_cell_is_refused_naming_batch_where_a_text_is_read_and_where_it_is_filled(scratch):
    from helpers import plan
    """Round 50: {cell} is {batch}; an errand file citing it is refused at plan time, an old Run's document when drawn."""
    errand, _, p = plan(raw(plot={"titles": {"top_center": "{cell}"}}), scratch)
    with pytest.raises(HeimdallError) as caught:
        plot_checks.check_texts(errand, [p])
    assert "cites {cell}, which is {batch} (round 50)" in str(caught.value) and "stats_forms.py" in caught.value.hint
    with pytest.raises(HeimdallError, match=r"which is \{batch\}"):
        plot_checks.filler([{"batch": "18x275"}], "here")("{cell}")


def test_a_page_text_that_differs_between_its_curves_is_refused():
    with pytest.raises(HeimdallError, match="differs between the curves"):
        plot_checks.filler([{"q:pdf": "MSTW"}, {"q:pdf": "NNPDF"}], "here")("{q:pdf}")
    with pytest.raises(HeimdallError, match="nothing the points have"):
        plot_checks.filler([{"opt:ETMIN": "17"}], "here")("{opt:ETMN}")


def test_a_quantity_value_has_its_own_curve_look(scratch):
    """V67: styles = [...], one per value, reach the value's curves; a later curve axis's key wins."""
    from helpers import plan
    styles = [{"colour": "#EE3311", "line": "dashed"}, {"width": 2.0, "colour": "default"}]
    data = raw(errand__cfgs__one__sweeps=["pdf"], quantities__pdf__styles=styles)
    errand, _, first = plan(data, scratch)
    _, _, second = plan(data, scratch, point=1)
    assert plot_checks._curve_look(errand, first, [["pdf"]]) == {"colour": "#EE3311", "line": "dashed"}
    assert plot_checks._curve_look(errand, second, [["pdf"]]) == {"width": 2.0}       # "default": the palette's colour
    assert plot_checks._curve_look(errand, first, []) == {}


@pytest.mark.parametrize("styles, message", [
    ([{"line": "wavy"}, {}], "is not one"),
    ([{"color": "#EE3311"}, {}], "did you mean 'colour'"), ([{"width": 0}, {}], "is not one")])
def test_a_curve_look_is_checked(scratch, styles, message):
    with pytest.raises(HeimdallError, match=message):
        parse(raw(quantities__pdf__styles=styles), scratch)


@pytest.mark.parametrize("styles, message", [
    ([{"fill": "under"}, {}], "style fill = 'under' is not one"), ([{"fill_alpha": -0.1}, {}], "fill_alpha = -0.1 is not one"),
    ([{"fill_colour": ""}, {}], "fill_colour = '' is not one"), ([{"fill_color": "#000000"}, {}], "did you mean 'fill_colour'")])
def test_a_curve_looks_fill_is_checked(scratch, styles, message):
    with pytest.raises(HeimdallError, match=message):
        parse(raw(quantities__pdf__styles=styles), scratch)


def test_a_curve_looks_fill_reaches_its_curve(scratch):
    """The fill keys are a look's: they reach the page document's curve style as colour, line and width do."""
    from helpers import plan
    styles = [{"fill": "axis", "fill_alpha": 0.4, "fill_colour": "#99c2e0"}, {"fill": "default"}]
    errand, _, first = plan(raw(errand__cfgs__one__sweeps=["pdf"], quantities__pdf__styles=styles), scratch)
    assert plot_checks._curve_look(errand, first, [["pdf"]]) == {"fill": "axis", "fill_alpha": 0.4, "fill_colour": "#99c2e0"}


def test_the_styles_fill_and_alphas_are_checked():
    plot_style.check_style({"curves": {"fill": "zero", "fill_alpha": 0, "band_alpha": 1}}, "here")
    for layer, message in (({"curves": {"fill": "under"}}, "curves.fill' must be one of none, zero, axis"),
                           ({"curves": {"band_alpha": 1.5}}, "curves.band_alpha' = 1.5 must be from 0 to 1"),
                           ({"curves": {"fill_alpha": -1}}, "curves.fill_alpha' = -1 must be from 0 to 1")):
        with pytest.raises(HeimdallError, match=message):
            plot_style.check_style(layer, "here")


@pytest.mark.parametrize("own, styled, refused", [
    ({"fill": "zero"}, "none", True), ({}, "zero", True), ({"fill": "default"}, "zero", True),
    ({"fill": "axis"}, "zero", False), ({"fill": "none"}, "zero", False), ({}, "axis", False)])
def test_fill_zero_on_a_log_axis_is_refused_naming_the_page(own, styled, refused):
    style = plot_style.merge_style(plot_style.base_style(), {"curves": {"fill": styled}})
    document = {"page": {"logy": True}, "curve": [{"label": "a", "style": {"fill": "none"}}, {"label": "b", **({"style": own} if own else {})}]}
    if refused:
        with pytest.raises(HeimdallError, match='em/d01: fill = "zero" needs a linear or symlog y axis: "axis" fills to the frame') as caught:
            plot_style._check_fills("em/d01", document, style)
        assert caught.value.where == "em/d01: curve 'b'"
    else:
        plot_style._check_fills("em/d01", document, style)
    plot_style._check_fills("em/d01", {**document, "page": {"logy": False}}, style)     # a linear axis takes any fill
    for scale, takes in (("symlog", True), ("logit", not refused), ("linear", True)):  # axes.y.scale over the .plot's
        over = plot_style.merge_style(style, {"axes": {"y": {"scale": scale}}})
        if takes:
            plot_style._check_fills("em/d01", document, over)
        else:
            with pytest.raises(HeimdallError, match="linear or symlog"):
                plot_style._check_fills("em/d01", {**document, "page": {"logy": False}}, over)


def test_normalise_is_a_page_key_a_child_may_set(scratch):
    """V68: false unless asked; an object's table overrides [plot]'s; false or one of round 32's rules (C6), and [stats]
    false, "area" or "data" alone."""
    assert page({})["normalise"] is False
    area = {"curves": {"normalise": "area"}}
    assert page(area)["normalise"] == "area"
    assert page(area, child={"curves": {"normalise": False}})["normalise"] is False
    with pytest.raises(HeimdallError, match="must be one of area, data, reference, first, false"):
        validated(scratch, curves={"normalise": "peak"})
    for rule in ("data", "reference", "first"):
        assert page({"curves": {"normalise": rule}})["normalise"] == rule
    parse(raw(stats={"normalise": "data"}), scratch)
    with pytest.raises(HeimdallError, match="normalise"):
        parse(raw(stats={"normalise": "first"}), scratch)


def test_stats_bars_is_refused_naming_the_strata_view(scratch):
    """Round 50 P2.1: the per-page bar graphs are gone, and [stats] bars with them, true or false."""
    for value in (True, False):
        with pytest.raises(HeimdallError, match=r"\[stats\] bars is gone \(round 50\): .*the strata view"):
            parse(raw(stats={"bars": value}), scratch)


def test_a_cited_placeholder_is_checked_before_any_point_runs(scratch):
    """V66: a typo is refused at plan time, with what the points have."""
    from helpers import plan
    errand, _, p = plan(raw(static={"pdf": "MSTW08lo"}, plot={"titles": {"top_center": "{opt:ETMIN} {q:pdf}"}, "figures": {"o": {"class": "overlay", "objects": ["d01-*"], "labels": ["{batch}"]}}}), scratch)
    plot_checks.check_texts(errand, [p])
    errand, _, p = plan(raw(plot={"legend": {"header": "{opt:ETMN}"}}), scratch)
    with pytest.raises(HeimdallError, match=r"cites \{opt:ETMN\}") as error:
        plot_checks.check_texts(errand, [p])
    assert "opt:ETMIN" in error.value.hint


def test_a_band_folds_its_axis_into_one_curve_per_other_value():
    """V69: per value of the other curve axes (and variant), the band axis's first value with the rest as members."""
    from types import SimpleNamespace as P
    plans = [P(point=P(name=f"{e}_{p}", choice={"energy": e, "pdf": p})) for e in (0, 1) for p in (2, 0, 1)]
    curves = [(plan, "/a/d01") for plan in plans]
    folded = plot_checks._banded(curves, [["energy"], ["pdf"]], ["pdf"], lambda plan, full: 0)
    assert [(c.point.name, [m.point.name for m, _ in ms]) for c, _, ms in folded] == [
        ("0_0", ["0_1", "0_2"]), ("1_0", ["1_1", "1_2"])]
    assert [len(ms) for _, _, ms in plot_checks._banded(curves, [["energy"], ["pdf"]], [], lambda *a: 0)] == [0] * 6


def test_a_configuration_checks_the_sets_it_draws(scratch):
    """V179: a set's filters are checked against the points of a configuration that draws it, not of
    every configuration: the file's sets are there to be picked. Drawing every set (the default) checks them all."""
    sets = {"nn": {"curves": {"pdf": "NNPDF23lo"}}}                            # one sets no pdf
    two = {"tools": [["pythia", "rivet"]], "sweeps": ["pdf"], "draw": ["totality", "nn"]}
    errand = parse(raw(plot={"sets": sets}, errand__draw=["totality"], errand__cfgs__two=two), scratch)
    plot_checks.check_figures(errand, errand.pick("one"))                     # it draws totality alone
    plot_checks.check_figures(errand, errand.pick("two"))
    for picked in ({"errand__cfgs__one__draw": ["nn"]}, {}):
        errand = parse(raw(plot={"sets": sets}, **picked), scratch)
        with pytest.raises(HeimdallError, match="which no point of the configuration sets"):
            plot_checks.check_figures(errand, errand.pick("one"))


def test_a_band_must_be_a_curve_axis(scratch):
    from helpers import plan
    errand, conf, _ = plan(raw(errand__cfgs__one__sweeps=["pdf"], errand__cfgs__one__plot_points=["pdf"], plot={"curves": {"band": ["pdf"]}}), scratch)
    with pytest.raises(HeimdallError, match="not a curve axis"):
        plot_checks.check_figures(errand, conf)
    errand, conf, _ = plan(raw(errand__cfgs__one__sweeps=["pdf"], plot={"curves": {"band": ["pdf"]}}), scratch)
    plot_checks.check_figures(errand, conf)


def test_the_root_pages_get_an_index(scratch):
    """V70, V601: in the one shell, a section per cell, each page by its PNG (linked to its PDF), else an embedded PDF."""
    for name in ("cell_a/d01.png", "cell_a/d01.pdf", "cell_b/d01.pdf"):
        (scratch / name).parent.mkdir(parents=True, exist_ok=True)
        (scratch / name).write_bytes(b"x")
    index = plot.write_index(scratch, "run <1>", [("cell_a", "cell_a/d01", scratch / "cell_a" / "d01"),
                                                  ("cell_b", "cell_b/d01", scratch / "cell_b" / "d01"),
                                                  ("cell_b", "cell_b/gone", scratch / "cell_b" / "gone")])
    text = index.read_text(encoding="utf-8")
    assert "<title>run &lt;1&gt;</title>" in text and 'data-shell="gallery"' in text and text.count("<h3>") == 2
    assert text.index('id="s-cell_a"') < text.index('id="s-cell_b"') and 'href="#s-cell_b"' in text   # its contents
    assert '<a href="cell_a/d01.pdf"><img src="cell_a/d01.png"' in text
    assert '<object data="cell_b/d01.pdf"' in text and "gone" not in text


def test_a_sets_gallery_links_its_sets_and_its_summary_and_every_link_resolves(scratch):
    """V601: plots/<set>/index.html links the sets' index and the set's summary.html; every href resolves."""
    import re
    run = scratch / "linked"
    for name in ("plots/totality/em/d01.png", "plots/totality/em/d01.svg", "plots/totality/em/d01.pdf",
                 "statistics/totality/summary.html"):
        (run / name).parent.mkdir(parents=True, exist_ok=True)
        (run / name).write_bytes(b"x")
    (run / "statistics/totality/numbers").mkdir(parents=True)
    where = run / "plots" / "totality"
    index = plot.write_index(where, "run · totality", [("em", "em/d01", where / "em" / "d01")])
    assert plot.write_sets_index(run / "plots", "run") is not None
    for page in (index, run / "plots" / "index.html"):
        hrefs = [h for h in re.findall(r'(?:href|src|data)="([^"#]+)', page.read_text(encoding="utf-8"))]
        assert hrefs and all((page.parent / h).is_file() for h in hrefs), hrefs
    text = index.read_text(encoding="utf-8")
    assert 'href="../index.html">all sets' in text and 'href="../../statistics/totality/summary.html">summary' in text


def test_mpl_draws_a_texts_lines_apart(scratch):
    """V71: mpl reads output.dpi; a text's \\newline is a line break, each line with its math closed (V47)."""
    validated(scratch, output={"dpi": 100})
    mpl = plot_figures.mpl()
    assert mpl._text(r"$a \newline b$") == "$a$\n$b$" and mpl.INDEX and mpl.colour("#00000080") == "#000000"   # its alpha goes as alpha=


def test_mpl_saves_the_same_bytes_each_time(scratch):
    """Round 23 P0.5: a page drawn twice is the same file, PDF and SVG, so a hash says whether a drawing changed."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    mpl = plot_figures.mpl()
    for fmt in ("pdf", "svg"):
        made = []
        for n in (1, 2):
            fig, ax = plt.subplots()
            ax.plot([0, 1, 2], [1, 3, 2], label="a")
            ax.legend()
            mpl.save(fig, str(scratch / f"{n}.{fmt}"), fmt)
            plt.close(fig)
            made.append((scratch / f"{n}.{fmt}").read_bytes())
        assert made[0] == made[1], fmt
        assert b"CreationDate" not in made[0] and b"<dc:date>" not in made[0]


@pytest.mark.parametrize(("y_range", "values", "expected_y"), [
    (["default", 1.0], [1.5, 5.0], 1),
    ([-1.0, "default"], [-2.0, -5.0], -1),
])
def test_mpl_marks_values_outside_explicit_y_limits(y_range, values, expected_y):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    mpl = plot_figures.mpl()
    fig, ax = plt.subplots(figsize=(2, 2), dpi=100)
    ax.set_xlim(0, 1)
    ax.set_ylim(-1, 1)
    curves = [
        {"edges": [0.2, 0.8], "low": [values[0]], "high": [values[0]], "color": "red",
         "linestyle": "-", "linewidth": 2, "alpha": 1, "zorder": 5},
        {"edges": [0.2, 0.8], "low": [values[1]], "high": [values[1]], "color": "blue",
         "linestyle": "-", "linewidth": 2, "alpha": 1, "zorder": 6},
    ]
    mpl._overflow_marks(ax, curves, y_range)
    fig.canvas.draw()
    lines = ax.lines
    assert len(lines) == 2
    assert [line.get_color() for line in lines] == ["red", "blue"]
    assert lines[0].get_xdata() == pytest.approx([0.2, 0.5])
    assert lines[1].get_xdata() == pytest.approx([0.5, 0.8])
    assert all(not line.get_clip_on() and line.get_linewidth() < 2 for line in lines)
    offset = 2 / ax.get_window_extent().height
    position = 1 + offset if expected_y > 0 else -offset
    assert all(line.get_ydata()[0] == pytest.approx(position) for line in lines)
    plt.close(fig)


def mpl_marks(curves, y_range, *, ratio_gap=None, logy=False, xlim=(0, 1), ylim=(-1, 1)):
    """mpl's overflow marks on a 2 × 2 inch figure: the main axes (above a ratio axes `ratio_gap` apart, as
    hspace), and the marks drawn, as (colour, x0, x1, y in axes fractions)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if ratio_gap is None:
        fig, ax = plt.subplots(figsize=(2, 2), dpi=100)
        rax = None
    else:
        fig, (ax, rax) = plt.subplots(2, 1, sharex=True, figsize=(2, 2), dpi=100, gridspec_kw={"hspace": ratio_gap})
    ax.set_xlim(*xlim)
    if logy:
        ax.set_yscale("log")
    ax.set_ylim(*ylim)
    before = len(ax.lines)
    plot_figures.mpl()._overflow_marks(ax, curves, y_range, rax)
    marks = [(line.get_color(), *line.get_xdata(), line.get_ydata()[0]) for line in ax.lines[before:]]
    height = ax.get_window_extent().height
    plt.close(fig)
    return marks, 2 / height


def one_bin(colour, value, edges=(0.2, 0.8), linewidth=2):
    values = [value] * (len(edges) - 1)
    return {"edges": list(edges), "low": values, "high": values, "color": colour, "linestyle": "-",
            "linewidth": linewidth, "alpha": 1, "zorder": 5}


def test_mpl_marks_the_nearest_first_and_only_within_x():
    marks, _ = mpl_marks([one_bin("red", 9.0), one_bin("blue", 1.5), one_bin("green", 3.0)], ["default", 1.0])
    assert [(c, round(a, 3), round(b, 3)) for c, a, b, _ in marks] == [("blue", 0.2, 0.4), ("green", 0.4, 0.6),
                                                                       ("red", 0.6, 0.8)]
    clipped, _ = mpl_marks([one_bin("red", 2.0, edges=(-0.5, 0.5))], ["default", 1.0])
    assert [(round(a, 3), round(b, 3)) for _, a, b, _ in clipped] == [(0.0, 0.5)]
    other, _ = mpl_marks([one_bin("red", 2.0), one_bin("blue", 2.0, edges=(0.2, 0.5, 0.8))], ["default", 1.0])
    assert len(other) == 3 and other[0][0] == "red" and other[0][1:3] == pytest.approx([0.2, 0.8])   # per shared bin


def test_mpl_marks_no_empty_bin_on_a_log_axis():
    marks, offset = mpl_marks([one_bin("red", 0.0), one_bin("blue", 0.05)], [0.1, "default"], logy=True, ylim=(0.1, 10))
    assert [(c, y) for c, _, _, y in marks] == [("blue", pytest.approx(-offset))]


@pytest.mark.parametrize("gap, inside", [(0.0, True), (0.5, False)])
def test_mpl_lower_marks_go_inside_a_joined_ratio_pad(gap, inside):
    marks, offset = mpl_marks([one_bin("red", -2.0)], [-1.0, "default"], ratio_gap=gap)
    assert [y for *_, y in marks] == [pytest.approx(offset if inside else -offset)]
    above, offset = mpl_marks([one_bin("red", 2.0)], ["default", 1.0], ratio_gap=gap)
    assert [y for *_, y in above] == [pytest.approx(1 + offset)]                     # the top always has room


def test_mpl_collects_curve_bins_for_overflow_marks():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import yoda
    import yoda.plotting.utils as putils

    estimate = yoda.BinnedEstimate1D([0.0, 1.0, 2.0], "/x")
    for i, value in enumerate((2.0, 5.0), start=1):
        estimate.bin(i).setVal(value)
        estimate.bin(i).setErr(0.0)
    mpl = plot_figures.mpl()
    curve = {"label": "curve", "scatter": putils.mkPlotFriendlyScatter(estimate), "object": estimate, "look": {},
             "fill": None, "index": 0, "layer": 0, "band": False, "markers": False}
    style = plot_style.base_style()
    fig, ax = plt.subplots()
    _, overflow = mpl._curves(ax, None, [curve], None, mpl._pens([curve], style), style, (0.0, False))
    assert len(overflow) == 1 and overflow[0]["color"] == plot_style.palette_of(style["curves"]["palette"])[0]
    assert overflow[0]["edges"].tolist() == [0.0, 1.0, 2.0]
    assert overflow[0]["low"].tolist() == overflow[0]["high"].tolist() == [2.0, 5.0]
    plt.close(fig)


@pytest.mark.parametrize("label, latex", [
    ("E_{T} > 4 GeV", "$E_{T}$ > 4 GeV"), ("#hat{p}_{T} > 2 GeV", r"$\hat{p}_{T}$ > 2 GeV"),
    ("p_{T0}^{ref} = 3.0 GeV", r"$p_{T0}^{\mathrm{ref}}$ = 3.0 GeV"), ("anti-k_{T}", "anti-$k_{T}$"),
    ("27x920 GeV (#sqrt{s} = 318.1 GeV)", r"27x920 GeV ($\sqrt{s}$ = 318.1 GeV)"), ("e^{-}", "$e^{-}$"),
    ("MPI_{on}", r"$\mathrm{MPI}_{\mathrm{on}}$"), ("MSTW 2008 LO", "MSTW 2008 LO"), ("PDF4LHC21_40", "PDF4LHC21_40")])
def test_natural_latex_is_what_a_physicist_writes(label, latex):
    """V79: the configs' migration. Symbols in math, one letter italic, words upright; plain text as is."""
    from runner import labels
    assert labels.natural(label) == latex


def test_a_tlatex_label_in_a_run_toml_is_refused_with_its_latex(scratch):
    """V79 (B5)."""
    with pytest.raises(HeimdallError, match="is TLatex") as error:
        parse(raw(quantities__pdf__labels=["E_{T} > 4", "b"]), scratch)
    assert error.value.hint == "write '$E_{T}$ > 4'"
    with pytest.raises(HeimdallError, match="is TLatex"):
        validated(scratch, figures={"o": {"class": "overlay", "objects": ["d01-*"], "labels": ["k_{T}"]}})
    validated(scratch, titles={"top_center": "$E_T$ jets"}, data={"file": "jets_data.yoda", "legend": "ZEUS", "map": {"d01-x01-y01": "/REF/X/d01"}})


# ── one drawing of a Run at a time ────────────────────────────────────────────────────────────────────────

HOLD = """import fcntl, json, os, sys, time
handle = open(sys.argv[1], "a+", encoding="utf-8")
fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
handle.seek(0); handle.truncate(); handle.write(json.dumps({"pid": os.getpid(), "run": None, "since": 0}) + "\\n"); handle.flush()
print("held", flush=True)
time.sleep(60)
"""


def held_by_another_process(folder: Path):
    """A child process holding `folder`'s drawing lock with a real flock, as a drawing elsewhere would."""
    import subprocess
    import sys
    folder.mkdir(parents=True, exist_ok=True)
    child = subprocess.Popen([sys.executable, "-c", HOLD, str(folder / ".drawing.lock")], stdout=subprocess.PIPE, text=True,
                             encoding="utf-8")
    assert child.stdout.readline().strip() == "held"
    return child


def test_a_second_drawing_of_a_run_is_refused_naming_the_first_and_a_dead_holder_leaves_no_lock(scratch, monkeypatch):
    import json
    from runner import cli, house_status
    monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: [])
    run = scratch / "results" / "A" / "E" / "01_r"
    child = held_by_another_process(run)
    try:
        with pytest.raises(HeimdallError) as refused:
            with stages.drawing(run / "plot.toml"):
                pass
        assert f"is being drawn by pid {child.pid}" in refused.value.message
        assert refused.value.hint == f"heimdall runs -s pid:{child.pid}"
    finally:
        child.kill()
        child.wait()
    with stages.drawing(run / "plot.toml"):                                       # the kernel let it go with its process
        held = json.loads((run / ".drawing.lock").read_text(encoding="utf-8"))
        import os
        assert held["pid"] == os.getpid() and "since" in held
        with stages.drawing(run / "plot.toml"):                                   # within one drawing: the same one
            pass


def test_the_lock_names_a_live_runs_number(scratch, monkeypatch):
    from runner import cli, house_status, runs
    run = scratch / "results" / "A" / "E" / "02_r"
    child = held_by_another_process(run)
    try:
        monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: [("h", {"pid": child.pid, "started": 1.0})])
        listed = house_status.live_entries(runs.entries(), house_status.live_runs())
        number = next(n for n, (e, _) in enumerate(listed, 1) if e.pid == child.pid)
        with pytest.raises(HeimdallError) as refused:
            with stages.drawing(run / "plot.toml"):
                pass
        assert f"is being drawn by [{number}] (pid {child.pid})" in refused.value.message
        assert refused.value.hint == f"heimdall runs -w {number} follows it"
    finally:
        child.kill()
        child.wait()


def test_every_drawing_site_of_the_cli_takes_the_lock():
    """Each `plot.draw`, `measure.measure` and `_drawn` (their one pass, round 41 P4.2) call of cli.py and stages.py is
    inside `drawing(...)` (the lines before it, in its function)."""
    import inspect
    import re
    from runner import cli, stages
    found = 0
    for module in (cli, stages):
        lines = inspect.getsource(module).splitlines()
        sites = [i for i, line in enumerate(lines) if re.search(r"\b(plot\.draw|measure\.measure|_drawn)\(", line)
                 and not line.startswith("def ")]
        found += len(sites)
        for i in sites:
            start = max(j for j in range(i + 1) if lines[j].startswith("def "))
            assert any("with drawing(" in line for line in lines[start:i]), lines[i]
    assert found >= 1                          # stages.on_document's one pass


# ── the report stage ────────────────────────────────────────────────────────────────────────────────

def made_doc(path: Path):
    from runner import plotdoc
    configuration = plotdoc.DocConfiguration(key="one", folder="one", vary=[], plot_points=[], combine=[], fixed={})
    return plotdoc.Doc(path=path, assignment="A", name="E", plot={}, stats={}, quantities={},
                       configuration=configuration)


@pytest.fixture
def reports(monkeypatch, tmp_path):
    """report_plan.planned and report.build stubbed with their real signatures: what was asked, and a plan of the real type."""
    from runner import report, report_plan
    asked = []

    def planned(first, rest, out=None):
        asked.append(("planned", first, rest))
        return report_plan.Plan(name=first, title="", subtitle="", sources=[], sections=[],
                           out=tmp_path / "reports" / "A" / "E" / "01_r")

    def build(plan, say=print, should_stop=None):
        asked.append(("build",))
        return []
    monkeypatch.setattr(report_plan, "planned", planned)
    monkeypatch.setattr(report, "build", build)
    return asked


def test_the_report_stage_builds_after_a_whole_drawing_and_skips_when_failed_or_narrowed(tmp_path, reports, monkeypatch):
    from runner import cli_plot, report
    target = tmp_path / "results" / "A" / "E" / "01_r" / "plot.toml"
    said = []
    assert stages.report_after(made_doc(target), target, said.append, narrowed=None, failed=0) == 0
    assert reports == [("planned", str(target.parent), []), ("build",)]
    assert said[-1] == f"report: 01_r → {tmp_path / 'reports' / 'A' / 'E' / '01_r' / 'report.pdf'}"
    reports.clear()
    assert stages.report_after(made_doc(target), target, said.append, narrowed=None, failed=2) == 0
    assert said[-1] == "report: skipped, a page failed" and reports == []
    assert stages.report_after(made_doc(target), target, said.append, narrowed="--sets", failed=0) == 0
    assert said[-1] == "report: skipped, the drawing was narrowed (--sets)" and reports == []
    import argparse
    assert cli_plot.narrowed_by(argparse.Namespace(draw_sets="a", points=None)) == "--sets"
    assert cli_plot.narrowed_by(argparse.Namespace(draw_sets=None, points="1,2")) == "--points"
    assert cli_plot.narrowed_by(argparse.Namespace()) is None


def test_a_report_that_fails_is_said_and_is_one(tmp_path, reports, monkeypatch):
    from runner import cli, report

    def build(plan, say=print, should_stop=None):
        raise cli.HeimdallError("pdflatex is not there")
    monkeypatch.setattr(report, "build", build)
    target = tmp_path / "plot.toml"
    said = []
    assert stages.report_after(made_doc(target), target, said.append, narrowed=None, failed=0) == 1
    assert said == ["report: failed: pdflatex is not there"]


def test_a_short_figure_stays_inline_and_a_document_reads_back_as_it_was_written():
    import tomllib
    from runner import plotdoc
    figures = {"d01": {"objects": ["d01-x01-y01"], "axes": {"y": {"range": [1e-3, 1e3]}}},
               "d02": {"objects": ["d02-x01-y01"], "axes": {"y": {"range": [0, 1000]}}},
               "long": {"objects": ["d03-x01-y01", "d04-x01-y01"], "titles": {"top_center": "a title long enough to pass the width"},
                        "axes": {"y": {"range": [0, 1000], "scale": "log"}}},
               "styled": {"objects": ["d05-*"], "legend": {"position": "top-left"}}}
    data = {"source": {"format": FORMAT, "config": "Demo/t"}, "plot": {"figures": figures}}
    text = plotdoc.dumps(data)
    assert 'd01 = { objects = ["d01-x01-y01"], axes = { y = { range = [0.001, 1000.0] } } }' in text.splitlines()
    assert 'd02 = { objects = ["d02-x01-y01"], axes = { y = { range = [0, 1000] } } }' in text.splitlines()
    assert "[plot.figures.long]" in text and "[plot.figures.d01]" not in text
    assert all(len(line) <= plotdoc.INLINE_WIDTH for line in text.splitlines() if line.startswith(("d01 ", "d02 ", "styled ")))
    back = tomllib.loads(text)
    assert back["plot"]["figures"] == figures                                 # read, write, read: the same tables
    assert plotdoc.dumps(back) == text                                        # and a second write the same text


# ── curves.between: a page key, its two curves found on each page ─────────────────────────────────

def a_yoda(where: Path, name: str, edges: list[float]) -> Path:
    """A YODA text file holding /ana/d01-x01-y01 on `edges`, as Rivet writes an Estimate1D."""
    rows = "".join("1.000000e+00\t-1.000000e-01\t1.000000e-01\t\n" for _ in edges[1:])
    path = where / f"{name}.yoda"
    path.write_text("BEGIN YODA_ESTIMATE1D_V3 /ana/d01-x01-y01\nPath: /ana/d01-x01-y01\nType: Estimate1D\n---\n"
                    f"Edges(A1): [{', '.join(f'{e:.6e}' for e in edges)}]\nErrorLabels: [\"\"]\n"
                    f"nan\t---\t---\t\n{rows}nan\t---\t---\t\nEND YODA_ESTIMATE1D_V3\n", encoding="utf-8")
    return path


def two_curves(scratch, edges_b=(0.0, 1.0, 2.0, 3.0)):
    """The two pdf points' plans, as a page's folded curves, and each one's YODA."""
    from helpers import plan
    data = raw(errand__cfgs__one__sweeps=["pdf"])
    errand, _, first = plan(data, scratch)
    _, _, second = plan(data, scratch, point=1)
    folded = [(first, "/ana/d01-x01-y01", []), (second, "/ana/d01-x01-y01", [])]
    yodas = {first.point.name: a_yoda(scratch, "a", [0.0, 1.0, 2.0, 3.0]), second.point.name: a_yoda(scratch, "b", list(edges_b))}
    return errand, folded, yodas


def test_fill_between_finds_its_two_curves_on_each_page(scratch):
    errand, folded, yodas = two_curves(scratch)
    entries = [{"from": {"pdf": "NNPDF23lo"}, "to": {"pdf": "MSTW08lo"}, "colour": "#888888", "alpha": 0.2, "label": "{batch} PDFs"},
               {"from": {"pdf": "MSTW*"}, "to": {"pdf": ["NNPDF23lo"]}}]
    resolved = plot_style.fill_between_of(errand, entries, folded, yodas, "em/d01", fill=lambda text: text.replace("{batch}", "em"))
    assert resolved == [{"from": 1, "to": 0, "colour": "#888888", "alpha": 0.2, "label": "em PDFs"}, {"from": 0, "to": 1}]
    assert plot_style.fill_between_of(errand, "default", folded, yodas, "em/d01") == []


@pytest.mark.parametrize("entry, message", [
    ({"from": {"pdf": "all"}, "to": {"pdf": "MSTW08lo"}}, r"em/d01: curves.between\[1\].from matches 2 curve\(s\) of the page, not one"),
    ({"from": {"pdf": "MSTW08lo"}, "to": {"pdf": "!*"}}, r"curves.between\[1\].to matches 0 curve\(s\)")])
def test_fill_between_whose_filter_matches_no_curve_or_two_is_refused(scratch, entry, message):
    errand, folded, yodas = two_curves(scratch)
    with pytest.raises(HeimdallError, match=message):
        plot_style.fill_between_of(errand, [entry], folded, yodas, "em/d01")


def test_fill_between_two_curves_binned_differently_is_refused_naming_the_first_edge(scratch):
    errand, folded, yodas = two_curves(scratch, edges_b=(0.0, 1.0, 2.5, 3.0))
    entry = {"from": {"pdf": "MSTW08lo"}, "to": {"pdf": "NNPDF23lo"}}
    with pytest.raises(HeimdallError, match="its two curves are binned differently: 3 bins against 3, the first difference at edge 2"):
        plot_style.fill_between_of(errand, [entry], folded, yodas, "em/d01")


@pytest.mark.parametrize("at, entries, message", [
    ("plot", {"from": {"pdf": "MSTW08lo"}}, "'between' must be a list"),           # the schema's, as it is read
    ("plot", [{"from": {"pdf": "MSTW08lo"}, "to": {"pdf": "NNPDF23lo"}, "color": "#000000"}], "did you mean 'colour'"),
    ("plot", [{"from": {"pdf": "MSTW08lo"}}], "a curves.between entry needs to, a curve filter"),
    ("set", [{"from": {"pfd": "MSTW08lo"}, "to": {"pdf": "NNPDF23lo"}}], "a set names 'pfd', which is not a quantity"),
    ("set_curves", [{"from": {"pdf": "MSTW08lo"}, "to": {"pdf": "NNPDF23lo"}}], "between: a value with its own look"),
    ("figure", [{"from": {"pdf": "MSTW08lo"}, "to": {"pdf": "CT18"}}], "CT18"),
    ("plot", [{"from": {"pdf": "MSTW08lo"}, "to": {"pdf": "NNPDF23lo"}, "alpha": 1.5}], "alpha = 1.5 must be from 0 to 1"),
    ("plot", [{"from": {"pdf": "MSTW08lo"}, "to": {"pdf": "NNPDF23lo"}, "label": 3}], "a curves.between label is text"),
    ("mpl", [{"from": {"pdf": "MSTW08lo"}, "to": {"pdf": "NNPDF23lo"}, "colour": "kGray"}], "colour = 'kGray' is not one")])
def test_fill_between_is_checked_at_plan_time_wherever_it_is_written(scratch, at, entries, message):
    table = {"curves": {"between": entries}}
    plot_ = {"plot": {**table}, "mpl": {**table},
             "set": {"sets": {"pdfs": {"pages": "none"}}, "figures": {"d01": {"objects": ["d01-*"], "sets": ["pdfs"], **table}}},
             "set_curves": {"sets": {"pdfs": {"pages": "none", **table}}},     # a set's curves is its curve filter
             "figure": {"figures": {"d01": {"objects": ["d01-*"], **table}}}}[at]
    with pytest.raises(HeimdallError, match=message) as caught:
        plot_checks.validate(parse(raw(errand__cfgs__one__sweeps=["pdf"], plot=plot_), scratch))
    if at == "set_curves":
        assert "a set's curves is its curve filter" in caught.value.hint


def test_mpl_cycles_mkhtmls_line_styles_when_the_palette_wraps(scratch):
    """Round 08 P1.3: curves.lines, as mkhtml's LineProperties: the palette's colours in turn, all solid, then the
    next style each time the palette wraps; a curve's own colour or line is its own. A style it does not know is
    refused."""
    mpl = plot_figures.mpl()
    style = plot_style.merge_style(plot_style.base_style(), {"curves": {"palette": "paint"}})      # five colours: the sixth wraps
    five = plot_style.palette_of("paint")
    curves = [{"look": {}} for _ in range(6)] + [{"look": {"colour": "#000000"}}, {"look": {"line": "dotted"}}]
    pens = mpl._pens(curves, style)
    assert [p["linestyle"] for p in pens] == ["-"] * 5 + ["--", "-", ":"]
    assert [p["color"] for p in pens[:6]] == five + five[:1]
    assert pens[6]["color"] == "#000000" and pens[0]["linewidth"] == style["curves"]["width"]
    with pytest.raises(HeimdallError, match="curves.lines"):
        validated(scratch, curves={"lines": ["solid", "wavy"]})


@pytest.mark.parametrize("own, given, colour, fallback, alpha", [
    (0.3, {"curves.alpha"}, "#0000FF80", 1.0, 0.3),         # its own key first
    ("default", {"curves.alpha"}, "#0000FF80", 1.0, 0.25),  # "default" is as if left out: the style's, set above base
    (None, set(), "#0000FF80", 1.0, 128 / 255),             # the style's left at base.toml's: the colour's own
    (None, set(), "#0000FF", 0.7, 0.7),                     # no aa: base.toml's
])
def test_mpl_finds_each_alpha_as_paint_does(own, given, colour, fallback, alpha):
    """Round 08 P2.6: an alpha is its own key; else the style-wide key a layer above base.toml sets (the page's
    [style]); else the colour's aa / 255; else base.toml's (Paint's alphaOf)."""
    mpl = plot_figures.mpl()
    style = plot_style.base_style()
    style["curves"]["alpha"] = 0.25
    assert mpl._alpha(own, frozenset(given), "curves.alpha", style, colour, fallback) == pytest.approx(alpha)
    assert mpl._given({"curves": {"alpha": 0.25, "fill": "default"}, "output": {"dpi": 50}}) == {"curves.alpha", "output.dpi"}
    pens = mpl._pens([{"look": {"colour": "#0000FF80"}, "fill": mpl._fill_of({"style": {"fill": "zero"}}, style)}], style)
    assert pens[0]["color"] == "#0000FF" and pens[0]["alpha"] == pytest.approx(128 / 255)
    assert pens[0]["fill"]["alpha"] == pytest.approx(128 / 255)


@pytest.mark.parametrize("style, message", [
    ({"axes": {"x": {"ticks": 0}}}, "axes.x.ticks"), ({"axes": {"y": {"ticks": "few"}}}, "axes.y.ticks"),
    ({"axes": {"x": {"ticks": 2.5}}}, "axes.x.ticks"), ({"axes": {"grid": "minor"}}, "axes.grid"),
    ({"output": {"aspect": 0}}, "output.aspect"), ({"output": {"background": "white"}}, "output.background"),
    ({"ratio": {"ticks": 0}}, "ratio.ticks"), ({"ratio": {"ticks": []}}, "ratio.ticks"),
    ({"axes": {"x": {"ticks": 3}}}, r"count = 3"), ({"axes": {"x": {"ticks": {}}}}, "axes.x.ticks"),
    ({"axes": {"x": {"ticks": {"count": 0}}}}, "axes.x.ticks"), ({"axes": {"x": {"ticks": {"count": 2.5}}}}, "axes.x.ticks"),
    ({"axes": {"y": {"ticks": {"interval": 0}}}}, "axes.y.ticks"), ({"ratio": {"ticks": {"interval": -0.1}}}, "ratio.ticks"),
    ({"ratio": {"ticks": {"step": 0.1}}}, "ratio.ticks"), ({"axes": {"y": {"minor": -1}}}, "axes.y.minor"),
    ({"ratio": {"minor": "few"}}, "ratio.minor"), ({"axes": {"title_pad": [1.0]}}, "axes.title_pad"),
    ({"axes": {"title_pad": [1.0, -2.0]}}, "axes.title_pad"), ({"axes": {"y": {"margin": -0.1}}}, "axes.y.margin"),
    ({"ratio": {"divisions": 512}}, "divisions"), ({"axes": {"title_offset": [1.0, 0.0]}}, "title_offset"),
])
def test_ticks_grid_aspect_and_background_are_checked(scratch, style, message):
    """Round 08 P3.1, P3.2, round 25: an axis's ticks take "auto" or a table of count (a whole 1 to 99) and interval
    (above 0), axes.grid none, major or both, output.aspect "auto" or a positive number, output.background a colour or
    "none"."""
    validated(scratch, axes={"x": {"ticks": {"count": 3}, "minor": 0},
                             "y": {"ticks": {"count": 4, "interval": 0.5}, "minor": "auto", "margin": 0.2},
                             "grid": "both", "title_pad": ["auto", 4.0]},
              ratio={"ticks": {"interval": 0.1}, "minor": 2}, output={"background": "none"})
    with pytest.raises(HeimdallError, match=message):
        validated(scratch, **style)


def test_mpl_draws_palatino_without_latex():
    """Round 08 P1.3: output.font = "palatino" (mkhtml's) is TeX Gyre Pagella, or the first Palatino a machine has,
    for the text and the math; no LaTeX run."""
    style = plot_style.base_style()
    style["output"]["font"] = "palatino"
    rc = plot_figures.mpl()._rc(style)
    assert rc["font.family"] == "serif" and rc["font.serif"][0] == "TeX Gyre Pagella"
    assert rc["mathtext.fontset"] == "custom" and rc["mathtext.it"] == "TeX Gyre Pagella:italic"
    assert "text.usetex" not in rc


def test_mpl_lays_a_curve_on_the_references_bins_by_mkhtmls_weighted_mean():
    """Round 08 P1.4: the ratio pad's curve on the reference's bins. Bins that match one to one keep the curve's
    numbers (YODA's reshape's); finer bins merge into their mean weighted by the inverse of each one's relative
    variance, each counted once (YODA's rebinTo counts a bin's first twice); a bin they do not cover exactly, or
    that holds a void bin, is NaN."""
    yoda = pytest.importorskip("yoda")
    import numpy as np
    import yoda.plotting.utils as putils
    mpl = plot_figures.mpl()

    def scatter(edges, ys, errs):
        s = yoda.Scatter2D()
        for a, b, y, e in zip(edges[:-1], edges[1:], ys, errs):
            s.addPoint(yoda.Point2D(0.5 * (a + b), y, 0.5 * (b - a), e))
        return s

    ref = np.array([0.0, 1.0, 2.0, 3.0])
    same = scatter(ref, [2.0, 4.0, 1.0], [0.2, 1.0, 0.5])
    y, errs = mpl.on_bins(ref, same)
    yoda_y, _, yoda_errs = putils.reshape(0.5 * (ref[:-1] + ref[1:]), ref, same, True)
    assert np.allclose(y, yoda_y) and np.allclose(errs, yoda_errs)

    fine = scatter(np.array([0.0, 0.5, 1.0, 2.0, 2.5, 3.0]), [2.0, 4.0, 3.0, float("nan"), 1.0], [0.2, 0.8, 0.3, 0.1, 0.1])
    y, errs = mpl.on_bins(np.array([0.0, 1.0, 2.0, 3.0, 4.0]), fine)
    w = np.array([1 / 0.1 ** 2, 1 / 0.2 ** 2])                           # relative errors 0.1 and 0.2
    assert np.isclose(y[0], (w @ [2.0, 4.0]) / w.sum())
    assert np.isclose(errs[0, 0], np.sqrt((w[0] * 0.2) ** 2 + (w[1] * 0.8) ** 2) / w.sum()) and np.isclose(errs[1, 0], errs[0, 0])
    assert np.allclose([y[1], errs[0, 1]], [3.0, 0.3])
    assert np.isnan(y[2]) and np.isnan(y[3])                            # a void bin; a bin not covered


def test_mpl_puts_an_auto_legend_where_paint_chose():
    """Round 08 P1.4: legend.position = "auto" is the place Paint's mkhtml rule chose, read from the ranges: a
    corner, or the middle of an edge or of the frame, anchored there; the text right-aligned only at the right."""
    pytest.importorskip("matplotlib")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    mpl = plot_figures.mpl()
    style = plot_style.base_style()
    style["legend"]["position"] = "auto"
    codes = {"top-center": "upper center", "center": "center", "middle-left": "center left",
             "middle-right": "center right", "bottom-center": "lower center", "top-left": "upper left"}
    for chosen, loc in codes.items():
        fig, ax = plt.subplots()
        line, = ax.plot([0, 1], [0, 1])
        legend = mpl._legend(fig, ax, [line], ["a"], "", style, chosen)
        assert legend._loc == matplotlib.legend.Legend.codes[loc], chosen
        assert legend._alignment == ("right" if "right" in chosen else "left")
        plt.close(fig)


def test_mpl_centres_the_ratio_title_on_its_pad():
    """The ratio pad's y title is at the pad's middle even with axes.titles_at_ends, as Paint draws it."""
    mpl = plot_figures.mpl()
    style = plot_style.base_style()
    style["axes"]["titles_at_ends"] = True
    assert mpl._title_place("y", style)["loc"] == "top"
    assert mpl._title_place("y", style, centred=True)["loc"] == "center"


@pytest.mark.parametrize("log, limits, gone, kept", [(True, (95.0, 2e4), 100.0, 1000.0), (False, (0.0, 30000.0), 0.0, 5000.0)])
def test_mpl_leaves_out_the_main_pads_label_at_the_joint(log, limits, gone, kept):
    """Round 08: as Paint's, the main pad's lowest y label, within one label's height of a joined ratio pad, is
    not written: "10²" just above a frame starting at 95, or the "0" of a linear one; the next label is."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    mpl = plot_figures.mpl()
    fig, ax = plt.subplots(figsize=(4.67, 2.8))
    ax.set_yscale("log" if log else "linear")
    ax.set_ylim(*limits)
    ax.yaxis.set_major_formatter(mpl._below_joint(matplotlib, ax.yaxis.get_major_formatter(), ax, 8.0))
    fig.canvas.draw()
    written = {float(t): label.get_text() for t, label in zip(ax.get_yticks(), ax.get_yticklabels())}
    plt.close(fig)
    assert written[gone] == "" and written[kept] != ""


def test_mpl_sets_a_y_title_clear_of_its_labels_by_default():
    """Round 08, round 25: axes.title_pad's y "auto" is half a title's size from the tick labels; a number is that
    many points, and x's default is 2 points."""
    mpl = plot_figures.mpl()
    style = plot_style.base_style()
    assert style["axes"]["title_pad"] == [2.0, "auto"]
    assert mpl._title_place("y", style)["labelpad"] == pytest.approx(0.5 * style["text"]["title"])
    assert mpl._title_place("x", style)["labelpad"] == 2.0
    style["axes"]["title_pad"] = [2.0, 7.5]
    assert mpl._title_place("y", style)["labelpad"] == 7.5


def test_a_compare_figure_three_configurations_name_is_drawn_once_a_job(tmp_path, monkeypatch):
    """A sweep of three configurations, each naming one compare figure: stages.draw_compares draws it once, from the
    last document, whatever order the documents come in."""
    from dataclasses import replace
    from runner import stages
    keys = ("one", "two", "three")
    errand = parse(raw(plot={"output": {"dpi": 100}}), tmp_path)     # the real types: a fake once hid a TypeError
    figure = plot_figures.Figure(key="cmp", kind="compare", type="", name="cmp", objects=("d01-*",), labels=(),
                                 table={}, where="[plot.figures.cmp]", configurations=keys)
    configuration = errand.pick(None)
    monkeypatch.setattr(plot_figures, "figures", lambda e: [figure])
    monkeypatch.setattr(plot, "compared", lambda e, f: [plot_checks.Compared(k, errand, None, members=["m"]) for k in keys])
    monkeypatch.setattr(plot, "drawable", lambda members: (list(members), []))
    monkeypatch.setattr(plot, "compare_pages", lambda e, f, sets: ["page"])
    monkeypatch.setattr(plot, "logs_of", lambda plans: None)
    drawn = []
    from draw.graph import Pass                                        # round 41: every figure listed, one pass
    monkeypatch.setattr(plot, "_listed", lambda e, made, title, say, group: drawn.append(title) or Pass([], lambda o: 0))
    found = []
    for key in keys:
        target = tmp_path / key / "plot.toml"
        target.parent.mkdir()
        found.append((errand, target, replace(configuration, key=key), ["m"]))
    assert stages.draw_compares(found, lambda line: None) == 0
    assert len(drawn) == 1
    drawn.clear()                                                     # a queued sweep: each member its own job
    after = []
    for one in found:
        assert stages.draw_compares([one], lambda line: None, sweep=keys) == 0
        after.append(len(drawn))
    assert after == [0, 0, 1]                                         # drawn once, by the sweep's last member naming it


def test_base_style_is_parsed_once_a_change(tmp_path, monkeypatch):
    """base.toml is parsed once, and again when its text changes; each caller gets its own copy."""
    import shutil
    import tomllib
    from runner.paths import heimdall_root
    copy = tmp_path / "framework" / "plot" / "style" / "base.toml"
    copy.parent.mkdir(parents=True)
    shutil.copy(heimdall_root() / "framework" / "plot" / "style" / "base.toml", copy)
    monkeypatch.setattr(plot_style, "heimdall_root", lambda: tmp_path)
    plot_style._parsed_style.cache_clear()
    parsed, loads = [], tomllib.loads
    monkeypatch.setattr(plot_style.tomllib, "loads", lambda text, **k: parsed.append(1) or loads(text, **k))
    first = plot_style.base_style()
    first.clear()                                                      # a caller's change is its own
    assert plot_style.base_style() and len(parsed) == 1
    copy.write_text(copy.read_text(encoding="utf-8") + "\n# changed\n", encoding="utf-8")   # at once: one mtime tick
    assert plot_style.base_style() and len(parsed) == 2


class _Recording(__import__("concurrent.futures").futures.Executor):
    """The command's pool's stand-in of the real kind (an Executor): it runs each job in-process."""

    def submit(self, fn, *args, **kwargs):
        done = __import__("concurrent.futures").futures.Future()
        done.set_result(fn(*args, **kwargs))
        return done


def _workers_drawn(monkeypatch, tmp_path, cores, settings) -> list:
    """The slots `draw.pool` asks its pool for (round 41: the command's one pool, V542), each page's files touched."""
    from draw import pool
    mpl = plot_figures.mpl()
    sizes = []
    monkeypatch.setattr(pool, "_executor", lambda workers, tasks: sizes.append(workers) or _Recording())
    monkeypatch.setattr(mpl, "_page", lambda page, settings, named=None: [Path(f).touch() for f in (named or {}).values()])
    monkeypatch.setattr(pool.os, "sched_getaffinity", lambda pid: set(cores), raising=False)
    pages = [plot_figures.Page(f"s/d{i:02d}", tmp_path / f"d{i:02d}.toml", tmp_path / "mpl" / f"d{i:02d}",
                               document={"page": {"heatmap": True}}) for i in range(10)]
    assert mpl.draw({"s": pages}, settings, lambda line: None) == 0
    return sorted(set(sizes))


def test_mpl_draws_with_as_many_workers_as_its_affinity_allows_capped_by_plot_workers(monkeypatch, tmp_path):
    assert _workers_drawn(monkeypatch, tmp_path, {0, 1}, {}) == [2]                   # taskset -c 0-1: two, not every core
    assert _workers_drawn(monkeypatch, tmp_path, range(16), {}) == [4]                # [plot] workers, default 4
    assert _workers_drawn(monkeypatch, tmp_path, range(16), {"workers": 6}) == [6]
    assert _workers_drawn(monkeypatch, tmp_path, range(16), {"workers": 1}) == []     # one: in-process, no pool


def test_plot_workers_below_one_is_refused(scratch):
    validated(scratch, workers=3)
    with pytest.raises(HeimdallError, match="workers"):
        validated(scratch, workers=0)


def test_a_heat_map_the_engine_refuses_is_said_with_paints_words(scratch):
    """Round 23 P2.4: heatmapRefusal is the engine's, so a drawing without Paint refuses as Paint did."""
    from paint_goldens import GOLDEN
    pages = [plot_figures.Page(name, scratch / f"{name}.toml", scratch / name, object="/photo_eic/d90-x01-y01",
                               document={"page": {"name": name, "heatmap": True, "x_range": x_range},
                                         "curve": [{"yoda": str(GOLDEN / "inputs" / "h2.yoda"), "path": "/photo_eic/d90-x01-y01",
                                                    "label": "h"}]})
             for name, x_range in (("kept", [0.5, 2.5]), ("missed", [5, 9]))]
    assert plot._computed(pages) == {"missed": "[page].x_range [5, 9] misses the heat map's 0 to 4"}
    assert pages[0].ranges == {"heatmap": True} and (pages[0].computed.x.lo, pages[0].computed.x.hi) == (0.0, 3.0)
    assert pages[1].computed is None and pages[1].ranges == {}


def test_a_label_block_cites_only_its_fields_and_not_the_legends_corner(scratch):
    """Round 32 C3: [plot.label]'s text may cite {analysis}, {summary}, {experiment}, {year}, {energy}, {inspire}, {run};
    any other field is refused, and so is a shown block in the corner legend.position names."""
    validated(scratch, label={"show": True, "text": "{experiment} {year}: {summary} ({energy}), {run}", "place": "bottom-left"},
              legend={"position": "top-left"})
    with pytest.raises(HeimdallError, match=r"cites \{lumi\}"):
        validated(scratch, label={"text": "{lumi}"})
    with pytest.raises(HeimdallError, match="where the legend is"):
        validated(scratch, label={"show": True, "place": "top-right"}, legend={"position": "top-right"})
    validated(scratch, label={"show": False, "place": "top-right"}, legend={"position": "top-right"})
