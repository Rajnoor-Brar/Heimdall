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

from core.primitives import paths
from reports import report
from reports import report_fill
from reports import report_plan
from core.tools import tools_point

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plots"))      # test_plot_stage's (tests's helpers on the path)
from helpers import parse, raw  # noqa: E402
from test_plot_stage import BUILT, BY_PDF, LEGACY, completed  # noqa: E402

pytestmark = [pytest.mark.slow, pytest.mark.skipif(not BUILT, reason="heimdall utils build --framework"),
              pytest.mark.skipif(not (shutil.which("latexmk") and shutil.which("pdflatex")), reason="latexmk and pdflatex make report.pdf")]

def staged(errand, configuration, members, say, names=("plot", "stats", "report"), narrowed=None) -> int:
    """A Run's plot document written, then its stages of `names` run on it (the plot stage draws, the stats stage
    measures), as a run's plot and stats stages do."""
    from core.cli import late as stages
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
                     "sets": [BY_PDF], "draw": ["totality", "by_pdf"]})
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
    assert [s.title for s in plan.sections] == ["Results", "Pages: totality", "Pages: by_pdf"] and not plan.drawn()
    shown = sorted(p.relative_to(out / "figures").as_posix() for p in (out / "figures").rglob("*.pdf"))
    pages = [f for f in shown if "_Pages_" in f]
    assert len(pages) == 34 + 4 and "02_Pages_totality/001_one_em_d01-x01-y01.pdf" in shown        # 34 pages, by_pdf's 4
    views = [f for f in shown if "_Pages_" not in f]                       # the summary's views, for its sections
    assert views and all(f.startswith("01_Results/") for f in views)
    assert list((out / "stats" / "01_Results").glob("*.csv")) and not list((out / "stats").rglob("*.pdf"))   # typeset
    rows = list(csv.reader(open(out / "figures" / "02_Pages_totality" / "001_one_em_d01-x01-y01.csv", encoding="utf-8")))
    assert rows[0] == list(report_fill.FIGURE_COLUMNS) and {r[0] for r in rows[1:]} >= {p.point.name for p in plans if p.point.name.startswith("em_")}
    words = text_of(out / "report.pdf")
    assert "Drawn for this report" in words and "Results" in words and "Marginals" in words
    again: list[str] = []
    report.build(report_plan.planned(address, []), again.append)
    assert not any(line.startswith("report: drawing") for line in again), again
    assert "0 file(s) copied" in again[0] and again[0].endswith("0 drawn") and "report.pdf unchanged" in again[1]
    assert tree(here.results, here.record) == before


def test_the_reports_drawings_are_the_same_bytes_at_one_worker_and_at_six(folder, monkeypatch):
    """Round 41 P4.4: a report's drawings, its pages and its numbers' drawings in one pass, the same files and bytes
    drawn at one worker and at six (dates pinned by SOURCE_DATE_EPOCH: matplotlib's PDFs, pdfTeX's)."""
    from plots import plot_figures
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
    assert 'Its numbers as this report measures them: curves.normalise = "area"' in " ".join(words.split())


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


def test_the_report_stage_waits_for_every_point_of_the_run_whichever_launch_ran_it(folder, monkeypatch, capsys):
    """`heimdall stage report` of a `--points` launch (round 66 P1i): skipped, exit 0, naming what is not finished;
    built by the launch that finishes the last one, a `--points` one too. A point the library does not hold, left out
    of the Run by `library = "existing_only"`, is not waited for."""
    from core.cli import stage as stagemod
    from core.execution import worker
    from core.tools import record
    from core.tools.planning import Planned
    errand, configuration, plans, address = folder
    monkeypatch.setattr(worker, "planned_run", lambda run: Planned(errand, configuration, plans, plans[:1], None, None, []))
    out = paths.reports_root() / address
    markers = {p.point.name: record.complete_marker(p) for p in plans}
    names = list(markers)
    texts = {n: m.read_text(encoding="utf-8") for n, m in markers.items()}
    for n in names[1:3]:
        markers[n].unlink()
    assert stagemod.late_stage("report", address) == 0
    assert f"report: skipped, 2 of 4 points are not finished: {names[1]}, {names[2]}\n" in capsys.readouterr().out
    assert not (out / "report.pdf").exists()
    markers[names[1]].write_text(texts[names[1]], encoding="utf-8")
    plans[2].absent = "not in the library"
    assert stagemod.late_stage("report", address) == 0
    assert "skipped" not in capsys.readouterr().out and (out / "report.pdf").is_file()


def test_the_points_not_finished_are_named_the_first_few():
    from core.cli import late
    said = late.not_finished([f"p{n}" for n in range(9)], 12)
    assert said == "9 of 12 points are not finished: p0, p1, p2, p3, p4, p5 and 3 more"
    assert late.not_finished(["a"], 1) == "1 of 1 point is not finished: a"
