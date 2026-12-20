"""runner/report.py's build (V208; on the documents engine since round 57, V600): figures/ copied as drawn, stats/ the
numbers read, tex/ its TeX project naming only its own folder's files (its `figures` a link to figures/), report.pdf on
A4, index.html the tree as one page in the shell; a rebuild makes nothing again. Pages are PDFs (and PNGs) made by PIL in
a tmp_path results tree, with a statistics.csv beside them."""

from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from documents import tex as dtex
from reports import report
from reports import report_fill
from reports import report_plan
from plots import statstable
from core.primitives.errors import HeimdallError
from stats import table

TOOLS = all(shutil.which(t) for t in ("latexmk", "pdflatex", "pdftoppm", "pdfinfo", "pdftotext"))
pytestmark = pytest.mark.skipif(not TOOLS, reason="latexmk, pdflatex and poppler make and read the report")

DOCUMENT = """[source]
format = 2
config = "P/study"
configuration = "{label}"
errand = "validation"
assignment = "P"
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
draw = ["totality"]

[members.A]
index = 0
choice = {{ pdf = 0 }}
values = {{ pdf = 0 }}
yoda = "points/A/run.yoda"
identity = "one"
complete = true
events = 1000000

[members.B]
index = 1
choice = {{ pdf = 1 }}
values = {{ pdf = 1 }}
yoda = "points/B/run.yoda"
identity = "two"
complete = true
events = 1000000
"""

CELLS, OBJECTS = ("18x275", "27x920"), ("d01-x01-y01", "d02-x01-y01")


def page(path: Path, colour: str, png: bool) -> None:
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (320, 240), colour).save(path, "PDF", resolution=72)
    if png:
        Image.new("RGB", (320, 240), colour).save(path.with_suffix(".png"))


drawn = page                                    # where a test names a local `page`


def source(results: Path, name: str, png: bool) -> Path:
    """A configuration's result folder: its document, its points, its totality pages (and their index) and numbers."""
    where = results / "P" / "validation" / name
    (where / "points").mkdir(parents=True)
    (where / "plot.toml").write_text(DOCUMENT.format(label=name.split("_", 1)[1]), encoding="utf-8")
    for point in ("A", "B"):
        (where / "points" / point).mkdir()
        (where / "points" / point / "run.yoda").write_text("# a YODA\n", encoding="utf-8")
    rows = []
    for n, (cell, obj) in enumerate((c, o) for c in CELLS for o in OBJECTS):
        page(where / "plots" / "totality" / cell / f"{obj}.pdf", ("lightblue", "khaki", "salmon", "plum")[n], png)
        for k, (curve, point) in enumerate((("PDF A", "A"), ("PDF B", "B"))):
            off = 0.1 * (k + 1) * (n + 1)
            rows.append({"page": f"{cell}/{obj}", "stratum": cell, "object": f"/ZEUS/{obj}", "curve": curve, "point": point,
                         "reference": "ZEUS", "is_reference": False, "bins": 10, "area": 1.0 + off, "area_err": 0.1,
                         "ref_area": 1.0, "cmp_area": 1.0 + off, "abs_area": off, "yield_weighted_abs_dev": off, "yield_ratio": 1.0 + off,
                         "mean_bin_ratio": 1.0 + off, "mean_abs_ratio_dev": off, "chi2": 9.0 * (1 + off), "ndf": 9, "chi2_ndf": 1.0 + off})
    (where / "plots" / "totality" / "index.html").write_text("<html></html>\n", encoding="utf-8")   # as a drawing writes it
    numbers = where / "statistics" / "numbers" / "statistics.csv"
    numbers.parent.mkdir(parents=True)
    with open(numbers, "w", encoding="utf-8", newline="") as handle:
        out = csv.DictWriter(handle, fieldnames=statstable.STATISTIC_COLUMNS)
        out.writeheader()
        out.writerows(rows)
    side = table.sidecar_of(["chi2_ndf"], {"metrics": ["chi2_ndf"]})       # its rows are made to be ranked by their χ²/ndf
    side["columns"] = list(statstable.STATISTIC_COLUMNS)
    (numbers.parent / "statistics.json").write_text(json.dumps(side), encoding="utf-8")
    return where


