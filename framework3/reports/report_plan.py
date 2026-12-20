"""One job: a report's recipe and sources made a `Plan` (rank 4). `resolve` gives its sections' grids of figures, each
copied from its source or drawn for the report, and its statistics parts; `planned` finds the recipe and the sources
a command names, `listing` says the plan, and `starter` writes a recipe to begin from. Nothing is written until the
build.

**Where:** reports/ mirrors results/: a folder's report in reports/<A>/<E>/<R>/, a run's in reports/<A>/<E>/,
several runs' where their addresses meet; `-o` or the recipe's `output` says otherwise.
"""

from __future__ import annotations

import dataclasses
import fnmatch
import hashlib
import json
import math
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from plots import plotdoc
from core.primitives.errors import HeimdallError, did_you_mean
from core.primitives.palettes import load as load_palettes
from core.primitives.paths import cache_root, reports_root, work_root
from reports.report_sources import (
    GLOB, NOT_OPTIONS, NO_SECTIONS, NoSections, PER_PAGE, RECIPE, Source, _address, _dotted, _is_comment,
    _matches, _read, _value, expanded, filled, key_value, labels, load_recipe, looked, natural, plain, preset_sections,
    presets_of, recipe_of, sources, sources_sets, split, tooled)
from core.errand.sweep import label_of, tag_of
from core.errand.sweep_sets import OLDER_DRAWINGS, TOTALITY, named_sets, totality


@dataclass
class Given:
    """What one tool was given across a source's reported points (A7), from their records: its card's baseline
    (the lines every point had alike, comments too), its options alike, and each point's other lines (comments
    left out, `hide` applied)."""
    source: Source
    tag: str
    ext: str                                  # its card's own extension (".cmnd"); "" with no card
    baseline: list[str]
    options: dict
    varied: list[tuple[str, str, list[str]]]  # (point, its label, its other lines), every point in order
    notes: list[str] = field(default_factory=list)

    @property
    def caption(self) -> str:
        return f"{self.source.address} · {self.tag}"

    def table(self) -> tuple[list[str], list[dict[str, str]]] | None:
        """Its varied lines as a table, when every one is `key = value` (or `key: value`) and no key comes twice
        in a point: its keys in first-seen order, and a row per point (key → value). None: a list per point."""
        keys: list[str] = []
        rows = []
        for _, _, lines in self.varied:
            row: dict[str, str] = {}
            for line in lines:
                found = key_value(line)
                if found is None or found[0] in row:
                    return None
                row[found[0]] = found[1]
                keys += [found[0]] if found[0] not in keys else []
            rows.append(row)
        return keys, rows

    def points(self) -> int:
        return len(self.varied)

    def summary(self) -> str:
        """`19 point(s), 24 card line(s) alike, 2 varied key(s)`, as --list says it."""
        table = self.table()
        varied = any(lines for _, _, lines in self.varied)
        return ", ".join(part for part in (
            f"{self.points()} point(s)", f"{len(self.baseline)} card line(s) alike" if self.ext else "",
            f"{len(self.options)} option(s) alike" if self.options else "",
            ("" if not varied else f"{len(table[0])} varied key(s)" if table is not None else "a list of what varied"),
            "nothing varied" if not varied else "") if part)


def _point_tools(folder: Path) -> dict[str, dict] | None:
    """A point's tools as its record has them: context.toml's [tools.<tag>], each its card (cards/, or a
    module's config/: by name, wherever the record now is) and its options; a record without one, cards/<tag>.*
    (its .point. and .json files left out). None: no record of the point: no context.toml, cards/ or config/ in its
    folder, which the new records always have, holding its .complete (round 65 P10d3)."""
    if not any((folder / name).exists() for name in ("context.toml", "cards", "config")):
        return None
    context = folder / "context.toml"
    if context.is_file():
        try:
            tables = tomllib.loads(context.read_text(encoding="utf-8")).get("tools", {})
        except (OSError, tomllib.TOMLDecodeError):
            tables = None
        if isinstance(tables, dict):
            out = {}
            for tag, table in tables.items():
                named = table.get("card") or table.get("config")
                card = folder / ("cards" if table.get("card") else "config") / Path(named).name if named else None
                out[tag] = {"card": card, "options": {k: v for k, v in table.items() if k not in NOT_OPTIONS}}
            return out
    cards = folder / "cards"
    out = {}
    for path in sorted(cards.iterdir()) if cards.is_dir() else ():
        if path.is_file() and ".point." not in path.name and path.suffix != ".json":
            out.setdefault(path.name.split(".", 1)[0], {"card": path, "options": {}})
    return out


def _label(source: Source, member) -> str:
    """A point's label as its curve's: its varied quantities' labels, as plain text; else its name."""
    names = [q for entry in source.doc.configuration.vary for q in (entry if isinstance(entry, list) else [entry])]
    parts = [plain(label_of(source.doc.quantities[q], member.values[q])) for q in names
             if q in source.doc.quantities and q in member.values]
    return ", ".join(p for p in parts if p) or member.point.name


def _hidden(line: str, hide: list[str]) -> bool:
    found = key_value(line)
    return any(fnmatch.fnmatchcase(found[0] if found else line.strip(), glob) for glob in hide)


