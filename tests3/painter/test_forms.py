"""Stats' forms and compositions (round 44 P3, R42 K7 K8, V558 V559): each form by its drawn structure on a fixture
table (artists, axes, marks, the CSV it returns), and the same bytes from two calls."""

from __future__ import annotations

import hashlib

import pytest

from painter.figures import forms
from painter.figures.forms import marks


@pytest.fixture(scope="module")
def look():
    from plots import plot_style
    return plot_style.stats_look()


def axes(look, size=(4.0, 3.0)):
    fig = forms.figure(look, size)
    return fig, fig.add_subplot()


def drawn_bytes(look, name, rows, encoding, tmp_path, fmt="svg") -> str:
    fig, ax = axes(look)
    forms.draw(name, ax, rows, encoding, look)
    path = tmp_path / f"{name}.{fmt}"
    forms.save(fig, path, look)
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ── P3.1: grid, contour, table ───────────────────────────────────────────────────────────────────────────────────────

GRID = [{"pdf": p, "jet_dr": d, "loss": 1.0 + k + 0.5 * j, "marks": "best" if (k, j) == (0, 0) else ""}
        for k, p in enumerate(("CT18", "MSHT20", "NNPDF40")) for j, d in enumerate((0.1, 0.4, 0.8, 1.2))
        if (k, j) != (2, 3)]
GRID_ENCODING = {"row": "pdf", "column": "jet_dr", "colour": "loss", "kind": "loss", "labels": {"jet_dr": "R"}}


def test_a_grid_of_three_by_four_with_a_hole_hatches_it_and_keeps_the_scales_range(look):
    fig, ax = axes(look)
    d = forms.draw("grid", ax, GRID, GRID_ENCODING, look)
    assert d.extra["shape"] == (3, 4) and d.extra["hatched"] == [("NNPDF40", 1.2)]
    assert d.mappable.get_array().count() == 11                                    # 12 cells, one masked
    assert (d.mappable.norm.vmin, d.mappable.norm.vmax) == (d.scale.lo, d.scale.hi)
    bar = forms.colour_bar(fig, d, ax, GRID_ENCODING, look)
    assert tuple(bar.mappable.get_clim()) == (d.scale.lo, d.scale.hi)
    assert d.columns == ("pdf", 0.1, 0.4, 0.8, 1.2) and d.rows[2][1.2] is None
    assert ax.get_xlabel() == "R" and d.marks == {"best": ["CT18"]}
    assert [t.get_text() for t in ax.get_yticklabels()] == ["★ CT18", "MSHT20", "NNPDF40"]
    assert len([t for t in ax.texts]) == 11                                         # each value printed, up to 12 × 12


def test_a_grid_spans_midpoints_and_goes_log_past_a_factor_100(look):
    from painter.figures.forms import grid
    assert grid.edges([1.0, 2.0, 4.0], False) == [0.5, 1.5, 3.0, 5.0]
    assert grid.edges([1.0, 100.0, 1000.0], True) == pytest.approx([10 ** -1, 10 ** 1, 10 ** 2.5, 10 ** 3.5])
    rows = [{"a": a, "b": b, "v": a * (1 + (b == "y"))} for a in (1.0, 10.0, 1000.0) for b in ("x", "y")]
    fig, ax = axes(look)
    forms.draw("grid", ax, rows, {"row": "b", "column": "a", "colour": "v"}, look)
    assert ax.get_xscale() == "log" and [t.get_text() for t in ax.get_yticklabels()] == ["x", "y"]


def test_a_duet_cells_number_sits_bottom_left_its_mark_centred_the_best_alone(look):
    rows = [{"q": q, "r": r, "loss": q + r, "marks": {(1.0, 1.0): "best top", (2.0, 1.0): "top"}.get((q, r), "")}
            for q in (1.0, 2.0) for r in (1.0, 2.0)]
    fig, ax = axes(look)
    d = forms.draw("grid", ax, rows, {"row": "r", "column": "q", "colour": "loss", "mark_cells": True}, look)
    assert all(t.get_ha() == "left" and t.get_va() == "bottom" for t in ax.texts) and len(ax.texts) == 4
    best, top = (next(a for a in ax.collections if a.get_label() == marks.NAMES[m]).get_offsets() for m in ("best", "top"))
    assert best.tolist() == [[1.0, 1.0]] and top.tolist() == [[2.0, 1.0]]     # the best's cell no ring; a ring centred
    assert d.marks == {"best": [(1.0, 1.0)], "top": [(1.0, 2.0)]}


