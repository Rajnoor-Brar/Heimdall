"""The summary's tables and their pictures (V196, V197): what the table builders make for the documents engine
(summary_engine.summary_inputs: its tables by the preset's ids, facts, notes and method record), and how the engine's
item renderers (documents/html.py, tex.py) set them. The summary's own page and PDF are test_documents_summary's and
tests/integration/test_plot_stage.py's. The worst case is shaped like a real one (76 points in 38 page cells,
12 objects, 57-character labels), made here."""

from __future__ import annotations

import random
import re
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import pytest

matplotlib = pytest.importorskip("matplotlib")
matplotlib.use("Agg")

from documents import html as dhtml  # noqa: E402
from documents import model  # noqa: E402
from documents import tex as dtex  # noqa: E402
from core.primitives import plugins  # noqa: E402
from plots.look import resolve  # noqa: E402
from stats import metrics, ranking  # noqa: E402

FIGURES = Path(__file__).resolve().parents[2] / "framework3" / "plots" / "summary"
drawer = plugins.load(FIGURES / "summary.py", "summary")
LOOK = resolve("stats")                                 # stats' look: framework/stats/style.toml's (round 41, V544)
SCALE = drawer.scale.Scale(LOOK)
TEXT_W = 595.28 - 2 * 18 * 72 / 25.4                    # A4, 18 mm each side: the summary's text
PDFS = ("NNPDF23lo", "NNPDF23nlo", "MSTW08lo", "PDF4LHC21", "MSHT20lo_as130", "MSHT20qed_lo",
        "NNPDF40nnlo_hessian_pdfas", "MSTW08lo90cl", "MSHT20nlo_as120", "MSHT20nlo_as118", "NNPDF40MClo_as01180qed",
        "NNPDF40MCnlo_as01180qed", "NNPDF40MClo_as01180", "NNPDF40lopch_as01180", "NNPDF40lo_as01180",
        "HERAPDF20loEig", "HERAPDF20nloEig", "HERAPDF20nloVar", "HERAPDF20JetsNLOEig")


@dataclass
class Summary:
    """summary_inputs as these tests read it (round 57: the old `summary_model()` went with the report's own pipeline):
    its tables by the preset's ids, each a section here; its notes, facts and method record."""
    tables: dict
    notes: dict
    facts: list
    record: list
    heading: str = ""

    @property
    def sections(self) -> list:
        return [SimpleNamespace(key=k, items=v) for k, v in self.tables.items()]


def made(given) -> Summary:
    return Summary(given.tables, given.notes, given.facts, given.record, given.title.get("subtitle", "")) if given \
        else Summary({}, {}, [], [])


def summary(rows: list[dict], heading: str = "", st=None, values: dict | None = None) -> Summary:
    """The summary of `rows`, ranked as `st` says with the points' `values`, as statstable ranks a set before drawing it."""
    return made(drawer.engine.summary_inputs(rows, heading, ranking.rank(drawer.rows_of(rows), st, None, values)))


def numbered(document: Summary) -> dict[str, int]:
    """Each note's number, in the order the tables first name it (as documents.model.note_numbers numbers them)."""
    named = [k for s in document.sections for i in s.items for k in i.notes if k in document.notes]
    return {k: n for n, k in enumerate(dict.fromkeys(named), 1)}


def worst_rows() -> list[dict]:
    """76 points: 38 page cells (a PDF, the lepton PDF on or off) of two curves (the QED shower), 12 objects. The columns of the
    later defaults draw from their own stream, so the first ones keep their numbers."""
    draw, later = random.Random(7), random.Random(11)
    rows = []
    for pdf in PDFS:
        for lepton in ("lpdfon", "lpdfoff"):
            cell = f"{pdf}_{lepton}"
            for k in range(1, 13):
                obj = f"/ZEUS_2012_I1116258/d{k:02d}-x01-y01"
                for shower in ("on", "off"):
                    area = draw.uniform(0.5, 2.0)
                    rows.append({"page": f"{cell}/d{k:02d}", "stratum": cell, "object": obj,
                                 "curve": f"lepton QED shower {shower}", "point": f"{cell}_{shower}",
                                 "reference": "ZEUS 2012", "is_reference": False, "bins": 10, "area": area,
                                 "area_err": 0.01, "ref_area": 1.0, "cmp_area": area, "abs_area": draw.uniform(0.05, 0.4),
                                 "yield_weighted_abs_dev": draw.uniform(0.05, 0.4), "yield_ratio": area,
                                 "mean_bin_ratio": draw.uniform(0.4, 1.6), "mean_abs_ratio_dev": draw.uniform(0.1, 0.9),
                                 "chi2": 0.0, "ndf": 10, "chi2_ndf": draw.uniform(1.0, 60.0),
                                 "log_yield_ratio": draw.uniform(0.0, 0.5), "log_dev_shrunk": draw.uniform(0.0, 0.4),
                                 "tilt": draw.uniform(0.0, 0.5), "peak_pull2": draw.uniform(1.0, 80.0),
                                 "chi2_sigma": later.uniform(-1.0, 15.0), "poisson_dev": later.uniform(1.0, 20.0),
                                 "log_dev_l4": later.uniform(0.0, 0.8), "pull_autocorr": later.uniform(0.0, 1.0),
                                 "log_ratio_roughness": later.uniform(0.0, 0.8), "n_eff": later.uniform(50.0, 1e5)})
    return rows


def one_board(rows: list[dict]) -> list[dict]:
    """`rows` as a stat set's are (round 42): no cell, a page its observable; its 76 points on one leaderboard."""
    return [dict(r, stratum="", page=r["object"].rsplit("/", 1)[-1]) for r in rows]


