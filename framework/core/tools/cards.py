"""A tool's card as entries, merged and written as the final config the tool reads (doc:tool-contract).

A card is parsed by its folder's grammar (`[card] line`, `comment`, `drop`, `trailing`,
`drop_inside_braces`) into entries; comments are dropped, after the directives they carry are read.
Sources merge by priority, the last given winning (a base, a later base, the point, the runner), and
the final config is written in the folder's `[card] order`:

- `free`: the settings commute, but for a few. Every setting is sorted by gravity, then by key; then each
  `group` (a particle's commands) in written order. A setting twice in one source is refused.
- `sequential`: a script, whose commands run in order. Each source's lines are kept as written, except
  a source marked `sort`, whose lines (the point's own `set` lines, one per key) are sorted, as above, and go
  where a base has the comment `heimdall: settings` (the marker), else after the bases.

A line's gravity is an integer, lower coming earlier: its quantity's, when that gives one; else what the
folder's `[card.gravity]` says of its key wherever it is written (Pythia's tunes reset other settings when
read, so they rise above them); else 0. A group's lines keep their written order but for it.

It knows no tool: what differs between tools is the `[card]` table it is handed.
"""
from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass, field, replace

from core.primitives.errors import HeimdallError

ORDERS = ("free", "sequential")
#: The comment of a script's base card that says where the point's own lines go, its comment character before it.
MARKER = re.compile(r"^\W*heimdall:\s*settings\s*$", re.IGNORECASE)


@dataclass(frozen=True)
class Entry:
    """A line of a card. `key` is "" for a command that sets nothing (`cd …`, `module … {`)."""
    key: str
    value: str
    origin: str                                  # `ep.cmnd:12`, `[tools.pythia].settings`, `built-in events`, …
    line: str                                    # as the tool reads it
    gravity: int | None = None                   # where it stands among the others, its quantity's own; merge fills it in

    @property
    def normal(self) -> str:
        return normal(self.key)


@dataclass(frozen=True)
class Source:
    """A card's entries from one place. `sort`: its lines commute, so a sequential card sorts them. `at`: how many of
    its entries come before its marker, where the sorted ones go; `marker` is the marker's own place."""
    entries: tuple[Entry, ...]
    sort: bool = False
    at: int | None = None
    marker: str = ""


@dataclass
class Merged:
    """The winners in the order they are read, and what each winner overrode (key → the losers)."""
    entries: list[Entry]
    overrode: dict[str, list[Entry]] = field(default_factory=dict)


def normal(key: str) -> str:
    return "".join(key.split()).lower()


def grammar(rules: dict):
    """A function line → (key, value) or None, from `[card] line` (V59): "{key} = {value}" reads
    `PDF:pSet = 13` and `PDF:pSet=13`, "set {key} {value}" reads `set X:Y 1`. The template that writes a line
    reads it."""
    pieces = [p for p in re.split(r"(\{key\}|\{value\}|\s+)", rules.get("line", "{key} = {value}")) if p]
    pattern = ""
    for i, piece in enumerate(pieces):
        if piece == "{key}":
            pattern += r"(?P<key>[^\s=]+)"
        elif piece == "{value}":
            pattern += r"(?P<value>.*?)"
        elif piece.isspace():                    # optional beside punctuation (`a=1`), needed between words (`set a 1`)
            beside = [q for q in pieces[max(i - 1, 0):i + 2:2] if not q.startswith("{")]
            pattern += r"\s*" if any(not re.search(r"\w", q) for q in beside) else r"\s+"
        else:
            pattern += re.escape(piece)
    regex = re.compile(r"^\s*" + pattern + r"\s*$")

    def parse(line: str):
        match = regex.match(line)
        return (match["key"], match["value"].strip()) if match else None
    return parse


def cleaned(text: str, rules: dict):
    """(line number, line) of a card's commands: no blank lines or comments (V54). `drop` is a full-line
    comment (a regex), `trailing` a comment after a value; `drop_inside_braces = false` keeps
    comment-looking lines inside { … } (Tcl: there they can be list elements)."""
    comment = rules.get("comment", "#")
    drop = re.compile(rules.get("drop", r"^\s*" + re.escape(comment)))
    trailing = re.compile(rules["trailing"]) if rules.get("trailing") else None
    inside = rules.get("drop_inside_braces", True)
    depth = 0
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.rstrip()
        if line.strip() and not ((inside or depth == 0) and drop.match(line)):
            yield number, trailing.sub("", line) if trailing else line
        depth = max(0, depth + line.count("{") - line.count("}"))


