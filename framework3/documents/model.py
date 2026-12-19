"""framework/documents/model.py — a document's tree and the items its blocks' data are made of (round 43 P1.2, R43 § One
model, two renderers, D12).

* **The tree:** a `Document` holds its front blocks (a title, the contents) and its `Part`s, each of `Section`s, each a
  flow of blocks; an appendix is a part with `appendix` set. A block is one of the twelve kinds (BLOCKS): a frozen
  dataclass with its `id` (unique in its document), `only` ("" both renderers, "html" the web page alone, "pdf" the PDF
  alone) and `when` (a condition on the set, build.WHEN). A section's anchor is its id. The tree holds no data: a
  block's `fill` (documents/blocks) gives it, kept apart in a {block id: data} map, so a built tree is the same
  whatever it is filled from.
* **The items** a block's data is made of: a `Table` of `Row`s of `Cell`s, a `Ranking` (sorted bars from a base), a
  `Text` (lines, each maybe a formula), `Images` (a view's figures), a `Grid` (a report's figures) and a `Card` (what a
  tool was given); a colour named by its role, a `Paint`, which the renderer's look paints.
* **Numbering** (`numbered`): each part and section its number as the layout's `numbering` says; appendices lettered.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

# ── the items (moved from plot/figures/document.py, round 43 P1.2) ─────────────────────────────────────────────────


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
class Grid:
    """A grid of figures (round 57: a report's pages, compare figures, files): its caption, its set's head over it when
    it starts one (`head`, "<set> · <source>"; `facts`, (what, its lines) each), and its figures, each (its file for
    the PDF, its image for the web page, its label, its page in the file (0: the file is the page), its CSV or ""),
    paths relative to the document's folder; `columns` a row."""
    key: str
    title: str
    figures: list
    columns: int = 2
    head: str = ""
    facts: list = field(default_factory=list)
    subtitle: str = ""
    notes: tuple = ()


@dataclass
class Card:
    """What one tool was given across a source's points (round 57, V210): its tag, where (`subtitle`), its flags, its
    options alike (lines), its card's lines alike, and what varied: a table (`keys`, a row a point: (label, {key:
    value})) or each point's lines (`lines`: (label, its lines)); each file beside it (`files`: what → path)."""
    key: str
    title: str
    subtitle: str = ""
    flags: list = field(default_factory=list)
    options: list = field(default_factory=list)
    baseline: list = field(default_factory=list)
    keys: list = field(default_factory=list)
    rows: list = field(default_factory=list)
    lines: list = field(default_factory=list)
    files: dict = field(default_factory=dict)
    notes: tuple = ()


# ── the blocks ─────────────────────────────────────────────────────────────────────────────────────────────────────

#: Where a block or section shows: both renderers, the web page alone, the PDF alone.
ONLY = ("", "html", "pdf")


@dataclass(frozen=True)
class Block:
    """What every block has: its id (unique in its document), where it shows (ONLY) and when (build.WHEN; "" always)."""
    KIND: ClassVar[str] = ""
    id: str
    only: str = ""
    when: str = ""


@dataclass(frozen=True)
class Title(Block):
    """The title page, or the title over the front when the layout has none: its kicker, title and subtitle."""
    KIND: ClassVar[str] = "title"
    title: str = ""
    subtitle: str = ""
    kicker: str = ""


@dataclass(frozen=True)
class Contents(Block):
    """The contents, from the tree, to `depth` (0: the layout's contents_depth)."""
    KIND: ClassVar[str] = "contents"
    depth: int = 0


@dataclass(frozen=True)
class Prose(Block):
    """A template, `<section>.<slot>` (documents/templates/<section>/<slot>.j2), rendered from its section's fields."""
    KIND: ClassVar[str] = "prose"
    template: str = ""


@dataclass(frozen=True)
class Tiles(Block):
    """The facts of what the document covers, as tiles."""
    KIND: ClassVar[str] = "tiles"


@dataclass(frozen=True)
class View(Block):
    """A stats view's figures, by its id; `cut`: the PDF's first so many of its pages (0: all), the web page all."""
    KIND: ClassVar[str] = "view"
    view: str = ""
    cut: int = 0


@dataclass(frozen=True)
class TableBlock(Block):
    """An analysis' table (or today's tables of that name), by id."""
    KIND: ClassVar[str] = "table"
    table: str = ""


@dataclass(frozen=True)
class Record(Block):
    """The method record: how every number was made, stage by stage."""
    KIND: ClassVar[str] = "record"


@dataclass(frozen=True)
class Pages(Block):
    """A set's plot pages as grids (round 57): `set` a set's name, or "*" each drawn set (the report expands it)."""
    KIND: ClassVar[str] = "pages"
    set: str = ""


@dataclass(frozen=True)
class Compare(Block):
    """A compare figure's pages, as grids (round 57): `figure` its name, or "*" every one the sources have."""
    KIND: ClassVar[str] = "compare"
    figure: str = ""


@dataclass(frozen=True)
class Tools(Block):
    """What the tools were given, a card a tool and source (round 57, V210)."""
    KIND: ClassVar[str] = "tools"


@dataclass(frozen=True)
class Files(Block):
    """Your own PDF or PNG files, under the work dir, each placed with `caption`."""
    KIND: ClassVar[str] = "files"
    files: tuple = ()
    caption: str = ""


@dataclass(frozen=True)
class Raw(Block):
    """Your own LaTeX or HTML, for the one renderer `only` names."""
    KIND: ClassVar[str] = "raw"
    text: str = ""


#: The twelve block kinds, each its class (R43's table).
BLOCKS = {cls.KIND: cls for cls in (Title, Contents, Prose, Tiles, View, TableBlock, Record, Pages, Compare, Tools,
                                    Files, Raw)}
#: The kinds a report's alone: they are filled from its sources, which a summary has none of (round 57).
REPORT_ONLY = ("pages", "compare", "tools")


# ── the tree ───────────────────────────────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Section:
    """A section: its id (its anchor), title, blocks in order; `ask`, the template of the question it answers (""
    none); `only` and `when` as a block's; `note`, a line under its title."""
    id: str
    title: str
    blocks: tuple = ()
    ask: str = ""
    only: str = ""
    when: str = ""
    note: str = ""                                  # a line under its title, as written (a report's, round 57)


@dataclass(frozen=True)
class Part:
    """A part: its id, title and sections; an appendix is lettered, not numbered."""
    id: str
    title: str
    sections: tuple = ()
    appendix: bool = False


@dataclass(frozen=True)
class Document:
    """A document: its id (a preset's name), title, front blocks (before the first part), parts, and resolved layout."""
    id: str
    title: str
    front: tuple = ()
    parts: tuple = ()
    layout: dict = field(default_factory=dict, hash=False, compare=False)

    def sections(self):
        """(part, section) for each section, in order."""
        return [(part, section) for part in self.parts for section in part.sections]

    def blocks(self):
        """(section or None for the front, block) for each block, in order."""
        return [(None, b) for b in self.front] + [(s, b) for _, s in self.sections() for b in s.blocks]


def anchor(part: Part) -> str:
    """A part's anchor and its key in `numbered`: `part-<id>` (a part and a section may share an id)."""
    return f"part-{part.id}"


def numbered(document: Document) -> dict[str, str]:
    """Each part's number by its anchor (`part-<id>`) and each section's by its id, as `layout.numbering` says: "part.section" (a part 1, its sections 1.1,
    1.2), "section" (sections 1, 2, … across parts; parts unnumbered), "none" (none). Appendices lettered A, B, … and
    their sections A.1. An id with no number is left out."""
    style = document.layout.get("numbering", "part.section")
    out: dict[str, str] = {}
    if style == "none":
        return out
    body, appendix, running = 0, 0, 0
    for part in document.parts:
        if part.appendix:
            appendix += 1
            head = chr(ord("A") + appendix - 1)
        else:
            body += 1
            head = str(body)
        if style == "part.section" or part.appendix:
            out[anchor(part)] = head
            for k, section in enumerate(part.sections, 1):
                out[section.id] = f"{head}.{k}"
        else:
            for section in part.sections:
                running += 1
                out[section.id] = str(running)
    return out


# ── a document filled ──────────────────────────────────────────────────────────────────────────────────────────────

@dataclass
class Filled:
    """What a document's blocks were filled with (documents/blocks): `data` {block id: its data}, a block with none
    left out; `notes` {key: text}, numbered as its items first name them (`note_numbers`); `fields` {section id: its
    templates' fields}; `meta`: the page's crumbs, links, version, date, stamp and the look's colours."""
    data: dict = field(default_factory=dict)
    notes: dict = field(default_factory=dict)
    fields: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)

    def has(self, block_id: str) -> bool:
        """Whether a block has something to show: data, and not an empty list."""
        found = self.data.get(block_id)
        return found is not None and found != [] and found != ""


#: Blocks whose data alone does not keep a section: it frames what the others show.
FRAMES = ("prose", "title", "contents")


def shown(document: Document, filled: Filled) -> Document:
    """`document` with the sections that show nothing for this fill left out (none of their blocks but prose with
    data), and the parts left empty; the numbers close up."""
    parts = []
    for part in document.parts:
        sections = tuple(s for s in part.sections if any(filled.has(b.id) for b in s.blocks if b.KIND not in FRAMES))
        if sections:
            parts.append(Part(part.id, part.title, sections, part.appendix))
    return Document(document.id, document.title, document.front, tuple(parts), document.layout)


def note_numbers(document: Document, filled: Filled) -> dict[str, int]:
    """Each note's number: in the order the items of the shown blocks first name it."""
    numbers: dict[str, int] = {}
    for _, block in document.blocks():
        data = filled.data.get(block.id)
        for item in data if isinstance(data, list) else [data] if data is not None else []:
            for key in getattr(item, "notes", ()) or ():
                if key in filled.notes and key not in numbers:
                    numbers[key] = len(numbers) + 1
    return numbers
