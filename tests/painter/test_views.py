"""Stats' views (round 44 P4, R42 § The catalogue, V560): the catalogue as data, a set's `views` choosing among it, and
each view drawn from a ranked set's tables by its structure; the analyses' tables the views read."""

from __future__ import annotations

import math
import re

import numpy as np
import pytest

from painter.figures import forms
from painter.figures import views as drawer
from painter.figures.forms import marks
from painter.figures.forms.compose import COMPOSITIONS
from core.primitives.errors import HeimdallError
from stats import analyses, chain, ranking, spec, views
from stats.analyses.slices import WORST
from test_chain import OBSERVABLES, cube_rows

KINDS = ("", "loss", "cost", "correlation", "share", "value")
EVERY = {a: "" for a in analyses.REGISTRY}
FACTS = {"varied": 3, "flagged": True}
MANY = [*OBSERVABLES, *(f"ana/d{k:02d}-x01-y01" for k in range(6, 15))]         # 14: more than the summary's WORST


def slots(view) -> list[dict]:
    c = view.composition
    return [*c.get("forms", ()), *(c[k] for k in ("main", "top", "bottom", "left", "right", "form") if k in c)]


# ── the catalogue ────────────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("view", list(views.catalogue().values()), ids=lambda v: v.id)
def test_every_entry_names_forms_and_analyses_that_exist(view):
    assert set(view.reads) <= set(analyses.REGISTRY), view.reads
    assert view.composition["composition"] in COMPOSITIONS
    assert slots(view) and {s["form"] for s in slots(view)} <= set(forms.FORMS)
    assert set(view.where) <= set(views.PLACES) and view.split in views.SPLITS and view.kind in KINDS
    assert view.id in drawer.PREPARE or view.on == "declared"
    assert view.title and view.doc


def test_the_defaults_are_every_view_not_off_and_an_edit_adds_and_takes():
    every = [v.id for v, why in views.chosen(None, EVERY, FACTS)]
    assert every == [n for n, v in views.catalogue().items() if v.on not in (False, "declared")]
    as_planned = [v.id for v, _ in views.chosen(["+distribution", "-pareto"], EVERY, FACTS)]       # on already
    assert as_planned == [n for n in every if n != "pareto"]
    edited = {v.id: why for v, why in views.chosen(("+forest", "-pareto"), EVERY, FACTS)}
    assert "pareto" not in edited and edited["forest"] == "" and set(edited) == set(every) - {"pareto"} | {"forest"}
    assert [v.id for v, _ in views.chosen(["duet", "strata"], EVERY, FACTS)] == ["duet", "strata"]


def test_one_varied_quantity_leaves_the_duets_out_with_why():
    computed = {**EVERY, "duets": "fewer than two quantities are varied"}
    why = {v.id: w for v, w in views.chosen(None, computed, {"varied": 1, "flagged": False})}
    assert why["duet"] == "duets was not computed: fewer than two quantities are varied"
    assert why["parallel"] == "1 quantities varied: it needs 3" and why["consensus"].startswith("no point is flagged")
    assert why["leaderboard"] == "" and why["strata"] == ""


@pytest.mark.parametrize("given, said", [
    (["duet", "dueet"], "'dueet', which is no view"),
    (["duet", "+strata"], "mixes view ids"),
    (["+metric"], "'metric' alone"),
    (["+metric:no_such:pdf"], "no metric 'no_such'"),
    (["+metric:chi2_ndf"], "+metric:<metric>:<quantity>"),
    (["-metric:chi2_ndf:pdf"], "only added"),
    ("duet", "a list of view ids")])
def test_a_views_key_naming_no_view_is_refused_as_the_set_is_read(given, said):
    with pytest.raises(HeimdallError, match="stats.sets.S.views") as e:
        spec.parse("S", {"views": given}, "stats.sets.S")
    assert said in str(e.value)


def test_a_declared_metric_view_is_drawn_when_declared():
    out = {v.id: v for v, why in views.chosen(("+metric:chi2_ndf:pdf",), EVERY, FACTS)}
    assert out["metric:chi2_ndf:pdf"].declared == ("chi2_ndf", "pdf") and "metric" not in out
    assert spec.parse("S", {"views": ["+metric:chi2_ndf:pdf"]}, "s").views == ("+metric:chi2_ndf:pdf",)