def configured(source: Source, globs: list[str], hide: list[str], where: str, optional: bool = False) -> list[Given]:
    """What the tools `globs` name were given in a source's complete points (A7), from its records (never today's
    configs/): a tag by name even when it was given nothing, a glob only the tools given a card or options, each
    once, in natural order a glob. Points with no record are said; with none at all, refused (optional: none)."""
    logs = plotdoc._folders(source.folder, source.assignment).points      # each point's working folder (today's logs/<point>)
    points = [(m, _point_tools(logs / m.point.name)) for m in source.complete()]
    recorded = [(m, tools) for m, tools in points if tools is not None]
    missing = [m.point.name for m, tools in points if tools is None]
    if not recorded:
        if optional:
            return []
        raise HeimdallError(f"{source.address}: no record of its points' tools in {logs}", where=f"{where}.tools",
                       hint="a point's tools are read from its records/ (cards/, context.toml); results copied alone have none")
    tags = sorted(dict.fromkeys(t for _, tools in recorded for t in tools), key=natural)
    chosen: list[str] = []
    for glob in globs:
        if GLOB.search(glob):
            chosen += [t for t in tags if fnmatch.fnmatchcase(t, glob) and t not in chosen
                       and any(tools[t]["card"] or tools[t]["options"] for _, tools in recorded if t in tools)]
        elif glob in tags:
            chosen += [glob] if glob not in chosen else []
        elif not optional:
            raise HeimdallError(f"tools: {source.address}'s points have no tool {glob!r}", where=f"{where}.tools",
                           hint=did_you_mean(glob, tags) or f"their tools: {', '.join(tags)}")
    out = []
    for tag in chosen:
        notes = [f"{len(missing)} complete point(s) with no record, not shown: {', '.join(missing[:6])}"
                 + (" …" if len(missing) > 6 else "")] if missing else []
        mine = [(m, tools[tag]) for m, tools in recorded if tag in tools]
        cards, options, kept = [], [], []
        for member, tool in mine:
            lines = None
            if tool["card"] is not None:
                try:
                    lines = [line.rstrip() for line in tool["card"].read_text(encoding="utf-8").splitlines()]
                except (OSError, UnicodeDecodeError):
                    notes.append(f"{member.point.name}: its card {tool['card'].name} is not a text file there")
            if tool["card"] is not None and lines is None:
                continue
            kept.append(member)
            cards.append(lines or [])
            options.append(tool["options"])
        if not kept:
            out.append(Given(source, tag, "", [], {}, [], notes))
            continue
        baseline, others = split(cards)
        alike = {k: v for k, v in options[0].items() if all(k in o and o[k] == v for o in options[1:])}
        varied = []
        for member, own, opts in zip(kept, others, options):
            lines = [line for line in own if not _is_comment(line)]
            lines += [f"{k} = {_value(v)}" for k, v in opts.items() if k not in alike]
            varied.append((member.point.name, _label(source, member), [line for line in lines if not _hidden(line, hide)]))
        card = next((tool["card"] for _, tool in mine if tool["card"] is not None), None)
        if card is None and not alike and not any(lines for _, _, lines in varied):
            notes.append("given no card and no options")
        out.append(Given(source, tag, card.suffix if card is not None else "", baseline, alike, varied, notes))
    return out


# ── the plan ───────────────────────────────────────────────────────────────────────────────────

@dataclass
class Figure:
    """One drawn page (or a file of the recipe's) in a grid: copied from where it is, or drawn for the report."""
    source: Source | None
    set: str
    page: str                    # its name in the set ([<batch>/]<object>), or the file's
    file: Path | None            # what is shown; None: to be drawn for the report (P6), its pages' globs as page
    label: str = ""              # a side-by-side panel's
    why: str = ""                # why it is drawn for the report
    sheet: int = 0               # its page in `file`, a view's one PDF of pages (round 52); 0: the file is the page
    png: Path | None = None      # that page's PNG, for index.html


@dataclass
class SetHead:
    """A set's sub-header, once over a source's grids of it (once a set, side by side): what its pages
    and curves are along, and the quantities its configuration holds fixed, each as (what, its lines); the labels
    as the errand file wrote them (LaTeX, `$…$` math)."""
    set: str
    address: str
    facts: list[tuple[str, list[str]]]


@dataclass
class Grid:
    caption: str
    figures: list[Figure]
    columns: int | None = None
    head: SetHead | None = None   # the set's sub-header, over the first grid of a source's set
    batch: str = ""               # its batch as labels (Pythia 8.318), its caption once the head says the rest


@dataclass
class Part:
    """A source's statistics, some of its summary's sections, from its set's statistics.csv."""
    source: Source
    set: str
    keys: list[str]
    csv: Path | None             # None: to be measured for the report (P6)
    look: bool = False           # measured with its section's plot keys
    optional: bool = False       # its section is optional: a category with no metric on, or no head to head asked, is not said
    include: bool = False        # keys are the summary's section ids, shown whole (round 57: the default's Results)


@dataclass
class Views:
    """Views of a source's stat set its section shows (round 50 P2.2), waiting on the set measured for the report: its
    grids are made once it is (`_view_grids`)."""
    source: Source
    set: str
    keys: list[str]
    csv: Path | None             # None until the build measures it (P6)


@dataclass
class Section:
    title: str
    note: str = ""
    grids: list[Grid] = field(default_factory=list)
    parts: list[Part] = field(default_factory=list)
    views: list[Views] = field(default_factory=list)     # views waiting on their set measured for the report
    given: list[Given] = field(default_factory=list)     # what its tools were given (A7)
    plot: dict = field(default_factory=dict)
    spec: dict = field(default_factory=dict)             # its recipe's table, its sources and where it is written:
    found: list = field(default_factory=list)            # resolved again once what it waits for is drawn (P6)
    at: str = ""
    part: str = "results"                                # the report's part it goes in (round 57: report_fill.PARTS)

    @property
    def context(self) -> bool:
        """Whether it says what was run (a tools section), which a report shows before its results."""
        return "tools" in self.spec

    def waiting(self) -> bool:
        """Whether it shows something not drawn yet: a figure with no file, numbers with no CSV."""
        return any(f.file is None for g in self.grids for f in g.figures) or any(p.csv is None for p in [*self.parts, *self.views])


@dataclass
class Drawing:
    """A source's document drawn or measured for the report (P6: N3, N8), never into results/: its [plot] with a
    section's plot keys over it (`look`), drawing only the sets the report needs, into folders of its own under
    .cache/<A>/reports/<the report's place>/.drawn/ (results/, records/ for its logs, work/)."""
    source: Source
    look: dict                                                  # a section's plot keys; {}: the document's own
    sets: dict[str, str] = field(default_factory=dict)          # set → why its pages are drawn
    measured: dict[str, str] = field(default_factory=dict)      # set → why its numbers are measured
    folder: Path | None = None                                  # where, once the build has drawn it
    failed: int = 0

    def want(self, kind: str, set_: str, why: str) -> "Drawing":
        getattr(self, kind).setdefault(set_, why)
        return self

    @property
    def results(self) -> Path | None:
        return self.folder / "results" if self.folder else None

    @property
    def logs(self) -> Path | None:
        return self.folder / "records" / "logs" / "plot" if self.folder else None

    def describe(self) -> str:
        """What it draws and why, for --list and the front page."""
        said = [f"{kind} of " + ", ".join(f"{s} ({why})" for s, why in table.items())
                for kind, table in (("pages", self.sets), ("numbers", self.measured)) if table]
        look = ", ".join(f"{k} = {_value(v)}" for k, v in _dotted(self.look))
        return self.source.address + (f" with {look} over its [plot]" if look else "") + ": " + "; ".join(said)


