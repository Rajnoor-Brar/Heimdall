"""The figure classes as data (framework/schema/figure_classes.toml): the loader, and each class's rules as
config_check.check_figure applies them. Each refusal below is the text check_plot gave when its rules were code (round 07's
starting commit), but for its article ("an overlay"), which the code had as "a overlay"."""

from __future__ import annotations

import pytest

from runner import config_check, schema
from runner.errors import HeimdallError

O = ["d01-x01-y01"]
CASES = {
 "sheet needs pages": {"class": "sheet"},
 "sheet takes only its keys": {"class": "sheet", "pages": ["*/d01"], "objects": O},
 "pages are a sheet's": {"objects": O, "pages": ["*/d01"]},
 "columns are a sheet's": {"class": "overlay", "objects": O, "labels": ["a"], "columns": 2},
 "view needs view": {"class": "view"},
 "view is a view figure's": {"class": "overlay", "objects": O, "labels": ["a"], "view": "leaderboard"},
 "stats is a view figure's": {"objects": O, "stats": "all"},
 "view takes only its keys": {"class": "view", "view": "leaderboard", "ratio": {"show": True}},
 "merged pages by plot_points": {"class": "merged", "objects": O, "over": ["q"], "split": ["q"]},
 "compare pages by plot_points": {"class": "compare", "objects": O, "sets": {"a": {}}},
 "x and y are a scan's": {"class": "overlay", "objects": O, "labels": ["a"], "x": "q"},
 "scan needs x and y": {"class": "scan", "objects": O},
 "scan needs x": {"class": "scan", "y": "sigma"},
 "scan y one of": {"class": "scan", "x": "q", "y": "width", "objects": O},
 "a figure needs objects": {"class": "overlay", "labels": []},
 "defined needs objects": {},
 "scan reads one object": {"class": "scan", "x": "q", "y": "mean", "objects": O + ["d02"]},
 "scan sigma reads at most one": {"class": "scan", "x": "q", "y": "sigma", "objects": O + ["d02"]},
 "scan mean needs an object": {"class": "scan", "x": "q", "y": "mean"},
 "scan takes no labels": {"class": "scan", "x": "q", "y": "sigma", "labels": ["a"]},
 "defined takes no labels": {"objects": O, "labels": ["a"]},
 "defined takes no name": {"objects": O, "name": "n"},
 "configurations are a compare's": {"class": "overlay", "objects": O, "labels": ["a"], "configurations": ["a"]},
 "compare labels per configuration": {"class": "compare", "objects": O, "configurations": ["a", "b"], "labels": ["x"]},
 "derived needs op": {"class": "derived", "objects": O + ["d02"]},
 "op is a derived's": {"class": "overlay", "objects": O, "labels": ["a"], "op": "ratio"},
 "derived ratio takes two": {"class": "derived", "op": "ratio", "objects": O},
 "derived projection takes one": {"class": "derived", "op": "projection_x", "objects": O + ["d02"]},
 "derived takes no labels": {"class": "derived", "op": "ratio", "objects": O + ["d02"], "labels": ["a", "b"]},
 "merged takes no labels": {"class": "merged", "over": ["q"], "objects": O, "labels": ["a"]},
 "merged needs over": {"class": "merged", "objects": O},
 "over is a merged's": {"class": "overlay", "objects": O, "labels": ["a"], "over": ["q"]},
 "overlay labels per object": {"class": "overlay", "objects": O + ["d02"], "labels": ["a"]},
}
OK = {"defined": {"objects": O}, "overlay": {"class": "overlay", "objects": O, "labels": ["a"]},
      "derived": {"class": "derived", "op": "ratio", "objects": O + ["d02"]},
      "projection": {"class": "derived", "op": "projection_x", "objects": O},
      "merged": {"class": "merged", "over": ["q"], "objects": O},
      "scan": {"class": "scan", "x": "q", "y": "sigma"}, "scan bin": {"class": "scan", "x": "q", "y": "bin:3", "objects": O},
      "compare": {"class": "compare", "objects": O, "configurations": ["a", "b"], "labels": ["x", "y"]},
      "sheet": {"class": "sheet", "pages": ["*/d01"], "columns": 2},
      "view": {"class": "view", "view": "leaderboard", "stats": "all", "name": "board"}}

