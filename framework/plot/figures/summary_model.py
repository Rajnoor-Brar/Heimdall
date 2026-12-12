"""The summary as a document (V174, V196): `summary_model` builds it as document.py's model, `summary_of` writes it, its
web page and its LaTeX typeset by typeset.py (see summary.py's docstring for what it holds). Cut from bars.py (round 26 A.2);
summary.py loads it.
"""

from __future__ import annotations

import math
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable

from runner import plugins
from runner.errors import HeimdallError
from stats import metrics as M
from stats import ranking as S

document = plugins.load(Path(__file__).with_name("document.py"), "document")
webpage = plugins.load(Path(__file__).with_name("webpage.py"), "webpage")
typeset = plugins.load(Path(__file__).with_name("typeset.py"), "typeset")
layout = plugins.load(Path(__file__).with_name("layout.py"), "layout")
tables = plugins.load(Path(__file__).with_name("summary_tables.py"), "summary_tables")
is_finite, latex_label, shown_value, number_or_none = (tables.is_finite, tables.latex_label, tables.shown_value,
                                                       tables.number_or_none)
(COMPARED, SHADING, rows_of, point_labels) = (tables.COMPARED, tables.SHADING, tables.rows_of, tables.point_labels)
(_crossed, _fraction, _natural, _notes_of, _parts, _ranking, _shade, _table, _table_of, _toward) = (
    tables._crossed, tables._fraction, tables._natural, tables._notes_of, tables._parts, tables._ranking, tables._shade,
    tables._table, tables._table_of, tables._toward)

INK, MUTED, SURFACE = document.INK, document.MUTED, document.SURFACE        # Paints: the renderer's look paints them


# ── the leaderboard: ranked by stats/ranking.py ────────────────────────────────────────────────────────────

METHOD = "How the numbers are made"                 # the record's title, a report's too (its METHOD_TITLE)
#: The polarity legend, every table's first note: a glyph a way of being better (stats/metrics.py's FORMS, each its words).
POLARITY = {"↓0": "Lower the Better, and never below 0", "↓": "Lower the Better, with no floor", "↑": "Higher the Better",
            "→1": "Target One: closest to 1", "→0": "Target Zero: closest to 0, either side", "○": "Descriptor: shown, never scored"}
LEGEND = " · ".join(f"{glyph} {POLARITY[glyph]}" for glyph, *_ in M.FORMS.values()) + "."
LOWER = "↓"                       # a ratio, a difference: lower is better (a metric says its own, _glyph)
LOSS = "↓0"                       # a loss, a cost: lower is better, and never below 0
CUT_AT = 25                       # the PDF's leaderboard: its first 25 points and every vetoed one; the HTML holds all


def _glyph(name: str) -> str:
    return M.glyph(M.REGISTRY[name])


def metrics_on(rows: list[dict], st) -> list[str]:
    """The metrics on that the rows have a number for, grouped by category in the registry's order."""
    have = [n for n in st.metrics if any(number_or_none(r.get(n)) is not None for r in rows)]
    categories = list(M.CATEGORIES)
    named = list(st.metrics)
    return sorted(have, key=lambda n: (categories.index(M.REGISTRY[n].category), named.index(n)))


def _made(item, lines: list[str]) -> list:
    """`item` and the "Made by" under it: the record's sentences that shaped its numbers."""
    return [item, document.Text(f"{item.key}-made", "Made by", [("", line, "", False) for line in lines], aside=True)]


def _shown_points(rows: list[dict], ranked) -> tuple[list, bool]:
    """The ranked points these rows hold, in the engine's order, and whether they are banded by stratum (the engine ranks a stratum
    apart, and there are two strata or more)."""
    held = {(r["point"], r.get("stratum") or "") for r in rows}             # a point is its name in its stratum
    shown = [s for s in ranked.points if (s.point, s.stratum) in held]
    return shown, not ranked.flat and len({s.stratum for s in shown}) > 1 and all(s.stratum for s in shown)


def _ranked_rows(shown: list, banded: bool, cells_of, label_of) -> list:
    """A row a point in the engine's order: a band a stratum when banded; a rule (a band) over the vetoed; past the first CUT_AT
    passing points, rows the web page alone holds, and in the PDF a band that says how many."""
    out, stratum, rule, passing, at = [], None, False, 0, None
    for s in shown:
        if banded and s.stratum != stratum:
            stratum, rule = s.stratum, False
            out.append(document.Row(stratum, band=True))
        if s.vetoed and not rule:
            rule = True
            out.append(document.Row(f"{stratum} · vetoed" if banded else "vetoed", band=True))
        only = ""
        if not s.vetoed:
            passing += 1
            only = "html" if passing > CUT_AT else ""
            at = len(out) + 1 if passing == CUT_AT else at
        out.append(document.Row(label_of(s), [document.Cell(*c) for c in cells_of(s)], only=only))
    for i, row in enumerate(out):                         # a band whose rows are all the web page's is the web page's
        if row.band:
            end = next((j for j in range(i + 1, len(out)) if out[j].band), len(out))
            if end > i + 1 and all(r.only == "html" for r in out[i + 1:end]):
                row.only = "html"
    more = passing - CUT_AT
    if more > 0:
        out.insert(at, document.Row(f"{more} more point{'s' if more != 1 else ''} in the HTML page and heimdall u-res rank --json",
                                 band=True, only="pdf"))
    return out


def _cost_cell(v: float, top: float) -> tuple:
    if v != v:
        return ("–", SURFACE, MUTED)
    f = min(v / top, 1.0)
    return ("∞" if math.isinf(v) else shown_value(v), _shade(f), "white" if f > 0.55 else INK)


