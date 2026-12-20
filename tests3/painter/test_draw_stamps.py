"""Two stamps (round 41 P5, V545): a set's numbers' stamp holds no look, so a look, a format or a drawing choice
measures nothing again; a drawing's stamp is its own."""

from __future__ import annotations

import glob
import shutil

import pytest

from plots import look
from plots import measure
from plots import progress
from plots import statstable
from core.primitives.paths import heimdall_root
from core.primitives.errors import HeimdallError

from test_statstable import NUMBERS, page_with_numbers, stamp_errand
from test_stats_graph import SETS, numbered, three_sets


@pytest.fixture
def pages(tmp_path):
    return [page_with_numbers(tmp_path / "pages", name, NUMBERS) for name in ("d01-x01-y01", "d02-x01-y01")]


def with_stats(**over) -> dict:
    return {**stamp_errand().stats, **over}


DRAWING_CHOICES = {"summary.density": {"summary": {"density": "compact"}}, "landscape_map": {"landscape_map": "magma"},
                   "formats": {"formats": ["svg"]}, "landscape": {"landscape": False}}


@pytest.mark.parametrize("key", DRAWING_CHOICES)
def test_numbers_stamp_keeps_through_a_drawing_choice(pages, key):
    """P5.1: [stats]'s drawing keys (DRAWING_KEYS) are in no numbers' stamp."""
    base = statstable.stamp_of(pages, stamp_errand(), "mine")
    assert statstable.stamp_of(pages, stamp_errand(stats=with_stats(**DRAWING_CHOICES[key])), "mine") == base


def test_numbers_stamp_keeps_through_a_style_value(pages, monkeypatch):
    """P5.1: stats' look (stats/style.toml, a house style.toml's [stats]) is read by no numbers' stamp."""
    base = statstable.stamp_of(pages, stamp_errand(), "mine")
    real = look.resolve
    monkeypatch.setattr(look, "resolve", lambda kind, *a, **k: {**real(kind, *a, **k), "colours": {"ink": "#ff0000"}})
    assert statstable.stamp_of(pages, stamp_errand(), "mine") == base


def test_numbers_stamp_moves_with_what_the_tables_are_made_from(pages):
    """P5.1: [stats] metrics, [ranking], best_n (W6: best_by_value.csv) and a page's stats.json each move it."""
    base = statstable.stamp_of(pages, stamp_errand(), "mine")
    changed = {
        "metrics": statstable.stamp_of(pages, stamp_errand(stats=with_stats(metrics=["chi2_ndf"])), "mine"),
        "[ranking]": statstable.stamp_of(pages, stamp_errand(ranking={"over_objects": "mean"}), "mine"),
        "best_n": statstable.stamp_of(pages, stamp_errand(stats=with_stats(best_n=3)), "mine"),
    }
    assert statstable.stamp_of(pages, stamp_errand(stats=with_stats(best_n=5)), "mine") == base     # its default
    stats = pages[0].config.with_name(pages[0].config.name + ".stats.json")
    stats.write_text('{"reference": "curves", "curves": []}', encoding="utf-8")
    changed["stats.json"] = statstable.stamp_of(pages, stamp_errand(), "mine")
    assert all(stamp != base for stamp in changed.values()), [k for k, v in changed.items() if v == base]


def test_numbers_code_and_drawing_code_split_every_file_once():
    """P5.1's rule: a file that computes what goes into a table under statistics/<set>/ is numbers code, one that only
    draws is drawing code; every file of CODE_FILES is in exactly one, and each pattern names a file."""
    root = heimdall_root()
    numbers = set(statstable.code_files(statstable.NUMBERS_CODE))
    drawing = set(statstable.code_files(statstable.DRAWING_CODE))
    assert all(glob.glob(str(root / pattern)) for pattern in statstable.CODE_FILES)
    document = set(statstable.code_files(statstable.DOCUMENT_CODE))
    assert not numbers & drawing and not (numbers | drawing) & document
    assert numbers | drawing | document == set(statstable.code_files(statstable.CODE_FILES))
    assert root / "framework3" / "plots" / "summary" / "summary_tables.py" in drawing
    assert root / "framework3" / "stats" / "table.py" in numbers


