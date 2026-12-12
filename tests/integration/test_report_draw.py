"""heimdall u-res report draws for itself (V211): what a run's folder has not drawn or measured, what it drew as
PNG alone, a section's plot keys and a set of a section's own, drawn by plot.draw and plot.measure from the folder's
plot document into the report's cache; the folder's results/ and records/ byte for byte as they were.

The points are test_plot_stage's: four (lepton × pdf), their products the two legacy mini YODAs, complete.
"""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from runner import paths, report, report_place, report_plan, tools_point

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tests" / "runner"))
sys.path.insert(0, str(REPO / "tests" / "integration"))
from helpers import parse, raw  # noqa: E402
from test_plot_stage import BUILT, BY_PDF, LEGACY, completed  # noqa: E402

pytestmark = [pytest.mark.slow, pytest.mark.skipif(not BUILT, reason="heimdall utils build --framework"),
              pytest.mark.skipif(not (shutil.which("latexmk") and shutil.which("pdflatex")), reason="latexmk and pdflatex make report.pdf")]

def staged(errand, configuration, members, say, names=("plot", "stats", "report"), narrowed=None) -> int:
    """A Run's plot document written, then its stages of `names` run on it (the plot stage draws, the stats stage
    measures), as a run's plot and stats stages do."""
    from runner import stages
    found = stages.run_document(errand, configuration, members, say)
    return stages.on_document(*found, say, set(names), narrowed=narrowed) if found else 0



@pytest.fixture
def folder(scratch):
    """A configuration whose points are complete and whose run wrote its plot document (its sets: the totality and
    by_pdf; PNG alone) and report.toml, nothing drawn or measured: (run, configuration, plans, its address)."""
    data = raw(errand__name="reportdraw", errand__cfgs__one__sweeps=["lepton", "pdf"], errand__cfgs__one__plot_points=["lepton"],
               quantities__lepton={"key": {"pythia": "Beams:idB"}, "values": [11, -11], "tags": ["em", "ep"]},
               quantities__pdf__labels=["MSTW 2008 LO", "NNPDF 2.3 LO"],
               plot={"output": {"formats": ["png"], "dpi": 100}, "ratio": {"show": True},
                     "curves": {"min_entries": 10}, "axes": {"range_pad": 1},
                     "data": {"file": str(LEGACY / "ydmrg" / "photo_eic_data.yoda"), "legend": "legacy",
                              "map": {"d01-x01-y01": "/REF/photo_eic/d01-x01-y01"}},
                     "sets": [BY_PDF]})
    errand = parse(data, scratch)
    configuration = errand.pick(None)
    plans = completed(errand, configuration)
    assert staged(errand, configuration, plans, lambda line: None, names=()) == 0
    here = plans[0].folders
    assert (here.results / "report.toml").is_file() and not here.plots.exists() and not here.statistics.exists()
    address = tools_point.run_dir(errand, configuration).as_posix()
    # the reports root outlives a session, and mpl's pages are the same each time: an earlier session's report.pdf
    # would be found unchanged, and built by no pass
    shutil.rmtree(paths.reports_root() / address, ignore_errors=True)
    return errand, configuration, plans, address


def tree(*roots: Path) -> dict[str, str]:
    """Every file and folder under these, and each file's sha256."""
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "folder"
            for root in roots for p in sorted(root.rglob("*"))}


def text_of(pdf: Path) -> str:
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, encoding="utf-8").stdout


