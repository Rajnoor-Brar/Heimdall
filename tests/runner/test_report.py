"""runner/report.py (P4–P6; V207, V209–V211): a report's sources and recipe resolved into sections of
figures and statistics, the default recipe, both layouts, the ways in (a folder's report.toml, a recipe, an errand file's
[report] and its template), where each is built, what it draws for itself (resolved here, drawn by the build:
tests/integration/test_report_draw.py), --list and --init. Every tree is tmp_path's: HEIMDALL_RESULTS, HEIMDALL_RECORDS,
HEIMDALL_CONFIGS and HEIMDALL_REPORTS."""

from __future__ import annotations

import csv
import os
import shutil
from pathlib import Path

import pytest

from runner import (
    cli_parse, cli_plot, report_html, report_place, report_plan, report_sources, report_tex, stages)
from runner.errors import HeimdallError

DOCUMENT = """[source]
format = 2
config = "P/study"
configuration = "{label}"
label = "{label}"
title = "{label}"
errand = "validation"
assignment = "P"
folder = "P/validation/{folder}"
serial = 1
heimdall = "0123456789abcdef"
written = "2026-10-26T10:00:00+00:00"

[axes]
vary = ["pdf"]
plot_points = []
combine = []
fixed = {{}}

[quantities.pdf]
points = [
  {{ tag = "A", value = "A", label = "PDF A" }},
  {{ tag = "B", value = "B", label = "PDF B" }},
]

[plot]
draw = {draw}
{sets}
[members.A]
index = 0
choice = {{ pdf = 0 }}
values = {{ pdf = 0 }}
yoda = "points/A/run.yoda"
identity = "one"
complete = true
events = {events}

[members.B]
index = 1
choice = {{ pdf = 1 }}
values = {{ pdf = 1 }}
yoda = "points/B/run.yoda"
identity = "two"
complete = {complete}
events = {events}
"""

COLUMNS = ("page", "stratum", "object", "curve", "point", "reference", "is_reference", "bins", "area", "area_err", "ref_area",
           "cmp_area", "abs_area", "rel_abs_area", "area_ratio", "ratio_mean", "ratio_dev", "chi2", "ndf", "chi2_ndf")


def folder(results, name: str, label: str, events: int, complete: bool = True, cells=("18x275", "27x920"),
           objects=("d01-x01-y01", "d02-x01-y01", "d10-x01-y01"), draw=("totality",), errand="validation", assignment="P",
           sets=()):
    """A configuration's result folder: its document (`sets`: [plot].sets of its own, point A each), its points'
    YODAs, its totality pages (mpl) and their numbers."""
    where = results / assignment / errand / name
    (where / "points").mkdir(parents=True)
    tables = "".join(f'\n[plot.sets.{s}]\npoints = ["A"]\n' for s in ("totality", *sets)) if sets else ""
    text = DOCUMENT.format(label=label, folder=name, events=events, complete=str(complete).lower(),
                           draw="[" + ", ".join(f'"{s}"' for s in draw) + "]", sets=tables)
    (where / "plot.toml").write_text(text.replace('"validation"', f'"{errand}"').replace('"P"', f'"{assignment}"')
                                     .replace("P/validation/", f"{assignment}/{errand}/"), encoding="utf-8")
    for point in ("A", "B"):
        (where / "points" / point).mkdir()
        (where / "points" / point / "run.yoda").write_text("# a YODA\n", encoding="utf-8")
    rows = []
    for cell in cells:
        for obj in objects:
            page = where / "plots" / "totality" / cell / f"{obj}.pdf"
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_bytes(b"%PDF a page")
            page.with_suffix(".png").write_bytes(b"\x89PNG a page")
            for curve, point in (("PDF A", "A"), ("PDF B", "B")):
                rows.append({"page": f"{cell}/{obj}", "stratum": cell, "object": f"/ZEUS/{obj}", "curve": curve, "point": point,
                             "reference": "ZEUS", "is_reference": False, "bins": 10, "area": 1.0, "area_err": 0.1,
                             "ref_area": 1.0, "cmp_area": 1.0, "abs_area": 0.1, "rel_abs_area": 0.1, "area_ratio": 1.0,
                             "ratio_mean": 1.0, "ratio_dev": 0.1, "chi2": 9.0, "ndf": 9, "chi2_ndf": 1.0})
    (where / "plots" / "totality" / "index.html").write_text("<html></html>\n", encoding="utf-8")   # as a drawing writes it
    numbers = where / "statistics" / "numbers" / "statistics.csv"
    numbers.parent.mkdir(parents=True)
    with open(numbers, "w", encoding="utf-8", newline="") as handle:
        out = csv.DictWriter(handle, fieldnames=COLUMNS)
        out.writeheader()
        out.writerows(rows)
    return where


@pytest.fixture
def trees(tmp_path, monkeypatch):
    for var in ("HEIMDALL_RESULTS", "HEIMDALL_RECORDS", "HEIMDALL_CONFIGS", "HEIMDALL_REPORTS"):
        monkeypatch.setenv(var, str(tmp_path / var.removeprefix("HEIMDALL_").lower()))
    results = tmp_path / "results"
    folder(results, "01_pdf", "pdf", 10_000_000)
    folder(results, "02_events", "events", 10_000_000, complete=False)
    return tmp_path


def recipe(trees, name: str, text: str):
    path = trees / "configs" / "P" / f"{name}.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_a_sentence_upper_cases_a_latin_letter_and_leaves_a_symbol():
    assert report_place._sentence("tilt, Δ ln ratio") == "Tilt, Δ ln ratio"
    assert report_place._sentence("χ² significance (σ)") == "χ² significance (σ)" and report_place._sentence("") == ""


def test_a_setting_s_name_and_value_break_after_a_colon_and_a_header_also_between_words():
    assert report_tex._literal("LHAPDF6:MSTW2008lo68cl") == r"LHAPDF6:\allowbreak{}MSTW2008lo68cl"
    assert report_tex._setting("MultipartonInteractions:pT0Ref") == r"Multiparton\allowbreak{}Interactions:\allowbreak{}pT0Ref"
    assert report_tex._setting("TimeShower:QEDshowerByL") == r"Time\allowbreak{}Shower:\allowbreak{}QEDshower\allowbreak{}ByL"


