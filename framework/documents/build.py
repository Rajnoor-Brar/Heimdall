"""framework/documents/build.py — a document's tree from its preset and a recipe over it (round 43 P1.3, R43 § Layout from
TOML, § A section preset, § Building a document, steps 1 and 6).

* A **document preset** (presets/<name>.toml) names its front blocks and its parts, each a list of section ids; a
  **section preset** (sections/<id>.toml) holds a section's title, its ask and its [[block]]s. Every key is
  schema/documents.toml's; any other is refused naming the known ones (`did_you_mean`), with its file and key.
* A **recipe** (an errand's [stats.summary]) lays over a preset: `drop` sections, `add` its own sections and `include`
  another document's (`summary.marginals`), `order` its parts, set `[layout]` keys (and `density`, as [stats.summary]
  always had it). The layout is the schema's defaults, the preset's [layout], then the recipe's.
* **`when`** on a section or block is checked here (its names WHEN's, or a category's `category_<id>`); `keep` drops
  what a set's facts rule out. Nothing is read but the presets: this is step 1, what `--plan` prints (`plan_lines`).
* Pages, compare and tools blocks are a report's (model.REPORT_ONLY): another document holding one is refused.
* `rebased`: a section again under a prefix (its id, its blocks' ids and the tables and views they name), as a report
  shows a summary's sections once for each set it measured (round 57).
"""

from __future__ import annotations

import dataclasses
import functools
import re
import tomllib
from dataclasses import replace
from pathlib import Path

from core.primitives.errors import HeimdallError, did_you_mean

from . import ROOT
from . import model as m

SCHEMA = ROOT.parent / "schemas" / "documents.toml"
PRESETS, SECTIONS = ROOT / "presets", ROOT / "sections"

#: The facts a `when` may name: a count (compared with a number) or a switch (alone, or after `not`). A category's
#: `category_<id>` (stats.metrics.CATEGORIES) is a switch too: a metric of it is on.
WHEN = {"points": "count", "varied": "count", "categories": "count", "observables": "count", "detail": "switch",
        "baseline": "switch", "head_to_head": "switch", "flagged": "switch", "files": "switch"}
_CONDITION = re.compile(r"^(not\s+)?([a-z_]+)(?:\s*(>=|<=|==|!=|>|<)\s*(\d+))?$")
_TYPES = {"str": str, "int": int, "float": (int, float), "bool": bool, "list": list, "table": dict}


@functools.cache
def schema() -> dict:
    """schema/documents.toml, read once."""
    return tomllib.loads(SCHEMA.read_text(encoding="utf-8"))


def _check(table: dict, kind: str, where: str) -> None:
    """`table`'s keys against the schema's [<kind>.*]: none unknown, each of its type and choices, the required there."""
    entries = schema()[kind]
    for key, value in table.items():
        if key not in entries:
            near = did_you_mean(key, entries)
            raise HeimdallError(f"{kind} has no key {key!r}", where=f"{where}: {key}",
                                hint=near if near else "one of " + ", ".join(entries))
        entry = entries[key]
        expected = _TYPES[entry["type"]]
        if not isinstance(value, expected) or (entry["type"] in ("int", "float") and isinstance(value, bool)):
            raise HeimdallError(f"{kind} key {key} is a {entry['type']}, not {value!r}", where=f"{where}: {key}")
        given = value if isinstance(value, list) else [value]
        if "choices" in entry and any(v not in entry["choices"] for v in given):
            wrong = next(v for v in given if v not in entry["choices"])
            near = did_you_mean(str(wrong), entry["choices"])
            raise HeimdallError(f"{kind} key {key} takes no {wrong!r}", where=f"{where}: {key}",
                                hint=(f"{near} " if near else "") + "one of " +
                                     ", ".join(repr(c) for c in entry["choices"]))
        for bound, broken in (("min", lambda v, b: v < b), ("max", lambda v, b: v > b)):
            if bound in entry and isinstance(value, (int, float)) and broken(value, entry[bound]):
                raise HeimdallError(f"{kind} key {key} is {value}, {bound} {entry[bound]}", where=f"{where}: {key}")
    missing = [k for k, e in entries.items() if e.get("required") and k not in table]
    if missing:
        raise HeimdallError(f"{kind} lacks {', '.join(missing)}", where=where)