def _leaderboard(rows: list[dict], names: list[str], st, notes: dict, ranked) -> list:
    """The leaderboard: a row a point in the engine's order (flat, or banded by stratum), its rank (none when vetoed), its value of
    each varied quantity, its loss, its worst page and that page's loss, a column a category, its n_eff, and its gate when a
    point is vetoed; then the metric values: each point's median of each metric on, in the same order. Each with its "Made by"."""
    rows = rows_of(rows)
    points, parts = point_labels(rows), _parts(rows)
    shown, banded = _shown_points(rows, ranked)
    if not shown:
        return []
    quantities = list(S.varied(ranked.values, {s.point for s in shown}))
    categories = [c for c in M.CATEGORIES if any(M.REGISTRY[n].category == c for n in names)]
    vetoed = any(s.vetoed for s in shown)
    short = any(0 < s.n_pages < s.of_pages for s in shown)       # coverage any (A8): n of N, where a point is short
    top = max([1.0] + [v for s in shown for v in (s.loss, s.worst_loss, *s.categories.values()) if math.isfinite(v)])
    headers = ["rank", *quantities, *(_header(h) for h in S.BOARD_HEADERS),
               *(f"{M.CATEGORIES[c]} {LOSS}" for c in categories), f"n_eff {_glyph('n_eff')}"] + \
        (["observables"] if short else []) + (["gate"] if vetoed else []) + (["dominated"] if st.dominated else [])

    def label(s):
        return parts[s.point][1] if banded else points[s.point]

    def board(s):
        given = ranked.values.get(s.point, {})
        n_eff = s.values.get("n_eff", math.nan)
        cells = [(str(s.rank) if s.rank else "", SURFACE, INK),
                 *((str(given.get(q, "–")), SURFACE, INK, False, "left") for q in quantities),
                 _cost_cell(s.loss, top), (s.worst_page.rsplit("/", 1)[-1] if s.worst_page else "–", SURFACE, INK, False, "left"),
                 _cost_cell(s.worst_loss, top), *(_cost_cell(s.categories.get(c, math.nan), top) for c in categories),
                 (shown_value(n_eff) if is_finite(n_eff) else "–", SURFACE, INK)]
        if short:
            cells.append((f"{s.n_pages} of {s.of_pages}", SURFACE, INK, s.n_pages < s.of_pages))
        if vetoed:
            cells.append((s.gate_reason, SURFACE, INK, False, "left"))
        if st.dominated:
            cells.append(("yes", SURFACE, INK) if s.dominated else ("–", SURFACE, MUTED) if s.dominated is None else ("", SURFACE, INK))
        return cells
    leaderboard = document.Table("leaderboard", "Leaderboard", headers, _ranked_rows(shown, banded, board, label),
                              subtitle=SHADING["cost"], notes=("legend",))
    scales = {n: _fraction(n, st, "cost", [v for s in shown if is_finite(v := s.values.get(n))]) for n in names}

    def value(s, n):
        v = s.values.get(n, math.nan)
        if not is_finite(v):
            return ("–", SURFACE, MUTED)
        f = scales[n](v)
        return (shown_value(v), _shade(f), "white" if f > 0.55 else INK)
    values = document.Table("metric-values", "Metric values", [f"{n} {_glyph(n)}" for n in names],
                         _ranked_rows(shown, banded, lambda s: [value(s, n) for n in names], label),
                         subtitle=SHADING["cost"], notes=("legend",))
    return _made(leaderboard, ranked.method.made_by("leaderboard")) + _made(values, ranked.method.made_by("values", names))


def _category_sections(rows: list[dict], names: list[str], st, notes: dict, ranked, detail=()) -> list:
    """A section a category with a metric on: what it asks and each metric (its polarity, what it is, its thresholds), one
    ranking of the points by the category's cost (the vetoed last and marked). After it, a section a metric of `detail` (every
    one with `[ranking].detail`): its ranking, its strata against its curves, and its table."""
    sections = []
    rows_ = rows_of(rows)
    points = point_labels(rows_)
    shown, _ = _shown_points(rows_, ranked)
    for category in M.CATEGORIES:
        here = [n for n in names if M.REGISTRY[n].category == category]
        if not here:
            continue
        notes[f"category-{category}"] = f"{M.CATEGORIES[category]}. {M.QUESTIONS[category]}"
        for n in here:
            _notes_of(n, st, notes)                       # a report's "How the numbers are made" defines each from these
        asks = [("", M.QUESTIONS[category], "", False)] + [
            ("", f"{n}: {_glyph(n)} {POLARITY[_glyph(n)]}. {M.describe(n, st.thresholds.get(n))}", "", False)
            for n in here]
        items = [document.Text(f"category-{category}-asks", M.CATEGORIES[category], asks)]
        have = [s for s in shown if category in s.categories]
        if have:
            ordered = sorted(have, key=lambda s: (s.vetoed, s.categories[category], points[s.point]))
            ranking = document.Ranking(f"category-{category}-ranking", f"{M.CATEGORIES[category]}: each point's cost {LOSS}",
                                    [points[s.point] + (" · vetoed" if s.vetoed else "") for s in ordered],
                                    [s.categories[category] for s in ordered],
                                    subtitle="the vetoed last, whatever their cost" if any(s.vetoed for s in ordered) else "",
                                    notes=("legend", f"category-{category}"))
            items += _made(ranking, ranked.method.made_by("category", here))
        sections.append(document.Section(f"category-{category}", M.CATEGORIES[category], items))
        sections += [d for key in here if st.detail or key in detail if (d := _detail(rows, key, notes, st, ranked))]
    return sections


def _detail(rows: list[dict], key: str, notes: dict, st, ranked):
    """A metric's own section: its ranking, its strata against its curves and its table, each with its "Made by"; None
    when it has no number."""
    made = ranked.method.made_by("detail", [key])
    drawn = []
    for item in (_ranking(rows, key, notes, st, ranked), _crossed(rows, key, notes, st, ranked),
                 _table_of(rows, key, notes, st, ranked)):
        if item is not None:
            drawn += _made(item, made)
    return document.Section(key, M.title_of(key), drawn) if drawn else None