REFUSED = [
    ('sheet needs pages', 'a sheet needs pages = ["<batch>/<page>", …]: globs of the pages it lays out', '.pages', 'pages = ["*/d02-x01-y01"]: that object in every batch'),
    ('sheet takes only its keys', 'a sheet takes no objects: it lays out pages as their figures drew them', '.objects', 'set it on the figure whose pages the sheet shows'),
    ("pages are a sheet's", "a defined figure draws pages: pages and columns are a sheet's", '', 'class = "sheet"'),
    ("columns are a sheet's", "an overlay figure draws pages: pages and columns are a sheet's", '', 'class = "sheet"'),
    ('view needs view', 'a view figure needs view = "<view>": a view of its stat set', '.view', 'class = "view", view = "leaderboard"'),
    ("view is a view figure's", "view and stats are a view figure's, not an overlay figure's", '.view', 'class = "view", view = "leaderboard"'),
    ("stats is a view figure's", "view and stats are a view figure's, not a defined figure's", '.view', 'class = "view", view = "leaderboard"'),
    ('view takes only its keys', "a view figure takes no ratio: it copies a stat set's view as the stats stage drew it", '.ratio', 'set it on the view: [stats.sets.<s>] views = ["<view>"], and its look in stats'),
    ('merged pages by plot_points', "a merged figure pages by plot_points: split is a defined or overlay figure's (or [plot]'s)", '.split', "its members are groups the figure makes, not the run's points"),
    ('compare pages by plot_points', "a compare figure pages by plot_points: sets is a defined or overlay figure's (or [plot]'s)", '.sets', "its members are groups the figure makes, not the run's points"),
    ("x and y are a scan's", "x and y are a scan figure's", '', 'class = "scan", x = "<swept quantity>", y = "sigma"'),
    ('scan needs x and y', 'a scan figure needs x and y', '', 'class = "scan", x = "<swept quantity>", y = "sigma"'),
    ('scan needs x', "a scan figure needs x, and y one of sigma, entries, integral, mean, bin:N (not 'sigma')", '.y', 'y = "sigma"; y = "bin:3", objects = ["d01-x01-y01"]'),
    ('scan y one of', "a scan figure needs x, and y one of sigma, entries, integral, mean, bin:N (not 'width')", '.y', 'y = "sigma"; y = "bin:3", objects = ["d01-x01-y01"]'),
    ('a figure needs objects', 'a figure needs objects = ["d02-x01-y01", …]: the objects its pages are made of', '.objects', None),
    ('defined needs objects', 'a figure needs objects = ["d02-x01-y01", …]: the objects its pages are made of', '.objects', None),
    ('scan reads one object', 'y = "mean" reads one object, and the figure names 2', '.objects', None),
    ('scan sigma reads at most one', 'y = "sigma" reads one object, and the figure names 2', '.objects', None),
    ('scan mean needs an object', 'a figure needs objects = ["d02-x01-y01", …]: the objects its pages are made of', '.objects', None),
    ('scan takes no labels', 'a scan figure takes no labels', '.labels', "its curves are the other curve axes' values, labelled by them"),
    ('defined takes no labels', 'a defined figure takes no labels', '.labels', 'its pages are the objects\' own, named and labelled as the analysis has them; class = "overlay" draws several objects on one page'),
    ('defined takes no name', 'a defined figure takes no name', '.name', 'its pages are the objects\' own, named and labelled as the analysis has them; class = "overlay" draws several objects on one page'),
    ("configurations are a compare's", "an overlay figure draws one configuration's points: configurations is a compare figure's", '.configurations', 'class = "compare"'),
    ('compare labels per configuration', "a compare figure's labels give one label per configuration (2)", '.labels', None),
    ('derived needs op', 'op = "ratio" | … is a derived figure\'s, and it needs one', '.op', 'class = "derived", op = "ratio", objects = ["d11-x01-y01", "d12-x01-y01"]'),
    ("op is a derived's", "an overlay figure derives nothing: op is a derived figure's", '.op', 'class = "derived", op = "ratio", objects = ["d11-x01-y01", "d12-x01-y01"]'),
    ('derived ratio takes two', 'op = "ratio" takes 2 objects, not 1', '.objects', None),
    ('derived projection takes one', 'op = "projection_x" takes 1 object, not 2', '.objects', None),
    ('derived takes no labels', 'a derived figure takes no labels', '.labels', 'its object is drawn as any object: its curves are the points'),
    ('merged takes no labels', 'a merged figure takes no labels', '.labels', "its pages are the objects' own, their curves the merged groups"),
    ('merged needs over', 'over = ["<quantity>", …] is a merged figure\'s, and it needs one', '.over', 'class = "merged", over = ["replica"]: the points merged over replica'),
    ("over is a merged's", "an overlay figure merges nothing: over is a merged figure's", '.over', 'class = "merged", over = ["replica"]: the points merged over replica'),
    ('overlay labels per object', 'labels must give one label per object (2)', '.labels', None),
]


def test_the_shipped_file_holds_the_eight_classes_and_names_the_class_keys_choices():
    names = list(schema.figure_classes())
    assert names == ["defined", "overlay", "merged", "compare", "derived", "scan", "sheet", "view"]
    assert schema.keys("figure")["class"]["choices"] == names