def test_a_source_is_a_folder_a_run_a_path_or_a_glob(trees):
    assert [s.address for s in report_sources.sources(["P/validation/01_pdf"], "here")] == ["P/validation/01_pdf"]
    assert [s.address for s in report_sources.sources(["P/validation"], "here")] == ["P/validation/01_pdf", "P/validation/02_events"]
    assert [s.address for s in report_sources.sources(["P/validation/0*", "P/validation/01_pdf"], "here")] == \
        ["P/validation/01_pdf", "P/validation/02_events"]                                       # each once
    path = trees / "results" / "P" / "validation" / "02_events"
    assert [s.folder for s in report_sources.sources([str(path)], "here")] == [path]
    with pytest.raises(HeimdallError, match="no result folder P/validation/01_pfd") as error:
        report_sources.sources(["P/validation/01_pfd"], "here")
    assert "01_pdf" in str(error.value.hint)


def test_a_source_says_where_it_came_from(trees):
    first, second = report_sources.sources(["P/validation"], "here")
    facts = first.facts()
    assert facts["configuration"] == "pdf" and facts["heimdall"] == "0123456789ab" and facts["events"] == "10M"
    assert (facts["points"], facts["complete"], facts["incomplete"]) == (2, 2, [])
    assert facts["against"] == "each page's first curve"                     # the document maps no data
    assert second.facts()["incomplete"] == ["B"] and first.label("events") == "10M" and first.label("folder") == "pdf"


def test_a_sources_reference_curve_names_its_quantity_by_its_label(trees):
    """Round 40 (V539): the facts' "against the curve q = t" reads q's label: the vocabulary's for pdf, an errand's own."""
    from dataclasses import replace
    first, _ = report_sources.sources(["P/validation"], "here")
    first.doc.stats = {"reference": {"pdf": "MSTW08lo"}}
    assert first.facts()["against"] == "the curve PDF = MSTW08lo"
    first.doc.quantities["pdf"] = replace(first.doc.quantities["pdf"], label="parton densities")
    assert first.facts()["against"] == "the curve parton densities = MSTW08lo"


def test_a_marked_source_names_its_mark(trees):
    """V223: a source's facts carry its document's [source].mark, and --list and the front pages show it."""
    document = trees / "results" / "P" / "validation" / "01_pdf" / "plot.toml"
    document.write_text(document.read_text(encoding="utf-8").replace('serial = 1\n', 'serial = 1\nmark = "nlo_v2"\n'),
                        encoding="utf-8")
    first, second = report_sources.sources(["P/validation"], "here")
    assert (first.facts()["mark"], second.facts()["mark"]) == ("nlo_v2", "")
    plan = report_plan.planned("P/validation", [])
    listed = report_plan.listing(plan)
    assert any(line.startswith("  source P/validation/01_pdf: pdf [nlo_v2], 2 of 2") for line in listed)
    assert any(line.startswith("  source P/validation/02_events: events, ") for line in listed)
    assert r"\hdSmall\color{hdmuted} mark nlo\_v2" in "\n".join(report_tex._front(plan))


def test_the_default_report_is_the_headline_and_each_set_its_document_draws(trees):
    plan = report_plan.planned("P/validation/01_pdf", [])
    assert plan.name == "P/validation/01_pdf" and plan.out == trees / "reports" / "P" / "validation" / "01_pdf"
    results, pages = plan.sections                                    # round 57: the report preset, results first (D22)
    assert results.title == "Results" and results.part == "results"
    assert [(p.keys, p.include, p.set) for p in results.parts] == [(["overview", "marginals"], True, "all")]
    assert pages.title == "Pages: totality" and pages.part == "pages"
    assert [g.caption for g in pages.grids] == ["P/validation/01_pdf · totality · 18x275", "P/validation/01_pdf · totality · 27x920"]
    assert [f.page for f in pages.grids[0].figures] == ["18x275/d01-x01-y01", "18x275/d02-x01-y01", "18x275/d10-x01-y01"]
    assert all(f.file.suffix == ".pdf" for g in pages.grids for f in g.figures) and not plan.drawn()
    whole = report_plan.planned("P/validation", [])
    assert whole.name == "P/validation" and whole.out == trees / "reports" / "P" / "validation"    # a run's: its folder
    folder(trees / "results", "03_few", "few", 1_000_000, draw=("totality", "few"))                  # few: drawn nowhere
    plan = report_plan.planned("P/validation/03_few", [])
    assert [s.title for s in plan.sections] == ["Results", "Pages: totality"]
    assert plan.left == ["Pages: few: no source has few drawn, or a page of it to draw",          # nor a set few to draw
                         "Compare: no source has a compare figure drawn", "Tools: no source has a record of its points' tools"]
    assert "  left out: Pages: few: no source has few drawn, or a page of it to draw" in report_plan.listing(plan)




def test_a_pages_working_file_is_not_a_page(trees):
    """Round 35's <page>.working.<fmt> beside a drawn page is that page marked up, not a page of the set."""
    first = report_sources.sources(["P/validation/01_pdf"], "here")[0]
    before = first.pages("totality")
    page = before["18x275/d01-x01-y01"]
    for fmt in ("pdf", "png"):
        page.with_name(f"{page.stem}.working.{fmt}").write_bytes(page.read_bytes())
    assert first.pages("totality") == before


def test_the_default_reports_results_are_the_summarys_sections_by_id():
    """Round 57 (D22): the report preset's Results include the summary's own sections, one vocabulary (HEADLINE gone);
    an include naming no summary section is refused naming them."""
    from runner import config_check
    (results,) = [s for s in report_plan.default_specs() if "include" in s]
    assert results == {"title": "Results", "include": ["summary.overview", "summary.marginals"], "optional": True,
                       "part": "results"}
    assert not hasattr(report_sources, "HEADLINE")
    with pytest.raises(HeimdallError, match="no summary section 'summary.margnals'") as refused:
        config_check.check_include("summary.margnals", "here")
    assert "did you mean 'summary.marginals'" in refused.value.hint


def test_a_recipe_picks_pages_side_by_side_and_its_sources_can_be_replaced(trees):
    recipe(trees, "weekly", """[report]
title = "Weekly"
from  = ["P/validation/01_pdf"]

[[report.section]]
title  = "Side by side"
from   = ["P/validation"]
pages  = ["d1*"]
batches = ["18x275"]
layout = "sources"

[[report.section]]
title = "Its own"
pages = ["d01-*"]
""")
    plan = report_plan.planned("P/weekly.toml", [])
    side, own = plan.sections
    assert [g.caption for g in side.grids] == ["totality · 18x275/d10-x01-y01"]
    assert [f.label for f in side.grids[0].figures] == ["pdf", "events"]
    assert {f.source.address for g in own.grids for f in g.figures} == {"P/validation/01_pdf"}
    replaced = report_plan.planned("P/weekly.toml", ["P/validation/02_events"])
    assert {f.source.address for g in replaced.sections[1].grids for f in g.figures} == {"P/validation/02_events"}
    assert [f.label for f in replaced.sections[0].grids[0].figures] == ["pdf", "events"]       # its own from stays
    assert plan.title == "Weekly" and plan.name == "P/weekly.toml"
    assert plan.out == trees / "reports" / "P" / "validation"                    # where its sources meet in results/