# ── a ranked set's tables ────────────────────────────────────────────────────────────────────────────────────────────

def many_rows() -> tuple[list, dict]:
    """The chain's cube over 14 observables: each new one a copy of one of the five, its metrics scaled."""
    rows, values = cube_rows(missing=0.0)
    rng = np.random.default_rng(3)
    out = list(rows)
    for k, o in enumerate(MANY[len(OBSERVABLES):]):
        scale = 1.0 + 0.3 * rng.random()
        for r in (r for r in rows if r["page"] == OBSERVABLES[k % len(OBSERVABLES)]):
            out.append({**r, "page": o, "object": "/" + o, **{m: v * scale for m, v in r.items()
                                                                if isinstance(v, float) and m not in ("ndf",)}})
    return out, values


@pytest.fixture(scope="module")
def ranked_set(tmp_path_factory):
    rows, values = many_rows()
    ranked = chain.rank(rows, ranking.settings_of({}), None, values)
    points = [p.point for p in ranked.points]
    curves = {o: {p: [(b, b + 1.0, 1.0 + 0.05 * k * (1 if b % 2 else -1)) for b in range(6)]      # crossing, none
                  for k, p in enumerate(points)} for o in MANY[:3]}                                    # always an edge
    for o in curves:
        curves[o][points[-1]] = [(b, b + 1.0, 4.0) for b in range(6)]                     # far from the rest: flagged
    results, _ = analyses.run(analyses.Inputs(rows, ranked, values, curves=curves))
    folder = tmp_path_factory.mktemp("views") / "S"
    analyses.write(folder, results)
    return folder, ranked, results, points[-1]


@pytest.fixture(scope="module")
def context(ranked_set):
    from plots import plot_style
    return drawer.Context(ranked_set[0], 5, {"pdf": "PDF"}, plot_style.stats_look())


def view_of(name: str):
    return views._metric(name, "t") if name.startswith("metric:") else views.catalogue()[name]


DRAWN = [*(n for n, v in views.catalogue().items() if v.on != "declared"), "metric:chi2_ndf:pdf"]


@pytest.mark.parametrize("name", DRAWN)
def test_each_view_draws_a_figure_and_the_csv_of_what_it_drew(name, context):
    drawn = drawer.draw_view(view_of(name), context)
    assert drawn, name
    for item, o in drawn:
        assert o.figure.axes and o.drawn and any(d.rows for d in o.drawn.values()), (name, item.name)
        text = drawer.csv_of(o)
        assert text.splitlines()[[line.startswith("#") for line in text.splitlines()].index(False)].startswith("panel")


def test_the_leaderboard_stacks_each_points_categories_and_marks_the_best(context, ranked_set):
    (item, o), = drawer.draw_view(views.catalogue()["leaderboard"], context)
    d = o.drawn["0:bars"]
    best = ranked_set[1].points[0].point
    top = [p.point for p in ranked_set[1].points if p.rank is not None and p.rank <= 5]       # ties share a rank
    assert d.marks["best"] == [best] and sorted(d.marks["top"]) == sorted(top)
    assert {r["point"] for r in item.tables[""]} == {p.point for p in ranked_set[1].points}


