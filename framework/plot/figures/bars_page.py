"""A page's statistics as a bar graph (V162): results/…/statistics/<set>/bars/<cell>/<object>.<fmt>, on A4, the panels
of the metrics on in the grid that gives each bar the most height, one bar per curve in the page's order, each metric on
its own axis (no two scales on one): one series, one colour; the values at the bars' tips, in text ink; the reference
curve (a page without data) is named, not drawn. Cut from bars.py (round 26 A.2); bars.py loads it.
"""

from __future__ import annotations

import math
from pathlib import Path

from runner import plugins
from stats import metrics as M

document = plugins.load(Path(__file__).with_name("document.py"), "document")


#: A page image's grids of panels (columns); a panel's least width, the room around a panel row
#: (its title, its x labels, the gap), the space between panels, a bar's most and least height, inches.
GRIDS = (2, 3, 6)
PANEL, PANEL_ROOM, PANEL_GAP, MOST_BAR, LEAST_BAR = 1.4, 0.75, 0.3, 0.32, 0.12
STRIP = 0.35                                                    # the page image's title strip
KEY = 0.3                                                       # its foot: what an orange or a pink bar means (V205)


def is_finite(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _infinite(value) -> bool:
    return isinstance(value, float) and math.isinf(value)


def shown_value(value: float) -> str:
    return f"{value:,.0f}" if 100 <= abs(value) < 1e6 else f"{value:.3g}"


def latex_label(text: str) -> str:
    """A curve label as mathtext reads it: its $…$ kept, unbalanced dollars dropped."""
    from runner.labels import mathtext
    try:
        return mathtext(text)
    except Exception:                                   # a label mathtext cannot take is drawn as written
        return text.replace("$", "")


def _style(ax, labels: list[str], scale) -> None:
    ax.set_facecolor(scale.SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(scale.GRID)
    ax.tick_params(axis="x", colors=scale.MUTED, labelsize=7, length=0)
    from matplotlib.ticker import MaxNLocator
    ax.xaxis.set_major_locator(MaxNLocator(4))                  # a narrow panel's numbers apart
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=scale.GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_ylim(len(labels) - 0.5, -0.5)               # the page's first curve on top



def bar_panel(ax, values: list, notes: list[str], scale, size: float = 8, panel: float = 2.0) -> bool:
    """Thin bars from one zero line, each value at its tip; a missing value says why. The axis runs both ways from 0
    (a mean ratio may be below it), as far as document.reach: a bar far beyond the rest is cut at the axis's end, its
    value beside with » (or « below 0); blue above 0 and orange below, violet and golden yellow when cut, pink and
    red when absurd or infinite (`scale`'s colour_of, document.Scale). Beside the bars
    is room for their values as measured, in a panel `panel` inches wide, so no text is drawn off it (V205: one
    10⁸ pixels off it was more than FreeType could raster). Whether a bar was cut."""
    finite = [v for v in values if is_finite(v)]
    reach = document.reach(finite) or 1.0
    absurd = document.absurd_from(finite)
    said: dict[int, tuple[float, str, str]] = {}
    for i, value in enumerate(values):
        if is_finite(value) or _infinite(value):
            drawn = min(reach, max(-reach, value))
            text = shown_value(value) if is_finite(value) else ("∞" if value > 0 else "−∞")
            if drawn != value:
                text = document.CUT[0] + text if drawn >= 0 else text + document.CUT[1]
            said[i] = (drawn, text, scale.colour_of(value, reach, absurd))
    high = max([drawn for drawn, _, _ in said.values()] + [0.0])
    low = min([drawn for drawn, _, _ in said.values()] + [0.0])
    span = (high - low) or reach
    gap = 0.04                                                    # inches from a bar's tip to its value
    right = max([scale.width(text, size) for drawn, text, _ in said.values() if drawn >= 0] + [0.0]) + gap
    left = max([scale.width(text, size) + gap for drawn, text, _ in said.values() if drawn < 0] + [0.0])
    per_inch = span / max(panel - left - right, 0.3 * panel)       # the bars keep a third of the panel at least
    for i, note in enumerate(notes):
        if i not in said:
            ax.text(gap * per_inch, i, note, va="center", ha="left", color=scale.MUTED, fontsize=size, style="italic")
            continue
        drawn, text, colour = said[i]
        ax.barh(i, drawn, height=0.55, color=colour, edgecolor=scale.SURFACE, linewidth=1)
        ax.text(drawn + gap * per_inch if drawn >= 0 else drawn - gap * per_inch, i, text, va="center",
                ha="left" if drawn >= 0 else "right", color=scale.INK, fontsize=size)
    ax.set_xlim(low - left * per_inch, high + right * per_inch)
    return any(colour not in (scale.ABOVE, scale.BELOW) for _, _, colour in said.values())



def panels(names=None) -> list[tuple[str, str]]:
    """A page image's panels: the metrics `names` (the default metrics when None) as (name, title)."""
    return [(n, M.title_of(n)) for n in (names if names is not None else default_names())]


def default_names() -> list[str]:
    """The metrics scored by default: the default preset's [ranking] metrics."""
    from stats import presets
    return list(presets.ranking_metrics())


def grid(curves: int, label: float, scale, panels: int = 6) -> tuple[int, int, float, int]:
    """A page image's grid for `curves` curves whose labels take `label` inches, of `panels` panels: (columns, rows, a
    bar's height, curves a page), on `scale`'s page. The grid gives each bar the most height with every panel at least PANEL wide (the
    narrowest when none does); a bar is at most MOST_BAR, and below LEAST_BAR the curves continue on further pages, in
    the grid that holds the most."""
    room = scale.PAGE[1] - 2 * document.EDGE - STRIP - KEY
    options = list(dict.fromkeys((min(c, panels), -(-panels // min(c, panels))) for c in GRIDS))
    fits = [(c, r) for c, r in options if (scale.WIDTH - label - (c - 1) * PANEL_GAP) / c >= PANEL] or [options[0]]
    each = {g: (room - g[1] * PANEL_ROOM) / g[1] for g in fits}               # a panel's height for bars
    best = max(fits, key=lambda g: each[g])
    if each[best] / max(curves, 1) >= LEAST_BAR:
        return best[0], best[1], min(MOST_BAR, each[best] / max(curves, 1)), max(curves, 1)
    per = max(1, int(each[best] // LEAST_BAR))
    return best[0], best[1], min(MOST_BAR, each[best] / per), per


def number_or_none(value):
    """A cell's number, whether read as text or typed: None when it has none."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) or math.isinf(value) else None


def page_figure(rows: list[dict], title: str, columns: int, bar: float, label: float, shown, scale):
    """One page of a page's statistics, `scale`'s: a panel a metric of `shown` ((name, title)s) in `columns` columns, a bar per curve."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    fig = Figure(figsize=scale.PAGE, facecolor=scale.SURFACE)         # no pyplot: nothing global to close (round 25)
    FigureCanvasAgg(fig)
    w, h = scale.PAGE
    labels = [latex_label(r["curve"]) for r in rows]
    panel = (scale.WIDTH - label - (columns - 1) * PANEL_GAP) / columns
    height = bar * len(rows)
    size = 8 if bar >= 0.16 else 7
    from stats.reference import shown as read_as
    reference = read_as(rows[0]["reference"]) if rows else ""             # a stat set's identity, as a reader reads it
    fig.text(document.SIDE / w, 1 - (document.EDGE + STRIP / 2) / h, f"{title}  ·  against {latex_label(reference)}",
             color=scale.MUTED, fontsize=9, ha="left", va="center")
    cut = False
    for k, (key, name) in enumerate(shown):
        r, c = divmod(k, columns)
        left = document.SIDE + label + c * (panel + PANEL_GAP)
        top = document.EDGE + STRIP + r * (height + PANEL_ROOM) + 0.25
        ax = fig.add_axes((left / w, 1 - (top + height) / h, panel / w, height / h))
        notes = ["reference" if r_["is_reference"] else "no value" for r_ in rows]
        values = [None if r_["is_reference"] else number_or_none(r_.get(key)) for r_ in rows]
        _style(ax, labels, scale)
        cut = bar_panel(ax, values, notes, scale, size, panel) or cut
        if key in M.REGISTRY and M.REGISTRY[key].polarity == "one":
            ax.axvline(1, color=scale.MUTED, linewidth=0.8, linestyle=":")    # the reference's own
        ax.set_title(name, color=scale.INK, fontsize=9, loc="left")
        ax.set_yticks(range(len(labels)), labels if c == 0 else [""] * len(labels), color=scale.INK, fontsize=size)
    if cut:                                                     # the key, at the page's foot
        fig.text(document.SIDE / w, document.EDGE / h, "\n".join(scale.wrap(document.CUT_KEY, scale.WIDTH, 7)), color=scale.MUTED,
                 fontsize=7, ha="left", va="bottom")
    return fig


def _laid(rows: list[dict], names, scale) -> tuple:
    """A page's panels, label width, grid and chunks of curves: (shown, label, columns, bar, chunks)."""
    shown = panels(names)
    label = max([scale.width(latex_label(r["curve"]), 8) for r in rows] + [0.5]) + 0.12
    columns, _, bar, per = grid(len(rows), label, scale, len(shown))
    return shown, label, columns, bar, [rows[s:s + per] for s in range(0, len(rows), per)] or [rows]


def _named(target: Path, formats: list[str], chunks: int) -> list[Path]:
    """The files a page of `chunks` chunks writes, in the order written: a file a format, or with several a PDF of
    them all and a file a chunk of each other format."""
    if chunks == 1:
        return [target.with_suffix(f".{fmt}") for fmt in formats]
    named = []
    for number in range(1, chunks + 1):
        for fmt in formats:
            path = target.with_suffix(".pdf") if fmt == "pdf" else target.with_name(f"{target.name}_{number:02d}.{fmt}")
            if path not in named:
                named.append(path)
    return named


def files(rows: list[dict], target: Path, formats: list[str], names=None, *, look: dict) -> list[Path]:
    """The files `page` writes for these rows (round 41: a drawing job names them before it runs)."""
    return _named(target, formats, len(_laid(rows, names, document.Scale(look))[4]))


#: The look's sections a bar graph reads (round 41 P5.2, V545): all it is given, and all its stamp holds.
USES = ("colours", "page")


def page_job(rows: list[dict], target: Path, formats: list[str], title: str, names, look: dict, *, writes) -> list[Path]:
    """`page` as a drawing job (draw.pool): each of `files`' paths written as the job's partial one, `writes`."""
    to = dict(zip(files(rows, target, formats, names, look=look), writes))
    return page(rows, target, formats, title, names, look=look, to=to)


def page(rows: list[dict], target: Path, formats: list[str], title: str, names=None, *, look: dict,
         to: dict | None = None) -> list[Path]:
    """One page's statistics in `look` (stats', resolved: its colours, page size and resolutions): a panel a metric on
    (`names`, else the default ones), a bar per curve; more curves than a page holds continue on further pages
    (`target`.pdf holds them all, `target`_NN.png one each). `to`: a file's path written to another (a job's partial one)."""
    scale = document.Scale(look)
    shown, label, columns, bar, chunks = _laid(rows, names, scale)
    written = []
    target.parent.mkdir(parents=True, exist_ok=True)
    import matplotlib
    undated = {"pdf": {"CreationDate": None}, "svg": {"Date": None}}             # the same bytes from the same rows
    pdf_pages: list = []
    # fonts embedded as TrueType, as a page's (round 25 P4.5); a PdfPages writes its fonts as it closes, so inside
    with matplotlib.rc_context({"pdf.fonttype": 42, "ps.fonttype": 42, "svg.hashsalt": "heimdall"}):
        try:
            _write(chunks, target, formats, title, columns, bar, label, shown, undated, written, pdf_pages, scale, to or {})
        finally:
            for pdf in pdf_pages:
                pdf.close()
    return written


def _write(chunks, target, formats, title, columns, bar, label, shown, undated, written, pdf_pages, scale, to) -> None:
    """Each chunk's figure saved in each format, a PDF of several chunks as one PdfPages (kept in `pdf_pages`), a PNG at
    `scale`'s last resolution."""
    for number, chunk in enumerate(chunks, 1):
        fig = page_figure(chunk, title if len(chunks) == 1 else f"{title} ({number}/{len(chunks)})",
                           columns, bar, label, shown, scale)
        for fmt in formats:
            if fmt == "pdf" and len(chunks) > 1:
                if not pdf_pages:
                    from matplotlib.backends.backend_pdf import PdfPages
                    pdf_pages.append(PdfPages(to.get(target.with_suffix(".pdf"), target.with_suffix(".pdf")),
                                              metadata=undated["pdf"]))
                    written.append(target.with_suffix(".pdf"))
                pdf_pages[0].savefig(fig, facecolor=scale.SURFACE)
                continue
            path = target.with_suffix(f".{fmt}") if len(chunks) == 1 else \
                target.with_name(f"{target.name}_{number:02d}.{fmt}")
            fig.savefig(to.get(path, path), dpi=scale.DPIS[-1], facecolor=scale.SURFACE, **({"metadata": undated[fmt]} if fmt in undated else {}))
            written.append(path)