def _matches(rows: list[dict], st, notes: dict, ranked) -> list:
    """The head-to-head section: for each page `[ranking].head_to_head` names, its curves pairwise, the row's loss less the
    column's (blue: the row's curve is better), each pair on its own and no wins counted."""
    rows = rows_of(rows)
    pages = S.matched_pages(rows, st.head_to_head)
    if not pages:
        return []
    notes["h2h"] = ("Each pair of a page's curves: the row's loss less the column's on that page (negative: the row's curve "
                    "is closer to agreement), blue where the row's is better, orange where it is worse, darker further from "
                    "even; no wins are counted. loss: the curve's own loss on the page.")
    items = []
    for n, name in enumerate(pages, 1):
        try:
            out = S.head_to_head(rows, name, st)
        except HeimdallError:                               # a page with no loss on it
            continue
        parts = _parts(rows)                                # a page holds one stratum's points: their labels alone
        losses = out["losses"]
        biggest = max([abs(p["loss"]) for p in out["pairs"] if math.isfinite(p["loss"])] + [1e-12])
        diff = {(p["a"], p["b"]): p["loss"] for p in out["pairs"]}
        diff.update({(b, a): -v for (a, b), v in list(diff.items())})
        members = out["points"]
        short = {p: parts[p][1] if p in parts else p for p in members}
        styled = []
        for a in members:
            row = []
            for b in members:
                v = diff.get((a, b))
                if a == b or v is None or v != v:
                    row.append(("–", SURFACE, MUTED))
                else:
                    f = min(abs(v) / biggest, 1.0)                  # a curve with an infinite loss: ±∞, the darkest
                    row.append(("+∞" if v == math.inf else "−∞" if v == -math.inf else f"{v:+.2f}",
                                _toward(f, v < 0), "white" if f > 0.55 else INK))
            row.append((shown_value(losses[a]) if losses.get(a) == losses.get(a) else "–", SURFACE, INK))
            styled.append(row)
        items += _made(_table(f"head-to-head-{n}", f"Head to head: {out['page']}" + ("\nthe row's loss less the column's"
                                                                                    if n == 1 else ""),
                              [short[p] for p in members], [short[p] for p in members] + [f"loss {LOSS}"], styled,
                              ("legend", "h2h"), tail=1),
                       ranked.method.made_by("head_to_head"))       # one line: a match a page, and many pages
    return [document.Section("head-to-head", "Head to head", items)] if items else []


def _shown_delta(v: float) -> str:
    return "∞" if math.isinf(v) else f"{v:+.2f}"


#: A marginal's line under its title, before the table; one with no peer group says what it cannot be separated from.
PEERS = "Each value against its peers: the points equal to it in every other varied quantity. Below 1 is better."


def _header(words_glyph: tuple) -> str:
    words, glyph = words_glyph
    return f"{words} {glyph}" if glyph else words


MARGINAL_HEADERS = [_header(h) for h in S.MARGINAL_HEADERS]


def _times(x) -> str:
    return f"×{math.exp(x):.2f}" if is_finite(x) else "–"


def _key_metrics(marginal, names: list[str], st, ranked) -> list:
    """The key metrics under a marginal: a row a value, a column a metric of the leaderboard's "Metric values", each cell
    the median over the value's points of their medians over their pages (ranking.key_metrics), shaded by cost as there."""
    found = S.key_metrics(ranked, ranked.values, marginal, names)
    scales = {n: _fraction(n, st, "cost", [v for cells in found.values() if is_finite(v := cells[n])]) for n in names}

    def cell(n, v):
        if not is_finite(v):
            return ("–", SURFACE, MUTED)
        f = scales[n](v)
        return (shown_value(v), _shade(f), "white" if f > 0.55 else INK)
    table = _table(f"key-metrics-{marginal.quantity}", f"Key metrics by {marginal.quantity}\n{SHADING['cost']}", list(found),
                   [f"{n} {_glyph(n)}" for n in names], [[cell(n, cells[n]) for n in names] for cells in found.values()],
                   ("legend",))
    return _made(table, ranked.method.made_by("key_metrics", names, marginal.quantity))


def _marginals(rows: list[dict], st, notes: dict, ranked, names: list[str] = ()) -> list:
    """The marginals section: a headline a quantity above the tables, then for each quantity (`[ranking].by`, else every varied
    one) a row a value, ordered by the matched effect: e^E against its peers (its strata) with its standard error, against the
    best value, the typical loss e^M, the best point's loss untrimmed, the peer groups matched, those set aside, the slice's vetoed points and its groups with
    no peer; a value the same as the best shaded with it (S.MARGINAL_HEADERS, S.SAME_AS_BEST)."""
    shown = [m for m in ranked.marginals if len(m.rows) >= 2]
    if not shown:
        return []
    items = [document.Text("marginal-headlines", "Headlines", [("", m.headline + ".", "", False) for m in shown])]
    for marginal in shown:
        styled = []
        for r in marginal.rows:
            shade = (_shade(0.15), INK) if r.same_as_best else (SURFACE, INK)
            against = "best" if r.vs_best == 0 and r.same_as_best else S.SAME_AS_BEST if r.same_as_best else \
                f"{_times(r.vs_best)} ± {r.vs_best_se:.2f}" if is_finite(r.vs_best) and is_finite(r.vs_best_se) else _times(r.vs_best)
            styled.append([(_times(r.effect) + (f" ({r.mark})" if r.mark else ""), *shade), (f"{r.effect_se:.2f}" if is_finite(r.effect_se) else "–", SURFACE, INK),
                           (against, *shade), (f"{math.exp(r.level):.2f}" if is_finite(r.level) else "–", SURFACE, INK),
                           (shown_value(r.best) if is_finite(r.best) else "–", SURFACE, INK),
                           (str(r.n), SURFACE, INK), (f"{r.g} + {r.g}", SURFACE, INK), (f"{r.vetoed}, {r.broken}", SURFACE, INK),
                           (str(r.unmatched), SURFACE, INK)])
        key = f"marginal-{marginal.quantity}"
        if marginal.confounded:
            notes[f"confounded-{marginal.quantity}"] = f"{S.separated(marginal.strata).capitalize()}: {marginal.confounded}."
        table = _table(key, f"By {marginal.quantity}\n" + (S.separated(marginal.strata) if marginal.confounded else PEERS),
                       [r.value for r in marginal.rows], MARGINAL_HEADERS, styled,
                       ("legend",) + ((f"confounded-{marginal.quantity}",) if marginal.confounded else ()))
        items += _made(table, ranked.method.made_by("marginal", quantity=marginal.quantity))
        if names:
            items += _key_metrics(marginal, list(names), st, ranked)
    return [document.Section("marginals", "Marginals", items)]


