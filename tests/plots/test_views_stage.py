"""Stats' views as the stage's drawing jobs (round 44 P5.1, R42 § Idempotence; round 41's stamps, V545, V546): a job
an item, stamped by its slice of the look and its own tables; the record's Views stage and --plan's line."""

from __future__ import annotations

import csv
import hashlib
import json
import re
from types import SimpleNamespace

import pytest

from plots import measure
from test_draw_stamps import TEX, measured, tables_of
from test_stats_graph import numbered, three_sets


def drew(outcome) -> set[str]:
    """The views a pass drew (not kept), by their ids."""
    return {i.split(":")[3] for i in set(outcome.done) - outcome.kept if ":view:" in i}


def hashes(folder) -> dict:
    return {p.relative_to(folder.parent).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((folder.parent / "views").rglob("*")) if p.is_file()}


@pytest.fixture
def one(tmp_path, monkeypatch):
    """One set measured and drawn once, its views among its jobs: (errand, groups, outcomes, its folder, the pass)."""
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    monkeypatch.setenv("FORCE_SOURCE_DATE", "1")
    errand, groups, outcomes = three_sets(tmp_path, ["png"], sets=("s1",))
    said, outcome = measured(errand, groups, outcomes)
    assert not outcome.failed and drew(outcome)
    return errand, groups, outcomes, tmp_path / "run" / "statistics" / "s1" / "numbers", outcome


pytestmark = pytest.mark.skipif(not TEX, reason="pdflatex and poppler's tools typeset the summary")


def test_each_view_chosen_is_a_job_an_item_writing_its_images_and_csv(one):
    errand, groups, outcomes, folder, outcome = one
    record = json.loads((folder / "statistics.json").read_text(encoding="utf-8"))["method"]["views"]
    chosen = {c["name"] for c in record if c["value"] == "drawn"}
    assert drew(outcome) == chosen and {"leaderboard", "strata"} <= chosen
    left = {c["name"]: c["note"] for c in record if c["value"] == "left out"}
    assert "forest" not in left and "forest" not in chosen                     # off: never considered unless named
    assert left["sensitivity"].endswith("it wrote no row") and left["pareto"] == "1 categories with costs: it needs 2"
    for job in (j for j in outcome.done if ":view:" in j):
        view = job.split(":")[3]
        assert (folder.parent / "views" / view).is_dir(), job
    assert all(any(p.suffix == ".csv" for p in (folder.parent / "views" / v).rglob("*")) for v in chosen)


def test_an_unchanged_rerun_draws_no_view(one):
    errand, groups, outcomes, folder, _ = one
    said, outcome = measured(errand, groups, outcomes)
    assert not drew(outcome) and said[0].endswith(": kept")


def test_a_look_key_draws_again_only_the_views_reading_it_and_measures_nothing(one, monkeypatch):
    """A correlation map draws again the correlations alone; [duet] cell the duets that read it."""
    from plots import plot_style
    from stats import views
    errand, groups, outcomes, folder, _ = one
    before = tables_of(folder)
    layer: dict = {"scale": {"kind": {"correlation": {"map": "roma"}}}}
    monkeypatch.setattr(plot_style, "_house_layers", lambda: [{plot_style.STATS: layer}])
    said, outcome = measured(errand, groups, outcomes)
    kinds = {v.id for v in views.catalogue().values() if v.kind == "correlation"}
    assert drew(outcome) == kinds & drew(outcome) and drew(outcome) == {"correlations"} and tables_of(folder) == before
    assert "look changed: scale.kind.correlation.map" in said[0]
    layer["duet"] = {"cell": "best"}
    _, outcome = measured(errand, groups, outcomes)
    assert drew(outcome) <= {"duet", "duet_matrix"}              # [duet] aspect is the matrix's too (round 52)


def test_a_view_whose_tables_moved_is_drawn_again_alone(one):
    """Its numbers kept, a set's views are listed from its tables on disk: one edited, the views reading it alone
    drawn again. (A set measured again is cleared, V444, and draws all.)"""
    errand, groups, outcomes, folder, _ = one
    path = folder / "robustness.csv"
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    path.write_text("\n".join(",".join(r) for r in rows[:-1]) + "\n", encoding="utf-8")
    _, outcome = measured(errand, groups, outcomes)
    assert drew(outcome) == {"ranks"}


