"""The stats stage on the store (round 42 P3.3, S-9, V549): the store measured first, each stat set read from it into
statistics/[<set>/]numbers/ (round 53); a set no plot set has is ranked; a plot set added changes no byte of statistics/; a point is once in
`all`'s rows however many plot sets hold it."""

from __future__ import annotations

import json
import re

import shutil
from pathlib import Path

import pytest

from plots import measure
from plots import plot
from plots import plot_data
from plots import plot_pages
from plots import progress
from plots import statstable
from core.tools.tools_point import PointPlan

from helpers import BASE, parse_at, plan, raw
from test_measures_store import a_yoda
from test_sweeps import FOUR

QUANTITIES = {"generator": FOUR["generator"], "pdf": BASE["quantities"]["pdf"]}     # MSTW08lo, NNPDF23lo: installed
#: No data file: the reference is one point, as `[stats] reference = { … }` names it.
STATS = {"reference": {"generator": "py8", "pdf": "MSTW08lo"}, "landscape": False}


@pytest.fixture
def staged(scratch, monkeypatch, request):
    """A Run of four points (generator × pdf), each complete with a YODA of two objects: (make(stats, plot) → its
    errand and plans, the YODAs)."""
    yodas, made = {}, {}

    def make(stats=None, plot_=None, where=None):
        where = where or request.node.name[-40:]                                 # results/ outlives a test: a Run each
        data = raw(quantities=QUANTITIES, errand__cfgs__one__sweeps=["generator", "pdf"], plot=plot_ or {},
                   stats={**STATS, **(stats or {})}, errand__name=where)          # its own results/…/<where>/
        folder = scratch / where
        folder.mkdir(exist_ok=True)
        errand = parse_at(data, folder / "t.toml")
        plans = [plan(data, folder, point=i)[2] for i in range(4)]
        if where not in made:                                   # results/ and .cache/ outlive a session: start clean
            shutil.rmtree(plans[0].folders.results, ignore_errors=True)
            shutil.rmtree(plans[0].folders.cache, ignore_errors=True)
        for i, p in enumerate(plans):
            assert isinstance(p, PointPlan)
            yodas[p.point.name] = a_yoda(folder, p.point.name, [1.0 + i, 2.0, 3.0 + 0.5 * i, 4.0],
                                         also="/ana/d02-x01-y01")
        made[where] = plans
        return errand, plans

    monkeypatch.setattr(plot_data, "drawable", lambda members: (list(members), []))
    monkeypatch.setattr(plot_pages, "point_yodas", lambda errand, complete: {m.point.name: yodas[m.point.name] for m in complete})
    return make


def run_stage(errand, plans, said=None, force=False):
    said = [] if said is None else said
    stage = measure.listed(errand, errand.pick(None), plans, progress.of(said.append), force=force)
    assert plot.run_stages([stage], errand, progress.of(said.append)) == [0], said
    return said


def files(folder: Path) -> dict:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def test_all_and_a_set_no_plot_set_has_are_measured_and_ranked(staged):
    errand, plans = staged({"sets": {"sherpa": {"where": {"generator": "sh3"}}}})
    said = run_stage(errand, plans)
    statistics = plans[0].folders.statistics
    rows = statstable.read(statistics / "sherpa" / "numbers" / "statistics.csv")
    assert {r["point"] for r in rows} == {p.point.name for p in plans if "sh3" in p.point.name}
    assert {r["page"] for r in rows} == {"ana/d01-x01-y01", "ana/d02-x01-y01"} and all(r["stratum"] == "" for r in rows)
    assert len(statstable.read(statistics / "all" / "numbers" / "statistics.csv")) == 8
    assert (statistics / "sherpa" / "numbers" / statstable.SET_JSON).is_file() and (statistics / "sherpa" / "numbers" / statstable.BEST).is_file()
    assert (statistics / "all" / "numbers" / statstable.OBSERVABLES / "ana" / "d01-x01-y01.csv").is_file()
    sherpa = statistics / "sherpa" / "numbers"                    # round 57 P5: the explorer's data
    from stats import explorer
    costs = explorer.read_costs(sherpa / explorer.COSTS)
    assert costs and {r["observable"] for r in costs} == {"ana/d01-x01-y01", "ana/d02-x01-y01"}
    assert json.loads((sherpa / "explorer.json").read_text(encoding="utf-8"))["over_objects"] == "rms"
    page = statistics / "sherpa" / "explorer.html"                # P7.1: beside the summary, its data embedded and beside it
    text = page.read_text(encoding="utf-8")
    embedded = re.search(r'<script type="application/json" id="explorer-data">(.*?)</script>', text, re.S).group(1)
    assert json.loads(embedded.replace("<\\/", "</")) == json.loads((statistics / "sherpa" / "explorer.data.json").read_text(encoding="utf-8"))
    assert 'data-shell="explorer"' in text and "data-explorer" in text and 'id="snippet-text"' in text
    hrefs = re.findall(r'(?:href|src)="([^"#]+)"', text)
    assert all((page.parent / h).is_file() for h in hrefs), [h for h in hrefs if not (page.parent / h).is_file()]
    assert 'href="explorer.html">explorer' in (statistics / "sherpa" / "summary.html").read_text(encoding="utf-8")
    assert (statistics / "table" / "drawn.csv").is_file()
    assert any(line.startswith("stats: statistics of 12 row(s), 2 set(s)") for line in said), said


