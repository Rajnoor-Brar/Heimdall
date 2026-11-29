"""A configuration's layers and chain (rank 1): `extends` and `fixed` laid in order, the chain resolved into its tool
groups, the serial, the sweeps' selectors, and `-D`'s sets (`apply_sets`).
"""

from __future__ import annotations

import os
import tomllib

from . import schema
from .config_model import Configuration, DEFAULT
from .errors import HeimdallError, did_you_mean
from .quantities import select
from .sweep import Listed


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


def _listed(entry, where: str, quantities: dict) -> Listed:
    """`{ points = [{ generator = "py8", pdf = "nn23" }, { generator = "hw7" }] }`: listed combinations (V154), each
    row naming one point of each quantity it sets, by tag, value or "#N"; a quantity left out of a row is not set
    there. Equal rows are refused; a quantity's exclude does not apply (the rows are explicit)."""
    form = 'vary = [{ points = [{ <quantity> = "<tag>", … }, …] }]'
    if not isinstance(entry, dict) or set(entry) != {"points"} or not isinstance(entry["points"], list) or not entry["points"]:
        raise HeimdallError("a table in vary lists combinations: { points = [...] }, a row of quantities each", where=where,
                       hint=form)
    members: list[str] = []
    rows: list[dict[str, int]] = []
    for number, row in enumerate(entry["points"], start=1):
        if not isinstance(row, dict) or not row:
            raise HeimdallError(f"listed point {number} is not a table naming a point of each quantity it sets", where=where,
                           hint=form)
        indices = {}
        for name, ref in row.items():
            if name not in quantities:
                raise HeimdallError(f"listed point {number} sets '{name}', which is not a [quantities.<q>] table", where=where,
                               hint=did_you_mean(name, quantities) or f"declare [quantities.{name}]")
            indices[name] = select(quantities[name], ref, f"{where}: listed point {number}")
            if name not in members:
                members.append(name)
        if indices in rows:
            raise HeimdallError(f"listed points {rows.index(indices) + 1} and {number} are the same point", where=where)
        rows.append(indices)
    return Listed(members, rows)


def _sweeps(entries: list, where: str, quantities: dict) -> list:
    """C3: every entry names a declared quantity; an inner list is one entangled group; a table lists
    combinations (V154). No quantity is in two entries."""
    seen: set[str] = set()
    out = []
    for entry in entries:
        if isinstance(entry, dict):
            listed = _listed(entry, where, quantities)
            if twice := sorted(set(listed) & seen):
                raise HeimdallError(f"'{twice[0]}' is swept twice", where=where)
            seen |= set(listed)
            out.append(listed)
            continue
        members = entry if isinstance(entry, list) else [entry]
        for name in members:
            if not isinstance(name, str):
                raise HeimdallError(f"vary's entries are quantity names, got {name!r}", where=where)
            if name not in quantities:
                raise HeimdallError(f"vary names '{name}', which is not a [quantities.<q>] table", where=where,
                               hint=did_you_mean(name, quantities) or f"declare [quantities.{name}]")
            if name in seen:
                raise HeimdallError(f"'{name}' is swept twice", where=where)
            seen.add(name)
        if isinstance(entry, list):
            counts = {name: len(quantities[name].values) for name in members}
            if len(set(counts.values())) > 1:
                raise HeimdallError("entangled quantities need equal value counts", where=where,
                               hint=", ".join(f"{n}: {c}" for n, c in counts.items()))
        out.append(list(members) if isinstance(entry, list) else entry)
    return out


def _resolved_threads(value: int) -> int:
    return value or (os.cpu_count() or 1)             # 0 = every core: resolved here, never passed on as 0


# ── -D ────────────────────────────────────────────────────────────────────────────────────────

def _literal(text: str):
    try:
        return tomllib.loads(f"v = {text}")["v"]
    except tomllib.TOMLDecodeError:
        return text


def apply_sets(raw: dict, sets: list[str]) -> None:
    """`-D cfgs.pdf.threads=4`, `-D errand.events=100`, `-D cfgs.pdf.vary=[]`: override one value (dotted keys,
    the file's own names), before the file is read."""
    for item in sets:
        key, sep, value = item.partition("=")
        if not sep or not key:
            raise HeimdallError(f"-D expects KEY=VALUE, got '{item}'")
        parts = key.strip().split(".")
        table = raw
        for part in parts[:-1]:
            table = table.setdefault(part, {})
            if not isinstance(table, dict):
                raise HeimdallError(f"-D {key}: '{part}' is not a table")
        table[parts[-1]] = _literal(value.strip())