def check_when(condition: str, where: str) -> None:
    """A `when` refused unless it parses and names a fact WHEN knows (or a category's switch)."""
    if not condition:
        return
    found = _CONDITION.match(condition.strip())
    if not found:
        raise HeimdallError(f"cannot read the condition {condition!r}", where=where,
                            hint="a name (`baseline`), `not` a name, or a count compared with a number (`varied >= 2`)")
    negated, name, op, _ = found.groups()
    kind = "switch" if name.startswith("category_") and name[9:] in _categories() else WHEN.get(name)
    if kind is None:
        known = [*WHEN, *(f"category_{c}" for c in _categories())]
        near = did_you_mean(name, known)
        raise HeimdallError(f"no fact {name!r} for a condition", where=where,
                            hint=near if near else "one of " + ", ".join(known))
    if (kind == "switch") == bool(op) or (kind == "count" and negated):
        raise HeimdallError(f"{name} is a {kind}: " + ("alone, or after not" if kind == "switch" else "compared with a number"),
                            where=where)


def holds(condition: str, facts: dict) -> bool:
    """Whether `condition` (checked) holds for a set's `facts`; a fact not given is 0, or off."""
    if not condition:
        return True
    negated, name, op, number = _CONDITION.match(condition.strip()).groups()
    value = facts.get(name, 0)
    if op is None:
        return not value if negated else bool(value)
    n = int(number)
    return {">=": value >= n, "<=": value <= n, "==": value == n, "!=": value != n, ">": value > n, "<": value < n}[op]


@functools.cache
def _categories() -> tuple:
    from stats import metrics
    return tuple(metrics.CATEGORIES)


def _read(path: Path, what: str, known) -> dict:
    if not path.is_file():
        near = did_you_mean(path.stem, known)
        raise HeimdallError(f"no {what} {path.stem!r}", where=str(path.relative_to(ROOT.parent)),
                            hint=near if near else "one of " + ", ".join(sorted(known)))
    return tomllib.loads(path.read_text(encoding="utf-8"))


def section_ids() -> list[str]:
    return sorted(p.stem for p in SECTIONS.glob("*.toml"))


def preset_ids() -> list[str]:
    return sorted(p.stem for p in PRESETS.glob("*.toml"))


def block_of(table: dict, section: str, n: int, where: str) -> m.Block:
    """A [[block]] table as its kind's block: its id `<section>.<n>` unless given."""
    _check(table, "block", where)
    kind = table["kind"]
    cls = m.BLOCKS[kind]
    fields = {f.name for f in dataclasses.fields(cls)} - {"id", "only", "when"}
    extra = [k for k in table if k not in ("kind", "id", "only", "when") and k not in fields]
    if extra:
        raise HeimdallError(f"a {kind} block has no key {extra[0]!r}", where=f"{where}: {extra[0]}",
                            hint="its keys: " + ", ".join(["id", "only", "when", *sorted(fields)]))
    if kind == "raw" and table.get("only") not in ("html", "pdf"):
        raise HeimdallError("a raw block names its renderer", where=f"{where}: only", hint='only = "html" or "pdf"')
    check_when(table.get("when", ""), f"{where}: when")
    given = {k: (tuple(v) if isinstance(v, list) else v) for k, v in table.items() if k != "kind"}
    given.setdefault("id", f"{section}.{n}")
    return cls(**given)


@functools.cache
def section(ident: str) -> m.Section:
    """sections/<ident>.toml as a Section, checked; its id its file's stem."""
    where = f"framework/documents/sections/{ident}.toml"
    table = _read(SECTIONS / f"{ident}.toml", "section", section_ids())
    _check(table, "section", where)
    if table["id"] != ident:
        raise HeimdallError(f"section {table['id']!r} is in {ident}.toml", where=f"{where}: id", hint=f'id = "{ident}"')
    check_when(table.get("when", ""), f"{where}: when")
    for slot in [table.get("ask", "")] + [b.get("template", "") for b in table.get("block", [])]:
        if slot and not (ROOT / "templates" / Path(*slot.split(".", 1))).with_suffix(".j2").is_file():
            raise HeimdallError(f"no template {slot!r}", where=where, hint=f"templates/{slot.replace('.', '/', 1)}.j2")
    blocks = tuple(block_of(b, ident, n, f"{where}: block {n}") for n, b in enumerate(table.get("block", []), 1))
    return m.Section(ident, table["title"], blocks, table.get("ask", ""), table.get("only", ""), table.get("when", ""),
                     table.get("note", ""))


@functools.cache
def preset(name: str) -> dict:
    """presets/<name>.toml, checked: its parts' and appendices' keys, each section named existing."""
    where = f"framework/documents/presets/{name}.toml"
    table = _read(PRESETS / f"{name}.toml", "document", preset_ids())
    _check(table, "document", where)
    for k, part in enumerate([*table.get("part", []), *table.get("appendix", [])], 1):
        _check(part, "part", f"{where}: part {k}")
        for ident in part["sections"]:
            section(ident)
    _check(table.get("layout", {}), "layout", f"{where}: layout")
    for kind in table.get("front", []):
        if kind not in ("title", "contents"):
            raise HeimdallError(f"the front holds no {kind!r} block", where=f"{where}: front", hint="title, contents")
    return table