def test_a_folder_never_drawn_is_drawn_for_its_report(folder):
    """Its report.toml's default sections: the totality's numbers measured and both sets' pages drawn, into the
    report's cache, never into results/; a rebuild draws and copies nothing."""
    errand, configuration, plans, address = folder
    here = plans[0].folders
    before = tree(here.results, here.record)
    plan = report_plan.planned(address, [])
    (drawing,) = plan.drawings
    assert drawing.sets == {"totality": "not drawn there", "by_pdf": "not drawn there"}
    assert drawing.measured == {"all": "not measured there"}                    # numbers: a stat set's (V549)
    said: list[str] = []
    report.build(plan, said.append)
    assert tree(here.results, here.record) == before, "the source was written"
    assert f"report: drawing {address}: pages of totality (not drawn there), by_pdf (not drawn there); " \
           "numbers of all (not measured there)" in said
    root = report_plan.drawings_root(plan)
    assert root == paths.cache_root() / errand.assignment / "reports" / Path(address).relative_to(errand.assignment) / ".drawn"
    drawn = root / report_plan.slug(address) / "results"
    assert (drawn / "plots" / "totality" / "em" / "d01-x01-y01.pdf").is_file()       # pdf and png, for the report
    assert (drawn / "statistics" / "numbers" / "statistics.csv").is_file() and (root / report_plan.slug(address) / "drawn.key").is_file()
    out = paths.reports_root() / address
    assert plan.out == out and (out / "report.pdf").is_file()
    assert [s.title for s in plan.sections] == ["Leaderboard", "Marginals", "Pages: totality", "Pages: by_pdf"] and not plan.drawn()
    shown = sorted(p.relative_to(out / "figures").as_posix() for p in (out / "figures").rglob("*.pdf"))
    pages = [f for f in shown if "_Pages_" in f]
    assert len(pages) == 34 + 4 and "03_Pages_totality/001_one_em_d01-x01-y01.pdf" in shown        # 34 pages, by_pdf's 4
    views = [f for f in shown if "_Pages_" not in f]                       # the set's views (round 50 P2.2)
    assert views[:2] == ["01_Leaderboard/001_leaderboard.pdf", "01_Leaderboard/002_lepton-pdf_duet.pdf"]   # leaderboard, duet: its page in the view's one PDF (round 52)
    assert any(f.startswith("01_Leaderboard/") and "photo_eic" in f for f in views)                     # strata
    assert views[-1] == "02_Marginals/001_marginals.pdf" and len(views) == 4
    assert list((out / "stats" / "01_Leaderboard").glob("*.csv")) and not list((out / "stats").rglob("*.pdf"))   # typeset
    rows = list(csv.reader(open(out / "figures" / "03_Pages_totality" / "001_one_em_d01-x01-y01.csv", encoding="utf-8")))
    assert rows[0] == list(report_place.FIGURE_COLUMNS) and {r[0] for r in rows[1:]} >= {p.point.name for p in plans if p.point.name.startswith("em_")}
    words = text_of(out / "report.pdf")
    assert "Drawn for this report" in words and "Leaderboard" in words
    again: list[str] = []
    report.build(report_plan.planned(address, []), again.append)
    assert not any(line.startswith("report: drawing") for line in again), again
    assert "0 file(s) copied" in again[0] and again[0].endswith("0 drawn") and "report.pdf unchanged" in again[1]
    assert tree(here.results, here.record) == before


def test_the_reports_drawings_are_the_same_bytes_at_one_worker_and_at_six(folder, monkeypatch):
    """Round 41 P4.4: a report's drawings, its pages and its numbers' drawings in one pass, the same files and bytes
    drawn at one worker and at six (dates pinned by SOURCE_DATE_EPOCH: matplotlib's PDFs, pdfTeX's)."""
    from runner import plot_figures
    _, _, _, address = folder
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    monkeypatch.setenv("FORCE_SOURCE_DATE", "1")
    real = plot_figures.drawing_settings
    out = {}
    for workers in (1, 6):
        monkeypatch.setattr(plot_figures, "drawing_settings", lambda plot, w=workers: {**real(plot), "workers": w})
        plan = report_plan.planned(address, [])
        root = report_plan.drawings_root(plan)
        shutil.rmtree(root, ignore_errors=True)
        report.build(plan, lambda line: None)
        drawn = root / report_plan.slug(address) / "results"
        out[workers] = {Path(k).relative_to(drawn).as_posix(): v for k, v in tree(drawn).items()}
    assert out[1] == out[6] and any(k.endswith("summary.pdf") for k in out[1]) and any(k.endswith(".pdf") for k in out[1])


def test_a_sections_plot_keys_and_a_set_of_its_own_are_drawn_for_the_report(folder, scratch):
    """Drawn as PNG alone, the folder's pages are drawn again for the report (as PDFs); a section's plot = {…}
    draws its pages and measures its numbers so (curves.normalise = "area": every area one), its bars the strata view
    of that measuring (round 50 P2.2); a set the run never had is drawn from the section's own sets."""
    errand, configuration, plans, address = folder
    here = plans[0].folders
    assert staged(errand, configuration, plans, lambda line: None) == 0       # pages as PNG, and their numbers
    before = tree(here.results, here.record)
    recipe = scratch / "shapes.toml"
    recipe.write_text("""[report]
title = "Shapes of {configuration}"

[[report.section]]
title = "As drawn"
pages = ["d01-*"]

[[report.section]]
title = "Shapes"
pages = ["d01-*"]
plot = { curves = { normalise = "area" } }

[[report.section]]
title = "Shape numbers"
stats = ["chi2_ndf:table"]
plot = { curves = { normalise = "area" } }

[[report.section]]
title = "Shape bars"
bars = ["*d01-x01-y01"]
plot = { curves = { normalise = "area" } }

[[report.section]]
title = "Mine"
set = "mine"
pages = ["*"]
plot = { sets = { mine = { pages = { lepton = "all" }, curves = { pdf = "all" }, objects = ["d02-*"] } } }
""", encoding="utf-8")
    plan = report_plan.planned(str(recipe), [address])
    own, area, mine = plan.drawings
    assert own.sets == {"totality": "drawn there as PNG alone"} and not own.measured
    assert area.look == {"curves": {"normalise": "area"}} and set(area.sets) == {"totality"} and set(area.measured) == {"all"}
    assert set(mine.sets) == {"mine"}
    said: list[str] = []
    report.build(plan, said.append)
    assert tree(here.results, here.record) == before, "the source was written"
    root = report_plan.drawings_root(plan)
    page = tomllib.loads((area.folder / "work" / "totality" / "em" / "d01-x01-y01.toml").read_text(encoding="utf-8"))
    assert page["page"]["normalise"] == "area"
    rows = list(csv.DictReader(open(area.results / "statistics" / "numbers" / "statistics.csv", encoding="utf-8")))
    measured = json.loads((area.results / "statistics" / "numbers" / "set.json").read_text(encoding="utf-8"))
    assert measured["lens"]["normalise"] == "area"                                    # the section's plot keys, its lens
    own = {r["point"]: r["area"] for r in csv.DictReader(open(here.results / "statistics" / "numbers" / "statistics.csv", encoding="utf-8"))}
    assert rows and all(r["area"] != own[r["point"]] for r in rows)       # normalised, then cut to the data's window (V547)
    assert sorted(p.name for p in root.iterdir()) == sorted(d.folder.name for d in plan.drawings)
    out = plan.out
    assert out == paths.reports_root() / address
    for section, count in (("01_As_drawn", 2), ("02_Shapes", 2), ("05_Mine", 2)):
        assert len(list((out / "figures" / section).glob("*.pdf"))) == count, section
    assert all("d02-x01-y01" in p.name for p in (out / "figures" / "05_Mine").glob("*.pdf"))
    assert list((out / "stats" / "03_Shape_numbers").glob("*.csv")) and not (out / "stats" / "04_Shape_bars").exists()
    assert list((out / "figures" / "04_Shape_bars").glob("*.pdf"))                 # the strata view, as the report measured it
    assert not (here.plots / "mine").exists()
    words = text_of(out / "report.pdf")
    assert "as this report measures it" in words and 'curves.normalise = "area"' in words