def _drawing(drawings: list[Drawing], source: Source, look: dict) -> Drawing:
    """The drawing of this source with this look, one for every section that asks for it."""
    key = json.dumps(look, sort_keys=True)
    for drawing in drawings:
        if drawing.source.folder == source.folder and json.dumps(drawing.look, sort_keys=True) == key:
            return drawing
    drawings.append(Drawing(source, dict(look)))
    return drawings[-1]


@dataclass(frozen=True)
class Look:
    """A report's look, from [report.layout] (round 57, V600): the accent (section numbers, kickers, ranking bars, code
    keys), a grid's columns when its section names none, and the documents' [layout] keys given (schema/documents.toml:
    font, size, density, contents_depth, paper, …), laid over the report preset's."""
    accent: str = field(default_factory=lambda: load_palettes().report["accent"])   # palettes.toml's [report]
    columns: int = 2
    layout: dict = field(default_factory=dict)


#: [report.layout]'s own keys, beside the documents' [layout] keys.
LOOK_KEYS = ("accent", "figure_columns")


def look_of(recipe: dict) -> Look:
    """[report.layout] over the defaults; a grid's columns not given are the density's."""
    given = dict(recipe.get("layout") or {})
    from documents.tex import density_of
    level = density_of(given.get("density", "normal"))
    own = {"accent": given.pop("accent")} if "accent" in given else {}
    return Look(**own, columns=given.pop("figure_columns", level["columns"]), layout=given)


@dataclass
class Plan:
    name: str                    # the command that builds it: heimdall u-res report <name>
    title: str
    subtitle: str
    sources: list[Source]        # every source a section takes, in order
    sections: list[Section]
    out: Path
    recipe: Path | None = None
    left: list[str] = field(default_factory=list)      # optional sections no source has, and why
    drawings: list[Drawing] = field(default_factory=list)
    look: Look = field(default_factory=Look)
    method: bool = True          # How the numbers are made, when it shows statistics
    context: str = "first"       # where what was run and how the numbers are made go: before the results, or "last"

    def shows_numbers(self) -> bool:
        return any(s.parts for s in self.sections)

    def drawn(self) -> list:
        """What is still to be drawn or measured for the report: figures with no file, parts and views with no CSV."""
        return [f for s in self.sections for g in s.grids for f in g.figures if f.file is None] + \
               [p for s in self.sections for p in [*s.parts, *s.views] if p.csv is None]

    def pages(self) -> int:
        """About how many pages its figures take (the statistics' are counted when they are laid out)."""
        return 1 + sum(math.ceil(len(g.figures) / PER_PAGE) for s in self.sections for g in s.grids)


def _batch(name: str) -> str:
    return name.rsplit("/", 1)[0] if "/" in name else ""


#: A filter's values named one by one up to this many; more are counted.
NAMED = 8


def _varied(doc) -> list[str]:
    return [q for entry in doc.configuration.vary for q in (entry if isinstance(entry, list) else [entry])]


def _values_of(doc, name: str, value) -> str:
    """A set filter's value for one quantity, as its labels: "all" (each, or how many), a tag, "!tag", a list of
    them (a styled value by its tag); a glob or a number as written."""
    quantity = doc.quantities.get(name)
    if quantity is None:
        return str(value)
    tags = [tag_of(quantity, i) for i in range(len(quantity.values))]

    def one(item) -> str:
        if isinstance(item, dict):
            item = item.get("tag", item.get("value", ""))
        text = str(item)
        if text in tags:
            return label_of(quantity, tags.index(text))
        if text.startswith("!") and text[1:] in tags:
            return f"all but {label_of(quantity, tags.index(text[1:]))}"
        return text
    if value == "all":
        shown = [label_of(quantity, i) for i in range(len(tags))]
        return ", ".join(shown) if len(shown) <= NAMED else f"all {len(shown)}"
    if isinstance(value, list):
        shown = [one(v) for v in value]
        return ", ".join(shown) if len(shown) <= NAMED else f"{len(shown)} of {len(tags)}"
    return one(value)


def set_head(source: Source, set_: str, look: dict | None = None) -> SetHead:
    """A source's set as its sub-header says it: its table in the plot document ([plot].sets, a
    section's plot keys over them; the totality's own when it names none): Pages (its page axes and their values,
    as labels; none: a page per object), Curves (a line a curves filter), Objects, and Fixed (each quantity the
    configuration does not vary, its value's label)."""
    doc = source.doc
    table = named_sets(looked(doc.plot or {}, look or {}).get("sets")).get(set_)
    if table is None and set_ == TOTALITY:
        table = totality(doc.configuration, source.members)
    table = table if isinstance(table, dict) else {"points": table} if table else {}

    def said(flt: dict) -> str:
        return " · ".join(f"{q}: {_values_of(doc, q, v)}" for q, v in flt.items())
    facts: list[tuple[str, list[str]]] = []
    if "points" in table and not ("pages" in table or "curves" in table):
        facts.append(("Points", [", ".join(str(p) for p in table["points"])]))
    else:
        pages, curves = table.get("pages"), table.get("curves")
        filters = curves if isinstance(curves, list) else [curves] if isinstance(curves, dict) and curves else []
        if pages is None and filters:                    # the varied quantities the curves leave: a page each
            pages = {q: "all" for q in _varied(doc) if not any(q in f for f in filters)}
        facts.append(("Pages", [said(pages) if isinstance(pages, dict) and pages else "a page per object, every curve on it"]))
        if filters:
            facts.append(("Curves", [said(f) for f in filters]))
    if table.get("objects"):
        facts.append(("Objects", [", ".join(str(o) for o in table["objects"])]))
    varied = set(_varied(doc))
    fixed = []
    for name, mark in (doc.configuration.fixed or {}).items():
        quantity = doc.quantities.get(name)
        if name in varied or quantity is None or not str(mark).startswith("#"):
            continue
        index = int(str(mark)[1:]) - 1
        if 0 <= index < len(quantity.values):
            fixed.append(f"{name}: {label_of(quantity, index)}")
    if fixed:
        facts.append(("Fixed", [" · ".join(fixed)]))
    if ignored := _ignored(doc):
        facts.append(("Ignored", ignored))
    return SetHead(set_, source.address, facts)


