"""`heimdall u-res report`'s sources and recipes (rank 4).

* **Sources** are result folders holding a plot document (plot.toml): a configuration's, or a run's runs-together
  folder (V169). They are named `<A>/<E>/<R>`, `<A>/<E>` (each of its configurations, then its own when it
  is drawn), a path, or a glob of them under results/.
* **A recipe** is a `[report]` table and its `[[report.section]]`s (framework/schema/report.toml), each section one
  kind of item: pages, compare, stats, bars, files or tools (what each tool was given, read from the records). It is
  a file of its own (`configs/<A>/<E>.toml`, `[report]` alone), an errand file's `[report]` (what its folders' reports
  show, its `template` laid under it), or the `report.toml` a run writes beside each folder's plot.toml from that
  (V209). With no sections, the default: the statistics' headline, then each set the sources' documents draw, then
  what their tools were given (V210).
"""

from __future__ import annotations

import fnmatch
import functools
import re
import tomllib
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from . import fileio, plotdoc
from .config_model import count_name
from . import config as configmod
from . import config_check, config_imports, config_model, plot_pages
from .errors import HeimdallError, did_you_mean
from .paths import config_file, config_name, configs_root, results_root
from .quantities import quantity_label
from .sweep_sets import OLDER_DRAWINGS, TOTALITY, named_sets


#: What a run writes beside each folder's plot.toml: its report's recipe (V209).
RECIPE = "report.toml"


#: Whose drawn pages a section takes, in order of preference, when it names none.



#: The default Leaderboard section: the leaderboard (its view and table), the duet and strata views (round 50 P2.2), a
#: section a category, then the baseline and the head to head when `[ranking]` has what they need (what has nothing to
#: show is left out without a word). A test holds the categories to stats.metrics.CATEGORIES.
HEADLINE = ["leaderboard", "duet", "strata", *(f"category:{p}" for p in ("compatibility", "normalisation", "accuracy",
                                                                         "similarity", "trend", "defects", "integrity",
                                                                         "quality")),
            "baseline", "head-to-head"]
#: The default Marginals section (round 50 P2.2): the marginals' view and their tables.
MARGINALS = ["marginals"]


#: What a title or subtitle may name, filled in from its sources' plot documents.
PLACEHOLDERS = ("assignment", "errand", "configuration", "title")


#: Panels on an A4 page of a grid, for the listing's page count (the build lays them out).
PER_PAGE = 6


GLOB = re.compile(r"[*?\[]")


SERIAL = re.compile(r"^\d+_")


def natural(text: str) -> list:
    """A sort key that orders numbers by value: d2 < d10, 10M < 150M."""
    return [(0, int(t), "") if t.isdigit() else (1, 0, t.lower()) for t in re.split(r"(\d+)", text) if t]


def _matches(name: str, glob: str) -> bool:
    """A page name against a glob: the whole name, or (a glob without /) its last part."""
    return fnmatch.fnmatchcase(name, glob) or ("/" not in glob and fnmatch.fnmatchcase(name.rsplit("/", 1)[-1], glob))


# ── sources ────────────────────────────────────────────────────────────────────────────────────