#: Every metric the fixture has a column for: the defaults, chi2_ndf and the old columns.
LEGACY = ("yield_weighted_abs_dev", "yield_ratio", "mean_bin_ratio", "mean_abs_ratio_dev")
ALL = ranking.settings_of({"metrics": ["chi2_ndf", "log_yield_ratio", "log_dev_shrunk", "tilt", "peak_pull2", *LEGACY], "veto_loss": 10.0,
                         "head_to_head": "NNPDF23lo_lpdfon/d01-x01-y01", "detail": True})


@pytest.fixture(scope="module")
def worst():
    return summary(worst_rows(), "eic/zeus_validation/01_pythia_qed_lepton · totality", ALL)


def test_the_facts_say_each_term_as_it_is_met_and_the_pages_without_data():
    """One point, no cells, some pages compared with their first curve; and cells that do not each hold every object."""
    one = [{"page": f"d0{k}", "object": f"/A/d0{k}", "point": "p", "curve": "p", "reference": "R", "is_reference": False}
           for k in (1, 2, 3)]
    one[2]["is_reference"] = True                                       # the third page has no data: its first curve is it
    assert drawer.facts_of(one) == ["1 point, a run of the generator with one choice of settings. It is drawn on 3 pages: "
                                "3 observables (objects). Every page was measured.",
                                "Each curve is compared with the reference, R, on 2 of the 3 pages; the other 1 has no data, "
                                "and is compared with its first curve."]
    uneven = [{**r, "stratum": cell, "page": f"{cell}/{r['page']}", "point": f"{cell}{r['point']}", "is_reference": False}
              for cell, rs in (("x", one), ("y", one[:1])) for r in rs]
    assert drawer.facts_of(uneven)[0].endswith("drawn on 4 pages: 3 observables (objects) across 2 page groups (strata). "
                                           "Every page was measured.")


def test_the_facts_come_first_and_every_note_is_numbered_once_in_the_order_first_named(worst):
    document = worst
    assert document.facts == ["76 points, each a run of the generator with one choice of settings. They are drawn on 456 pages: "
                              "12 observables (objects) in each of 38 page groups (strata). Every page was measured.",
                              "Each curve is compared with the reference, ZEUS 2012, on all 456 pages."]
    assert document.record[0].key == "method-sources" and len(document.record) > 2      # the method record, a stage each
    numbers = numbered(document)
    assert list(numbers)[0] == "legend" and set(numbers) <= set(document.notes)


def test_rows_in_curve_order_are_grouped_under_their_cells():
    document = summary(worst_rows(), "", ALL)
    items = {i.key: i for s in document.sections for i in s.items}
    table = items["chi2_ndf"]
    bands = [r.label for r in table.rows if r.band]
    assert len(bands) == 38 and bands[0] == "NNPDF23lo_lpdfon"
    assert {r.label for r in table.rows if not r.band} == {"lepton QED shower on", "lepton QED shower off"}
    standings = items["leaderboard"]                     # a cell a stratum: a band each, whatever their objects (A9)
    cells = {r["stratum"] for r in worst_rows()}
    assert len([r for r in standings.rows if r.band and r.label in cells]) == 38
    assert "lepton QED shower on" in [r.label for r in standings.rows]
    flat = next(i for s in summary(one_board(worst_rows()), "", ALL).sections for i in s.items if i.key == "leaderboard")
    assert not any(r.band and r.label in cells for r in flat.rows) and len([r for r in flat.rows if not r.band]) == 76
    at = standings.headers.index("worst page (highest loss)")
    assert all(c.cells[at].align == "left" for c in standings.rows if not c.band)    # the worst page's name
    one = summary([dict(r, stratum="") for r in worst_rows() if r["stratum"] == "NNPDF23lo_lpdfon"], "", ALL)
    assert not any(r.band and r.label in cells for s in one.sections for i in s.items if isinstance(i, model.Table) for r in i.rows)


# ── page cells against curves (V198) ─────────────────────────────────────────────────────────────────

def _medians(rows: list[dict], key: str) -> dict[str, tuple[float, int]]:
    """Each point's median of `key` over its compared pages: the engine's `values`, worked out by hand."""
    import statistics
    by: dict = {}
    for r in rows:
        if not r["is_reference"] and r.get(key) == r.get(key) and r.get(key) is not None:
            by.setdefault(r["point"], []).append(float(r[key]))
    return {p: (statistics.median(v), len(v)) for p, v in by.items()}


def test_cells_against_curves_hold_each_points_median_the_longer_list_down():
    import math
    rows = worst_rows()
    document = summary(rows, "", ALL)
    items = {i.key: i for s in document.sections for i in s.items}
    keys = [i.key for i in document.tables["detail"] if i.key.startswith("yield_ratio") and not i.key.endswith("-made")]
    assert keys == ["yield_ratio-ranking", "yield_ratio-crossed", "yield_ratio"]
    crossed = items["chi2_ndf-crossed"]
    assert crossed.headers == ["lepton QED shower on", "lepton QED shower off", "rms"]   # 38 cells down, 2 across
    assert [r.label for r in crossed.rows][:2] == ["NNPDF23lo_lpdfon", "NNPDF23lo_lpdfoff"]
    assert crossed.rows[-1].label == "rms" and crossed.rows[-1].bold and len(crossed.rows) == 39
    means = _medians(rows, "chi2_ndf")
    first = crossed.rows[0]
    on, off = means["NNPDF23lo_lpdfon_on"][0], means["NNPDF23lo_lpdfon_off"][0]
    assert [c.text for c in first.cells] == [drawer.shown_value(on), drawer.shown_value(off), drawer.shown_value(math.sqrt((on * on + off * off) / 2))]
    assert [c.bold for c in first.cells[:2]] == [on <= off, off <= on]          # the best in its row
    ratio = items["yield_ratio-crossed"].rows[0].cells
    a, b = (means_ := _medians(rows, "yield_ratio"))["NNPDF23lo_lpdfon_on"][0], means_["NNPDF23lo_lpdfon_off"][0]
    assert ratio[2].text == drawer.shown_value(math.sqrt((a * a + b * b) / 2))        # a ratio's too


