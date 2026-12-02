"""framework/plot/figures/document.py — a document's model and what any renderer of it needs (V196).

* The model, pure data (bars.py builds it; this module knows no statistic): a `Document(heading, sections,
  notes, facts)`, each `Section(key, title, items)` a flow of items, each a `Table(key, title, headers, rows,
  …)` of `Row(label, cells, bold, band, pinned, only)` and `Cell(text, fill, ink, bold, align)`, a `Ranking(key, title,
  names, values, …)`: sorted bars from a base, or a `Text(key, title, lines, aside)`, a line of which may carry a formula. An item names its notes by key
  (`Document.notes`). A row `only` on "html" is the web page's alone, one `only` on "pdf" the PDF's alone; an `aside`
  text (a table's "Made by") is left out of the contents. A text's lines are sentences, wrapped in the PDF.
* The numbers' helpers, shared by every renderer so a bar looks the same in each: `shown` (a value at its bar's
  tip), `reach`, `absurd_from`, `any_cut` and `colour_of` (V205: a bar far beyond the rest cut, and coloured so);
  `note_numbers` (each note's number, in the order the items first name it).
* The text measure: `width(text, size, bold)` as matplotlib's Agg draws it (hinted, at DPIS; mathtext included),
  never guessed from its length, and `wrap`. typeset.py and webpage.py take this module as their `scale`.
* The page's geometry, A4 portrait in inches, and the palette: the bar graphs' (bars.py).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache

from runner.palettes import load as load_palettes

REPORT = load_palettes().report                     # framework/plot/palettes.toml's [report]: every colour below
INK, MUTED, GRID, SURFACE = REPORT["ink"], REPORT["muted"], REPORT["grid"], REPORT["surface"]
SERIES = REPORT["series"]                           # a ranking's bars, unless it names its own
A4 = (8.27, 11.69)                                  # inches, portrait
SIDE, EDGE = 0.5, 0.45                              # the margins: left and right, top and bottom
WIDTH = A4[0] - 2 * SIDE                            # what a page holds across
BODY, SMALL = 7.0, 6.5                              # pt: text measured and wrapped by default
OUTLIER = 20.0                                      # a bar this many times the bars' median, or more, is cut (V205)
ABSURD = 1e6                                        # … this many times, or more, or infinite: absurd
# A bar's colours (the developer's, 2026-10-26), above its base and below it: as it is, too big (cut), absurd.
ABOVE, BELOW = REPORT["bar_above"], REPORT["bar_below"]
TOO_BIG = tuple(REPORT["bar_too_big"])
WILD = tuple(REPORT["bar_wild"])
CUT = ("» ", " «")                                  # beside a cut bar's value, as it points: out, or back
CUT_KEY = ("Too big, cut at the axis's end (20 times the others' median or more): violet above, golden yellow below. "
           "Absurd (a million times or more, or infinite): pink above, red below.")
SAFETY = 1.01                                       # measured text, widened a little
DPIS = (100, 150)                                   # text measured at the figure's own resolution and the PNGs'
                                                    # (hinted, the widest; a PDF's is narrower)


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
    files: list                                     # (path relative to the summary, caption) an image
    subtitle: str = ""
    notes: tuple = ()
    aside: bool = False
    only: str = "html"                              # the web page alone: the PDF names no image file (round 34)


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


@lru_cache(maxsize=1)
def _renderers():
    from matplotlib.backends.backend_agg import RendererAgg
    return [RendererAgg(10, 10, dpi) for dpi in DPIS]


@lru_cache(maxsize=65536)
def width(text: str, size: float = BODY, bold: bool = False) -> float:
    """`text`'s width in inches as matplotlib draws it at `size` pt: the widest of DPIS."""
    if not text:
        return 0.0
    from matplotlib.font_manager import FontProperties
    prop = FontProperties(size=size, weight="bold" if bold else "normal")
    widths = []
    for renderer in _renderers():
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


def wrap(text: str, room: float, size: float = SMALL, bold: bool = False) -> list[str]:
    """`text` on lines at most `room` inches wide; a longer word alone on its line."""
    lines, line = [], ""
    for word in _words(text):
        trial = f"{line} {word}" if line else word
        if line and width(trial, size, bold) > room:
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


def colour_of(offset: float, reach: float, absurd: float, above: str = ABOVE, below: str = BELOW) -> str:
    """A bar's colour by its offset from its base (V205): its own, `above` or `below`; violet or golden yellow when
    cut at `reach`; pink or red when absurd or infinite."""
    side = 0 if offset >= 0 else 1
    if not math.isfinite(offset) or abs(offset) >= absurd:
        return WILD[side]
    return TOO_BIG[side] if abs(offset) > reach else (above, below)[side]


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
