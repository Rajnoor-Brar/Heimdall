"""Stats on the drawing graph (round 41 P4, V542): a set computed, then listed as jobs (its views, the
summary's typesetting and its pages), run on the command's pool; the same files and bytes at any width."""

from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from painter.draw import pool
from painter.draw.graph import Graph
from plots import look
from plots import measure
from plots import plot
from plots import progress
from plots import statstable

from test_statstable import NUMBERS, page_with_numbers, set_of

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="the affinity and the forkserver are Linux's")

TEX = all(shutil.which(tool) for tool in ("latexmk", "pdflatex", "pdfinfo", "pdftoppm", "pdftocairo"))


@pytest.fixture
def pinned(monkeypatch):
    """pdfTeX's dates and its PDF's ID from SOURCE_DATE_EPOCH, so two typesettings of one summary are the same bytes; six
    cores to draw on."""
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    monkeypatch.setenv("FORCE_SOURCE_DATE", "1")
    monkeypatch.setattr(pool.os, "sched_getaffinity", lambda pid: set(range(6)), raising=False)


def a_set(tmp_path: Path, name: str = "run", set_: str = "totality") -> tuple[list, Path]:
    """Two pages of three points varying two quantities (a duet's pair)."""
    run = tmp_path / name
    numbers = run / "statistics" / set_ / "numbers"
    numbers.mkdir(parents=True)
    if not (run / "plot.toml").is_file():
        (run / "plot.toml").write_text(
        '[quantities.a]\npoints = [{ tag = "lo", value = 1.0 }, { tag = "hi", value = 2.0 }]\n'
            '[quantities.b]\npoints = [{ tag = "x", value = "ex" }, { tag = "y", value = "why" }]\n'
            '[members.p2]\nchoice = { a = 0, b = 0 }\n[members.p3]\nchoice = { a = 1, b = 1 }\n', encoding="utf-8")
    three = NUMBERS + [{**NUMBERS[1], "chi2": 44.0}]
    pages = []
    for page_name in ("d01-x01-y01", "d02-x01-y01"):
        page = page_with_numbers(tmp_path / f"{name}-pages" / set_, page_name, three, bins=True)
        page.set, page.root, page.numbers = set_, run / "plots" / set_, numbers
        page.document = {"curve": [{"label": p, "path": f"/A/{page_name}", "point": p} for p in ("p1", "p2", "p3")]}
        pages.append(page)
    return pages, numbers


def drawn(pages, numbers: Path, formats: list[str], workers: int, work: Path, say=print):
    """set_tables, then jobs, then one pass: (the outcome, finish's (rows, images), the jobs)."""
    made = set_of(pages, numbers, ranking={"metrics": ["chi2_ndf"]})
    jobs, finish = statstable.jobs(made, formats, look=look.resolve("stats"), work=work, say=say)
    outcome = pool.run(Graph(jobs), workers=workers)
    return outcome, finish(outcome), jobs


def files(numbers: Path) -> dict:
    return {p.relative_to(numbers).as_posix(): p.read_bytes() for p in sorted(numbers.rglob("*")) if p.is_file()}


@pytest.mark.skipif(not TEX, reason="pdflatex and poppler's tools typeset the summary")
def test_a_set_gives_the_same_files_and_bytes_at_one_worker_and_at_six(tmp_path, pinned):
    """P4.1: the views, the summary's web page, PDF and its pages in PNG and SVG, each a job, the
    same at one worker (in this process) and at six (the command's pool)."""
    out = {}
    for workers in (1, 6):
        pages, numbers = a_set(tmp_path / f"w{workers}" / "one")     # the heading: its folder's last two parts
        outcome, (rows, images), jobs = drawn(pages, numbers, ["png", "pdf", "svg"], workers, tmp_path / f"work{workers}")
        assert not outcome.failed and rows == 6 and images == 1
        assert "summary" in {job.label for job in jobs} and "bar" not in {job.label for job in jobs}
        assert {job.split(":")[2] for job in outcome.done if job.startswith("stats:summary:")} == {"png", "svg"}   # added
        out[workers] = files(numbers.parent)
    assert out[1] == out[6]
    assert {"summary.html", "summary.pdf", "summary/summary_01.png", "summary/summary_01.svg"} <= set(out[1])
    assert not any(f.startswith("bars/") for f in out[1])