@dataclass
class Source:
    """A result folder holding a plot document, as a report reads it."""
    address: str                 # <A>/<E>/<R> (or <A>/<E>) under results/, else its path
    folder: Path
    doc: object                  # plotdoc.Doc
    members: list                # plot_checks.Member

    @property
    def assignment(self) -> str:
        return self.doc.assignment

    @property
    def name(self) -> str:
        """Its folder's name without the serial: `generator_pdf`."""
        return SERIAL.sub("", self.folder.name)

    def events(self) -> int:
        """The events its points ran with, the most common count (0: unknown)."""
        counts = [n for n in (plotdoc._member_events(self.doc, m) for m in self.members) if n]
        return max(set(counts), key=counts.count) if counts else 0

    def label(self, how: str) -> str:
        if how == "events":
            n = self.events()
            if not n:
                raise HeimdallError(f"{self.address}: no event count", hint='its points say none; label = "folder" labels it by its folder')
            return count_name(n)
        return self.name

    def complete(self) -> list:
        return [m for m in self.members if m.recorded is not None and m.recorded == m.identity]

    def sets(self) -> list[str]:
        """The sets drawn here: plots/<set>/ with its index.html (round 24: a drawing's; an older one's root/ and mpl/
        are read by nothing)."""
        plots = self.folder / "plots"
        return sorted((d.name for d in plots.iterdir() if d.is_dir() and (d / "index.html").is_file()),
                      key=natural) if plots.is_dir() else []

    def pages(self, set_: str, root: Path | None = None) -> dict[str, Path]:
        """A set's drawn pages, name → file: its PDF (else its PNG). Sheets, indexes, an older drawing's backend
        folders and a page's working file (<page>.working.<fmt>, round 35) are not pages. `root`: a drawing's results/
        instead of its folder (P6)."""
        where = (root or self.folder) / "plots" / set_
        found: dict[str, Path] = {}
        for path in sorted(where.rglob("*")) if where.is_dir() else ():
            rel = path.relative_to(where)
            if path.suffix.lower() not in (".pdf", ".png") or rel.parts[0] in ("sheets", *OLDER_DRAWINGS) \
                    or rel.with_suffix("").suffix == ".working":
                continue
            name = rel.with_suffix("").as_posix()
            if name not in found or path.suffix.lower() == ".pdf":
                found[name] = path
        return dict(sorted(found.items(), key=lambda item: natural(item[0])))

    def numbers(self, set_: str, root: Path | None = None) -> Path | None:
        """A set's statistics.csv, when measured (`root`: a drawing's results/)."""
        from stats import folders
        numbers = folders.found((root or self.folder) / "statistics").get(set_)
        path = numbers / "statistics.csv" if numbers else None
        return path if path is not None and path.is_file() else None

    def drawable(self, set_: str, look: dict, measured: bool = False) -> bool:
        """Whether its document can draw or measure a set for the report (P6): a [plot] (its own, the section's
        plot keys over it), the set the totality or one of its sets (measured: `all`, a stat set, or a plot set, read
        as the stat set like it), and a complete point with its YODA."""
        plot = looked(self.doc.plot or {}, look)
        sets = {TOTALITY, *named_sets(plot.get("sets"))}
        if measured:
            stats = (self.doc.stats or {}).get("sets")
            sets |= {"all", *(stats if isinstance(stats, dict) else ())}
        return bool(plot) and set_ in sets and any(m.yoda is not None and m.yoda.is_file() for m in self.complete())

    def facts(self) -> dict:
        """Where it came from (N2): its config and configuration, its tag (V223), Heimdall's revision and when its
        document was written, its points (complete or not), its events, what it is compared against, and whether its points
        are newer than its pages."""
        given = self.doc.source
        complete = self.complete()
        reference = (self.doc.stats or {}).get("reference", "data")
        if isinstance(reference, dict):
            known = self.doc.quantities or {}                             # a quantity by its label (V539)
            against = "the curve " + ", ".join(f"{quantity_label(known[q]) if q in known else q} = {t}" for q, t in reference.items())
        elif reference == "curves" or not ((self.doc.plot or {}).get("data") or {}).get("file"):
            against = "each page's first curve"
        else:
            against = "data"
        yodas = [m.yoda.stat().st_mtime for m in complete if m.yoda is not None and m.yoda.is_file()]
        drawn = [p.stat().st_mtime for set_ in self.sets() for p in (self.folder / "plots" / set_).rglob("*.p[dn][fg]")]
        return {"address": self.address, "config": given.get("config", ""), "configuration": given.get("configuration", ""),
                "mark": str(given.get("mark", "") or ""),
                "heimdall": str(given.get("heimdall", ""))[:12], "written": str(given.get("written", "")),
                "points": len(self.members), "complete": len(complete),
                "incomplete": [m.point.name for m in self.members if m not in complete],
                "events": count_name(n) if (n := self.events()) else "", "against": against,
                "stale": bool(yodas and drawn and max(yodas) > min(drawn))}


