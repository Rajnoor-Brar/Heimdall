"""heimdall report draws for itself (V211): what a run's folder has not drawn or measured, what it drew as
PNG alone, a section's plot keys and a set of a section's own, drawn by plot.draw and plot.measure from the folder's
plot document into the report's cache; the folder's results/ and records/ byte for byte as they were.

The points are test_plot_stage's: four (lepton × pdf), their products the two legacy mini YODAs, complete.
"""

from __future__ import annotations

import csv
import hashlib
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from runner import cli, paths, report, tools

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tests" / "runner"))
sys.path.insert(0, str(REPO / "tests" / "integration"))
from helpers import parse, raw  # noqa: E402
from test_plot_stage import BUILT, BY_PDF, LEGACY, completed  # noqa: E402

pytestmark = [pytest.mark.slow, pytest.mark.skipif(not BUILT, reason="heimdall build --framework"),
              pytest.mark.skipif(not shutil.which("pdflatex"), reason="pdflatex makes report.pdf")]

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
               plot={"backend": "root", "formats": ["png"], "ratio": True, "min_entries": 10, "range_pad": 1,
                     "data": {"file": str(LEGACY / "ydmrg" / "photo_eic_data.yoda"), "legend": "legacy",
                              "map": {"d01-x01-y01": "/REF/photo_eic/d01-x01-y01"}},
                     "sets": [BY_PDF], "style": {"page": {"dpi": 100}}})
    errand = parse(data, scratch)
    configuration = errand.configuration(None)
    plans = completed(errand, configuration)
    assert staged(errand, configuration, plans, lambda line: None, names=()) == 0
    here = plans[0].folders
    assert (here.results / "report.toml").is_file() and not here.plots.exists() and not here.statistics.exists()
    return errand, configuration, plans, tools.run_dir(errand, configuration).as_posix()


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
    plan = report.planned(address, [])
    (drawing,) = plan.drawings
    assert drawing.sets == {"totality": "not drawn there", "by_pdf": "not drawn there"}
    assert drawing.measured == {"totality": "not measured there"}
    said: list[str] = []
    report.build(plan, said.append)
    assert tree(here.results, here.record) == before, "the source was written"
    assert f"report: drawing {address}: pages of totality (not drawn there), by_pdf (not drawn there); " \
           "numbers of totality (not measured there)" in said
    root = report.drawings_root(plan)
    assert root == paths.cache_root() / errand.assignment / "reports" / Path(address).relative_to(errand.assignment) / ".drawn"
    drawn = root / report.slug(address) / "results"
    assert (drawn / "plots" / "totality" / "root" / "em" / "d01-x01-y01.pdf").is_file()       # pdf and png, for the report
    assert (drawn / "statistics" / "totality" / "statistics.csv").is_file() and (root / report.slug(address) / "drawn.key").is_file()
    out = paths.reports_root() / address
    assert plan.out == out and (out / "report.pdf").is_file()
    assert [s.title for s in plan.sections] == ["Leaderboard", "Pages: totality", "Pages: by_pdf"] and not plan.drawn()
    shown = sorted(p.relative_to(out / "figures").as_posix() for p in (out / "figures").rglob("*.pdf"))
    assert len(shown) == 34 + 4 and "02_Pages_totality/001_one_em_d01-x01-y01.pdf" in shown        # 34 pages, by_pdf's 4
    assert list((out / "stats" / "01_Leaderboard").glob("*.csv")) and not list((out / "stats").rglob("*.pdf"))   # typeset
    rows = list(csv.reader(open(out / "figures" / "02_Pages_totality" / "001_one_em_d01-x01-y01.csv", encoding="utf-8")))
    assert rows[0] == list(report.FIGURE_COLUMNS) and {r[0] for r in rows[1:]} >= {p.point.name for p in plans if p.point.name.startswith("em_")}
    words = text_of(out / "report.pdf")
    assert "Drawn for this report" in words and "Leaderboard" in words
    again: list[str] = []
    report.build(report.planned(address, []), again.append)
    assert not any(line.startswith("report: drawing") for line in again), again
    assert "0 file(s) copied" in again[0] and again[0].endswith("0 drawn") and "report.pdf unchanged" in again[1]
    assert tree(here.results, here.record) == before