def test_cells_against_curves_turn_and_leave_gaps_and_are_left_out_when_nothing_crosses():
    rows = [r for r in worst_rows() if r["stratum"] in ("NNPDF23lo_lpdfon", "MSTW08lo_lpdfon")]
    many = [dict(r, curve=f"curve {k}", point=f"{r['stratum']}_{k}") for r in rows for k in range(5)]
    many = [r for r in many if not (r["stratum"] == "MSTW08lo_lpdfon" and r["curve"] == "curve 4")]
    crossed = next(i for s in summary(many, "", ALL).sections for i in s.items if i.key == "chi2_ndf-crossed")
    assert crossed.headers == ["NNPDF23lo_lpdfon", "MSTW08lo_lpdfon", "rms"]  # 5 curves down, 2 cells across
    assert [r.label for r in crossed.rows] == [f"curve {k}" for k in range(5)] + ["rms"]
    assert crossed.rows[4].cells[1].text == "–" and crossed.rows[4].cells[0].text != "–"   # no such point
    one_cell = [r for r in worst_rows() if r["stratum"] == "NNPDF23lo_lpdfon"]
    alone = [dict(r, curve=f"{r['stratum']} {r['curve']}") for r in worst_rows()[:96]]     # no curve in two cells
    for case in (one_cell, alone):
        assert not any(i.key.endswith("-crossed") for s in summary(case, "", ALL).sections for i in s.items)


# ── summary.html (V199) ──────────────────────────────────────────────────────────────────────────────

def page_of(document) -> tuple[str, dict]:
    """The document's items as the engine's page sets them (documents/html.py), and what is in them: ids, local links,
    other references, each item's <tbody> count."""
    from html.parser import HTMLParser
    numbers = numbered(document)
    text = "\n".join(line for s in document.sections for i in s.items for line in dhtml._item(i, numbers, SCALE))
    found = {"ids": set(), "links": [], "others": [], "bodies": {}, "pins": set()}

    class Reader(HTMLParser):
        item = None

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if "id" in attrs:
                found["ids"].add(attrs["id"])
                if tag == "figure":
                    Reader.item = attrs["id"]
            for name in ("href", "src"):
                if name in attrs:
                    (found["links"] if attrs[name].startswith("#") else found["others"]).append(attrs[name])
            if tag == "tbody":
                found["bodies"][Reader.item] = found["bodies"].get(Reader.item, 0) + 1
            if tag == "tr" and "pin" in (attrs.get("class") or ""):
                found["pins"].add(Reader.item)
    Reader().feed(text)
    return text, found


def test_the_page_holds_every_item_its_links_are_its_notes_and_it_needs_nothing_else(worst):
    document = worst
    text, found = page_of(document)
    for section in document.sections:
        assert all(dhtml.anchor("i", i.key) in found["ids"] for i in section.items)
    numbers = numbered(document)
    assert found["links"] and {link[1:] for link in found["links"]} <= {f"note-{n}" for n in numbers.values()}  # to its notes
    assert found["others"] == [] and "http" not in text and "<script" not in text      # self-contained
    assert found["bodies"]["i-chi2_ndf"] == 38                                   # a <tbody> a cell's band
    assert found["pins"] == {f"i-{k}-crossed" for k in ALL.metrics}              # the mean row stays last


def test_the_page_escapes_its_text_and_reads_mathtext():
    table = model.Table("t", "A <b> & title", ["$\\chi^{2}$/ndf", "x_{1}"],
                        [model.Row("<script>alert(1)</script> & co", [model.Cell("1.5"), model.Cell("<2")])])
    text, _ = page_of(Summary({"s": [table]}, {"n": "x < y"}, ["4 < 5"], []))
    assert "<script>alert" not in text and "&lt;script&gt;alert(1)&lt;/script&gt; &amp; co" in text
    assert "A &lt;b&gt; &amp; title" in text and "&lt;2" in text
    assert dhtml.text_of("$\\chi^{2}$/ndf") == "χ<sup>2</sup>/ndf"
    assert dhtml.text_of("$p_{T}$ [GeV]") == "p<sub>T</sub> [GeV]"
    assert dhtml.text_of("costs $5") == "costs $5"                              # a lone dollar is a dollar


def test_the_summary_writes_its_page_whatever_the_formats(scratch):
    rows = [r for r in worst_rows() if r["stratum"] in ("NNPDF23lo_lpdfon", "NNPDF23lo_lpdfoff")]
    made = drawer.summary_of(rows, scratch / "html" / "summary", ["png"], "a · b", ranking.rank(rows, ALL), look=LOOK)
    assert scratch / "html" / "summary.html" in made and not (scratch / "html" / "summary.pdf").exists()
    assert "<title>Statistics: a · b</title>" in (scratch / "html" / "summary.html").read_text(encoding="utf-8")