def test_a_recipe_is_checked(trees):
    recipe(trees, "typo", '[report]\ntitle = "x"\n\n[[report.section]]\ntitle = "a"\npagez = ["*"]\n')
    with pytest.raises(HeimdallError, match="pagez") as error:
        report_plan.planned("P/typo.toml", ["P/validation/01_pdf"])
    assert "pages" in str(error.value.hint)
    recipe(trees, "two", '[report]\n\n[[report.section]]\ntitle = "a"\npages = ["*"]\nstats = ["leaderboard"]\n')
    with pytest.raises(HeimdallError, match="one of pages"):
        report_plan.planned("P/two.toml", ["P/validation/01_pdf"])
    recipe(trees, "stat", '[report]\n\n[[report.section]]\ntitle = "a"\nstats = ["chi2_ndf:rankin"]\n')
    with pytest.raises(HeimdallError, match="no part 'rankin' of chi2_ndf"):
        report_plan.planned("P/stat.toml", ["P/validation/01_pdf"])
    recipe(trees, "view", '[report]\n\n[[report.section]]\ntitle = "a"\nstats = ["strata:table"]\n')
    with pytest.raises(HeimdallError, match="the view 'strata' has no parts"):     # a view by its id (round 50 P2.2)
        report_plan.planned("P/view.toml", ["P/validation/01_pdf"])
    for old in ("top5", "scoreboard-cells", "head-to-head-2"):                 # names before the ranking: unknown sections
        recipe(trees, "old", '[report]\n\n[[report.section]]\ntitle = "a"\nstats = ["%s"]\n' % old)
        with pytest.raises(HeimdallError, match=f"no section or view '{old}'"):
            report_plan.planned("P/old.toml", ["P/validation/01_pdf"])
    recipe(trees, "category", '[report]\n\n[[report.section]]\ntitle = "a"\nstats = ["category:shap"]\n')
    with pytest.raises(HeimdallError, match="no category 'shap'") as error:
        report_plan.planned("P/category.toml", ["P/validation/01_pdf"])
    assert "accuracy" in str(error.value.hint)
    recipe(trees, "purpose", '[report]\n\n[[report.section]]\ntitle = "a"\nstats = ["purpose:trend"]\n')
    with pytest.raises(HeimdallError, match="no section or view 'purpose:trend'"):
        report_plan.planned("P/purpose.toml", ["P/validation/01_pdf"])
    recipe(trees, "look", '[report]\n\n[[report.section]]\ntitle = "a"\npages = ["*"]\nplot = { normalize = "area" }\n')
    with pytest.raises(HeimdallError, match="normalize"):
        report_plan.planned("P/look.toml", ["P/validation/01_pdf"])
    recipe(trees, "toolish", '[report]\n\n[[report.section]]\ntitle = "a"\ntools = ["*"]\nplot = { curves = { normalise = "area" } }\n')
    with pytest.raises(HeimdallError, match="plot is a pages, stats or bars section's"):
        report_plan.planned("P/toolish.toml", ["P/validation/01_pdf"])
    recipe(trees, "old", '[report]\n\n[[section]]\ntitle = "a"\npages = ["*"]\n')            # P2's form
    with pytest.raises(HeimdallError, match=r"a recipe has \[report\] alone, not \[section\]"):
        report_plan.planned("P/old.toml", ["P/validation/01_pdf"])
    with pytest.raises(HeimdallError, match="no recipe P/none.toml"):
        report_plan.planned("P/none.toml", ["P/validation/01_pdf"])
    with pytest.raises(HeimdallError, match="no result folder P/weekly"):              # no .toml: a source, always
        report_plan.planned("P/weekly", [])


def test_what_no_document_can_draw_is_refused_naming_what_it_has(trees):
    recipe(trees, "few", '[report]\n\n[[report.section]]\ntitle = "a"\nset = "few"\npages = ["*"]\n\n'
                         '[[report.section]]\ntitle = "b"\nset = "few"\nstats = ["leaderboard"]\n')
    with pytest.raises(HeimdallError, match="has no set few drawn, and its plot document no set few to draw") as error:
        report_plan.planned("P/few.toml", ["P/validation/01_pdf"])
    assert error.value.hint == "drawn there: totality; its sets: totality; optional = true passes it over"
    recipe(trees, "numbers", '[report]\n\n[[report.section]]\ntitle = "b"\nset = "few"\nstats = ["leaderboard"]\n')
    with pytest.raises(HeimdallError, match="has no set few measured, and its plot document no set few to draw"):
        report_plan.planned("P/numbers.toml", ["P/validation/01_pdf"])
    recipe(trees, "events", '[report]\n\n[[report.section]]\ntitle = "a"\npages = ["d01-*"]\nlayout = "sources"\nlabel = "events"\n')
    with pytest.raises(HeimdallError, match="two sources are labelled 10M"):
        report_plan.planned("P/events.toml", ["P/validation"])