def _ignored(doc) -> list[str]:
    """The quantities a runs-together document ignores across its runs (V224, `[from].ignore`), each run's one value:
    `generator: Pythia 8.318 (01_pdf, 02_pdf) · Sherpa 3.0.5 (03_pdf)`."""
    by_run = (doc.source or {}).get("ignored") or {}
    lines = []
    for name in dict.fromkeys(q for held in by_run.values() for q in held):
        quantity, runs_of = doc.quantities.get(name), {}
        for run_name, held in by_run.items():
            if name in held:
                runs_of.setdefault(held[name], []).append(run_name)
        def shown(tag: str) -> str:
            index = quantity.tags.index(tag) if quantity is not None and tag in (quantity.tags or []) else None
            return label_of(quantity, index) if index is not None else tag
        lines.append(f"{name}: " + " · ".join(f"{shown(tag)} ({', '.join(names)})" for tag, names in runs_of.items()))
    return lines


def batch_label(doc, batch: str) -> str:
    """A batch (its page axes' tags joined by _: `py8_27x920`) as their labels (`Pythia 8.318, 27.5x920 GeV`):
    the longest tag that starts it first; a batch no tag reads is itself."""
    known: dict[str, str] = {}
    for quantity in doc.quantities.values():
        for index in range(len(quantity.values)):
            known.setdefault(tag_of(quantity, index), label_of(quantity, index))
    out, rest = [], batch
    while rest:
        for tag in sorted(known, key=len, reverse=True):
            if rest == tag or rest.startswith(tag + "_"):
                out.append(known[tag])
                rest = rest[len(tag) + 1:]
                break
        else:
            return batch
    return ", ".join(out)


def _refuse_missing(source: Source, set_: str, where: str, measured: bool = False) -> None:
    """A source with a set neither on disk nor for its document to draw (P6): refused, naming what it has."""
    kind, sets = ("measured", "statistics") if measured else ("drawn", "plots")
    has = sorted((d.name for d in (source.folder / sets).iterdir() if d.is_dir()), key=natural) if (source.folder / sets).is_dir() else []
    own = [TOTALITY, *(s for s in named_sets((source.doc.plot or {}).get("sets")) if s != TOTALITY)] if source.doc.plot else []
    raise HeimdallError(f"{source.address} has no set {set_} {kind}" + (", and no complete point to draw it from" if set_ in own else
                                                                   f", and its plot document no set {set_} to draw"), where=where,
                   hint="; ".join(part for part in (f"{kind} there: {', '.join(has)}" if has else "",
                                                     f"its sets: {', '.join(own)}" if own else "",
                                                     "optional = true passes it over") if part))


def _from_drawing(source: Source, set_: str, look: dict, why: str, kind: str, section: dict, where: str,
                  drawings: list[Drawing]) -> tuple[Drawing | None, bool]:
    """A source's set drawn (or measured) for the report: (its drawing, True), or (None, False) when its document
    cannot draw it and the section is optional (refused when it is not)."""
    if not source.drawable(set_, look, measured=kind == "measured"):
        if section.get("optional"):
            return None, False
        _refuse_missing(source, set_, where, kind == "measured")
    return _drawing(drawings, source, look).want(kind, set_, why), True


def _pages_section(section: dict, found: list[Source], where: str, drawings: list[Drawing]) -> list[Grid]:
    """A pages section's grids. A source's pages are copied from its plots/<set>/, or drawn for the report (P6)
    when it has not drawn the set, drew it as PNG alone, or the section has plot keys: until the build draws them
    a grid waits, a figure with no file each."""
    set_, globs = section.get("set", "totality"), section["pages"]
    batches, look = section.get("batches"), dict(section.get("plot") or {})
    shown: list[Source] = []
    chosen: dict[str, dict[str, Path]] = {}
    waiting: dict[str, str] = {}
    for source in found:
        drawn = {} if look else source.pages(set_)
        why = ("its section's plot keys" if look else "not drawn there" if not drawn else
               "drawn there as PNG alone" if any(p.suffix.lower() != ".pdf" for p in drawn.values()) else "")
        root = None
        if why:
            drawing, ok = _from_drawing(source, set_, look, why, "sets", section, where, drawings) \
                if look or not drawn or source.drawable(set_, look) else (None, True)
            if not ok:
                continue
            if drawing is not None and drawing.folder is None:
                waiting[source.address] = why
                shown.append(source)
                continue
            if drawing is not None:
                root = drawing.results
                drawn = source.pages(set_, root)
                if not drawn:
                    if section.get("optional"):
                        continue
                    raise HeimdallError(f"{source.address}: {set_}, drawn for the report, has no page", where=where,
                                   hint=f"its points give it none; the drawing's log: {drawing.logs}")
        names = [n for n in drawn if any(_matches(n, g) for g in globs)
                 and (batches is None or any(fnmatch.fnmatchcase(_batch(n), c) for c in batches))]
        if not names:
            raise HeimdallError(f"pages: {', '.join(globs)} names no page drawn in "
                           f"{f'{root}/plots' if root else f'{source.address}/plots'}/{set_}/", where=f"{where}.pages",
                           hint=f"its pages: {', '.join(list(drawn)[:6])}{' …' if len(drawn) > 6 else ''}" if drawn else None)
        chosen[source.address] = {n: drawn[n] for n in names}
        shown.append(source)
    found = shown
    grids: list[Grid] = []
    if section.get("layout", "pages") == "sources":
        how = section.get("label", "folder")
        named = labels(found, how)
        twice = [label for label in named.values() if list(named.values()).count(label) > 1]
        if twice:
            raise HeimdallError(f"two sources are labelled {twice[0]}", where=f"{where}.label",
                           hint='label = "folder" labels them by their folders')
        if waiting:                                      # its pages are known once drawn
            return [Grid(f"{set_} · {', '.join(globs)}", [Figure(s, set_, ", ".join(globs), None if s.address in waiting else
                                                                 next(iter(chosen[s.address].values())), named[s.address],
                                                                 waiting.get(s.address, "")) for s in found])]
        names = sorted({n for pages in chosen.values() for n in pages}, key=natural)
        head = dataclasses.replace(set_head(found[0], set_, look), address=", ".join(s.address for s in found)) if found else None
        for name in names:
            absent = [s.address for s in found if name not in chosen[s.address]]
            if absent:
                raise HeimdallError(f"{absent[0]} has no page {name} in plots/{set_}/", where=f"{where}.pages",
                               hint="draw it there, or leave that source out of the section's from")
            batch = batch_label(found[0].doc, _batch(name))
            grids.append(Grid(f"{set_} · {name}", [Figure(s, set_, name, chosen[s.address][name], named[s.address]) for s in found],
                              section.get("columns") or (3 if len(found) >= 3 else None), head if not grids else None,
                              ", ".join(part for part in (batch, name.rsplit("/", 1)[-1]) if part)))
        return grids
    for source in found:
        if source.address in waiting:
            grids.append(Grid(f"{source.address} · {set_}", [Figure(source, set_, ", ".join(globs), None, "", waiting[source.address])],
                              section.get("columns")))
            continue
        by_batch: dict[str, list[str]] = {}
        for name in chosen[source.address]:
            by_batch.setdefault(_batch(name), []).append(name)
        head = set_head(source, set_, look)
        for k, (batch, names) in enumerate(by_batch.items()):
            caption = " · ".join(part for part in (source.address, set_, batch) if part)
            grids.append(Grid(caption, [Figure(source, set_, n, chosen[source.address][n], n.rsplit("/", 1)[-1]) for n in names],
                              section.get("columns"), head if k == 0 else None, batch_label(source.doc, batch) if batch else ""))
    return grids