def labels(found: list[Source], how: str) -> dict[str, str]:
    """Each source's side-by-side label, by address. folder: its folder's name without the serial, with it where
    two sources share that (a configuration run again: 02_generator_pdf, 03_generator_pdf), then with its run;
    events: the events its points ran with."""
    if how == "events":
        return {s.address: s.label("events") for s in found}
    for name in (lambda s: s.name, lambda s: s.folder.name, lambda s: f"{s.folder.parent.name}/{s.folder.name}"):
        out = {s.address: name(s) for s in found}
        if len(set(out.values())) == len(out):
            return out
    return {s.address: s.address for s in found}


def _address(folder: Path) -> str:
    root = results_root().resolve()
    return folder.relative_to(root).as_posix() if folder.is_relative_to(root) else str(folder)


def _errand_sources(errand: Path) -> list[Path]:
    """An errand's folder: each configuration's folder with a plot document, then its own when it is drawn."""
    found = sorted((d for d in errand.iterdir() if d.is_dir() and (d / plotdoc.FILE).is_file()), key=lambda d: natural(d.name))
    if (errand / plotdoc.FILE).is_file() and (errand / "plots").is_dir():
        found.append(errand)
    return found


def _folders_of(address: str, where: str) -> list[Path]:
    path = Path(address).expanduser()
    if address.startswith(("./", "../", "/", "~")):
        if (path / plotdoc.FILE).is_file():
            return [path.resolve()]
        if path.is_dir() and (found := _errand_sources(path)):
            return [p.resolve() for p in found]
        raise HeimdallError(f"no plot document in {path}", where=where, hint="a source is a result folder holding a plot.toml")
    root = results_root()
    matches = sorted(root.glob(address), key=lambda p: natural(str(p))) if GLOB.search(address) else [root / address]
    out: list[Path] = []
    for match in (m for m in matches if m.is_dir()):
        depth = len(match.relative_to(root).parts)
        if depth == 3 and (match / plotdoc.FILE).is_file():
            out.append(match.resolve())
        elif depth == 2:
            out += [p.resolve() for p in _errand_sources(match)]
    if out:
        return out
    parent = root / address.rsplit("/", 1)[0] if "/" in address else root
    present = sorted(p.name for p in parent.iterdir() if p.is_dir()) if parent.is_dir() and not GLOB.search(address) else []
    raise HeimdallError(f"no result folder {address} under {root}", where=where,
                   hint=did_you_mean(address.rsplit("/", 1)[-1], present) or "a source is <A>/<E>/<R>, <A>/<E>, a path or a glob")


def sources(addresses: list[str], where: str) -> list[Source]:
    """The result folders these name, each once, in the order named (a glob's in natural order)."""
    out: list[Source] = []
    seen: set[Path] = set()
    for address in addresses:
        for folder in _folders_of(address, where):
            if folder in seen:
                continue
            seen.add(folder)
            doc, _, members = plotdoc.load(folder / plotdoc.FILE)
            out.append(Source(_address(folder), folder, doc, members))
    return out


# ── recipes ────────────────────────────────────────────────────────────────────────────────────