def test_the_sets_index_links_each_sets_statistics(scratch):
    from plots import plot
    run = scratch / "indexed"
    for folder in ("plots/totality", "plots/pdfs", "statistics/totality/numbers"):   # round 53: a set's numbers/
        (run / folder).mkdir(parents=True, exist_ok=True)
    for page in ("plots/totality/index.html", "plots/pdfs/index.html", "statistics/totality/summary.html"):
        (run / page).write_text("<html></html>", encoding="utf-8")
    index = plot.write_sets_index(run / "plots", "a run").read_text(encoding="utf-8")
    assert '<a href="totality/index.html">pages</a>' in index                  # round 24: a set's own index.html
    assert '<a href="../statistics/totality/summary.html">statistics</a>' in index
    assert "../statistics/pdfs/" not in index                                   # no summary there: no link


def test_a_bar_far_beyond_the_rest_is_cut_in_the_summarys_tables():
    """V205: a curve gone wild (Sherpa with one PDF: σ 10⁹ times the rest, a mean ratio of −3.8·10⁸): its bar is cut at
    the track's end, its value said (the per-page bar graphs that drew it too are gone, round 50)."""
    assert SCALE.reach([0.3, 0.8, 0.5, 0.2, 3.8e8]) == 0.8 and SCALE.reach([1.0, 30.0]) == 30.0
    assert SCALE.reach([0.0, 0.0, 5.0]) == 5.0 and SCALE.reach([]) == 0.0
    shown = model.Ranking("r", "mean ratio", [f"p{i}" for i in range(7)], [0.9, 1.1, 0.8, 1.2, 0.95, 1.05, -3.8e8],
                            base=1.0)
    typeset = dtex.ranking(shown, {}, SCALE, dtex.tex, TEXT_W)
    assert any(line.endswith(r"& -3.8e+08 «\\") and r"\rule{95.00bp}" in line for line in typeset)   # cut at the track's end
    page = "".join(dhtml._item(shown, {}, SCALE))
    assert "-3.8e+08 «" in page and f"background:{SCALE.colours['bar_wild'][1]}" in page


def test_a_bar_is_blue_or_orange_by_its_side_violet_or_golden_when_cut_pink_or_red_when_absurd():
    """The user, 2026-10-26: "blue, indigo/violet, pink for positive; orange, golden yellow, red for negative"."""
    values = [0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 0.95, -0.5, 40.0, -40.0, 2e7, -2e7, float("inf")]
    colours = [SCALE.colour_of(v, SCALE.reach(values), SCALE.absurd_from(values)) for v in values]
    big, wild = SCALE.colours["bar_too_big"], SCALE.colours["bar_wild"]
    assert colours == [SCALE.ABOVE] * 10 + [SCALE.BELOW, big[0], big[1], wild[0], wild[1], wild[0]]


# ── scored by category (stats-backend phase 6) ───────────────────────────────────────────────────────

def keys_of(document):
    return {s.key: [i.key for i in s.items] for s in document.sections}


def item_of(document, key: str):
    return next(i for s in document.sections for i in s.items if i.key == key)


def made_by(document, key: str) -> str:
    """The "Made by" under the item `key`, as one text."""
    return " ".join(line[1] for line in item_of(document, f"{key}-made").lines)


def shown_keys(document):
    """Each section's item keys, its "Made by" texts left out."""
    return {s.key: [i.key for i in s.items if not i.key.endswith("-made")] for s in document.sections}


def test_the_default_summary_is_the_leaderboard_then_a_section_per_category_with_a_metric_on():
    document = summary(worst_rows(), "", ranking.settings_of())
    keys = shown_keys(document)
    assert list(keys) == ["leaderboard", "pages", "category-compatibility", "category-normalisation", "category-accuracy",
                          "category-trend", "category-defects"]                # the nine defaults; no similarity, no quality
    assert keys["leaderboard"] == ["leaderboard", "metric-values"]
    for category in ("compatibility", "normalisation", "accuracy", "trend", "defects"):
        assert keys[f"category-{category}"] == [f"category-{category}-asks", f"category-{category}-ranking"]    # no detail by default
    assert not any(k.endswith("-crossed") for items in keys.values() for k in items)
    standings = item_of(document, "leaderboard")
    assert "gate" not in standings.headers and "dominated" not in standings.headers
    assert not any(s.key == "head-to-head" for s in document.sections)         # only when asked


def test_the_leaderboard_is_the_engines_losses_and_gate_and_dominated_columns_follow_the_settings():
    st = ranking.settings_of({"veto_loss": 0.5, "dominated": True})
    rows = worst_rows()
    document = summary(rows, "", st)
    standings = item_of(document, "leaderboard")
    assert "gate" in standings.headers and standings.headers[-1] == "dominated"
    first = next(r for r in standings.rows if not r.band)
    best = ranking.rank(rows, st).points[0]                                       # the engine's first, vetoed or not
    assert first.cells[standings.headers.index("loss ↓0")].text == drawer.shown_value(best.loss)
    assert first.cells[standings.headers.index("worst page (highest loss)")].text == best.worst_page.rsplit("/", 1)[-1]
    assert first.cells[standings.headers.index("gate")].text == best.gate_reason


