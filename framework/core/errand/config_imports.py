"""What an errand file takes from other files (rank 1): presets (`presets/`, `[errand] presets`), the tables it imports
from other errand files, and its `${vars}`.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from . import schema
from .config_chain import CFGS, _as_list, _deep
from .config_model import DEFAULT, DEFAULT_PRESETS, PRESET, TABLES, count_name, is_errand_file, name_of, unknown_table
from core.primitives.errors import HeimdallError, did_you_mean
from core.primitives.paths import configs_root, heimdall_root, in_record, resolve


# ── loading ────────────────────────────────────────────────────────────────────────────────────

def _read(path: Path) -> dict:
    """An errand file's tables, as written."""
    return _form(_toml(path), path)


def _form(raw: dict, path: Path) -> dict:
    """An errand file's tables, as written: a file with an [errand] that is not an errand file of this Heimdall is
    refused; one with no [errand] (a file another imports, a preset) is read as it is. A table no errand file has is
    refused where it is written, in this file or the one it imports. `[cluster]` is refused too: it is `[slurm]` (design 30)."""
    schema.refuse_retired(raw, str(path))
    if "cluster" in raw:
        raise HeimdallError("[cluster] is now [slurm]; the old name is no longer read", where=str(path),
                            hint="forge/rewrites/old_names.py rewrites a work dir's files")
    if "errand" in raw and not is_errand_file(raw):
        raise HeimdallError("not an errand file of this Heimdall: it has no [file], [cfgs] or [errand] chain",
                            where=str(path), hint="docs: errand-file")
    for key in raw:
        if key not in TABLES:
            raise unknown_table(key, str(path))
    return raw


def _loaded(text: str, path: Path) -> dict:
    """A TOML file's tables, as written."""
    return tomllib.loads(text)


def _toml(path: Path) -> dict:
    try:
        return _loaded(path.read_text(encoding="utf-8"), path)
    except OSError:
        raise HeimdallError("cannot read the file", where=str(path)) from None
    except tomllib.TOMLDecodeError as error:
        escape = "escape" in str(error).lower() or "'\\'" in str(error)
        raise HeimdallError(f"not valid TOML: {error}", where=str(path),
                       hint="in a \"…\" string a backslash starts a TOML escape: write the label in single quotes, "
                            "'PDF4LHC21\\_40', or double the backslash, \"PDF4LHC21\\\\_40\"" if escape else None) from None


#: How an included file's sections meet the file's (V56): whole entries replace for quantities and tools
#: (a redefined quantity takes nothing of the included one), [errand]'s and a configuration's keys one by one, tables recursively else.
ENTRIES = ("quantities", "tools")


def _over(base: dict, over: dict) -> dict:
    """`over`'s tables laid over `base`'s (V56): quantities and tools key by key (doc:errand-file: a tool's one key
    changed, a quantity's fixed given), configurations whole, [errand]'s keys one by one, tables deep."""
    out = dict(base)
    for section, value in over.items():
        if section in ENTRIES and isinstance(value, dict):
            below = dict(out.get(section, {}))
            for tag, table in value.items():
                below[tag] = _deep(below[tag], table) if isinstance(below.get(tag), dict) and isinstance(table, dict) else table
            out[section] = below
        elif section in ("errand", CFGS) and isinstance(value, dict):  # [errand] keys one by one, configurations whole
            out[section] = {**out.get(section, {}), **value}
        elif isinstance(value, dict) and isinstance(out.get(section), dict):
            out[section] = _deep(out[section], value)
        else:
            out[section] = value
    return out


#: Where a record's snapshot keeps the copies of Heimdall's presets its run read (config/.presets/<name>.toml).
SNAPSHOT_PRESETS = ".presets"


def presets_root() -> Path:
    return heimdall_root() / "framework" / "schemas" / "presets"


