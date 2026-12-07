"""The summary's tables (V174): a metric each, its ranking, its page cells against its curves, and how each table's cells
are shaded, and the numbers' helpers the summary's other files share (round 50: from bars_page.py, gone with the
per-page bar graphs). summary_model.py loads it.
"""

from __future__ import annotations

import math
from pathlib import Path

from runner import plugins
from stats import metrics as M

document = plugins.load(Path(__file__).with_name("document.py"), "document")


def is_finite(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def shown_value(value: float) -> str:
    return f"{value:,.0f}" if 100 <= abs(value) < 1e6 else f"{value:.3g}"


def latex_label(text: str) -> str:
    """A curve label as mathtext reads it: its $…$ kept, unbalanced dollars dropped."""
    from runner.labels import mathtext
    try:
        return mathtext(text)
    except Exception:                                   # a label mathtext cannot take is drawn as written
        return text.replace("$", "")


def number_or_none(value):
    """A cell's number, whether read as text or typed: None when it has none."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) or math.isinf(value) else None


def panels(names=None) -> list[tuple[str, str]]:
    """A table's metric columns: the metrics `names` (the default metrics when None) as (name, title)."""
    return [(n, M.title_of(n)) for n in (names if names is not None else default_names())]


def default_names() -> list[str]:
    """The metrics scored by default: the default preset's [ranking] metrics."""
    from stats import presets
    return list(presets.ranking_metrics())

INK, MUTED, SURFACE, SERIES = document.INK, document.MUTED, document.SURFACE, document.SERIES     # Paints: the look's

#: What each summary page's number is and how the engine computes it (as Paint did, in the deleted
#: src/Apps/Paint/Transform.hh), as its footnote.
COMPARED = ("Each page as drawn (after voiding, alignment and normalisation), over its x span (after auto-range and the gutters), against its "
            "reference: the page's data, else its first curve. Compared bins: the reference's bins that the curve "
            "covers exactly, its own bins summed onto them.")
TABLE_NOTE = ("A row per point (its label, under its page cell's band), a column per object; median: the point's value, "
              "the median of the row's numbers (the engine's, as its ranking shows). ref: the page's reference curve itself (compared with nothing); –: no number (no bins "
              "compared, or not on that page).")
RANKING_NOTE = ("Per point (its page cell · its label), its {name}: the engine's value, the median over the pages where "
                "it was compared (their number in brackets), {order}.")
CROSSED_NOTE = ("Page cells against curves: each entry a point's median over the pages where it was compared "
                "(its ranking's number), its page cell one way and its curve the other; rms: the root mean square of the "
                "row's, the column's, or all the entries; bold: the best in its row, closest to agreement; –: no "
                "such point, or no number.")


# ── the summary's tables: a metric each (V174) ───────────────────────────────────────────────────────────

#: A ratio's bars: dark above its 1, warm below, the ends of the look's [summary] ratio_map.
DARK, WARM = document.Paint("ratio_map", 1.0), document.Paint("ratio_map", 0.0)

#: How a table's cells are shaded, by its rule, as its subtitle says.
SHADING = {"cost": "Shading: the darker a cell, the higher its cost. The palest is a value inside its good threshold; the darkest is "
                   "a value at its bad threshold, or the table's worst value if that is further.",
           "linear": "Shading: the darker a cell, the larger its value.",
           "ratio": "Shading: blue above 1, orange below, the darker the further from 1 (on a log scale, so 2 and 0.5 alike)."}


def _rule(name: str) -> str:
    """How a metric's cells are shaded: "ratio" for a number that is best at 1; "cost" for one with thresholds (the hinged
    cost, so a colour means the same on every table); "linear" for a descriptor."""
    m = M.REGISTRY[name]
    return "ratio" if m.polarity == "one" else "cost" if m.thresholds else "linear"


def _short(objects: list[str]) -> dict[str, str]:
    """Each object's column title: its short name without -x01-y01 when that stays unique."""
    import re
    names = {o: o.rsplit("/", 1)[-1] for o in objects}
    trimmed = {o: re.sub(r"-x01-y01$", "", n) for o, n in names.items()}
    return trimmed if len(set(trimmed.values())) == len(objects) else names


def _shade(fraction: float) -> document.Paint:
    """A cell's shade, `fraction` (0 to 1) along the look's [summary] map."""
    return document.Paint("map", fraction)


def _toward(fraction: float, dark: bool) -> document.Paint:
    """A ratio's or a difference's shade: `fraction` (0 to 1) from the look's [summary] ratio_map's middle (a ratio's
    1) toward its dark end, or toward its warm one."""
    f = min(max(fraction, 0.0), 1.0)
    return document.Paint("ratio_map", 0.5 + f / 2 if dark else 0.5 - f / 2)


def _fraction(name: str, st, rule: str, found: list[float]):
    """How dark a number's cell is, 0 to 1, among the numbers `found`, by a metric's rule."""
    if rule == "cost":
        m = M.REGISTRY[name]
        cost = lambda v: m.cost(v, st.thresholds.get(name))          # noqa: E731
        top = max([1.0] + [c for v in found if is_finite(c := cost(v))])
        return lambda v: min(cost(v) / top, 1.0) if is_finite(v) else 0.0   # a table past bad still tells its worst from its next
    low, high = min(found), max(found)
    spread = max([abs(math.log10(v)) for v in found if v > 0] + [0.0]) if rule == "ratio" else 0.0

    def fraction(value: float) -> float:
        if rule == "ratio":
            return 0.0 if not spread or value <= 0 else abs(math.log10(value)) / spread
        return 0.0 if high == low else (value - low) / (high - low)
    return fraction


def _rms(values) -> float:
    return math.sqrt(sum(v * v for v in values) / len(values))


def _mean(values: list[float], rule: str, st=None) -> float | None:
    """A row's or a point's number over pages: the `[ranking].over_pages` mean of its values (a ratio's above 0), the root mean square
    by default, so a page far off weighs more and no two pages cancel."""
    if rule == "ratio":
        values = [v for v in values if v > 0]
    if not values:
        return None
    if st is None or st.over_pages == "rms":
        return _rms(values)
    from stats import means
    return means.evaluate(st.over_pages, values)


def point_labels(rows: list[dict]) -> dict[str, str]:
    """Each point's name in the summary: its page cell · its label, in curve order."""
    points = {}
    for r in rows:
        points.setdefault(r["point"], f"{r['cell']} · {latex_label(r['curve'])}" if r.get("cell") else latex_label(r["curve"]))
    return points


def rows_of(rows: list[dict]) -> list[dict]:
    """The rows the summary reads: an overlay figure's curves are other objects of a point, not its own page."""
    return [r for r in rows if not str(r.get("object", "")).startswith("/overlay/")]


def means_of(rows: list[dict], key: str, st=None, ranked=None) -> dict[str, tuple[float, int]]:
    """Each point's number of a metric over the pages where it was compared, and their number: the engine's value (the
    `values` table's, its median over the pages) when `ranked` is given, else the rows' `over_pages` mean."""
    rule = _rule(key)
    by: dict[str, list[float]] = {}
    for r in rows:
        if not r["is_reference"] and is_finite(r.get(key)) and (rule != "ratio" or r[key] > 0):
            by.setdefault(r["point"], []).append(float(r[key]))
    if ranked is not None:
        told = {p.point: p.values.get(key) for p in ranked.points}
        return {p: (v if is_finite(v := told.get(p)) else None, len(found)) for p, found in by.items()}
    return {p: (_mean(v, rule, st), len(v)) for p, v in by.items()}


def distance(key: str, value) -> float | None:
    """How far a number is from agreement, smaller better: the metric's own orientation (Metric.oriented); a descriptor's
    number itself. None when it has none."""
    if not is_finite(value):
        return None
    m = M.REGISTRY[key]
    if m.polarity == "descriptor":
        return float(value)
    q = m.oriented(float(value))
    return None if q != q or math.isinf(q) and q > 0 else q


def _table(key: str, title: str, labels: list[str], headers: list[str], cells: list[list[tuple]], notes: tuple,
           tail: int = 0, bold: frozenset = frozenset(), groups: list | None = None, pinned: frozenset = frozenset()):
    """A table of the summary's document: `title`'s first line its title, the rest its subtitle; each cell (text,
    background, ink[, bold, align]); the rows in `bold` with their labels bold, those in `pinned` (a mean) last
    however the page sorts the table. With `groups` (each row's page cell, V197), a band names each group above its
    rows."""
    head, _, rest = title.partition("\n")
    rows, current = [], None
    for i, (label, line) in enumerate(zip(labels, cells)):
        if groups is not None and groups[i] != current:
            current = groups[i]
            rows.append(document.Row(current, band=True))
        rows.append(document.Row(label, [document.Cell(*cell) for cell in line], bold=i in bold, pinned=i in pinned))
    return document.Table(key, head, list(headers), rows, subtitle=rest, tail=tail, notes=tuple(notes))


def _parts(rows: list[dict]) -> dict[str, tuple[str, str]]:
    """Each point's page cell and its curve's label."""
    parts = {}
    for r in rows:
        parts.setdefault(r["point"], (r.get("cell") or "", latex_label(r["curve"])))
    return parts


def _grouped(order: list[str], parts: dict) -> bool:
    """Whether rows of these points are grouped under their cells' bands (V197): when they span two cells or
    more."""
    return len({parts[p][0] for p in order}) > 1 and all(parts[p][0] for p in order)


def _by_cell(order: list[str], parts: dict) -> list[str]:
    """The points with each cell's together, the cells in the order they first come, each cell's points in
    theirs."""
    cells = list(dict.fromkeys(parts[p][0] for p in order))
    return sorted(order, key=lambda p: cells.index(parts[p][0]))


def _notes_of(name: str, st, notes: dict) -> None:
    notes[f"stat-{name}"] = M.describe(name, st.thresholds.get(name))


def _ranking(rows: list[dict], key: str, notes: dict, st, ranked=None):
    """A metric's ranking (V174): each point's mean over the pages where it was compared, as sorted bars, best first (a
    ratio: closest to 1 first, bars from 1); None when no point has one."""
    rule = _rule(key)
    rows = rows_of(rows)
    points, means = point_labels(rows), means_of(rows, key, st, ranked)
    means = {p: v for p, v in means.items() if v[0] is not None}
    if not means:
        return None
    ratio = rule == "ratio"
    ranked = sorted(means, key=lambda p: (distance(key, means[p][0]), points[p]))
    polarity = M.REGISTRY[key].polarity
    order = "closest to 1 first, bars from 1: blue above, orange below" if ratio else "highest first" if polarity == "higher" \
        else "closest to 0 first" if polarity == "zero" else "lowest first"
    name = M.title_of(key)
    notes[f"ranking-{key}"] = RANKING_NOTE.format(name=name, order=order)
    _notes_of(key, st, notes)
    notes["compared"] = COMPARED
    values = [means[p][0] for p in ranked]
    if document.any_cut([v - 1.0 if ratio else max(v, 0.0) for v in values]):
        order += ". " + document.CUT_KEY                                       # V205
    return document.Ranking(f"{key}-ranking", f"{name}: each point's median over its pages (pages compared)",
                         [f"{points[p]}  ({means[p][1]})" for p in ranked], values,
                         subtitle=order, base=1.0 if ratio else 0.0,
                         colours=(DARK, WARM) if ratio else (SERIES, SERIES),
                         notes=("legend", f"ranking-{key}", f"stat-{key}", "compared"))


def _crossed(rows: list[dict], key: str, notes: dict, st, ranked=None):
    """A metric's page cells against its curves (V198): each entry that point's mean over its pages (as its
    ranking's), the longer list down the rows, a mean column and a mean row, each row's best bold. None with one cell,
    when no curve is in two cells, or when a cell repeats a label."""
    rule = _rule(key)
    rows = rows_of(rows)
    parts, means = _parts(rows), means_of(rows, key, st, ranked)
    cells = list(dict.fromkeys(c for c, _ in parts.values()))
    curves = list(dict.fromkeys(v for _, v in parts.values()))
    if len(cells) < 2 or len(curves) < 2 or not all(cells) or len(set(parts.values())) < len(parts):
        return None
    if not any(sum(1 for _, v in parts.values() if v == curve) > 1 for curve in curves):
        return None                                     # no curve in two cells: nothing crosses
    grid_ = {parts[p]: means[p][0] for p in parts if p in means and means[p][0] is not None}
    found = [v for v in grid_.values() if rule != "ratio" or v > 0]
    if not found:
        return None
    down, across = (cells, curves) if len(cells) >= len(curves) else (curves, cells)

    def entry(r, c):
        return grid_.get((r, c) if down is cells else (c, r))
    row_means = {r: _mean([v for c in across if (v := entry(r, c)) is not None], rule, st) for r in down}
    column_means = {c: _mean([v for r in down if (v := entry(r, c)) is not None], rule, st) for c in across}
    overall = _mean(found, rule, st)
    scale = _fraction(key, st, rule, [v for v in found + list(row_means.values()) + list(column_means.values())
                                      if v is not None and (rule != "ratio" or v > 0)])

    def cell(value, bold=False):
        if value is None:
            return ("–", SURFACE, MUTED, False)
        f = scale(value)
        shade = _toward(f, value >= 1) if rule == "ratio" else _shade(f)
        return (shown_value(value), shade, "white" if f > 0.55 else INK, bold)
    styled = []
    for r in down:
        values = [entry(r, c) for c in across]
        near = [d for v in values if (d := distance(key, v)) is not None]
        best = min(near) if near else None
        styled.append([cell(v, best is not None and distance(key, v) == best) for v in values] + [cell(row_means[r])])
    styled.append([cell(column_means[c]) for c in across] + [cell(overall)])
    notes["crossed"] = CROSSED_NOTE
    _notes_of(key, st, notes)
    notes["compared"] = COMPARED
    way = "page cells against curves" if down is cells else "curves against page cells"
    return _table(f"{key}-crossed", f"{M.title_of(key)}: {way}\n{SHADING[rule]} Bold: the best in its row.", list(down) + ["rms"],
                  list(across) + ["rms"], styled, ("legend", "crossed", f"stat-{key}", "compared"), tail=1,
                  bold=frozenset({len(down)}), pinned=frozenset({len(down)}))


def _natural(objects) -> list[str]:
    """Objects in natural order: d2 before d10."""
    import re
    return sorted(objects, key=lambda o: [int(s) if s.isdigit() else s for s in re.split(r"(\d+)", o)])


def _table_of(rows: list[dict], key: str, notes: dict, st, ranked=None):
    """A metric's table (V174): a row per point (in curve order, its page cell before its label) and a column per
    object, each cell the point's number on that object's page, then its mean; the reference curve's cell says "ref", a
    missing one "–". Shaded by its rule, its text white on dark. None when no point has a number."""
    rule = _rule(key)
    rows = rows_of(rows)
    points, parts, cells = point_labels(rows), _parts(rows), {}
    for r in rows:
        cells[(r["point"], r["object"])] = r
    objects = _natural({r["object"] for r in rows})
    if not points or not objects:
        return None
    short = _short(objects)
    references = sorted({str(r["reference"]) for r in rows})

    def number(point, obj):
        r = cells.get((point, obj))
        return None if r is None or r["is_reference"] or not is_finite(r.get(key)) else float(r[key])
    told = {p: v[0] for p, v in means_of(rows, key, st, ranked).items()} if ranked is not None else None
    means = {point: told.get(point) if told is not None else _mean([v for o in objects if (v := number(point, o)) is not None],
                                                                   rule, st) for point in points}
    found = [v for p in points for o in objects if (v := number(p, o)) is not None]
    if rule == "ratio":
        found = [v for v in found if v > 0]
    if not found:
        return None
    scale = _fraction(key, st, rule, found)
    styled = []
    for point in points:
        row = []                                                # (text, background, ink) a cell
        for obj in objects + [None]:                            # None: the mean
            r = cells.get((point, obj)) if obj is not None else None
            value = means[point] if obj is None else number(point, obj)
            if r is not None and r["is_reference"]:
                row.append(("ref", SURFACE, MUTED))
            elif value is None:
                row.append(("–", SURFACE, MUTED))
            else:
                f = scale(value)
                shade = _toward(f, value >= 1) if rule == "ratio" else _shade(f)
                row.append((shown_value(value), shade, "white" if f > 0.55 else INK))
        styled.append(row)
    against = (f" against {', '.join(latex_label(r) for r in references)}" if len(references) <= 2
               else " against each page's reference")
    _notes_of(key, st, notes)
    notes["table"], notes["compared"] = TABLE_NOTE, COMPARED
    order = list(points)
    grouped = _grouped(order, parts)
    if grouped:
        at = {p: i for i, p in enumerate(order)}
        order = _by_cell(order, parts)
        styled = [styled[at[p]] for p in order]
    return _table(key, f"{M.title_of(key)}{against}\n{SHADING[rule]}",
                  [parts[p][1] if grouped else points[p] for p in order],
                  [short[o] for o in objects] + ["median" if told is not None else "rms"], styled,
                  ("legend", f"stat-{key}", "compared", "table"), tail=1,
                  groups=[parts[p][0] for p in order] if grouped else None)