def _compare_section(section: dict, found: list[Source], where: str) -> list[Grid]:
    """A compare section's grids, a figure of an errand each: the figures it names, or each its errands drew (`*`,
    the default's; none drawn, none shown)."""
    grids: list[Grid] = []
    errands = list(dict.fromkeys(s.folder.parent for s in found))
    for errand in errands:
        names = section["compare"]
        if names == ["*"]:
            folder = errand / "compare"
            names = sorted((p.name for p in folder.iterdir() if p.is_dir()), key=natural) if folder.is_dir() else []
        for name in names:
            where_ = errand / "compare" / name
            pages = sorted((p for p in where_.rglob("*.p[dn][fg]")), key=lambda p: natural(str(p))) if where_.is_dir() else []
            shown: dict[str, Path] = {}
            for p in pages:
                rel = p.relative_to(where_).with_suffix("").as_posix()
                if rel.split("/", 1)[0] in ("sheets", *OLDER_DRAWINGS):
                    continue
                if rel not in shown or p.suffix.lower() == ".pdf":
                    shown[rel] = p
            if shown:
                grids.append(Grid(f"{_address(errand)} · compare {name}", [Figure(None, "", rel, path, rel.rsplit('/', 1)[-1])
                                                                     for rel, path in shown.items()], section.get("columns")))
            else:
                raise HeimdallError(f"compare: no page of {name} drawn in {_address(errand)}/compare/", where=f"{where}.compare",
                               hint="a compare figure is drawn by its configurations' plot stage (docs/stable/guide/plots-figures.md)")
    return grids


def _files_section(section: dict, base: Path, where: str) -> list[Grid]:
    files: list[Path] = []
    for glob in section["files"]:
        found = sorted((p for p in base.glob(glob) if p.suffix.lower() in (".pdf", ".png")), key=lambda p: natural(p.name))
        if not found:
            raise HeimdallError(f"files: '{glob}' names no PDF or PNG file in {base}", where=f"{where}.files")
        files += [p for p in found if p not in files]
    return [Grid(section["title"], [Figure(None, "", p.stem, p.resolve(), p.stem) for p in files], section.get("columns"))]


def _numbers(spec: dict, found: list[Source], set_: str, where: str, drawings: list[Drawing]) -> list[tuple[Source, Path | None]]:
    """A stats or bars section's sources and their set's statistics.csv: the source's, else measured for the report
    (P6; None until the build measures it), as with the section's plot keys always; optional: a source whose
    document cannot measure it passed over."""
    look = dict(spec.get("plot") or {})
    out = []
    for source in found:
        csv = None if look else source.numbers(set_)
        if csv is None:
            drawing, ok = _from_drawing(source, set_, look, "its section's plot keys" if look else "not measured there",
                                        "measured", spec, where, drawings)
            if not ok:
                continue
            if drawing.folder is not None:
                csv = source.numbers(set_, drawing.results)
                if csv is None:
                    if spec.get("optional"):
                        continue
                    raise HeimdallError(f"{source.address}: {set_}, measured for the report, has no metrics", where=where,
                                   hint=f"no page of it has metrics; the drawing's log: {drawing.logs}")
        out.append((source, csv))
    return out


#: The view a `bars` section shows (round 50 P2.2, V593): a set's spread over its strata, which the per-page bar graphs
#: drew before.
STRATA = "strata"


def view_ids() -> tuple[str, ...]:
    from core.errand.config_check import view_ids as ids
    return ids()


def views_only(key: str) -> bool:
    """Whether a section's `stats` key names a view alone (`duet`, `strata`), not a summary section; `leaderboard` and
    `marginals` name both, so their view's figures and their tables are shown."""
    from core.errand.config_check import SUMMARY
    return key in view_ids() and key not in SUMMARY


