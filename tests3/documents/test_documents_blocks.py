"""Round 43 P5.1: each block kind's fill from the set's inputs (documents.blocks), drawing nothing: a block with nothing
to show is left out of the data, and a section with nothing left is left out of the tree (model.shown)."""

from __future__ import annotations

from documents import blocks, build, model

VIEWS = [  # as statstable.view_jobs lists a view's figures: S on the summary (and its PDF), H on the web page alone
    {"view": "strata", "title": "Strata", "path": "views/strata/strata_01.svg", "caption": "page 1",
     "csv": "views/strata/strata.csv", "where": "SH", "printed": "/w/views/strata/strata_01.pdf", "page": 1},
    {"view": "strata", "title": "Strata", "path": "views/strata/strata_02.svg", "caption": "page 2",
     "csv": "views/strata/strata.csv", "where": "H", "printed": "", "page": 2},
    {"view": "metric:chi2_ndf", "title": "chi2/ndf", "path": "views/metric/chi2_ndf.svg", "caption": "",
     "csv": "views/metric/chi2_ndf.csv", "where": "H", "printed": "", "page": 1},
]


def fill(block, inputs, section=None):
    return blocks.FILLS[block.KIND](block, section, inputs)


def test_a_view_is_its_figures_the_web_pages_all_the_pdfs_its_summary_ones():
    shown = fill(model.View("v", view="strata"), blocks.Inputs(views=VIEWS))
    assert [i.key for i in shown] == ["view-strata"]
    assert [lazy for *_, lazy in shown[0].files] == [False, True]          # the web page's own loaded lazily
    assert shown[0].printed == [("/w/views/strata/strata_01.pdf", "page 1", 1)] and shown[0].only == ""


def test_a_declared_view_is_found_by_its_family_and_a_web_only_one_is_not_in_the_pdf():
    shown = fill(model.View("v", view="metric"), blocks.Inputs(views=VIEWS))
    assert [i.key for i in shown] == ["view-metric-chi2_ndf"] and shown[0].only == "html" and not shown[0].printed


def test_a_view_the_set_does_not_draw_has_no_data():
    assert fill(model.View("v", view="pareto"), blocks.Inputs(views=VIEWS)) is None


def test_a_table_is_its_items_by_id_and_none_without_them():
    item = model.Text("leaderboard", "Leaderboard", [("", "a line", "", False)])
    inputs = blocks.Inputs(tables={"leaderboard": [item], "pages": []})
    assert fill(model.TableBlock("t", table="leaderboard"), inputs) == [item]
    assert fill(model.TableBlock("t", table="pages"), inputs) is None
    assert fill(model.TableBlock("t", table="baseline"), inputs) is None


def test_tiles_title_record_raw_and_prose_say_what_the_inputs_give_and_nothing_else():
    empty = blocks.Inputs()
    assert fill(model.Tiles("t"), empty) is None and fill(model.Record("r"), empty) is None
    assert fill(model.Raw("r", text=""), empty) is None and fill(model.Title("t"), empty) is None
    given = blocks.Inputs(tiles=[(3, "points")], title={"title": "Statistics"},
                          record=[model.Text("method-cost", "Cost", [])], fields={"overview": {"leader": "a"}})
    assert fill(model.Tiles("t"), given) == {"tiles": [(3, "points")], "facts": []}
    assert fill(model.Title("t", subtitle="mine"), given) == {"title": "Statistics", "subtitle": "mine", "kicker": ""}
    assert [t.key for t in fill(model.Record("r"), given)] == ["method-cost"]
    overview = build.section("overview")
    assert fill(model.Prose("p", template="overview/finding.j2"), given, overview) == {"leader": "a"}
    assert fill(model.Prose("p", template="marginals/finding.j2"), given, build.section("marginals")) is None


def test_files_are_the_ones_there_under_the_work_dir(scratch):
    (scratch / "plots").mkdir()
    (scratch / "plots" / "mine.pdf").write_bytes(b"%PDF-1.5\n")
    block = model.Files("f", files=("plots/mine.pdf", "plots/gone.png"), caption="Mine")
    shown = fill(block, blocks.Inputs(root=scratch))
    assert [name for _, name, *_ in shown.files] == ["mine.pdf"] and shown.title == "Mine"
    assert fill(model.Files("f", files=("plots/gone.png",)), blocks.Inputs(root=scratch)) is None


def test_the_summary_filled_from_nothing_but_its_tiles_shows_the_overview_alone():
    tree = build.build("summary")
    filled = blocks.fill(tree, blocks.Inputs(tiles=[(3, "points")], title={"title": "Statistics"}))
    shown = model.shown(tree, filled)
    assert [s.id for _, s in shown.sections()] == ["overview"]
    assert set(filled.data) == {"title", "contents", "overview.1"}            # the front's, then the tiles