def test_what_a_source_has_not_drawn_is_drawn_for_the_report(trees):
    """P6: a set its document has but did not draw, numbers it did not measure, pages drawn as PNG alone and a
    section's plot keys are drawn for the report by its build, one drawing per source and look, into the report's
    cache; --list says which and why. Until drawn, a grid waits (a figure with no file) and so do its numbers."""
    folder(trees / "results", "03_few", "few", 1_000_000, sets=("few",))
    recipe(trees, "drawn", '[report]\n\n[[report.section]]\ntitle = "a"\nset = "few"\npages = ["*"]\n\n'
                           '[[report.section]]\ntitle = "b"\nset = "few"\nstats = ["leaderboard"]\n\n'
                           '[[report.section]]\ntitle = "c"\npages = ["d01-*"]\nplot = { curves = { normalise = "area" } }\n\n'
                           '[[report.section]]\ntitle = "d"\nbars = ["*"]\nplot = { curves = { normalise = "area" } }\n\n'
                           '[[report.section]]\ntitle = "e"\npages = ["d01-*"]\n\n'
                           '[[report.section]]\ntitle = "f"\nset = "none"\npages = ["*"]\noptional = true\n')
    plan = report_plan.planned("P/drawn.toml", ["P/validation/03_few"])
    assert [s.title for s in plan.sections] == ["a", "b", "c", "d", "e"]
    assert plan.left == ["f: no source has none drawn, or a page of it to draw"]
    own, area = plan.drawings
    assert (own.look, own.sets, own.measured) == ({}, {"few": "not drawn there"}, {"few": "not measured there"})
    assert area.look == {"curves": {"normalise": "area"}} and area.sets == {"totality": "its section's plot keys"}
    assert area.measured == {"all": "its section's plot keys"}                    # numbers: a stat set's (V549)
    a, b, c, d, e = plan.sections
    assert [(f.page, f.file, f.why) for g in a.grids for f in g.figures] == [("*", None, "not drawn there")]
    assert [p.csv for p in b.parts] == [None] and [(x.csv, x.keys) for x in d.views] == [(None, ["strata"])]
    assert c.waiting() and not e.waiting() and len(plan.drawn()) == 4                 # e: copied, as drawn there
    said = report_plan.listing(plan)
    assert "  drawn for the report: P/validation/03_few: pages of few (not drawn there); numbers of few (not measured there)" in said
    assert ('  drawn for the report: P/validation/03_few with curves.normalise = "area" over its [plot]: pages of totality '
            "(its section's plot keys); numbers of all (its section's plot keys)") in said
    assert "  1 a: 0 figure(s) in 0 grid(s), the pages of P/validation/03_few drawn for the report" in said
    assert report_plan.drawings_root(plan) == Path(os.environ["HEIMDALL_CACHE"]) / "P" / "reports" / "validation" / "03_few" / ".drawn"
    for page in (trees / "results" / "P" / "validation" / "03_few" / "plots").rglob("*.pdf"):
        page.unlink()                                                                  # drawn there as PNG alone
    plan = report_plan.planned("P/validation/03_few", [])
    pages = next(s for s in plan.sections if s.title == "Pages: totality")
    assert [f.why for g in pages.grids for f in g.figures] == ["drawn there as PNG alone"]
    for yoda in (trees / "results" / "P" / "validation" / "03_few" / "points").rglob("*.yoda"):
        yoda.unlink()                                                                  # nothing to draw from: as it is
    plan = report_plan.planned("P/validation/03_few", [])
    pages = next(s for s in plan.sections if s.title == "Pages: totality")
    assert not plan.drawings and {f.file.suffix for g in pages.grids for f in g.figures} == {".png"}


def test_a_configuration_run_again_is_labelled_by_its_serial(trees):
    folder(trees / "results", "03_pdf", "pdf", 1_000_000)
    found = report_sources.sources(["P/validation"], "here")
    assert report_sources.labels(found, "folder") == {"P/validation/01_pdf": "01_pdf", "P/validation/02_events": "02_events",
                                              "P/validation/03_pdf": "03_pdf"}
    assert report_sources.labels(found[1:], "folder") == {"P/validation/02_events": "events", "P/validation/03_pdf": "pdf"}
    assert list(report_sources.labels(found[1:], "events").values()) == ["10M", "1M"]


def test_reports_are_built_where_results_has_their_sources_unless_told(trees):
    reports = trees / "reports"
    assert report_plan.planned("P/validation/01_pdf", []).out == reports / "P" / "validation" / "01_pdf"
    assert report_plan.planned("P/validation/0*", []).out == reports / "P" / "validation"
    folder(trees / "results", "01_pdf", "pdf", 1_000_000, errand="other")
    assert report_plan.planned("P/validation/01_pdf", ["P/other/01_pdf"]).out == reports / "P"          # two runs': P's
    folder(trees / "results", "01_pdf", "pdf", 1_000_000, assignment="Q")
    with pytest.raises(HeimdallError, match=r"several assignments \(P, Q\)") as error:
        report_plan.planned("P/validation/01_pdf", ["Q/validation/01_pdf"])
    assert "-o DIR" in str(error.value.hint)
    elsewhere = trees / "elsewhere"
    assert report_plan.planned("P/validation/01_pdf", ["Q/validation/01_pdf"], elsewhere).out == elsewhere
    recipe(trees, "out", '[report]\noutput = "P/weekly"\nfrom = ["P/validation/01_pdf", "Q/validation/01_pdf"]\n')
    assert report_plan.planned("P/out.toml", []).out == reports / "P" / "weekly"
    lifted = trees / "lifted"
    shutil.copytree(trees / "results" / "P" / "validation" / "01_pdf", lifted)
    with pytest.raises(HeimdallError, match="is not under results/"):
        report_plan.planned(str(lifted), [])


def test_a_document_or_title_in_the_names_before_i112_is_refused(trees):
    """a plot document's [source].project and .run are unknown keys."""
    from runner import plotdoc
    document = trees / "results" / "P" / "validation" / "01_pdf" / "plot.toml"
    text = document.read_text(encoding="utf-8")
    assert 'errand = "validation"' in text and plotdoc.load(document)[0].name == "validation"
    for old in ('run = "validation"\nassignment = "P"', 'errand = "validation"\nproject = "P"'):
        document.write_text(text.replace('errand = "validation"\nassignment = "P"', old), encoding="utf-8")
        with pytest.raises(HeimdallError, match=r"unknown key '(run|project)'") as caught:
            plotdoc.load(document)
        assert "migrate" not in caught.value.hint
    document.write_text(text, encoding="utf-8")


def test_a_folder_reads_its_own_report_toml(trees):
    where = trees / "results" / "P" / "validation" / "01_pdf"
    (where / report_sources.RECIPE).write_text('[report]\ntitle = "{errand}: {title}"\n\n[[report.section]]\ntitle = "Spectra"\n'
                                       'pages = ["d01-*"]\n', encoding="utf-8")
    plan = report_plan.planned("P/validation/01_pdf", [])
    assert [s.title for s in plan.sections] == ["Spectra"] and plan.recipe == where / report_sources.RECIPE
    assert plan.title == "validation: pdf" and plan.out == trees / "reports" / "P" / "validation" / "01_pdf"
    assert report_plan.planned(str(where / report_sources.RECIPE), []).sources[0].address == "P/validation/01_pdf"   # named itself
    both = report_plan.planned("P/validation", [])                    # several: the default, not one folder's recipe
    assert [s.title for s in both.sections] == ["Results", "Pages: totality"]               # Tools: no records
    recipe(trees, "weekly", '[report]\ntitle = "Weekly {configuration}"\n\n[[report.section]]\ntitle = "All"\npages = ["*"]\n')
    over = report_plan.planned("P/weekly.toml", ["P/validation/01_pdf"])            # a recipe over it: the recipe's
    assert [s.title for s in over.sections] == ["All"] and over.title == "Weekly pdf"
    assert report_plan.planned("P/weekly.toml", ["P/validation"]).title == "Weekly pdf, events"