def markers(text: str, rules: dict, origin: str) -> list[tuple[int, str]]:
    """A card's markers: each one's line and place. One inside { … } is refused: the point's lines would be read there."""
    drop = re.compile(rules.get("drop", r"^\s*" + re.escape(rules.get("comment", "#"))))
    depth, found = 0, []
    for number, line in enumerate(text.splitlines(), start=1):
        if MARKER.match(line) and drop.match(line):
            if depth:
                raise HeimdallError(f"'{line.strip()}' is inside {{ … }}", where=f"{origin}:{number}",
                                    hint="put it on a line of its own, outside the braces")
            found.append((number, f"{origin}:{number}"))
        depth = max(0, depth + line.count("{") - line.count("}"))
    return found


def _two_markers(places) -> HeimdallError:
    return HeimdallError("two 'heimdall: settings' lines in one tool's cards", where=" and ".join(places),
                         hint="keep one: the point's lines go to one place")


def refuse_line(line: str, rules: dict, where: str) -> None:
    """A line the folder refuses (`[card] refused`, doc:tool-contract): one that would change what the tool makes of the
    others without a word. A base card's are asked as written, its comments not yet gone."""
    for rule in rules.get("refused", ()):
        if re.search(rule["pattern"], line):
            raise HeimdallError(f"'{line.strip()}': {rule['why']}", where=where, hint=rule["hint"])


def directives(text: str, rules: dict, origin: str) -> dict[str, tuple[str, str]]:
    """What a card's comments tell the runner (`[card] directives`, a regex with a name and a value
    group: Whizard's `# heimdall: beam_structure = …`): name → (value, origin). Read before the
    comments go. A name given twice is refused, as a setting is."""
    pattern = rules.get("directives")
    found: dict[str, tuple[str, str]] = {}
    for number, line in enumerate(text.splitlines(), start=1) if pattern else ():
        match = re.match(pattern, line)
        if match is None:
            continue
        name, value = match.group(1), match.group(2).strip()
        if name in found:
            raise HeimdallError(f"the directive '{name}' is given twice", where=f"{found[name][1]} and {origin}:{number}",
                                hint="keep one")
        found[name] = (value, f"{origin}:{number}")
    return found


def parse(text: str, rules: dict, origin: str) -> Source:
    """A base card's entries, comments and blank lines gone; `origin` names the file (`ep.cmnd`)."""
    read = grammar(rules)
    for number, line in enumerate(text.splitlines(), start=1):
        refuse_line(line, rules, f"{origin}:{number}")
    entries = []
    for number, line in cleaned(text, rules):
        parsed = read(line)
        key, value = parsed if parsed else ("", "")
        entries.append(Entry(key, value, f"{origin}:{number}", line.strip()))
    marked = markers(text, rules, origin)
    if len(marked) > 1:
        raise _two_markers([place for _, place in marked])
    if not marked:
        return Source(tuple(entries))
    (number, place), = marked
    if _order(rules) != "sequential":
        raise HeimdallError("a 'heimdall: settings' line says where the point's lines go in a script, and this card's lines "
                            "are sorted", where=place, hint="take it out; gravity in [quantities.<q>] moves a quantity's lines")
    return Source(tuple(entries), at=sum(int(e.origin.rpartition(":")[2]) < number for e in entries), marker=place)


def given(lines: list[str], rules: dict, origin: str) -> Source:
    """Lines the runner writes (the footer, the seeds), each read by the grammar and all from `origin`."""
    read = grammar(rules)
    return Source(tuple(Entry(*(read(line) or ("", "")), origin, line.strip()) for line in lines if line.strip()))


def setting(key: str, value: str, origin: str, rules: dict, gravity: int | None = None) -> Entry:
    """An entry the runner writes (a quantity, a setting, a built-in), in the folder's `[card] line`; one the folder
    refuses is refused. `gravity`: its quantity's own."""
    line = _line(key, value, rules)
    refuse_line(line, rules, origin)
    return Entry(key, value, origin, line, gravity)


def _line(key: str, value: str, rules: dict) -> str:
    return rules.get("line", "{key} = {value}").replace("{key}", key).replace("{value}", value)


def _repeatable(entry: Entry, rules: dict) -> bool:
    """`[card] repeatable`: commands that add up rather than replace (23:onIfMatch), by their last part."""
    return entry.normal.rpartition(":")[2] in {r.lower() for r in rules.get("repeatable", [])}


def _weighed(source: Source, rules: dict) -> Source:
    """A source's entries, each with its gravity: its own, else the folder's of its key (`[card.gravity]`), else 0."""
    known = {normal(key): value for key, value in rules.get("gravity", {}).items()}
    return replace(source, entries=tuple(replace(e, gravity=known.get(e.normal, 0)) if e.gravity is None else e
                                         for e in source.entries))


def stands(entry: Entry, rules: dict) -> tuple[int, str]:
    """Where a point's entry stands in a card that its folder renders: by gravity, then by key."""
    entry, = _weighed(Source((entry,)), rules).entries
    return entry.gravity, entry.normal


