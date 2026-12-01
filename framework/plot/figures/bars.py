"""statistics.csv as bar graphs (V162, V164): results/…/statistics/<set>/bars/<cell>/<object>.<fmt>, one per drawn
page, and the summary (V174). Drawing only: the numbers are stats/ (metrics and means from the engine's measured bins), the
losses are stats/ranking.py's, the sentences are the registries' notes (stats/metrics.py).

The summary is a document (V196): `summary_model` builds it as document.py's model, and typeset.py sets it in LaTeX on A4
portrait pages (summary_of). Up front, the reading key and the whole record of how the numbers were made (stats/ranking.py's Method). Then the
leaderboard, a row a point in the engine's order (its rank, its quantities, its loss, its worst page, a column a category,
its n_eff, its gate when vetoed: unnumbered and last) and each point's metric values; the marginals; a section per category
that has a metric on (what it asks, a ranking by its cost), and with `[ranking].detail` after it a section for each of its
metrics (a ranking, its page cells against its curves and a table, a row per point and a column per object); the baseline;
a head-to-head section only for the pages
`[ranking].head_to_head` names. Under every table, its "Made by": the record's sentences that shaped it; a presenter states
no rule of its own. statistics/<set>/summary.pdf holds
every page; a PNG or SVG is a file a page in statistics/<set>/summary/, numbered in the PDF's order (summary_01.png, …).
Each page ends with its items' notes, each once. Matplotlib (the conda base's), Agg.

A page's image is the panels of the metrics on, in the grid that gives each bar the most height, one bar per curve in
the page's order, each metric on its own axis (no two scales on one): one series, one colour; the values at the bars'
tips, in text ink; the reference curve (a page without data) is named, not drawn. Rows are statstable.statistics_of's
(runner/statstable.py).
"""

from __future__ import annotations

import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from runner import plugins
from runner.errors import HeimdallError
from runner.palettes import load as load_palettes
from stats import metrics as M
from stats import ranking as S

document = plugins.load(Path(__file__).with_name("document.py"), "document")
webpage = plugins.load(Path(__file__).with_name("webpage.py"), "webpage")
typeset = plugins.load(Path(__file__).with_name("typeset.py"), "typeset")
layout = plugins.load(Path(__file__).with_name("layout.py"), "layout")

SERIES = document.SERIES         # one series: the palette's first categorical slot
INK, MUTED, GRID, SURFACE = document.INK, document.MUTED, document.GRID, document.SURFACE

#: What each summary page's number is and how the engine computes it (as Paint did, in the deleted
#: src/Apps/Paint/Transform.hh), as its footnote.
COMPARED = ("Each page as drawn (after voiding, alignment and normalisation), over its x span (after auto-range and the gutters), against its "
            "reference: the page's data, else its first curve. Compared bins: the reference's bins that the curve "
            "covers exactly, its own bins summed onto them.")
TABLE_NOTE = ("A row per point (its label, under its page cell's band), a column per object; rms: the root mean square of the "
              "row's numbers. ref: the page's reference curve itself (compared with nothing); –: no number (no bins "
              "compared, or not on that page).")
RANKING_NOTE = ("Per point (its page cell · its label), the {mean} of its {name} over the pages where it was "
                "compared (their number in brackets), {order}.")
CROSSED_NOTE = ("Page cells against curves: each entry a point's mean over the pages where it was compared "
                "(its ranking's number), its page cell one way and its curve the other; rms: the root mean square of the "
                "row's, the column's, or all the entries; bold: the best in its row, closest to agreement; –: no "
                "such point, or no number.")

#: A page image's grids of panels (columns); a panel's least width, the room around a panel row
#: (its title, its x labels, the gap), the space between panels, a bar's most and least height, inches.
GRIDS = (2, 3, 6)
PANEL, PANEL_ROOM, PANEL_GAP, MOST_BAR, LEAST_BAR = 1.4, 0.75, 0.3, 0.32, 0.12
STRIP = 0.35                                                    # the page image's title strip
KEY = 0.3                                                       # its foot: what an orange or a pink bar means (V205)


def _finite(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _infinite(value) -> bool:
    return isinstance(value, float) and math.isinf(value)


def _shown(value: float) -> str:
    return f"{value:,.0f}" if 100 <= abs(value) < 1e6 else f"{value:.3g}"


def _label(text: str) -> str:
    """A curve label as mathtext reads it: its $…$ kept, unbalanced dollars dropped."""
    from runner.labels import mathtext
    try:
        return mathtext(text)
    except Exception:                                   # a label mathtext cannot take is drawn as written
        return text.replace("$", "")


def _style(ax, labels: list[str]) -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors=MUTED, labelsize=7, length=0)
    from matplotlib.ticker import MaxNLocator
    ax.xaxis.set_major_locator(MaxNLocator(4))                  # a narrow panel's numbers apart
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_ylim(len(labels) - 0.5, -0.5)               # the page's first curve on top