@pytest.fixture
def trees(tmp_path, monkeypatch):
    for var in ("HEIMDALL_RESULTS", "HEIMDALL_RECORDS", "HEIMDALL_CONFIGS", "HEIMDALL_REPORTS", "HEIMDALL_CACHE"):
        monkeypatch.setenv(var, str(tmp_path / var.removeprefix("HEIMDALL_").lower()))
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mpl"))
    source(tmp_path / "results", "01_pdf", png=True)
    source(tmp_path / "results", "02_more", png=False)                  # its PNGs rendered from its PDFs
    return tmp_path


def recipe(trees, name: str, text: str) -> Path:
    path = trees / "configs" / "P" / f"{name}.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def built(name: str, rest: list[str]) -> tuple[report_plan.Plan, list[str]]:
    said: list[str] = []
    plan = report_plan.planned(name, rest)
    report.build(plan, said.append)
    return plan, said


def project(out: Path) -> str:
    """The report's TeX project as one text: main.tex, its sections, tables and back, heimdall.sty first."""
    folder = out / "tex"
    files = [folder / "heimdall.sty", folder / "main.tex", *sorted((folder / "sections").glob("*.tex")),
             *sorted((folder / "tables").glob("*.tex")), folder / "back.tex"]
    return "\n".join(f.read_text(encoding="utf-8") for f in files if f.is_file())


def named(out: Path) -> list[str]:
    return re.findall(r"\\includegraphics\[[^\]]*\]\{([^}]*)\}", project(out))


def pdf_text(pdf: Path) -> str:
    return subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True, encoding="utf-8").stdout


def test_the_default_report_is_a4_and_holds_everything_it_shows(trees, tmp_path):
    """The default report (round 57, D22): results first (each measured set's summary sections, its views copied), then
    each drawn set's pages; A4; its project names only files of its own folder, and compiles where it is copied."""
    numbers = trees / "results" / "P" / "validation" / "01_pdf" / "statistics" / "numbers"
    drawn(numbers.parent / "views" / "leaderboard" / "leaderboard.pdf", "teal", png=True)      # the set's views
    plan, said = built("P/validation", [])
    out = trees / "reports" / "P" / "validation"
    assert plan.out == out and (out / "report.pdf").is_file() and (out / "index.html").is_file()
    assert [s.part for s in plan.sections] == ["results", "pages"] and plan.sections[0].parts[0].include
    sizes = re.findall(r"size:\s+([\d.]+) x ([\d.]+)", subprocess.run(["pdfinfo", "-l", "99", str(out / "report.pdf")],
                                                                     capture_output=True, text=True, encoding="utf-8").stdout)
    assert sizes and all((round(float(w)), round(float(h))) == (595, 842) for w, h in sizes)
    files = named(out)
    assert len(files) >= 8 and all(not Path(f).is_absolute() and ".." not in f and (out / "tex" / f).is_file() for f in files)
    assert (out / "tex" / "figures").is_symlink()
    assert (out / "figures" / "02_Pages_totality" / "005_02_more_18x275_d01-x01-y01.png").is_file()    # rendered
    assert [p.name for p in (out / "figures" / "01_Results").glob("*.pdf")] == ["01_01_pdf_leaderboard_001.pdf"]
    assert (out / "stats" / "01_Results" / "01_01_pdf__all.csv").read_bytes() == (numbers / "statistics.csv").read_bytes()
    assert "8 figure(s)" in said[0] and not (out / "report.tex").exists()
    text = " ".join(pdf_text(out / "report.pdf").split())
    assert text.index("Who is best") < text.index("Pages: totality") < text.index("How the numbers are made")   # results first
    assert "P/validation/02_more" in text and "Sources" in text
    elsewhere = tmp_path / "lifted"
    shutil.copytree(out, elsewhere, symlinks=True)
    subprocess.run(["latexmk", "-interaction=batchmode", "-halt-on-error"], cwd=elsewhere / "tex",
                   check=True, capture_output=True)
    page = (out / "index.html").read_text(encoding="utf-8")
    assert "figures/02_Pages_totality/001_01_pdf_18x275_d01-x01-y01.png" in page and "P/validation/02_more" in page
    assert 'id="s01p1-overview"' in page and 'id="s01p2-overview"' in page and 'href="report.pdf#page=' in page
    method = (out / "tex" / "sections").glob("*_report-method.tex")
    body = next(method).read_text(encoding="utf-8")
    assert "Where each choice comes from" in body and r"\textbf{Loss of a point" in body
    assert r"\[ L = \sqrt" in body or r"\sqrt" in project(out)