def _read(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError:
        raise HeimdallError("cannot read the recipe", where=str(path)) from None
    except tomllib.TOMLDecodeError as error:
        raise HeimdallError(f"cannot read the recipe: {error}", where=str(path)) from None


def _is_recipe(path: Path) -> bool:
    try:
        return set(_read(path)) == {"report"}
    except HeimdallError:
        return False


def recipe_of(name: str) -> Path | None:
    """The recipe a command's first argument names, always a .toml file, named as an errand file is: <A>/<E>.toml
    under configs/, ./… the work dir's, /… a path. A recipe of its own, an errand file or a folder's report.toml. None:
    the argument is a source."""
    if not name.endswith(".toml"):
        return None
    try:
        return config_file(name).resolve()
    except HeimdallError:
        raise HeimdallError(f"no recipe {name}", where=str(configs_root()),
                       hint="a recipe is a .toml file: <A>/<E>.toml under configs/, ./… from the work dir, or /…") from None


def recipes(assignment: str | None = None) -> list[str]:
    """Every recipe of its own under configs/ ([report] alone), as <A>/<E>.toml (heimdall utils ls, check)."""
    root = configs_root()
    return [p.relative_to(root).as_posix() for p in sorted(root.glob(f"{assignment or '*'}/*.toml")) if _is_recipe(p)]


def load_recipe(path: Path) -> dict:
    """A recipe's [report] table, checked, its template laid under it (V209): a recipe of its own ([report] alone,
    every key against report.toml), or an errand file's [report] as it is read (its from and output a recipe's)."""
    data = _read(path)
    if "errand" in data or "run" in data:                     # [run]: the names before Assignment/Errand, refused by load
        errand = configmod.load(str(path))
        table = dict(errand.report)
        if not table.get("section") and not config_imports.presets_of(errand.raw, path):
            raise NoSections(NO_SECTIONS[0], where=str(path), hint=NO_SECTIONS[1])
        if table.get("section") and not plotdoc.unpreset(errand, "report", table).get("section"):
            table["section"] = tooled(table["section"], table.get("tools"))     # a preset's: [report].tools names its tools
        return table
    if set(data) != {"report"}:
        others = sorted(set(data) - {"report"})
        raise HeimdallError(f"a recipe has [report] alone, not [{others[0]}]" if others else "a recipe has a [report] table",
                       where=str(path), hint="[report] title = …, then [[report.section]] tables (docs/stable/guide/reports.md)")
    config_check.check_report(data["report"], f"{path}: [report]")
    assignment = config_imports._assignment_of(path, data, "")
    table, _ = config_check.report_of(data["report"], path, assignment, f"{path}: [report]")
    return table


def filled(text: str, facts: list[dict]) -> str:
    """A title with {assignment}, {errand}, {configuration} and {title} filled in from its sources' [source] tables
    (several values joined by commas; a title: the configuration's, else its name)."""
    for word in PLACEHOLDERS:
        mark = "{" + word + "}"
        if mark in text:
            values = [str(f.get("title") or f.get("configuration", "") if word == "title" else f.get(word, "")) for f in facts]
            text = text.replace(mark, ", ".join(dict.fromkeys(v for v in values if v)))
    return text


def _drawn_sets(plot: dict) -> list[str]:
    """The sets a plot document draws: its [plot].draw, else every set of its [plot].sets (the totality alone when
    it names none); none without a [plot]."""
    if not plot:
        return []
    if isinstance(plot.get("draw"), list):
        return list(plot["draw"])
    sets = plot.get("sets")
    return list(sets) if isinstance(sets, dict) and sets else ["totality"]


class NoSections(HeimdallError):
    """A report with no sections to show: its config turned the presets off and named none."""


#: What a report with no sections of its own, over sources whose configs said presets = false, is refused with.
NO_SECTIONS = ("no report sections: [file] presets = false and no [[report.section]]",
               "write [[report.section]], or leave presets out")


@functools.cache
def _preset_sections(name: str) -> tuple:
    text = config_imports.preset_path(name, "the report's presets").read_text(encoding="utf-8")       # Heimdall's, in today's names
    return tuple(tomllib.loads(text).get("report", {}).get("section", ()))


def preset_sections(names=None) -> list[dict]:
    """The sections presets give a report with none of its own (the default preset's when `names` is None): the last
    preset naming [[report.section]], whose list is one value; [] when none does."""
    found: tuple = ()
    for name in config_model.DEFAULT_PRESETS if names is None else names:
        found = _preset_sections(name) or found
    return [dict(spec) for spec in found]


def tooled(specs: list[dict], tools: list[str] | None) -> list[dict]:
    """A preset's sections with [report].tools applied: a section of every tool (tools = ["*"]) shows those named
    instead, and none when it is []; None leaves them as they are."""
    if tools is None:
        return list(specs)
    return [{**spec, "tools": list(tools)} if spec.get("tools") == ["*"] else spec
            for spec in specs if not (spec.get("tools") == ["*"] and tools == [])]


def expanded(specs: list[dict], sets: list[str], measured: list[str]) -> list[dict]:
    """A recipe's sections as they are shown (G12): one with set = "*" once for each set drawn, in order, {set} in its
    title filled in; one with stats and no set on the first set measured, left out when none is."""
    out = []
    for spec in specs:
        if spec.get("set") == "*":
            out += [{**spec, "title": str(spec.get("title", "")).replace("{set}", s), "set": s} for s in sets]
        elif spec.get("stats") and "set" not in spec:
            if measured:
                head = {"title": spec["title"]} if "title" in spec else {}
                out.append({**head, "set": measured[0], **spec})
        else:
            out.append(spec)
    return out


def measured_sets(stats: dict | None, plot_sets) -> list[str]:
    """The stat sets a document measures (round 42, V549): `all` and each [stats.sets.<name>], or those [stats] sets
    (a list) or compute names; a plot set's name there is the stat set like it."""
    from stats import spec
    return list(spec.sets_of(stats, plot_sets)[0])


def sets_of(plot: dict, stats: dict) -> tuple[list[str], list[str]]:
    """A plot document's sets drawn, and the stat sets it measures."""
    sets = _drawn_sets(plot)
    return sets, measured_sets(stats, list((plot or {}).get("sets") or {}) or sets)


def sources_sets(found: list[Source]) -> tuple[list[str], list[str]]:
    """Several sources' sets drawn and measured, together in order (a document with no [plot]: the sets drawn in its folder)."""
    sets: list[str] = []
    measured: list[str] = []
    for source in found:
        own = _drawn_sets(source.doc.plot or {}) or source.sets()
        sets += [s for s in own if s not in sets]
        measured += [s for s in measured_sets(source.doc.stats, list((source.doc.plot or {}).get("sets") or {}) or own)
                     if s not in measured]
    return sets, measured


def presets_of(found: list[Source]):
    """The presets the sources' configs were read with ([source] presets, the default when a document names none);
    None when every one of them said presets = false."""
    named = [source.doc.source.get("presets", config_model.DEFAULT_PRESETS) for source in found] or [config_model.DEFAULT_PRESETS]
    kept = [n for n in named if n is not False]
    return list(dict.fromkeys(p for n in kept for p in n)) if kept else None


def _dotted(table: dict, at: str = "") -> list[tuple[str, object]]:
    """A table's leaves by their path: (`curves.normalise`, "area")."""
    return [pair for k, v in table.items()
            for pair in (_dotted(v, f"{at}{k}.") if isinstance(v, dict) and v else [(f"{at}{k}", v)])]


def _value(value) -> str:
    return plotdoc._inline(value)


def dumps(table: dict) -> str:
    """A recipe as TOML: [report]'s keys, then each [[report.section]], its title first."""
    lines = ["[report]", *(f"{k} = {_value(v)}" for k, v in table.items() if k != "section")]
    for section in table.get("section", []):
        lines += ["", "[[report.section]]", *(f"{k} = {_value(v)}" for k, v in
                                               sorted(section.items(), key=lambda kv: kv[0] != "title"))]
    return "\n".join(lines) + "\n"


def _named(path: Path) -> str:
    root = configs_root().resolve()
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)