def test_a_categorys_section_says_what_it_asks_and_each_metric_what_it_is_and_how_it_is_scored():
    from stats import metrics
    document = summary(worst_rows(), "", ranking.settings_of({"thresholds": {"log_yield_ratio": [0.1, 0.5]}}))
    assert document.notes["category-accuracy"].startswith("Shape accuracy, bin by bin. ")
    assert document.notes["stat-chi2_sigma"] == metrics.describe("chi2_sigma")
    asks = [line[1] for line in item_of(document, "category-normalisation-asks").lines]
    assert asks[0] == metrics.QUESTIONS["normalisation"]
    assert asks[1].startswith("log_yield_ratio: ↓0 Lower the Better, and never below 0. ")
    assert "Costs 0 at 0.1 or less, 1 at 0.5, and grows more slowly beyond (see Cost of a metric)." in asks[1]  # the setting's
    assert "pulls that alternate sign from bin to bin: a sign of a binning or correlation defect" in metrics.describe("pull_autocorr")
    assert "Costs 0 at |m| of 0.35 or less, 1 at 0.8" in metrics.describe("pull_autocorr")
    assert "Costs 0 at 1000 or more, 1 at 100, and grows more slowly below" in metrics.describe("n_eff")
    ranked = item_of(document, "category-accuracy-ranking")
    assert ranked.notes == ("legend", "category-accuracy")


def test_a_head_to_head_is_played_for_the_pages_asked_and_counts_no_wins():
    rows = worst_rows()
    one = summary(rows, "", ranking.settings_of({"head_to_head": "NNPDF23lo_lpdfon/d01-x01-y01"}))
    section = next(s for s in one.sections if s.key == "head-to-head")
    table, made = section.items
    assert made.key == "head-to-head-1-made" and "head_to_head: NNPDF23lo_lpdfon/d01-x01-y01 ([ranking])." in made.lines[0][1]
    assert table.headers == ["lepton QED shower on", "lepton QED shower off", "loss ↓0"]
    on, off = table.rows[0].cells, table.rows[1].cells
    assert on[0].text == "–" and off[1].text == "–"
    assert float(on[1].text) == pytest.approx(-float(off[0].text))              # the pair, seen from each side
    every = summary(rows, "", ranking.settings_of({"head_to_head": "all"}))
    matches = next(s for s in every.sections if s.key == "head-to-head").items
    assert len([i for i in matches if isinstance(i, model.Table)]) == 12 * 38
    none = summary(rows, "", ranking.settings_of({"head_to_head": "nowhere/d99"}))
    assert not any(s.key == "head-to-head" for s in none.sections)


def test_each_metric_has_its_detail_in_its_categorys_order_with_detail_or_when_named():
    """Each metric's own tables are the appendix's (round 43: `detail`), in its category's order."""
    document = summary(worst_rows(), "", ranking.settings_of({"detail": True}))
    pairs = {"compatibility": ("chi2_sigma", "poisson_dev"), "normalisation": ("log_yield_ratio",),
             "accuracy": ("log_dev_shrunk", "log_dev_l4"), "trend": ("tilt", "pull_autocorr"),
             "defects": ("peak_pull2", "log_ratio_roughness")}                  # 02's pairs
    detail = shown_keys(document)["detail"]
    assert detail == [k for ms in pairs.values() for m in ms for k in (f"{m}-ranking", f"{m}-crossed", m)]
    assert [k for k in shown_keys(document) if k.startswith("category-")] == [f"category-{c}" for c in pairs]
    alone = shown_keys(summary_detail(["chi2_ndf"]))["detail"]                   # named and not scored: its column's tables
    assert alone[-3:] == ["chi2_ndf-ranking", "chi2_ndf-crossed", "chi2_ndf"]
    named = summary_detail(["tilt"])
    assert {k.split("-")[0] for k in shown_keys(named)["detail"]} == {"tilt"}    # the one named alone
    assert "detail: off (default)." in " ".join(line[1] for line in item_of(named, "tilt-crossed-made").lines)


def summary_detail(metrics_named):
    rows = worst_rows()
    return made(drawer.engine.summary_inputs(rows, "", ranking.rank(drawer.rows_of(rows), ranking.settings_of()), metrics_named))


def test_a_table_past_bad_still_tells_its_worst_from_its_next():
    document = summary(worst_rows(), "", ranking.settings_of({"metrics": ["chi2_ndf"], "detail": True}))
    table = next(i for s in document.sections for i in s.items if i.key == "chi2_ndf")
    fills = {SCALE.paint(c.fill) for r in table.rows if not r.band for c in r.cells[:-1]}
    assert len(fills) > 5                                                        # not one dark block


def test_a_metric_off_or_without_numbers_has_no_section():
    rows = [{k: v for k, v in r.items() if k not in ("tilt", "pull_autocorr")} for r in worst_rows()]
    document = summary(rows, "", ranking.settings_of())
    assert "category-trend" not in keys_of(document)
    assert summary([], "", ranking.settings_of()).sections == []


def test_a_curve_with_an_infinite_number_is_drawn_not_a_crash(scratch):
    rows = [r for r in worst_rows() if r["page"] == "NNPDF23lo_lpdfon/d01"]
    rows = [dict(rows[0], chi2_ndf=float("inf")), dict(rows[1])]
    st = ranking.settings_of({"metrics": ["chi2_ndf", "log_yield_ratio"], "head_to_head": "all"})
    made = drawer.summary_of(rows, scratch / "inf" / "summary", ["png"], "inf", ranking.rank(rows, st), look=LOOK)
    assert made
    document = summary(rows, "", st)
    standings = next(i for s in document.sections for i in s.items if i.key == "leaderboard")
    assert "∞" in [c.text for r in standings.rows for c in r.cells]
    match = next(s for s in document.sections if s.key == "head-to-head").items[0]
    assert match.rows[0].cells[1].text == "+∞" and match.rows[1].cells[0].text == "−∞"
    text, _ = page_of(document)
    assert "background:#nan" not in text.lower() and "nan," not in text.lower().replace("isnan", "")