def test_a_rebuild_makes_nothing_and_a_changed_page_is_copied_again(trees):
    built("P/validation/01_pdf", [])
    _, said = built("P/validation/01_pdf", [])
    assert "0 file(s) copied" in said[0] and said[0].endswith("0 drawn") and "report.pdf unchanged" in said[1]
    page(trees / "results" / "P" / "validation" / "01_pdf" / "plots" / "totality" / "18x275" / "d01-x01-y01.pdf",
         "black", png=True)
    _, said = built("P/validation/01_pdf", [])
    assert "2 file(s) copied" in said[0] and said[0].endswith("0 drawn") and "page(s)" in said[1] and "unchanged" not in said[1]


def test_a_statistics_part_holds_the_sections_chosen(trees):
    """A stats section's keys as the summary's tables (report_fill.items_of: a metric's parts each with its "Made by");
    its numbers beside the report; a bars section the set's strata view."""
    csv_path = trees / "results" / "P" / "validation" / "01_pdf" / "statistics" / "numbers" / "statistics.csv"
    rows = statstable.read(csv_path)
    keys = ["leaderboard", "chi2_ndf:ranking", "tilt:ranking"]
    tables = statstable.summary().engine.summary_inputs(rows, "here", report_fill._ranked(csv_path, rows),
                                                        report_fill.detail_of(keys)).tables
    assert [i.key for i in report_fill.items_of(tables, "chi2_ndf:ranking")] == ["chi2_ndf-ranking", "chi2_ndf-ranking-made"]
    assert report_fill.items_of(tables, "tilt:ranking") == [] and report_fill.items_of(tables, "leaderboard")
    assert report_fill.detail_of(["leaderboard", "chi2_ndf:table", "category:trend", "log_ratio_roughness:crossed"]) == \
        ["chi2_ndf", "log_ratio_roughness"]
    strata = csv_path.parent.parent / "views" / "strata"
    for observable in ("d01-x01-y01", "d02-x01-y01"):
        drawn(strata / "ZEUS" / f"{observable}.pdf", "grey", png=True)
    recipe(trees, "numbers", '[report]\nfrom = ["P/validation/01_pdf"]\n\n[[report.section]]\ntitle = "Leaderboard"\n'
                             'stats = ["chi2_ndf:ranking", "tilt:ranking"]\n\n[[report.section]]\ntitle = "Bars"\nbars = ["*d01*"]\n')
    _, said = built("P/numbers.toml", [])
    assert any("has no tilt:ranking" in line for line in said)
    out = trees / "reports" / "P" / "validation" / "01_pdf"                     # where results/ has its source
    standings = out / "stats" / "01_Leaderboard"
    assert sorted(p.name for p in standings.iterdir()) == ["01_01_pdf__all.csv"]
    assert (standings / "01_01_pdf__all.csv").read_bytes() == csv_path.read_bytes()
    assert [p.name for p in (out / "figures" / "02_Bars").glob("*.pdf")] == ["001_ZEUS_d01-x01-y01.pdf"]   # bars: the strata view
    text = pdf_text(out / "report.pdf")
    assert "Head to head" not in text and "PDF B" in text and "Notes" in text.title()
    tex = project(out)
    assert r"\begin{hdTable}" in tex and r"\begin{hdNotes}" in tex and r"\hdSection{2.1}{Leaderboard}{s01}" in tex
    assert not (out / "stats" / "02_Bars").exists()                              # no table a page (round 50 P2.2)


