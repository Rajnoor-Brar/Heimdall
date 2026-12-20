"""A document as a TeX project (round 43 P4, R43 § TeX and latexmk, D11, D18, D19, V598): the moved items give the TeX
they gave (tests/golden/documents/); the fixture's project compiles by latexmk under pdflatex (lualatex where its
luaotfload is here) and its bookmarks follow the tree; the manifest writes only its own files, keeps a note through a
rebuild and removes a dropped section's file; the .aux gives each section's page; the same input, the same PDF bytes."""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import documents_fixture as fx
import pytest

from documents import model, project
from documents import tex as t
from documents import typeset
from support import REPO

GOLDEN = json.loads((REPO / "tests" / "golden" / "documents" / "tex_items.json").read_text(encoding="utf-8"))
TEXT_W = 595.28 - 2 * 18 * 72 / 25.4          # A4, 18 mm each side: the report's and today's summary's


def engine_here(engine: str):
    lacking = typeset.missing(engine)
    return pytest.mark.skipif(bool(lacking), reason=f"{engine} needs {', '.join(lacking)}")


def built(folder, engine="pdflatex", document=None, notes=None):
    """The fixture's project in folder/summary, its figures under folder/views; (document shown, filled, manifest)."""
    document, filled = fx.filled(folder, document)
    shown = model.shown(document, filled)
    files = t.project(shown, filled, fx.scale(), engine, views=folder / "views")
    listed = project.write(folder / "summary", files, notes=notes, views=folder / "views")
    return shown, filled, listed


# ── the items ──────────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_moved_items_give_the_tex_they_gave():
    table, ranking = fx.leaderboard()
    line = model.Text("method-cost", "Cost", [("1", "Each metric's value: y_ref & Δx", "", True, (r"c = \min(1, z)", "c"))])
    numbers, scale = {"legend": 1}, fx.scale()
    assert t.table(table, numbers, scale, t.tex, TEXT_W) == GOLDEN["table"]
    assert t.ranking(ranking, numbers, scale, t.tex, TEXT_W) == GOLDEN["ranking"]
    assert t.text(line, numbers, t.tex) == GOLDEN["text"]


def test_a_made_by_is_one_block_no_line_of_it_left_alone_on_a_page():
    made = model.Text("x-made", "Made by", [("", "One sentence.", "", False), ("", "Another.", "", False)], aside=True)
    body = t.text(made, {}, t.tex)[2:]
    assert body == ["{\\interlinepenalty=10000", "One sentence.\\par\\nopagebreak", "Another.\\par}"]


def test_the_sheets_read_the_moved_escaper():
    from painter.figures import layout
    assert layout.tex is t.tex
    assert t.tex("a_b $x^2$ --json 50%") == r"a\_b $x^2$ -{}-json 50\%"
    assert t.text_width({"paper": "a4", "orientation": "portrait", "margins": [18, 18, 22, 20]}) == TEXT_W


def test_a_colour_needs_no_matplotlib():
    assert [t._hex(c) for c in ("white", "#2a78d6", (1.0, 0.5, 0.0))] == ["FFFFFF", "2A78D6", "FF8000"]
    with pytest.raises(ValueError, match="no colour 'tomato'"):
        t._hex("tomato")
    assert "matplotlib" not in (REPO / "framework3" / "documents" / "tex.py").read_text(encoding="utf-8")


# ── the project ────────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_project_is_its_named_files_each_section_input_in_the_trees_order(tmp_path):
    shown, _, listed = built(tmp_path)
    ids = [s.id for _, s in shown.sections()]
    sections = [f for f in listed if f.startswith("sections/")]
    assert sections == [f"sections/{k:02d}_{i}.tex" for k, i in enumerate(ids, 1)]
    assert {"main.tex", "heimdall.sty", "latexmkrc", "back.tex", "figures", "tables/overview-4.tex"} <= set(listed)
    main = (tmp_path / "summary" / "main.tex").read_text(encoding="utf-8")
    assert re.findall(r"\\input\{sections/\d+_([\w-]+)\.tex\}", main) == ids
    assert r"\IfFileExists{notes/strata.tex}{\input{notes/strata.tex}}{}" in main
    assert (tmp_path / "summary" / "figures").resolve() == (tmp_path / "views").resolve()
    overview = (tmp_path / "summary" / "sections" / "01_overview.tex").read_text(encoding="utf-8")
    assert r"\hdSection{1.1}{Who is best}{overview}" in overview and r"\input{tables/overview-4.tex}" in overview
    assert "figures/leaderboard/leaderboard.pdf" in overview