def test_a_grid_takes_an_order_given_and_prints_no_value_past_twelve(look):
    rows = [{"r": f"p{i}", "c": f"q{j}", "v": float(i + j)} for i in range(13) for j in range(2)]
    fig, ax = axes(look)
    d = forms.draw("grid", ax, rows, {"row": "r", "column": "c", "colour": "v", "column_order": ["q1", "q0"]}, look)
    assert not ax.texts and d.columns == ("r", "q1", "q0")


def test_a_contour_refuses_a_word_axis_naming_it(look):
    from core.primitives.errors import HeimdallError
    fig, ax = axes(look)
    with pytest.raises(HeimdallError, match="pdf"):
        forms.draw("contour", ax, GRID, {"x": "jet_dr", "y": "pdf", "value": "loss"}, look)


def test_a_contour_draws_no_band_outside_its_samples(look):
    rows = [{"x": x, "y": y, "v": 1.0 + x * x + y} for x in (0.0, 1.0, 2.0) for y in (0.0, 1.0, 3.0) if (x, y) != (2.0, 3.0)]
    fig, ax = axes(look)
    d = forms.draw("contour", ax, rows, {"x": "x", "y": "y", "value": "v", "kind": "loss", "lines": True}, look)
    for path in (p for c in [d.mappable] for p in c.get_paths()):
        if len(path.vertices):
            assert path.vertices[:, 0].min() >= 0.0 and path.vertices[:, 0].max() <= 2.0
            assert path.vertices[:, 1].min() >= 0.0 and path.vertices[:, 1].max() <= 3.0
    assert not any("Delaunay" in n for n in d.notes) and any("lines at 1.5×, 2×" in n for n in d.notes)
    bar = forms.colour_bar(fig, d, ax, {"value": "v"}, look)                    # its bounds in a loss's figures
    fig.draw_without_rendering()
    shown = [t.get_text() for t in bar.ax.get_yticklabels() if t.get_text()]
    assert shown and all(len(t.replace(".", "").replace("−", "").lstrip("0")) <= 3 for t in shown), shown
    scattered = [{"x": x, "y": y, "v": x + y} for x, y in ((0, 0), (1, 0.3), (0.2, 1), (1.1, 1.2), (0.6, 0.5))]
    d = forms.draw("contour", axes(look)[1], scattered, {"x": "x", "y": "y", "value": "v"}, look)
    assert any("Delaunay" in n for n in d.notes)
    for path in d.mappable.get_paths():
        if len(path.vertices):
            assert path.vertices[:, 0].min() >= 0 and path.vertices[:, 0].max() <= 1.1


def test_a_table_cuts_at_25_rows_keeping_every_vetoed(look):
    rows = [{"point": f"p{k:02d}", "loss": 1.0 + k / 7, "marks": "vetoed" if k in (3, 30, 33) else ("best" if not k else "")}
            for k in range(40)]
    fig, ax = axes(look)
    d = forms.draw("table", ax, rows, {"columns": ["point", "loss"], "formats": {"loss": ".3f"}, "shade": {"loss": "loss"}},
                   look)
    assert [r["point"] for r in d.rows][-3:] == ["p24", "p30", "p33"] and len(d.rows) == 27
    assert d.notes == ["13 of 40 rows left out: the first 25 and every vetoed shown"]
    assert d.marks == {"best": ["p00"], "vetoed": ["p03", "p30", "p33"]}
    cells = d.artists[0].get_celld()
    assert cells[1, 0].get_text().get_text() == "★ p00" and cells[1, 1].get_text().get_text() == "1.000"
    assert d.scale.lo == pytest.approx(1.0)


def test_marks_read_words_or_lists_in_one_order():
    assert marks.of({"marks": "top, best"}, {}) == ("best", "top")
    assert marks.of({"m": ["flagged", "vetoed"]}, {"marks": "m"}) == ("vetoed", "flagged")
    assert marks.text("p", ("best", "top")) == "★○ p"


@pytest.mark.parametrize("name, rows, encoding", [("grid", GRID, GRID_ENCODING),
                                                   ("table", GRID, {"columns": ["pdf", "jet_dr", "loss"]})])
def test_twice_the_same_bytes(look, tmp_path, name, rows, encoding):
    assert drawn_bytes(look, name, rows, encoding, tmp_path) == drawn_bytes(look, name, rows, encoding, tmp_path)