def test_a_bars_section_shows_its_sets_strata_view_and_a_view_it_lacks_is_refused(trees):
    """Round 50 P2.2 (V593): a bars section shows the strata view of its stat set, the observables its globs name; a set
    without it, and a stats key naming a view the set did not draw, are refused naming the set's views."""
    numbers = trees / "results" / "P" / "validation" / "01_pdf" / "statistics" / "numbers"
    recipe(trees, "observed", '[report]\nfrom = ["P/validation/01_pdf"]\n\n[[report.section]]\ntitle = "Bars"\nbars = ["*d01*"]\n')
    with pytest.raises(HeimdallError, match="all has no view 'strata' drawn") as refused:
        report_plan.planned("P/observed.toml", [])
    assert "heimdall u-res stats draws them" in refused.value.hint
    for observable in ("d01-x01-y01", "d02-x01-y01"):
        page(numbers.parent / "views" / "strata" / "ZEUS" / f"{observable}.pdf", "grey", png=True)
    plan, _ = built("P/observed.toml", [])
    (bars,) = plan.sections
    assert [(g.caption, [f.page for f in g.figures]) for g in bars.grids] == [
        ("P/validation/01_pdf · all · strata", ["ZEUS/d01-x01-y01"])] and not bars.parts
    assert (trees / "reports" / "P" / "validation" / "01_pdf" / "figures" / "01_Bars" / "001_ZEUS_d01-x01-y01.pdf").is_file()
    recipe(trees, "duet", '[report]\nfrom = ["P/validation/01_pdf"]\n\n[[report.section]]\ntitle = "D"\nstats = ["duet"]\n')
    with pytest.raises(HeimdallError, match="all has no view 'duet' drawn") as refused:
        report_plan.planned("P/duet.toml", [])
    assert "its views: strata" in refused.value.hint
    recipe(trees, "maybe", '[report]\nfrom = ["P/validation/01_pdf"]\n\n[[report.section]]\ntitle = "D"\n'
                           'stats = ["duet", "leaderboard"]\noptional = true\n')
    (shown,) = report_plan.planned("P/maybe.toml", []).sections                  # optional: passed over, its table kept
    assert not shown.grids and [p.keys for p in shown.parts] == [["leaderboard"]]


def test_what_no_section_holds_is_removed_and_own_files_are_copied(trees):
    (trees / "configs" / "P" / "extras").mkdir(parents=True)
    page(trees / "configs" / "P" / "extras" / "sketch.pdf", "grey", png=False)
    path = recipe(trees, "mine", '[report]\nfrom = ["P/validation/01_pdf"]\n\n[[report.section]]\ntitle = "Spectra"\npages = ["d01-*"]\n\n'
                                 '[[report.section]]\ntitle = "Mine"\nfiles = ["extras/*.pdf"]\n')
    built("P/mine.toml", [])
    out = trees / "reports" / "P" / "validation" / "01_pdf"
    assert (out / "figures" / "02_Mine" / "001_sketch.pdf").is_file() and (out / "figures" / "02_Mine" / "001_sketch.png").is_file()
    path.write_text(path.read_text(encoding="utf-8").replace('pages = ["d01-*"]', 'pages = ["d02-*"]'), encoding="utf-8")
    built("P/mine.toml", [])
    assert sorted(p.name for p in (out / "figures" / "01_Spectra").glob("*.pdf")) == \
        ["001_01_pdf_18x275_d02-x01-y01.pdf", "002_01_pdf_27x920_d02-x01-y01.pdf"]


def test_a_compare_figures_pages_are_copied_from_its_run(trees):
    run = trees / "results" / "P" / "validation"
    page(run / "compare" / "both" / "18x275" / "d01-x01-y01.pdf", "teal", png=True)
    page(run / "compare" / "both" / "sheets" / "all.pdf", "teal", png=False)
    recipe(trees, "across", '[report]\nfrom = ["P/validation/01_pdf"]\n\n[[report.section]]\ntitle = "Both"\ncompare = ["both"]\n')
    plan, _ = built("P/across.toml", [])
    assert [g.caption for g in plan.sections[0].grids] == ["P/validation · compare both"]
    assert sorted(p.name for p in (plan.out / "figures" / "01_Both").iterdir()) == \
        ["001_18x275_d01-x01-y01.pdf", "001_18x275_d01-x01-y01.png"]


def test_a_report_is_never_built_into_results(trees):
    plan = report_plan.planned("P/validation/01_pdf", [], trees / "results" / "P" / "here")
    with pytest.raises(HeimdallError, match="never built into results"):
        report.build(plan, print)


def test_a_folder_is_built_from_its_report_toml_and_a_runs_report_beside_it(trees):
    where = trees / "results" / "P" / "validation" / "01_pdf"
    (where / "report.toml").write_text('[report]\ntitle = "Only d02"\n\n[[report.section]]\ntitle = "Spectra"\n'
                                       'pages = ["d02-*"]\n', encoding="utf-8")
    plan, _ = built("P/validation/01_pdf", [])
    out = trees / "reports" / "P" / "validation" / "01_pdf"
    assert plan.title == "Only d02" and (out / "report.pdf").is_file()
    assert sorted(p.name for p in (out / "figures" / "01_Spectra").glob("*.pdf")) == \
        ["001_01_pdf_18x275_d02-x01-y01.pdf", "002_01_pdf_27x920_d02-x01-y01.pdf"]
    mine = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    built("P/validation", [])                                       # the run's, in the folder above: nested, apart
    assert (out.parent / "report.pdf").is_file() and (out.parent / "figures" / "02_Pages_totality").is_dir()
    assert {p: p.read_bytes() for p in out.rglob("*") if p.is_file()} == mine