def _baseline(rows: list[dict], st, notes: dict, ranked) -> list:
    """The baseline section: each point's Δloss against its baseline partner and its Δloss on each object (negative, blue:
    better than the baseline); the points with no partner listed."""
    result = ranked.baseline
    if result is None:
        return []
    if not result.rows and not result.unmatched:
        return []
    parts = _parts(rows_of(rows))
    objects = _natural({o for r in result.rows for o in r.objects})
    shown = [r for r in result.rows if not r.is_baseline] or result.rows
    biggest = max([abs(v) for r in shown for v in [r.delta, *r.objects.values()] if math.isfinite(v)] + [1e-12])

    def delta(v):
        if v is None or v != v:
            return ("–", SURFACE, MUTED)
        f = min(abs(v) / biggest, 1.0) if math.isfinite(v) else 1.0
        return (_shown_delta(v), _toward(f, v < 0), "white" if f > 0.55 else INK)
    by_stratum = list(dict.fromkeys(r.stratum for r in result.rows))
    banded = len(by_stratum) > 1 and all(by_stratum)
    ordered = [r for c in by_stratum for r in sorted((r for r in result.rows if r.stratum == c), key=lambda r: r.delta)]
    labels = [(f"{parts[r.point][1]}" if banded and r.point in parts else f"{r.stratum} · {r.point}" if r.stratum else r.point)
              + (" (baseline)" if r.is_baseline else "") for r in ordered]
    styled = [[(shown_value(r.loss), SURFACE, INK), (shown_value(r.base), SURFACE, INK), delta(r.delta)] +
              [delta(r.objects.get(o)) for o in objects] for r in ordered]
    given = ", ".join(f"{k} = {v}" for k, v in result.filter.items())
    notes["baseline"] = (f"Each point against the point equal to it on every quantity but {', '.join(result.filter)}, which take the "
                         f"values {given}: its loss less the baseline's, and its page loss less the baseline's on each object. "
                         "Negative (blue): better than the baseline.")
    table = _table("baseline", f"Baseline: {given}\nΔ against the baseline point; negative is better", labels,
                   [f"loss {LOSS}", f"baseline {LOSS}", f"Δloss {LOWER}"] + [o.replace("-x01-y01", "") for o in objects],
                   styled, ("legend", "baseline"), groups=[r.stratum for r in ordered] if banded else None)
    if result.unmatched:
        notes["unmatched"] = "Unmatched: points with no baseline partner, so no Δ: " + "; ".join(
            f"{c + ' · ' if c else ''}{p} ({why})" for c, p, why in result.unmatched) + "."
        table.notes = table.notes + ("unmatched",)
    return [document.Section("baseline", "Baseline", _made(table, ranked.method.made_by("baseline")))]


def _many(n: int, one: str, more: str = "") -> str:
    return f"{n} {one if n == 1 else more or one + 's'}"


def facts_of(rows: list[dict]) -> list[str]:
    """What a summary holds (V197), each term said as it is first met: its points, the pages they are drawn on (the objects
    and the strata), and what each curve is compared with."""
    rows = rows_of(rows)
    points, strata = point_labels(rows), {r.get("stratum") or "" for r in rows}
    pages: dict = {}
    for r in rows:
        pages.setdefault(r["page"], []).append(r)
    with_data = sum(1 for rs in pages.values() if not any(r["is_reference"] for r in rs))
    references = sorted({latex_label(str(r["reference"])) for r in rows})
    objects = {r["object"] for r in rows}
    strata.discard("")
    n = len(points)
    drawn = _many(len(objects), "observable") + " (objects)"
    if strata:
        drawn += (" in each of " if len(pages) == len(objects) * len(strata) else " across ") + _many(len(strata), "page group") + " (strata)"
    against = (f"the reference, {', '.join(references)}," if len(references) <= 2 else "its page's reference")
    where = f"on all {_many(len(pages), 'page')}" if with_data == len(pages) else \
        (f"on {with_data} of the {len(pages)} pages; the other {len(pages) - with_data} "
         + ("has no data, and is compared with its first curve" if len(pages) - with_data == 1 else
            "have no data, and each is compared with its first curve"))
    return [f"{_many(n, 'point')}, {'a' if n == 1 else 'each a'} run of the generator with one choice of settings. "
            f"{'It is' if n == 1 else 'They are'} drawn on {_many(len(pages), 'page')}: {drawn}. Every page was measured.",
            f"Each curve is compared with {against} {where}."]


def _worked(rows: list[dict], names: list[str], st, ranked) -> str:
    """One real row worked through the cost: the best point's first page, its first metric on with a number, value → q → z → c."""
    if st.cost != "thresholds":
        return ""
    best = next((s for s in ranked.points if s.rank), None)
    if best is None:
        return ""
    points = point_labels(rows)
    for r in rows:
        if r["point"] != best.point or (r.get("stratum") or "") != best.stratum or r["is_reference"]:
            continue
        for n in names:
            v, given = number_or_none(r.get(n)), st.thresholds_of(n)
            if v is None or not math.isfinite(v) or given is None:
                continue
            m = M.REGISTRY[n]
            return (f"Worked: {n} of {points[best.point]} on {r['page']}: value {shown_value(v)} → q {m.oriented(v):.4g} "
                    f"→ z {m.excess(v, given):.4g} → c {m.cost(v, given):.4g}.")
    return ""


def _front(rows: list[dict], names: list[str], st, ranked) -> list:
    """The front's reading key (the legend, the cost, the gates, the order) and "How the numbers are made": the whole record,
    stage by stage, with one row worked through the cost."""
    key = [LEGEND, *ranked.method.made_by("key")]
    record = [("", S.SOURCES, "", False)]
    for stage in S.Method.STAGES:
        choices = getattr(ranked.method, stage)
        if not choices:
            continue
        record.append(("", S.Method.TITLES[stage], "", True))
        record += [("", S.Method.line(c), "", c.lead or False, (c.formula, c.formula_text) if c.formula else ()) for c in choices]
        if stage == "cost" and (worked := _worked(rows_of(rows), names, st, ranked)):
            record.append(("", worked, "", False))
    return [document.Text("front-key", "Reading key", [("", line, "", False) for line in key]),
            document.Text("front-method", METHOD, record)]


def _best_by_value(rows: list[dict], ranked, best_n: int, labels: dict | None = None) -> list:
    """Item 11 (round 26 C.1): a table a varied quantity, a band a value, its `best_n` best points by loss (place, point,
    loss, rank on the leaderboard): stats.ranking.best_by_value, the ranking's own numbers. A quantity is shown by its
    label (`labels`, V539), else its name; the table's key keeps the name."""
    found = S.best_by_value(ranked, ranked.values, best_n)
    if not found:
        return []
    points = point_labels(rows_of(rows))
    top = max([1.0] + [r["loss"] for r in found if is_finite(r["loss"])])
    items = []
    for quantity in dict.fromkeys(r["quantity"] for r in found):
        mine, shown = [r for r in found if r["quantity"] == quantity], (labels or {}).get(quantity, quantity)
        cells = [[(points.get(r["point"], r["point"]), SURFACE, INK, False, "left"), _cost_cell(r["loss"], top),
                  (str(r["rank"]), SURFACE, INK)] for r in mine]
        table = _table(f"best-{quantity}", f"Best by {shown}\nEach value's best {best_n} points by loss (not vetoed), "
                       "with their rank on the leaderboard", [str(r["place"]) for r in mine], ["point", f"loss {LOSS}", "rank"],
                       cells, ("legend",), groups=[f"{shown} = {r['value']}" for r in mine])
        items += _made(table, ranked.method.made_by("leaderboard"))            # the leaderboard's own numbers
    return [document.Section("best-by-value", "Best by value", items)]