def test_without_pdflatex_the_web_page_alone_and_no_summary_job(tmp_path, monkeypatch):
    drawer = statstable.summary()
    real = shutil.which
    monkeypatch.setattr(drawer.engine.shutil, "which", lambda tool: None if tool in ("pdflatex", "lualatex", "latexmk") else real(tool))
    pages, numbers = a_set(tmp_path)
    said = []
    outcome, (rows, images), jobs = drawn(pages, numbers, ["png", "pdf"], 1, tmp_path / "work", said.append)
    assert said == [drawer.NO_TEX] and "summary" not in {job.label for job in jobs}
    assert (numbers.parent / "summary.html").is_file() and not (numbers.parent / "summary.pdf").exists() and images == 1


@pytest.mark.skipif(not TEX, reason="pdflatex typesets the summary")
def test_a_tex_error_is_typesetting_with_its_first_error_and_its_log(tmp_path):
    drawer = statstable.summary()
    pages, numbers = a_set(tmp_path)
    for page in pages:
        page.document["curve"][1]["label"] = r"$\mathdefault{p2}$"     # mathtext's, not LaTeX's
    with pytest.raises(drawer.Typesetting) as raised:
        drawn(pages, numbers, ["png", "pdf"], 2, tmp_path / "work")
    assert raised.value.line.startswith("! Undefined control sequence") and raised.value.log == tmp_path / "work" / "main.log"
    assert (numbers.parent / "summary.html").is_file() and not (numbers / "bars").exists()


def test_a_view_that_fails_is_said_and_the_rest_are_drawn(tmp_path, monkeypatch):
    """V543: a job's failure is its own: a view said failed with why; the summary's web page is made."""
    from painter.figures import views
    real = views.draw_item

    def broken(name, *args, **kwargs):
        if name == "duet":
            raise RuntimeError("no duet today")
        return real(name, *args, **kwargs)
    monkeypatch.setattr(views, "draw_item", broken)
    errand, groups, outcomes = three_sets(tmp_path, ["png"], sets=("s1",))
    said = []
    made, _ = measure._tables(errand, numbered(errand, groups, outcomes), said.append)
    made.finish(pool.run(Graph(made.jobs), workers=1, stamps=made.stamps))
    assert [line for line in said if "failed" in line] == ["stats: s1: view duet failed: RuntimeError: no duet today"], said
    assert (tmp_path / "run" / "statistics" / "s1" / "summary.html").is_file()


SETS = ("s1", "s2", "s3")


def three_sets(tmp_path: Path, formats: list[str], workers: int = 1, sets=SETS,
               landscape: bool | None = None) -> tuple[SimpleNamespace, dict, dict]:
    """Three sets (or `sets`) of a_set's pages in one run, as measure._tables takes them: (an errand measuring them, the
    pages by (root, set), the engine's outcome a page). `landscape`: [stats] landscape, when given."""
    groups = {}
    for set_ in sets:
        pages, _ = a_set(tmp_path, set_=set_)
        groups[(pages[0].root, set_)] = pages
    outcomes = {str(p.config): (True, "") for pages in groups.values() for p in pages}
    errand = SimpleNamespace(plot={"workers": workers}, stats={"formats": formats, **({} if landscape is None else {"landscape": landscape})},
                             ranking={"metrics": ["chi2_ndf"]}, path="", included={})
    return errand, groups, outcomes


