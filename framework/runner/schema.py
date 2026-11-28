"""The errand file's schema: framework/schema/run.toml, and checking a table against it (rank 0). A report's recipe
has its own, framework/schema/report.toml (tables "report" and "section", V207), which an errand file's [report] is too
(V209).

doc:errand-file. Every key's type, allowed values, smallest value, default, inheritance and
whether it takes "default" is written once, in run.toml (V55); config.py and plot.py check their tables
here, and the editor schema (`make schema`) and the reference's key lists come from the same file.

"default" means "keep it as it is": the layer below's value, as if the key were absent. Only a key whose
entry says `default_ok` takes it. What the drawing tool does by itself has its own word, "native"
(doc:errand-file: "default" has one meaning), which a page key (`native_ok`: marked `page` and `default_ok`)
takes at any level.
"""

from __future__ import annotations

import dataclasses
import functools
import json
import math
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .errors import HeimdallError, did_you_mean
from .paths import heimdall_root

DEFAULT = "default"
NATIVE = "native"           # a page key: what the drawing tool does by itself (v2: [plot]'s own "default")
TYPES = {"int": int, "float": (int, float), "str": str, "bool": bool, "list": list, "table": dict}
NAMES = {"int": "an integer", "float": "a number", "str": "a string", "bool": "true or false", "list": "a list",
         "table": "a table"}
#: The tables of run.toml that describe keys (the rest, [sections] and [tree], describe the file).
TABLES = ("file", "errand", "cfg", "quantity", "point", "tool", "plot", "figure", "data", "across_from", "stats", "ranking",
          "cluster")
#: The tables of report.toml, a report's recipe (configs/<A>/<E>.toml with [report], V207).
REPORT_TABLES = ("report", "section")
#: A figure's own keys: the rest are what it sets for its pages.
FIGURE_OWN = ("class", "type", "name", "objects", "labels", "over", "configurations", "op", "x", "y", "pages", "columns",
              "metric", "sort", "weight")


def path(name: str = "run") -> Path:
    return heimdall_root() / "framework" / "schema" / f"{name}.toml"