#: The PDF's page leaderboards (item 12): this many pages', those where the set's leader does worst.
TOP_PAGES = 10


def _pages(rows: list[dict], ranked, best_n: int) -> list:
    """Item 12 (round 26 C.2): the Pages section. A table a row a page, its `best_n` best points by their loss on it
    (stats.ranking.page_board), sortable on the web page, which holds every page; the PDF holds the TOP_PAGES pages
    where the set's leader has its highest loss, each with its own leaderboard (place, point, loss on the page, rank)."""
    pages = S.pages_of(ranked)
    if not pages:
        return []
    points = point_labels(rows_of(rows))
    boards = {page: S.page_board(ranked, page) for page in pages}
    leader = next((p for p in ranked.points if p.rank == 1), None)
    worst = sorted(pages, key=lambda page: -(leader.pages.get(page, -math.inf) if leader else 0.0))[:TOP_PAGES]
    top = max([1.0] + [r["loss"] for b in boards.values() for r in b if is_finite(r["loss"])])

    def entry(r):
        return (f"{points.get(r['point'], r['point'])} ({shown_value(r['loss'])})", SURFACE, INK, False, "left")
    cells = [[entry(r) for r in boards[page][:best_n]] + [("", SURFACE, INK)] * (best_n - len(boards[page][:best_n]))
             for page in pages]
    table = _table("pages", f"Pages\nEach page's best {best_n} points by their loss on it (the ranking's page losses); the "
                   f"PDF holds the {TOP_PAGES} pages where the leader does worst", pages,
                   [f"{n}." for n in range(1, best_n + 1)], cells, ("legend",))
    for row, page in zip(table.rows, pages):
        if page not in worst:
            row.only = "html"
    items = _made(table, ranked.method.made_by("leaderboard"))
    for k, page in enumerate(worst, 1):
        board = boards[page][:CUT_AT]
        lines = [[(points.get(r["point"], r["point"]), SURFACE, INK, False, "left"), _cost_cell(r["loss"], top),
                  (str(r["rank"]) if r["rank"] else "–", SURFACE, INK)] for r in board]
        items += _made(_table(f"page-{k}", f"{page}\nIts points by their loss on it, with their rank on the set's leaderboard",
                              [str(r["place"]) for r in board], ["point", f"loss {LOSS}", "rank"], lines, ("legend",)),
                       ranked.method.made_by("leaderboard"))
    return [document.Section("pages", "Pages", items)]


#: The summary's questions (round 44 P5.3, V561; R42 § Where they are used): a section each, (key, title, its parts in
#: order: "view:<id>" a view's figures, "tables:<name>" today's tables of that name). The web page's own views (H) come
#: last in their section; a view named nowhere here (none by default) is left out of the summary.
QUESTIONS = (
    ("leaderboard", "Who is best", ("view:leaderboard", "tables:leaderboard", "view:ranks", "view:distribution")),
    ("marginals", "Marginals", ("view:marginals", "view:forest", "view:rank_spread", "tables:marginals", "view:parallel",
                                "view:profile", "view:duet", "view:duet_matrix",
                                "view:sensitivity", "tables:best-by-value", "view:duet_slices", "view:metric")),
    ("wrong", "Where it goes wrong", ("view:strata", "view:consensus", "tables:pages", "view:observable_bars")),
    ("tradeoffs", "Trade-offs", ("view:pareto", "view:correlations")),
)


def _view_images(views, name: str) -> list:
    """A view's figures (statstable.view_jobs' entries; a declared view by its family, `metric`) as one Images item:
    on the web page those its `where` puts on the summary (S) or the web page (H), the H ones loaded lazily, each with its
    CSV; in the PDF the S ones drawn in a format it sets. None shown: no item."""
    out = []
    for view in dict.fromkeys(e["view"] for e in views if e["view"].split(":")[0] == name):
        web = [e for e in views if e["view"] == view and {"S", "H"} & set(e["where"])]
        if not web:
            continue
        printed = [(e["printed"], e["caption"], e.get("page", 1)) for e in web if "S" in e["where"] and e["printed"]]
        out.append(document.Images(f"view-{view.replace(':', '-')}", web[0]["title"],
                                   [(e["path"], e["caption"], e["csv"], "S" not in e["where"]) for e in web],
                                   only="" if printed else "html", printed=printed))
    return out


def _questions(views, tables: dict) -> list:
    """The summary's question sections (QUESTIONS): each its views' figures and today's `tables` ({name: items}) in
    order, its web page's own views last; a section with nothing in it left out."""
    sections = []
    for key, title, parts in QUESTIONS:
        items = []
        for part in parts:
            kind, _, name = part.partition(":")
            items += tables.get(name, []) if kind == "tables" else _view_images(views, name)
        items = [i for i in items if getattr(i, "only", "") != "html" or not hasattr(i, "files")] + \
            [i for i in items if getattr(i, "only", "") == "html" and hasattr(i, "files")]
        if items:
            sections.append(document.Section(key, title, items))
    return sections