def _bars(ax, values: list, notes: list[str], size: float = 8, panel: float = 2.0) -> bool:
    """Thin bars from one zero line, each value at its tip; a missing value says why. The axis runs both ways from 0
    (a mean ratio may be below it), as far as document.reach: a bar far beyond the rest is cut at the axis's end, its
    value beside with » (or « below 0); blue above 0 and orange below, violet and golden yellow when cut, pink and
    red when absurd or infinite (document.colour_of). Beside the bars
    is room for their values as measured, in a panel `panel` inches wide, so no text is drawn off it (V205: one
    10⁸ pixels off it was more than FreeType could raster). Whether a bar was cut."""
    finite = [v for v in values if _finite(v)]
    reach = document.reach(finite) or 1.0
    absurd = document.absurd_from(finite)
    said: dict[int, tuple[float, str, str]] = {}
    for i, value in enumerate(values):
        if _finite(value) or _infinite(value):
            drawn = min(reach, max(-reach, value))
            text = _shown(value) if _finite(value) else ("∞" if value > 0 else "−∞")
            if drawn != value:
                text = document.CUT[0] + text if drawn >= 0 else text + document.CUT[1]
            said[i] = (drawn, text, document.colour_of(value, reach, absurd))
    high = max([drawn for drawn, _, _ in said.values()] + [0.0])
    low = min([drawn for drawn, _, _ in said.values()] + [0.0])
    span = (high - low) or reach
    gap = 0.04                                                    # inches from a bar's tip to its value
    right = max([document.width(text, size) for drawn, text, _ in said.values() if drawn >= 0] + [0.0]) + gap
    left = max([document.width(text, size) + gap for drawn, text, _ in said.values() if drawn < 0] + [0.0])
    per_inch = span / max(panel - left - right, 0.3 * panel)       # the bars keep a third of the panel at least
    for i, note in enumerate(notes):
        if i not in said:
            ax.text(gap * per_inch, i, note, va="center", ha="left", color=MUTED, fontsize=size, style="italic")
            continue
        drawn, text, colour = said[i]
        ax.barh(i, drawn, height=0.55, color=colour, edgecolor=SURFACE, linewidth=1)
        ax.text(drawn + gap * per_inch if drawn >= 0 else drawn - gap * per_inch, i, text, va="center",
                ha="left" if drawn >= 0 else "right", color=INK, fontsize=size)
    ax.set_xlim(low - left * per_inch, high + right * per_inch)
    return any(colour not in (document.ABOVE, document.BELOW) for _, _, colour in said.values())



def panels(names=None) -> list[tuple[str, str]]:
    """A page image's panels: the metrics `names` (the default metrics when None) as (name, title)."""
    return [(n, M.title_of(n)) for n in (names if names is not None else default_names())]


def default_names() -> list[str]:
    """The metrics scored by default: the default preset's [ranking] metrics."""
    from stats import presets
    return list(presets.ranking_metrics())