def test_the_views_are_the_same_bytes_at_one_worker_and_at_six(one):
    from painter.draw import pool
    from painter.draw.graph import Graph
    errand, groups, outcomes, folder, _ = one
    first = hashes(folder)
    drawn, _ = measure._tables(errand, numbered(errand, groups, outcomes), lambda line: None, redraw=True)
    outcome = pool.run(Graph(drawn.jobs), workers=6, stamps=drawn.stamps)
    drawn.finish(outcome)
    assert drew(outcome) and hashes(folder) == first


def test_plan_names_each_sets_views_and_those_left_out():
    from stats import spec
    errand = SimpleNamespace(ranking={}, stats={})
    values = {f"p{k}": {"pdf": "ab"[k % 2], "tune": "x"} for k in range(4)}
    line = measure.views_line(errand, spec.StatSet("S"), values)
    assert line.startswith("  views: leaderboard, ranks, marginals,") and "consensus (when the ensemble flags a point)" in line
    assert "; duet left out: duets was not computed: fewer than two quantities are varied" in line
    assert "; parallel left out: 1 quantities varied: it needs 3" in line
    named = measure.views_line(errand, spec.StatSet("S", views=("strata",)), values)
    assert named == "  views: strata"


# ── P5.2: the landscape retired into duet ──────────────────────────────────────────────────────────────────────────

def test_the_summarys_web_page_shows_the_duets_where_the_landscapes_were(one):
    errand, groups, outcomes, folder, _ = one
    page = (folder.parent / "summary.html").read_text(encoding="utf-8")
    assert (folder.parent / "views" / "duet" / "a-b.png").is_file() and 'src="views/duet/a-b.png"' in page
    assert not (folder / "landscape").exists()


def test_landscape_false_leaves_the_duet_out_and_says_the_bridge(one):
    """[stats] landscape = false: "-duet" in the set's views, so its record has no duet and it is measured once more
    (its stamp holds its views; this test's sets are stamped without them, so the stamp is taken here)."""
    from plots import statstable
    errand, groups, outcomes, folder, _ = one
    errand.stats["landscape"] = False
    on = SimpleNamespace(**{**vars(errand), "stats": {"formats": ["png"]}})
    assert statstable.set_stamp(errand, "s1", {}, "k", {}, statstable.views_given(errand, None)) != \
        statstable.set_stamp(on, "s1", {}, "k", {}, statstable.views_given(on, None))
    (folder / statstable.STAMP).unlink()
    said, outcome = measured(errand, groups, outcomes)
    assert said[0].startswith("stats: [stats] landscape: the landscapes are the duet view's now (round 44)")
    record = json.loads((folder / "statistics.json").read_text(encoding="utf-8"))["method"]["views"]
    assert "duet" not in {c["name"] for c in record} and "duet" not in drew(outcome) and drew(outcome)
    assert 'src="views/duet/' not in (folder.parent / "summary.html").read_text(encoding="utf-8")    # (the folder is cleared
    # under results/ alone, plot._clear: this test's is not)


def test_a_sets_old_landscape_folder_is_removed_and_said(one):
    errand, groups, outcomes, folder, _ = one
    (folder / "landscape").mkdir()
    (folder / "landscape" / "a-b.png").write_bytes(b"old")
    said, _ = measured(errand, groups, outcomes)
    assert not (folder / "landscape").exists()
    assert "stats: s1: landscape/ removed: the duet view draws each pair (round 44)" in said


# ── P5.3: the summary laid out by its questions ────────────────────────────────────────────────────────────────────

def test_where_it_goes_wrong_leads_with_the_strata_view(one):
    """Round 50 P2.2: the per-page bar graphs gone, "Where it goes wrong" leads with the strata view, its
    figures on the summary's web page under that heading, before the next question's."""
    from documents import build
    errand, groups, outcomes, folder, first = one
    wrong = {p["id"]: p["sections"] for p in build.preset("summary")["part"]}["wrong"]
    assert wrong[0] == "strata" and build.section("strata").blocks[0].view == "strata"     # the summary preset's
    assert "strata" in drew(first)
    page = (folder.parent / "summary.html").read_text(encoding="utf-8")
    heads = {m[1]: m.start() for m in re.finditer(r'<h3>(?:<span class=n>[^<]*</span> )?([^<]+)</h3>', page)}
    wrong, after = heads["Where it goes wrong"], heads.get("Trade-offs", len(page))   # the tree's sections (round 43)
    assert wrong < page.index('views/strata/') < after