def summary_model(rows: list[dict], heading: str = "", ranking=None, detail=(), best_n: int = 5, views=(), labels=None):
    """The summary as a document (V196): its facts, reading key and record up front (V197), then the leaderboard and the metric
    values, the marginals, a section a category with a metric on (what it asks, a ranking, and each metric's ranking, strata
    against curves and table), the baseline, and the head to head for the pages `[ranking].head_to_head` names; under every table
    its "Made by", from the record. `ranking`: the stats.ranking.Ranking of these rows (ranked here with the defaults when None:
    no marginals then, having no values). `detail`: the metrics whose own section follows their category's, as
    `[ranking].detail` gives every one (a report names those it shows). `best_n`: the points a value lists in Best by
    value (item 11), after the marginals, and a page in Pages (item 12), after it. `views`: the set's views' figures
    (statstable.view_jobs'), laid with those tables by the summary's questions (QUESTIONS, round 44 P5.3), the
    categories' sections, the baseline and the head to head after them. `labels`: {quantity: its label} (V539)."""
    ranked = ranking or S.rank(rows_of(rows))
    st = ranked.settings
    notes: dict = {}
    names = metrics_on(rows_of(rows), st)
    sections, front = [], []
    if names:
        notes["legend"] = LEGEND
        tables = {"leaderboard": _leaderboard(rows, names, st, notes, ranked)}
        for part in (_marginals(rows, st, notes, ranked, names), _best_by_value(rows, ranked, best_n, labels),
                     _pages(rows, ranked, best_n)):
            tables.update({section.key: section.items for section in part})
        sections += _questions(views if tables["leaderboard"] else (), tables)
        sections += _category_sections(rows, names, st, notes, ranked, set(detail))
        others = [k for k in dict.fromkeys(detail) if k not in names and k in M.REGISTRY]    # named, not scored: a column alone
        sections += [d for k in others if any(number_or_none(r.get(k)) is not None for r in rows_of(rows))
                     if (d := _detail(rows, k, notes, st, ranked))]
        sections += _baseline(rows, st, notes, ranked)
        sections += _matches(rows, st, notes, ranked)
        front = _front(rows, names, st, ranked) if sections else []
    return document.Document(heading, sections, notes, facts_of(rows) if rows else [], front=front)


class Typesetting(ValueError):
    """latexmk failed on a summary: `line`, the log's first error; `log`, the log kept in its project."""

    def __init__(self, line: str, log: Path):
        super().__init__(f"{line} (log: {log})")
        self.line, self.log = line, log


#: What a summary says when it cannot be typeset (Functional §1): the drawing goes on.
NO_TEX = ("stats: summary.pdf not made: its TeX is not all here (heimdall u-env stack doctor says what is missing); "
          "summary.html is")
#: What a summary says when the default engine cannot run here and pdflatex can (round 43): typeset by pdflatex. An
#: engine the recipe names ([stats.summary.layout] engine) is never swapped.
FALLBACK = ("stats: summary.pdf typeset by pdflatex: lualatex, the default engine, lacks its LuaTeX here (heimdall u-env "
            "stack doctor says what)")


# ── the summary on the documents engine (round 43 P5, V599) ──────────────────────────────────────────────────────────

def _record(rows: list[dict], names: list[str], st, ranked) -> list:
    """The method record (round 43 P5.1): where each choice comes from, then a document.Text a stage keyed
    `method-<stage>` (the prose's number links' targets), the cost's with one row worked through."""
    out = [document.Text("method-sources", "Where each choice comes from", [("", S.SOURCES, "", False)])]
    for stage in S.Method.STAGES:
        choices = getattr(ranked.method, stage)
        if not choices:
            continue
        lines = [("", S.Method.line(c), "", c.lead or False, (c.formula, c.formula_text) if c.formula else ()) for c in choices]
        if stage == "cost" and (worked := _worked(rows_of(rows), names, st, ranked)):
            lines.append(("", worked, "", False))
        out.append(document.Text(f"method-{stage}", S.Method.TITLES[stage], lines))
    return out


def summary_inputs(rows: list[dict], heading: str = "", ranking=None, detail=(), best_n: int = 5, views=(), labels=None,
                   meta: dict | None = None, root: Path | None = None):
    """What the documents engine fills the summary preset from (round 43 P5.1: documents.blocks.Inputs), made by this
    module's builders from the set's rows and ranking: its tables by the preset's ids (`leaderboard`, `marginals`,
    `best-by-value`, `pages`, `category-<id>`, `detail`, `baseline`, `head-to-head`), its views' figures (none without a
    leaderboard), the method record a stage, the findings' fields (documents/findings.py), the tiles and facts, the
    notes, `meta` (the web page's) and the set's facts for `when` (documents/build.WHEN). None without rows. The
    arguments are summary_model's."""
    from documents import blocks, findings
    if not rows:
        return None
    ranked = ranking or S.rank(rows_of(rows))
    st, notes, tables, record, fields = ranked.settings, {}, {}, [], {}
    names = metrics_on(rows_of(rows), st)
    points = point_labels(rows_of(rows))
    if names:
        notes["legend"] = LEGEND
        tables["leaderboard"] = _leaderboard(rows, names, st, notes, ranked)
        for part in (_marginals(rows, st, notes, ranked, names), _best_by_value(rows, ranked, best_n, labels),
                     _pages(rows, ranked, best_n)):
            tables.update({section.key: section.items for section in part})
        for section in _category_sections(rows, names, st, notes, ranked, set(detail)):
            if section.key.startswith("category-"):
                tables[section.key] = section.items
            else:                                           # a metric's own: the appendix, each metric's in turn
                tables.setdefault("detail", []).extend(section.items)
        others = [k for k in dict.fromkeys(detail) if k not in names and k in M.REGISTRY]
        for k in others:
            if any(number_or_none(r.get(k)) is not None for r in rows_of(rows)) and (d := _detail(rows, k, notes, st, ranked)):
                tables.setdefault("detail", []).extend(d.items)
        for section in (*_baseline(rows, st, notes, ranked), *_matches(rows, st, notes, ranked)):
            tables[section.key] = section.items
        record = _record(rows, names, st, ranked)
        fields = findings.fields(ranked, points, [LEGEND, *ranked.method.made_by("key")])
    tables = {k: v for k, v in tables.items() if v}
    objects = {r["object"] for r in rows_of(rows)}
    pages = {r["page"] for r in rows_of(rows)}
    varied = len(S.varied(ranked.values)) if ranked.values else 0
    categories = {M.REGISTRY[n].category for n in names}
    facts = {"points": len(points), "varied": varied, "categories": len(categories), "observables": len(objects),
             "detail": "detail" in tables, "baseline": "baseline" in tables, "head_to_head": "head-to-head" in tables,
             **{f"category_{c}": True for c in categories}}
    tiles = [(len(points), "points"), (len(objects), "observables"), (len(pages), "pages")]
    tiles += [(varied, "varied quantities")] if varied else []
    return blocks.Inputs(title={"title": "Statistics", "subtitle": heading, "kicker": "Heimdall statistics"},
                         tiles=tiles, facts=facts_of(rows), tables=tables,
                         views=list(views) if tables.get("leaderboard") else [], record=record, fields=fields,
                         notes=notes, meta=dict(meta or {}), root=root, facts_of_set=facts)