def test_each_engine_has_its_part_of_heimdall_sty(tmp_path):
    document, filled = fx.filled(tmp_path)
    shown = model.shown(document, filled)
    lua = t.project(shown, filled, fx.scale(), "lualatex")
    pdf = t.project(shown, filled, fx.scale(), "pdflatex")
    assert r"\RequirePackage{fontspec}" in lua["heimdall.sty"] and "DeclareUnicodeCharacter" not in lua["heimdall.sty"]
    assert r"\RequirePackage[utf8]{inputenc}" in pdf["heimdall.sty"] and "fontspec" not in pdf["heimdall.sty"]
    assert r"\DeclareUnicodeCharacter{2193}{\ensuremath{\downarrow}}" in pdf["heimdall.sty"]      # the legend's ↓
    assert "$pdf_mode = 4;" in lua["latexmkrc"] and "$pdf_mode = 1;" in pdf["latexmkrc"]
    assert shown.layout["engine"] == "lualatex"
    with pytest.raises(ValueError, match="no TeX engine 'xetex'"):
        t.project(shown, filled, fx.scale(), "xetex")


def test_the_layout_reaches_the_style_and_the_page(tmp_path):
    document, filled = fx.filled(tmp_path)
    layout = {**document.layout, "paper": "letter", "orientation": "landscape", "margins": [10.0, 12.0, 15.0, 15.0],
              "header": ["title", "date", "page"], "footer": [], "density": "compact", "columns": 2, "contents_depth": 1}
    shown = model.shown(model.Document(document.id, document.title, document.front, document.parts, layout), filled)
    files = t.project(shown, filled, fx.scale(), "pdflatex")
    sty = files["heimdall.sty"]
    assert "letterpaper,landscape,left=10mm,right=12mm,top=15mm,bottom=15mm" in sty
    assert r"\fancyhead[L]{\hdHeadFont \hdDocTitle}" in sty and r"\fancyhead[C]{\hdHeadFont 2026-12-12}" in sty
    assert r"\fancyhead[R]{\hdHeadFont \hdPageOf}" in sty and r"\fancyfoot" not in sty.split(r"\fancypagestyle")[0]
    assert r"\setcounter{tocdepth}{0}" in sty and r"\renewcommand\normalsize{\@setfontsize\normalsize{8}{10}" in sty
    assert r"\begin{multicols}{2}" in files["sections/01_overview.tex"]
    assert t.text_width(layout) == pytest.approx(792 - 22 * 72 / 25.4)


# ── the manifest and the notes ─────────────────────────────────────────────────────────────────────────────────────

def test_a_note_survives_a_rebuild_and_a_foreign_file_is_kept(tmp_path):
    notes = tmp_path / "work" / "notes" / "summary"
    notes.mkdir(parents=True)
    (notes / "strata.tex").write_text("My reading of the strata.\n", encoding="utf-8")
    built(tmp_path, notes=notes)
    mine = tmp_path / "summary" / "mine.txt"
    mine.write_text("kept", encoding="utf-8")
    _, _, listed = built(tmp_path, notes=notes)
    assert "notes/strata.tex" in listed and "mine.txt" not in listed and mine.read_text(encoding="utf-8") == "kept"
    assert (tmp_path / "summary" / "notes" / "strata.tex").read_text(encoding="utf-8") == "My reading of the strata.\n"
    (notes / "strata.tex").unlink()
    built(tmp_path, notes=notes)
    assert not (tmp_path / "summary" / "notes").exists() and mine.is_file()


def test_a_dropped_section_takes_its_file_with_it(tmp_path):
    from documents import build
    built(tmp_path)
    assert (tmp_path / "summary" / "sections" / "04_tradeoffs.tex").is_file()
    _, _, listed = built(tmp_path, document=build.build("summary", {"drop": ["tradeoffs"]}))
    assert not (tmp_path / "summary" / "sections" / "04_tradeoffs.tex").exists()
    assert "sections/04_category-trend.tex" in listed


def test_a_file_heimdall_did_not_write_is_never_overwritten(tmp_path):
    (tmp_path / "summary").mkdir()
    (tmp_path / "summary" / "main.tex").write_text("yours", encoding="utf-8")
    with pytest.raises(ValueError, match="not Heimdall's"):
        built(tmp_path)
    assert (tmp_path / "summary" / "main.tex").read_text(encoding="utf-8") == "yours"
    with pytest.raises(ValueError, match="outside the project"):
        project.write(tmp_path / "summary", {"../escape.tex": ""})