def layout_defaults() -> dict:
    return {k: e["default"] for k, e in schema()["layout"].items() if "default" in e}


def _where_of(sections: dict, ident: str) -> str | None:
    return next((p for p, ids in sections.items() if ident in ids), None)


def build(name: str, recipe: dict | None = None, where: str = "[stats.summary]") -> m.Document:
    """The document `name` (a preset) with `recipe` laid over it, checked (step 1 of R43's six): nothing read but the
    presets. `where`: the recipe's place, for its errors."""
    recipe = dict(recipe or {})
    _check(recipe, "recipe", where)
    table = preset(name)
    parts = {p["id"]: dict(p, appendix=False) for p in table.get("part", [])}
    parts |= {p["id"]: dict(p, appendix=True) for p in table.get("appendix", [])}
    sections = {pid: list(p["sections"]) for pid, p in parts.items()}
    every = [s for ids in sections.values() for s in ids]
    for ident in recipe.get("drop", []):
        if ident not in every:
            near = did_you_mean(ident, every)
            raise HeimdallError(f"the {name} has no section {ident!r} to drop", where=f"{where}: drop",
                                hint=near if near else "its sections: " + ", ".join(every))
        sections[_where_of(sections, ident)].remove(ident)
    for key in ("add", "include"):
        for k, entry in enumerate(recipe.get(key, []), 1):
            at = f"{where}: {key} {k}"
            unknown = [e for e in entry if e not in ("section", "part", "after")]
            if unknown or "section" not in entry or "part" not in entry:
                raise HeimdallError(f"an {key} entry is {{ section, part, after }}", where=at,
                                    hint=f"not {unknown[0]!r}" if unknown else "section and part are needed")
            ident = entry["section"]
            if key == "include":
                document, _, ident = ident.partition(".")
                if document not in preset_ids():
                    near = did_you_mean(document, preset_ids())
                    raise HeimdallError(f"no document {document!r} to include from", where=at,
                                        hint=near if near else "one of " + ", ".join(preset_ids()))
                theirs = [s for p in [*preset(document).get("part", []), *preset(document).get("appendix", [])]
                          for s in p["sections"]]
                if ident not in theirs:
                    near = did_you_mean(ident, theirs)
                    raise HeimdallError(f"the {document} has no section {ident!r}", where=at,
                                        hint=near if near else "its sections: " + ", ".join(theirs))
            else:
                section(ident)
            if entry["part"] not in sections:
                near = did_you_mean(entry["part"], sections)
                raise HeimdallError(f"the {name} has no part {entry['part']!r}", where=at,
                                    hint=near if near else "its parts: " + ", ".join(sections))
            if any(ident in ids for ids in sections.values()):
                raise HeimdallError(f"section {ident!r} is in the {name} already", where=at)
            ids = sections[entry["part"]]
            after = entry.get("after")
            if after is not None and after not in ids:
                raise HeimdallError(f"part {entry['part']!r} has no section {after!r}", where=at,
                                    hint="its sections: " + ", ".join(ids))
            ids.insert(ids.index(after) + 1 if after is not None else len(ids), ident)
    order = recipe.get("order", [])
    for pid in order:
        if pid not in parts:
            near = did_you_mean(pid, parts)
            raise HeimdallError(f"the {name} has no part {pid!r}", where=f"{where}: order",
                                hint=near if near else "its parts: " + ", ".join(parts))
    ordered = [*order, *(p for p in parts if p not in order)]
    layout = layout_defaults() | dict(table.get("layout", {}))
    given = dict(recipe.get("layout", {}))
    _check(given, "layout", f"{where}: layout")
    layout |= given
    if "density" in recipe:
        layout["density"] = recipe["density"]
    web = dict(recipe.get("web", {}))
    _check(web, "web", f"{where}: web")
    layout["web"] = {k: e["default"] for k, e in schema()["web"].items()} | web
    built = tuple(m.Part(pid, parts[pid].get("title", ""), tuple(section(s) for s in sections[pid]), parts[pid]["appendix"])
                  for pid in ordered)
    built = tuple(sorted(built, key=lambda p: p.appendix))                  # appendices after the parts, always
    front = tuple(m.BLOCKS[kind](id=kind) for kind in table.get("front", []))
    document = m.Document(table["id"], table.get("title", ""), front, built, layout)
    _unique(document, where)
    if name != "report":
        _no_report_blocks(document, where)
    return document