def write_recipe(errand, document: Path) -> Path:
    """results/<A>/<E>/<R>/report.toml (V209), beside the plot document just written: the errand file's [report]
    (its template laid under it), else the default report for the document's sets, its title's placeholders filled
    in. Rewritten whole each time; `heimdall u-res report <folder>` builds it."""
    data = _read(document)
    table = {k: v for k, v in (getattr(errand, "report", None) or {}).items()}
    own = plotdoc.unpreset(errand, "report", table)                          # the config's, without what a preset gave
    if not table.get("section") and (laid := preset_sections(config_imports.presets_read(errand))):
        table["section"] = laid                                              # an errand its presets were not laid under
    if table.get("section"):
        specs = table["section"] if own.get("section") else tooled(table["section"], table.get("tools"))
        table["section"] = expanded(specs, *sets_of(data.get("plot", {}), data.get("stats", {})))
    for key in ("title", "subtitle"):
        if table.get(key):
            table[key] = filled(table[key], [data.get("source", {})])
    address = _address(document.parent)
    config = f"{config_name(errand)}.toml"
    templates = [_named(Path(p)) for p in getattr(errand, "templates", [])]
    given = (f"{config}, which names no report sections (presets = false)" if not table.get("section")
             else f"{config}'s [report]" + (f" and its template {', '.join(templates)}" if templates else "")
             + ("" if own.get("section") else ", its sections the default report's") if own
             else f"the default report ({config} has no [report])")
    header = [f"# This folder's report (V209): `heimdall u-res report {address}` builds it into reports/.",
              f"# The run wrote it from {given}.",
              "# It is written again each time plot.toml is: edit the config (or its template), or copy this file",
              f"# into configs/ as a recipe of your own: heimdall u-res report <A>/<E>.toml {address}"]
    target = document.with_name(RECIPE)
    fileio.write_atomic(target, "\n".join(header) + "\n\n" + dumps(table))
    return target