def grid(curves: int, label: float, panels: int = 6) -> tuple[int, int, float, int]:
    """A page image's grid for `curves` curves whose labels take `label` inches, of `panels` panels: (columns, rows, a
    bar's height, curves a page). The grid gives each bar the most height with every panel at least PANEL wide (the
    narrowest when none does); a bar is at most MOST_BAR, and below LEAST_BAR the curves continue on further pages, in
    the grid that holds the most."""
    room = document.A4[1] - 2 * document.EDGE - STRIP - KEY
    options = list(dict.fromkeys((min(c, panels), -(-panels // min(c, panels))) for c in GRIDS))
    fits = [(c, r) for c, r in options if (document.WIDTH - label - (c - 1) * PANEL_GAP) / c >= PANEL] or [options[0]]
    each = {g: (room - g[1] * PANEL_ROOM) / g[1] for g in fits}               # a panel's height for bars
    best = max(fits, key=lambda g: each[g])
    if each[best] / max(curves, 1) >= LEAST_BAR:
        return best[0], best[1], min(MOST_BAR, each[best] / max(curves, 1)), max(curves, 1)
    per = max(1, int(each[best] // LEAST_BAR))
    return best[0], best[1], min(MOST_BAR, each[best] / per), per


def _number(value):
    """A cell's number, whether read as text or typed: None when it has none."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) or math.isinf(value) else None


def _page_figure(rows: list[dict], title: str, columns: int, bar: float, label: float, shown):
    """One A4 page of a page's statistics: a panel a metric of `shown` ((name, title)s) in `columns` columns, a bar per curve."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    fig = Figure(figsize=document.A4, facecolor=SURFACE)              # no pyplot: nothing global to close (round 25)
    FigureCanvasAgg(fig)
    w, h = document.A4
    labels = [_label(r["curve"]) for r in rows]
    panel = (document.WIDTH - label - (columns - 1) * PANEL_GAP) / columns
    height = bar * len(rows)
    size = 8 if bar >= 0.16 else 7
    reference = rows[0]["reference"] if rows else ""
    fig.text(document.SIDE / w, 1 - (document.EDGE + STRIP / 2) / h, f"{title}  ·  against {_label(reference)}",
             color=MUTED, fontsize=9, ha="left", va="center")
    cut = False
    for k, (key, name) in enumerate(shown):
        r, c = divmod(k, columns)
        left = document.SIDE + label + c * (panel + PANEL_GAP)
        top = document.EDGE + STRIP + r * (height + PANEL_ROOM) + 0.25
        ax = fig.add_axes((left / w, 1 - (top + height) / h, panel / w, height / h))
        notes = ["reference" if r_["is_reference"] else "no value" for r_ in rows]
        values = [None if r_["is_reference"] else _number(r_.get(key)) for r_ in rows]
        _style(ax, labels)
        cut = _bars(ax, values, notes, size, panel) or cut
        if key in M.REGISTRY and M.REGISTRY[key].polarity == "one":
            ax.axvline(1, color=MUTED, linewidth=0.8, linestyle=":")          # the reference's own
        ax.set_title(name, color=INK, fontsize=9, loc="left")
        ax.set_yticks(range(len(labels)), labels if c == 0 else [""] * len(labels), color=INK, fontsize=size)
    if cut:                                                     # the key, at the page's foot
        fig.text(document.SIDE / w, document.EDGE / h, "\n".join(document.wrap(document.CUT_KEY, document.WIDTH, 7)), color=MUTED,
                 fontsize=7, ha="left", va="bottom")
    return fig


def page(rows: list[dict], target: Path, formats: list[str], title: str, names=None) -> list[Path]:
    """One page's statistics on A4: a panel a metric on (`names`, else the default ones), a bar per curve; more curves
    than a page holds continue on further pages (`target`.pdf holds them all, `target`_NN.png one each)."""
    shown = panels(names)
    label = max([document.width(_label(r["curve"]), 8) for r in rows] + [0.5]) + 0.12
    columns, _, bar, per = grid(len(rows), label, len(shown))
    chunks = [rows[s:s + per] for s in range(0, len(rows), per)] or [rows]
    written = []
    target.parent.mkdir(parents=True, exist_ok=True)
    import matplotlib
    undated = {"pdf": {"CreationDate": None}, "svg": {"Date": None}}             # the same bytes from the same rows
    pdf_pages: list = []
    # fonts embedded as TrueType, as a page's (round 25 P4.5); a PdfPages writes its fonts as it closes, so inside
    with matplotlib.rc_context({"pdf.fonttype": 42, "ps.fonttype": 42, "svg.hashsalt": "heimdall"}):
        try:
            _write(chunks, target, formats, title, columns, bar, label, shown, undated, written, pdf_pages)
        finally:
            for pdf in pdf_pages:
                pdf.close()
    return written


def _write(chunks, target, formats, title, columns, bar, label, shown, undated, written, pdf_pages) -> None:
    """Each chunk's figure saved in each format, a PDF of several chunks as one PdfPages (kept in `pdf_pages`)."""
    for number, chunk in enumerate(chunks, 1):
        fig = _page_figure(chunk, title if len(chunks) == 1 else f"{title} ({number}/{len(chunks)})",
                           columns, bar, label, shown)
        for fmt in formats:
            if fmt == "pdf" and len(chunks) > 1:
                if not pdf_pages:
                    from matplotlib.backends.backend_pdf import PdfPages
                    pdf_pages.append(PdfPages(target.with_suffix(".pdf"), metadata=undated["pdf"]))
                    written.append(target.with_suffix(".pdf"))
                pdf_pages[0].savefig(fig, facecolor=SURFACE)
                continue
            path = target.with_suffix(f".{fmt}") if len(chunks) == 1 else \
                target.with_name(f"{target.name}_{number:02d}.{fmt}")
            fig.savefig(path, dpi=150, facecolor=SURFACE, **({"metadata": undated[fmt]} if fmt in undated else {}))
            written.append(path)


# ── the summary's tables: a metric each (V174) ───────────────────────────────────────────────────────────

_COLOURS = load_palettes()                          # palettes.toml's [report]
LIGHT, DARK = _COLOURS.rgb("scale_light"), _COLOURS.rgb("scale_dark")          # one hue, light to dark
NEUTRAL, WARM = _COLOURS.rgb("ratio_neutral"), _COLOURS.rgb("ratio_warm")      # a ratio's 1, and below it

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


def _shade(fraction: float, low=LIGHT, high=DARK) -> tuple:
    f = min(max(fraction, 0.0), 1.0)
    return tuple(a + (b - a) * f for a, b in zip(low, high))


def _fraction(name: str, st, rule: str, found: list[float]):
    """How dark a number's cell is, 0 to 1, among the numbers `found`, by a metric's rule."""
    if rule == "cost":
        m = M.REGISTRY[name]
        cost = lambda v: m.cost(v, st.thresholds.get(name))          # noqa: E731
        top = max([1.0] + [c for v in found if _finite(c := cost(v))])
        return lambda v: min(cost(v) / top, 1.0) if _finite(v) else 0.0   # a table past bad still tells its worst from its next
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


def _points(rows: list[dict]) -> dict[str, str]:
    """Each point's name in the summary: its page cell · its label, in curve order."""
    points = {}
    for r in rows:
        points.setdefault(r["point"], f"{r['cell']} · {_label(r['curve'])}" if r.get("cell") else _label(r["curve"]))
    return points


def _rows_of(rows: list[dict]) -> list[dict]:
    """The rows the summary reads: an overlay figure's curves are other objects of a point, not its own page."""
    return [r for r in rows if not str(r.get("object", "")).startswith("/overlay/")]


def _means(rows: list[dict], key: str, st=None) -> dict[str, tuple[float, int]]:
    """Each point's mean of a metric over the pages where it was compared, and their number."""
    rule = _rule(key)
    by: dict[str, list[float]] = {}
    for r in rows:
        if not r["is_reference"] and _finite(r.get(key)) and (rule != "ratio" or r[key] > 0):
            by.setdefault(r["point"], []).append(float(r[key]))
    return {p: (_mean(v, rule, st), len(v)) for p, v in by.items()}


def _distance(key: str, value) -> float | None:
    """How far a number is from agreement, smaller better: the metric's own orientation (Metric.oriented); a descriptor's
    number itself. None when it has none."""
    if not _finite(value):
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
        parts.setdefault(r["point"], (r.get("cell") or "", _label(r["curve"])))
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


def _ranking(rows: list[dict], key: str, notes: dict, st):
    """A metric's ranking (V174): each point's mean over the pages where it was compared, as sorted bars, best first (a
    ratio: closest to 1 first, bars from 1); None when no point has one."""
    rule = _rule(key)
    rows = _rows_of(rows)
    points, means = _points(rows), _means(rows, key, st)
    means = {p: v for p, v in means.items() if v[0] is not None}
    if not means:
        return None
    ratio = rule == "ratio"
    ranked = sorted(means, key=lambda p: (_distance(key, means[p][0]), points[p]))
    polarity = M.REGISTRY[key].polarity
    order = "closest to 1 first, bars from 1: blue above, orange below" if ratio else "highest first" if polarity == "higher" \
        else "closest to 0 first" if polarity == "zero" else "lowest first"
    name = M.title_of(key)
    notes[f"ranking-{key}"] = RANKING_NOTE.format(name=name, order=order, mean=_mean_name(st))
    _notes_of(key, st, notes)
    notes["compared"] = COMPARED
    values = [means[p][0] for p in ranked]
    if document.any_cut([v - 1.0 if ratio else max(v, 0.0) for v in values]):
        order += ". " + document.CUT_KEY                                       # V205
    return document.Ranking(f"{key}-ranking", f"{name}: each point's {_mean_name(st)} over its pages (pages compared)",
                         [f"{points[p]}  ({means[p][1]})" for p in ranked], values,
                         subtitle=order, base=1.0 if ratio else 0.0,
                         colours=(DARK, WARM) if ratio else (SERIES, SERIES),
                         notes=("legend", f"ranking-{key}", f"stat-{key}", "compared"))


def _mean_name(st) -> str:
    return "root mean square" if st is None or st.over_pages == "rms" else st.over_pages.replace("_", " ")


def _crossed(rows: list[dict], key: str, notes: dict, st):
    """A metric's page cells against its curves (V198): each entry that point's mean over its pages (as its
    ranking's), the longer list down the rows, a mean column and a mean row, each row's best bold. None with one cell,
    when no curve is in two cells, or when a cell repeats a label."""
    rule = _rule(key)
    rows = _rows_of(rows)
    parts, means = _parts(rows), _means(rows, key, st)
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
        pole = (NEUTRAL, DARK if value >= 1 else WARM) if rule == "ratio" else (LIGHT, DARK)
        return (_shown(value), _shade(f, *pole), "white" if f > 0.55 else INK, bold)
    styled = []
    for r in down:
        values = [entry(r, c) for c in across]
        near = [d for v in values if (d := _distance(key, v)) is not None]
        best = min(near) if near else None
        styled.append([cell(v, best is not None and _distance(key, v) == best) for v in values] + [cell(row_means[r])])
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


def _table_of(rows: list[dict], key: str, notes: dict, st):
    """A metric's table (V174): a row per point (in curve order, its page cell before its label) and a column per
    object, each cell the point's number on that object's page, then its mean; the reference curve's cell says "ref", a
    missing one "–". Shaded by its rule, its text white on dark. None when no point has a number."""
    rule = _rule(key)
    rows = _rows_of(rows)
    points, parts, cells = _points(rows), _parts(rows), {}
    for r in rows:
        cells[(r["point"], r["object"])] = r
    objects = _natural({r["object"] for r in rows})
    if not points or not objects:
        return None
    short = _short(objects)
    references = sorted({str(r["reference"]) for r in rows})

    def number(point, obj):
        r = cells.get((point, obj))
        return None if r is None or r["is_reference"] or not _finite(r.get(key)) else float(r[key])
    means = {point: _mean([v for o in objects if (v := number(point, o)) is not None], rule, st) for point in points}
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
                pole = (NEUTRAL, DARK if value >= 1 else WARM) if rule == "ratio" else (LIGHT, DARK)
                row.append((_shown(value), _shade(f, *pole), "white" if f > 0.55 else INK))
        styled.append(row)
    against = (f" against {', '.join(_label(r) for r in references)}" if len(references) <= 2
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
                  [short[o] for o in objects] + ["rms"], styled, ("legend", f"stat-{key}", "compared", "table"), tail=1,
                  groups=[parts[p][0] for p in order] if grouped else None)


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


def _on(rows: list[dict], st) -> list[str]:
    """The metrics on that the rows have a number for, grouped by category in the registry's order."""
    have = [n for n in st.metrics if any(_number(r.get(n)) is not None for r in rows)]
    categories = list(M.CATEGORIES)
    named = list(st.metrics)
    return sorted(have, key=lambda n: (categories.index(M.REGISTRY[n].category), named.index(n)))


def _made(item, lines: list[str]) -> list:
    """`item` and the "Made by" under it: the record's sentences that shaped its numbers."""
    return [item, document.Text(f"{item.key}-made", "Made by", [("", line, "", False) for line in lines], aside=True)]


def _shown_points(rows: list[dict], ranked) -> tuple[list, bool]:
    """The ranked points these rows hold, in the engine's order, and whether they are banded by cell (the engine ranks a cell
    apart, and there are two cells or more)."""
    held = {(r["point"], r.get("cell") or "") for r in rows}             # a point is its name in its cell
    shown = [s for s in ranked.points if (s.point, s.cell) in held]
    return shown, not ranked.flat and len({s.cell for s in shown}) > 1 and all(s.cell for s in shown)


def _ranked_rows(shown: list, banded: bool, cells_of, label_of) -> list:
    """A row a point in the engine's order: a band a cell when banded; a rule (a band) over the vetoed; past the first CUT_AT
    passing points, rows the web page alone holds, and in the PDF a band that says how many."""
    out, cell, rule, passing, at = [], None, False, 0, None
    for s in shown:
        if banded and s.cell != cell:
            cell, rule = s.cell, False
            out.append(document.Row(cell, band=True))
        if s.vetoed and not rule:
            rule = True
            out.append(document.Row(f"{cell} · vetoed" if banded else "vetoed", band=True))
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
    return ("∞" if math.isinf(v) else _shown(v), _shade(f), "white" if f > 0.55 else INK)


def _leaderboard(rows: list[dict], names: list[str], st, notes: dict, ranked) -> list:
    """The leaderboard: a row a point in the engine's order (flat, or banded by cell), its rank (none when vetoed), its value of
    each varied quantity, its loss, its worst page and that page's loss, a column a category, its n_eff, and its gate when a
    point is vetoed; then the metric values: each point's median of each metric on, in the same order. Each with its "Made by"."""
    rows = _rows_of(rows)
    points, parts = _points(rows), _parts(rows)
    shown, banded = _shown_points(rows, ranked)
    if not shown:
        return []
    quantities = list(S.varied(ranked.values, {s.point for s in shown}))
    categories = [c for c in M.CATEGORIES if any(M.REGISTRY[n].category == c for n in names)]
    vetoed = any(s.vetoed for s in shown)
    top = max([1.0] + [v for s in shown for v in (s.loss, s.worst_loss, *s.categories.values()) if math.isfinite(v)])
    headers = ["rank", *quantities, *(_header(h) for h in S.BOARD_HEADERS),
               *(f"{M.CATEGORIES[c]} {LOSS}" for c in categories), f"n_eff {_glyph('n_eff')}"] + \
        (["gate"] if vetoed else []) + (["dominated"] if st.dominated else [])

    def label(s):
        return parts[s.point][1] if banded else points[s.point]

    def board(s):
        given = ranked.values.get(s.point, {})
        n_eff = s.values.get("n_eff", math.nan)
        cells = [(str(s.rank) if s.rank else "", SURFACE, INK),
                 *((str(given.get(q, "–")), SURFACE, INK, False, "left") for q in quantities),
                 _cost_cell(s.loss, top), (s.worst_page.rsplit("/", 1)[-1] if s.worst_page else "–", SURFACE, INK, False, "left"),
                 _cost_cell(s.worst_loss, top), *(_cost_cell(s.categories.get(c, math.nan), top) for c in categories),
                 (_shown(n_eff) if _finite(n_eff) else "–", SURFACE, INK)]
        if vetoed:
            cells.append((s.gate_reason, SURFACE, INK, False, "left"))
        if st.dominated:
            cells.append(("yes", SURFACE, INK) if s.dominated else ("–", SURFACE, MUTED) if s.dominated is None else ("", SURFACE, INK))
        return cells
    leaderboard = document.Table("leaderboard", "Leaderboard", headers, _ranked_rows(shown, banded, board, label),
                              subtitle=SHADING["cost"], notes=("legend",))
    scales = {n: _fraction(n, st, "cost", [v for s in shown if _finite(v := s.values.get(n))]) for n in names}

    def value(s, n):
        v = s.values.get(n, math.nan)
        if not _finite(v):
            return ("–", SURFACE, MUTED)
        f = scales[n](v)
        return (_shown(v), _shade(f), "white" if f > 0.55 else INK)
    values = document.Table("metric-values", "Metric values", [f"{n} {_glyph(n)}" for n in names],
                         _ranked_rows(shown, banded, lambda s: [value(s, n) for n in names], label),
                         subtitle=SHADING["cost"], notes=("legend",))
    return _made(leaderboard, ranked.method.made_by("leaderboard")) + _made(values, ranked.method.made_by("values", names))


def _category_sections(rows: list[dict], names: list[str], st, notes: dict, ranked, detail=()) -> list:
    """A section a category with a metric on: what it asks and each metric (its polarity, what it is, its thresholds), one
    ranking of the points by the category's cost (the vetoed last and marked). After it, a section a metric of `detail` (every
    one with `[ranking].detail`): its ranking, its page cells against its curves, and its table."""
    sections = []
    rows_ = _rows_of(rows)
    points = _points(rows_)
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
    """A metric's own section: its ranking, its page cells against its curves and its table, each with its "Made by"; None
    when it has no number."""
    made = ranked.method.made_by("detail", [key])
    drawn = []
    for item in (_ranking(rows, key, notes, st), _crossed(rows, key, notes, st), _table_of(rows, key, notes, st)):
        if item is not None:
            drawn += _made(item, made)
    return document.Section(key, M.title_of(key), drawn) if drawn else None


def _matches(rows: list[dict], st, notes: dict, ranked) -> list:
    """The head-to-head section: for each page `[ranking].head_to_head` names, its curves pairwise, the row's loss less the
    column's (blue: the row's curve is better), each pair on its own and no wins counted."""
    rows = _rows_of(rows)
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
        parts = _parts(rows)                                # a page holds one cell's points: their labels alone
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
                                _shade(f, NEUTRAL, DARK if v < 0 else WARM), "white" if f > 0.55 else INK))
            row.append((_shown(losses[a]) if losses.get(a) == losses.get(a) else "–", SURFACE, INK))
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
    return f"×{math.exp(x):.2f}" if _finite(x) else "–"


def _key_metrics(marginal, names: list[str], st, ranked) -> list:
    """The key metrics under a marginal: a row a value, a column a metric of the leaderboard's "Metric values", each cell
    the median over the value's points of their medians over their pages (ranking.key_metrics), shaded by cost as there."""
    found = S.key_metrics(ranked, ranked.values, marginal, names)
    scales = {n: _fraction(n, st, "cost", [v for cells in found.values() if _finite(v := cells[n])]) for n in names}

    def cell(n, v):
        if not _finite(v):
            return ("–", SURFACE, MUTED)
        f = scales[n](v)
        return (_shown(v), _shade(f), "white" if f > 0.55 else INK)
    table = _table(f"key-metrics-{marginal.quantity}", f"Key metrics by {marginal.quantity}\n{SHADING['cost']}", list(found),
                   [f"{n} {_glyph(n)}" for n in names], [[cell(n, cells[n]) for n in names] for cells in found.values()],
                   ("legend",))
    return _made(table, ranked.method.made_by("key_metrics", names, marginal.quantity))


def _marginals(rows: list[dict], st, notes: dict, ranked, names: list[str] = ()) -> list:
    """The marginals section: a headline a quantity above the tables, then for each quantity (`[ranking].by`, else every varied
    one) a row a value, ordered by the matched effect: e^E against its peers (its strata) with its standard error, against the
    best value, the typical loss e^M, the peer groups matched, those set aside, the slice's vetoed points and its groups with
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
                f"{_times(r.vs_best)} ± {r.vs_best_se:.2f}" if _finite(r.vs_best) and _finite(r.vs_best_se) else _times(r.vs_best)
            styled.append([(_times(r.effect) + (f" ({r.mark})" if r.mark else ""), *shade), (f"{r.effect_se:.2f}" if _finite(r.effect_se) else "–", SURFACE, INK),
                           (against, *shade), (f"{math.exp(r.level):.2f}" if _finite(r.level) else "–", SURFACE, INK),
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
    parts = _parts(_rows_of(rows))
    objects = _natural({o for r in result.rows for o in r.objects})
    shown = [r for r in result.rows if not r.is_baseline] or result.rows
    biggest = max([abs(v) for r in shown for v in [r.delta, *r.objects.values()] if math.isfinite(v)] + [1e-12])

    def delta(v):
        if v is None or v != v:
            return ("–", SURFACE, MUTED)
        f = min(abs(v) / biggest, 1.0) if math.isfinite(v) else 1.0
        return (_shown_delta(v), _shade(f, NEUTRAL, DARK if v < 0 else WARM), "white" if f > 0.55 else INK)
    by_cell = list(dict.fromkeys(r.cell for r in result.rows))
    banded = len(by_cell) > 1 and all(by_cell)
    ordered = [r for c in by_cell for r in sorted((r for r in result.rows if r.cell == c), key=lambda r: r.delta)]
    labels = [(f"{parts[r.point][1]}" if banded and r.point in parts else f"{r.cell} · {r.point}" if r.cell else r.point)
              + (" (baseline)" if r.is_baseline else "") for r in ordered]
    styled = [[(_shown(r.loss), SURFACE, INK), (_shown(r.base), SURFACE, INK), delta(r.delta)] +
              [delta(r.objects.get(o)) for o in objects] for r in ordered]
    given = ", ".join(f"{k} = {v}" for k, v in result.filter.items())
    notes["baseline"] = (f"Each point against the point equal to it on every quantity but {', '.join(result.filter)}, which take the "
                         f"values {given}: its loss less the baseline's, and its page loss less the baseline's on each object. "
                         "Negative (blue): better than the baseline.")
    table = _table("baseline", f"Baseline: {given}\nΔ against the baseline point; negative is better", labels,
                   [f"loss {LOSS}", f"baseline {LOSS}", f"Δloss {LOWER}"] + [o.replace("-x01-y01", "") for o in objects],
                   styled, ("legend", "baseline"), groups=[r.cell for r in ordered] if banded else None)
    if result.unmatched:
        notes["unmatched"] = "Unmatched: points with no baseline partner, so no Δ: " + "; ".join(
            f"{c + ' · ' if c else ''}{p} ({why})" for c, p, why in result.unmatched) + "."
        table.notes = table.notes + ("unmatched",)
    return [document.Section("baseline", "Baseline", _made(table, ranked.method.made_by("baseline")))]


def _many(n: int, one: str, more: str = "") -> str:
    return f"{n} {one if n == 1 else more or one + 's'}"


def _facts(rows: list[dict]) -> list[str]:
    """What a summary holds (V197), each term said as it is first met: its points, the pages they are drawn on (the objects
    and the cells), and what each curve is compared with."""
    rows = _rows_of(rows)
    points, cells = _points(rows), {r.get("cell") or "" for r in rows}
    pages: dict = {}
    for r in rows:
        pages.setdefault(r["page"], []).append(r)
    with_data = sum(1 for rs in pages.values() if not any(r["is_reference"] for r in rs))
    references = sorted({_label(str(r["reference"])) for r in rows})
    objects = {r["object"] for r in rows}
    cells.discard("")
    n = len(points)
    drawn = _many(len(objects), "observable") + " (objects)"
    if cells:
        drawn += (" in each of " if len(pages) == len(objects) * len(cells) else " across ") + _many(len(cells), "page group") + " (cells)"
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
    points = _points(rows)
    for r in rows:
        if r["point"] != best.point or (r.get("cell") or "") != best.cell or r["is_reference"]:
            continue
        for n in names:
            v, given = _number(r.get(n)), st.thresholds_of(n)
            if v is None or not math.isfinite(v) or given is None:
                continue
            m = M.REGISTRY[n]
            return (f"Worked: {n} of {points[best.point]} on {r['page']}: value {_shown(v)} → q {m.oriented(v):.4g} "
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
        if stage == "cost" and (worked := _worked(_rows_of(rows), names, st, ranked)):
            record.append(("", worked, "", False))
    return [document.Text("front-key", "Reading key", [("", line, "", False) for line in key]),
            document.Text("front-method", METHOD, record)]


def summary_model(rows: list[dict], heading: str = "", ranking=None, detail=()):
    """The summary as a document (V196): its facts, reading key and record up front (V197), then the leaderboard and the metric
    values, the marginals, a section a category with a metric on (what it asks, a ranking, and each metric's ranking, page cells
    against curves and table), the baseline, and the head to head for the pages `[ranking].head_to_head` names; under every table
    its "Made by", from the record. `ranking`: the stats.ranking.Ranking of these rows (ranked here with the defaults when None:
    no marginals then, having no values). `detail`: the metrics whose own section follows their category's, as
    `[ranking].detail` gives every one (a report names those it shows)."""
    ranked = ranking or S.rank(_rows_of(rows))
    st = ranked.settings
    notes: dict = {}
    names = _on(_rows_of(rows), st)
    sections, front = [], []
    if names:
        notes["legend"] = LEGEND
        board = _leaderboard(rows, names, st, notes, ranked)
        if board:
            sections.append(document.Section("leaderboard", "Leaderboard", board))
        sections += _marginals(rows, st, notes, ranked, names)
        sections += _category_sections(rows, names, st, notes, ranked, set(detail))
        others = [k for k in dict.fromkeys(detail) if k not in names and k in M.REGISTRY]    # named, not scored: a column alone
        sections += [d for k in others if any(_number(r.get(k)) is not None for r in _rows_of(rows))
                     if (d := _detail(rows, k, notes, st, ranked))]
        sections += _baseline(rows, st, notes, ranked)
        sections += _matches(rows, st, notes, ranked)
        front = _front(rows, names, st, ranked) if sections else []
    return document.Document(heading, sections, notes, _facts(rows) if rows else [], front=front)


class Typesetting(ValueError):
    """pdflatex failed on a summary: `line`, the log's first error; `log`, the log kept beside the .tex."""

    def __init__(self, line: str, log: Path):
        super().__init__(f"{line} (log: {log})")
        self.line, self.log = line, log


#: What a summary says when it cannot be typeset (Functional §1): the drawing goes on.
NO_TEX = "stats: summary.pdf not made: pdflatex is not on PATH (summary.html is)"


def summary_of(rows: list[dict], target: Path, formats: list[str], heading: str = "", ranking=None,
               work: Path | None = None, say=print, density: str = "normal") -> list[Path]:
    """The summary (V174, V196): `target`.html the document as one page (V199), whatever the formats; then
    summary.tex, typeset by typeset.summary at `density` into `work` (the set's working folder; a folder of its own
    when none is given), made a PDF by pdflatex: `target`.pdf when "pdf" is a format, and a PNG (pdftoppm, at
    DPIS[1]) or SVG (pdftocairo) a page in the folder `target`, <target name>_<NN>.<fmt>, in the PDF's order. A TeX
    error is Typesetting, its .tex and .log left in `work`. Without pdflatex, `summary.html` alone, and `say` says
    NO_TEX; without pdftoppm or pdftocairo, `say` says so and those pages are not made. The files written."""
    model = summary_model(rows, heading, ranking)
    written = []
    if not (model.sections or model.facts or model.notes or model.front):
        return written
    target.parent.mkdir(parents=True, exist_ok=True)
    if model.sections:                                                   # the facts alone make no web page
        page_ = target.with_suffix(".html")
        page_.write_text(webpage.render(model, document.note_numbers(model), document), encoding="utf-8")
        written.append(page_)
    if not shutil.which("pdflatex"):
        if model.sections:
            say(NO_TEX)
        return written
    work = Path(work) if work is not None else Path(tempfile.mkdtemp(prefix="heimdall-summary-"))
    work.mkdir(parents=True, exist_ok=True)
    source = work / "summary.tex"
    source.write_text(typeset.summary(model, document.note_numbers(model), document, layout.tex, density=density),
                      encoding="utf-8")
    try:
        pdf = layout.pdflatex(source, f"the summary of {heading or target.parent.name}", runs=3)   # the contents move the pages
    except ValueError as error:
        log = source.with_suffix(".log")
        text = log.read_text(errors="replace", encoding="utf-8") if log.is_file() else ""
        raise Typesetting(next((line for line in text.splitlines() if line.startswith("!")), str(error)), log) from error
    if "pdf" in formats:
        shutil.copyfile(pdf, target.with_suffix(".pdf"))
        written.append(target.with_suffix(".pdf"))
    for old in target.glob(f"{target.name}_*.*") if target.is_dir() else []:
        old.unlink()
    for fmt, tool in (("png", ["pdftoppm", "-r", str(document.DPIS[1]), "-png"]), ("svg", ["pdftocairo", "-svg"])):
        if fmt not in formats:
            continue
        if not shutil.which(tool[0]):
            say(f"stats: summary {fmt.upper()} pages not made: {tool[0]} is not on PATH")
            continue
        written += _pages_of(pdf, target, fmt, tool)
    return written


def _pages_of(pdf: Path, target: Path, fmt: str, tool: list[str]) -> list[Path]:
    """`pdf`'s pages as `fmt` files in the folder `target`, <target name>_<NN>.<fmt>, by `tool` (poppler's): one call
    a page, so each is named in the PDF's order whatever the tool would number it."""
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


def draw(pages: list[tuple[str, list[dict]]], folder: Path, formats: list[str], summary: Path | None = None,
         heading: str = "", ranking=None, work: Path | None = None, say=print, density: str = "normal",
         counted=None, phase=None, bars: bool = True, workers: int = 1) -> int:
    """Every page's image into `folder` (a panel a metric on), then the summary (`summary`, else folder/summary, under
    `heading`, of `ranking`: the rows' stats.ranking.Ranking; typeset in `work` at `density`, its lines to `say`); the
    number of images. `counted(n)`: called after the n-th page with rows is drawn; `phase("summary")`: before the
    summary. `bars` false ([stats] bars, --no-stat-bars): no page's image, the summary alone. `workers` above 1: the
    pages drawn in a process pool of that many, bounded by the cores (each page alone, so the same bytes; round 26)."""
    st = ranking.settings if ranking is not None else S.settings_of()
    formats = [f for f in formats if f in ("png", "pdf", "svg")] or ["png"]
    made = 0
    every = [r for _, rows in pages for r in rows]
    names = _on(every, st) or default_names()
    jobs = [(rows, folder / name, formats, name, names) for name, rows in pages if rows] if bars else []
    for drawn, written in enumerate(_drawn(jobs, workers), 1):
        made += bool(written)
        if counted is not None:
            counted(drawn)
    if phase is not None:
        phase("summary")
    made += bool(summary_of(every, summary or folder / "summary", formats, heading, ranking, work, say, density))
    return made


def _page_job(job) -> list[Path]:
    """bars.page of one job (its rows, target, formats, title, names): a pool's unit."""
    return page(*job)


def _drawn(jobs: list, workers: int):
    """Each job's written files, in the jobs' order: in this process, or in a pool of `workers` when above 1."""
    from plot.mpl.backend import _cores
    workers = max(1, min(len(jobs), _cores(), int(workers)))
    if workers == 1:
        yield from (_page_job(job) for job in jobs)
        return
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=workers) as pool:
        yield from pool.map(_page_job, jobs)