def test_a_duet_is_its_pairs_grid_with_each_values_sections(context, ranked_set):
    drawn = drawer.draw_view(views.catalogue()["duet"], context)
    assert [i.name for i, _ in drawn] == ["generator-pdf", "generator-tune", "pdf-tune", "overview"]   # three varied
    *drawn, (overview, whole) = drawn               # every pair at once, its own PDF, the summary's (round 52)
    assert overview.alone and overview.where == ("S",) and len(whole.drawn) == 3
    shape = {i.name: o.drawn["main"].extra["shape"] for i, o in drawn}
    assert shape == {"generator-pdf": (3, 2), "generator-tune": (2, 2), "pdf-tune": (2, 3)}
    for _, o in drawn:
        assert o.figure.get_suptitle() in ("generator × PDF", "generator × tune", "PDF × tune")
        ink = context.look["colours"]["ink"]
        top = next(a for a in o.figure.axes if a.get_label() == "top")
        lines = [line for line in top.lines if line.get_linestyle() != "None"]
        assert {line.get_linestyle() for line in lines} == {"-", "--", ":"} and all(
            line.get_color() == ink and line.get_marker() in ("None", None, "") for line in lines)  # in ink, bare
        legends = {a.get_label(): a.get_legend() for a in o.figure.axes if a.get_legend()}
        assert set(legends) <= {"top", "corner"} and "top" in legends          # one legend above, the marks' beside it
        assert all(t.get_text() in marks.NAMES.values() for t in (legends["corner"].get_texts() if "corner" in legends
                                                                     else ()))   # (the developer's, 2026-12-09)
        assert {r["of"] for r in o.drawn["top"].rows} == {"best", "mean", "worst"}
        ax = {a.get_label(): a for a in o.figure.axes}
        assert ax["main"].get_xticklabels() and ax["top"].get_xlabel() == ax["right"].get_ylabel() == ""   # shared: the
        assert not any(t.get_visible() and t.get_text() for t in ax["right"].get_yticklabels())         # main's alone


def test_a_duet_of_numbers_is_a_contour_under_duet_form_contour_and_the_rest_grids(context, ranked_set):
    """[duet] form = "contour" (the developer's, 2026-12-13): a pair whose values all have numbers is drawn as a
    contour at those numbers, `levels` bands, its sides on the same numbers; a pair with a word left is a grid, said
    in its subtitle; the overview is a grid always."""
    import dataclasses
    look = {**context.look, "duet": {**context.look.get("duet", {}), "form": "contour", "levels": 5, "best_lines": True}}
    cells = {r["q"] for r in drawer.read(ranked_set[0], "duets/pdf-tune") if r["axis"] == ""}
    tunes = {r["r"] for r in drawer.read(ranked_set[0], "duets/pdf-tune") if r["axis"] == ""}
    numeric = {"pdf": {t: 0.1 * (k + 1) for k, t in enumerate(sorted(cells))},
               "tune": {t: 2.0 * (k + 1) for k, t in enumerate(sorted(tunes))}}
    c = dataclasses.replace(context, look=look, numeric=numeric)
    drawn = {i.name: (i, o) for i, o in drawer.draw_view(views.catalogue()["duet"], c)}
    item, o = drawn["pdf-tune"]
    assert drawer.spec_of(views.catalogue()["duet"], item)["main"]["form"] == "contour"
    assert o.drawn["main"].mappable is not None and len(o.drawn["main"].mappable.levels) == 6        # 5 bands
    assert {r["pdf"] for r in o.drawn["main"].rows} == set(numeric["pdf"].values())
    assert {r["pdf"] for r in o.drawn["top"].rows} <= set(numeric["pdf"].values())                   # sides alike
    assert "a grid" not in o.figure.texts[-1].get_text() if o.figure.texts else True
    for name in ("generator-pdf", "generator-tune"):                   # generator has no numbers: a grid, said
        grid, out = drawn[name]
        assert drawer.spec_of(views.catalogue()["duet"], grid)["main"]["form"] == "grid"
        assert grid.composing["subtitle"].endswith("a grid: their values are not one number each")
    assert drawer.spec_of(views.catalogue()["duet"], drawn["overview"][0])["form"]["form"] == "grid"
    shared = {**numeric, "tune": dict.fromkeys(numeric["tune"], 2.0)}        # two tags at one number: a grid
    twice = {i.name: i for i, _ in drawer.draw_view(views.catalogue()["duet"], dataclasses.replace(c, numeric=shared))}
    assert drawer.spec_of(views.catalogue()["duet"], twice["pdf-tune"])["main"]["form"] == "grid"
    plain = {i.name: i for i, _ in drawer.draw_view(views.catalogue()["duet"], dataclasses.replace(context, numeric=numeric))}
    assert drawer.spec_of(views.catalogue()["duet"], plain["pdf-tune"])["main"]["form"] == "grid"      # grid by default