def _check_reads(entry: Entry, reads: dict, tag: str) -> None:
    """A setting that reads another file (`[card] reads`: its key → where the tool's own files are) names one of the
    tool's own: the identity holds the name alone, so a change in a file of the user's would rerun nothing."""
    own = reads.get(entry.normal)
    if own is not None and not entry.value.startswith(tuple(own)):
        raise HeimdallError(f"'{entry.line}' reads a file whose changes Heimdall would not see", where=entry.origin,
                            hint=f'card = ["common.cmnd", "mine.cmnd"] in [tools.{tag or "<name>"}] joins your own files in '
                                 f"that order, the later winning; {entry.key} is for the tool's own ({', '.join(own)})")


def _place(entry: Entry) -> tuple:
    """What entries that commute are sorted by."""
    return entry.gravity, entry.normal, entry.value


def _order(rules: dict) -> str:
    order = rules.get("order", "sequential")
    if order not in ORDERS:
        raise HeimdallError(f"[card] order = '{order}' is not one of {', '.join(ORDERS)}", where="tool.toml [card].order")
    return order


def _script(sources: list[Source]) -> list[Entry]:
    """A sequential card's entries: each source's as written, the sorted ones at the marker, else where they are given."""
    marked = [source for source in sources if source.at is not None]
    if len(marked) > 1:
        raise _two_markers([source.marker for source in marked])
    if not marked:
        return [entry for source in sources
                for entry in (sorted(source.entries, key=_place) if source.sort else source.entries)]
    moved = [entry for source in sources if source.sort for entry in sorted(source.entries, key=_place)]
    base, = marked
    out: list[Entry] = []
    for source in sources:
        if source is base:
            out += [*source.entries[:base.at], *moved, *source.entries[base.at:]]
        elif not source.sort:
            out += source.entries
    _check_after(out[out.index(moved[-1]) + 1:] if moved else [], moved)
    return out


def _check_after(after: list[Entry], moved: list[Entry]) -> None:
    """A line below the marker that sets a key the point sets too is read last, so its value would win unsaid. A name
    written from a folder a script went into (`cd /A/B`, then `C:x`) may be the point's `/A/B/C:x`, so it is taken for it."""
    for entry in after:
        for own in moved if entry.key else ():
            if entry.normal == own.normal:
                raise HeimdallError(f"the base card sets {entry.key} after the marker, which {own.origin} sets too",
                                    where=entry.origin, hint="take it out, or put it above the marker: the later value wins")
            if _ends(entry.normal, own.normal) or _ends(own.normal, entry.normal):
                raise HeimdallError(f"the base card sets {entry.key} after the marker, and {own.origin} sets {own.key}: they may "
                                    "be one", where=entry.origin, hint="take it out, or put it above the marker: the later value "
                                    "wins; if they are two, write both from the root (/…)")


def _ends(path: str, name: str) -> bool:
    """Whether `name`, a key not written from the root, is the end of `path`."""
    return not name.startswith("/") and path.endswith("/" + name)


def merge(sources: list[Source], rules: dict, tag: str = "") -> Merged:
    """The sources as one card, the last source given winning (doc:tool-contract). A `free` card holds
    each setting once: one set twice in one source is refused, naming both lines, and across sources
    the later one's value replaces the earlier one's, which is kept in `overrode`. A repeatable command
    is kept every time. A `sequential` card is a script: nothing replaces anything, since a later `set`
    is read later; a source marked `sort` is sorted, and goes where a base's marker is, if one has it. `tag`: the
    tool's table, for what a refusal says."""
    order = _order(rules)
    reads = {normal(key): own for key, own in rules.get("reads", {}).items()}
    for entry in (e for source in sources for e in source.entries) if reads else ():
        _check_reads(entry, reads, tag)
    sources = [_weighed(source, rules) for source in sources]
    if order == "sequential":
        return Merged(_script(sources))
    winners: dict[str, Entry] = {}
    overrode: dict[str, list[Entry]] = {}
    kept: list[Entry] = []
    for source in sources:
        seen: dict[str, Entry] = {}
        for entry in source.entries:
            if not entry.key:
                raise HeimdallError(f"'{entry.line}' is not a setting", where=entry.origin,
                                    hint=f"a {rules.get('line', '{key} = {value}')} line, or a comment")
            if _repeatable(entry, rules):
                kept.append(entry)
                continue
            if entry.normal in seen:
                raise HeimdallError(f"'{entry.key}' is set twice in one card", where=f"{seen[entry.normal].origin} and {entry.origin}",
                                    hint="keep one: the tool reads one value of it")
            seen[entry.normal] = entry
            if entry.normal in winners:
                overrode.setdefault(entry.normal, []).append(winners[entry.normal])
                kept.remove(winners[entry.normal])
            winners[entry.normal] = entry
            kept.append(entry)
    return Merged(kept, overrode)