@dataclass
class Summary:
    """A summary written but not yet typeset (round 41; round 43 P5.3 on the engine): its files so far (the web page),
    its `source` (its project's main.tex in the set's working folder; None without its TeX), and where its PDF and pages go."""
    written: list
    source: Path | None
    target: Path
    formats: list
    look: dict
    follows: tuple = ()                             # the view jobs whose figures the PDF sets (round 44 P5.3)
    drawn: tuple = ()                               # their stamps, in its own
    printed: dict = field(default_factory=dict)     # a view job → the figures of it the PDF sets
    retex: Callable[[set], str] | None = None       # the project again, these figures said not drawn (round 50 P0.1): its hash
    engine: str = "pdflatex"                        # [layout] engine
    epoch: int | None = None                        # SOURCE_DATE_EPOCH: the set's measuring day
    project_hash: str = ""                          # the project's files, notes too: the typesetting's stamp holds it
    rerender: Callable | None = None                # the web page again, its sections linked to their PDF pages


def _day(folder: Path) -> tuple[int, str]:
    """The set's measuring day, from its statistics.csv (today when there is none): (its midnight, UTC, as an epoch;
    its ISO date). The PDF's date, so the same set gives the same bytes that day and after."""
    import datetime as dt
    found = sorted(folder.glob("**/statistics.csv"))
    when = dt.datetime.fromtimestamp(found[0].stat().st_mtime if found else dt.datetime.now().timestamp(), dt.timezone.utc)
    day = dt.datetime(when.year, when.month, when.day, tzinfo=dt.timezone.utc)
    return int(day.timestamp()), day.date().isoformat()