def _view_grids(source: Source, set_: str, keys: list[str], csv: Path, where: str, pages: list[str] | None = None,
                optional: bool = False) -> list[Grid]:
    """The views `keys` names of a source's stat set (round 50 P2.2, R42 F12), a grid each: its figures as drawn under
    statistics/<set>/views/<view>/ (a PDF over its PNG), copied, each with its CSV beside it in the report as a page's.
    A key naming a view alone that the set did not draw is refused, naming the set's views; `leaderboard` and
    `marginals`, also tables, show their view only where it was drawn, and an optional section passes over a view
    its set lacks (a duet needs two quantities varied). `pages`: a `bars` section's globs, the observables whose
    figures it shows."""
    from stats import folders
    folder = folders.views_of(csv.parent)
    drawn = sorted(p.name for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []
    grids = []
    for key in (k for k in keys if k in view_ids()):
        if key not in drawn:
            if optional or (not views_only(key) and key != STRATA):
                continue
            raise HeimdallError(f"stats: {source.address}: {set_} has no view '{key}' drawn", where=where,
                                hint=(did_you_mean(key, drawn) or "") + (f" its views: {', '.join(drawn)}" if drawn else
                                     " it has none: heimdall u-res stats draws them"))
        shown: dict[str, Figure] = {}
        sheets = _sheets(folder / key)
        for p in sorted(((folder / key).rglob("*.p[dn][fg]")), key=lambda p: natural(str(p))):
            rel = p.relative_to(folder / key).with_suffix("").as_posix()
            if rel in sheets.get("", ()):                   # the view's one PDF of pages: each shown from its page
                continue
            if pages is not None and not any(_matches(rel, g) or fnmatch.fnmatch(rel.rsplit("/", 1)[-1], g) for g in pages):
                continue
            pdf = sheets.get(rel)
            if pdf is not None:
                shown[rel] = Figure(None, set_, rel, pdf[0], rel.rsplit("/", 1)[-1], sheet=pdf[1], png=p)
            elif rel not in shown or p.suffix.lower() == ".pdf":
                shown[rel] = Figure(None, set_, rel, p, rel.rsplit("/", 1)[-1])
        if shown:
            grids.append(Grid(f"{source.address} · {set_} · {key}", list(shown.values())))
    return grids


def _sheets(folder: Path) -> dict:
    """A view folder's pages that its one PDF holds (round 52: a view of several pages writes one `<view>.pdf` and a PNG a
    page, its CSV's `pages:` line naming them in order): {a page's name: (the PDF, its page from 1)}, and "" the PDF's
    own stem (its file a page of none)."""
    pdf, csv = folder / f"{folder.name}.pdf", folder / f"{folder.name}.csv"
    if not pdf.is_file() or not csv.is_file():
        return {}
    with open(csv, encoding="utf-8") as handle:
        for line in handle:
            if not line.startswith("#"):
                return {}
            if line.startswith("# pages: "):
                names = json.loads(line[len("# pages: "):])
                return {"": (folder.name,), **{n: (pdf, k) for k, n in enumerate(names, 1)}}
    return {}


def _section(spec: dict, found: list[Source], at: str, base: Path, drawings: list[Drawing]) -> tuple[Section | None, str]:
    """A recipe's section over its sources (`base`: where its files are): (None, why) when it is optional and none
    of them has what it shows."""
    section = Section(spec["title"], spec.get("note", ""), plot=dict(spec.get("plot", {})), spec=spec, found=found, at=at,
                      part=part_of(spec))
    set_, look = spec.get("set", "totality" if "pages" in spec else "all"), bool(spec.get("plot"))   # numbers: a stat set's (V549)
    if "include" in spec:                                   # the summary's sections, whole, of each source's set (round 57)
        measured = _numbers(spec, found, set_, f"{at}.include", drawings)
        section.parts = [Part(s, set_, [k.partition(".")[2] for k in spec["include"]], csv, look, bool(spec.get("optional")),
                              include=True) for s, csv in measured]
    elif "pages" in spec:
        section.grids = _pages_section(spec, found, at, drawings)
    elif "compare" in spec:
        section.grids = _compare_section(spec, found, at)
    elif "files" in spec:
        section.grids = _files_section(spec, base, at)
    elif "stats" in spec:
        measured = _numbers(spec, found, set_, f"{at}.stats", drawings)
        tables = [k for k in spec["stats"] if not views_only(k)]
        section.grids = [g for s, csv in measured if csv is not None for g in _view_grids(s, set_, spec["stats"], csv, f"{at}.stats",
                                                                                optional=bool(spec.get("optional")))]
        section.views = [Views(s, set_, list(spec["stats"]), None) for s, csv in measured if csv is None
                         and any(views_only(k) for k in spec["stats"])]
        section.parts = [Part(s, set_, tables, csv, look, bool(spec.get("optional"))) for s, csv in measured] if tables else []
    elif "tools" in spec:
        section.given = [g for s in found for g in configured(s, list(spec["tools"]), list(spec.get("hide", [])), at,
                                                             spec.get("optional", False))]
    else:                                                   # bars: the strata view (round 50 P2.2, V593)
        measured = _numbers(spec, found, set_, f"{at}.bars", drawings)
        section.grids = [g for s, csv in measured if csv is not None
                         for g in _view_grids(s, set_, [STRATA], csv, f"{at}.bars", list(spec["bars"]),
                                             bool(spec.get("optional")))]
        section.views = [Views(s, set_, [STRATA], None) for s, csv in measured if csv is None]
    if spec.get("optional") and not (section.grids or section.parts or section.views or section.given):
        return None, f"{spec['title']}: " + ("no source has a record of its points' tools" if "tools" in spec else
                                             "no source has a compare figure drawn" if "compare" in spec else
                                             f"no source has {set_} drawn, or a page of it to draw" if "pages" in spec else
                                             f"no source has {set_} measured, or a page of it to measure")
    return section, ""


def part_of(spec: dict) -> str:
    """The report's part a section goes in (round 57): its own (the report preset's) or, a recipe's, `tools` for what was
    run, `files` for your files (an appendix), `results` for the rest, in the recipe's order."""
    return spec.get("part") or ("tools" if "tools" in spec else "files" if "files" in spec else "results")


def default_specs() -> list[dict]:
    """The report preset's sections as a recipe's (round 57 P1.2, D22): each drawn set's pages, the compare figures, the
    tools, and each measured set's summary sections (the preset's Results, `include`), every one optional; its overview
    and method are the report's own (report_fill)."""
    from documents import build
    table, out = build.preset("report"), []
    for part in [*table.get("part", []), *table.get("appendix", [])]:
        kinds = {ident: {b.KIND for b in build.section(ident).blocks} for ident in part["sections"]}
        own = [i for i, k in kinds.items() if k & {"pages", "compare", "tools"}]
        stats = [i for i, k in kinds.items() if not k & {"pages", "compare", "tools", "record"} and not i.startswith("report-")]
        for ident in own:
            section, kind = build.section(ident), next(iter(kinds[ident] & {"pages", "compare", "tools"}))
            spec = {"title": section.title, "optional": True, "part": part["id"]}
            out.append({**spec, "set": "*", "pages": ["*"]} if kind == "pages" else
                       {**spec, "compare": ["*"]} if kind == "compare" else {**spec, "tools": ["*"]})
        if stats:
            out.append({"title": part["title"], "include": [f"summary.{i}" for i in stats], "optional": True,
                        "part": part["id"]})
    return out


def _out(recipe: dict, used: list[Source], where: str) -> Path:
    """Where a report is built when -o names nowhere (A6): its [report].output (a folder under reports/, ./… the
    work dir's, /… a path), else where results/ has its sources: their common address under reports/."""
    given = recipe.get("output")
    if given:
        if given.startswith("../") or "/../" in given:
            raise HeimdallError(f"output '{given}' climbs out of reports/", where=f"{where}.output", hint="name a folder under reports/, or ./… or /…")
        return Path(given) if given.startswith("/") else work_root() / given[2:] if given.startswith("./") else reports_root() / given
    outside = [s.address for s in used if Path(s.address).is_absolute()]
    if outside:
        raise HeimdallError(f"{outside[0]} is not under results/, so its report has no place of its own under reports/", where=where,
                       hint='-o DIR builds it there, or output = "<folder>" in its [report]')
    common = _common(used)
    if not common:
        assignments = ", ".join(dict.fromkeys(s.address.split("/", 1)[0] for s in used))
        raise HeimdallError(f"its sources are of several assignments ({assignments}), so its report has no one place under reports/",
                       where=where, hint='-o DIR builds it there, or output = "<folder>" in its [report]')
    return reports_root() / common


def resolve(recipe: dict, given: list[str], *, path: Path | None = None, command: str = "", out: Path | None = None,
            found: list[Source] | None = None) -> Plan:
    """A recipe ([report], its sections) and its sources as a Plan; with no sections, the default's. `given`: the
    command line's sources, which replace [report].from (`found`: them, read already); a section's own from stays.
    What a source has not drawn or measured is drawn for the report by the build (P6: the plan's drawings); an
    optional section no source has, nor can draw, is left out, and said."""
    where = str(path) if path else "the default report"
    named = given or recipe.get("from", [])
    if not named and not any(s.get("from") for s in recipe.get("section", [])):
        raise HeimdallError("a report needs a source", where=where,
                       hint="heimdall u-res report <recipe>.toml <A>/<E>/<R>, or from = [\"<A>/<E>/<R>\"] in [report]")
    every = found if found is not None else sources(named, "the command line" if given else f"{where}: [report].from") if named else []
    specs, default = recipe.get("section"), False
    if not specs:                                           # none of its own: a preset's, else the report preset (round 57)
        presets = presets_of(every)
        if presets is None:
            raise NoSections(NO_SECTIONS[0], where=where, hint=NO_SECTIONS[1])
        specs = tooled(preset_sections(presets), recipe.get("tools"))
        if not specs:
            specs, default = tooled(default_specs(), recipe.get("tools")), True
    drawn_sets, measured = sources_sets(every)
    on_disk = [s for s in measured if any(source.numbers(s) is not None for source in every)]
    specs = [one for spec in specs for one in ([{**spec, "set": s} for s in (on_disk or measured[:1])]   # each set
                                               if "include" in spec and "set" not in spec else [spec])]  # measured
    specs = expanded(specs, drawn_sets, measured)
    sections: list[Section] = []
    left: list[str] = []
    drawings: list[Drawing] = []
    used: list[Source] = list(every)
    for number, spec in enumerate(specs, 1):
        at = f"{where}: section {number} ({spec.get('title', '')})"
        found_ = sources(spec["from"], f"{at}.from") if spec.get("from") else every
        used += [s for s in found_ if s not in used]
        section, why = _section(spec, found_, at, path.parent if path else Path.cwd(), drawings)
        if section is None:
            left.append(why)
            continue
        sections.append(section)
    facts = [s.doc.source for s in used]
    title = filled(recipe.get("title", ""), facts) or (used[0].address if len(used) == 1 else _common(used) or "report")
    context = recipe.get("context", "last" if default else "first")      # the default: results first (D22)
    tools, results = [s for s in sections if s.context], [s for s in sections if not s.context]
    sections = tools + results if context == "first" else results + tools          # what was run first
    return Plan(command or where, title, filled(recipe.get("subtitle", ""), facts), used, sections,
                out or _out(recipe, used, where), path, left, drawings, look_of(recipe), recipe.get("method", True), context)


def _common(found: list[Source]) -> str:
    """The sources' common address: one source's own, else what their addresses share (eic/zeus_validation); ""
    when they share no assignment."""
    parts = [s.address.split("/") for s in found]
    shared = []
    for column in zip(*parts):
        if len(set(column)) != 1:
            break
        shared.append(column[0])
    return "/".join(shared)


def planned(first: str | None, rest: list[str], out: Path | None = None) -> Plan:
    """`heimdall u-res report [RECIPE.toml] [SOURCE…]` (A5): a first argument ending .toml is a recipe (of its own, a run
    TOML's [report], a folder's report.toml), over the sources after it, else over its own from; else every
    argument is a source, and one folder's report is its report.toml (else the default), several sources' the
    default."""
    command = " ".join(n for n in (first, *rest) if n)
    path = recipe_of(first) if first else None
    if path is not None:
        recipe = load_recipe(path)
        if path.name == RECIPE and not rest and not recipe.get("from") and (path.parent / plotdoc.FILE).is_file():
            rest = [str(path.parent)]                     # a folder's own report.toml: that folder
        if "errand" in _read(path) and not rest:
            raise HeimdallError("an errand file's [report] is its folders' reports: name the folders", where=str(path),
                           hint=f"heimdall u-res report {first} <A>/<E>/<R>")
        return resolve(recipe, rest, path=path, command=command, out=out)
    given = [first, *rest] if first else list(rest)
    if not given:
        raise HeimdallError("a report needs a source", hint="heimdall u-res report <A>/<E>/<R>; heimdall u-res report <recipe>.toml <source>")
    found = sources(given, "the command line")
    own = found[0].folder / RECIPE if len(found) == 1 else None
    if own is not None and own.is_file():
        return resolve(load_recipe(own), given, path=own, command=command, out=out, found=found)
    return resolve({}, given, command=command, out=out, found=found)


def listing(plan: Plan) -> list[str]:
    """`heimdall u-res report … --plan`: its sources, then each section and what it shows, nothing written."""
    lines = [f"report {plan.name} → {plan.out}: {len(plan.sources)} source(s), {len(plan.sections)} section(s), "
             f"about {plan.pages()} page(s) of figures" + (f"; from {plan.recipe}" if plan.recipe else "; the default")]
    for source in plan.sources:
        f = source.facts()
        lines.append(f"  source {f['address']}: {f['configuration'] or source.doc.name}" + (f" [{f['mark']}]" if f["mark"] else "")
                     + f", {f['complete']} of {f['points']} point(s)"
                     + (f", {f['events']} events" if f["events"] else "") + f", against {f['against']}"
                     + (", its points newer than its pages" if f["stale"] else ""))
    lines += [f"  drawn for the report: {drawing.describe()}" for drawing in plan.drawings]
    for number, section in enumerate(plan.sections, 1):
        figures = [fig for g in section.grids for fig in g.figures if fig.file is not None]
        drawn = list(dict.fromkeys(fig.source.address for g in section.grids for fig in g.figures if fig.file is None))
        what = []
        under = [f"{grid.caption}: " + (f"{len(grid.figures)}" if all(fig.file for fig in grid.figures) else "drawn for the report")
                 for grid in section.grids]
        if section.grids:
            what.append(f"{len(figures)} figure(s) in {sum(all(fig.file for fig in g.figures) for g in section.grids)} grid(s)"
                        + (f", the pages of {', '.join(drawn)} drawn for the report" if drawn else ""))
        for kind, items in (("statistics", section.parts), ("views", section.views)):
            if not items:
                continue
            kind = "the summary's sections" if kind == "statistics" and items[0].include else kind
            shown = ", ".join(items[0].keys)
            if len(items) == 1:
                what.append(f"{kind} of {items[0].source.address} · {items[0].set}: {shown}")
            else:
                what.append(f"{kind} of {len(items)} sources: {shown}")
            under += [f"{item.source.address} · {item.set}" + ("" if item.csv else " (measured for the report)")
                      for item in items if len(items) > 1 or not item.csv]
        for source in dict.fromkeys(g.source.address for g in section.given):
            mine = [g for g in section.given if g.source.address == source]
            what.append(f"tools of {source}: " + ", ".join(f"{g.tag} ({g.summary()})" for g in mine))
            under += [f"{g.tag}: {note}" for g in mine for note in g.notes]
        lines.append(f"  {number} {section.title}: " + "; ".join(what))
        lines += [f"      {line}" for line in under]
    if plan.method and plan.shows_numbers():
        lines.append(f"  {METHOD_TITLE}: the method record, an appendix")
    lines += [f"  left out: {why}" for why in plan.left]
    return lines + outline(plan)


def outline(plan: Plan) -> list[str]:
    """The report's tree as --plan says it (round 57): its parts in order (report_fill.PARTS), each its sections, a
    summary's sections once a set (their ids as the summary's)."""
    titles = {"overview": "Overview", "results": "Results", "pages": "Pages", "compare": "Compare", "tools": "Tools",
              "files": "Files (appendix)"}
    parts: dict[str, list[str]] = {"overview": ["What was run"]}
    for section in plan.sections:
        shown = [f"{section.title}: {', '.join(p.keys)} of {p.source.address} · {p.set}" for p in section.parts if p.include]
        parts.setdefault(section.part, []).extend(shown or [section.title])
    if plan.method and plan.shows_numbers():
        parts["method (appendix)"] = [METHOD_TITLE]
    return ["  the document:"] + [f"    {titles.get(part, part.title())}: " + " · ".join(names) for part, names in parts.items()]


def starter(name: str, source: Source) -> str:
    """`--init`: the default report's sections as a recipe, each set's batches and pages listed, and the sets
    drawn that its document does not draw by default as sections commented out (V207)."""
    lines = [f"# configs/{name}: a report, `heimdall u-res report {name} <source>` (doc:reports; its keys doc:reports).",
             "# The sources on the command line replace `from`; each [[report.section]] shows one of pages, compare,",
             "# stats, bars or files.", "", "[report]", f'title = "{source.doc.name} · {source.name}"',
             '# subtitle = "for the group, <date>"', f'from  = ["{source.address}"]',
             "# context  = \"first\"     # what was run: before the results, or \"last\"",
             "# method   = true        # How the numbers are made: the method record, an appendix", "",
             "# its look, each key's default (docs/reference/documents.md's [layout], and these two):", "# [report.layout]",
             '# font           = "sans"      # "serif": TeX Gyre Termes for the body',
             "# density        = \"normal\"    # compact, dense, roomy, spacious", "# size           = 9.5         # the body's pt, 8 to 12",
             '# accent         = "#2a78d6"   # section numbers, kickers, code\'s keys',
             "# figure_columns = 2           # a grid's, when its section names none", "# contents_depth = 2           # 0: no contents",
             "", "# what each tool was given, from the records: the card's lines every point had, then what varied (shown first)",
             "[[report.section]]", 'title = "Tools"', 'tools = ["*"]', '# hide  = ["Random:seed", "RANDOM_SEED"]',
             "optional = true", ""]
    sets, measured = sources_sets([source])
    specs = tooled(preset_sections(presets_of([source]) or []), None) or \
        [{k: v for k, v in s.items() if k != "part"} for s in default_specs() if "tools" not in s and "compare" not in s]
    sections = expanded([{**s, "set": measured[0]} if "include" in s and measured else s for s in specs if
                         "include" not in s or measured], sets, measured)
    shown = [s["set"] for s in sections if "pages" in s]
    for section in sections:
        for key in ("stats", "include"):
            if key in section:
                lines += ["[[report.section]]", f'title   = "{section["title"]}"', f'set     = "{section["set"]}"',
                          f"{key:<7} = [" + ", ".join(f'"{k}"' for k in section[key]) + "]", "optional = true", ""]
    for set_ in [*shown, *(s for s in source.sets() if s not in shown)]:
        pages = source.pages(set_)
        batches = sorted({_batch(n) for n in pages}, key=natural)
        objects = sorted({n.rsplit("/", 1)[-1] for n in pages}, key=natural)
        mark = "" if set_ in shown else "# "
        lines += [f"# {set_}: {len(pages)} page(s)" + (f" in {len(batches)} batch(es): {', '.join(batches[:8])}"
                                                        f"{' …' if len(batches) > 8 else ''}" if any(batches) else ""),
                  f"#   {', '.join(objects[:12])}{' …' if len(objects) > 12 else ''}",
                  *(mark + line for line in ("[[report.section]]", f'title = "{set_}"', f'set   = "{set_}"', 'pages = ["*"]',
                                             "optional = true")), ""]
    return "\n".join(lines)


def slug(text: str) -> str:
    """A part of a file's name: letters, digits, `.` and `-`; anything else `_`."""
    return re.sub(r"[^A-Za-z0-9.-]+", "_", text).strip("_.") or "x"


def _key(*parts: str) -> str:
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


METHOD_TITLE = "How the numbers are made"


def drawings_root(plan: Plan) -> Path:
    """Where a report's drawings go (P6): .cache/<A>/reports/<its place under reports/, the assignment's folder
    left out>/.drawn/ (a report built elsewhere: …/reports/elsewhere/<its path's hash>/.drawn/)."""
    assignment = plan.sources[0].assignment if plan.sources else "report"
    out, root = plan.out.resolve(), reports_root().resolve()
    if out.is_relative_to(root) and out != root:
        rel = out.relative_to(root).parts
        place = Path(*rel[1:]) if rel[0] == assignment else Path(*rel)
    else:
        place = Path("elsewhere") / _key(str(out))[:12]
    return cache_root() / assignment / "reports" / place / ".drawn"


def _drawing_name(drawing: Drawing) -> str:
    name = slug(drawing.source.address)
    if len(name) > 80:
        name = f"{slug(drawing.source.folder.name)}-{_key(str(drawing.source.folder))[:8]}"
    return name + (f"-{_key(json.dumps(drawing.look, sort_keys=True))[:8]}" if drawing.look else "")