# ── P3.2: bars, intervals, dots, tiles ───────────────────────────────────────────────────────────────────────────────

SHARES = [{"term": t, "set": s, "share": v} for s, parts in (("all", (0.85, 0.004, 0.146)), ("antikt", (0.88, 0.01, 0.11)))
          for t, v in zip(("pdf", "jet_dr", "residual"), parts)]


def test_stacked_bars_segments_sum_to_the_rows_length(look):
    fig, ax = axes(look)
    d = forms.draw("bars", ax, SHARES, {"row": "set", "segment": "term", "length": "share"}, look)
    assert d.extra["ends"] == pytest.approx({"all": 1.0, "antikt": 1.0})
    assert len([a for a in d.artists if a.__class__.__name__ == "BarContainer"]) == 6
    assert [t.get_text() for t in ax.get_yticklabels()] == ["all", "antikt"]


def test_bars_grouped_capped_signed_and_top(look):
    rows = [{"p": f"p{k}", "offset": v} for k, v in enumerate((0.5, -0.2, 40.0, 0.1))]
    fig, ax = axes(look)
    d = forms.draw("bars", ax, rows, {"row": "p", "length": "offset", "signed": True, "cap": 2.0, "top": 3,
                                      "orientation": "vertical"}, look)
    assert [r["p"] for r in d.rows] == ["p0", "p1", "p2"] and d.notes == ["1 bar(s) cut at 2 (▸)"]
    heights = [a.patches[0].get_height() for a in d.artists if a.__class__.__name__ == "BarContainer"]
    assert heights == [0.5, -0.2, 2.0]
    assert any(t.get_text() == "▸" for t in ax.texts)
    d = forms.draw("bars", axes(look)[1], SHARES, {"row": "term", "group": "set", "length": "share"}, look)
    widths = {round(a.patches[0].get_height(), 3) for a in d.artists if a.__class__.__name__ == "BarContainer"}
    assert widths == {0.4}                                                           # two groups share a slot


def test_intervals_draw_sections_in_order_with_their_labels(look):
    rows = [{"term": t, "q": q, "c": c, "lo": c - 0.1, "hi": c + 0.1, "lo2": c - 0.3, "hi2": c + 0.3,
             "marks": "best" if t == "a" else ""}
            for q, terms in (("pdf", ("a", "b")), ("jet_dr", ("c",)), ("algorithm", ("d", "e"))) for t, c in
            zip(terms, (1.0, 2.0))]
    fig, ax = axes(look)
    d = forms.draw("intervals", ax, rows, {"row": "term", "section": "q", "centre": "c", "low": "lo", "high": "hi",
                                          "low2": "lo2", "high2": "hi2", "reference": 1.5,
                                          "labels": {"jet_dr": "R"}}, look)
    assert d.extra["sections"] == ["pdf", "jet_dr", "algorithm"]
    assert [t.get_text() for t in ax.texts] == ["pdf", "R", "algorithm"]
    assert [t.get_text() for t in ax.get_yticklabels()] == ["★ a", "b", "c", "d", "e"]
    assert d.marks == {"best": ["a"]} and [r["term"] for r in d.rows] == ["a", "b", "c", "d", "e"]


@pytest.mark.parametrize("spread", ["swarm", "jitter"])
def test_dots_place_n_dots_a_row(look, spread):
    rows = [{"o": o, "loss": 1.0 + (k % 5) * 0.01 + 0.3 * j} for j, o in enumerate(("a", "b")) for k in range(7 + j)]
    fig, ax = axes(look)
    d = forms.draw("dots", ax, rows, {"row": "o", "value": "loss", "spread": spread, "summary": "box"}, look)
    assert d.extra["counts"] == {"a": 7, "b": 8}
    assert len([a for a in d.artists if a.__class__.__name__ == "PathCollection"]) == 15
    assert all(abs(r["offset"]) <= 0.36 for r in d.rows)


def test_tiles_lay_out_k_tiles(look):
    rows = [{"what": w, "n": v, "note": n} for w, v, n in (("points", 46, "6 fronts"), ("leader", 0.53, "P(rank 1)"),
                                                           ("tau", 0.75, ""), ("B", 200, "resamples"),
                                                           ("seconds", 3.4, ""))]
    fig, ax = axes(look)
    d = forms.draw("tiles", ax, rows, {"label": "what", "value": "n", "note": "note"}, look)
    assert len(d.extra["places"]) == 5 and len({p[1] for p in d.extra["places"]}) == 2      # four, then one
    assert "0.53" in [t.get_text() for t in ax.texts] and len(ax.texts) == 13