def project_sections(folder) -> str:
    """The summary's project's sections (round 43 P4: <its working folder>/summary/sections/), in order."""
    main = next(folder.parents[3].rglob("summary/main.tex"))
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted((main.parent / "sections").glob("*.tex")))


def test_the_summary_pdf_holds_its_questions_in_order_and_each_s_view(one):
    """The PDF's sections are the tree's (round 43: the summary preset), in the web page's order; every view the set drew
    for the summary (S) is in it, by its title; the web page's own views (H) are on the web page alone, loaded lazily,
    each linked to its CSV."""
    import shutil
    import subprocess
    from stats import views
    errand, groups, outcomes, folder, first = one
    if not shutil.which("pdftotext"):
        pytest.skip("poppler's pdftotext reads the PDF")
    pdf = next(folder.parents[3].rglob("summary/main.pdf"))         # typeset in its project (png alone here)
    text = " ".join(subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True,
                                   text=True, encoding="utf-8", check=True).stdout.replace("’", "'").split())
    page = (folder.parent / "summary.html").read_text(encoding="utf-8")
    titles = re.findall(r'<section class="section" id="[^"]+" data-section>\s*<h3>(?:<span class=n>[^<]*</span> )?([^<]+)</h3>', page)
    at = [text.find(title) for title in titles if title != "How the numbers are made"]   # the record's title is said twice
    assert len(at) >= 3 and -1 not in at and at == sorted(at), (titles, at)
    catalogue = views.catalogue()
    for v in drew(first):
        where = catalogue[v].where
        if "S" in where:
            assert " ".join(catalogue[v].title.split()) in text, v
        if "H" in where and "S" not in where:
            assert f'src="views/{v}/' in page, v           # (its title is in the PDF's record of views all the same)
            assert re.search(rf'src="views/{v}/[^"]+"[^>]*loading="lazy"', page), v
    assert 'href="views/leaderboard/leaderboard.csv"' in page


def test_a_view_drawn_again_typesets_the_summary_again(one, monkeypatch):
    """The summary's stamp holds the stamps of the views it sets: a correlation map moved, the correlations and the
    summary drawn again; nothing else."""
    from plots import plot_style
    errand, groups, outcomes, folder, _ = one
    monkeypatch.setattr(plot_style, "_house_layers",
                        lambda: [{plot_style.STATS: {"scale": {"kind": {"correlation": {"map": "roma"}}}}}])
    said, outcome = measured(errand, groups, outcomes)
    again = set(outcome.done) - outcome.kept
    assert drew(outcome) == {"correlations"} and "stats:s1:summary" in again
    assert not any(":bar:" in i for i in again)


def test_a_failed_view_leaves_the_summary_typeset_saying_it_is_not_drawn(one, monkeypatch):
    """Round 50 P0.1 (Z3): the summary follows its views and needs none. One failed, the summary is typeset all the same,
    the view's figures said `(not drawn)` (an older file of it not set), the pass's one failure the view; the next pass
    draws the view and typesets the summary again (its stamp named the view missing)."""
    import shutil
    from painter.figures import views
    errand, groups, outcomes, folder, _ = one
    real = views.draw_item

    def broken(view, *args, **kwargs):
        if view == "leaderboard":
            raise RuntimeError("drawn wrong on purpose")
        return real(view, *args, **kwargs)
    monkeypatch.setattr(views, "draw_item", broken)
    shutil.rmtree(folder.parent / "views" / "leaderboard")              # drawn again (no file), and so failing
    said, outcome = measured(errand, groups, outcomes)
    assert list(outcome.failed) == ["stats:s1:view:leaderboard:leaderboard"] and not outcome.skipped
    assert "stats:s1:summary" in set(outcome.done) - outcome.kept
    tex = project_sections(folder)
    assert "\\par\\hdSub{(not drawn)}\\par" in tex and "leaderboard/leaderboard" not in tex
    assert any("view leaderboard failed: RuntimeError: drawn wrong on purpose" in line for line in said)
    monkeypatch.setattr(views, "draw_item", real)
    said, outcome = measured(errand, groups, outcomes)
    again = set(outcome.done) - outcome.kept
    assert not outcome.failed and drew(outcome) == {"leaderboard"} and "stats:s1:summary" in again
    tex = project_sections(folder)
    assert "\\par\\hdSub{(not drawn)}\\par" not in tex and "leaderboard/leaderboard" in tex