# ── latexmk ────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_latexmk_is_the_command_under_the_stamp_time():
    assert typeset.argv("lualatex") == ["latexmk", "-lualatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"]
    assert typeset.argv("pdflatex", "report.tex", 1765497600)[:4] == ["env", "SOURCE_DATE_EPOCH=1765497600",
                                                                       "FORCE_SOURCE_DATE=1", "latexmk"]
    framework = REPO / "framework"
    called = [p for p in framework.rglob("*.py") if re.search(r'\[\s*"(pdf|lua)latex"', p.read_text(encoding="utf-8"))]
    assert not called, "pdflatex and lualatex are run by latexmk alone"


def _bookmarks(out: str) -> list[tuple[int, str]]:
    """hyperref's .out: each bookmark's level and its title (UTF-16 in octal escapes)."""
    found = []
    for level, raw in re.findall(r"\\BOOKMARK \[(\d+)\]\[[^]]*\]\{[^}]*\}\{([^}]*)\}", out):
        data = re.sub(r"\\(\d{3})", lambda m: chr(int(m[1], 8)), raw).encode("latin-1")
        found.append((int(level), data[2:].decode("utf-16-be") if data[:2] == b"\xfe\xff" else data.decode()))
    return found


@pytest.mark.parametrize("engine", [pytest.param("pdflatex", marks=engine_here("pdflatex")),
                                    pytest.param("lualatex", marks=engine_here("lualatex"))])
def test_the_fixture_compiles_and_its_bookmarks_and_pages_follow_the_tree(tmp_path, engine):
    shown, _, _ = built(tmp_path, engine)
    folder = tmp_path / "summary"
    pdf = typeset.run(folder, engine, epoch=1765497600, what="the fixture")
    assert pdf.is_file() and pdf.read_bytes()[:5] == b"%PDF-"
    numbers = model.numbered(shown)
    want = [x for part in shown.parts for x in ((0, f"{numbers[model.anchor(part)]} {part.title}"),
                                                *((1, f"{numbers[s.id]} {s.title}") for s in part.sections))]
    assert _bookmarks((folder / "main.out").read_text(encoding="latin-1")) == want
    pages = typeset.pages(folder)
    order = [pages[s.id] for _, s in shown.sections()]
    assert order == sorted(order) and len(set(order)) == len(order) and pages["part-overview"] == pages["overview"]


def trees() -> list:
    """The TeX trees here (round 43 P6.3): Heimdall's own (recipes/texlive.py, <stack>/texlive/<year>/bin/<arch>/) and the
    system's (/usr/bin), each with each engine it can typeset with; each a param, skipped when it lacks it."""
    from core.primitives.paths import installs_dir
    ours = sorted((installs_dir() / "texlive").glob("*/bin/*/latexmk"))
    out = []
    for name, folder in (("heimdall", ours[-1].parent if ours else None), ("system", Path("/usr/bin"))):
        for engine in typeset.SWITCH:
            there = folder is not None and all(shutil.which(p, path=str(folder)) for p in NEEDS_PROGRAMS[engine])
            out.append(pytest.param(str(folder), engine, id=f"{name}-{engine}",
                                    marks=pytest.mark.skipif(not there, reason=f"no {engine} in the {name} TeX")))
    return out


NEEDS_PROGRAMS = {engine: typeset.NEEDS[engine]["programs"] for engine in typeset.SWITCH}


@pytest.mark.parametrize("folder, engine", trees())
def test_the_same_input_gives_the_same_pdf_bytes(tmp_path, monkeypatch, folder, engine):
    """Under each TeX here, Heimdall's and the system's (P6.3), two builds of the same input give the same bytes."""
    import os
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ.get('PATH', '')}")
    if typeset.missing(engine):
        pytest.skip(f"{engine} in {folder} lacks {', '.join(typeset.missing(engine))}")
    made = []
    for where in ("a", "b"):
        built(tmp_path / where, engine)
        made.append(typeset.run(tmp_path / where / "summary", engine, epoch=1765497600).read_bytes())
    assert made[0] == made[1]


@engine_here("pdflatex")
def test_a_failure_is_the_logs_first_error(tmp_path):
    (tmp_path / "main.tex").write_text("\\documentclass{article}\\begin{document}\\undefinedthing\\end{document}\n",
                                       encoding="utf-8")
    with pytest.raises(ValueError, match=r"pdflatex could not lay out the probe: ! Undefined control sequence\. \(l\.1"):
        typeset.run(tmp_path, "pdflatex", what="the probe")


def test_missing_names_what_an_engine_lacks(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None if name == "lualatex" else f"/usr/bin/{name}")
    lacking = typeset.missing("lualatex")
    assert lacking[0] == "lualatex" and all(isinstance(x, str) for x in lacking)
    assert sys.modules["documents.typeset"].NEEDS["pdflatex"]["programs"] == ("latexmk", "pdflatex")