def worst_axes() -> dict:
    return {f"{pdf}_{lepton}_{shower}": {"pdf": pdf, "lepton": lepton, "shower": shower}
            for pdf in PDFS for lepton in ("lpdfon", "lpdfoff") for shower in ("on", "off")}


def test_marginals_and_a_baseline_are_sections_when_the_points_axes_are_known():
    rows, axes = worst_rows(), worst_axes()
    st = ranking.settings_of({"baseline": {"shower": "on"}})
    document = summary(rows, "", st, axes)
    keys = shown_keys(document)
    assert keys["marginals"] == ["marginal-headlines", "marginal-pdf", "key-metrics-pdf", "marginal-lepton",
                                  "key-metrics-lepton", "marginal-shower", "key-metrics-shower"]
    assert keys["best-by-value"] == ["best-pdf", "best-lepton", "best-shower"]     # its own table (round 43)
    assert keys["baseline"] == ["baseline"]
    assert list(keys)[:3] == ["leaderboard", "marginals", "best-by-value"] and list(keys)[-1] == "baseline"
    pdf = item_of(document, "marginal-pdf")
    assert pdf.subtitle == "Each value against its peers: the points equal to it in every other varied quantity. Below 1 is better."
    assert pdf.headers[:2] == ["× vs peers ↓", "± standard error"] and len([r for r in pdf.rows]) == len(PDFS)
    assert {r.cells[pdf.headers.index("peer groups")].text for r in pdf.rows} == {"4"}      # lepton × shower: four strata a PDF
    base = next(i for s in document.sections for i in s.items if i.key == "baseline")
    assert base.headers[:3] == ["loss ↓0", "baseline ↓0", "Δloss ↓"] and len(base.headers) == 3 + 12
    assert sum(1 for r in base.rows if not r.band and r.label.endswith("(baseline)")) == 38     # the "on" points are their own
    assert "baseline" in document.notes
    headlines = [line[1] for line in item_of(document, "marginal-headlines").lines]
    assert [h.split(":")[0] for h in headlines] == ["pdf", "lepton", "shower"]          # a headline a quantity, above the tables
    none = summary(rows, "", st, {})
    assert "marginals" not in keys_of(none) and "baseline" not in keys_of(none)          # no axes known: no sections


def test_a_marginal_with_no_peer_group_says_what_it_cannot_be_separated_from():
    """The shower on only with the lepton PDF on: no point has a peer, so its title and note say the quantities it is tied to."""
    kept = {"NNPDF23lo_lpdfon_on", "NNPDF23lo_lpdfoff_off", "MSTW08lo_lpdfon_on", "MSTW08lo_lpdfoff_off"}
    rows = [r for r in worst_rows() if r["point"] in kept]
    document = summary(rows, "", ranking.settings_of({"by": ["shower"]}), {p: v for p, v in worst_axes().items() if p in kept})
    shower = item_of(document, "marginal-shower")
    assert (shower.title, shower.subtitle) == ("By shower", "cannot be separated from pdf, lepton")
    note = document.notes["confounded-shower"]
    assert note.startswith("Cannot be separated from pdf, lepton: lepton = lpdfon only with shower = on") and "onfounded" not in note


def test_a_confounded_marginal_says_so_and_an_unmatched_point_is_listed():
    rows, axes = worst_rows(), worst_axes()
    rows = [r for r in rows if r["point"] != "NNPDF23lo_lpdfon_on"]
    st = ranking.settings_of({"by": ["shower"], "baseline": {"shower": "on"}})
    document = summary(rows, "", st, axes)
    assert shown_keys(document)["marginals"] == ["marginal-headlines", "marginal-shower", "key-metrics-shower"]
    assert shown_keys(document)["best-by-value"] == ["best-pdf", "best-lepton", "best-shower"]     # every quantity
    shower = item_of(document, "marginal-shower")
    unmatched = {r.label: r.cells[shower.headers.index("groups with no peer")].text for r in shower.rows}
    assert unmatched == {"on": "0", "off": "1"}                                   # NNPDF23lo_lpdfon holds its "off" point alone
    assert item_of(document, "marginal-headlines").lines[0][1].startswith("shower: ")
    assert "NNPDF23lo_lpdfon_off" in document.notes["unmatched"] and "no point equal to it" in document.notes["unmatched"]
    with pytest.raises(Exception, match="not a quantity"):
        summary(rows, "", ranking.settings_of({"by": "beams"}), axes)


def test_a_category_ranking_speaks_of_the_vetoed_only_when_a_point_is():
    rows = [dict(r, peak_bin_ratio=0.0, yield_sign=0.0) for r in worst_rows()]
    plain = summary(rows, "", ranking.settings_of())
    assert all(i.subtitle == "" for s in plain.sections for i in s.items if i.key.endswith("-ranking") and s.key.startswith("category-"))
    best = ranking.rank(drawer.rows_of(rows), ranking.settings_of()).points[0].point
    broken = [dict(r, yield_sign=1.0) if r["point"] == best and not r["is_reference"] else r for r in rows]
    gated = summary(broken, "", ranking.settings_of({"gates": True}))
    assert item_of(gated, "category-compatibility-ranking").subtitle == "the vetoed last, whatever their cost"


