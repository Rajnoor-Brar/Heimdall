"""framework/plot/figures/document.py — a document's model and what any renderer of it needs (V196).

* The model, pure data (summary_model.py builds it; this module knows no statistic): a `Document(heading, sections,
  notes, facts)`, each `Section(key, title, items)` a flow of items, each a `Table(key, title, headers, rows,
  …)` of `Row(label, cells, bold, band, pinned, only)` and `Cell(text, fill, ink, bold, align)`, a `Ranking(key, title,
  names, values, …)`: sorted bars from a base, or a `Text(key, title, lines, aside)`, a line of which may carry a formula. An item names its notes by key
  (`Document.notes`). A row `only` on "html" is the web page's alone, one `only` on "pdf" the PDF's alone; an `aside`
  text (a table's "Made by") is left out of the contents. A text's lines are sentences, wrapped in the PDF.
* The numbers' helpers, shared by every renderer so a bar looks the same in each: `shown` (a value at its bar's
  tip), `reach`, `absurd_from`, `any_cut` and `side_of` (V205: a bar far beyond the rest cut, and coloured so);
  `note_numbers` (each note's number, in the order the items first name it).
* The text measure: `measure(text, size, bold, dpis)` as matplotlib's Agg draws it (hinted, at each resolution;
  mathtext included), never guessed from its length.
* A colour is named by its role, a `Paint` ("ink", a map's "map" at 0.4): the model holds no colour. A `Scale(look)`,
  stats' look (`look.resolve("stats", …)`'s, round 41 V544) or the report's, paints them and holds the page's size,
  the text's sizes and resolutions, and `width` and `wrap` at them. typeset.py and webpage.py take one as their
  `scale`, as the views' forms take its look.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache
SIDE, EDGE = 0.5, 0.45                              # the margins: left and right, top and bottom, inches
OUTLIER = 20.0                                      # a bar this many times the bars' median, or more, is cut (V205)
ABSURD = 1e6                                        # … this many times, or more, or infinite: absurd
CUT = ("» ", " «")                                  # beside a cut bar's value, as it points: out, or back
CUT_KEY = ("Too big, cut at the axis's end (20 times the others' median or more): violet above, golden yellow below. "
           "Absurd (a million times or more, or infinite): pink above, red below.")
SAFETY = 1.01                                       # measured text, widened a little


@dataclass(frozen=True)
class Paint:
    """A colour by its role in a look: `role` a key of its [colours] ("ink", "surface", "series", …), or with `at`
    (0 to 1) a place along one of its [summary] maps ("map", "ratio_map"). A Scale paints it."""
    role: str
    at: float | None = None


INK, MUTED, SURFACE, SERIES = Paint("ink"), Paint("muted"), Paint("surface"), Paint("series")


@dataclass
class Cell:
    text: str
    fill: object = SURFACE
    ink: str = INK
    bold: bool = False
    align: str = "center"                           # or "left": a name, not a number


@dataclass
class Row:
    label: str
    cells: list = field(default_factory=list)
    bold: bool = False
    band: bool = False                              # a group's name across the table, no cells
    pinned: bool = False                            # a summing row (a mean): last however the table is sorted
    only: str = ""                                  # "html": on the web page alone; "pdf": in the PDF alone


@dataclass
class Table:
    key: str
    title: str
    headers: list
    rows: list
    subtitle: str = ""
    tail: int = 0                                   # the last columns, kept together on the last block
    notes: tuple = ()


@dataclass
class Ranking:
    key: str
    title: str
    names: list
    values: list
    subtitle: str = ""
    base: float = 0.0                               # bars from here: 0, or 1 for a ratio
    colours: tuple = (SERIES, SERIES)               # above the base, below it
    notes: tuple = ()


@dataclass
class Text:
    key: str
    title: str
    lines: list                                     # (number, text, page, bold[, formula]) a line: a note's number or
    subtitle: str = ""                              # "", the line, a page number or "", bold (True: the whole line; a
                                                    # string: the lead the line starts with) or not, and a formula set
                                                    # after it, (LaTeX, plain) or ()
    notes: tuple = ()
    aside: bool = False                             # not in the contents: a table's "Made by"


@dataclass
class Images:
    key: str
    title: str
    files: list                                     # (path relative to the summary, caption[, csv, lazy]) an image
    subtitle: str = ""
    notes: tuple = ()
    aside: bool = False
    only: str = "html"                              # the web page alone: the PDF names no image file (round 34)
    printed: list = field(default_factory=list)     # (absolute path, caption) the PDF sets (round 44 P5.3)


@dataclass
class Section:
    key: str
    title: str
    items: list


@dataclass
class Document:
    heading: str
    sections: list
    notes: dict = field(default_factory=dict)       # key → text
    facts: list = field(default_factory=list)       # what it holds, a sentence each
    front: list = field(default_factory=list)       # Text items the front matter holds after the contents



# ── text, measured ─────────────────────────────────────────────────────────────────────────────────

def is_math(text: str) -> bool:
    """Whether matplotlib reads `text` as mathtext: an even number of unescaped dollars, at least two."""
    dollars = text.count("$") - text.count(r"\$")
    return dollars >= 2 and dollars % 2 == 0


@lru_cache(maxsize=4)
def _renderers(dpis: tuple):
    from matplotlib.backends.backend_agg import RendererAgg
    return [RendererAgg(10, 10, dpi) for dpi in dpis]


@lru_cache(maxsize=65536)
def measure(text: str, size: float, bold: bool, dpis: tuple) -> float:
    """`text`'s width in inches as matplotlib draws it at `size` pt: the widest at `dpis`."""
    if not text:
        return 0.0
    from matplotlib.font_manager import FontProperties
    prop = FontProperties(size=size, weight="bold" if bold else "normal")
    widths = []
    for renderer in _renderers(dpis):
        try:
            pixels = renderer.get_text_width_height_descent(text, prop, ismath=is_math(text))[0]
        except Exception:                               # mathtext it cannot parse is drawn as written
            pixels = renderer.get_text_width_height_descent(text.replace("$", ""), prop, ismath=False)[0]
        widths.append(pixels / renderer.dpi)
    return SAFETY * max(widths)