def test_a_rerun_keeps_every_set_and_measures_nothing(staged):
    errand, plans = staged()
    run_stage(errand, plans)
    said = run_stage(errand, plans)
    assert any("stats: all: unchanged since" in line for line in said)


def test_a_plot_set_added_changes_no_byte_of_statistics(staged, monkeypatch):
    """The Run measured again (--restat) with two plot sets added: statistics/ the same bytes (pdfTeX's dates pinned)."""
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    monkeypatch.setenv("FORCE_SOURCE_DATE", "1")
    errand, plans = staged()
    run_stage(errand, plans)
    before = files(plans[0].folders.statistics)
    plot_sets = {"sets": {"by_pdf": {"pages": {"pdf": "all"}, "curves": {"generator": "all"}},
                          "twice": {"pages": {"generator": "all"}, "curves": [{"pdf": "MSTW08lo"}, {"pdf": ["MSTW08lo", "NNPDF23lo"]}]}}}
    other, other_plans = staged(plot_=plot_sets)
    run_stage(other, other_plans, force=True)
    after = files(other_plans[0].folders.statistics)
    assert before.keys() == after.keys() and before == after


def test_a_point_in_two_batches_of_a_plot_set_is_once_in_all(staged):
    """C7: a plot set drawing MSTW08lo in two curve batches made it two rows of one point; a stat set is points, once each."""
    plot_sets = {"sets": {"twice": {"pages": {"generator": "all"}, "curves": [{"pdf": "MSTW08lo"}, {"pdf": ["MSTW08lo", "NNPDF23lo"]}]}}}
    errand, plans = staged({"sets": {"twice": {"like": "plot:twice"}}}, plot_sets)
    run_stage(errand, plans)
    statistics = plans[0].folders.statistics
    for name in ("all", "twice"):
        rows = statstable.read(statistics / name / "numbers" / "statistics.csv")
        keys = [(r["point"], r["page"]) for r in rows]
        assert len(keys) == len(set(keys))
    assert len(statstable.read(statistics / "twice" / "numbers" / "statistics.csv")) == 8                  # 4 points × 2 observables


def older(folder: Path, found: int = 3) -> Path:
    """A plot set's statistics folder from before round 42: a table and a sidecar of format `found`."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "statistics.csv").write_text("page,point\n", encoding="utf-8")
    (folder / "statistics.json").write_text(f'{{"format": {found}}}', encoding="utf-8")
    return folder


def test_an_older_folder_no_set_owns_is_removed_and_said(staged, monkeypatch):
    """Round 44 P0.3, V555: a format-3 folder no set owns is removed after the sets are written; `table/`, the sets'
    and a format-4 folder no set owns are kept; --plan says what it would remove."""
    errand, plans = staged()
    statistics = plans[0].folders.statistics
    run_stage(errand, plans)
    older(statistics / "totality")
    older(statistics / "both", 2)
    kept = older(statistics / "someone", 4)
    monkeypatch.setattr(plot_data, "yoda_of", lambda member: None)              # --plan reads no YODA here
    plan = measure.plan_lines(errand, errand.pick(None), plans)
    assert "stats: would remove statistics/totality/, a plot set's measuring from before round 42 (format 3)" in plan
    said = run_stage(errand, plans)
    assert "stats: removed statistics/both/, a plot set's measuring from before round 42 (format 2)" in said
    assert "stats: removed statistics/totality/, a plot set's measuring from before round 42 (format 3)" in said
    assert sorted(p.name for p in statistics.iterdir()) == ["explorer.data.json", "explorer.html", "numbers", "someone",
                                                            "summary.html", "summary.pdf", "table", "views"] and kept.is_dir()   # flat