# ── P3.3: lines, steps, scatter, axes, tree ──────────────────────────────────────────────────────────────────────────

def test_two_lines_differ_in_dash(look):
    rows = [{"x": x, "y": x * k, "s": f"s{k}", "lo": x * k - 0.1, "hi": x * k + 0.1} for k in (1, 2) for x in (3, 1, 2)]
    fig, ax = axes(look)
    d = forms.draw("lines", ax, rows, {"x": "x", "y": "y", "series": "s", "band": ["lo", "hi"]}, look)
    assert d.extra["dashes"]["s1"] != d.extra["dashes"]["s2"]
    assert list(ax.lines[0].get_xdata()) == [1.0, 2.0, 3.0]


def test_steps_edges_are_the_bins(look):
    rows = [{"lo": lo, "hi": hi, "v": v, "e": 0.1} for lo, hi, v in ((0, 1, 2.0), (1, 2, 3.0), (2, 4, 1.0), (5, 6, 0.5))]
    fig, ax = axes(look)
    d = forms.draw("steps", ax, rows, {"low": "lo", "high": "hi", "value": "v", "error": "e", "thresholds": [2.5]}, look)
    assert d.extra["edges"][None] == [0, 1, 2, 4, 5, 6]
    stairs = [a for a in d.artists if a.__class__.__name__ == "StepPatch"]
    assert [list(s.get_data().edges) for s in stairs] == [[0, 1, 2, 4], [5, 6]]


def test_scatter_joins_only_the_subset(look):
    rows = [{"x": x, "y": x * x, "front": x in (1, 3), "marks": "best" if x == 1 else ""} for x in (3, 2, 1, 0)]
    fig, ax = axes(look)
    d = forms.draw("scatter", ax, rows, {"x": "x", "y": "y", "join": "front", "joined": "step", "reference": "diagonal"},
                   look)
    assert d.extra["joined"] == [(1.0, 1.0), (3.0, 9.0)] and d.marks == {"best": [1]}
    assert list(ax.lines[0].get_xdata()) == [1.0, 3.0]


def test_axes_scale_each_axis_apart(look):
    rows = [{"p": "a", "loss": 1.0, "cost": 10.0, "pdf": "CT18"}, {"p": "b", "loss": 3.0, "cost": 0.0, "pdf": "NNPDF"}]
    fig, ax = axes(look)
    d = forms.draw("axes", ax, rows, {"axes": ["loss", "cost", "pdf"], "colour": "loss", "kind": "loss", "row": "p"}, look)
    assert d.extra["scales"] == {"loss": ("number", 1.0, 3.0), "cost": ("number", 0.0, 10.0),
                                 "pdf": ("words", ["CT18", "NNPDF"])}
    b, a = ax.lines[0], ax.lines[1]                                          # a loss: the worst drawn first, the best on top
    assert list(a.get_ydata()) == [0.0, 1.0, 0.0] and list(b.get_ydata()) == [1.0, 0.0, 1.0]


# Field lines: four rows from the middle node to the middle node (b, y), one bundle; two alone at the edges.
FIELD = [{"p": "p8", "q": "a", "r": "x", "loss": 8.0}, {"p": "p9", "q": "c", "r": "z", "loss": 9.0}] + \
        [{"p": f"p{k}", "q": "b", "r": "y", "loss": 1.0 + k} for k in range(4)]
FIELD_ENCODING = {"axes": ["q", "r"], "colour": "loss", "kind": "loss", "row": "p",
                  "orders": {"q": ["a", "b", "c"], "r": ["x", "y", "z"]}}


def test_axes_take_an_order_given_for_a_words_axis(look):
    rows = [{"q": v, "loss": 1.0} for v in ("dr16", "dr02", "dr32")]
    fig, ax = axes(look)
    d = forms.draw("axes", ax, rows, {"axes": ["q", "loss"], "orders": {"q": ["dr02", "dr16"]}}, look)
    assert d.extra["scales"]["q"] == ("words", ["dr02", "dr16", "dr32"])          # one not given after, as it came


