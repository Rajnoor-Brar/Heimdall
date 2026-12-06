"""Stats' forms and compositions (round 44 P3, R42 K7 K8): each form by its drawn structure on a fixture
table (artists, axes, marks, the CSV it returns), and the same bytes from two calls."""

from __future__ import annotations

import hashlib

import pytest

from plot.figures import forms
from plot.figures.forms import marks


@pytest.fixture(scope="module")
def look():
    from runner import plot_style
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
    bar = forms.colour_bar(fig, d, ax, GRID_ENCODING)
    assert tuple(bar.mappable.get_clim()) == (d.scale.lo, d.scale.hi)
    assert d.columns == ("pdf", 0.1, 0.4, 0.8, 1.2) and d.rows[2][1.2] is None
    assert ax.get_xlabel() == "R" and d.marks == {"best": ["CT18"]}
    assert [t.get_text() for t in ax.get_yticklabels()] == ["★ CT18", "MSHT20", "NNPDF40"]
    assert len([t for t in ax.texts]) == 11                                         # each value printed, up to 12 × 12


def test_a_grid_spans_midpoints_and_goes_log_past_a_factor_100(look):
    from plot.figures.forms import grid
    assert grid.edges([1.0, 2.0, 4.0], False) == [0.5, 1.5, 3.0, 5.0]
    assert grid.edges([1.0, 100.0, 1000.0], True) == pytest.approx([10 ** -1, 10 ** 1, 10 ** 2.5, 10 ** 3.5])
    rows = [{"a": a, "b": b, "v": a * (1 + (b == "y"))} for a in (1.0, 10.0, 1000.0) for b in ("x", "y")]
    fig, ax = axes(look)
    forms.draw("grid", ax, rows, {"row": "b", "column": "a", "colour": "v"}, look)
    assert ax.get_xscale() == "log" and [t.get_text() for t in ax.get_yticklabels()] == ["x", "y"]


def test_a_grid_takes_an_order_given_and_prints_no_value_past_twelve(look):
    rows = [{"r": f"p{i}", "c": f"q{j}", "v": float(i + j)} for i in range(13) for j in range(2)]
    fig, ax = axes(look)
    d = forms.draw("grid", ax, rows, {"row": "r", "column": "c", "colour": "v", "column_order": ["q1", "q0"]}, look)
    assert not ax.texts and d.columns == ("r", "q1", "q0")


def test_a_contour_refuses_a_word_axis_naming_it(look):
    from runner.errors import HeimdallError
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