def _project_hash(folder: Path, listed: list[str]) -> str:
    import hashlib
    digest = hashlib.sha256()
    for name in listed:
        path = folder / name
        if path.is_file() and not path.is_symlink():
            digest.update(name.encode("utf-8") + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def summary_files(rows: list[dict], target: Path, formats: list[str], heading: str = "", ranking=None,
                  work: Path | None = None, say=print, best_n: int = 5, views=(), labels=None, *,
                  look: dict, recipe: dict | None = None, stamp: str = "") -> Summary | None:
    """The summary on the documents engine (round 43 P5, V599), what is written in this process: the summary preset
    with the errand's `recipe` ([stats.summary]) laid over it, kept for the set's facts and filled (summary_inputs);
    `target`.html the tree as one page in the shell, whatever the formats; then its TeX project in `work`/summary (the
    set's working folder; a folder of its own when none is given), the work dir's notes copied in, its figures linked.
    Without its engine's TeX, the web page alone, and `say` says NO_TEX. None when the rows give nothing to say. The PDF's
    views are typeset once their jobs have settled (Summary.follows; one failed, its figures said not drawn)."""
    from documents import blocks, build
    from documents import html as dhtml
    from documents import model as dmodel
    from documents import project as dproject
    from documents import tex as dtex
    from documents import typeset as dtypeset
    from runner import record
    from runner.paths import find_work, heimdall_root
    epoch, date = _day(target.parent)
    revision = record.git_state(heimdall_root()).get("revision", "")[:12]
    meta = {"crumbs": [(part, "") for part in heading.split(" · ")] if heading else [], "links": [],
            "version": revision, "date": date, "stamp": stamp.partition(":")[2][:12] if stamp else "",
            "colours": look["colours"]}
    work_dir = find_work()
    inputs = summary_inputs(rows, heading, ranking, (), best_n, views, labels, meta, work_dir)
    if inputs is None:
        return None
    recipe = dict(recipe or {})
    if (look.get("summary") or {}).get("density") and "density" not in recipe.get("layout", {}):
        recipe["density"] = look["summary"]["density"]           # the look's, resolved: the house's, then the errand's
    tree = build.keep(build.build("summary", recipe), inputs.facts_of_set)
    filled = blocks.fill(tree, inputs)
    shown = dmodel.shown(tree, filled)
    scale = document.Scale(look)
    images = [i for _, b in shown.blocks() if b.KIND == "view" and b.id in filled.data for i in filled.data[b.id]]
    printed = {path for item in images for path, *_ in item.printed}
    used = [e for e in views if e.get("printed") in printed]
    made = Summary([], None, target, list(formats), look, tuple(dict.fromkeys(e["job"] for e in used)),
                   tuple(dict.fromkeys(e["stamp"] for e in used)), engine=shown.layout["engine"], epoch=epoch)
    for e in used:
        if e["printed"] not in made.printed.get(e["job"], []):      # a view's PDF once, however many of its pages
            made.printed.setdefault(e["job"], []).append(e["printed"])
    if not shown.parts:
        return made
    if inputs.tables:                                              # the facts alone make no web page, only a PDF
        target.parent.mkdir(parents=True, exist_ok=True)
        page_ = target.with_suffix(".html")

        def rerender(pages: dict | None = None, pdf: str = "") -> None:
            page_.write_text(dhtml.render(shown, filled, scale, target.parent, pages, pdf), encoding="utf-8")
        rerender()
        made.written.append(page_)
        made.rerender = rerender
    chosen = ((recipe or {}).get("layout") or {}).get("engine")
    if dtypeset.missing(made.engine) and not chosen and made.engine != "pdflatex" and not dtypeset.missing("pdflatex"):
        say(FALLBACK)
        made.engine = "pdflatex"
    if dtypeset.missing(made.engine):
        say(NO_TEX)
        return made
    work = Path(work) if work is not None else Path(tempfile.mkdtemp(prefix="heimdall-summary-"))
    folder, views_folder = work / "summary", target.parent / "views"
    notes = work_dir / "notes" / "summary" if work_dir is not None else None

    def retex(missing: set) -> str:
        for item in images:
            item.missing = {path for path, *_ in item.printed if path in missing}
        files = dtex.project(shown, filled, scale, made.engine, views=views_folder)
        listed = dproject.write(folder, files, notes=notes, views=views_folder)
        made.project_hash = _project_hash(folder, listed)
        return made.project_hash
    made.retex = retex
    retex(set())
    made.source = folder / "main.tex"
    return made


#: The look's sections the summary reads (round 41 P5.2, V545): written into its TeX in the parent, kept beside its stamp.
USES = ("colours", "page", "summary")


def summary_jobs(summary: Summary | None, group: str, say=print, stamped: dict | None = None) -> list:
    """The summary's typesetting as a drawing job (round 41, draw.graph; round 43 P5.3): latexmk with its engine in its
    project's folder (documents/typeset.py), then the PDF copied to `target`.pdf when "pdf" is a format. Once it is done
    (or kept), in this process, its web page is written again, each section linked to its PDF page, and a job is added a
    page and format: a PNG (pdftoppm, at the look's last resolution) or an SVG (pdftocairo), <target name>_<NN>.<fmt> in
    the folder `target`, in the PDF's order, and any other page file there removed; without pdftoppm or pdftocairo, `say`
    says so and those pages are not made. `stamped`: what every stamp holds (draw.stamps, V545): the typesetting's, the
    project's files (its notes too), the engine and the documents' code; a page's, the PDF's bytes, its format and
    resolution. No job without a project."""
    import hashlib

    from documents import typeset as dtypeset
    from draw.graph import Job
    from draw.stamps import sliced, stamp_of
    from runner.statstable import DOCUMENT_CODE, code_hash
    if summary is None or summary.source is None:
        return []
    folder, target, formats = summary.source.parent, summary.target, summary.formats
    pdf, latex = folder / "main.pdf", dtypeset.argv(summary.engine, "main.tex", summary.epoch)
    copied = [(["cp", str(pdf), str(target.with_suffix(".pdf"))], None)] if "pdf" in formats else []
    typeset_id = f"{group}:summary"
    dpi = summary.look["page"]["dpis"][-1]

    def pages(_result) -> list:
        if summary.rerender is not None:
            summary.rerender(dtypeset.pages(folder), "summary.pdf" if "pdf" in formats else "")
        tools = [(fmt, tool) for fmt, tool in (("png", ["pdftoppm", "-r", str(dpi), "-png"]),
                                                ("svg", ["pdftocairo", "-svg"])) if fmt in formats]
        for fmt, tool in tools:
            if not shutil.which(tool[0]):
                say(f"stats: summary {fmt.upper()} pages not made: {tool[0]} is not on PATH")
        tools = [(fmt, tool) for fmt, tool in tools if shutil.which(tool[0])]
        count = _page_count(pdf) if tools else 0
        made = hashlib.sha256(pdf.read_bytes()).hexdigest() if stamped and tools else ""
        listed = []
        for fmt, tool in tools:
            for n in range(1, count + 1):
                path = target / f"{target.name}_{n:02d}.{fmt}"
                out = [str(path)] if fmt == "svg" else ["-singlefile", str(path.with_suffix(""))]
                listed.append(Job(f"{group}:summary:{fmt}:{n:02d}", "cmd",
                                  (([*tool, "-f", str(n), "-l", str(n), str(pdf), *out], None),), needs=(typeset_id,),
                                  writes=(path,), group=group, label="summary page", look={"page": {"dpis": [dpi]}},
                                  stamp=stamp_of(code=stamped["code"], pdf=made, format=fmt, dpi=dpi, page=n) if stamped else ""))
        wanted = {job.writes[0] for job in listed}
        for old in target.glob(f"{target.name}_*.*") if target.is_dir() else []:
            if old not in wanted:                      # a page beyond the new count, or of a format no longer made
                old.unlink()
        return listed

    def stamp(missing=()) -> str:
        return (stamp_of(**stamped, document=code_hash(DOCUMENT_CODE), project=summary.project_hash,
                         engine=summary.engine, pdf="pdf" in formats, what="summary",
                         **({"views": list(summary.drawn)} if summary.drawn else {}),
                         **({"missing": list(missing)} if missing else {})) if stamped else "")

    def prepare(outcome) -> Job:
        """Its views settled: those not drawn this pass (failed, skipped, stopped) said `(not drawn)` in its project and
        named in its stamp, so the pass that draws them typesets it again (round 50 P0.1)."""
        missing = [job for job in summary.follows if job not in outcome.done]
        if missing and summary.retex is not None:
            summary.retex({p for job in missing for p in summary.printed.get(job, ())})
        return replace(typesetting, stamp=stamp(missing))
    typesetting = Job(typeset_id, "cmd", tuple([(latex, str(folder))] + copied),
                      writes=(pdf, *([target.with_suffix(".pdf")] if copied else [])), group=group, label="summary",
                      follows=summary.follows, cost=1e9, after=pages, look=sliced(summary.look, USES), stamp=stamp(),
                      prepare=prepare if summary.follows else None)   # first in its set: the longest
    return [typesetting]


def summary_typeset(summary: Summary | None, outcome, group: str) -> list[Path]:
    """The summary's files once its pass is over: the web page, the PDF and the pages its jobs made. Its typesetting
    failed: Typesetting, with the log's first error and the log left in its project."""
    from documents import typeset as dtypeset
    if summary is None:
        return []
    written = list(summary.written)
    why = outcome.failed.get(f"{group}:summary")
    if why is not None:
        log = summary.source.with_name("main.log")
        raise Typesetting(dtypeset.failure(log, why[0]), log)
    if f"{group}:summary" in outcome.done:
        written += [summary.target.with_suffix(".pdf")] if "pdf" in summary.formats else []
        written += sorted(p for job, p in _page_files(summary, group) if job in outcome.done)
    return written


def _page_files(summary: Summary, group: str) -> list[tuple[str, Path]]:
    target = summary.target
    return [(f"{group}:summary:{p.suffix[1:]}:{p.stem.rsplit('_', 1)[1]}", p)
            for p in (target.glob(f"{target.name}_*.*") if target.is_dir() else [])]


def _page_count(pdf: Path) -> int:
    return int(re.search(r"^Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, check=True)
                         .stdout.decode("utf-8", "replace"), re.M).group(1))


def summary_of(rows: list[dict], target: Path, formats: list[str], heading: str = "", ranking=None,
               work: Path | None = None, say=print, best_n: int = 5, views=(), labels=None, *,
               look: dict, workers: int = 1, recipe: dict | None = None) -> list[Path]:
    """The summary (V174, V196), in `look`, as one pass of its own (summary_files, summary_jobs, summary_typeset): the
    files written. A TeX error is Typesetting, its project and log left in `work`."""
    from draw import pool
    from draw.graph import Graph
    made = summary_files(rows, target, formats, heading, ranking, work, say, best_n, views, labels, look=look, recipe=recipe)
    jobs = summary_jobs(made, "summary", say)
    outcome = pool.run(Graph(jobs), workers=workers) if jobs else None
    return summary_typeset(made, outcome, "summary") if outcome else (made.written if made else [])