def _words(text: str) -> list[str]:
    """`text`'s words, a $…$ span kept whole."""
    words, open_ = [], ""
    for word in text.split():
        open_ = f"{open_} {word}" if open_ else word
        if open_.count("$") % 2 == 0:
            words.append(open_)
            open_ = ""
    return words + ([open_] if open_ else [])


def wrap(text: str, room: float, width) -> list[str]:
    """`text` on lines at most `room` inches wide, as `width(text)` measures; a longer word alone on its line."""
    lines, line = [], ""
    for word in _words(text):
        trial = f"{line} {word}" if line else word
        if line and width(trial) > room:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + ([line] if line else [])


# ── the numbers ────────────────────────────────────────────────────────────────────────────────────

def shown(value: float) -> str:
    """A ranking's value at its bar's tip."""
    return f"{value:,.0f}" if 100 <= abs(value) < 1e6 else f"{value:.3g}"


def reach(values: list) -> float:
    """How far a bar axis reaches from its base (V205): the largest magnitude, or, when some are OUTLIER times the
    median magnitude or more (a curve gone wild: σ 10⁹ times the rest), the largest of the others; those are drawn
    cut at it, their values written beside, so the rest stay readable and nothing is drawn off its panel."""
    sizes = sorted(abs(v) for v in values if isinstance(v, (int, float)) and math.isfinite(v))
    if not sizes:
        return 0.0
    median = sizes[len(sizes) // 2]
    kept = [s for s in sizes if s < OUTLIER * median] if median > 0 else sizes
    return max(kept) if kept else sizes[-1]


def absurd_from(values: list) -> float:
    """The magnitude from which a bar is absurd: ABSURD times the bars' median magnitude (never, when that is 0)."""
    sizes = sorted(abs(v) for v in values if isinstance(v, (int, float)) and math.isfinite(v))
    median = sizes[len(sizes) // 2] if sizes else 0.0
    return ABSURD * median if median > 0 else math.inf


def any_cut(offsets: list) -> bool:
    """Whether any of these bars is cut at the axis's end, or infinite (V205): their key is then said."""
    most = reach(offsets)
    return any(isinstance(o, (int, float)) and (math.isinf(o) or abs(o) > most) for o in offsets)


def side_of(offset: float, reach: float, absurd: float) -> tuple[str, int]:
    """A bar's colour by its offset from its base (V205), as a [colours] key and a side (0 above, 1 below): its own
    (None), cut at `reach` ("bar_too_big"), absurd or infinite ("bar_wild")."""
    side = 0 if offset >= 0 else 1
    if not math.isfinite(offset) or abs(offset) >= absurd:
        return "bar_wild", side
    return ("bar_too_big" if abs(offset) > reach else None), side


def note_numbers(document: Document) -> dict[str, int]:
    """Each note's number: in the order the document's items first name it."""
    numbers = document.__dict__.get("_numbers")
    if numbers is None:
        numbers = {}
        for section in document.sections:
            for item in section.items:
                for key in item.notes:
                    if key in document.notes and key not in numbers:
                        numbers[key] = len(numbers) + 1
        document.__dict__["_numbers"] = numbers
    return numbers


# ── a look, painted and measured ────────────────────────────────────────────────────────────────────

class Scale:
    """What a renderer reads from a look (stats' `look.resolve("stats", …)`, or the report's): its colours, the page's
    size (PAGE, and WIDTH across it inside SIDE), the text's sizes (BODY, SMALL) and the resolutions it is measured and
    saved at (DPIS, the last the PNGs'); the model's Paints painted (`paint`), and text measured (`width`, `wrap`)."""

    CUT, CUT_KEY, SIDE, EDGE = CUT, CUT_KEY, SIDE, EDGE
    reach, absurd_from, any_cut = staticmethod(reach), staticmethod(absurd_from), staticmethod(any_cut)
    shown, note_numbers = staticmethod(shown), staticmethod(note_numbers)

    def __init__(self, look: dict):
        colours, page, summary = look["colours"], look["page"], look.get("summary") or {}
        self.colours = colours                        # a job given its slice of the look alone has no [summary] maps
        self.maps = {role: summary[role] for role in ("map", "ratio_map") if role in summary}
        self.INK, self.MUTED, self.GRID, self.SURFACE = (colours[k] for k in ("ink", "muted", "gridline", "surface"))
        self.SERIES, self.ACCENT, self.ABOVE, self.BELOW = (colours[k] for k in ("series", "accent", "bar_above", "bar_below"))
        self.PAGE = tuple(page["size"])
        self.WIDTH = self.PAGE[0] - 2 * SIDE
        self.BODY, self.SMALL, self.DPIS = page["body"], page["small"], tuple(page["dpis"])

    def paint(self, value):
        """A Paint in this look's colours (a map's place sampled: runner.colormaps); any other colour as it is."""
        if not isinstance(value, Paint):
            return value
        if value.at is None:
            return self.colours[value.role]
        from runner import colormaps
        return colormaps.sample(self.maps[value.role], value.at)

    def width(self, text: str, size: float | None = None, bold: bool = False) -> float:
        """`text`'s width in inches at `size` pt (BODY when None), at DPIS (measure)."""
        return measure(text, self.BODY if size is None else size, bold, self.DPIS)

    def wrap(self, text: str, room: float, size: float | None = None, bold: bool = False) -> list[str]:
        """`text` on lines at most `room` inches wide at `size` pt (SMALL when None)."""
        size = self.SMALL if size is None else size
        return wrap(text, room, lambda line: self.width(line, size, bold))

    def colour_of(self, offset: float, reach: float, absurd: float, above=None, below=None) -> str:
        """A bar's colour by its offset from its base (V205, side_of): `above` or `below` (the look's bar_above and
        bar_below when None; a Paint painted); bar_too_big's when cut at `reach`, bar_wild's when absurd or infinite."""
        key, side = side_of(offset, reach, absurd)
        if key is not None:
            return self.colours[key][side]
        return self.paint((self.ABOVE if above is None else above, self.BELOW if below is None else below)[side])