def test_a_sections_plot_keys_and_a_set_of_its_own_are_drawn_for_the_report(folder, scratch):
    """Drawn as PNG alone, the folder's pages are drawn again for the report (as PDFs); a section's plot = {…}
    draws its pages and measures its numbers so (normalise = "area": every area one), its bar graphs from those
    numbers; a set the run never had is drawn from the section's own sets."""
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
plot = { normalise = "area" }

[[report.section]]
title = "Shape numbers"
stats = ["chi2_ndf:table"]
plot = { normalise = "area" }

[[report.section]]
title = "Shape bars"
bars = ["*d01-x01-y01"]
plot = { normalise = "area" }

[[report.section]]
title = "Mine"
set = "mine"
pages = ["*"]
plot = { sets = { mine = { pages = { lepton = "all" }, curves = { pdf = "all" }, objects = ["d02-*"] } } }
""", encoding="utf-8")
    plan = report.planned(str(recipe), [address])
    own, area, mine = plan.drawings
    assert own.sets == {"totality": "drawn there as PNG alone"} and not own.measured
    assert area.look == {"normalise": "area"} and set(area.sets) == set(area.measured) == {"totality"}
    assert set(mine.sets) == {"mine"}
    said: list[str] = []
    report.build(plan, said.append)
    assert tree(here.results, here.record) == before, "the source was written"
    root = report.drawings_root(plan)
    page = tomllib.loads((area.folder / "work" / "totality" / "em" / "d01-x01-y01.toml").read_text(encoding="utf-8"))
    assert page["page"]["normalise"] == "area"
    rows = list(csv.DictReader(open(area.results / "statistics" / "totality" / "statistics.csv", encoding="utf-8")))
    assert rows and all(abs(float(r["area"]) - 1) < 1e-6 for r in rows if r["area"] and r["is_reference"] != "True")
    assert sorted(p.name for p in root.iterdir()) == sorted(d.folder.name for d in plan.drawings)
    out = plan.out
    assert out == paths.reports_root() / address
    for section, count in (("01_As_drawn", 2), ("02_Shapes", 2), ("05_Mine", 2)):
        assert len(list((out / "figures" / section).glob("*.pdf"))) == count, section
    assert all("d02-x01-y01" in p.name for p in (out / "figures" / "05_Mine").glob("*.pdf"))
    assert list((out / "stats" / "03_Shape_numbers").glob("*.csv")) and list((out / "stats" / "04_Shape_bars").glob("*/*.csv"))
    assert not (here.plots / "mine").exists()
    words = text_of(out / "report.pdf")
    assert "as this report measures it" in words and 'normalise = "area"' in words


def test_make_report_ends_a_drawing_in_the_runs_report(folder):
    """`[plot] make_report = true`: a run's plot stage draws every page, then builds the Run's report in the same
    drawing, naming its PDF; narrowed by --points, it says so and builds none."""
    from runner import plotdoc
    errand, configuration, plans, address = folder
    out = paths.reports_root() / address
    shutil.rmtree(out, ignore_errors=True)
    target = plans[0].folders.results / plotdoc.FILE                # the document's [plot] is what a drawing reads
    doc = plotdoc.load(target)[0]
    plotdoc.write_chosen(target, {**doc.plot, "make_report": True}, doc.stats, ranking=doc.ranking)
    asked = errand
    said: list[str] = []
    assert staged(asked, configuration, plans, said.append, narrowed="--points") == 0
    assert "make_report: skipped, the drawing was narrowed (--points)" in said and not (out / "report.pdf").exists()
    said.clear()
    assert staged(asked, configuration, plans, said.append) == 0
    assert (out / "report.pdf").is_file()
    assert said[-1] == f"report: {Path(address).name} → {out / 'report.pdf'}", said[-3:]


def test_a_drawing_with_its_report_is_three_stages_counted_on_the_bus(folder):
    """A run's plot stage on its bus: `plotting`, its pages counted as Paint draws them, and `reporting`, its figures
    counted as they are placed, then pass 1 of 2 and pass 2 of 2 around pdflatex; one block a stage."""
    from runner import events, plotdoc, progress
    from runner.watch import State
    errand, configuration, plans, address = folder
    target = plans[0].folders.results / plotdoc.FILE
    doc = plotdoc.load(target)[0]
    plotdoc.write_chosen(target, {**doc.plot, "make_report": True}, doc.stats, ranking=doc.ranking)
    bus, heard = events.Bus(), []
    bus.subscribe(heard.append)
    assert staged(errand, configuration, plans, progress.Reporter(bus=bus, of=address)) == 0
    steps = [(e["stage"], e["name"], e["state"], e.get("extra", {}).get("phase")) for e in heard if e["k"] == "step"]
    assert ("plotting", "plot (root)", "started", None) in steps and ("plotting", "", "ended", None) in steps
    root = [e["done"] for e in heard if e["k"] == "step" and e["stage"] == "plotting" and e["name"] == "plot (root)"
            and e["state"] == "counted"]
    assert root and root == sorted(set(root)) and len(root) > 1             # page by page, once each
    reporting = [s for s in steps if s[0] == "reporting"]
    figures = [e for e in heard if e["k"] == "step" and e["name"] == "report" and e["state"] == "counted"
               and not e.get("extra")]
    assert ("report", "started") in [r[1:3] for r in reporting] and reporting[-1][1:3] == ("", "ended")   # its own
    # drawing first, if it draws for itself (its steps under `reporting` too)
    assert [s[3] for s in reporting if s[3]] == ["pass 1 of 2", "pass 2 of 2"] and len(figures) >= 1
    assert steps.index(("plotting", "", "ended", None)) < steps.index(reporting[0])   # plotting, then reporting
    state, blocks = State(), []
    for event in heard:
        blocks += [item for item in state.apply(event) if item[0] == "block"]
    assert [(b[1].prefix, b[2]) for b in blocks] == [("── plotting · ", "ok"), ("── measuring · ", "ok"), ("── reporting · ", "ok")]
    assert any(line.startswith("   report: ") and "report.pdf" in line for line in blocks[2][4])


def test_a_page_paint_read_but_failed_is_drawn_by_mpl_and_one_it_did_not_read_is_named_and_left_out(folder, monkeypatch):
    """G6: Paint fails on two of the totality's pages drawn for the report, having read one (its ranges written) and
    not the other. The first is drawn by mpl and marked so; the second is in no grid, and named with why; the report
    is built, and the front page, index.html and --list say both."""
    from runner import plot
    errand, configuration, plans, address = folder
    real = plot._paint

    def failing(paint, configs, mode=(), sets=None, counted=None, warned=None):
        out = real(paint, configs, mode, sets, counted, warned)
        for config in configs:
            page = tomllib.loads(Path(config).read_text(encoding="utf-8"))["page"]
            if (sets or {}).get(str(config)) == "totality" and page["name"] in ("totality/em/d01-x01-y01", "totality/ep/d01-x01-y01"):
                for suffix in (".pdf", ".png"):                     # what Paint drew of them, as if it had failed
                    Path(page["output"] + suffix).unlink(missing_ok=True)
                if page["name"].startswith("totality/ep/"):
                    Path(f"{config}.ranges.json").unlink()           # it never read this one
                out[str(config)] = (False, "a failure the test made")
        return out

    monkeypatch.setattr(plot, "_paint", failing)
    plan = report.planned(address, [])
    report.build(plan, lambda line: None)
    figures = {(f.set, f.page): f for s in plan.sections for g in s.grids for f in g.figures}
    rescued = figures[("totality", "em/d01-x01-y01")]
    assert rescued.fallback == "mpl" and "/mpl/" in rescued.file.as_posix() and rescued.file.is_file()
    assert ("totality", "ep/d01-x01-y01") not in figures and ("totality", "ep/d02-x01-y01") in figures
    assert plan.missing == [f"{address} · totality · ep/d01-x01-y01: not drawn (Paint did not read it; heimdall plot {address} draws it)"]
    words = " ".join(text_of(plan.out / "report.pdf").split())
    assert "em/d01-x01-y01: drawn by mpl: Paint failed on this page" in words.replace("/ ", "/")
    assert "ep/d01-x01-y01: not drawn (Paint did not read it" in words.replace("/ ", "/")
    page = (plan.out / "index.html").read_text(encoding="utf-8")
    assert f"{address} · totality · em/d01-x01-y01: drawn by mpl: Paint failed on this page" in page
    listed = report.listing(report.planned(address, []))
    assert f"      {address} · totality · em/d01-x01-y01: drawn by mpl: Paint failed on this page" in listed
    assert any(line.strip().startswith(f"{address} · totality · ep/d01-x01-y01: not drawn") for line in listed)