@pytest.fixture
def study(trees):
    """A run TOML of the fixture's (Demo/validation) with a [report] naming a template, in tmp_path's configs/."""
    demo = trees / "configs" / "Demo"
    shutil.copytree(Path(os.environ["HEIMDALL_WORK"]) / "configs" / "Demo", demo)
    (demo / "weekly.toml").write_text('[report]\ntitle = "Weekly"\nsubtitle = "for the group"\nfrom = ["P/validation/01_pdf"]\n'
                                      'output = "Demo/weekly"\n\n[[report.section]]\ntitle = "Leaderboard"\nstats = ["leaderboard"]\n',
                                      encoding="utf-8")
    text = (demo / "validation.toml").read_text(encoding="utf-8")
    (demo / "study.toml").write_text(text + '\n[report]\ntemplate = "weekly"\ntitle = "{assignment} · {configuration}"\n\n'
                                     '[[report.section]]\ntitle = "Mine"\npages = ["d01-*"]\n', encoding="utf-8")
    return demo


def test_a_run_tomls_report_lays_its_own_over_its_template(study):
    plan = report_plan.planned("Demo/study.toml", ["P/validation/01_pdf"])
    assert [s.title for s in plan.sections] == ["Leaderboard", "Mine"]                        # the template's first
    assert plan.title == "P · pdf" and plan.subtitle == "for the group"                  # its keys over the template's
    assert plan.out.parts[-3:] == ("P", "validation", "01_pdf")              # the template's output: a recipe's own
    plain = report_plan.planned("Demo/validation.toml", ["P/validation/01_pdf"])         # no [report]: the default
    assert [s.title for s in plain.sections] == ["Results", "Pages: totality"]
    with pytest.raises(HeimdallError, match="name the folders"):
        report_plan.planned("Demo/study.toml", [])


def test_the_default_report_is_the_report_presets_sections():
    """Round 57 (D22): presets/default.toml names no report sections; the default report is
    framework/documents/presets/report.toml's: each measured set's summary sections, each drawn set's pages, the compare
    figures and the tools, each optional and in its part."""
    assert report_sources.preset_sections() == []
    results, pages, compare, tools = report_plan.default_specs()
    assert results["include"] == ["summary.overview", "summary.marginals"]
    assert pages == {"title": "Pages: {set}", "set": "*", "pages": ["*"], "optional": True, "part": "pages"}
    assert compare == {"title": "Compare", "compare": ["*"], "optional": True, "part": "compare"}
    assert tools == {"title": "Tools", "tools": ["*"], "optional": True, "part": "tools"}


def test_any_recipe_may_take_each_set_drawn_and_its_statistics_on_the_first_set_measured(trees):
    """set = "*": a section once a set drawn, {set} in its title filled in; stats with no set: the first set measured."""
    assert report_sources.expanded([{"title": "On {set}", "set": "*", "pages": ["d01-*"]}, {"title": "Head", "stats": ["leaderboard"]}],
                           ["totality", "a"], ["a"]) == [
        {"title": "On totality", "set": "totality", "pages": ["d01-*"]}, {"title": "On a", "set": "a", "pages": ["d01-*"]},
        {"title": "Head", "set": "a", "stats": ["leaderboard"]}]
    assert report_sources.expanded([{"title": "Head", "stats": ["leaderboard"]}], ["totality"], []) == []
    recipe = trees / "configs" / "Demo" / "every.toml"
    recipe.parent.mkdir(parents=True)
    recipe.write_text('[report]\ntitle = "Every"\n\n[[report.section]]\ntitle = "Pages of {set}"\nset = "*"\npages = ["d01-*"]\n\n'
                      '[[report.section]]\ntitle = "Head"\nstats = ["leaderboard"]\n', encoding="utf-8")
    plan = report_plan.planned("Demo/every.toml", ["P/validation/01_pdf"])
    assert [(s.title, s.spec.get("set")) for s in plan.sections] == [("Pages of totality", "totality"), ("Head", "all")]


def test_presets_false_and_no_sections_refuses_a_report_and_the_report_stage_skips(study, trees, monkeypatch):
    """R7: an errand file with presets = false and no [[report.section]], or a folder whose config said so, has no report."""
    text = (study / "validation.toml").read_text(encoding="utf-8")
    (study / "bare.toml").write_text("[file]\npresets = false\n\n" + text, encoding="utf-8")
    with pytest.raises(report_sources.NoSections, match=r"no report sections: \[file\] presets = false and no \[\[report.section\]\]") as refused:
        report_plan.planned("Demo/bare.toml", ["P/validation/01_pdf"])
    assert refused.value.hint == "write [[report.section]], or leave presets out"
    document = trees / "results" / "P" / "validation" / "01_pdf" / "plot.toml"
    document.write_text(document.read_text(encoding="utf-8").replace("[source]\n", "[source]\npresets = false\n", 1), encoding="utf-8")
    with pytest.raises(report_sources.NoSections):
        report_plan.planned("P/validation/01_pdf", [])
    said = []
    from test_plot import made_doc
    assert stages.report_after(made_doc(document), document, said.append, narrowed=None, failed=0) == 0
    assert said == ["report: no report recipe; [report] or a preset gives one"]


@pytest.mark.parametrize("table, message", [
    ('[report]\nfrom = ["P/validation/01_pdf"]\n', "an errand file's \\[report\\] takes no from"),
    ('[report]\noutput = "x"\n', "takes no output"),
    ('[report]\ntemplate = "nowhere"\n', "no report template 'nowhere'"),
    ('[report]\ntemplate = "study"\n', "a report's template is a recipe"),
    ('[report]\ntitel = "x"\n', "unknown key 'titel'"),
    ('[[report.section]]\ntitle = "x"\npages = ["*"]\nbackend = "mpl"\n', "unknown key 'backend'"),   # retired (round 24)
])
def test_a_run_tomls_report_is_checked_when_it_is_read(study, table, message):
    from runner import config
    text = (study / "validation.toml").read_text(encoding="utf-8")
    (study / "bad.toml").write_text(text + "\n" + table, encoding="utf-8")
    with pytest.raises(HeimdallError, match=message):
        config.load("Demo/bad")