def test_the_report_stage_ends_a_drawing_in_the_runs_report(folder):
    """The report stage after the plot stage: every page drawn, then the Run's report built in the same drawing,
    naming its PDF; narrowed by --points, it says so and builds none."""
    errand, configuration, plans, address = folder
    out = paths.reports_root() / address
    shutil.rmtree(out, ignore_errors=True)
    asked = errand
    said: list[str] = []
    assert staged(asked, configuration, plans, said.append, narrowed="--points") == 0
    assert "report: skipped, the drawing was narrowed (--points)" in said and not (out / "report.pdf").exists()
    said.clear()
    assert staged(asked, configuration, plans, said.append) == 0
    assert (out / "report.pdf").is_file()
    assert said[-1] == f"report: {Path(address).name} → {out / 'report.pdf'}", said[-3:]


def test_a_drawing_with_its_report_is_three_stages_counted_on_the_bus(folder):
    """A run's drawing on its bus: `measuring` (stats first, round 42), the store's jobs then the one drawing pass's
    counted on its draw row as they settle (round 41 W2: plot's pages and stats' drawings in one pass), and `reporting`, its figures counted as they are placed, then
    `typesetting` as latexmk runs (round 43 P4.4); one block a stage."""
    from runner import events, progress
    from runner.watch_reducer import State
    errand, configuration, plans, address = folder
    bus, heard = events.Bus(), []
    bus.subscribe(heard.append)
    assert staged(errand, configuration, plans, progress.Reporter(bus=bus, of=address)) == 0
    steps = [(e["stage"], e["name"], e["state"], e.get("extra", {}).get("phase")) for e in heard if e["k"] == "step"]
    # stats runs first (round 42, A3): the store's pass is measuring's draw row; the one drawing pass, plot's pages
    # and stats' drawings, is counted on the draw row of its own section, `drawing` (round 44 P0.4)
    assert ("measuring", "draw", "started", None) in steps and ("measuring", "", "ended", None) in steps
    assert ("drawing", "draw", "started", None) in steps and ("drawing", "", "ended", None) in steps
    for stage in ("measuring", "drawing"):                                  # each counted job by job
        assert len([e for e in heard if e["k"] == "step" and e["stage"] == stage and e["name"] == "draw"
                    and e["state"] == "counted"]) > 1
    reporting = [s for s in steps if s[0] == "reporting"]
    figures = [e for e in heard if e["k"] == "step" and e["name"] == "report" and e["state"] == "counted"
               and not e.get("extra")]
    assert ("report", "started") in [r[1:3] for r in reporting] and reporting[-1][1:3] == ("", "ended")   # its own
    # drawing first, if it draws for itself (its steps under `reporting` too)
    assert [s[3] for s in reporting if s[3]] == ["typesetting"] and len(figures) >= 1
    assert steps.index(("drawing", "", "ended", None)) < steps.index(reporting[0])  # the drawing, then reporting
    state, blocks = State(), []
    for event in heard:
        blocks += [item for item in state.apply(event) if item[0] == "block"]
    # stats first, then the drawing pass's own block; plot's listing has no row, so no block of its own
    assert [(b[1].prefix, b[2]) for b in blocks] == [("── measuring · ", "ok"), ("── drawing · ", "ok"),
                                                      ("── reporting · ", "ok")]
    assert any(line.startswith("   report: ") and "report.pdf" in line for line in blocks[2][4])