def preset_path(name: str, where: str) -> Path:
    """heimdall:<name>: framework/schemas/presets/<name>.toml, refused naming those there when it is not one; while configs/ is a
    record's snapshot, the copy it keeps, as the run read it."""
    stem = f"{name[len(PRESET):].removesuffix('.toml')}.toml"
    kept = configs_root() / SNAPSHOT_PRESETS / stem
    if in_record() and "/" not in stem and kept.is_file():
        return kept
    source = presets_root() / stem
    if not name[len(PRESET):] or "/" in name[len(PRESET):] or not source.is_file():
        there = ", ".join(PRESET + p.stem for p in sorted(presets_root().glob("*.toml"))) or "(none)"
        raise HeimdallError(f"no preset '{name}'", where=where, hint=f"Heimdall's presets: {there}")
    return source


#: What a preset may hold: tables in no identity.
PRESET_TABLES = ("stats", "ranking", "report", "plot")


def presets_of(raw: dict, path: Path) -> list[str]:
    """[file].presets: absent (or true) the default preset, false none, a list those, in order."""
    given = raw.get("file", {}).get("presets", True)
    where = f"{path}: [file].presets"
    if given is True:
        return list(DEFAULT_PRESETS)
    if given is False:
        return []
    if not isinstance(given, list) or not all(isinstance(n, str) and n for n in given):
        raise HeimdallError(f"presets is true, false or a list of names, got {given!r}", where=where)
    return list(given)


def presets_named(source: dict) -> list[str]:
    """The presets a document's config was read with: its [source] presets (false: none), the default when it names none
    (a document written before presets were)."""
    named = source.get("presets", DEFAULT_PRESETS)
    return [] if named is False else list(named)


def run_name(errand, configuration) -> str:
    """The errand a configuration's Run is recorded under: [errand].name (or the one its configurations share), else
    the configuration's own folder."""
    return errand.name if errand.name is not None else configuration.run_folder


def errand_folder(errand, command: str) -> str:
    """The errand folder of an output made for the errand as a whole (`command`): [errand].name, else the one name every
    configuration shares; refused when they go to several."""
    if errand.name is not None:
        return errand.name
    folders = sorted({c.run_folder for c in errand.configurations.values()})
    raise HeimdallError(f"the configurations go to {len(folders)} errand folders ({', '.join(folders)}): name the errand "
                        f"with [errand] name for {command}", where=f"{errand.path}: [errand]")


def shown_name(errand) -> str:
    """An errand as a line names it: its name, else its configurations' folders."""
    return errand.name if errand.name is not None else ", ".join(sorted({c.run_folder for c in errand.configurations.values()}))


def presets_read(errand) -> list[str]:
    """The presets a config (its `presets`) or a document (its [source] presets) is read with."""
    presets = getattr(errand, "presets", None)
    return presets_named(getattr(errand, "source", None) or {}) if presets is None else list(presets)


def preset_given(errand, name: str) -> set[str]:
    """The keys of a config's or a document's [<name>] a preset gave it (its `included`, naming a preset of its presets)."""
    presets = presets_read(errand)
    return {k.split(".", 1)[1] for k, v in (getattr(errand, "included", None) or {}).items()
            if k.split(".")[0] == name and (str(v).startswith(PRESET) or v in presets)}


def laid(tables: dict, names: list[str], assignment: str, where: str) -> tuple[dict, dict]:
    """`tables` ([plot], [stats], [ranking], …) with these presets laid under them, as a config's are (key by key, the
    tables' own winning): a plot document's, read with the presets its config was read with (G9). The merged tables,
    and which preset gave each "<table>.<key>" they have not."""
    merged: dict = {}
    gave: dict[str, str] = {}
    for name in names:
        source = _import_path(name, assignment, where)
        part = _read(source)
        other = sorted(set(part) - set(PRESET_TABLES))
        if other:
            raise HeimdallError(f"a preset holds [{'], ['.join(PRESET_TABLES)}] alone, not [{other[0]}]", where=f"{source} ({name})")
        part = {t: part[t] for t in tables if isinstance(part.get(t), dict)}
        gave.update({f"{t}.{k}": name for t, table in part.items() for k in table})
        merged = _over(merged, part)
    gave = {k: v for k, v in gave.items() if k.split(".", 1)[1] not in (tables.get(k.split(".")[0]) or {})}
    return _over(merged, {t: dict(v or {}) for t, v in tables.items()}), gave


