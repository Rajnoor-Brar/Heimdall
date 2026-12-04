"""Round 34 P7c: the tuning landscape. Its numbers (framework/stats/landscape.py) from a ranking of hand-written rows,
and its pages (framework/plot/figures/landscape.py) drawn."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from runner import look
from stats import landscape, ranking
from test_stats_ranking import row

A = {"1": 1.0, "2": 2.0, "3": 3.0}
B = {"lo": 1.0, "mid": 10.0, "hi": 1000.0}           # a factor 1000: a log axis


def _ranked(quantities: dict, chi2) -> tuple:
    """A point for each combination of `quantities`' tags (its name the tags joined by "_"), its χ²/ndf `chi2(chosen)`;
    ranked on chi2_ndf alone with these values: (the Ranking, the values)."""
    import itertools
    names = list(quantities)
    rows, values = [], {}
    for combo in itertools.product(*(quantities[n] for n in names)):
        chosen = dict(zip(names, combo))
        point = "_".join(combo)
        rows.append(row(point, chi2_ndf=chi2(chosen)))
        values[point] = chosen
    return ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"]}), values=values), values


def _loss(chosen):
    return 1.0 + (float(chosen["a"]) - 2.0) ** 2 + 0.3 * math.log10(B[chosen["b"]]) + (0.7 if chosen.get("c") == "y" else 0.0)


def test_numbers_profile_each_pair_over_the_others_and_keep_the_best_and_the_marginals():
    """P7c.1: three quantities make three pairs; a pair of values takes the lowest loss among its points (profiled over
    the third: c = x is lower everywhere); the best is rank 1, the top best_n by rank; both Marginals carried."""
    ranked, values = _ranked({"a": list(A), "b": list(B), "c": ["x", "y"]}, _loss)
    made = landscape.landscapes(ranked, values, {"a": A, "b": B}, best_n=3)
    assert [(m.x.quantity, m.y.quantity, m.profiled) for m in made] == [("a", "b", ("c",)), ("a", "c", ("b",)), ("b", "c", ("a",))]
    ab = made[0]
    loss = {p.point: p.loss for p in ranked.points}
    assert len(ab.cells) == 9 and all(point.endswith("_x") and value == loss[point] for _, _, value, point, *_ in ab.cells)
    assert ab.x.numeric and not ab.x.log and ab.y.numeric and ab.y.log and ab.y.at == (1.0, 10.0, 1000.0)
    assert not made[1].y.numeric and made[1].y.at == (0.0, 1.0)              # words: at their places
    first = sorted((p for p in ranked.points if p.rank is not None), key=lambda p: p.rank)
    assert ab.best == first[0].point == "2_lo_x" and ab.top == tuple(p.point for p in first[:3])
    assert len(ab.ran) == 18 and ab.at("2_lo_x") == (2.0, 1.0)
    assert [m.quantity if m else None for m in ab.marginals] == ["a", "b"]


def test_each_pair_and_each_value_carry_their_best_mean_and_worst_over_the_ranked_points():
    """The developer's word (2026-12-02): beside the best, a pair's and a value's mean (arithmetic) and worst loss, over
    its ranked points; the side profiles from those points alone."""
    ranked, values = _ranked({"a": list(A), "b": list(B), "c": ["x", "y"]}, _loss)
    ab = landscape.landscapes(ranked, values, {"a": A, "b": B})[0]
    loss = {p.point: p.loss for p in ranked.points}
    for x, y, best, point, mean, worst, n in ab.cells:
        mine = [loss[q] for q in values if A[values[q]["a"]] == x and B[values[q]["b"]] == y]
        assert (best, mean, worst, n) == (min(mine), pytest.approx(sum(mine) / len(mine)), max(mine), 2)
        assert loss[point] == best
    side_a, side_b = ab.sides
    for tag in A:
        mine = [loss[q] for q in values if values[q]["a"] == tag]
        assert side_a[tag] == (min(mine), pytest.approx(sum(mine) / len(mine)), max(mine), 6)
    assert set(side_b) == set(B)


def test_numbers_of_two_quantities_are_each_points_own_and_of_one_none():
    ranked, values = _ranked({"a": list(A), "b": list(B)}, _loss)
    (ab,) = landscape.landscapes(ranked, values, {"a": A, "b": B})
    loss = {p.point: p.loss for p in ranked.points}
    assert ab.profiled == () and sorted(c[3] for c in ab.cells) == sorted(loss) and all(c[2] == loss[c[3]] for c in ab.cells)
    one, values = _ranked({"a": list(A)}, lambda chosen: 1.0 + float(chosen["a"]))
    assert landscape.landscapes(one, values) == []


#: The landscape's colour map, as an errand without [stats] landscape_map draws it: stats' look's (framework/stats/style.toml).
MAP = look.defaults("stats")["landscape"]["map"]


def drawn_in(colormap=MAP) -> dict:
    """Stats' look, its landscape in `colormap`."""
    return {**look.resolve("stats"), "landscape": {"map": colormap}}