def test_a_tools_section_holds_its_cards_and_tables_and_compiles(trees, tmp_path):
    record = trees / "records" / "P" / "validation" / "01_pdf"
    for k, (point, identity) in enumerate((("A", "one"), ("B", "two"))):
        (record / "points" / point).mkdir(parents=True)
        (record / "points" / point / ".complete").write_text(identity + "\n", encoding="utf-8")
        cards = record / "points" / point / "cards"      # a point's working folder (G14 a)
        cards.mkdir(parents=True)
        (cards / "pythia.cmnd").write_text(f"! from base.cmnd, 100% ± 1 → €\nBeams:eCM = 318.\nPDF:pSet = LHAPDF6:PDF_{point}\n"
                                           f"Random:seed = {k + 7}\nTune:pp = 14 ! a comment of {'x' * 160} ≤ ☃\n",
                                           encoding="utf-8")
        (cards / "sherpa.yaml").write_text(f"PROCESSES:\n- 93 93 -> 93 93:\n    Order: {{QCD: {2 + k}}}\nEVENTS: 100\n",
                                           encoding="utf-8")
        (record / "points" / point / "context.toml").write_text(
            '[tools.pythia]\ntool = "pythia"\ncard = "/x/pythia.cmnd"\n\n[tools.sherpa]\ntool = "sherpa"\ncard = "/x/sherpa.yaml"\n\n'
            '[tools.rivet]\ntool = "rivet"\nanalyses = ["ZEUS_2012_I1116258"]\n', encoding="utf-8")
    recipe(trees, "given", '[report]\nfrom = ["P/validation/01_pdf"]\n\n[[report.section]]\ntitle = "What they were given"\n'
                           'tools = ["*"]\n')
    _, said = built("P/given.toml", [])
    out = trees / "reports" / "P" / "validation" / "01_pdf"
    folder = out / "tools" / "01_What_they_were_given" / "01_01_pdf"
    assert sorted(p.name for p in folder.iterdir()) == ["pythia.baseline.cmnd", "pythia.varied.csv", "sherpa.baseline.yaml",
                                                        "sherpa.varied.csv"]
    assert (folder / "pythia.baseline.cmnd").read_text(encoding="utf-8").startswith("! from base.cmnd, 100% ± 1 → €\nBeams:eCM")
    assert (folder / "pythia.varied.csv").read_text(encoding="utf-8").splitlines() == [
        "point,label,PDF:pSet,Random:seed", "A,PDF A,LHAPDF6:PDF_A,7", "B,PDF B,LHAPDF6:PDF_B,8"]
    assert "3 tool configuration(s)" in said[0] and (out / "report.pdf").is_file()
    tex = project(out)
    assert r"\begin{Verbatim}[commandchars=\\\{\}]" in tex and r"\hdK{Beams:eCM} \hdP{=} \hdN{318.}" in tex     # highlighted
    assert r"\hdK{Order}\hdP{:} \hdLB{}QCD: 3\hdRB{}" in tex and r"\begin{hdTable}" in tex
    text = pdf_text(out / "report.pdf")
    assert "LHAPDF6:PDF_A" in text and "ZEUS_2012_I1116258" in text and "Order: {QCD: 3}" in text
    page = (out / "index.html").read_text(encoding="utf-8")
    assert '<figure class="item card"' in page and "<code>LHAPDF6:PDF_B</code>" in page and "tools/01_What_they_were_given" in page
    assert '<span class="k">Beams:eCM</span>' in page
    lifted = tmp_path / "lifted"
    shutil.copytree(out, lifted, symlinks=True)
    subprocess.run(["latexmk", "-interaction=batchmode", "-halt-on-error"], cwd=lifted / "tex", check=True,
                   capture_output=True)
    _, said = built("P/given.toml", [])
    assert "0 file(s) copied or written" in said[0] and "report.pdf unchanged" in said[1]