def _import_path(name, assignment: str, where: str, folder: Path | None = None) -> Path:
    """An import, named as `heimdall run` names a config (V94): `name` a file beside the one importing it (in
    `folder`; configs/<A>/ without one), `<folder>/<E>` another folder's, `./…` from the repository root, `/…`
    absolute, `heimdall:<name>` a preset of Heimdall's (framework/schemas/presets/<name>.toml); `.toml` optional."""
    if not isinstance(name, str) or not name:
        raise HeimdallError(f"an import names a file, got {name!r}", where=where)
    if name.startswith(PRESET):
        return preset_path(name, where)
    plain = "/" in name and not name.startswith(("./", "/"))
    source = resolve(name, "config" if plain else "import", assignment=assignment, folder=folder, where=where)
    if source.suffix != ".toml" and not source.exists():
        source = source.with_name(source.name + ".toml")
    if not source.is_file():
        raise HeimdallError(f"no file '{name}' to import", where=where,
                       hint="a bare name is beside the file naming it; <A>/<E> another assignment's; ./… the repository's")
    return source


def _parts(dotted, where: str) -> list[str]:
    if not isinstance(dotted, str) or not dotted or any(not p for p in dotted.split(".")):
        raise HeimdallError(f"expected a dotted key (quantities.pdf, cfgs.default, plot.figures.eta), got {dotted!r}", where=where)
    return dotted.split(".")


def _has(table: dict, parts: list[str]) -> bool:
    for part in parts:
        if not isinstance(table, dict) or part not in table:
            return False
        table = table[part]
    return True


def _nearest(table: dict, parts: list[str]) -> str | None:
    """The nearest existing key at the level where a dotted path stops matching."""
    for part in parts:
        if not isinstance(table, dict) or part not in table:
            return did_you_mean(part, list(table)) if isinstance(table, dict) else None
        table = table[part]
    return None


def _without(table: dict, parts: list[str]) -> dict:
    out = dict(table)
    if len(parts) == 1:
        del out[parts[0]]
    else:
        out[parts[0]] = _without(out[parts[0]], parts[1:])
    return out


def _only(part: dict, keys: list, source: Path, where: str, said: list | None = None) -> dict:
    """An import's `only` (V95): just these sections or dotted keys of the file, each of which it has; `said`, each
    as the importing file wrote it, for a refusal."""
    out: dict = {}
    keys = _as_list(keys)
    for dotted, written in zip(keys, _as_list(said) if said is not None else keys):
        parts = _parts(dotted, where)
        if not _has(part, parts):
            raise HeimdallError(f"only names '{written}', which {source.name} has not", where=where,
                           hint=_nearest(part, parts) or f"its sections: {', '.join(part)}")
        value, target = part, out
        for name in parts[:-1]:
            value = value[name]
            target = target.setdefault(name, {})
        target[parts[-1]] = value[parts[-1]]
    return out


def _entry(entry, where: str) -> tuple[str, list | None]:
    """An import entry: a name, or { from = name, only = [keys] }."""
    if isinstance(entry, dict):
        unknown = sorted(set(entry) - {"from", "only"})
        if unknown or "from" not in entry:
            raise HeimdallError("an import table is { from = \"<config>\", only = [\"<section or dotted key>\", …] }",
                           where=where, hint=f"not {unknown[0]}" if unknown else "it needs from")
        return entry["from"], _as_list(entry.get("only")) or None
    return entry, None


def _assignment_of(path: Path, raw: dict, fallback: str) -> str:
    """The assignment a file's bare paths are relative to: its folder under configs/, else its [errand].assignment."""
    try:
        parts = path.resolve().relative_to(configs_root().resolve()).parts
    except ValueError:
        parts = ()
    return parts[0] if len(parts) > 1 else raw.get("errand", {}).get("assignment") or fallback


