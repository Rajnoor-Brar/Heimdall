"""A configuration's layers and chain (rank 1): `extends` and `fixed` laid in order, the chain resolved into its tool
groups, the serial and the appendixes, the sweeps' selectors, and `-D`'s sets (`apply_sets`).
"""

from __future__ import annotations

import itertools
import os
import tomllib

from . import schema
from .config_model import EVENTS, SERIAL, Configuration, DEFAULT, count_name
from core.primitives.errors import HeimdallError, did_you_mean
from .sweep import Listed
from core.primitives.values import one, resolve, tag_of


# ── checking ───────────────────────────────────────────────────────────────────────────────────

#: [cfgs.<cfg>]: the configurations.
CFGS = "cfgs"


def _layers(tables: dict[str, dict], where: str) -> dict[str, list[tuple[str, dict]]]:
    """Each configuration's layers, most specific first (V56): its own table ([cfgs.<cfg>], V98), the ones it
    `extends`, in turn. [errand] (V99) and the schema's defaults come after, in `inherited`."""
    out = {}
    for key, table in tables.items():
        chain, seen, parent = [(f"[{CFGS}.{key}]", table)], {key}, table.get("extends")
        while parent:
            if parent not in tables:
                raise HeimdallError(f"extends names '{parent}', which is not a configuration", where=f"{where}: {chain[-1][0]}.extends",
                               hint=did_you_mean(parent, tables) or f"configurations: {', '.join(tables)}")
            if parent in seen:
                raise HeimdallError(f"extends goes round in a circle: {' → '.join([*seen, parent])}", where=f"{where}: [{CFGS}.{key}].extends")
            seen.add(parent)
            chain.append((f"[{CFGS}.{parent}]", tables[parent]))
            parent = tables[parent].get("extends")
        out[key] = chain
    return out