def test_a_vetoed_point_is_last_in_the_leaderboard_unnumbered_under_a_rule_and_its_gate_says_why():
    rows = [dict(r, peak_bin_ratio=0.0, yield_sign=0.0) for r in one_board(worst_rows())]
    st = ranking.settings_of({"gates": True})
    best = ranking.rank(drawer.rows_of(rows), st).points[0].point
    rows = [dict(r, yield_sign=1.0) if r["point"] == best and not r["is_reference"] else r for r in rows]
    document = summary(rows, "", st)
    standings = item_of(document, "leaderboard")
    shown = [r for r in standings.rows if r.only != "pdf"]                       # the web page's rows: every one
    rule, last = shown[-2:]
    assert rule.band and rule.label == "vetoed" and not last.band
    assert last.label == drawer.point_labels(rows)[best] and last.cells[standings.headers.index("rank")].text == ""
    assert last.cells[standings.headers.index("gate")].text == "a yield of zero or less on 12 of 12 pages"
    assert shown[1].cells[standings.headers.index("rank")].text == "1"            # the first passing point: rank 1
    for values in (item_of(document, "metric-values"),):                          # its values, in the same order
        assert [r.label for r in values.rows] == [r.label for r in standings.rows]


# ── the document as the report reads it (grand-ranking 5.1) ───────────────────────────────────────────────

FULL = ranking.settings_of({"baseline": {"shower": "on"}, "head_to_head": "NNPDF23lo_lpdfon/d01-x01-y01"})


@pytest.fixture(scope="module")
def full():
    rows, axes = worst_rows(), worst_axes()
    return summary(rows, "", FULL, axes), ranking.rank(drawer.rows_of(rows), FULL, None, axes)


def test_the_tables_are_the_presets_ids_and_the_record_holds_every_line(full):
    import math
    document, ranked = full
    assert [s.key for s in document.sections] == ["leaderboard", "marginals", "best-by-value", "pages", "category-compatibility",
                                                  "category-normalisation", "category-accuracy", "category-trend",
                                                  "category-defects", "baseline", "head-to-head"]
    record = [line for stage in document.record for line in stage.lines]
    assert record[0][1] == ranking.SOURCES and record[0][1].startswith("Where each choice below comes from: (default) ")
    assert all(line[1].startswith(line[3]) for line in record if isinstance(line[3], str))      # a lead, set bold
    assert [t.title for t in document.record[1:]] == [ranking.Method.TITLES[s] for s in ranking.Method.STAGES
                                                       if getattr(ranked.method, s)]
    said = [line[1] for line in record]
    assert all(line in said for line in ranked.method.lines())                   # the whole record, every line
    worked = next(line for line in said if line.startswith("Worked: "))
    z, c = (float(re.search(rf"→ {k} (-?\d+(?:\.\d+)?(?:e[-+]?\d+)?)", worked).group(1)) for k in ("z", "c"))
    assert c == pytest.approx(math.log2(1 + z), rel=2e-2) and "value " in worked    # value → z → c, from one real row


def test_every_table_has_its_made_by_under_it_and_the_legend_as_its_first_note(full):
    document, _ = full
    seen = 0
    for section in document.sections:
        for k, item in enumerate(section.items):
            if isinstance(item, (model.Table, model.Ranking)):
                after = section.items[k + 1]
                assert after.key == f"{item.key}-made" and after.aside and after.title == "Made by" and after.lines, item.key
                assert item.notes[0] == "legend", item.key
                seen += 1
    assert seen > 10 and document.notes["legend"] == (
        "↓0 Lower the Better, and never below 0 · ↓ Lower the Better, with no floor · ↑ Higher the Better · →1 Target One: "
        "closest to 1 · →0 Target Zero: closest to 0, either side · ○ Descriptor: shown, never scored.")
    assert set(drawer.POLARITY) == {glyph for glyph, *_ in metrics.FORMS.values()}             # a form, its words
    board = next(i for s in document.sections for i in s.items if i.key == "leaderboard")
    assert board.subtitle == ("Shading: the darker a cell, the higher its cost. The palest is a value inside its good threshold; "
                              "the darkest is a value at its bad threshold, or the table's worst value if that is further.")


def test_the_leaderboard_is_one_without_strata_else_banded_a_stratum_each_and_made_by_says_which():
    rows = one_board(worst_rows())
    flat = summary(rows, "", ranking.settings_of())
    board = item_of(flat, "leaderboard")
    assert all(r.only == "pdf" for r in board.rows if r.band)                    # no cell's band: one order
    assert "boards: one (table). one leaderboard" in made_by(flat, "leaderboard")
    ranks = [str(p.rank) for p in ranking.rank(drawer.rows_of(rows), ranking.settings_of()).points]
    assert [r.cells[0].text for r in board.rows if not r.band] == ranks and ranks[0] == "1"     # the engine's ranks, ties shared
    banded = summary(worst_rows(), "", ranking.settings_of())                    # 38 cells, the same objects: 38 boards
    board = item_of(banded, "leaderboard")
    bands = [r.label for r in board.rows if r.band and r.only != "pdf"]
    assert bands[:2] == ["NNPDF23lo_lpdfon", "NNPDF23lo_lpdfoff"] and len(bands) == 38
    assert "boards: a stratum each (table). a leaderboard each of 38 strata" in made_by(banded, "leaderboard")


def test_the_leaderboard_holds_every_cell_s_points_when_two_cells_name_a_point_alike():
    rows = [dict(r, point=r["curve"]) for r in worst_rows()]                       # "lepton QED shower on" in every cell
    board = item_of(summary(rows, "", ranking.settings_of()), "leaderboard")
    ranked = ranking.rank(drawer.rows_of(rows), ranking.settings_of()).points
    assert len(ranked) == 76 and len([r for r in board.rows if not r.band]) == 76