def _figure(made, colormap=MAP):
    from runner import plugins
    from runner.paths import heimdall_root
    drawer = plugins.load(heimdall_root() / "framework" / "plot" / "figures" / "landscape.py", "landscape")
    return drawer, drawer.figure(made, drawn_in(colormap))


def test_drawn_fills_the_pairs_marks_the_best_and_the_top_and_puts_the_marginals_beside():
    """P7c.2: a filled triangulation of the pairs, a log axis for b, the best starred and the rest of the top ringed,
    two side curves and a colour bar; the title says what it is profiled over."""
    from matplotlib.tri import TriContourSet
    ranked, values = _ranked({"a": list(A), "b": list(B), "c": ["x", "y"]}, _loss)
    made = landscape.landscapes(ranked, values, {"a": A, "b": B}, best_n=3)[0]
    drawer, fig = _figure(made)
    ax = fig.axes[0]
    assert any(isinstance(c, TriContourSet) for c in ax.collections)
    assert ax.get_yscale() == "log" and ax.get_xscale() == "linear"
    labels = ax.get_legend_handles_labels()[1]
    assert labels == ["ran", "top 3", "best"]
    top, side, corner = fig.axes[1], fig.axes[2], fig.axes[3]
    assert [x.get_text() for x in corner.get_legend().get_texts()] == labels + ["best L", "mean L", "worst L"]
    for k, curve in enumerate((top, side)):                     # the value's best, mean and worst
        lines = curve.get_lines()
        assert [line.get_label() for line in lines] == ["best L", "mean L", "worst L"]
        for line in lines:                                      # a line, one marker: at its lowest loss
            loss = line.get_ydata() if k == 0 else line.get_xdata()
            lowest = min(range(len(loss)), key=lambda i: loss[i])
            assert line.get_linestyle() != "None" and line.get_markevery() == [lowest]
    (bar,) = corner.child_axes                                  # the colour scale in the top-right corner, over the legend
    assert bar.get_xlabel().startswith("loss L") and not corner.axison
    assert corner.get_position().x0 >= side.get_position().x0 and corner.get_position().y0 >= top.get_position().y0
    best = next(c for c in ax.collections if c.get_label() == "best")
    assert [tuple(o) for o in best.get_offsets()] == [made.at(made.best)]
    rings = next(c for c in ax.collections if c.get_label() == "top 3")
    assert sorted(tuple(o) for o in rings.get_offsets()) == sorted(made.at(p) for p in made.top[1:])
    assert len(fig.axes) == 4 and "profiled over c" in fig.axes[1].get_title(loc="left")
    assert drawer.why_flat(made) == ""