def test_strata_the_summary_holds_the_leaders_worst_observables_the_web_page_all(context, ranked_set):
    drawn = drawer.draw_view(views.catalogue()["strata"], context)
    assert {i.name for i, _ in drawn} == set(MANY)
    summary = {i.name for i, _ in drawn if "S" in i.where}
    worst = {r["observable"] for r in drawer.read(ranked_set[0], "slices/worst")}
    assert len(summary) == WORST and summary == worst
    assert all("H" in i.where for i, _ in drawn)


def test_distribution_draws_a_panel_a_metric_its_bins_the_analysiss(context, ranked_set):
    (item, o), = drawer.draw_view(views.catalogue()["distribution"], context)
    metrics = list(dict.fromkeys(r["metric"] for r in drawer.read(ranked_set[0], "values/bins")))
    assert len(o.drawn) == len(metrics) == len(ranked_set[1].settings.metrics)
    for panel, d in o.drawn.items():
        name = panel.split("=", 1)[1]
        assert sum(r["count"] for r in d.rows) == len(ranked_set[1].points), name     # every point in a bin


@pytest.mark.parametrize("kind", ["mpl", "root"])
def test_distribution_is_drawn_in_its_look_its_thresholds_named(context, kind):
    import dataclasses
    look = {**context.look, "distribution": {**context.look["distribution"], "look": kind, "columns": 2, "rows": 0}}
    (_, o), = drawer.draw_view(views.catalogue()["distribution"], dataclasses.replace(context, look=look))
    panels = [a for a in o.figure.axes if a.get_label() != "<colorbar>"]
    assert len({round(a.get_position().x0, 3) for a in panels}) == 2                  # `columns` across (round 52 P5)
    texts = [t.get_text() for a in panels for t in a.texts]
    named = [a for a in panels if a.get_legend()]                                     # each threshold named once, in
    assert named == panels[:1] and {t.get_text() for t in named[0].get_legend().get_texts()} == {   # the first panel
        "good threshold", "bad threshold"}                                            # (the developer's, 2026-12-09)
    styles = {line.get_label(): line.get_linestyle() for line in panels[0].lines}
    assert styles["good threshold"] == "--" and styles["bad threshold"] == "-"         # good dashed, bad solid
    ax = panels[0]
    filled = [p for p in ax.patches if p.get_fill()]
    if kind == "mpl":
        assert filled and ax.xaxis._major_tick_kw.get("tick1On", True) and ax.xaxis.get_gridlines()[0].get_visible()
        assert not any(t.startswith("Entries") for t in texts)
    else:
        assert not filled and any(t.startswith("Entries") and "Mean" in t and "RMS" in t for t in texts)
        assert ax.xaxis._major_tick_kw.get("tickdir") == "in" and ax.yaxis._major_tick_kw.get("tick2On")


def test_sensitivity_prints_two_figures_a_small_share_a_dot_a_pair_wrapped(context, ranked_set):
    (_, o), = drawer.draw_view(views.catalogue()["sensitivity"], context)
    main = next(a for a in o.figure.axes if a.get_label() == "main")
    printed = [t.get_text() for t in main.texts]
    shares = [float(r["share"]) for r in drawer.read(ranked_set[0], "sensitivity/observables")]
    assert all(t == "·" or len(t.replace("0.", "").replace("-", "").lstrip("0").replace(".", "").split("e")[0]) <= 2
               for t in printed)                                                      # 2 significant figures
    assert not printed or ("·" in printed) == any(abs(x) < 0.001 for x in shares)     # printed where cells hold them
    terms = [t.get_text() for t in main.get_xticklabels()]
    assert all("×\n" in t for t in terms if "×" in t)                                  # a pair's term wrapped at its ×


def test_a_views_pdf_pages_are_a4_by_default_its_pngs_the_figures(context, tmp_path):
    import subprocess
    view = views.catalogue()["duet"]
    paths = drawer.write(view, drawer.draw_view(view, context), tmp_path / "numbers", ["png", "pdf"], context.look)
    pdf, = [p for p in paths if p.name == "duet.pdf"]
    info = subprocess.run(["pdfinfo", "-f", "1", "-l", "99", str(pdf)], capture_output=True, text=True, check=True).stdout
    sizes = re.findall(r"^Page\s+\d+ size:\s+([\d.]+) x ([\d.]+)", info, re.M)
    assert sizes and all(abs(float(w) - 595.4) < 1 and abs(float(h) - 841.7) < 1 for w, h in sizes)   # [layout] page