def test_a_field_the_loader_does_not_know_is_refused(monkeypatch, tmp_path):
    (tmp_path / "framework" / "schema").mkdir(parents=True)
    (tmp_path / "framework" / "schema" / "figure_classes.toml").write_text(
        '[overlay]\nplan = "x"\nneeds = [{ keys = ["objects"], text = "t" }]\n[scan]\nplan = "y"\nneedz = 1\n', encoding="utf-8")
    monkeypatch.setattr(schema, "heimdall_root", lambda: tmp_path)
    schema.figure_classes.cache_clear()
    try:
        with pytest.raises(HeimdallError, match="unknown field 'needz'"):
            schema.figure_classes()
    finally:
        schema.figure_classes.cache_clear()


@pytest.mark.parametrize("case, message, place, hint", REFUSED, ids=[row[0] for row in REFUSED])
def test_each_rule_of_each_class_is_refused_with_its_text(case, message, place, hint):
    with pytest.raises(HeimdallError) as refused:
        config_check.check_figure(CASES[case], "t.toml: [plot.figures.f]")
    assert (refused.value.message, refused.value.where, refused.value.hint) == (message, f"t.toml: [plot.figures.f]{place}", hint)


@pytest.mark.parametrize("case", list(OK))
def test_a_figure_that_keeps_its_class_rules_passes(case):
    config_check.check_figure(OK[case], "t.toml: [plot.figures.f]")


def test_every_class_has_a_plan_line_naming_only_the_figures_fields():
    for cls in schema.figure_classes().values():
        cls.plan.format(name="n", over="o", y="y", x="x", view="v", stats="s", configurations="c")


def test_plan_says_what_each_figure_makes_by_its_class(scratch):
    """--plan's figure lines (plot._plan_outputs), each its class's plan line with the figure's fields."""
    from test_plot import validated
    from runner import plot
    errand = validated(scratch, figures={"s": {"class": "scan", "x": "pdf", "y": "sigma"},
                                         "m": {"class": "merged", "over": ["pdf"], "objects": ["d01-*"]}})
    lines = plot._plan_outputs(errand, errand.configurations[errand.configuration or next(iter(errand.configurations))], [])
    assert "figure s (scan): sigma per point against pdf: plots/totality/<batch>/s" in lines
    assert "figure m (merged, objects d01-*): the points merged over pdf: plots/totality/<batch>/m/<object>" in lines


def test_a_metric_figure_is_refused_naming_the_stats_view_that_took_its_place(scratch):
    """Round 50 P1.3 (F2): class = "metric" is gone; a metric over a quantity's values is the stats view metric."""
    from test_plot import validated
    with pytest.raises(HeimdallError, match='class "metric" is gone; a metric over a quantity\'s values is the stats view metric') as refused:
        validated(scratch, figures={"m": {"class": "metric", "objects": ["d01-*"], "metric": "chi2_ndf"}})
    assert '+metric:<name>:<quantity>' in refused.value.message


def test_a_plot_table_is_parsed_into_figures_once_and_a_new_table_anew(scratch, monkeypatch):
    from test_plot import validated
    from runner import plot, plot_checks, plot_figures
    errand = validated(scratch, figures={"s": {"class": "scan", "x": "pdf", "y": "sigma"},
                                         "o": {"class": "overlay", "objects": ["d01-*", "d02-*"], "labels": ["a", "b"]}})
    parsed = []
    real = plot_figures._parsed
    monkeypatch.setattr(plot_figures, "_parsed", lambda *args: parsed.append(1) or real(*args))
    plot_figures._PARSED.clear()
    plot_checks.validate(errand)
    configuration = next(iter(errand.configurations.values()))
    plot._plan_outputs(errand, configuration, [])
    assert [f.key for f in plot_figures.by_class(errand)["scan"]] == ["s"] and plot_figures.by_class(errand)["view"] == []
    assert [f.key for f in plot_figures.figures(errand)] == ["s", "o"] and len(parsed) == 1
    errand.plot = {**errand.plot, "figures": {"o": errand.plot["figures"]["o"]}}     # a changed [plot] is a new table
    assert [f.key for f in plot_figures.figures(errand)] == ["o"] and len(parsed) == 2
    errand.plot["figures"]["o"]["labels"] = ["c", "d"]                               # changed in place: parsed again
    assert plot_figures.figures(errand)[0].labels == ("c", "d") and len(parsed) == 3


def test_cached_builds_once_a_digest_and_again_for_a_new_one(tmp_path):
    from runner import plot_data
    built = []
    target, stamp = tmp_path / "out.yoda", tmp_path / "out.sha256"

    def build():
        built.append(1)
        target.write_text("made", encoding="utf-8")
    assert plot_data._cached(target, stamp, "a 1\nb 2", build) and not plot_data._cached(target, stamp, "a 1\nb 2", build)
    assert plot_data._cached(target, stamp, "a 1\nb 3", build) and len(built) == 2
    stamp.write_text("a 1\nb 3\n", encoding="utf-8")                           # a stamp written with its newline
    assert not plot_data._cached(target, stamp, "a 1\nb 3", build)
    target.unlink()
    assert plot_data._cached(target, stamp, "a 1\nb 3", build) and len(built) == 3   # the target gone: built again
