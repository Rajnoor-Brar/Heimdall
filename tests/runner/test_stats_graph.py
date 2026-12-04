"""Stats on the drawing graph (round 41 P4, V542): a set computed, then listed as jobs (bar graphs, landscapes, the
summary's typesetting and its pages), run on the command's pool; the same files and bytes at any width."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

from draw import pool
from draw.graph import Graph
from runner import look, statstable

from test_statstable import NUMBERS, page_with_numbers

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="the affinity and the forkserver are Linux's")

TEX = all(shutil.which(tool) for tool in ("pdflatex", "pdfinfo", "pdftoppm", "pdftocairo"))


@pytest.fixture
def pinned(monkeypatch):
    """pdfTeX's dates and its PDF's ID from SOURCE_DATE_EPOCH, so two typesettings of one summary are the same bytes; six
    cores to draw on."""
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    monkeypatch.setenv("FORCE_SOURCE_DATE", "1")
    monkeypatch.setattr(pool.os, "sched_getaffinity", lambda pid: set(range(6)), raising=False)


def a_set(tmp_path: Path, name: str = "run") -> tuple[list, Path]:
    """Two pages of three points varying two quantities (a landscape's pair), as test_statstable's landscape set."""
    run = tmp_path / name
    numbers = run / "statistics" / "totality"
    numbers.mkdir(parents=True)
    (run / "plot.toml").write_text(
        '[quantities.a]\npoints = [{ tag = "lo", value = 1.0 }, { tag = "hi", value = 2.0 }]\n'
        '[quantities.b]\npoints = [{ tag = "x", value = "ex" }, { tag = "y", value = "why" }]\n'
        '[members.p2]\nchoice = { a = 0, b = 0 }\n[members.p3]\nchoice = { a = 1, b = 1 }\n', encoding="utf-8")
    three = NUMBERS + [{**NUMBERS[1], "chi2": 44.0}]
    pages = []
    for page_name in ("d01-x01-y01", "d02-x01-y01"):
        page = page_with_numbers(tmp_path / f"{name}-pages", page_name, three, bins=True)
        page.document = {"curve": [{"label": p, "path": f"/A/{page_name}", "point": p} for p in ("p1", "p2", "p3")]}
        pages.append(page)
    return pages, numbers


def drawn(pages, numbers: Path, formats: list[str], workers: int, work: Path, say=print):
    """tables, then jobs, then one pass: (the outcome, finish's (rows, images), the jobs)."""
    made = statstable.tables(pages, numbers, ranking={"metrics": ["chi2_ndf"]})
    jobs, finish = statstable.jobs(made, formats, look=look.resolve("stats"), work=work, say=say, landscape=True)
    outcome = pool.run(Graph(jobs), workers=workers)
    return outcome, finish(outcome), jobs


def files(numbers: Path) -> dict:
    return {p.relative_to(numbers).as_posix(): p.read_bytes() for p in sorted(numbers.rglob("*")) if p.is_file()}


@pytest.mark.skipif(not TEX, reason="pdflatex and poppler's tools typeset the summary")
def test_a_set_gives_the_same_files_and_bytes_at_one_worker_and_at_six(tmp_path, pinned):
    """P4.1: the bar graphs, the landscape, the summary's web page, PDF and its pages in PNG and SVG, each a job, the
    same at one worker (in this process) and at six (the command's pool)."""
    out = {}
    for workers in (1, 6):
        pages, numbers = a_set(tmp_path / f"w{workers}" / "one")     # the heading: its folder's last two parts
        outcome, (rows, images), jobs = drawn(pages, numbers, ["png", "pdf", "svg"], workers, tmp_path / f"work{workers}")
        assert not outcome.failed and rows == 6 and images == 3
        assert {job.label for job in jobs} == {"bar", "landscape", "summary"}
        assert {job.split(":")[2] for job in outcome.done if job.startswith("stats:summary:")} == {"png", "svg"}   # added
        out[workers] = files(numbers)
    assert out[1] == out[6]
    assert {"summary.html", "summary.pdf", "summary/summary_01.png", "summary/summary_01.svg", "landscape/a-b.png",
            "landscape/a-b.svg", "landscape/a-b.pdf", "landscape/a-b.csv", "bars/d01-x01-y01.png"} <= set(out[1])


def test_without_pdflatex_the_web_page_alone_and_no_summary_job(tmp_path, monkeypatch):
    bars = statstable.bars()
    real = shutil.which
    monkeypatch.setattr(bars.summary.shutil, "which", lambda tool: None if tool == "pdflatex" else real(tool))
    pages, numbers = a_set(tmp_path)
    said = []
    outcome, (rows, images), jobs = drawn(pages, numbers, ["png", "pdf"], 1, tmp_path / "work", said.append)
    assert said == [bars.NO_TEX] and "summary" not in {job.label for job in jobs}
    assert (numbers / "summary.html").is_file() and not (numbers / "summary.pdf").exists() and images == 3


@pytest.mark.skipif(not TEX, reason="pdflatex typesets the summary")
def test_a_tex_error_is_typesetting_with_its_first_error_and_its_log(tmp_path):
    bars = statstable.bars()
    pages, numbers = a_set(tmp_path)
    for page in pages:
        page.document["curve"][1]["label"] = r"$\mathdefault{p2}$"     # mathtext's, so the bar graphs draw; not LaTeX's
    with pytest.raises(bars.Typesetting) as raised:
        drawn(pages, numbers, ["png", "pdf"], 2, tmp_path / "work")
    assert raised.value.line.startswith("! Undefined control sequence") and raised.value.log == tmp_path / "work" / "summary.log"
    assert (numbers / "summary.html").is_file() and (numbers / "bars" / "d01-x01-y01.png").is_file()


def test_a_bar_graph_that_fails_is_said_and_the_rest_are_drawn(tmp_path, monkeypatch):
    """V543: a job's failure is its own: the page's bar graph is said failed with why; the other page and the summary's web
    page are made."""
    bars = statstable.bars()
    pages, numbers = a_set(tmp_path)
    real = bars.bars_page.files
    monkeypatch.setattr(bars.bars_page, "files", lambda rows, target, *a, **k:
                        [target.with_name("never") if target.name == "d02-x01-y01" else p for p in real(rows, target, *a, **k)])
    said = []
    outcome, (rows, images), _ = drawn(pages, numbers, ["png"], 1, tmp_path / "work", said.append)
    assert [line for line in said if "failed" in line] == [
        f"stats: totality: bar d02-x01-y01 failed: did not write {numbers / 'bars' / 'never'}"]
    assert (numbers / "bars" / "d01-x01-y01.png").is_file() and (numbers / "summary.html").is_file()