def test_a_setting_off_its_default_is_said_with_its_source_under_the_leaderboard():
    assert "Loss of a point: median ([ranking]). Its pages' losses averaged by over_objects = median" in made_by(
        summary(worst_rows(), "", ranking.settings_of({"over_objects": "median"})), "leaderboard")
    assert "Loss of a point (default)." in made_by(summary(worst_rows(), "", ranking.settings_of()), "leaderboard")


#: The default metrics the fixture's table has a column for: it was written before the integrity columns.
HAVE = [n for n in drawer.default_names() if n not in ("peak_bin_ratio", "yield_sign")]


def test_no_title_says_lower_is_better_and_each_number_column_carries_its_glyph(full):
    from stats import metrics
    document, _ = full
    for item in [i for s in document.sections for i in s.items] + document.record:
        assert "lower is better" not in item.title + getattr(item, "subtitle", ""), item.key
    board = item_of(document, "leaderboard")
    assert board.headers[:8] == ["rank", "pdf", "lepton", "shower", "loss ↓0", "worst page (highest loss)",
                                 "its loss ↓0", "Statistical compatibility ↓0"]
    assert board.headers[-1] == "n_eff ↑"
    values = item_of(document, "metric-values")
    assert values.headers == [f"{n} {metrics.glyph(metrics.REGISTRY[n])}" for n in HAVE]
    assert next(r for r in board.rows if not r.band).cells[1].text in PDFS          # the quantity's value, as given


def test_the_metric_values_are_each_points_median_over_its_pages_in_the_leaderboards_order():
    rows, st = worst_rows(), ranking.settings_of()
    document = summary(rows, "", st)
    board, values = item_of(document, "leaderboard"), item_of(document, "metric-values")
    assert [r.label for r in values.rows] == [r.label for r in board.rows]
    first = ranking.rank(drawer.rows_of(rows), st).points[0]
    row = next(r for r in values.rows if not r.band)
    assert [c.text for c in row.cells] == [drawer.shown_value(first.values[n]) for n in HAVE]
    assert "Metric values (default). Beside each point's loss" in made_by(document, "metric-values")


def test_a_made_by_sets_the_notes_symbols_as_maths_as_the_method_section_does():
    said = model.Text("x-made", "Made by", [("", "its value is 1 + (σ/σ_ref)², p97 3.0", "", False)], aside=True)
    (line,) = [l for l in dtex.text(said, {}, dtex.tex) if "p97" in l]
    assert r"$\sigma_{\mathrm{ref}}$" in line and r"\_ref" not in line


def test_the_pdf_holds_the_first_25_points_and_every_vetoed_one_and_says_how_many_more_the_page_holds():
    document = summary(one_board(worst_rows()), "", ranking.settings_of())
    board = item_of(document, "leaderboard")
    assert sum(1 for r in board.rows if r.only == "html") == 76 - 25
    (more,) = [r for r in board.rows if r.only == "pdf"]
    assert more.band and more.label == "51 more points in the HTML page and heimdall u-res rank --json"
    lines = dtex.table(board, {}, SCALE, dtex.tex, TEXT_W)
    first = lines[:lines.index("\\end{hdTable}")]                                 # the PDF's first column block
    shown = [r for r in board.rows if not r.band and r.only != "html"]
    assert len(shown) == 25 and sum(1 for line in first if any(line.startswith(dtex.tex(r.label) + " & ")
                                                                 for r in shown)) == 25
    assert any(dtex.tex(more.label) in line for line in first)
    text, _ = page_of(document)
    assert "51 more points" not in text                                          # the web page holds them all


def test_under_each_marginal_its_key_metrics_the_median_of_each_points_median_over_its_pages():
    """Three points over two pages, two values of `pdf`: a cell is the median over the value's points of each point's own
    median over its pages, worked here by hand; shaded by cost; its "Made by" the record's sentence."""
    given = {("a1", 1): 0.1, ("a1", 2): 0.3, ("a2", 1): 0.5, ("a2", 2): 0.9, ("b1", 1): 2.0, ("b1", 2): 4.0}
    rows = []
    for (point, page), tilt in given.items():
        rows.append({"page": f"c/d0{page}", "stratum": "c", "object": f"/A/d0{page}-x01-y01", "curve": point, "point": point,
                     "reference": "data", "is_reference": False, "bins": 10, "tilt": tilt, "log_yield_ratio": 1.0 + tilt})
    values = {"a1": {"pdf": "a", "gen": "x"}, "a2": {"pdf": "a", "gen": "y"}, "b1": {"pdf": "b", "gen": "x"}}
    document = summary(rows, "", ranking.settings_of({"metrics": ["tilt", "log_yield_ratio"]}), values)
    table = item_of(document, "key-metrics-pdf")
    assert table.headers == item_of(document, "metric-values").headers == ["log_yield_ratio ↓0", "tilt ↓0"]   # its columns
    cells = {r.label: [c.text for c in r.cells] for r in table.rows}
    # a1: median(0.1, 0.3) = 0.2; a2: median(0.5, 0.9) = 0.7; value a: median(0.2, 0.7) = 0.45; b: median(2, 4) = 3
    assert cells["a"][1] == drawer.shown_value(0.45) and cells["b"][1] == drawer.shown_value(3.0)
    assert cells["a"][0] == drawer.shown_value(1.45) and cells["b"][0] == drawer.shown_value(4.0)
    fills = {r.label: r.cells[1].fill for r in table.rows}
    assert fills["a"] != fills["b"]                                            # shaded by cost
    said = made_by(document, "key-metrics-pdf")
    assert "the median over this value's points of each point's median over its pages; a plain level" in said
    assert "tilt: Lower the Better · floor 0" in said and "strata of" not in said
    assert "key metrics" not in made_by(document, "marginal-pdf")