def test_a_recipes_look_is_its_layout_and_a_set_has_its_sub_header(trees):
    """[report.layout] in its heimdall.sty (the fonts, the body's size, the accent, no contents) and a grid's
    columns; a set's sub-header over its first grid, each grid captioned by its batch."""
    recipe(trees, "look", '[report]\nfrom = ["P/validation/01_pdf"]\n\n[report.layout]\nfont = "serif"\nsize = 10.5\n'
                          'accent = "#d62728"\nfigure_columns = 3\ncontents_depth = 0\n\n[[report.section]]\ntitle = "Spectra"\npages = ["*"]\n')
    built("P/look.toml", [])
    out = trees / "reports" / "P" / "validation" / "01_pdf"
    sty, body = (out / "tex" / "heimdall.sty").read_text(encoding="utf-8"), project(out)
    assert r"\definecolor{hdaccent}{HTML}{D62728}" in sty and "termes" in sty
    assert r"\@setfontsize\normalsize{10.5}{" in sty and r"\hdContents" not in (out / "tex" / "main.tex").read_text(encoding="utf-8")
    assert body.count(r"\hdItem{totality · P/\allowbreak{}validation/\allowbreak{}01\_\allowbreak{}pdf}") == 1
    assert r"\item \textbf{Curves}: pdf: PDF A, PDF B" in body and r"\hdSub{18x275}" in body and r"\hdSub{27x920}" in body
    assert r"\dimexpr(\linewidth-2\columnsep)/3\relax" in body                    # 3 columns
    page = (out / "index.html").read_text(encoding="utf-8")
    assert "totality · P/validation/01_pdf" in page and "<dt>Curves</dt><dd>pdf: PDF A, PDF B</dd>" in page
    assert "--columns:3" in page


@pytest.mark.parametrize("level", ["compact", "dense", "normal", "roomy", "spacious"])
def test_each_density_builds_the_report_with_its_lengths(trees, level):
    """[report.layout] density: the body, a table's text and the display gaps of documents.toml's level in its
    heimdall.sty, and its figure columns; the report built."""
    recipe(trees, "dense", f'[report]\nfrom = ["P/validation/01_pdf"]\n\n[report.layout]\ndensity = "{level}"\n'
                           '\n[[report.section]]\ntitle = "Spectra"\npages = ["*"]\n')
    plan, _ = built("P/dense.toml", [])
    out = trees / "reports" / "P" / "validation" / "01_pdf"
    sty = (out / "tex" / "heimdall.sty").read_text(encoding="utf-8")
    lengths = dtex.density_of(level)
    line = f"{round(lengths['body'] * lengths['stretch'], 1):g}"
    assert rf"\@setfontsize\normalsize{{{lengths['body']:g}}}{{{line}}}" in sty
    assert rf"\abovedisplayskip {lengths['display']:g}pt" in sty
    assert plan.look.columns == lengths["columns"] and (out / "report.pdf").is_file()


def test_a_reports_size_and_columns_win_over_its_density(trees):
    recipe(trees, "dense", '[report]\nfrom = ["P/validation/01_pdf"]\n\n[report.layout]\ndensity = "compact"\nsize = 10\n'
                           'figure_columns = 1\n'
                           '\n[[report.section]]\ntitle = "Spectra"\npages = ["*"]\n')
    plan, _ = built("P/dense.toml", [])
    sty = (trees / "reports" / "P" / "validation" / "01_pdf" / "tex" / "heimdall.sty").read_text(encoding="utf-8")
    assert r"\@setfontsize\normalsize{10}{12.5}" in sty                                       # compact's stretch
    spacious = dtex.density_of("spacious")
    assert plan.look.columns == 1 and report_plan.look_of({"layout": {"density": "spacious"}}) == report_plan.Look(
        columns=spacious["columns"], layout={"density": "spacious"})
    assert report_plan.look_of({}) == report_plan.Look()                                     # normal: as the report was


SCATTER ="""BEGIN YODA_SCATTER2D_V2 /ZEUS/{obj}
Path: /ZEUS/{obj}
Type: Scatter2D
---
# xval	 xerr-	 xerr+	 yval	 yerr-	 yerr+
1.5	0.5	0.5	{a}	1	1
2.5	0.5	0.5	{b}	2	3
END YODA_SCATTER2D_V2
"""