def test_drawn_too_few_or_one_line_of_pairs_is_a_scatter_that_says_why(tmp_path):
    from matplotlib.collections import PathCollection
    ranked, values = _ranked({"a": ["1", "2"], "b": ["lo"], "c": ["x", "y"]}, _loss)       # b one value: a × c alone
    (ac,) = landscape.landscapes(ranked, values, {"a": A, "b": B})
    drawer, fig = _figure(ac)
    assert "c: values not numbers" in drawer.why_flat(ac)                    # no continuum between words: squares
    assert fig.axes[0].collections[0].get_sizes()[0] > 100
    line, values = _ranked({"a": list(A), "b": list(B)}, _loss)
    (ab,) = landscape.landscapes(line, values, {"a": A, "b": B})
    thin = replace(ab, cells=tuple(c for c in ab.cells if c[1] == 1.0))                     # one row: a line
    drawer, fig = _figure(thin)
    assert "on one line" in drawer.why_flat(thin) and "on one line" in fig.axes[1].get_title(loc="left")
    assert isinstance(fig.axes[0].collections[0], PathCollection)
    pair = replace(ab, cells=ab.cells[:2])
    assert "too few" in drawer.why_flat(pair)
    written = drawer.draw([pair], tmp_path / "landscape", ["png", "pdf", "eps"], look=drawn_in())
    assert [p.name for p in written] == ["a-b.png", "a-b.pdf", "a-b.csv"]


def test_the_csv_holds_best_mean_and_worst_as_three_matrices_side_by_side(tmp_path):
    """The developer's word (2026-12-02): <x>-<y>.csv, one top row of x values (each block's), one left column of y
    values; the best, the mean and the worst loss of each pair, each block's corner saying how it is made; a pair no
    point has is empty."""
    import csv
    ranked, values = _ranked({"a": list(A), "b": list(B), "c": ["x", "y"]}, _loss)
    ab = landscape.landscapes(ranked, values, {"a": A, "b": B})[0]
    ab = replace(ab, cells=tuple(c for c in ab.cells if not (c[0] == 3.0 and c[1] == 1000.0)))      # one pair unmet
    drawer = _figure(ab)[0]
    drawer.draw([ab], tmp_path, ["png"], look=drawn_in())
    rows = list(csv.reader((tmp_path / "a-b.csv").open(encoding="utf-8")))
    head = rows[0]
    assert head[0].startswith("b \\ a: best L") and head[1:4] == ["1", "2", "3"]
    assert head[4].startswith("mean L") and head[5:8] == ["1", "2", "3"]
    assert head[8].startswith("worst L") and head[9:12] == ["1", "2", "3"]
    assert [r[0] for r in rows[1:]] == ["lo", "mid", "hi"] and all(len(r) == 12 and r[4] == r[8] == "" for r in rows[1:])
    cell = {(c[0], c[1]): c for c in ab.cells}
    for r, y in zip(rows[1:], (1.0, 10.0, 1000.0)):
        for i, x in enumerate((1.0, 2.0, 3.0)):
            if (x, y) not in cell:
                assert r[1 + i] == r[5 + i] == r[9 + i] == ""
                continue
            _, _, best, _, mean, worst, _ = cell[(x, y)]
            assert [float(r[1 + i]), float(r[5 + i]), float(r[9 + i])] == pytest.approx([best, mean, worst], rel=1e-9)


@pytest.mark.parametrize("given", [{"a": {"1": 1.0}}, None])
def test_an_axis_of_values_not_all_numbers_sits_at_their_places(given):
    axis = landscape.axis_of("a", ["1", "two"], given)
    assert not axis.numeric and axis.at == (0.0, 1.0) and not axis.log


def test_the_map_is_stats_landscape_map_a_name_or_its_stops():
    """Design plan 21: the landscape is drawn in [stats] landscape_map (default viridis, stats' look's [landscape] map),
    a name of any source or its own stops."""
    from runner import colormaps
    ranked, values = _ranked({"a": list(A), "b": list(B)}, _loss)
    (ab,) = landscape.landscapes(ranked, values, {"a": A, "b": B})
    assert MAP == "viridis"
    for chosen in ("viridis_r", "batlow", "lajolla_r", ["#ff0000", {"0.7": "#00ff00"}, "#0000ff"]):
        drawn = _figure(ab, chosen)[1].axes[0].collections[0].get_cmap()
        made = colormaps.colormap(chosen)
        assert [drawn(f) for f in (0.0, 0.3, 0.7, 1.0)] == [made(f) for f in (0.0, 0.3, 0.7, 1.0)]
    assert _figure(ab, ["#ff0000", "#0000ff"])[1].axes[0].collections[0].get_cmap()(0.0) == (1.0, 0.0, 0.0, 1.0)