@functools.cache
def spec(name: str = "run") -> dict:
    """A schema file, a `"registry"` among an entry's choices replaced by the statistics' names (`registry_choices`)."""
    try:
        read = tomllib.loads(path(name).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise HeimdallError(f"cannot read the schema: {error}", where=str(path(name))) from None
    named = {REGISTRY: registry_choices, CLASSES: lambda: list(figure_classes())}
    for table in read.values():
        for entry in table.values() if isinstance(table, dict) else ():
            if isinstance(entry, dict) and set(named) & set(entry.get("choices") or ()):
                entry["choices"] = [n for c in entry["choices"] for n in (named[c]() if c in named else [c])]
    return read


#: Among an entry's choices: the statistics' names, a table's base numbers then every metric of the registry.
REGISTRY = "registry"
#: Among an entry's choices: the figure classes, figure_classes.toml's tables.
CLASSES = "figure_classes"


@dataclass(frozen=True)
class FigureClass:
    """One table of framework/schema/figure_classes.toml: what a figure of the class takes, needs and refuses
    (config.check_figure applies them), and its `--plan` line."""
    name: str
    plan: str
    pages_by: str = "sets"
    labels: str = "objects"
    labels_text: str = ""
    only: dict | None = None
    own: tuple = ()
    refuses: tuple = ()
    needs: tuple = ()
    values: tuple = ()
    objects: dict = field(default_factory=dict)

    @property
    def article(self) -> str:
        """The class with its article: "a merged", "an overlay"."""
        return f"{'an' if self.name[0] in 'aeiou' else 'a'} {self.name}"


#: Each list field's entries' fields, and an objects table's.
_CLASS_ENTRIES = {"only": {"keys", "text", "hint"}, "own": {"keys", "text", "where", "hint", "truthy"},
                  "refuses": {"keys", "text", "hint"}, "needs": {"keys", "any", "text", "where", "hint"},
                  "values": {"key", "pattern", "with", "text", "where", "hint"},
                  "objects": {"needed", "max", "count", "by", "prefix", "prefix_count", "optional_when", "text"}}


@functools.cache
def figure_classes() -> dict[str, FigureClass]:
    """framework/schema/figure_classes.toml, each class's table read into its FigureClass; a field it does not know
    is refused, as a key of an errand file is."""
    where = str(path("figure_classes"))
    try:
        read = tomllib.loads(path("figure_classes").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise HeimdallError(f"cannot read the figure classes: {error}", where=where) from None
    fields = {f.name for f in dataclasses.fields(FigureClass)} - {"name"}
    out = {}
    for name, table in read.items():
        for key, value in table.items():
            if key not in fields:
                raise HeimdallError(f"unknown field '{key}'", where=f"{where}: [{name}]", hint=did_you_mean(key, fields))
            for entry in value if isinstance(value, list) else [value] if key in _CLASS_ENTRIES else ():
                if unknown := set(entry) - _CLASS_ENTRIES[key]:
                    raise HeimdallError(f"unknown field '{sorted(unknown)[0]}'", where=f"{where}: [{name}].{key}",
                                        hint=did_you_mean(sorted(unknown)[0], _CLASS_ENTRIES[key]))
        out[name] = FigureClass(name=name, **{k: tuple(v) if isinstance(v, list) else v for k, v in table.items()})
    return out


def registry_choices() -> list[str]:
    """The numbers every statistics table holds (stats.table.LEGEND_COLUMNS), then the registry's metrics
    (stats.metrics.REGISTRY), each once."""
    from stats import metrics, table
    return [*table.LEGEND_COLUMNS, *(m for m in metrics.REGISTRY if m not in table.LEGEND_COLUMNS)]


#: How a table is named in an error that sends a key to it.
HOMES = {"file": "[file]", "errand": "[errand] (or a configuration)", "cfg": "a configuration ([cfgs.<name>])",
         "quantity": "[quantities.<q>]", "point": "a row of [quantities.<q>].points", "tool": "[tools.<tag>]",
         "plot": "[plot]", "figure": "a figure ([plot.figures.<f>])", "data": "[plot.data]",
         "across_from": "[plot.across_from]", "cluster": "[cluster]"}


def home_of(key: str, here: str) -> str:
    """Where a key that is unknown in table `here` belongs: "'threads' belongs in [errand] (or a configuration)",
    "'errors' belongs in [plot.style] curves.errors" (a style key: Paint's base.toml), or "" when nothing has it."""
    tables = [t for t in TABLES if t != here and key in keys(t)]
    if here in ("errand", "cfg"):
        tables = [t for t in tables if t not in ("errand", "cfg")]
    if "errand" in tables and "cfg" in tables:
        tables.remove("cfg")
    homes = [HOMES.get(t, f"[{t}]") for t in tables]
    if not homes and here in ("plot", "figure"):
        homes = [f"[plot.style] {name}" for name in style_keys() if name.rsplit(".", 1)[-1] == key]
    return f"'{key}' belongs in {' or '.join(homes)}" if homes else ""


@functools.cache
def style_keys() -> tuple[str, ...]:
    """Every style key of Paint's base.toml, dotted (`curves.errors`): what [plot.style] may set."""
    return tuple(name for name, _, _ in style_entries())


def key_path(table: str, name: str | None = None, key: str | None = None) -> str:
    """A key as the errand file writes it, for a message: `[cfgs.pdf].vary`, `[tools.rivet].card`, `[errand].events`."""
    head = f"[{table}.{name}]" if name else f"[{table}]"
    return f"{head}.{key}" if key else head


def keys(table: str) -> dict[str, dict]:
    """The keys of one schema table: name → its entry. A figure's are every [plot] key marked `page`, as
    a child has them ("default" is [plot]'s value; no default of its own), then its own."""
    if table == "figure":
        inherited = {k: {f: v for f, v in e.items() if f not in ("default", "page")} | {"default_ok": True,
                         "native_ok": bool(e.get("default_ok")), "doc": f"as [plot].{k}, for these pages"}
                     for k, e in spec().get("plot", {}).items() if e.get("page")}
        return inherited | spec().get(table, {})
    if table == "plot":
        return {k: e | {"native_ok": True} if e.get("page") and e.get("default_ok") else e
                for k, e in spec().get("plot", {}).items()}
    if table in REPORT_TABLES:
        return spec("report").get(table, {})
    return spec().get(table, {})


def sections() -> tuple[str, ...]:
    return tuple(spec()["sections"]["order"])


def tables() -> list[str]:
    """The tables of run.toml that describe keys: all but [sections] and [tree]."""
    return [t for t in spec() if t not in ("sections", "tree")]


# ── the walk: every table of a file checked at its path ─────────────────────────────────────────

@functools.cache
def tree(name: str) -> dict[tuple[str, ...], dict]:
    """[tree.<name>] of run.toml: each path (a tuple of its parts) → its entry, a mounted tree's paths under its own;
    a schema table's name with no tree of its own is that table alone."""
    if name not in spec()["tree"]:
        return {(): {"table": name}}                         # one table alone ([stats], [ranking]): itself
    out: dict[tuple[str, ...], dict] = {}
    for dotted, entry in spec()["tree"][name].items():
        at = tuple(dotted.split(".")) if dotted else ()
        if "tree" in entry:
            out.update({at + inner: dict(sub) for inner, sub in tree(entry["tree"]).items()})
        else:
            out[at] = dict(entry)
    return out


def _matches(path: tuple[str, ...], pattern: tuple[str, ...]) -> bool:
    return len(path) == len(pattern) and all(p == "*" or p == part for part, p in zip(path, pattern))


def _entry(paths: dict, path: tuple[str, ...]) -> dict | None:
    return next((entry for pattern, entry in paths.items() if _matches(path, pattern)), None)


def _under(paths: dict, path: tuple[str, ...]) -> bool:
    """Whether some path of the tree lies under `path` (a table holding named tables, as [cfgs] does)."""
    return any(len(p) > len(path) and _matches(path, p[:len(path)]) for p in paths)


def _place(where: str) -> tuple[str, tuple[str, ...]]:
    """A message's place split into its file and the table it names: "f.toml: [plot.data]" → ("f.toml", ("plot",
    "data")); "[cluster]" → ("", ("cluster",)); "f.toml" → ("f.toml", ())."""
    found = re.fullmatch(r"(?:(.*?):\s*)?\[([^\[\]]+)\]", where)
    if not found:
        return where, ()
    return found.group(1) or "", tuple(found.group(2).split("."))


def _at(file: str, path: tuple[str, ...]) -> str:
    named = f"[{'.'.join(path)}]"
    return f"{file}: {named}" if file else named


def walk(data: dict, name: str, where: str) -> dict[str, dict]:
    """Every table of `data` checked by the schema table its path in [tree.<name>] names: an unknown key, a type, a
    bound, at any depth; a table at no path is refused, naming its place. `where` is the file, or a table in it
    ("f.toml: [cluster]") when `data` is that table alone. Returns each `extra` table's keys the schema does not
    know, by its dotted path (a tool's folder options). The rules across keys stay their readers'."""
    file, base = _place(where)
    extras: dict[str, dict] = {}
    _walk(data, (), tree(name), file, base, where, extras)
    return extras


def _children(paths: dict, path: tuple[str, ...]) -> list[str]:
    """The names the tree gives tables directly under `path` (for a hint)."""
    return sorted({p[len(path)] for p in paths if len(p) > len(path) and _matches(path, p[:len(path)])} - {"*"})


def _walk(table, path: tuple[str, ...], paths: dict, file: str, base: tuple, here: str, extras: dict) -> None:
    if not isinstance(table, dict):
        raise HeimdallError(f"{_at('', base + path) if base + path else 'the file'} is a table", where=here)
    entry = _entry(paths, path)
    if entry is not None and "checked_by" in entry:
        return
    known = {k: v for k, v in keys(entry["table"]).items() if not entry.get("only") or k in entry["only"]} if entry else {}
    arrayed = any(part.endswith("[]") for part in path)        # under an array of tables: places follow its entry's

    def place(key: str) -> str:
        return f"{here}.{key}" if arrayed else _at(file, base + path + (key,))

    own, inner = {}, []
    for key, value in table.items():
        child = path + (key,)
        if (_entry(paths, child) is not None or _under(paths, child)) and (isinstance(value, dict) or key not in known):
            inner.append((value, child, place(key)))
        elif _entry(paths, path + (f"{key}[]",)) is not None and isinstance(value, list):
            inner += [(item, path + (f"{key}[]",), f"{here} {key} {n}") for n, item in enumerate(value, 1)]
        elif key in known or entry is not None and entry.get("extra"):
            own[key] = value
        elif isinstance(value, dict) or entry is None:
            hint = (home_of(key, entry["table"]) if entry else "") or did_you_mean(key, [*known, *_children(paths, path)])
            raise HeimdallError(f"unknown table {_at('', base + child)}", where=here, hint=hint or None)
        else:
            own[key] = value                                  # an unknown key: check names it, and its home
    if entry is not None:
        found = check(own, entry["table"], here, extra=bool(entry.get("extra")), only=tuple(entry.get("only", ())))
        if entry.get("extra"):
            extras[".".join(base + path)] = found
    for value, child, at in inner:
        _walk(value, child, paths, file, base, at, extras)


def default(table: str, key: str, fallback: Any = None) -> Any:
    return keys(table).get(key, {}).get("default", fallback)


def type_name(kinds: str) -> str:
    return " or ".join(NAMES[k] for k in kinds.split("|"))


def _is(value, kinds: str) -> bool:
    for kind in kinds.split("|"):
        if isinstance(value, bool) and kind != "bool":
            continue                                       # true is not an integer here
        if isinstance(value, TYPES[kind]):
            return True
    return False


def check(values: dict, table: str, where: str, *, subtables: bool = False, extra: bool = False,
          only: tuple[str, ...] = ()) -> dict:
    """Unknown keys are errors (C1) and known keys have their type, choices and bounds. Returns the keys
    the schema does not know when `extra` (a tool's folder options); `subtables` lets a table-valued key
    the schema does not know through (a configuration inside [errand]); `only` restricts the known keys."""
    known = {k: v for k, v in keys(table).items() if not only or k in only}
    extras = {}
    for key, value in values.items():
        entry = known.get(key)
        if entry is None:
            if subtables and isinstance(value, dict):
                continue
            if extra:
                extras[key] = value
                continue
            raise HeimdallError(f"unknown key '{key}'", where=where,
                           hint=home_of(key, table) or did_you_mean(key, known) or f"known keys: {', '.join(known)}")
        if subtables and isinstance(value, dict) and "table" not in entry["type"].split("|"):
            continue                                       # a configuration named like a key ([errand.threads])
        check_value(key, value, entry, f"{where}.{key}" if not where.endswith("]") else f"{where}.{key}")
    return extras


def check_value(key: str, value, entry: dict, where: str) -> None:
    kinds = entry["type"]
    if value == DEFAULT and entry.get("default_ok") or value == NATIVE and entry.get("native_ok"):
        return
    if value == DEFAULT and "str" not in kinds.split("|"):
        raise HeimdallError(f"'{key}' does not take \"default\"", where=where,
                       hint=f"give it {type_name(kinds)}, or leave it out")
    if not _is(value, kinds):
        if isinstance(value, bool):
            raise HeimdallError(f"'{key}' must be {type_name(kinds)}, not true/false", where=where)
        raise HeimdallError(f"'{key}' must be {type_name(kinds)}", where=where, hint=entry.get("hint") or f"got {value!r}")
    items = entry.get("items")
    members = value if isinstance(value, list) else [value]
    if items and isinstance(value, list):
        for item in value:
            if not _is(item, items):
                raise HeimdallError(f"'{key}' entries must be {type_name(items)}", where=where, hint=f"got {item!r}")
    if "length" in entry and isinstance(value, list) and len(value) != entry["length"]:
        raise HeimdallError(f"'{key}' must have {entry['length']} entries", where=where, hint=f"got {len(value)}")
    if ("length" in entry or entry.get("ordered")) and isinstance(value, list):
        for item in value:                       # TOML's nan and inf are floats, and no limit
            if _is(item, "float") and not math.isfinite(item):
                raise HeimdallError(f"'{key}' entries must be finite numbers", where=where, hint=f"got {item!r}")
    if entry.get("ordered") and isinstance(value, list) and len(value) == 2 and all(_is(item, "float") for item in value):
        if not value[0] < value[1]:
            raise HeimdallError(f"'{key}' minimum must be less than its maximum", where=where, hint=f"got {value!r}")
    choices = entry.get("choices")
    if choices:
        for item in members:                     # a choice may be false (normalise = "area" | false, V68)
            if isinstance(item, (str, bool)) and not any(type(item) is type(c) and item == c for c in choices):
                shown = ", ".join(c if isinstance(c, str) else str(c).lower() for c in choices)
                raise HeimdallError(f"{key} must be one of {shown}, not {item!r}", where=where,
                               hint=did_you_mean(item, [c for c in choices if isinstance(c, str)]) if isinstance(item, str) else None)
    item_choices = entry.get("item_choices")
    if item_choices and isinstance(value, list):
        for item in value:
            if isinstance(item, (str, bool)) and not any(type(item) is type(c) and item == c for c in item_choices):
                shown = ", ".join(c if isinstance(c, str) else str(c).lower() for c in item_choices)
                raise HeimdallError(f"'{key}' entries must be one of {shown}, not {item!r}", where=where)
    for item in members if "min" in entry else ():
        if _is(item, "float") and item < entry["min"]:
            raise HeimdallError(f"'{key}' must be at least {entry['min']}", where=where, hint=f"got {item!r}")


# ── the editor schema ───────────────────────────────────────────────────────────────────

def _json_type(kinds: str) -> list[str]:
    return [{"int": "integer", "float": "number", "str": "string", "bool": "boolean", "list": "array",
             "table": "object"}[k] for k in kinds.split("|")]


def _json_key(entry: dict) -> dict:
    out: dict = {"description": "\n\n".join(t for t in (entry.get("doc", ""), entry.get("notes", "")) if t)}
    types = _json_type(entry["type"])
    one = {"type": types if len(types) > 1 else types[0]}
    if "min" in entry:
        one["minimum"] = entry["min"]
    if entry.get("choices") and "array" not in types:
        one["enum"] = entry["choices"]
    if entry.get("items"):
        item_choices = entry.get("item_choices")
        item_types = [kind for kind in _json_type(entry["items"]) if not (item_choices and kind == "string")]
        item = {"type": item_types if len(item_types) > 1 else item_types[0]} if item_types else {}
        if entry.get("choices"):
            item["enum"] = entry["choices"]
        if item_choices:                         # its strings are the choices alone
            item = {"anyOf": [item, {"enum": item_choices}]} if item_types else {"enum": item_choices}
        one["items"] = item
    if "length" in entry:
        one["minItems"] = one["maxItems"] = entry["length"]
    words = [{"const": DEFAULT}] * bool(entry.get("default_ok")) + [{"const": NATIVE}] * bool(entry.get("native_ok"))
    out.update({"anyOf": [one, *words]} if words else one)
    if "default" in entry:
        out["default"] = entry["default"]
    return out


def _object(table: str, open_: bool = False) -> dict:
    properties = {k: _json_key(v) for k, v in keys(table).items()}
    required = [k for k, v in keys(table).items() if v.get("required")]
    return {"type": "object", "properties": properties, **({"required": required} if required else {}),
            "additionalProperties": open_}


def _folder_options() -> dict[str, dict]:
    """Each shipped tool folder's [options] as JSON-schema properties (read as data: the folders are
    tools.py's, a higher rank), for the tool tables' typed keys."""
    kinds = {"list": "array", "table": "object", "str": "string", "int": "integer", "float": "number",
             "bool": "boolean", "flag": "boolean"}
    out = {}
    for spec_file in sorted((heimdall_root() / "framework" / "tools").glob("*/tool.toml")):
        options = tomllib.loads(spec_file.read_text(encoding="utf-8")).get("options", {})
        out[spec_file.parent.name] = {k: {"description": v.get("doc", ""), **({"type": kinds[v["kind"]]} if v.get("kind") in kinds else {})}
                                      for k, v in options.items()}
    return out


def _tools() -> dict:
    """[tools.<tag>]: the common keys; a table named as a shipped folder (or whose `uses` names one) takes that
    folder's options too, and a table of another name is open."""
    base = _object("tool", open_=True)
    by_name = {name: {**base, "properties": {**base["properties"], **options}, "additionalProperties": False}
               for name, options in _folder_options().items()}           # a shipped tool's keys are known: closed
    base["allOf"] = [{"if": {"properties": {"uses": {"const": name}}, "required": ["uses"]},
                      "then": {"properties": options}} for name, options in _folder_options().items() if options]
    return {"type": "object", "properties": by_name, "additionalProperties": base}


def json_schema() -> dict:
    """run.schema.json: the errand file for an editor (Even Better TOML / Taplo, `#:schema` or settings)."""
    quantity = _object("quantity")
    quantity["properties"]["points"]["items"] = {**_object("point", open_=True)}   # a compound row has a value per field
    figure = _object("figure")
    plot = _object("plot")
    plot["properties"]["figures"] = {"type": "object", "additionalProperties": figure}
    plot["properties"]["data"] = _object("data")
    plot["properties"]["data"]["properties"]["map"] = {"type": "object", "additionalProperties": {"type": "string"}}
    plot["properties"]["across_from"] = {**_object("across_from"),
                                         "description": plot["properties"]["across_from"]["description"]}   # V224
    section = _object("section")
    section["properties"]["plot"] = {**plot, "description": section["properties"]["plot"]["description"]}
    report = _object("report")
    report["properties"]["section"] = {**report["properties"]["section"], "items": section}   # [[report.section]] (V209)
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "heimdall errand file (generated from framework/schema/run.toml)",
        "type": "object",
        "properties": {
            "file": _object("file"),
            "errand": _object("errand"),
            "cfgs": {"type": "object", "additionalProperties": _object("cfg")},
            "tools": _tools(),
            "quantities": {"type": "object", "additionalProperties": quantity},
            "plot": plot,
            "stats": _object("stats"),
            "ranking": _object("ranking"),
            "report": report,
            "cluster": _object("cluster"),
            "heimdall": {"type": "object", "description": "the commands' own flags, by their option names"},
        },
        "required": ["errand"],
        "additionalProperties": False,
    }


def write_json_schema(target: Path | None = None) -> Path:
    target = target or path().with_name("run.schema.json")
    target.write_text(json.dumps(json_schema(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return target


if __name__ == "__main__":                                  # make schema
    print(write_json_schema())


def toml_value(value) -> str:
    """A value as the TOML that writes it."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return f'"{value}"'
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(v) for v in value) + "]"
    return str(value)


def stack_entries() -> list[tuple[str, str, str]]:
    """recipes/settings.toml's keys in file order: (dotted key, default as written, comment): the comment beside a key,
    with what continues it, else the comment block just above it."""
    text = (heimdall_root() / "recipes" / "settings.toml").read_text(encoding="utf-8")
    values = tomllib.loads(text)
    out, table, above, column = [], "", [], None
    depth = 0
    for line in text.splitlines():
        if depth:                                                    # inside a multi-line list
            depth += line.count("[") - line.count("]")
            continue
        if (head := re.match(r"\[([\w.]+)\]", line)):
            table, above, column = head.group(1), [], None
            continue
        if (key := re.match(r"(\w+)\s*=", line)):
            found = re.search(r"\s#\s?(.*)$", line)
            value = line[key.end():].split(" #")[0]
            depth = value.count("[") - value.count("]")
            name = f"{table}.{key.group(1)}" if table else key.group(1)
            data = values
            for part in name.split("."):
                data = data[part]
            out.append([name, toml_value(data), found.group(1).strip() if found else " ".join(above)])
            column, above = (found.start() + 1 if found else None), []
            continue
        if line.strip().startswith("#"):
            if column is not None and out and line.index("#") == column:
                out[-1][2] += " " + line.strip()[1:].strip()
            else:
                column = None
                above.append(line.strip()[1:].strip())
        else:
            above, column = [], None
    return [tuple(e) for e in out]


def style_entries() -> list[tuple[str, str, str]]:
    """base.toml's keys in file order: (dotted key, default as written, comment). A comment-only line
    under a key, indented to its comment, continues that key's comment; a key without one has its
    table's (`[page.margins]   # fractions of the page`)."""
    path = heimdall_root() / "src" / "Apps" / "Paint" / "base.toml"
    text = path.read_text(encoding="utf-8")
    values = tomllib.loads(text)
    out: list[list[str]] = []
    table, column, about = "", None, ""
    for line in text.splitlines():
        if (head := re.match(r"\[([\w.]+)\]", line)):
            table, column = head.group(1), None
            about = found.group(1).strip() if (found := re.search(r"\s#\s?(.*)$", line)) else ""
            continue
        if (key := re.match(r"(\w+)\s*=", line)):
            name = f"{table}.{key.group(1)}" if table else key.group(1)
            comment = about
            if (found := re.search(r"\s#\s?(.*)$", line)):
                comment, column = found.group(1).strip(), found.start() + 1
            value = values
            for part in name.split("."):
                value = value[part]
            out.append([name, toml_value(value), comment])
            continue
        if out and column is not None and line.strip().startswith("#") and line.index("#") == column:
            out[-1][2] += " " + line.strip()[1:].strip()
        else:
            column = None
    return [tuple(e) for e in out]