def test_a_template_naming_itself_is_refused(study):
    from runner import config
    (study / "loop.toml").write_text('[report]\ntemplate = "loop2"\n', encoding="utf-8")
    (study / "loop2.toml").write_text('[report]\ntemplate = "loop"\n', encoding="utf-8")
    text = (study / "validation.toml").read_text(encoding="utf-8")
    (study / "round.toml").write_text(text + '\n[report]\ntemplate = "loop"\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="go round in a circle: round.toml → loop.toml → loop2.toml → loop.toml"):
        config.load("Demo/round")


def test_the_run_writes_its_report_toml_from_the_config(study, trees):
    from runner import config
    where = trees / "results" / "P" / "validation" / "01_pdf"
    written = report_sources.write_recipe(config.load("Demo/study"), where / "plot.toml")
    text = written.read_text(encoding="utf-8")
    assert written == where / "report.toml" and "Demo/study.toml's [report] and its template Demo/weekly.toml" in text
    assert 'title = "P · pdf"' in text and "from" not in text.split("\n[report]\n", 1)[1] and "output" not in text
    plan = report_plan.planned("P/validation/01_pdf", [])
    assert [s.title for s in plan.sections] == ["Leaderboard", "Mine"] and plan.title == "P · pdf"
    written = report_sources.write_recipe(config.load("Demo/validation"), where / "plot.toml")      # no [report]: the default
    text = written.read_text(encoding="utf-8")
    assert "the default report (Demo/validation.toml names no sections: framework/documents/presets/report.toml's)" in text
    assert "section" not in report_sources.load_recipe(written)                    # the report preset's, when it is built
    assert not list(where.glob("*.partial"))


def test_plan_writes_nothing_and_init_writes_a_recipe_once(trees, capsys):
    args = cli_parse.parse(["report", "P/validation/01_pdf", "--plan"])
    assert cli_plot.cmd_report(args) == 0
    said = capsys.readouterr().out
    assert said.startswith("report P/validation/01_pdf → ") and \
        "1 Results: the summary's sections of P/validation/01_pdf · all: overview, marginals" in said
    assert "    Results: Results: overview, marginals of P/validation/01_pdf · all" in said            # the tree
    assert "2 of 2 point(s), 10M events" in said and not (trees / "reports").exists()
    made = cli_parse.parse(["report", "P/weekly.toml", "--init", "P/validation/01_pdf"])
    assert cli_plot.cmd_report(made) == 0 and (trees / "configs" / "P" / "weekly.toml").is_file()
    with pytest.raises(HeimdallError, match="there already"):
        cli_plot.cmd_report(made)
    with pytest.raises(HeimdallError, match="name it, <A>/<E>.toml"):
        cli_plot.cmd_report(cli_parse.parse(["report", "P/weekly", "--init", "P/validation/01_pdf"]))
    plan = report_plan.planned("P/weekly.toml", [])
    assert [s.title for s in plan.sections] == ["Results", "totality"] and plan.sources[0].address == "P/validation/01_pdf"
    assert plan.sections[0].parts[0].keys == ["overview", "marginals"]
    assert report_sources.recipes("P") == ["P/weekly.toml"]
    assert "# accent   = \"#2a78d6\"" in (trees / "configs" / "P" / "weekly.toml").read_text(encoding="utf-8")


PYTHIA = """! from {base}
Beams:eCM = 13000.
PDF:pSet = {pdf}
! point {point}
Random:seed = {seed}
"""

SHERPA = """# point {point}
BEAMS: [2212, 2212]
PROCESSES:
- 93 93 -> 93 93:
    Order: {{QCD: {order}, EW: 0}}
PDF_SET: {pdf}
"""


def recorded(trees, name: str = "01_pdf", context: bool = True, points=("A", "B")) -> Path:
    """A configuration's records: each point complete, its cards and its context.toml as a run leaves them."""
    record = trees / "records" / "P" / "validation" / name
    for k, (point, identity, pdf) in enumerate(zip(("A", "B"), ("one", "two"), ("NNPDF", "CT18"))):
        (record / "points" / point).mkdir(parents=True, exist_ok=True)
        (record / "points" / point / ".complete").write_text(identity + "\n", encoding="utf-8")
        if point not in points:
            continue
        logs = record / "logs" / point
        (logs / "cards").mkdir(parents=True)
        (logs / "cards" / "pythia.cmnd").write_text(PYTHIA.format(base="/w/configs/P/base.cmnd", pdf=pdf, point=point, seed=k + 1),
                                                    encoding="utf-8")
        (logs / "cards" / "pythia.point.cmnd").write_text(f"PDF:pSet = {pdf}\n", encoding="utf-8")
        (logs / "cards" / "sherpa.yaml").write_text(SHERPA.format(point=point, order=2 + k, pdf=pdf), encoding="utf-8")
        if context:
            (logs / "context.toml").write_text(
                '[tools.pythia]\ntool = "pythia"\ncard = "/elsewhere/cards/pythia.cmnd"\ncard_parts = ["/w/base.cmnd"]\n\n'
                '[tools.sherpa]\ntool = "sherpa"\ncard = "/elsewhere/cards/sherpa.yaml"\n\n'
                f'[tools.rivet]\ntool = "rivet"\nanalyses = ["MC_JETS"]\nplugin_path = "/w/build/Rivet"\nrunner = "{point}"\n\n'
                '[tools.yd2rt]\ntool = "yd2rt"\n', encoding="utf-8")
    return record


def test_a_tools_card_is_its_baseline_and_what_varied_point_by_point(trees):
    recorded(trees)
    (source,) = report_sources.sources(["P/validation/01_pdf"], "here")
    pythia, rivet, sherpa = report_plan.configured(source, ["*"], [], "here")                      # yd2rt: given nothing
    assert (pythia.tag, pythia.ext) == ("pythia", ".cmnd")
    assert pythia.baseline == ["! from /w/configs/P/base.cmnd", "Beams:eCM = 13000."]      # read by name from cards/
    assert pythia.varied == [("A", "PDF A", ["PDF:pSet = NNPDF", "Random:seed = 1"]),          # comments left out
                             ("B", "PDF B", ["PDF:pSet = CT18", "Random:seed = 2"])]
    assert pythia.table() == (["PDF:pSet", "Random:seed"], [{"PDF:pSet": "NNPDF", "Random:seed": "1"},
                                                             {"PDF:pSet": "CT18", "Random:seed": "2"}])
    assert rivet.ext == "" and rivet.options == {"analyses": ["MC_JETS"], "plugin_path": "/w/build/Rivet"}
    assert rivet.table() == (["runner"], [{"runner": '"A"'}, {"runner": '"B"'}])          # an option that varied
    assert sherpa.baseline == ["BEAMS: [2212, 2212]", "PROCESSES:", "- 93 93 -> 93 93:"]
    assert sherpa.table() is None                                                          # a nested line varied
    assert sherpa.varied[0][2] == ["    Order: {QCD: 2, EW: 0}", "PDF_SET: NNPDF"]
    (hidden,) = report_plan.configured(source, ["pythia"], ["Random:*"], "here")
    assert hidden.table() == (["PDF:pSet"], [{"PDF:pSet": "NNPDF"}, {"PDF:pSet": "CT18"}])
    (nothing,) = report_plan.configured(source, ["yd2rt"], [], "here")                               # named: shown, and said
    assert nothing.notes == ["given no card and no options"]
    with pytest.raises(HeimdallError, match="have no tool 'pythai'") as error:
        report_plan.configured(source, ["pythai"], [], "here")
    assert "pythia" in str(error.value.hint)


def test_a_point_without_a_record_is_said_and_an_older_record_read_from_its_cards(trees):
    recorded(trees, points=("A",))
    (source,) = report_sources.sources(["P/validation/01_pdf"], "here")
    (pythia,) = report_plan.configured(source, ["pythia"], [], "here")
    assert [p for p, _, _ in pythia.varied] == ["A"] and pythia.notes == ["1 complete point(s) with no record, not shown: B"]
    folder(trees / "results", "03_old", "old", 1_000_000)
    recorded(trees, "03_old", context=False)
    (old,) = report_sources.sources(["P/validation/03_old"], "here")
    assert [g.tag for g in report_plan.configured(old, ["*"], [], "here")] == ["pythia", "sherpa"]     # cards/<tag>.*, no .point.
    with pytest.raises(HeimdallError, match="no record of its points' tools"):
        report_plan.configured(report_sources.sources(["P/validation/02_events"], "here")[0], ["*"], [], "here")


def test_the_default_report_ends_with_its_tools_and_tools_chooses_them(trees):
    recorded(trees)
    plan = report_plan.planned("P/validation/01_pdf", [])
    assert [s.title for s in plan.sections] == ["Results", "Pages: totality", "Tools"]           # results first (D22)
    assert [g.tag for g in plan.sections[-1].given] == ["pythia", "rivet", "sherpa"]
    assert "  3 Tools: tools of P/validation/01_pdf: pythia (2 point(s), 2 card line(s) alike, 2 varied key(s)), rivet (2 " \
           "point(s), 2 option(s) alike, 1 varied key(s)), sherpa (2 point(s), 3 card line(s) alike, a list of what varied)" \
           in report_plan.listing(plan)
    where = trees / "results" / "P" / "validation" / "01_pdf"
    (where / report_sources.RECIPE).write_text('[report]\ntools = []\n', encoding="utf-8")       # sections the default's
    assert [s.title for s in report_plan.planned("P/validation/01_pdf", []).sections] == ["Results", "Pages: totality"]
    (where / report_sources.RECIPE).write_text('[report]\ntools = ["sh*"]\n', encoding="utf-8")
    assert [g.tag for g in report_plan.planned("P/validation/01_pdf", []).sections[-1].given] == ["sherpa"]
    (where / report_sources.RECIPE).write_text('[report]\ncontext = "first"\n', encoding="utf-8")      # said: first
    assert [s.title for s in report_plan.planned("P/validation/01_pdf", []).sections] == ["Tools", "Results", "Pages: totality"]
    recipe(trees, "bad", '[report]\n\n[[report.section]]\ntitle = "a"\npages = ["*"]\nhide = ["x"]\n')
    with pytest.raises(HeimdallError, match="hide is a tools section's"):
        report_plan.planned("P/bad.toml", ["P/validation/01_pdf"])


GENERATORS = """[source]
format = 2
config = "P/study"
configuration = "generator_pdf"
errand = "zeus"
assignment = "P"
folder = "P/zeus/01_generator_pdf"

[axes]
vary = ["generator", "pdf"]
plot_points = ["generator"]
combine = []
fixed = { generator = "#1", beams = "#1", pdf = "#1" }

[quantities.generator]
points = [
  { tag = "py8", value = "pythia", label = "Pythia 8.318" },
  { tag = "sh3", value = "sherpa", label = "Sherpa 3.0.5" },
]

[quantities.beams]
points = [{ tag = "ep", value = [-11, 2212], label = "$e^{+}p$" }]

[quantities.pdf]
points = [
  { tag = "NNPDF23", value = "NNPDF23_nlo", label = "NNPDF 2.3" },
  { tag = "NNPDF23_lo", value = "NNPDF23_lo", label = "NNPDF 2.3 LO" },
  { tag = "CT18", value = "CT18NLO", label = "CT18" },
]

[plot]

[plot.sets.few]
pages = []
curves = [{ generator = "py8", pdf = ["NNPDF23_lo", "CT18"] }, { generator = "sh3", pdf = "NNPDF23" }]

[plot.sets.pythia]
pages = { generator = "py8" }
curves = { pdf = "all" }

[members.py8_NNPDF23]
index = 0
choice = { generator = 0, pdf = 0 }
values = { generator = 0, pdf = 0 }
yoda = "points/py8_NNPDF23/run.yoda"
identity = "one"
complete = true
events = 1000
"""


def test_a_sets_sub_header_names_its_axes_and_what_is_fixed_and_a_cell_its_labels(trees):
    """a set's pages and curves along its axes, as their labels, and the quantities held fixed; a page cell
    read as its tags' labels, the longest tag first."""
    where = trees / "results" / "P" / "zeus" / "01_generator_pdf"
    where.mkdir(parents=True)
    (where / "plot.toml").write_text(GENERATORS, encoding="utf-8")
    (source,) = report_sources.sources(["P/zeus/01_generator_pdf"], "here")
    fixed = ("Fixed", ["beams: $e^{+}p$"])
    assert report_plan.set_head(source, "few").facts == [
        ("Pages", ["a page per object, every curve on it"]),
        ("Curves", ["generator: Pythia 8.318 · pdf: NNPDF 2.3 LO, CT18", "generator: Sherpa 3.0.5 · pdf: NNPDF 2.3"]), fixed]
    assert report_plan.set_head(source, "pythia").facts == [("Pages", ["generator: Pythia 8.318"]),
                                                       ("Curves", ["pdf: NNPDF 2.3, NNPDF 2.3 LO, CT18"]), fixed]
    assert report_plan.set_head(source, "totality").facts == [("Pages", ["generator: Pythia 8.318, Sherpa 3.0.5"]),
                                                         ("Curves", ["pdf: NNPDF 2.3, NNPDF 2.3 LO, CT18"]), fixed]
    assert report_plan.set_head(source, "pythia", {"sets": {"pythia": {"pages": {"generator": "py8"}, "curves": {"pdf": "!CT18"}}}}) \
        .facts[1] == ("Curves", ["pdf: all but CT18"])                       # a section's plot keys over the document's
    assert report_plan.batch_label(source.doc, "py8") == "Pythia 8.318"
    assert report_plan.batch_label(source.doc, "NNPDF23_lo_py8") == "NNPDF 2.3 LO, Pythia 8.318"
    assert report_plan.batch_label(source.doc, "18x275") == "18x275"
    plan = report_plan.planned("P/validation/01_pdf", [])
    first, second = plan.sections[1].grids
    assert first.head.set == "totality" and first.head.address == "P/validation/01_pdf" and second.head is None
    assert first.head.facts == [("Pages", ["a page per object, every curve on it"]), ("Curves", ["pdf: PDF A, PDF B"])]
    assert (first.batch, second.batch) == ("18x275", "27x920")


def test_a_recipes_look_is_kept_and_checked(trees):
    """[report]'s look keys on the plan; a bad one refused."""
    assert report_plan.planned("P/validation/01_pdf", []).look == report_plan.Look()
    recipe(trees, "look", '[report]\nfont = "serif"\nsize = 10.5\naccent = "#d62728"\ncolumns = 3\ncontents = false\n')
    assert report_plan.planned("P/look.toml", ["P/validation/01_pdf"]).look == report_plan.Look("serif", 10.5, "#d62728", False, 3)
    for line, message in (('accent = "red"', "accent is a colour as #rrggbb"), ("size = 13", "size is at most 12"),
                          ("columns = 0", "columns"), ('font = "mono"', "mono"), ("size = 7", "size")):
        recipe(trees, "bad", f"[report]\n{line}\n")
        with pytest.raises(HeimdallError, match=message):
            report_plan.planned("P/bad.toml", ["P/validation/01_pdf"])


def test_a_cards_lines_are_highlighted():
    """keys, = and :, numbers, words and comments marked for Verbatim's commandchars; \\, { and } escaped."""
    assert report_tex.highlight("Beams:eCM = 318. ! the energy") == r"\hdK{Beams:eCM} \hdP{=} \hdN{318.} {\hdC ! the energy}"
    assert report_tex.highlight("HadronLevel:all = off") == r"\hdK{HadronLevel:all} \hdP{=} \hdB{off}"
    assert report_tex.highlight("    Order: {QCD: 2}") == r"    \hdK{Order}\hdP{:} \hdLB{}QCD: 2\hdRB{}"
    assert report_tex.highlight("- 93 93 -> 93 93:") == "- 93 93 -> 93 93:"
    assert report_tex.highlight("set /Herwig/Gen:NumberOfEvents 1000") == r"\hdB{set} /Herwig/Gen:NumberOfEvents \hdN{1000}"
    assert report_tex.highlight(r"# a \path {x}") == r"{\hdC # a \hdBS{}path \hdLB{}x\hdRB{}}"
    assert report_tex.highlight('PDF:pSet = "a ! b" # yaml') == r'\hdK{PDF:pSet} \hdP{=} "a ! b" {\hdC # yaml}'


def test_typeset_takes_any_colour_and_keeps_a_short_table_whole():
    """a cell's ink or fill as Matplotlib names it ("white"); a table of a few rows asks for room for all of
    them on its page, a long one for its head and a few rows."""
    typeset, model = report_plan._typeset(), report_place.statstable.summary().document
    assert [typeset._hex(c) for c in ("white", "#2a78d6", (1.0, 0.5, 0.0))] == ["FFFFFF", "2A78D6", "FF8000"]
    short = model.Table("t", "a table", ["a"], [model.Row(f"r{k}", [model.Cell("1")]) for k in range(5)])
    long = model.Table("t", "a table", ["a"], [model.Row(f"r{k}", [model.Cell("1")]) for k in range(40)])
    assert typeset.keep(short) == 24 + 3 * typeset.ROW + 5 * typeset.ROW
    assert typeset.keep(long) == 24 + 3 * typeset.ROW + typeset.HEAD_ROWS * typeset.ROW


def test_index_titles_show_labels_as_text():
    """index.html's titles and a set's facts: a label's $…$ as Unicode, as the statistics' own pages read it."""
    assert report_html.shown_text("Inclusive $k_T$ jets") == "Inclusive kT jets"
    assert report_html.shown_text("$e^{+}p$ at $\\sqrt{s}$ = 318 GeV") == "e+p at √s = 318 GeV"
    assert report_html.shown_text("a & b") == "a & b"


def test_what_was_run_comes_first_and_how_the_numbers_are_made_after_it(trees):
    """a recipe's tools sections first, in its order, then How the numbers are made, then its results in its
    order; context = "last" puts them after; method = false leaves the method out."""
    recorded(trees)
    body = ('\n[[report.section]]\ntitle = "Spectra"\npages = ["d01-*"]\n\n[[report.section]]\ntitle = "Numbers"\n'
            'stats = ["chi2_ndf"]\n\n[[report.section]]\ntitle = "Cards"\ntools = ["pythia"]\n\n'
            '[[report.section]]\ntitle = "Options"\ntools = ["rivet"]\n')
    recipe(trees, "order", '[report]\nfrom = ["P/validation/01_pdf"]\n' + body)
    plan = report_plan.planned("P/order.toml", [])
    assert [s.title for s in plan.sections] == ["Cards", "Options", "Spectra", "Numbers"] and plan.method
    listed = report_plan.listing(plan)
    assert "  How the numbers are made: the method record, an appendix" in listed
    assert listed[listed.index("  the document:"):] == [
        "  the document:", "    Overview: What was run", "    Tools: Cards · Options", "    Results: Spectra · Numbers",
        "    Method (Appendix): How the numbers are made"]
    recipe(trees, "last", '[report]\nfrom = ["P/validation/01_pdf"]\ncontext = "last"\nmethod = false\n' + body)
    plan = report_plan.planned("P/last.toml", [])
    assert [s.title for s in plan.sections] == ["Spectra", "Numbers", "Cards", "Options"] and not plan.method
    assert not any("How the numbers are made" in line for line in report_plan.listing(plan))
    recipe(trees, "bad", '[report]\ncontext = "middle"\n')
    with pytest.raises(HeimdallError, match="middle"):
        report_plan.planned("P/bad.toml", ["P/validation/01_pdf"])




def test_a_sections_cells_is_refused_naming_batches():
    """Round 50 P5 (R42 Q1): a section's `cells`, the folders of a set's pages, is `batches`; the old key is refused
    naming it, before the schema would call it unknown."""
    from runner import config_check
    with pytest.raises(HeimdallError, match="a section's cells is batches") as refused:
        config_check.check_report({"section": [{"title": "T", "pages": ["d01*"], "cells": ["18x275"]}]}, "r.toml")
    assert refused.value.where == "r.toml section 1.cells" and refused.value.hint == "batches = ['18x275']"
    config_check.check_report({"section": [{"title": "T", "pages": ["d01*"], "batches": ["18x275"]}]}, "r.toml")