def _group_of(entry: Entry, rules: dict):
    """`[card] group`, a regex on the key whose first group names a set of commands read in order
    (Pythia's particle data, `23:…`): the name, sorted as a number when it is one, else None."""
    pattern = rules.get("group")
    match = re.match(pattern, entry.normal) if pattern else None
    if match is None:
        return None
    name = match.group(1)
    return (0, int(name), "") if re.fullmatch(r"-?\d+", name) else (1, 0, name)


def final(merged: Merged, rules: dict) -> list[Entry]:
    """The final config's entries in the order the tool reads them, in the folder's `[card] order`. A free
    card's lines are made again from the template, so its layout is the folder's, not the writer's; a
    sequential card's are its lines as merge ordered them."""
    if _order(rules) == "sequential":
        return list(merged.entries)
    free, groups = [], {}
    for entry in merged.entries:
        group = _group_of(entry, rules)
        if group is not None:
            groups.setdefault(group, []).append(entry)
        else:
            free.append(entry)
    free.sort(key=_place)
    return [replace(e, value=(value := canonical(e.value, rules)), line=_line(e.key, value, rules))
            for e in free + [e for name in sorted(groups) for e in sorted(groups[name], key=lambda e: e.gravity)]]


_YES, _NO = {"on", "true", "yes"}, {"off", "false", "no"}


def canonical(value: str, rules: dict) -> str:
    """A free card's value in one spelling, so a value equal to another source's reads equal: a number as Python
    writes it (`6.` and `6.00` are `6.0`, `+15` is `15`), a yes or no as the folder's `[card] bools` words. Any
    other value (a word, a list, a path) as written."""
    if re.fullmatch(r"[-+]?\d+", value):
        return str(int(value))
    if re.fullmatch(r"[-+]?(\d+\.\d*|\.\d+|\d+(\.\d*)?[eE][-+]?\d+)", value):
        return repr(float(value))
    bools = rules.get("bools")
    if bools and value.lower() in _YES | _NO:
        return bools[0] if value.lower() in _YES else bools[1]
    return value


def write(merged: Merged, rules: dict) -> list[str]:
    """The final config's lines: no comments, no blank lines."""
    return [entry.line for entry in final(merged, rules)]


def inert(entry: Entry, rules: dict) -> bool:
    """Whether a setting only shows or counts (`[card] inert`, doc:tool-contract): its key matches one of the folder's
    fnmatch patterns, read as the tool reads a key (case and spaces aside)."""
    return bool(entry.key) and any(fnmatch.fnmatchcase(entry.normal, normal(p)) for p in rules.get("inert", ()))


def identity_lines(merged: Merged, rules: dict) -> list[str]:
    """The final config's lines as an identity hashes them: the inert settings left out (doc:identity)."""
    return [entry.line for entry in final(merged, rules) if not inert(entry, rules)]


def sidecar(merged: Merged, rules: dict | None = None) -> dict[str, dict]:
    """`cards/<tag>.json`: each setting's value, where it comes from, and what it overrode; an inert one marked so. A
    command kept every time it is written (23:onIfMatch) is `<key> #2`, `#3` … after its first."""
    out: dict[str, dict] = {}
    for entry in merged.entries:
        if not entry.key:
            continue
        name, n = entry.key, 1
        while name in out:
            n += 1
            name = f"{entry.key} #{n}"
        row = {"value": entry.value, "from": entry.origin}
        if merged.overrode.get(entry.normal) and n == 1:
            row["overrode"] = [{"value": e.value, "from": e.origin} for e in merged.overrode[entry.normal]]
        if rules and inert(entry, rules):
            row["inert"] = True
        out[name] = row
    return out


def load_tree(text: str, origin: str):
    """A YAML card (Sherpa) as data, a key given twice in one mapping refused (yaml would keep the last)."""
    import yaml                                  # only a tree folder needs it

    class Loader(yaml.SafeLoader):
        pass

    def mapping(loader, node, deep=False):
        seen: dict = {}
        for key_node, _ in node.value:
            key = loader.construct_object(key_node, deep=deep)
            if key in seen:
                raise HeimdallError(f"'{key}' is set twice in one card", where=f"{origin}:{seen[key]} and {origin}:{key_node.start_mark.line + 1}",
                                    hint="keep one: the tool reads one value of it")
            seen[key] = key_node.start_mark.line + 1
        return yaml.SafeLoader.construct_mapping(loader, node, deep)

    Loader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
    try:
        return yaml.load(text, Loader=Loader)
    except yaml.YAMLError as error:
        raise HeimdallError(f"not YAML: {error}", where=origin) from None


def dump_tree(data) -> str:
    """A YAML card's final config: mappings by sorted key, lists in their order (their order is meaning)."""
    import yaml
    return yaml.safe_dump(data, sort_keys=True, default_flow_style=None, width=100)