def test_consensus_draws_the_flagged_curve_over_the_band(context, ranked_set):
    drawn = drawer.draw_view(views.catalogue()["consensus"], context)
    assert [i.name for i, _ in drawn] == sorted(MANY[:3])
    for _, o in drawn:
        assert {r["point"] for r in o.drawn["1:steps"].rows} == {ranked_set[3]}


def test_a_views_files_are_named_by_its_items_a_declared_ones_colons_dashes(context, tmp_path):
    view = view_of("metric:chi2_ndf:pdf")
    paths = drawer.write(view, drawer.draw_view(view, context), tmp_path / "numbers", ["png"], context.look)   # views
    # beside the set's numbers/ (round 53)
    assert sorted(p.relative_to(tmp_path).as_posix() for p in paths) == [
        "views/metric-chi2_ndf-pdf/metric-chi2_ndf-pdf.csv", "views/metric-chi2_ndf-pdf/metric-chi2_ndf-pdf.png"]


# ── the analyses' tables the views read ──────────────────────────────────────────────────────────────────────────────

def test_values_bins_hold_every_points_median_and_the_thresholds(ranked_set):
    _, ranked, results, _ = ranked_set
    bins = results["values"].tables["bins"].rows
    for name in ranked.settings.metrics:
        mine = [b for b in bins if b["metric"] == name]
        have = [p.values[name] for p in ranked.points if math.isfinite(p.values.get(name, math.nan))]
        assert sum(b["count"] for b in mine) == len(have) and len(mine) in (1, analyses.values_tables.BINS)
        assert (mine[0]["good"], mine[0]["bad"]) == (ranked.settings.thresholds_of(name) or (None, None))
    quantities = results["values"].tables["quantities"]
    assert quantities.columns == ("point", "stratum", "generator", "pdf", "tune")


def test_values_bins_go_log_past_a_factor_100():
    from stats.analyses.values_tables import edges
    e, log = edges([1.0, 10.0, 1000.0])
    assert log and e[0] == 1.0 and e[-1] == pytest.approx(1000.0) and e[1] == pytest.approx(1000.0 ** (1 / 20))
    assert edges([0.0, 1000.0])[1] is False and edges([2.0, 2.0]) == ([1.8, 2.2], False)


def test_ensemble_curves_are_each_points_ratio_to_the_bands_median(ranked_set):
    _, _, results, odd = ranked_set
    tables = results["ensemble"].tables
    o = MANY[0]
    median = {(b["lo"], b["hi"]): b["median"] for b in tables[o].rows}
    for r in tables[f"{o}.curves"].rows:
        assert r["ratio"] == pytest.approx(r["y"] / median[r["lo"], r["hi"]])
        assert r["flagged"] == (r["point"] == odd)


def test_duets_observables_are_the_matrix_over_each_worst_observables_loss(ranked_set):
    folder, ranked, results, _ = ranked_set
    rows = results["duets"].tables["pdf-tune.observables"].rows
    worst = [r["observable"] for r in drawer.read(folder, "slices/worst")]
    assert list(dict.fromkeys(r["observable"] for r in rows)) == worst
    leader = ranked.points[0]
    o = worst[0]
    generator, pdf, tune = leader.point.split("_")
    mine = [r for r in rows if (r["observable"], r["pdf"], r["tune"], r["column generator"]) == (o, pdf, tune, generator)]
    assert len(mine) == 1 and mine[0]["loss"] == pytest.approx(leader.pages[o])


def test_parallel_orders_its_words_by_their_numbers_and_reads_its_look():
    """A quantity's values in their numbers' order (dr02 before dr16), not the leaderboard's; [parallel] in the
    parallel view's look slice alone."""
    assert sorted(["dr32", "dr04", "dr16", "dr01"], key=drawer.natural) == ["dr01", "dr04", "dr16", "dr32"]
    assert sorted(["b10", "a2", "b9"], key=drawer.natural) == ["a2", "b9", "b10"]
    look = {"parallel": {"paths": "field", "field_fan": 1.2}, "scale": {"kind": {}}}
    catalogue = views.catalogue()
    from plots.look import layout_of                              # painter takes the layout from plots (P10c)
    assert drawer.look_of(catalogue["parallel"], look, layout_of=layout_of)["parallel"] == {"paths": "field", "field_fan": 1.2}
    assert "parallel" not in drawer.look_of(catalogue["duet"], look, layout_of=layout_of)