def test_field_lines_start_and_end_on_their_nodes_and_bow_apart_by_their_loss(look):
    fig, ax = axes(look)
    d = forms.draw("axes", ax, FIELD, {**FIELD_ENCODING, "paths": "field", "fan": 0.6}, look)
    assert d.extra["paths"] == "field" and "paths: field, fan 0.6: a bundle bowed apart by loss" in d.notes
    rows = ax.lines[:len(FIELD)]                                                   # the axes' own lines after
    ends = {(round(float(line.get_ydata()[0]), 9), round(float(line.get_ydata()[-1]), 9)) for line in rows}
    assert ends == {(0.0, 0.0), (0.5, 0.5), (1.0, 1.0)}                            # pinned at both nodes
    middles = [y[len(y) // 2] for y in (line.get_ydata() for line in rows[2:])]   # the bundle, worst first
    assert middles == sorted(middles, reverse=True)                                # best lowest
    assert middles[0] - middles[-1] == pytest.approx(0.6 * 0.5 * 4 / 8 * 3 / 4, rel=1e-3)   # fan × gap × 4 of 8
    for alone, at in ((rows[0], 1.0), (rows[1], 0.0)):                             # p9, p8: worst drawn first
        assert max(abs(y - at) for y in alone.get_ydata()) < 1e-9                  # a lone row does not bow


def test_field_fan_0_is_smooth_and_a_wide_fan_stays_inside_the_axes(look):
    fig, ax = axes(look)
    forms.draw("axes", ax, FIELD, {**FIELD_ENCODING, "paths": "smooth"}, look)
    smooth = [list(line.get_ydata()) for line in ax.lines[:len(FIELD)]]
    fig, ax = axes(look)
    forms.draw("axes", ax, FIELD, {**FIELD_ENCODING, "paths": "field", "fan": 0.0}, look)
    assert [list(line.get_ydata()) for line in ax.lines[:len(FIELD)]] == smooth
    fig, ax = axes(look)
    forms.draw("axes", ax, FIELD, {**FIELD_ENCODING, "paths": "field", "fan": 5.0}, look)
    ys = [y for line in ax.lines[:len(FIELD)] for y in line.get_ydata()]
    assert min(ys) >= -0.05 - 1e-9 and max(ys) <= 1.05 + 1e-9
    with pytest.raises(ValueError, match="paths is one of straight, smooth, field"):
        forms.draw("axes", ax, FIELD, {**FIELD_ENCODING, "paths": "curly"}, look)


def test_a_tree_places_its_leaves_in_the_clusterings_order(look):
    from stats.analyses import rankstats
    d_ = [[0, 0.1, 0.9, 0.8], [0.1, 0, 0.85, 0.9], [0.9, 0.85, 0, 0.2], [0.8, 0.9, 0.2, 0]]
    merges, order = rankstats.average_linkage(d_)
    rows = [{"parent": p, "child": c, "height": h} for p, c, h in merges]
    fig, ax = axes(look)
    d = forms.draw("tree", ax, rows, {"parent": "parent", "child": "child", "height": "height",
                                      "names": {0: "chi2", 1: "pull", 2: "shape", 3: "norm"}}, look)
    assert d.extra["order"] == order
    assert [t.get_text() for t in ax.get_xticklabels()] == [["chi2", "pull", "shape", "norm"][k] for k in order]


@pytest.mark.parametrize("name, rows, encoding", [
    ("bars", SHARES, {"row": "set", "segment": "term", "length": "share"}),
    ("dots", SHARES, {"row": "term", "value": "share", "spread": "jitter"}),
    ("lines", SHARES, {"x": "term", "y": "share", "series": "set"})])
def test_twice_the_same_bytes_again(look, tmp_path, name, rows, encoding):
    assert drawn_bytes(look, name, rows, encoding, tmp_path, "pdf") == drawn_bytes(look, name, rows, encoding, tmp_path,
                                                                                   "pdf")


# ── P3.4: compositions ───────────────────────────────────────────────────────────────────────────────────────────────

def test_compose_sides_share_the_axis_they_touch(look):
    from painter.figures.forms.compose import compose
    side = [{"jet_dr": d, "best": 1.0 + d} for d in (0.1, 0.4, 0.8, 1.2)]
    spec = {"composition": "sides", "main": {"form": "grid", "encoding": GRID_ENCODING},
            "top": {"form": "lines", "table": "side", "encoding": {"x": "jet_dr", "y": "best"}}}
    out, = compose(spec, {"": GRID, "side": side}, look)
    main, top = out.figure.axes[:2]
    assert main.get_xlim() == top.get_xlim() and set(out.drawn) == {"main", "top"}


def test_compose_facets_of_40_strata_make_two_pages_and_one_colour_range(look):
    from painter.figures.forms.compose import compose
    rows = [{"s": s, "x": x, "y": y, "v": 1.0 + s + x * y} for s in range(40) for x in (0, 1) for y in (0, 1)]
    spec = {"composition": "facets", "by": ["s"], "form": {"form": "grid", "encoding": {"row": "y", "column": "x",
                                                                                         "colour": "v", "kind": "loss"}}}
    outs = compose(spec, {"": rows}, look)
    assert [o.name for o in outs] == ["page-1", "page-2"] and [len(o.drawn) for o in outs] == [36, 4]
    ranges = {(d.scale.lo, d.scale.hi) for o in outs for d in o.drawn.values()}
    assert ranges == {(1.0, 41.0)}


def test_compose_facets_of_two_quantities_are_rows_by_columns(look):
    from painter.figures.forms.compose import compose, strata
    rows = [{"a": a, "b": b, "x": x, "y": 1.0} for a in ("p", "q") for b in (1, 2, 3) for x in (0, 1)]
    assert strata(rows, ["a", "b"]) == ([("p",), ("q",)], [(1,), (2,), (3,)])
    out, = compose({"composition": "facets", "by": ["a", "b"],
                    "form": {"form": "lines", "encoding": {"x": "x", "y": "y"}}}, {"": rows}, look)
    assert list(out.drawn)[:4] == ["a=p · b=1", "a=p · b=2", "a=p · b=3", "a=q · b=1"]


def test_compose_grid_facets_hold_the_same_cells_and_the_outer_panels_label_them(look):
    """Round 44 P5.4: a stratum missing a value still has its cell (hatched), so the panels align; the inner panels'
    tick labels go; a cell too small for its number prints none (layout.cell_room)."""
    from painter.figures.forms.compose import compose
    rows = [{"s": s, "x": x, "y": y, "v": 1.0 + x} for s in range(6) for x in range(6) for y in ("a", "b")
            if not (s == 1 and x == 5)]
    out, = compose({"composition": "facets", "by": ["s"], "form": {"form": "grid", "encoding": {
        "row": "y", "column": "x", "colour": "v", "kind": "loss"}}}, {"": rows}, look)
    assert {d.extra["shape"] for d in out.drawn.values()} == {(2, 6)}
    assert out.drawn["s=1"].extra["hatched"] == [("a", 5), ("b", 5)]
    panels = [ax for ax in out.figure.axes if ax.get_title()]
    labelled = [any(t.get_visible() and t.get_text() for t in ax.get_yticklabels()) for ax in panels]
    assert labelled[0] and not all(labelled)


def test_a_grid_too_small_for_its_numbers_prints_none(look):
    rows = [{"r": f"p{i}", "c": f"q{j}", "v": float(i + j)} for i in range(12) for j in range(12)]
    fig, ax = axes(look, (1.5, 1.5))
    forms.draw("grid", ax, rows, {"row": "r", "column": "c", "colour": "v"}, look)
    assert not ax.texts
    fig, ax = axes(look, (12.0, 9.0))
    forms.draw("grid", ax, rows, {"row": "r", "column": "c", "colour": "v"}, look)
    assert len(ax.texts) == 144


def test_compose_repeat_over_four_quantities_gives_a_six_panel_triangle(look):
    from painter.figures.forms.compose import compose
    rows = [{"a": a, "b": b, "c": 1.0, "d": 2.0, "loss": a + b} for a in (1.0, 2.0) for b in (1.0, 3.0)]
    out, = compose({"composition": "repeat", "pairs": ["a", "b", "c", "d"],
                    "form": {"form": "scatter", "encoding": {}}}, {"": rows}, look)
    assert len(out.drawn) == 6 and len(out.figure.axes) == 6
    assert sorted(out.drawn) == sorted(["a|b", "a|c", "a|d", "b|c", "b|d", "c|d"])


def test_compose_split_writes_a_figure_an_item_and_refuses_link(look):
    from painter.figures.forms.compose import compose
    from core.primitives.errors import HeimdallError
    outs = compose({"composition": "split", "by": "set", "form": {"form": "bars", "encoding": {"row": "term",
                                                                                               "length": "share"}}},
                   {"": SHARES}, look)
    assert [o.name for o in outs] == ["all", "antikt"]
    with pytest.raises(HeimdallError, match="explorer"):
        compose({"composition": "link"}, {}, look)


def test_compose_layer_and_concat(look):
    from painter.figures.forms.compose import compose
    rows = [{"x": x, "y": x * x, "front": x < 2} for x in (0.0, 1.0, 2.0)]
    out, = compose({"composition": "layer", "forms": [{"form": "scatter", "encoding": {"x": "x", "y": "y"}},
                                                      {"form": "lines", "encoding": {"x": "x", "y": "y"}}]},
                   {"": rows}, look)
    assert len(out.figure.axes) == 1 and list(out.drawn) == ["0:scatter", "1:lines"]
    out, = compose({"composition": "concat", "columns": 1, "panels": [
        {"form": "grid", "encoding": GRID_ENCODING}, {"form": "tiles", "table": "t", "encoding": {"label": "x", "value": "y"}}]},
        {"": GRID, "t": rows}, look)
    assert len(out.drawn) == 2 and len(out.figure.axes) == 3                       # two panels, the grid's colour bar


def test_no_form_holds_a_size_of_its_own():
    """Every text, marker, line and figure size a form or composition uses is the look's `[layout]` (round 52 P1.1;
    markers and lines the developer's, 2026-12-09): no literal size in the forms' files, a width of 0 (no edge) aside."""
    import re
    from pathlib import Path
    forms = Path(__file__).resolve().parents[2] / "framework3" / "painter" / "figures" / "forms"
    found = [f"{p.name}:{n}" for p in sorted(forms.glob("*.py")) for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
             if re.search(r"fontsize=\d|figsize=\(\d|markersize=\d|\bs=\d|linewidths?=(?!0\b)\d|elinewidth=\d|"
                          r"marker_size\"\] [*+]", line)]
    assert not found


def test_axes_nodes_in_a_table_a_marker_each_value_a_row_each_height(look):
    """nodes = "table": a marker a word on its axis, no name beside it; the words in a table left of the axes, a column
    an axis headed by its name, a row each height; it lies outside the axes and inside the figure once laid out."""
    rows = [{"p": "a", "q": "x", "r": "u", "loss": 1.0}, {"p": "b", "q": "y", "r": "v", "loss": 2.0},
            {"p": "c", "q": "z", "r": "u", "loss": 3.0}]
    fig, ax = axes(look, (6.0, 3.0))
    d = forms.draw("axes", ax, rows, {"axes": ["q", "r", "loss"], "colour": "loss", "kind": "loss", "row": "p",
                                      "nodes": "table", "box": False, "words": {"q": {"x": "ex"}}}, look)
    table = next(a for a in d.artists if type(a).__name__ == "Table")
    cells = [[t.get_text() for t in column] for column in table.columns]
    assert cells == [["q", "ex", "y", "z"], ["r", "u", "", "v"]]
    assert not any(t.get_text().strip() in ("x", "y", "z", "u", "v") for t in ax.texts)   # no name beside an axis
    assert sum(len(line.get_xdata()) for line in ax.lines if line.get_marker() == "o") == 5
    fig.canvas.draw()
    renderer, box, page = fig.canvas.get_renderer(), ax.get_window_extent(), fig.bbox
    extent = table.get_window_extent(renderer)
    assert extent.x1 <= box.x0 and extent.x0 >= page.x0 and not any(s.get_visible() for s in ax.spines.values())


def test_a_grids_column_group_names_never_overlap(look):
    """Group names are measured when drawn and each set on the lowest level it overlaps none on."""
    rows = [{"r": "a", "c": f"m{k}", "v": float(k)} for k in range(6)]
    groups = {"a long group name over one": ["m0"], "another long name": ["m1"], "short": ["m2", "m3"], "last": ["m4", "m5"]}
    fig, ax = axes(look)
    d = forms.draw("grid", ax, rows, {"row": "r", "column": "c", "colour": "v", "column_order": [f"m{k}" for k in range(6)],
                                      "column_groups": groups}, look)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    levels = next(a for a in d.artists if type(a).__name__ == "Levels")
    boxes = [t.get_window_extent(renderer) for t in levels.texts]
    assert len({round(b.y0) for b in boxes}) > 1
    assert not any(a.overlaps(b) for i, a in enumerate(boxes) for b in boxes[i + 1:])