# ── what the tools were given (A7) ─────────────────────────────────────────────────────────────

#: A card's comment lines: kept in its baseline where every point has them alike, never among what varied.
COMMENTS = ("#", "!", "//", "%")


#: A context.toml table's keys that are not a tool's options: its card (or a module's config) and where it came from.
NOT_OPTIONS = ("tool", "card", "card_parts", "config")


_ASSIGNED = re.compile(r"([A-Za-z_][\w:.\-/\[\]]*)\s*=\s*(\S.*)")


_MAPPED = re.compile(r"([A-Za-z_][\w.\-]*):\s+(\S.*)")


def _is_comment(line: str) -> bool:
    text = line.strip()
    return not text or text.startswith(COMMENTS)


def key_value(line: str) -> tuple[str, str] | None:
    """A card line as (key, value) when it is `key = value` (Pythia, Herwig's `set` aside) or a top-level YAML
    `key: value`; else None (a nested line, a command, a block's head)."""
    if line[:1].isspace():
        return None
    found = _ASSIGNED.fullmatch(line.rstrip()) or _MAPPED.fullmatch(line.rstrip())
    return (found[1], found[2].strip()) if found else None


def split(cards: list[list[str]]) -> tuple[list[str], list[list[str]]]:
    """Cards' lines (A7): the lines every card has, as many times as each has it, in the first card's order (its
    baseline), and each card's other lines in its own order."""
    common = Counter(cards[0])
    for lines in cards[1:]:
        common &= Counter(lines)
    left, baseline = Counter(common), []
    for line in cards[0]:
        if left[line] > 0:
            left[line] -= 1
            baseline.append(line)
    others = []
    for lines in cards:
        left, own = Counter(common), []
        for line in lines:
            if left[line] > 0:
                left[line] -= 1
            else:
                own.append(line)
        others.append(own)
    return baseline, others


def plain(text: str) -> str:
    """A LaTeX label as plain text, for a table's row: `$e^{+}p$` → `e+p`, `PDF4LHC21\\_40` → `PDF4LHC21_40`."""
    text = re.sub(r"\\([_%&#$])", r"\1", text)
    text = re.sub(r"\\(mathrm|text|textrm|mathit)\b", "", text)
    text = re.sub(r"\\([A-Za-z]+)", r"\1", text)
    return re.sub(r"[{}$^]", "", text).replace("~", " ").strip()


def looked(plot: dict, look: dict) -> dict:
    """A document's [plot] with a section's plot keys over it (N8): its sets and figures added to the document's, its
    tables laid over the document's key by key (`axes.y`, `curves`, `titles`: plot.layered, as a set's are), any other
    key replacing the document's."""
    if not look:
        return dict(plot)
    out = plot_pages.layered(plot, {k: v for k, v in look.items() if k not in ("sets", "figures")})
    if "sets" in look:
        out["sets"] = {**named_sets(plot.get("sets")), **named_sets(look["sets"])}
    if "figures" in look:
        out["figures"] = {**plot.get("figures", {}), **look["figures"]}
    return out