def test_strata_rows_are_the_values_labels_and_its_columns_the_metrics_symbols(context, ranked_set):
    """A slice's row is its value's own label (the quantity's before it unless the label says `x = v`); a quantity
    the plot document leaves out (a compound quantity's later field) is no row; a metric's column is its symbol."""
    import dataclasses
    from stats.metrics import symbol
    tags = {r["value"] for r in drawer.read(ranked_set[0], "slices/" + MANY[0]) or () if r["quantity"] == "pdf"}
    named = dataclasses.replace(context, values={"pdf": {t: f"set {t}" for t in tags}, "tune": {}})
    item = next(i for i in drawer.items(views.catalogue()["strata"], named) if i.name == MANY[0])
    slices = item.adding["*"]["row_order"]
    assert {f"PDF: set {t}" for t in tags} <= set(slices) and not any(s.startswith("generator") for s in slices)
    assert {"PDF", "tune"} == set(item.adding["*"]["row_groups"])
    labels = item.adding["*"]["labels"]
    first = item.adding["*"]["column_order"][0]
    assert labels[first] == symbol(first) and labels["slice"] == "" and symbol("chi2_ndf") == r"$\chi^2/n_\mathrm{df}$"
    p = dataclasses.replace(context, values={"tune": {"t1": "$p_T$ = 3 GeV"}})
    assert drawer.slice_label(p, "tune", "t1") == "$p_T$ = 3 GeV" and drawer.slice_label(p, "tune", "t2") == "tune: t2"


def test_pareto_draws_a_page_a_pair_of_varied_categories_and_every_pair_at_once(context, ranked_set):
    """The developer's, 2026-12-09: [pareto] pairs = "all", a page a pair of the categories that vary, by their mean
    shares, the web page's; the overview a triangle of them all, the summary's, one legend in its empty top right."""
    import dataclasses
    from stats.metrics import CATEGORIES
    fronts = drawer.read(ranked_set[0], "pareto")
    varied = [k for k in CATEGORIES if k in fronts[0] and len({r[k] for r in fronts}) > 1]
    assert len(varied) >= 3                                 # the set varies enough for pages and an overview
    drawn = drawer.draw_view(views.catalogue()["pareto"], context)
    pages = [(i, o) for i, o in drawn if i.name != "overview"]
    assert len(pages) == len(varied) * (len(varied) - 1) // 2
    if len(pages) > 1:
        assert {tuple(i.name.split("-")) for i, _ in pages} <= {(a, b) for a in varied for b in varied if a != b}
        assert all(i.where == ("H",) for i, _ in pages)
        for i, o in pages:                                  # each page's own front joined, named
            x, y = i.name.split("-")
            assert i.adding["*"]["labels"]["x"] == CATEGORIES[x] and i.adding["*"]["join"] == "edge"
    if len(varied) >= 3:
        (overview, whole), = [(i, o) for i, o in drawn if i.name == "overview"]
        assert overview.alone and overview.where == ("S", "H") and len(whole.drawn) == len(pages)
        legends = [a for a in whole.figure.axes if a.get_legend()]
        assert [a.get_label() for a in legends] == ["corner"]                 # one legend, in the empty corner
    top = {**context.look, "pareto": {"pairs": "top", "overview": True}}
    (item, _), = drawer.draw_view(views.catalogue()["pareto"], dataclasses.replace(context, look=top))
    assert item.name == "" and item.where == ()                               # as before: one figure, the summary's


def test_a_pareto_rows_front_on_two_costs_is_what_no_other_point_beats_on_both():
    edge = drawer._front_of_two([(1, 5, "a"), (2, 3, "b"), (3, 4, "c"), (4, 1, "d"), (None, 0, "e")])
    assert edge == {"a", "b", "d"}