def test_every_documents_file_is_the_document_code_alone():
    """Round 43 P5.3: every file of framework/documents/ (its modules, presets, sections, templates, terms, web and TeX
    files) and its schema is DOCUMENT_CODE's, and in neither other code: a change to it typesets again, and draws and
    measures nothing."""
    root = heimdall_root()
    document = set(statstable.code_files(statstable.DOCUMENT_CODE))
    every = {p for p in (root / "framework3" / "documents").rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    assert every and every | {root / "framework3" / "schemas" / "documents.toml"} == document
    others = set(statstable.code_files(statstable.NUMBERS_CODE)) | set(statstable.code_files(statstable.DRAWING_CODE))
    assert not document & others and all(glob.glob(str(root / pattern), recursive=True) for pattern in statstable.DOCUMENT_CODE)


def test_every_stats_module_is_in_one_stamps_code():
    """Round 44 P0.1: every .py under framework/stats/, stats/analyses/ too, is in exactly one of the two codes."""
    root = heimdall_root()
    numbers = set(statstable.code_files(statstable.NUMBERS_CODE))
    drawing = set(statstable.code_files(statstable.DRAWING_CODE))
    every = {p for p in (root / "framework3" / "stats").rglob("*.py") if "__pycache__" not in p.parts}
    assert root / "framework3" / "stats" / "analyses" / "profiles.py" in every
    assert [p for p in sorted(every) if (p in numbers) == (p in drawing)] == []
    assert {root / "framework3" / "plots" / name for name in ("measure.py", "measures.py")} <= numbers


def test_a_change_to_an_analysis_moves_the_stamp(tmp_path, monkeypatch, pages):
    """Round 44 P0.1: a copy of an analysis file changed under a scratch root moves the numbers' stamp."""
    analysis = tmp_path / "framework3" / "stats" / "analyses" / "profiles.py"
    analysis.parent.mkdir(parents=True)
    analysis.write_text("a = 1\n", encoding="utf-8")
    monkeypatch.setattr(statstable, "heimdall_root", lambda: tmp_path)
    statstable.code_hash.cache_clear()
    before = statstable.stamp_of(pages, stamp_errand(), "mine")
    analysis.write_text("a = 2\n", encoding="utf-8")
    statstable.code_hash.cache_clear()
    after = statstable.stamp_of(pages, stamp_errand(), "mine")
    statstable.code_hash.cache_clear()
    assert before != after


def test_numbers_stamp_of_round_40s_form_is_measured_again_and_said(tmp_path, monkeypatch):
    """W6: a stored stamp without the form (a bare sha256) is measured again once, saying so."""
    drawer = statstable.summary()
    real = shutil.which
    monkeypatch.setattr(drawer.engine.shutil, "which", lambda tool: None if tool in ("pdflatex", "lualatex", "latexmk") else real(tool))
    errand, groups, outcomes = three_sets(tmp_path, ["png"])
    for set_ in SETS:
        (tmp_path / "run" / "statistics" / set_ / "numbers" / statstable.STAMP).write_text("ab" * 32 + "\n", encoding="utf-8")
    said = []
    drawn, _ = measure._tables(errand, numbered(errand, groups, outcomes), said.append)
    assert [line for line in said if "form" in line] == [
        f"stats: {set_}: numbers' stamp changed form ({statstable.FORM_WHY}): measured again" for set_ in SETS]
    from plots import plot
    plot.run_passes([drawn], errand, progress.of(said.append))
    said.clear()
    measure._tables(errand, numbered(errand, groups, outcomes), said.append)
    assert not [line for line in said if "form" in line] and all(line.endswith(": kept") for line in said)


# ── P5.2: a drawing's stamp ──────────────────────────────────────────────────────────────────────────────────────

TEX = all(shutil.which(tool) for tool in ("pdflatex", "pdfinfo", "pdftoppm"))


def measured(errand, groups, outcomes, should_stop=lambda settled: False) -> tuple[list[str], object]:
    """One measuring of the sets, its pass run at one worker: (what it said, the pass's outcome)."""
    from painter.draw import pool
    from painter.draw.graph import Graph
    said = []
    drawn, _ = measure._tables(errand, numbered(errand, groups, outcomes), said.append)
    settled = []
    outcome = pool.run(Graph(drawn.jobs), workers=1, stamps=drawn.stamps,
                       say_done=lambda job, state: state != "done" or settled.append(job.id),
                       should_stop=lambda: should_stop(settled))
    drawn.finish(outcome)
    return said, outcome


def redrawn(outcome) -> set[str]:
    """The kinds of the jobs a pass drew (not kept): view, summary, page."""
    kinds = {"view": "view"}
    return {kinds.get(i.split(":")[2], "page" if i.count(":") > 3 else "summary") for i in set(outcome.done) - outcome.kept}


@pytest.fixture
def one(tmp_path, monkeypatch):
    """One set varying two quantities (a duet's pair), measured and drawn once (png, pdflatex's dates pinned): (errand, groups, outcomes, its
    folder)."""
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    monkeypatch.setenv("FORCE_SOURCE_DATE", "1")
    errand, groups, outcomes = three_sets(tmp_path, ["png"], sets=("s1",))
    said, outcome = measured(errand, groups, outcomes)
    assert not outcome.failed and redrawn(outcome) >= {"view", "summary"}
    return errand, groups, outcomes, tmp_path / "run" / "statistics" / "s1" / "numbers"


def viewed(folder) -> set[str]:
    """The look's leaves some view's stamp holds (plot/figures/views.look_of), from the set's stamps.json."""
    import json
    from painter.draw.stamps import leaves
    stored = json.loads((folder / "stamps.json").read_text(encoding="utf-8"))
    return {k for job, entry in stored.items() if ":view:" in job for k in leaves(entry["look"] or {})}


def tables_of(folder) -> dict:
    return {p.name: p.stat().st_mtime_ns for p in folder.glob("*.csv")} | {"json": (folder / "statistics.json").stat().st_mtime_ns}


@pytest.mark.skipif(not TEX, reason="pdflatex and poppler's tools typeset the summary")
def test_drawing_a_house_ink_redraws_what_reads_colours_and_measures_nothing(one, monkeypatch):
    """`[stats] colours.ink` in a house style.toml: the views drawn again, and the summary that sets
    the views (its stamp holds theirs, round 44 P5.3), no table written, `colours.ink` named. The summary's own TeX is not
    typeset again: its TeX holds no ink (its preamble's colours are written in code, Issues), so its stamp is the same."""
    from plots import plot_style
    errand, groups, outcomes, folder = one
    before = tables_of(folder)
    monkeypatch.setattr(plot_style, "_house_layers", lambda: [{plot_style.STATS: {"colours": {"ink": "#ff0000"}}}])
    said, outcome = measured(errand, groups, outcomes)
    views = sum(1 for i in outcome.done if ":view:" in i)
    assert redrawn(outcome) == {"view", "summary", "page"} and tables_of(folder) == before and views
    assert said[0].startswith("stats: s1: numbers unchanged since ") and said[0].endswith(
        f"; {views} view(s) and the summary drawn again (look changed: colours.ink)")


@pytest.mark.skipif(not TEX, reason="pdflatex and poppler's tools typeset the summary")
def test_drawing_a_landscape_map_redraws_the_duets_alone_and_says_the_bridge(one):
    """Round 44 P5.2: [stats] landscape_map is the duet family's loss map; set, it is said once a pass."""
    from painter.figures.views import DUETS
    errand, groups, outcomes, folder = one
    errand.stats["landscape_map"] = "magma"
    said, outcome = measured(errand, groups, outcomes)
    duets = {i.split(":")[3] for i in set(outcome.done) - outcome.kept if ":view:" in i}
    assert redrawn(outcome) == {"view", "summary", "page"} and duets and duets <= set(DUETS)
    assert said[0].startswith("stats: [stats] landscape_map: the landscapes are the duet view's now")
    n = sum(1 for i in set(outcome.done) - outcome.kept if ":view:" in i)
    assert said[1].endswith(f"{n} view(s) and the summary drawn again (look changed: landscape.map)")


@pytest.mark.skipif(not TEX, reason="pdflatex and poppler's tools typeset the summary")
def test_a_views_own_layout_key_redraws_that_view_alone(one, monkeypatch):
    """[view.<view>] (the developer's, 2026-12-09): a [layout] key set for the duet alone draws the duet again, and the
    summary that sets it, no other view."""
    from plots import plot_style
    errand, groups, outcomes, folder = one
    monkeypatch.setattr(plot_style, "_house_layers", lambda: [{plot_style.STATS: {"view": {"duet": {"text": {"cell": 5.0}}}}}])
    _, outcome = measured(errand, groups, outcomes)
    drawn = {i.split(":")[3] for i in set(outcome.done) - outcome.kept if ":view:" in i}
    assert drawn == {"duet"} and redrawn(outcome) - {"page"} == {"view", "summary"}


def test_a_views_own_layout_names_a_view_and_layout_keys():
    """[view.<view>] names a view of the catalogue and holds [layout]'s keys alone, each checked as [layout]'s."""
    base = look.defaults("stats")
    look.check("stats", {"view": {"duet": {"marker": {"best": 10.0}}}}, "here", base)
    with pytest.raises(HeimdallError, match="no view 'dute'"):
        look.check("stats", {"view": {"dute": {"text": {"cell": 5.0}}}}, "here", base)
    with pytest.raises(HeimdallError, match="no key 'layout.colour'"):
        look.check("stats", {"view": {"duet": {"colour": 1}}}, "here", base)
    with pytest.raises(HeimdallError, match="must be 0 or more"):
        look.check("stats", {"view": {"duet": {"line": {"rule": -1.0}}}}, "here", base)


@pytest.mark.skipif(not TEX, reason="pdflatex and poppler's tools typeset the summary")
def test_drawing_a_density_retypesets_the_summary_alone(one):
    errand, groups, outcomes, folder = one
    errand.stats["summary"] = {"density": "compact"}
    said, outcome = measured(errand, groups, outcomes)
    assert redrawn(outcome) <= {"summary", "page"} and "summary" in redrawn(outcome)
    assert said[0].endswith("the summary drawn again (look changed: summary.density)")


@pytest.mark.skipif(not TEX, reason="pdflatex and poppler's tools typeset the summary")
def test_drawing_new_formats_draw_in_them_and_remove_the_old_files(one):
    errand, groups, outcomes, folder = one
    assert (folder.parent / "views" / "duet" / "a-b.png").is_file()
    errand.stats["formats"] = ["svg"]
    said, outcome = measured(errand, groups, outcomes)
    assert {"view", "summary"} <= redrawn(outcome) and "(look changed: formats)" in said[0]
    assert (folder.parent / "views" / "duet" / "a-b.svg").is_file() and not (folder.parent / "views" / "duet" / "a-b.png").exists()
    assert list((folder.parent / "summary").glob("*.svg")) and not list((folder.parent / "summary").glob("*.png"))


@pytest.mark.skipif(not TEX, reason="pdflatex and poppler's tools typeset the summary")
def test_drawing_a_statistical_key_measures_again(one):
    errand, groups, outcomes, folder = one
    errand.stats["metrics"] = ["chi2_ndf"]
    said, outcome = measured(errand, groups, outcomes)
    assert not any("unchanged" in line for line in said) and redrawn(outcome) >= {"view", "summary"}


@pytest.mark.skipif(not TEX, reason="pdflatex and poppler's tools typeset the summary")
def test_drawing_a_stop_after_two_redrawn_jobs_keeps_their_stamps_and_the_next_draws_the_rest(one, monkeypatch):
    """A stop after 2 of the jobs a look change moved: those 2 stamped; the next rerun draws the others alone."""
    from plots import plot_style
    errand, groups, outcomes, folder = one
    monkeypatch.setattr(plot_style, "_house_layers", lambda: [{plot_style.STATS: {"colours": {"ink": "#ff0000"}}}])
    _, first = measured(errand, groups, outcomes, should_stop=lambda settled: len(settled) >= 2)
    done = set(first.done) - first.kept
    assert len(done) == 2 and first.stopped
    _, second = measured(errand, groups, outcomes)
    assert not (set(second.done) - second.kept) & done and set(second.done) - second.kept
    _, third = measured(errand, groups, outcomes)
    assert third.kept == set(third.done)


# ── P5.3: --redraw ───────────────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.skipif(not TEX, reason="pdflatex and poppler's tools typeset the summary")
def test_redraw_draws_every_drawing_and_writes_no_table(one):
    """--redraw: every job drawn again, none kept, no table written; the set says so. --restat --redraw is --restat."""
    from painter.draw import pool
    from painter.draw.graph import Graph
    errand, groups, outcomes, folder = one
    before = tables_of(folder)
    said = []
    drawn, _ = measure._tables(errand, numbered(errand, groups, outcomes), said.append, redraw=True)
    outcome = pool.run(Graph(drawn.jobs), workers=1, stamps=drawn.stamps)
    drawn.finish(outcome)
    assert not outcome.kept and not outcome.failed and redrawn(outcome) == {"view", "summary", "page"}
    assert tables_of(folder) == before
    views = sum(1 for i in outcome.done if ":view:" in i)
    assert said[0].endswith(f"; {views} view(s) and the summary drawn again (--redraw)")
    said.clear()
    measure._tables(errand, numbered(errand, groups, outcomes), said.append, force=True, redraw=True)
    assert not any("unchanged" in line for line in said)          # measured, as --restat alone


# ── P5.4: every key ──────────────────────────────────────────────────────────────────────────────────────────────

#: Each key of stats' look (stats/style.toml), its changed value; a key without a row fails the test.
CHANGED = {
    "colours.ink": "#101820", "colours.muted": "#606060", "colours.gridline": "#d0d0d0", "colours.surface": "#fffff0",
    "colours.series": "#1f9e89", "colours.accent": "#aa3377", "colours.bar_above": "#2266aa", "colours.bar_below": "#dd6600",
    "colours.bar_too_big": ["#5533cc", "#ccaa00"], "colours.bar_wild": ["#ee3388", "#cc1111"],
    "page.size": [8.5, 11.0], "page.body": 7.5, "page.small": 6.0, "page.dpis": [100, 120],
    "landscape.map": "magma", "summary.density": "compact", "summary.map": "lapaz", "summary.ratio_map": "vik",
    "scale.min_spread": 0.2, "scale.kind.loss.min_spread": "2%", "scale.kind.cost.min_spread": 0.3,
    "scale.kind.share.min_spread": 0.1, "scale.kind.correlation.min_spread": 0.5, "scale.kind.value.min_spread": "5%",
    "scale.kind.loss.map": "magma", "scale.kind.cost.map": "cividis", "scale.kind.share.map": "batlow",
    "scale.kind.correlation.map": "roma", "scale.kind.value.map": "lajolla", "duet.cell": "best",
    "parallel.paths": "smooth", "parallel.field_fan": 1.2, "parallel.box": True, "parallel.nodes": "axes",
    "parallel.nodes_sorted": False, "parallel.loss_inversed": True, "duet.aspect": 1.4,                  # round 52 P3
    "sensitivity.least_share": 0.01, "distribution.look": "root", "distribution.columns": 2,           # round 52 P5
    "distribution.aspect": 1.2,                                                                    # round 52 P4
    "layout.figure_width": 8.0, "layout.panel": 2.6, "layout.row": 0.2, "layout.frame": 1.5, "layout.words": 1.1,      # round 52
    "layout.side_ratio": 2.5, "layout.print_most": 10, "layout.cell_room": [20.0, 9.0], "layout.line_width": 1.0,
    "layout.marker_size": 2.5, "layout.bar_pad": 0.08, "layout.text.cell": 6.5, "layout.text.mark": 7.5,
    "layout.plot_share": 0.55, "layout.width_most": 8.0, "layout.wrap": 4, "layout.text.title": 8.5,      # round 52 P2
    "layout.text.label": 7.5, "layout.text.tick": 6.0, "layout.text.legend": 6.0, "layout.text.note": 6.0,
    "layout.text.least": 4.5, "layout.bar_gap": 0.1, "layout.page": "letter", "layout.page_margin": 1.0,
    "layout.text.cell_marked": 5.0, "duet.mark_scale": 0.9, "profile.gridlines": False, "parallel.split": False, "layout.row_gap": 0.2,
    "consensus.legend_at": "inside", "duet.gridlines": False, "layout.text.figure": 15.0,                 # 2026-12-09
    "layout.marker.dot": 3.0, "layout.marker.point": 4.0, "layout.marker.sample": 2.5, "layout.marker.node": 5.0,
    "layout.marker.tiny": 1.0, "layout.marker.extreme": 5.0, "layout.marker.best": 12.0, "layout.marker.top_point": 8.0,
    "layout.marker.vetoed": 4.0, "layout.marker.flagged": 6.0, "layout.line.bold": 2.5, "layout.line.emphasis": 2.0,
    "layout.line.rule": 1.0, "layout.line.faint": 0.5, "layout.line.seam": 0.4, "layout.line.edge": 1.2,
    "duet.mark_room": 600.0, "duet.mark_follow": 1.0,
    "duet.side_pad": 0.3, "duet.side_min_span": 0.2, "duet.side_ticks": 6,                   # 2026-12-15
    "duet.form": "contour", "duet.levels": 6, "duet.best_lines": True,                                    # 2026-12-13
    "pareto.pairs": "top", "pareto.overview": False, "distribution.rows": 0, "distribution.figure_width": 9.0, "distribution.good_line": ":", "distribution.bad_line": "-.",
}
#: The errand's own look keys of stats, and what each sets.
ERRAND = {"landscape_map": "cividis", "summary.density": "roomy", "formats": ["png", "svg"]}
#: Keys of the summary's sections its TeX does not hold, so its stamp, summary.tex's bytes, does not move with them
#: (found by this test, pinned here): typeset.py writes a cell's ink and fill only where they differ from the look's own
#: and its frame colours in its preamble (Issues: written in code); its type sizes come from [summary] density, not
#: [page]; the bar colours are not in its TeX; this set has no ratio for ratio_map to paint.
NOT_IN_TEX = {"colours.ink", "colours.muted", "colours.gridline", "colours.surface", "colours.bar_above",
              "colours.bar_below", "colours.bar_too_big", "colours.bar_wild", "page.size", "page.body", "page.small",
              "summary.ratio_map"}


#: Keys read by a view the web page alone shows (`where = ["H"]`: distribution), so no summary sets it and only the
#: view draws again (round 52 P5).
WEB_ONLY = {"distribution.look", "distribution.columns", "distribution.aspect", "distribution.rows",
            "distribution.figure_width", "distribution.good_line", "distribution.bad_line"}


def uses() -> dict:
    from plots import statstable as table
    return {"summary": table.summary().engine.USES}


def expected(section: str, key: str, views: set[str] = frozenset()) -> set[str]:
    """The kinds a key draws again: those whose uses hold its section; a view where its stamp holds the key itself, and
    then the summary that sets it (round 44 P5.3)."""
    kinds = {kind for kind, sections in uses().items() if section in sections}
    if key in WEB_ONLY:
        return {"view"}
    if key in views:
        kinds.add("summary")
    if "summary" in kinds and key in NOT_IN_TEX and key not in views:
        kinds.discard("summary")
    return kinds | ({"page"} if "summary" in kinds or key == "page.dpis" else set()) | ({"view"} if key in views else set())


def test_every_key_draws_again_exactly_the_jobs_that_read_it(one, monkeypatch):
    """P5.4 (G-9): each leaf key of stats/style.toml, each errand look key and one stop of the duets' map (the
    landscape's, round 44 P5.2) changed in turn: exactly the jobs whose uses hold the key's section drawn again, and no
    table written."""
    from painter.draw.stamps import leaves
    from core.primitives import colormaps
    from plots import plot_style
    errand, groups, outcomes, folder = one
    assert set(leaves(look.defaults("stats"))) == set(CHANGED), "a key of stats' look without a CHANGED row"
    views = viewed(folder)
    assert {"colours.ink", "page.small", "scale.kind.value.map", "landscape.map", "duet.cell", "layout.figure_width"} <= views
    assert not views & {"colours.bar_above", "colours.accent", "summary.map", "page.size"}
    before, layer, wrong = tables_of(folder), {}, {}
    monkeypatch.setattr(plot_style, "_house_layers", lambda: [{plot_style.STATS: layer}])
    for key, value in CHANGED.items():
        section, *path, name = key.split(".")
        node = layer.setdefault(section, {})
        for part in path:                                       # a nested key: [scale.kind.loss] min_spread
            node = node.setdefault(part, {})
        node[name] = value
        _, outcome = measured(errand, groups, outcomes)
        want = expected(section, key, views)
        maybe = {"page"} if key in views and "summary" not in expected(section, key) else set()   # the PDF may not move
        if redrawn(outcome) - maybe != want - maybe:
            wrong[key] = (sorted(redrawn(outcome)), sorted(want))
    for key, value in ERRAND.items():
        if key == "summary.density":
            errand.stats["summary"] = {"density": value}
        else:
            errand.stats[key] = value
        _, outcome = measured(errand, groups, outcomes)
        want = {"landscape_map": {"view", "summary", "page"}, "summary.density": {"summary", "page"},
                "formats": {"view", "summary", "page"}}[key]
        if redrawn(outcome) != want:
            wrong[key] = (sorted(redrawn(outcome)), sorted(want))
    errand.stats["landscape_map"] = "acton"                     # a shipped map of stops (crameri's)
    measured(errand, groups, outcomes)
    real = colormaps.shipped()
    moved = {**real, "crameri": {**real["crameri"], "acton": ["#000000", *real["crameri"]["acton"][1:]]}}
    monkeypatch.setattr(colormaps, "shipped", lambda: moved)
    _, outcome = measured(errand, groups, outcomes)
    if redrawn(outcome) != {"view", "summary", "page"}:
        wrong["a stop of acton"] = (sorted(redrawn(outcome)), ["page", "summary", "view"])
    assert not wrong, wrong
    assert tables_of(folder) == before


@pytest.mark.parametrize("command", [["plot", "A/E/R1"], ["stats", "A/E/R1"]])      # run's: V697
def test_redraw_is_a_flag_of_each_command_that_measures_and_a_mode(command):
    from core.cli import parse as cli_parse
    assert cli_parse.parser().parse_args([*command, "--redraw"]).redraw is True
    assert cli_parse.parser().parse_args(command).redraw is False
    assert cli_parse.NOT_PREFERENCES["redraw"][0].startswith("a mode")



def test_redraw_with_no_stats_stage_is_refused():
    from core.cli import parse as cli_parse
    from core.cli import drawing as cli_plot
    from core.primitives.errors import HeimdallError
    with pytest.raises(HeimdallError, match="--redraw draws stats' drawings again, and this job's stages have no stats"):
        cli_plot.document_stages(cli_parse.parser().parse_args(["plot", "A/E/R1", "--redraw"]))