def test_a_figure_has_its_curves_bins_beside_it(trees):
    """a figure whose page document is at hand has a CSV beside it, each curve's bins as its point's YODA
    holds them; made again only when the page document or a YODA changed."""
    pytest.importorskip("yoda")
    where = trees / "results" / "P" / "validation" / "01_pdf"
    for point, (a, b) in (("A", (10, 20)), ("B", (11, 22))):
        (where / "points" / point / "run.yoda").write_text(SCATTER.format(obj="d01-x01-y01", a=a, b=b), encoding="utf-8")
    document = trees / "cache" / "P" / "plots" / "validation" / "01_pdf" / "totality" / "18x275" / "d01-x01-y01.toml"
    document.parent.mkdir(parents=True)
    document.write_text('[page]\nname = "totality/18x275/d01-x01-y01"\n\n'
                        '[[curve]]\nyoda = "A.yoda"\npath = "/ZEUS/d01-x01-y01"\npoint = "A"\nlabel = "PDF A"\n\n'   # round 24's
                        '[[curve]]\nyoda = "B.yoda"\npath = "/ZEUS/d01-x01-y01"\npoint = "B"\nlabel = "PDF B"\n', encoding="utf-8")
    _, said = built("P/validation/01_pdf", [])
    out = trees / "reports" / "P" / "validation" / "01_pdf" / "figures" / "02_Pages_totality"
    rows = list(csv.reader(open(out / "001_01_pdf_18x275_d01-x01-y01.csv", encoding="utf-8")))
    assert rows == [list(report_fill.FIGURE_COLUMNS), ["A", "PDF A", "1", "2", "10", "1", "1"], ["A", "PDF A", "2", "3", "20", "2", "3"],
                    ["B", "PDF B", "1", "2", "11", "1", "1"], ["B", "PDF B", "2", "3", "22", "2", "3"]]
    assert said[0].startswith("report: 4 figure(s) (1 with their data, a CSV each), ")
    assert not (out / "002_01_pdf_18x275_d02-x01-y01.csv").exists()               # no page document: no data
    _, said = built("P/validation/01_pdf", [])
    assert said[0].endswith("0 drawn")


# ── a report drawing's key (round 42 P0.3) ──────────────────────────────────────────────────────────

@pytest.fixture
def keyed(tmp_path, monkeypatch):
    """`report._drawing_key` of one drawing, under a house (HIMINBJORG) of its own and a copy of stats' style the
    test may change: a function of (house style.toml's text or None, a change to the stats style's text)."""
    from types import SimpleNamespace

    from plots import look
    from core.primitives.paths import heimdall_root
    folder = tmp_path / "source"
    folder.mkdir()
    (folder / "plot.toml").write_text("[plot]\n", encoding="utf-8")
    drawing = SimpleNamespace(source=SimpleNamespace(folder=folder), sets=("all",), measured=())
    doc = SimpleNamespace(stats={})
    original = (heimdall_root() / look.OWNERS["stats"][0]).read_text(encoding="utf-8")

    def key(house: str | None = None, stats_style=lambda text: text, case: str = "") -> str:
        machine = tmp_path / f"machine{case}"
        machine.mkdir()
        if house is not None:
            (machine / "style.toml").write_text(house, encoding="utf-8")
        monkeypatch.setenv("HIMINBJORG", str(machine))
        copy = tmp_path / f"stats_style{case}.toml"
        copy.write_text(stats_style(original), encoding="utf-8")
        monkeypatch.setitem(look.OWNERS, "stats", (str(copy), look.OWNERS["stats"][1]))
        return report._drawing_key(drawing, doc, {"sets": {}}, [], report._drawing_code())
    return key


def test_a_drawings_key_moves_with_stats_look_and_the_house_style(keyed):
    """A changed `[page] dpis` in stats' style, a house [stats] colours.ink and a house plot key each move a drawing's
    key; nothing changed keeps it."""
    base = keyed(case="0")
    assert keyed(case="1") == base
    assert keyed(stats_style=lambda text: text.replace("dpis  = [100, 150]", "dpis  = [100, 300]"), case="2") != base
    assert keyed(house='[stats.colours]\nink = "#ff0000"\n', case="3") != base
    assert keyed(house='[legend]\nposition = "top-left"\n', case="4") != base


def test_a_drawings_code_holds_stats_the_pool_and_the_looks_schema():
    from core.primitives.paths import heimdall_root
    framework = heimdall_root() / "framework3"
    shas = set(report._drawing_code())
    for path in (framework / "stats" / "ranking.py", framework / "stats" / "style.toml", framework / "painter" / "draw" / "pool.py",
                 framework / "schemas" / "look.toml"):
        assert report_fill._sha(path) in shas, path