def _rebased(raw: dict, assignment: str, folder: Path) -> dict:
    """An imported file of another folder, its bare path keys made absolute against its own folder (cards,
    filters, its master: beside it) and assignment (V94), so its tools find their cards wherever it is imported. The keys
    are those the schema marks `path`, and the values of a quantity that gives a tool its cards, with each `fixed` that
    names one by its value; a value that is ./…, /… or path:<command> is left as it is. Paths are resolved alike either
    way, so no identity moves."""
    def fixed(value, root: str):
        if isinstance(value, list):
            return [fixed(v, root) for v in value]
        if not isinstance(value, str) or not value or value.startswith(("./", "/", "path:")) or value == DEFAULT:
            return value
        return str(resolve(value, root, assignment=assignment, folder=folder))

    def marked(table: str) -> dict[str, str]:
        return {k: e["path"] for k, e in schema.keys(table).items() if "path" in e}

    out = {**raw}
    tool = marked("tool")
    if isinstance(raw.get("tools"), dict):
        out["tools"] = {tag: {k: fixed(v, tool[k]) if k in tool else v for k, v in table.items()}
                        if isinstance(table, dict) else table for tag, table in raw["tools"].items()}
    if isinstance(raw.get("quantities"), dict):
        cards = {name: q for name, q in raw["quantities"].items() if _gives_cards(q)}

        def chosen(table: dict) -> dict:
            """A table quantity = its fixed point: one given by its value, not its tag, follows the value."""
            return {name: fixed(spec, tool["card"]) if name in cards and _by_value(cards[name], spec) else spec
                    for name, spec in table.items()}

        def follows(table):
            return {**table, "fixed": chosen(table["fixed"])} if isinstance(table, dict) and isinstance(table.get("fixed"), dict) else table

        out["quantities"] = dict(raw["quantities"])
        for name, q in cards.items():
            rows = [{**row, "value": fixed(row["value"], tool["card"])} if isinstance(row, dict) and "value" in row else row
                    for row in q["points"]]
            out["quantities"][name] = {**q, "points": rows, **({"fixed": chosen({name: q["fixed"]})[name]} if "fixed" in q else {})}
        if "errand" in raw:
            out["errand"] = follows(raw["errand"])
        if isinstance(raw.get("cfgs"), dict):
            out["cfgs"] = {name: follows(table) for name, table in raw["cfgs"].items()}
    for section, table in (("plot", "plot"), ("file", "file")):
        if isinstance(raw.get(section), dict):
            out[section] = {k: fixed(v, marked(table)[k]) if k in marked(table) else v for k, v in raw[section].items()}
    return out


def _by_value(q: dict, spec) -> bool:
    """Whether a fixed point of `q` is given by a row's value, not by a tag, which is read first (values.one)."""
    rows = [row for row in q["points"] if isinstance(row, dict)]
    return spec in [row.get("value") for row in rows] and spec not in [row.get("tag") for row in rows]


def _gives_cards(q) -> bool:
    """A quantity as written whose values are cards: `to = { "<tool>/card" = true }`."""
    return isinstance(q, dict) and isinstance(q.get("points"), list) and isinstance(q.get("to"), dict) \
        and any(name.endswith("/card") and value is True for name, value in q["to"].items())


def _wrote(writers: dict | None, table: dict, path, prefix: tuple = ()) -> None:
    """Into `writers`: each key's dotted path in `table`, at any depth, written by `path` (a later writer wins)."""
    if writers is None:
        return
    for key, value in table.items():
        writers[prefix + (key,)] = str(path)
        if isinstance(value, dict):
            _wrote(writers, value, path, prefix + (key,))