def _no_report_blocks(document: m.Document, where: str) -> None:
    """A document other than the report refused when a section of it holds a report's block (model.REPORT_ONLY)."""
    for section, block in document.blocks():
        if block.KIND in m.REPORT_ONLY:
            raise HeimdallError(f"a {block.KIND} block is a report's: the {document.id} has no sources to fill it",
                                where=f"{where}: section {section.id if section else '(front)'}",
                                hint=f"the {document.id}'s blocks: " + ", ".join(k for k in m.BLOCKS if k not in m.REPORT_ONLY))


def rebased(section: m.Section, prefix: str) -> m.Section:
    """`section` under `prefix` (round 57): its id and its blocks' `<prefix>-<id>`, the tables and views its blocks name
    `<prefix>/<name>`, so one document shows it once for each set (a report's results), each filled from its own."""
    blocks = []
    for block in section.blocks:
        moved = {"id": f"{prefix}-{block.id}"}
        if block.KIND == "table":
            moved["table"] = f"{prefix}/{block.table}"
        elif block.KIND == "view":
            moved["view"] = f"{prefix}/{block.view}"
        blocks.append(replace(block, **moved))
    return replace(section, id=f"{prefix}-{section.id}", blocks=tuple(blocks))


def _unique(document: m.Document, where: str) -> None:
    """Parts', sections' and blocks' ids each unique among their own kind (a part's anchor is `part-<id>`)."""
    for what, found in (("part", [p.id for p in document.parts]), ("section", [s.id for _, s in document.sections()]),
                        ("block", [b.id for _, b in document.blocks()])):
        twice = sorted({i for i in found if found.count(i) > 1})
        if twice:
            raise HeimdallError(f"{what} id {twice[0]!r} is used twice", where=where)


def keep(document: m.Document, facts: dict) -> m.Document:
    """`document` with the sections and blocks whose `when` the set's `facts` rule out left out (a part left empty
    with them)."""
    parts = []
    for part in document.parts:
        sections = tuple(replace(s, blocks=tuple(b for b in s.blocks if holds(b.when, facts)))
                         for s in part.sections if holds(s.when, facts))
        if sections:
            parts.append(replace(part, sections=sections))
    return replace(document, parts=tuple(parts), front=tuple(b for b in document.front if holds(b.when, facts)))


def _inputs(block: m.Block) -> str:
    """A block's inputs as --plan says them."""
    said = {"prose": lambda b: f"template {b.template}", "view": lambda b: f"view {b.view}" + (f", the PDF's first {b.cut}" if b.cut else ""),
            "table": lambda b: f"table {b.table}", "files": lambda b: f"{len(b.files)} file(s)",
            "raw": lambda b: f"{len(b.text)} characters", "contents": lambda b: f"depth {b.depth or 'the layout'}s",
            "pages": lambda b: f"set {b.set or 'the section'}'s pages", "compare": lambda b: f"figure {b.figure or 'each'}",
            "tools": lambda b: "the run's tool cards"}
    return said.get(block.KIND, lambda b: "")(block)


def plan_lines(document: m.Document, placed: dict | None = None) -> list[str]:
    """--plan's tree: the document, its parts and sections numbered, each block's kind, id, inputs, where it shows and
    when; `placed`: {block id: the figures it places} where they are known."""
    numbers = m.numbered(document)
    lines = [f"document {document.id}: {document.title or '(untitled)'} · {document.layout.get('engine')}, "
             f"{document.layout.get('density')}, {len(document.sections())} section(s)"]
    for block in document.front:
        lines.append(f"  {block.KIND}")
    for part in document.parts:
        lines.append(f"  {numbers.get(m.anchor(part), '')} {part.title}".rstrip() + f"  [{part.id}]" +
                     (" (appendix)" if part.appendix else ""))
        for section in part.sections:
            extra = "".join(f" · {k} {v}" for k, v in (("only", section.only), ("when", section.when)) if v)
            lines.append(f"    {numbers.get(section.id, '')} {section.title}  [{section.id}]{extra}")
            if section.ask:
                lines.append(f"      ask: template {section.ask}")
            for block in section.blocks:
                said = ", ".join(x for x in (_inputs(block), f"only {block.only}" if block.only else "",
                                             f"when {block.when}" if block.when else "") if x)
                figures = (placed or {}).get(block.id)
                lines.append(f"      {block.KIND} {block.id}" + (f": {said}" if said else "") +
                             (f" · places {len(figures)} figure(s)" if figures else ""))
    return lines