def numbered(errand, groups: dict, outcomes: dict) -> list:
    """The sets of `groups` as measure._tables takes them (round 42 P3.3: a stat set's rows, not its pages): each set's
    rows its pages' (statistics_of), its stamp their stats.json's (statstable.stamp_of), its summary typeset beside the
    pages' documents."""
    import os
    from stats.table import statistics_of
    names = statstable.metric_names(errand.stats, errand.ranking)
    out = []
    for (_, set_), pages in groups.items():
        read = [p for p in pages if outcomes[str(p.config)][0]]
        rows = [r for p in read for r in statistics_of(p, names) or []]
        work = Path(os.path.commonpath([str(p.config.parent) for p in pages])) / "summary"
        out.append(measure.SetNumbers(set_, pages[0].numbers, rows, {}, names, {},
                                      statstable.stamp_of(pages, errand, set_, measured=lambda page: outcomes[str(page.config)][0]),
                                      {"set": {"name": set_}}, work))
    return out


def stamps(tmp_path: Path) -> dict:
    return {set_: (tmp_path / "run" / "statistics" / set_ / "numbers" / statstable.STAMP).is_file() for set_ in SETS}


@pytest.mark.skipif(not TEX, reason="pdflatex and poppler's tools typeset the summary")
def test_three_sets_are_one_pass_the_same_at_one_worker_and_at_six(tmp_path, pinned):
    """P4.2: three sets' drawings, each a group `stats:<set>`, run in one pass: every set stamped, the same files and
    bytes at one worker and six; the wall times printed (Notes keeps them), not asserted."""
    out, took = {}, {}
    for workers in (1, 6):
        where = tmp_path / f"w{workers}" / "one"                  # the heading: its folder's last two parts
        errand, groups, outcomes = three_sets(where, ["png", "pdf"], workers)
        said = []
        began = time.perf_counter()
        drawn, rows = measure._tables(errand, numbered(errand, groups, outcomes), said.append)
        assert plot.run_passes([drawn], errand, progress.of(said.append)) == 0
        took[workers] = time.perf_counter() - began
        assert {job.group for job in drawn.jobs} == {f"stats:{set_}" for set_ in SETS}
        assert rows() == (18, 0) and stamps(where) == dict.fromkeys(SETS, True)
        assert said[-1].startswith("stats: statistics of 18 row(s), 3 set(s), 3 summary(ies) → ")
        out[workers] = {set_: files(where / "run" / "statistics" / set_) for set_ in SETS}     # numbers/, views/, summary
    print(f"three sets: {took[1]:.1f} s at one worker, {took[6]:.1f} s at six")
    assert out[1] == out[6]


def test_a_stop_stamps_the_whole_sets_and_names_the_others(tmp_path, monkeypatch):
    """P4.2: a stop once one set's jobs have all settled (its views among them, round 44 P5.1): a set every job of
    which was done is stamped and let go of; the others unstamped, left in `say.cleared` for the stop to name."""
    from painter.draw.graph import Graph
    drawer = statstable.summary()
    real = shutil.which
    monkeypatch.setattr(drawer.engine.shutil, "which", lambda tool: None if tool in ("pdflatex", "lualatex", "latexmk") else real(tool))
    errand, groups, outcomes = three_sets(tmp_path, ["png"])
    say = progress.of(lambda line: None)
    drawn, rows = measure._tables(errand, numbered(errand, groups, outcomes), say)
    assert say.cleared == set(SETS)
    settled = []
    groups_of = {job.group for job in drawn.jobs}
    outcome = pool.run(Graph(drawn.jobs), workers=1, say_done=lambda job, state: state == "stopped" or settled.append(job.id),
                       should_stop=lambda: any(all(j.id in settled for j in drawn.jobs if j.group == g) for g in groups_of))
    drawn.finish(outcome)
    whole = {group.partition(":")[2] for group in outcome.whole}
    assert len(settled) >= 4 and whole and whole != set(SETS)
    assert stamps(tmp_path) == {set_: set_ in whole for set_ in SETS}
    assert say.cleared == set(SETS) - whole