def _imports(raw: dict, path: Path, assignment: str, chain: tuple[Path, ...], writers: dict | None = None) -> tuple[dict, dict, list]:
    """[file].import = ["common", "Other/run"]: the run starts from those files' tables, in order, and its
    own win (V56, V93); the file being run's presets ([file].presets, the default preset when it names none)
    come before its imports, an imported file's own are not read. Each imported file is read the same way first, so imports nest (V94), depth-first;
    a circle is refused. Returns the merged tables, which file gave each quantity, tool and configuration
    ("b.toml" or, through b, "b.toml ← c.toml") and which preset gave each key of [stats], [ranking], [report]
    and [plot] the file has not ("heimdall:default"), and every imported file's (assignment, name). `writers` gets
    which file wrote each key path (a refusal names it, not the importer)."""
    own = _as_list(raw.get("file", {}).get("import"))
    presets = presets_of(raw, path) if len(chain) == 1 else []      # the file being run's alone: one layer
    names = presets + own
    if not names:
        if raw.get("file", {}).get("drop"):
            raise HeimdallError("drop removes what an import brought in, and this file imports nothing", where=f"{path}: [file].drop")
        _wrote(writers, raw, path)
        return raw, {}, []
    where = f"{path}: [file].import"
    merged: dict = {}
    origins: dict[str, str] = {}
    located: list = []
    gave: dict[str, str] = {}                    # "<table>.<key>" a preset gave → the preset
    for number, entry in enumerate(names):
        at = f"{path}: [file].presets" if number < len(presets) else where
        name, said = _entry(entry, at)
        only = None if said is None else list(said)
        source = _import_path(name, assignment, at, path.parent)
        if source.resolve() in chain:
            circle = " → ".join(p.name for p in (*chain, source.resolve()))
            raise HeimdallError(f"imports go round in a circle: {circle}", where=where)
        part = _read(source)
        if isinstance(name, str) and name.startswith(PRESET):
            other = sorted(set(part) - set(PRESET_TABLES))
            if other:
                raise HeimdallError(f"a preset holds [{'], ['.join(PRESET_TABLES)}] alone, not [{other[0]}]", where=f"{source} ({name})")
        theirs = _assignment_of(source, part, assignment)
        part, inner, deeper = _imports(part, source, theirs, (*chain, source.resolve()), writers)
        if only is not None:                     # V101: a file's vars come with whatever is taken of it
            given = part.get("file", {}).get("vars")
            part = _only(part, only, source, where, said)
            if given:
                part = {**part, "file": {**part.get("file", {}), "vars": given}}
        if theirs != assignment or source.resolve().parent != path.resolve().parent:
            part = _rebased(part, theirs, source.parent)
        if "name" in part.get("errand", {}):
            located.append((part["errand"].get("assignment", theirs), part["errand"]["name"], source))
        located += deeper
        part = {**part, "file": {k: v for k, v in part.get("file", {}).items() if k not in ("import", "drop", "presets")}}
        if not part["file"]:
            del part["file"]
        for key in [f"{s}.{k}" for s in ENTRIES for k in part.get(s, {})] + _run_entries(part):
            origins[key] = f"{source.name} ← {inner[key]}" if key in inner else source.name
        for key in [f"{t}.{k}" for t in PRESET_TABLES if isinstance(part.get(t), dict) for k in part[t]]:
            if isinstance(name, str) and name.startswith(PRESET):
                gave[key] = name
            else:
                gave.pop(key, None)
        merged = _over(merged, part)
    for dotted in _as_list(raw.get("file", {}).get("drop")):   # V95: out of what came in, before this file
        parts = _parts(dotted, f"{path}: [file].drop")
        if not _has(merged, parts):
            raise HeimdallError(f"drop names '{dotted}', which no import gave", where=f"{path}: [file].drop",
                           hint=_nearest(merged, parts) or "drop removes what an import brought in")
        merged = _without(merged, parts)
        origins = {k: v for k, v in origins.items() if k != dotted and not k.startswith(dotted + ".")}
        gave = {k: v for k, v in gave.items() if k != dotted and not k.startswith(dotted + ".")}
    for section in ENTRIES:                                           # the file's own entries are its own
        for key in raw.get(section, {}):
            origins.pop(f"{section}.{key}", None)
    for key in _run_entries(raw):
        origins.pop(key, None)
    origins.update({k: v for k, v in gave.items()
                    if not (isinstance(raw.get(k.split(".")[0]), dict) and k.split(".", 1)[1] in raw[k.split(".")[0]])})
    _wrote(writers, raw, path)                                        # its own keys win
    return _over(merged, raw), origins, located


def _run_entries(raw: dict) -> list[str]:
    """The tables an import gives whole: cfgs.<cfg>."""
    return [f"{CFGS}.{k}" for k in raw.get(CFGS, {})]