def _deep(base: dict, over: dict) -> dict:
    """`over` merged into `base`, tables recursively, anything else replaced; a "default" keeps base's."""
    out = dict(base)
    for key, value in over.items():
        if value == DEFAULT:
            continue
        out[key] = _deep(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else value
    return out


def _unset(table: dict, plot: bool = False) -> dict:
    """A table with each "default" left out: as if absent. In [plot], its tree's tables too (`[plot.axes.y] gutter =
    "default"`); a figure's and a set's "default" is their parent's, which the layers read."""
    def strip(inner: dict) -> dict:
        return {k: strip(v) if isinstance(v, dict) else v for k, v in inner.items() if v != DEFAULT}
    tree = {at[0] for at in schema.tree("look")} if plot else set()
    return {k: strip(v) if k in tree and isinstance(v, dict) else v for k, v in table.items() if v != DEFAULT}


def _generate_cards(entries, where: str, tools: dict) -> list[str]:
    """generate_cards: tool tables (and "<tag>:<product>") the context file gets beyond the chain (doc:connections);
    whether a product exists is the tool folder's, checked when the point is planned."""
    if not isinstance(entries, list) or not all(isinstance(e, str) for e in entries):
        raise HeimdallError("generate_cards is a list of tool tables: [\"pythia\", \"rivet\", \"herwig:run\"]", where=where)
    for entry in entries:
        tag = entry.partition(":")[0]
        if tag not in tools:
            raise HeimdallError(f"generate_cards names '{tag}', which is not a [tools.<name>] table", where=where,
                           hint=did_you_mean(tag, tools))
    return list(dict.fromkeys(entries))


def _inferred(groups: list[list[str]], tools: dict, keep: dict, base: dict, quantities: dict) -> dict:
    """A configuration's [prelim]: an output of its chain read by a tool of the same group
    is a FIFO; read only later, a file in the point's folder when its producer says keep = false (else a
    product, as any output); [errand] commands as written. "@<quantity>" stands for each tool it may choose."""
    def members(entry: str) -> list[str]:
        if entry.startswith("@") and entry[1:] in quantities:
            return [t for v in quantities[entry[1:]].values for t in fragment_tags(v) if t in tools]
        return [entry] if entry in tools else []
    group_of = {tag: g for g, group in enumerate(groups) for entry in group for tag in members(entry)}
    fifo: list[str] = []
    files: list[str] = []
    for tag, g in group_of.items():
        for name in tools[tag].output:
            readers = [t for t in group_of if name in tools[t].input]
            same = [t for t in readers if group_of[t] == g and t != tag]
            later = [t for t in readers if group_of[t] > g]
            if same and later:
                raise HeimdallError(f"'{name}' is read in {tag}'s group ({', '.join(same)}) and after it ({', '.join(later)}): "
                               "a FIFO has one reader", where=f"[tools.{tag}].output",
                               hint="write two outputs, one for each: fan-out")
            if same and name not in fifo:
                fifo.append(name)
            elif later and keep.get(tag) is False and name not in files:
                files.append(name)
    out: dict = {}
    if fifo:
        out["fifo"] = fifo
    if files:
        out["files"] = files
    if base.get("commands"):
        out["commands"] = base["commands"]
    return out


def _as_list(value) -> list:
    if value is None:
        return []
    return list(value) if isinstance(value, list) else [value]


#: The chain's scoped entries (round 49, design 23 P2): its first `{ before = [...] }`, its last `{ after = [...] }`.
SCOPES = {"before": "first", "after": "last"}


def scoped(entries: list, where: str) -> tuple[list, list | None, list | None]:
    """A chain's entries split into (its per-point entries, its `before` groups, its `after` groups): `{ before =
    [...] }` only as its first entry and `{ after = [...] }` only as its last, each once, each a list in the chain's
    own form. None for one it does not have."""
    rest, found = list(entries), {}
    for key, at in (("before", 0), ("after", -1)):
        if rest and isinstance(rest[at], dict) and set(rest[at]) == {key}:
            value = rest.pop(at)[key]
            if not isinstance(value, list) or not value:
                raise HeimdallError(f"{{ {key} = [...] }} holds the tools run once {key} every point, a list of them",
                                    where=where, hint=f'{{ {key} = ["fetch"] }}')
            found[key] = value
    for entry in rest:
        if isinstance(entry, dict):
            keys = [k for k in entry if k in SCOPES]
            if len(keys) == 1 and len(entry) == 1:
                raise HeimdallError(f"a {{ {keys[0]} = [...] }} entry is the chain's {SCOPES[keys[0]]} entry: it runs once, "
                                    f"{keys[0]} every point", where=where,
                                    hint='chain = [{ before = ["fetch"] }, "pythia", { after = ["merge"] }]')
            raise HeimdallError(f"a table in the chain holds before = [...] or after = [...] alone, got {entry!r}", where=where,
                                hint='chain = [{ before = ["fetch"] }, "pythia", { after = ["merge"] }]')
    if not rest:
        raise HeimdallError("the chain has no tools for its points, only what runs once", where=where,
                            hint='chain = [{ before = ["fetch"] }, "pythia", { after = ["merge"] }]')
    return rest, found.get("before"), found.get("after")


def _groups(entries: list, where: str, tools: dict) -> list[list[str]]:
    """`chain = [A, [B, C], D]` → [[A], [B, C], [D]] (doc:sweeps, C5)."""
    groups = []
    for entry in entries:
        members = entry if isinstance(entry, list) else [entry]
        if not members:
            raise HeimdallError("an empty group in the tool list", where=where)
        for member in members:
            if isinstance(member, list):
                raise HeimdallError("tool groups nest one level only", where=where,
                               hint="write [A, [B, C], D]: an inner list is one group that runs together")
            if not isinstance(member, str):
                raise HeimdallError(f"a tool entry must be a tool's name, got {member!r}", where=where)
            if member.startswith("@"):
                continue                               # a tool chosen by a quantity (V19): resolved per point
            if member not in tools:
                raise HeimdallError(f"'{member}' is not a [tools.<name>] table", where=where,
                               hint=did_you_mean(member, tools) or "define [tools." + member + "]")
        groups.append(list(members))
    return groups


def resolve_chain(groups: list[list[str]], choose, tools: dict) -> list[list[str]]:
    """Groups with each `@<quantity>` replaced by what `choose(name)` gives, (value, where) (V19, V153): a tool tag,
    or a fragment of chain, spliced where the entry stands. `@q` alone in its group (`"@q"` or `["@q"]`) is a
    chain entry: a fragment's items become entries there (a tag a group of one, a list a group), so
    ["@q", "D"] with ["A", ["B", "C"]] is ["A", ["B", "C"], "D"]. Beside other members, a fragment's tags join
    that group, and a group inside it is refused (groups nest one level). [] splices nothing. The result is
    checked as a written chain is: each tag a [tools.<tag>] table (C5), no empty group, a tool once."""
    def items(name: str) -> tuple[list, str]:
        value, where = choose(name)
        if isinstance(value, str):
            return [value], where
        if isinstance(value, list):
            return value, where
        raise HeimdallError(f"@{name} took {value!r}: a selector's value is a tool's name or a list of them (a piece of chain)",
                       where=where, hint='value = "pythia", or ["madgraph", "pythia"], or ["a", ["b", "c"]]')

    out: list[list[str]] = []
    for group in groups:
        if len(group) == 1 and group[0].startswith("@"):                  # an entry of its own: splice entries
            name = group[0][1:]
            fragment, where = items(name)
            for item in fragment:
                members = item if isinstance(item, list) else [item]
                if any(isinstance(m, list) for m in members):
                    raise HeimdallError(f"@{name}'s value nests a group two deep", where=where,
                                   hint='a piece of chain is tool names and groups of them: ["A", ["B", "C"]]')
                if not members:
                    raise HeimdallError(f"@{name}'s value holds an empty group", where=where)
                out.append([(m, where) for m in members])
            continue
        resolved = []
        for member in group:
            if not member.startswith("@"):
                resolved.append((member, ""))
                continue
            name = member[1:]
            fragment, where = items(name)
            if any(isinstance(item, list) for item in fragment):
                raise HeimdallError(f"@{name}'s value puts a group inside the group of @{name}", where=where,
                               hint=f"groups nest one level: write @{name} as a chain entry of its own")
            resolved += [(item, where) for item in fragment]
        if not resolved:
            raise HeimdallError("a group of the chain is empty once its @ entries are chosen",
                           where=next((w for m in group if m.startswith("@") for _, w in [items(m[1:])]), ""))
        out.append(resolved)
    seen: dict[str, str] = {}
    for group in out:
        for tag, where in group:
            if not isinstance(tag, str) or tag not in tools:
                raise HeimdallError(f"'{tag}' is not a [tools.<name>] table", where=where,
                               hint=did_you_mean(str(tag), tools) or "a selector's values name tool tables (see C5)")
            if tag in seen:
                raise HeimdallError(f"'{tag}' is twice in the chain", where=where or seen[tag] or "the chain",
                               hint="a tool table runs once per point: give the second its own table (uses = …)")
            seen[tag] = where
    return [[tag for tag, _ in group] for group in out]


SERIAL_MODES = ("append_last", "occupy_first")


#: An appendix's honorary names (doc:errand-file): the Run's serial and its event count.
HONORARY = (SERIAL, EVENTS)


def _appendixes(prefix, suffix, own: dict, listed: bool, events: int, swept: set, fixed: dict, quantities: dict,
                at: str) -> tuple[list, list, dict, list]:
    """A configuration's appendixes (doc:errand-file): `prefix` and `suffix` as layered (None: unset), its own table's
    (`own`, for the note), whether its events came from a list, its count, the quantities it varies, its fixed specs:
    (prefix, suffix, each appended name's tag, the notes --plan says). Unset, `prefix = ["serial"]` and, for an events
    list, `suffix = ["events"]`. A name in both is the suffix's; one the configuration varies is left out; one not a
    quantity, serial or events, or a quantity with no tag here, is refused."""
    given = {"prefix": ["serial"] if prefix is None else list(prefix),
             "suffix": (["events"] if listed else []) if suffix is None else list(suffix)}
    notes, tags = [], {}
    both = [n for n in given["prefix"] if n in given["suffix"]]
    for name in both:
        if name in (own.get("prefix") or []) and name in (own.get("suffix") or []):
            notes.append(f"{name} is in both prefix and suffix: it names the folder's end")
    given["prefix"] = [n for n in given["prefix"] if n not in both]
    out = {}
    for side, names in given.items():
        kept = []
        for name in dict.fromkeys(names):
            if name not in quantities and name not in HONORARY:
                raise HeimdallError(f"{side} names '{name}', which is not a quantity, serial or events", where=f"{at}.{side}",
                                    hint=did_you_mean(name, [*quantities, *HONORARY]) or "an appendix names a quantity whose tag names the folder")
            if name in swept:
                notes.append(f"{name} varies here: left out of the folder's name")
                continue
            if name == "events":
                tags[name] = count_name(events)
            elif name in quantities:
                if name not in fixed:
                    raise HeimdallError(f"{side} names {name}, which has no tag here: it is neither fixed nor varied",
                                        where=f"{at}.{side}", hint=f"fix it (fixed = {{ {name} = \"<tag>\" }}) or leave it out")
                tags[name] = tag_of(quantities[name], one(quantities[name], fixed[name], f"{at}.fixed.{name}"))
            kept.append(name)
        out[side] = kept
    return out["prefix"], out["suffix"], tags, notes


def _serial(value, where: str) -> tuple[int | None, str]:
    """`serial`: an integer, a fixed serial; a table `{ auto_mode = … }` or nothing, the runner numbers the Run:
    (the serial or None, the mode)."""
    if not isinstance(value, dict):
        return value, SERIAL_MODES[0]
    unknown = sorted(set(value) - {"auto_mode"})
    if unknown:
        raise HeimdallError(f"serial has no key '{unknown[0]}': its one key is auto_mode", where=where)
    mode = value.get("auto_mode", SERIAL_MODES[0])
    if mode not in SERIAL_MODES:
        raise HeimdallError(f"serial's auto_mode {mode!r} is not one of {', '.join(SERIAL_MODES)}", where=where,
                            hint="append_last: the next number after every folder of the label; occupy_first: the least free one")
    return None, mode


def fragment_tags(value) -> list[str]:
    """The tool tags a selector's value names: itself, or a fragment's, flattened (V153)."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [tag for item in value for tag in fragment_tags(item)]
    return []


def chain_prelim(configuration: "Configuration", groups: list[list[str]], tools: dict, quantities: dict) -> dict:
    """A resolved chain's interfaces (V153), inferred from that chain: an alternative that reads an output in its own
    group has a FIFO where another reads it later from a file. [errand].commands are kept."""
    if configuration.inference is None:
        return configuration.prelim
    return _inferred(groups, tools, configuration.inference["keep"], configuration.inference["base"], quantities)


def check_selectors(configuration: "Configuration", quantities: dict, tools: dict, where: str) -> None:
    """Every value of every quantity that chooses a tool here splices into a valid chain (V153), the values no
    point runs included: checked with the file, the others' selectors as nothing."""
    names = {m[1:] for group in configuration.chain for m in group if m.startswith("@")}
    for name in sorted(names):
        if name not in quantities:
            raise HeimdallError(f"@{name} names no [quantities.{name}]", where=where, hint=did_you_mean(name, quantities))
        quantity = quantities[name]
        for value, tag in zip(quantity.values, quantity.tags or [str(v) for v in quantity.values]):
            def choose(asked: str, value=value, tag=tag):
                return (value, f"[quantities.{name}] {tag}") if asked == name else ([], "")
            try:
                resolve_chain(configuration.chain, choose, tools)
            except HeimdallError as error:
                if "empty once" in error.message:                  # another selector, left out here, fills it
                    continue
                raise


#: A product inside a product's values (Q7).
NO_PRODUCT = "a product holds no product: write the quantities that move together as a compound quantity"


def _points(expression, where: str, quantities: dict, compound: dict | None = None) -> Listed | None:
    """`points` (doc:sweeps): a sum `[term, …]` of products `{ <quantity> = <value spec>, … }` and names (`"pdf"` is
    `{ pdf = "all" }`). A Listed of the expression's quantities, in first-appearance order, and its rows, each
    {quantity: value index}: a sum's terms in turn, a product's combinations the first key slowest; its `terms`, each
    term's axes as (fields, value indices). A compound quantity's name sets each of its fields (`compound`), moving
    together. None: one point (`[]` or no key)."""
    compound = compound or {}
    if expression is None or expression == []:
        return None
    terms = expression if isinstance(expression, list) else [expression]
    names: list[str] = []
    rows: list[dict[str, int]] = []
    shapes: list[list[tuple[list[str], list[int]]]] = []
    for number, term in enumerate(terms, start=1):
        at = f"{where}[{number}]" if isinstance(expression, list) else where
        if isinstance(term, str):
            term = {term: "all"}
        if not isinstance(term, dict) or not term:
            raise HeimdallError(f"a term of points is a quantity's name or a product {{ <quantity> = <values>, … }}, "
                                f"got {term!r}", where=at, hint=NO_PRODUCT if isinstance(term, list) else None)
        axes = []
        shape = []
        for name, spec in term.items():
            if name not in quantities and name not in compound:
                raise HeimdallError(f"points names '{name}', which is not a [quantities.<q>] table", where=at,
                                    hint=did_you_mean(name, [*quantities, *compound]) or f"declare [quantities.{name}]")
            if isinstance(spec, dict) or (isinstance(spec, list) and any(isinstance(s, (dict, list)) for s in spec)):
                raise HeimdallError(f"points: {name}'s values are a value spec, not a table", where=f"{at}.{name}",
                                    hint=NO_PRODUCT)
            fields = compound.get(name, [name])
            found = resolve(quantities[fields[0]], spec, f"{at}.{name}", said="points names")
            if not found:
                raise HeimdallError(f"points: {name} = {spec!r} leaves no value", where=f"{at}.{name}")
            axes.append([{field: index for field in fields} for index in found])
            shape.append((fields, found))
            names += [f for f in fields if f not in names]
        shapes.append(shape)
        for combination in itertools.product(*axes):
            row: dict[str, int] = {}
            for part in combination:
                row.update(part)
            rows.append(row)
    listed = Listed(names, rows)
    listed.terms = shapes
    return listed


def _resolved_threads(value: int) -> int:
    return value or (os.cpu_count() or 1)             # 0 = every core: resolved here, never passed on as 0


# ── -D ────────────────────────────────────────────────────────────────────────────────────────

def _literal(text: str):
    try:
        return tomllib.loads(f"v = {text}")["v"]
    except tomllib.TOMLDecodeError:
        return text


def file_sets(sets) -> list[str]:
    """The `-D` keys of `[file]`: they decide what is imported, so they are set before the imports are read."""
    return [item for item in sets if item.partition("=")[0].strip().split(".")[0] == "file"]


def apply_sets(raw: dict, sets: list[str]) -> None:
    """`-D cfgs.pdf.threads=4`, `-D errand.events=100`, `-D cfgs.pdf.vary=[]`: override one value (dotted keys,
    the file's own names). `[file]`'s keys are set in the file as written (`file_sets`), every other key in the
    errand with its imports merged (I-280): -D comes last, over everything a file gives, and a key of an imported
    table changes that key alone. Each table on a key's path is copied, never changed in place."""
    for item in sets:
        key, sep, value = item.partition("=")
        if not sep or not key:
            raise HeimdallError(f"-D expects KEY=VALUE, got '{item}'")
        parts = key.strip().split(".")
        table = raw
        for part in parts[:-1]:
            inner = table.get(part, {})
            if not isinstance(inner, dict):
                raise HeimdallError(f"-D {key}: '{part}' is not a table")
            table[part] = dict(inner)                  # a copy: an imported file's tables are never written
            table = table[part]
        table[parts[-1]] = _literal(value.strip())