def test_a_set_kept_is_said_and_drawn_by_no_job(tmp_path, monkeypatch):
    """A second measuring with nothing changed keeps every set ("unchanged since …: kept"): its drawing listed, every
    job kept by its stamp (round 41 P5.2), no file written again."""
    from painter.draw.graph import Graph
    drawer = statstable.summary()
    real = shutil.which
    monkeypatch.setattr(drawer.engine.shutil, "which", lambda tool: None if tool in ("pdflatex", "lualatex", "latexmk") else real(tool))
    errand, groups, outcomes = three_sets(tmp_path, ["png"])
    drawn, _ = measure._tables(errand, numbered(errand, groups, outcomes), print)
    plot.run_passes([drawn], errand, progress.of(print))
    times = {p: p.stat().st_mtime_ns for p in (tmp_path / "run" / "statistics").rglob("*") if p.suffix in (".png", ".csv")}
    said = []
    again, rows = measure._tables(errand, numbered(errand, groups, outcomes), said.append)
    assert [line.rpartition(": ")[2] for line in said] == ["kept"] * 3
    outcome = pool.run(Graph(again.jobs), workers=1, stamps=again.stamps)
    assert outcome.kept == {job.id for job in again.jobs} and not outcome.failed
    again.finish(outcome)
    assert said[-1] == "stats: 3 set(s) kept, their inputs unchanged (--restat measures them again)" and rows() == (18, 0)
    assert times == {p: p.stat().st_mtime_ns for p in times}

def pages_of(pdf: Path, target: Path, fmt: str, tool: list[str]) -> list[Path]:
    """6866e04's summary_model._pages_of, poppler called a page after another: what the page jobs are checked against."""
    import re
    import subprocess
    target.mkdir(parents=True, exist_ok=True)
    count = int(re.search(r"^Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, check=True)
                                    .stdout.decode("utf-8", "replace"), re.M).group(1))
    made = []
    for n in range(1, count + 1):
        path = target / f"{target.name}_{n:02d}.{fmt}"
        out = [str(path)] if fmt == "svg" else ["-singlefile", str(path.with_suffix(""))]
        subprocess.run([*tool, "-f", str(n), "-l", str(n), str(pdf), *out], capture_output=True, check=True)
        made.append(path)
    return made


@pytest.mark.skipif(not TEX, reason="pdflatex and poppler's tools typeset the summary")
def test_the_summary_pages_are_jobs_with_the_serial_calls_bytes_and_old_pages_go(tmp_path, pinned):
    """P4.3: a summary of three pages or more, each page and format its own job, done; the same files and bytes as
    poppler's serial calls (6866e04's _pages_of) on the same PDF; a page beyond the new count, left by an older
    summary, removed."""
    pages, numbers = a_set(tmp_path)
    old = numbers.parent / "summary" / "summary_99.png"
    old.parent.mkdir(parents=True)
    old.write_bytes(b"an older summary's page")
    outcome, _, _ = drawn(pages, numbers, ["png", "svg"], 6, tmp_path / "work")
    made = sorted(p.name for p in (numbers.parent / "summary").iterdir())
    count = len(made) // 2
    assert count >= 3 and not old.exists()
    assert {job for job in outcome.done if job.startswith("stats:summary:")} == {
        f"stats:summary:{fmt}:{n:02d}" for fmt in ("png", "svg") for n in range(1, count + 1)}
    serial = tmp_path / "serial" / "summary"
    dpi = look.resolve("stats")["page"]["dpis"][-1]
    pages_of(tmp_path / "work" / "main.pdf", serial, "png", ["pdftoppm", "-r", str(dpi), "-png"])
    pages_of(tmp_path / "work" / "main.pdf", serial, "svg", ["pdftocairo", "-svg"])
    assert files(numbers.parent / "summary") == files(serial)