def _with_imports(raw: dict, path: Path, writers: dict | None = None) -> tuple[dict, dict, list]:
    """The file being run, its imports laid under it (V94). Its location is its own: it sets [errand].name
    and assignment itself (that no folder of it is an imported run's is load's to check, V100). `writers`: see
    _imports."""
    own = raw.get("errand", {})
    if not _as_list(raw.get("file", {}).get("import")):
        if not presets_of(raw, path):
            if raw.get("file", {}).get("drop"):
                raise HeimdallError("drop removes what an import brought in, and this file imports nothing", where=f"{path}: [file].drop")
            return raw, {}, []
        merged, origins, _ = _imports(raw, path, own.get("assignment", ""), (path.resolve(),), writers)
        return merged, origins, []
    if "assignment" not in own:
        raise HeimdallError("a file that imports sets its own [errand].assignment: its location is never imported",
                       where=f"{path}: [errand]")
    merged, origins, located = _imports(raw, path, own["assignment"], (path.resolve(),), writers)
    if "name" not in own and "name" in merged.get("errand", {}):        # its location is its own: never an import's name
        merged = {**merged, "errand": {k: v for k, v in merged["errand"].items() if k != "name"}}
        origins = {k: v for k, v in origins.items() if k != "errand.name"}
    return merged, origins, sorted({source for *_, source in located})


def _imported_files(raw: dict, path: Path, assignment: str, chain: tuple[Path, ...] = ()) -> list[Path]:
    """Every file an errand file imports, at every level, depth-first (a record's snapshot copies them, V158);
    _imports' own list holds only the imported runs."""
    out: list[Path] = []
    chain = chain or (path.resolve(),)
    for entry in _as_list(raw.get("file", {}).get("import")):
        name, _ = _entry(entry, f"{path}: [file].import")
        source = _import_path(name, assignment, f"{path}: [file].import", path.parent)
        if source.resolve() in chain or source.resolve() in out:
            continue
        out.append(source.resolve())
        part = _read(source)
        out += [f for f in _imported_files(part, source, _assignment_of(source, part, assignment), (*chain, source.resolve()))
                if f not in out]
    return out


def _folder_list(errand) -> list[tuple[str, str]]:
    """Each configuration's folder, <A>/<E>/<name> (as tools_point.run_dir makes it; NN in the serial's place when
    the runner numbers it), with its key."""
    out = []
    for key, c in errand.configurations.items():
        folder = name_of(c, c.serial if c.serial is not None else "NN" if c.serial_auto else None)
        out.append((f"{errand.assignment}/{c.run_folder or errand.name}/{folder}", key))
    return out


def _numbered(folder: str) -> re.Pattern:
    """A folder's names on disk: an NN tag (the runner's serial) any number of two digits or more."""
    return re.compile("".join(r"\d{2,}" if part == "NN" else re.escape(part) for part in re.split(r"([_/])", folder)))


def _clash(one: str, other: str) -> bool:
    """Two folders are one: the same, or a folder the runner numbers (NN in its serial's place) and any of its
    numbers."""
    sample = lambda folder: re.sub(r"(?<![^_/])NN(?![^_/])", "00", folder)
    return one == other or bool(_numbered(one).fullmatch(sample(other))) or bool(_numbered(other).fullmatch(sample(one)))


def _own_folders(errand) -> None:
    """A configuration the runner numbers has its folder to itself: another of this file with its label
    would share the numbers. A run with compare figures needs an errand folder for them."""
    figures = (errand.plot or {}).get("figures") or {}
    if any(isinstance(f, dict) and f.get("class") == "compare" for f in figures.values()):
        errand_folder(errand, "its compare figures")
    mine = _folder_list(errand)
    for i, (folder, key) in enumerate(mine):
        for other, other_key in mine[i + 1:]:
            if _clash(folder, other):
                shown = folder if folder == other or "NN" in re.split(r"[_/]", folder) else other
                raise HeimdallError(f"configurations '{key}' and '{other_key}' would both write {shown}", where=f"{errand.path}",
                               hint="give one of them another folder (or name); a folder the runner numbers is one configuration's")