def test_a_metric_not_named_is_said_by_its_tokens():
    from stats.metrics import symbol
    assert symbol("tail_chi2_sigma") == r"tail $\chi^2$ ($\sigma$)" and symbol("bump_z") == "bump $z$"


def test_parallel_by_default_names_its_values_in_a_table_and_has_no_box(context):
    import dataclasses
    (lines, drawn), (nodes, named) = drawer.draw_view(views.catalogue()["parallel"], context)   # split: A4 (round 52)
    assert (lines.name, nodes.name) == ("lines", "nodes")                            # the lines first (2026-12-09)
    assert nodes.adding["*"]["lines"] is False and lines.adding["*"]["nodes"] == "markers"
    assert not any(len(set(map(float, line.get_xdata()))) > 1 for line in named.figure.axes[0].lines)   # no line crosses
    assert named.figure.get_size_inches()[0] == drawn.figure.get_size_inches()[0]       # the same geometry
    one = {**context.look, "parallel": {**context.look["parallel"], "split": False}}
    (item, o), = drawer.draw_view(views.catalogue()["parallel"], dataclasses.replace(context, look=one))
    encoding = item.adding["*"]
    assert encoding["nodes"] == "table" and encoding["box"] is False and encoding["paths"] == "field"
    assert item.composing["wider"] > 0
    ax = o.figure.axes[0]
    assert not any(s.get_visible() for s in ax.spines.values())


def test_a_duets_sides_give_the_loss_axis_room_and_a_flat_line_a_span(context):
    """The developer's, 2026-12-15: its sides' loss axis has [duet] side_pad of the span about the lines, and at least
    side_min_span of the largest loss, so mostly flat lines are not squashed; the ticks few."""
    for item, o in drawer.draw_view(view_of("duet"), context):
        if item.name == "overview":
            continue
        sides = [ax for ax in o.figure.axes if ax.lines]
        assert len(sides) == 2
        for ax in sides:
            along_x = ax.get_xlabel() == "loss"
            data = [v for line in ax.lines for v in (line.get_xdata() if along_x else line.get_ydata())
                    if line.get_linestyle() != "None"]
            lim = ax.get_xlim() if along_x else ax.get_ylim()
            span = max(data) - min(data)
            assert lim[0] <= min(data) - 0.15 * span and lim[1] >= max(data) + 0.15 * span, (item.name, lim, min(data), max(data))
            assert lim[1] - lim[0] >= 0.1 * max(abs(v) for v in data) - 1e-9
        break


def test_the_overview_names_its_rows_and_columns_on_one_plane(context):
    """Every row's name the same distance left of its panel, every column's the same below: not hugging each its own ticks."""
    for item, o in drawer.draw_view(view_of("duet"), context):
        if item.name != "overview":
            continue
        fig = o.figure
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        grid = [a for a in fig.axes if a.get_label() != "<colorbar>" and a.get_subplotspec() is not None]
        edge = min(a.get_position().x0 for a in grid)
        named = [a for a in grid if a.yaxis.label.get_text() and a.get_position().x0 == edge]
        lefts = {round(a.yaxis.label.get_window_extent(renderer).x1, 0) for a in named}
        floor = min(a.get_position().y0 for a in grid)
        below = [a for a in grid if a.xaxis.label.get_text() and a.get_position().y0 == floor]
        tops = {round(a.xaxis.label.get_window_extent(renderer).y1, 0) for a in below}
        assert len(lefts) == 1 and len(tops) == 1, (lefts, tops)
        return
    raise AssertionError("no overview drawn")


def test_a_slice_with_no_loss_is_an_empty_cell(context, ranked_set, tmp_path):
    """Too few events leave a slice with no loss: its cell is empty, where it once broke the whole `stats`."""
    import csv
    import dataclasses
    import shutil
    folder = tmp_path / "set"
    shutil.copytree(ranked_set[0], folder)
    path = folder / "slices" / f"{MANY[0]}.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    rows[0]["loss"] = ""
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    drawn = [r for item in drawer.PREPARE["strata"](dataclasses.replace(context, folder=folder)) if item.name == MANY[0]
             for r in item.tables[""] if r["metric"] == "loss"]
    assert drawn[0]["raw"] == "" and all(r["raw"] for r in drawn[1:])