#: A var cited in an errand file's text (V96); a page text's {q:…}/{opt:…} placeholders are the plot stage's.
VAR = re.compile(r"\{var:([A-Za-z_][A-Za-z0-9_]*)\}")


def _toml_text(value) -> str:
    return ("true" if value else "false") if isinstance(value, bool) else str(value)


def with_vars(raw: dict, path: Path) -> dict:
    """[file.vars] (V96): `{var:name}` in any string of the file replaced, after the imports and --set,
    before anything is checked, so an identity sees only the result. A string that is one var takes the
    var's value as it is (a number stays a number); inside a longer string a var must be a scalar. An
    imported file's {var:…} takes this file's value, so a shared file may be written with parameters."""
    found = raw.get("file", {}).get("vars", {})
    where = f"{path}: [file.vars]"
    if not isinstance(found, dict):
        raise HeimdallError("[file.vars] is a table: name = value", where=where)
    for name, value in found.items():
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise HeimdallError(f"a var's name is a word (letters, digits, _), not '{name}'", where=where)
        if isinstance(value, dict) or (isinstance(value, str) and VAR.search(value)):
            raise HeimdallError(f"var '{name}' is a value, not a table or another var", where=f"{where}.{name}")

    def lookup(name: str, at: str):
        if name not in found:
            raise HeimdallError(f"{{var:{name}}} is not in [file.vars]", where=f"{path}: {at}",
                           hint=did_you_mean(name, list(found)) or (f"vars: {', '.join(found)}" if found else "declare it in [file.vars]"))
        return found[name]

    def walk(value, at: str):
        if isinstance(value, str):
            if (whole := VAR.fullmatch(value)):
                return lookup(whole[1], at)

            def inline(match):
                given = lookup(match[1], at)
                if isinstance(given, list):
                    raise HeimdallError(f"{{var:{match[1]}}} is a list: it can only be a whole value", where=f"{path}: {at}")
                return _toml_text(given)
            return VAR.sub(inline, value)
        if isinstance(value, dict):
            return {k: walk(v, f"{at}.{k}" if at else k) for k, v in value.items()}
        if isinstance(value, list):
            return [walk(v, at) for v in value]
        return value

    out = {section: walk(value, section) for section, value in raw.items() if section != "file"}
    if "file" in raw:
        out["file"] = {k: (v if k == "vars" else walk(v, f"file.{k}")) for k, v in raw["file"].items()}
    return out


#: What a configuration may set of the file's own (V179): its vars, over [file.vars]; its data, for [plot.data].
OWN_TABLES = ("vars", "data")


def _own_of(raw: dict, key: str | None) -> dict:
    """A configuration's own vars and data (V179), through the configurations it extends: vars merged (its
    own win), data the nearest."""
    cfgs = raw.get(CFGS, {}) if isinstance(raw.get(CFGS), dict) else {}
    if key not in cfgs:                                 # one of a family: <name>_<count> reads <name>'s
        key = next((n for n, t in cfgs.items() if isinstance(t, dict) and isinstance(t.get("events"), list)
                    and key in {f"{n}_{count_name(c)}" for c in t["events"]}), key)
    chain, seen = [], set()
    while isinstance(cfgs.get(key), dict) and key not in seen:
        seen.add(key)
        chain.append(cfgs[key])
        key = cfgs[key].get("extends")
    out: dict = {}
    for table in reversed(chain):
        if isinstance(table.get("vars"), dict):
            out["vars"] = {**out.get("vars", {}), **table["vars"]}
        if "data" in table:
            out["data"] = table["data"]
    return out


def _with_own(raw: dict, own: dict) -> dict:
    """The file as one configuration reads it (V179): its vars over [file.vars], its data for [plot].data."""
    if not own:
        return raw
    out = {**raw, "file": {**raw.get("file", {})}}
    if "vars" in own:
        out["file"]["vars"] = {**raw.get("file", {}).get("vars", {}), **own["vars"]}
    if "data" in own:
        out["plot"] = {**raw.get("plot", {}), "data": own["data"]}
    return out
