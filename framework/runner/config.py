"""The errand file: load it, check it strictly, and hand back a typed model (rank 1).

doc:errand-file. The checks here are the ones that need only the file (rules C1, C2,
C3, C5 and the shape of every key). The ones that need the tool folders, the master TOML or the
point are in `quantities`, `tools` and `execute`.

Every error names the file and the key (`where`) and says what to do (`hint`).
"""

from __future__ import annotations

import copy
import os
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from . import plugins, schema
from .errors import HeimdallError, did_you_mean
from .paths import config_file, configs_root, heimdall_root, in_record, resolve
from .quantities import check_shapes, select
from .sweep import Listed, check_curve_style, set_entries

#: How a point's seeds are chosen (V39, doc:identity), besides an integer; the schema's [errand.seed].choices.
SEED_TYPES = tuple(schema.keys("errand")["seed"]["choices"])


# ── an errand file's tables ────────────────────────────────────────────────────────────────────────

#: A tool table's keys before the errand file took its names (now uses, card, output): never a tool's own option.
V2_TOOL_KEYS = frozenset({"tool", "baseconfig", "output_file"})
#: An errand file's tables (doc:errand-file).
TABLES = schema.sections()


def unknown_table(key: str, where: str) -> HeimdallError:
    """A top-level table no errand file has (V402: a retired one too), with at most a closeness guess."""
    return HeimdallError(f"unknown table [{key}]", where=where, hint=did_you_mean(key, TABLES) or ", ".join(TABLES))


def is_errand_file(raw: dict) -> bool:
    """An errand file of this Heimdall: [file], [cfgs], or an [errand] with a chain."""
    errand = raw.get("errand")
    return "file" in raw or "cfgs" in raw or (isinstance(errand, dict) and "chain" in errand)


def count_name(n) -> str:
    """An event count as a folder name: 10000000 → 10M, 2500 → 2.5k, 500 → 500."""
    n = float(n)
    for size, unit in ((1e9, "G"), (1e6, "M"), (1e3, "k")):
        if n >= size:
            text = f"{n / size:.3g}"
            return text.rstrip("0").rstrip(".") + unit if "." in text else text + unit
    return f"{int(n)}" if n == int(n) else f"{n:g}"


def _check_seed(table: dict, where: str) -> None:
    """seed = "identity", "random", "manual" (a swept quantity's seeds) or an integer from 1: every point's seed."""
    if "seed" not in table:
        return
    seed = table["seed"]
    if isinstance(seed, bool) or not isinstance(seed, (str, int)) or isinstance(seed, str) and seed not in SEED_TYPES:
        raise HeimdallError(f'seed is "identity", "random" or an integer, not {seed!r}', where=f"{where}.seed",
                            hint=did_you_mean(seed, SEED_TYPES) if isinstance(seed, str) else None)
    if isinstance(seed, int) and seed < 1:
        raise HeimdallError(f"seed {seed} is a point's seed: at least 1", where=f"{where}.seed")


def _read_errand(table, where: str) -> dict:
    """[errand], checked: a configuration's keys are [cfgs.<name>]'s, and its events one count."""
    if not isinstance(table, dict):
        raise HeimdallError("[errand] is a table", where=where)
    if "cfgs" in table:
        raise HeimdallError("configurations are [cfgs.<name>] at the top level in a v3 file", where=f"{where}.cfgs")
    _check_seed(table, where)
    schema.check(table, "errand", where)
    if isinstance(table.get("events"), list):
        raise HeimdallError("[errand].events is one count; a configuration's may be a list (one folder per count)",
                            where=f"{where}.events")
    return table


def _read_cfgs(cfgs, where: str) -> tuple[dict[str, dict], dict[str, list[str]]]:
    """[cfgs.<name>], each checked, and a list-valued events made one configuration per count, <name>_<count> in
    the folder <folder>_<count>. Returns the configurations, and each such family's members."""
    if not isinstance(cfgs, dict):
        raise HeimdallError("[cfgs] is a table of configurations: [cfgs.<name>]", where=f"{where}: [cfgs]")
    out: dict[str, dict] = {}
    families: dict[str, list[str]] = {}
    for name, table in cfgs.items():
        at = f"{where}: [cfgs.{name}]"
        if not isinstance(table, dict):
            raise HeimdallError("a configuration is a table", where=at)
        _check_seed(table, at)
        counts = table.get("events")
        for count in counts if isinstance(counts, list) else [counts]:    # a list: each count as one configuration's
            schema.check({**table, "events": count} if isinstance(counts, list) else table, "cfg", at)
        if "fixed" in table and not isinstance(table["fixed"], dict):
            raise HeimdallError("a configuration's fixed is a table: { quantity = tag }", where=f"{at}.fixed")
        counts = table.get("events")
        if not isinstance(counts, list):
            out[name] = table
            continue
        if not counts or len(set(counts)) != len(counts):
            raise HeimdallError("events lists different counts, one folder each", where=f"{at}.events")
        for count in counts:
            key = f"{name}_{count_name(count)}"
            out[key] = {**copy.deepcopy(table), "events": count, "folder": f"{table.get('folder', name)}_{count_name(count)}"}
            families.setdefault(name, []).append(key)
    for key, table in out.items():
        if table.get("extends") in families:
            raise HeimdallError(f"'{table['extends']}' has several event counts: a configuration cannot extend it",
                                where=f"{where}: [cfgs.{key}].extends", hint="extend a configuration of one count")
    return out, families


def _to(to, where: str) -> dict:
    """to = { <target> = "<key>" or true }: the quantity's target and key. An entry is a tool table ("pythia"), an
    analysis option ("rivet/photo_eic") or a seed ("pythia/seed"); its value is the native key, or true for
    none. When any entry names a target (a "/", or true), the entries are the target list; else only keys,
    for the tools that consume the quantity anyway."""
    if not isinstance(to, dict) or not to or not all(isinstance(v, (str, bool)) and v is not False for v in to.values()):
        raise HeimdallError('to is a table: { pythia = "PDF:pSet" }, { "rivet/photo_eic" = "R" }, { "pythia/seed" = true }',
                       where=where)
    keys = {name.split("/")[0]: value for name, value in to.items() if isinstance(value, str)}
    out: dict = {}
    if any("/" in name or value is True for name, value in to.items()):
        out["target"] = list(to)
    if keys:
        out["key"] = keys
    return out


def _beams(table: dict, where: str) -> dict:
    """[quantities.beams] with rows a = { id, energy }, b = { … }: the beams and their energies, one row."""
    rows = []
    for i, row in enumerate(table["points"], start=1):
        a, b = row.get("a"), row.get("b")
        if not (isinstance(a, dict) and isinstance(b, dict) and {"id", "energy"} <= set(a) and {"id", "energy"} <= set(b)):
            raise HeimdallError(f"point {i}: a and b are {{ id = <pdg>, energy = <GeV> }}", where=f"{where}.points")
        rows.append({k: v for k, v in row.items() if k not in ("a", "b")}
                    | {"beams": [a["id"], b["id"]], "energies": [a["energy"], b["energy"]]})
    return {**{k: v for k, v in table.items() if k != "points"}, "points": rows,
            "fields": {"beams": "beams", "energies": "energies"}}


def _read_quantity(name: str, table, where: str) -> tuple[dict[str, dict], dict[str, object], bool]:
    """[quantities.<name>] → the model's quantities it is (one, or one per field: a compound quantity), each as its
    Quantity's fields (values, tags, labels, styles, key, target, silent, …), their fixed points, and whether it is
    compound."""
    if not isinstance(table, dict):
        raise HeimdallError("a quantity is a table", where=where)
    schema.check(table, "quantity", where)
    if "points" in table and "values" in table:
        raise HeimdallError("points or values, not both", where=where, hint="points = [{ tag, value, label, style }]")
    rows = table.get("points")
    if name == "beams" and isinstance(rows, list) and rows and all(isinstance(r, dict) and "a" in r for r in rows):
        table = _beams(table, where)
        rows = table["points"]
    common = {k: v for k, v in table.items() if k not in ("points", "fixed", "to", "fields")}
    if "to" in table:
        common.update(_to(table["to"], f"{where}.to"))
    if rows is None:
        if "fields" in table:
            raise HeimdallError("a quantity with fields has points: one row per point, a value per field", where=where)
        return {name: common}, ({name: table["fixed"]} if "fixed" in table else {}), False
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise HeimdallError("points is a list of rows: [{ tag = \"a\", value = 1, label = \"…\" }]", where=f"{where}.points")
    point = schema.keys("point")
    for i, row in enumerate(rows, start=1):
        if "tag" not in row:
            raise HeimdallError(f"point {i} has no tag", where=f"{where}.points")
        schema.check({k: v for k, v in row.items() if k in point and k != "value"}, "point", f"{where}.points[{i}]")
    tags = [row["tag"] for row in rows]
    labels = [row.get("label", row["tag"]) for row in rows]
    styles = [row.get("style", {}) for row in rows]
    fixed = {}
    fields = table.get("fields")
    if fields is None:
        for i, row in enumerate(rows, start=1):
            unknown = sorted(set(row) - {"tag", "value", "label", "style"})
            if unknown or "value" not in row:
                raise HeimdallError(f"point {i} has {'no value' if 'value' not in row else 'no key ' + ', '.join(unknown)}",
                               where=f"{where}.points", hint="a row has tag, value, label, style; a quantity with fields "
                                                             "has a value per field")
        q = {**common, "values": [row["value"] for row in rows], "tags": tags}
        if any("label" in row for row in rows):
            q["labels"] = labels
        if any("style" in row for row in rows):
            q["styles"] = styles
        if "fixed" in table:
            fixed[name] = table["fixed"]
        return {name: q}, fixed, False
    # a compound quantity: one quantity per field, swept together; the first names the points
    if not isinstance(fields, dict) or not fields:
        raise HeimdallError("fields is a table: { field = \"<vocabulary word>\" or { tool = \"key\" } }", where=f"{where}.fields")
    out: dict[str, dict] = {}
    for n, (field_name, binding) in enumerate(fields.items()):
        missing = [i for i, row in enumerate(rows, start=1) if field_name not in row]
        if missing:
            raise HeimdallError(f"point {missing[0]} has no {field_name}", where=f"{where}.points", hint="a compound point sets every field")
        if isinstance(binding, str):
            qname, q = binding, {}                                          # a vocabulary word: its own name binds it
        elif isinstance(binding, dict):
            qname, q = (name if n == 0 else f"{name}_{field_name}"), {"key": binding}
        else:
            raise HeimdallError(f"field {field_name} is bound by a vocabulary word or {{ tool = \"key\" }}", where=f"{where}.fields")
        q.update({k: v for k, v in common.items() if k in ("description", "exclude")})
        q.update({"values": [row[field_name] for row in rows], "tags": tags})
        if n == 0:
            q["labels"] = labels
            if any("style" in row for row in rows):
                q["styles"] = styles
        else:
            q["silent"] = True
        if qname in out:
            raise HeimdallError(f"two fields bind {qname}", where=f"{where}.fields")
        out[qname] = q
        if "fixed" in table:
            fixed[qname] = table["fixed"]
    return out, fixed, True


def _compounds(tables: list[dict], compound: dict[str, list[str]]) -> None:
    """A compound quantity's name where a configuration (or [errand]) uses it: in vary its fields, swept together;
    in fixed each field; in plot_points and combine its lead field (the one that names the points)."""
    def swept(entries):
        if not isinstance(entries, list):
            return entries
        result = []
        for entry in entries:
            if isinstance(entry, str) and entry in compound:
                result.append(list(compound[entry]))
            elif isinstance(entry, list):
                result.append([m for e in entry for m in (compound.get(e, [e]) if isinstance(e, str) else [e])])
            elif isinstance(entry, dict) and isinstance(entry.get("points"), list):   # listed points (V154): each field
                result.append({**entry, "points": [{f: ref for k, ref in row.items() for f in compound.get(k, [k])}
                                                   if isinstance(row, dict) else row for row in entry["points"]]})
            else:
                result.append(entry)
        return result
    for table in tables:
        if "vary" in table:
            table["vary"] = swept(table["vary"])
        if isinstance(table.get("fixed"), dict):
            table["fixed"] = {f: v for k, v in table["fixed"].items() for f in compound.get(k, [k])}
        for key in ("plot_points", "combine"):
            if isinstance(table.get(key), list):
                table[key] = [compound[n][0] if n in compound else n for n in table[key]]


def seed_parts(seed: str | int) -> tuple[str, int | None]:
    """A configuration's seed as a plan's two words: its seed type, and the seed an integer gives every point."""
    return ("manual", seed) if isinstance(seed, int) else (seed, None)
DEFAULT = schema.DEFAULT
#: A run's tag (V223): a short name that tells its configuration folder apart, never part of an identity.
TAG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,39}")              # it names folders: never . or ..


def check_tag(tag, where: str | None = None) -> str:
    """A tag as given (`--tag`, a configuration's `tag`, `heimdall tag`) or read back: a letter or digit, then
    letters, digits, `.`, `_`, `+` and `-`, 40 at most; anything else refused, naming the rule."""
    if not isinstance(tag, str) or not TAG.fullmatch(tag):
        raise HeimdallError(f"the tag {tag!r} is not a tag: a letter or digit, then letters, digits, '.', '_', '+' "
                            "and '-', at most 40",
                            where=where, hint="e.g. nlo, run2.v1, pdf+scale")
    return tag


@dataclass(slots=True)
class Tool:
    tag: str
    uses: str                                        # [tools.<tag>].uses, else the tag: the tool folder it runs
    card: list[str] = field(default_factory=list)
    input: list[str] = field(default_factory=list)
    output: list[str] = field(default_factory=list)
    timeout: float = 0.0
    stall_after: float = 0.0
    status: str = ""
    executable: str = ""
    arguments: list = field(default_factory=list)
    consumes: list[str] = field(default_factory=list)
    config: dict | None = None
    streamable: bool | None = None
    consumes_events: bool | None = None
    shards: int = 1                                  # K > 1: K processes on a share of the events each (V31)
    settings: dict = field(default_factory=dict)     # native card settings, as written (V59)
    cores: int = 0                                   # cores it keeps busy, for --plan's note (0: estimated, V60)
    filters: str = ""                                # its own filters.toml (configs/<A>/…), V61
    extra: dict = field(default_factory=dict)       # tool-specific keys and export requests


@dataclass(slots=True)
class Quantity:
    name: str
    values: list
    tags: list[str] = field(default_factory=list)
    labels: list[str] = field(default_factory=list)
    styles: list[dict] = field(default_factory=list)   # one per value: its curves' look (V67)
    shape: str | list = ""                             # its values' shape, the vocabulary's grammar (V76)
    key: str | dict | None = None
    target: list[str] = field(default_factory=list)
    format: str = ""
    description: str = ""
    exclude: list[int] = field(default_factory=list)   # 1-based value indices a sweep leaves out (V42)
    silent: bool = False                               # a compound quantity's later field: not in point names (v3)
    derived_from: str | None = None                    # a derived axis's source (doc:plots-sets): plot-time only


@dataclass(slots=True)
class Configuration:
    key: str
    folder: str                                     # [cfgs.<cfg>].folder, else the table key (V45)
    serial: int | None
    description: str
    events: int                                     # [cfgs.<cfg>].events, one count (a list made a family)
    threads: int
    vary: list                                      # [cfgs.<cfg>].vary: entries str | list[str]
    plot_points: list[str]
    chain: list[list[str]]                          # [cfgs.<cfg>].chain: its groups of tool tags
    post: list[list[str]]
    fixed: dict                                     # [cfgs.<cfg>].fixed: quantity → its tag
    prelim: dict
    pre: list[list[str]] = field(default_factory=list)   # tools run once before every point
    generate_cards: list[str] = field(default_factory=list)   # tags (and tag:product) for the context file, beyond the chain
    combine: list[str] = field(default_factory=list)    # swept quantities whose points are merged into one (V35)
    parallelism: int = 1                                # points run at once (V36); never in an identity
    parallelism_auto: bool = False                      # "auto" (V75): set from the plans, cores ÷ a point's
    swept: bool = True                                  # run by [errand].sweep_runs (V38)
    title: str = ""                                     # the `run NN - <title> -` header of a sweep
    run_folder: str = ""                                # <A>/<run_folder>/…: [cfgs.<cfg>].name, else [errand].name (V46)
    seed: str | int = "identity"                        # [cfgs.<cfg>].seed (V39): "identity", "random", "manual" (a
                                                        # swept quantity's seeds), or every point's seed
    origins: dict = field(default_factory=dict)         # key → where its value came from (--show-config, V56)
    cluster: dict = field(default_factory=dict)         # [cluster], this configuration's over the run's (V114); never in an identity
    serial_auto: bool = False                           # v3 without a serial: the runner numbers its folder (doc:errand-file)
    stages: frozenset = frozenset({"pre", "points", "combine", "post", "plot", "stats"})   # [errand].stages: the stages a run walks
    draw: list | None = None                            # [errand].draw (V167): the sets its Run draws, else every set
    library: object = False                             # [errand].library: pool the generation points (false, true, "only")
    serial_note: str = ""                               # why the runner chose the number it did (--plan)
    serial_mode: str = "append_last"                    # SERIAL_MODES: how the runner numbers a new Run (serial = { auto_mode })
    serial_lines: list = field(default_factory=list)    # what choosing the Run says, at --plan and the run's start
    serial_offer: object = None                         # a Run of this baseline with other points (serials.Offer)
    serial_answer: str = ""                             # its answer: o (overwrite), n (a new serial), "" none asked
    serial_removal: list = field(default_factory=list)  # the points an o removes from that Run, at acceptance
    inference: dict | None = None                       # v3: what infers a resolved chain's interfaces per point (V153)
    own: dict = field(default_factory=dict)             # V179: its own vars and data (OWN_TABLES), over the file's
    tag: str = ""                                       # its folder's tag when a run gives none and it has none (V223)


@dataclass(slots=True)
class Errand:
    path: Path
    assignment: str
    name: str | None                                    # [errand].name, else the one its configurations share; None: several
    serial: int | None
    configuration: str | None                          # [errand].configuration: the one run; None only under sweep_runs
    configurations: dict[str, Configuration]
    prelim: dict
    fixed: dict                                         # the file's fixed values: [quantities.<q>].fixed, quantity → tag
    tools: dict[str, Tool]
    quantities: dict[str, Quantity]
    plot: dict
    master_toml: str | None
    raw: dict
    sweep_runs: bool = False                            # `heimdall run` executes every swept configuration (V38)
    sweep_list: list = field(default_factory=list)      # sweep_runs = ["a", "b"]: these, in this order (V79)
    sets: list = field(default_factory=list)            # the -D overrides it was loaded with (V77: provenance)
    included: dict = field(default_factory=dict)        # "<section>.<name>" → the [file].import file it came from
    presets: list = field(default_factory=lambda: list(DEFAULT_PRESETS))   # [file].presets, resolved ([]: false)
    imported: list = field(default_factory=list)        # the files it imports, every level (a record's snapshot copies them)
    meta: dict = field(default_factory=dict)            # [file.meta]: descriptive; versions warned about (V97)
    families: dict = field(default_factory=dict)        # v3: a configuration with several event counts → its configurations
    stats: dict = field(default_factory=dict)           # [stats] (V168): what the statistics measure, over the pages
    ranking: dict = field(default_factory=dict)         # [ranking]: how the statistics become each point's loss
    applied: dict = field(default_factory=dict)         # V179: the configuration's own vars and data it was read with
    report: dict = field(default_factory=dict)          # V209: [report], its template laid under it (a report's recipe)
    templates: list = field(default_factory=list)       # V209: the report templates it read (a record's snapshot copies them)

    @property
    def folder(self) -> Path:
        """Its file's folder: where the bare names it gives (cards, filters, imports, its master, a root_style)
        are."""
        return Path(self.path).parent

    def pick(self, name: str | None) -> Configuration:
        wanted = name or self.configuration
        if wanted in self.families:
            raise HeimdallError(f"'{wanted}' is several configurations, one per event count: {', '.join(self.families[wanted])}",
                           where=f"{self.path}", hint=f"heimdall run runs them in turn; name one, e.g. {self.families[wanted][0]}")
        if wanted is None:
            raise HeimdallError("[errand] runs every configuration (sweep_runs) and names none", where=f"{self.path}: [errand]",
                           hint=f"name one: configurations {', '.join(self.configurations)}")
        if wanted not in self.configurations:
            raise HeimdallError(f"no configuration '{wanted}'", where=f"{self.path}: [errand]",
                           hint=did_you_mean(wanted, self.configurations)
                           or f"configurations: {', '.join(self.configurations) or '(none)'}")
        return self.configurations[wanted]

    def runs(self, name: str | None) -> list[str]:
        """The configurations `heimdall run` executes, in order (V38): the one named on the command line,
        even under sweep_runs; else, under [errand].sweep_runs, every configuration not `swept = false`, in the
        order of the file; else [errand].configuration."""
        if name in self.families:                       # v3: one configuration per event count
            return list(self.families[name])
        if name:
            return [self.pick(name).key]
        if self.sweep_list:
            return [k for key in self.sweep_list for k in (self.families.get(key) or [self.pick(key).key])]
        if self.sweep_runs:
            return [key for key, c in self.configurations.items() if c.swept]
        if self.configuration in self.families:
            return list(self.families[self.configuration])
        return [self.pick(None).key]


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


def _generate_cards(entries, where: str, tools: dict) -> list[str]:
    """generate_cards: tool tables (and "<tag>:<product>") the context file gets beyond the chain (doc:connections);
    whether a product exists is the tool folder's, checked when the point is planned."""
    if not isinstance(entries, list) or not all(isinstance(e, str) for e in entries):
        raise HeimdallError("generate_cards is a list of tool tables: [\"pythia\", \"rivet\", \"herwig:run\"]", where=where)
    for entry in entries:
        tag = entry.partition(":")[0]
        if tag not in tools:
            raise HeimdallError(f"generate_cards names '{tag}', which is not a [tools.<tag>] table", where=where,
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
                raise HeimdallError(f"a tool entry must be a tool tag, got {member!r}", where=where)
            if member.startswith("@"):
                continue                               # a tool chosen by a quantity (V19): resolved per point
            if member not in tools:
                raise HeimdallError(f"'{member}' is not a [tools.<tag>] table", where=where,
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
        raise HeimdallError(f"@{name} took {value!r}: a selector's value is a tool tag or a list of them (a piece of chain)",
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
                                   hint='a piece of chain is tags and groups of tags: ["A", ["B", "C"]]')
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
                raise HeimdallError(f"'{tag}' is not a [tools.<tag>] table", where=where,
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


# ── loading ────────────────────────────────────────────────────────────────────────────────────

def _read(path: Path) -> dict:
    """An errand file's tables, as written."""
    return _form(_toml(path), path)


def _form(raw: dict, path: Path) -> dict:
    """An errand file's tables, as written: a file with an [errand] that is not an errand file of this Heimdall is
    refused; one with no [errand] (a file another imports, a preset) is read as it is. A table no errand file has is
    refused where it is written, in this file or the one it imports."""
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


#: A name of one of Heimdall's presets: heimdall:<name>, framework/presets/<name>.toml.
PRESET = "heimdall:"


#: Where a record's snapshot keeps the copies of Heimdall's presets its run read (config/.presets/<name>.toml).
SNAPSHOT_PRESETS = ".presets"


def presets_root() -> Path:
    return heimdall_root() / "framework" / "presets"


def preset_path(name: str, where: str) -> Path:
    """heimdall:<name>: framework/presets/<name>.toml, refused naming those there when it is not one; while configs/ is a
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
#: The presets a file that names none is read with.
DEFAULT_PRESETS = [PRESET + "default"]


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
    `folder`; configs/<A>/ without one), `<A>/<E>` another assignment's, `./…` from the repository root, `/…`
    absolute, `heimdall:<name>` a preset of Heimdall's (framework/presets/<name>.toml); `.toml` optional."""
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
    filters, its master: beside it) and assignment (V94), so its tools find their cards wherever it is imported. The keys are those the schema marks `path`; a value
    that is ./…, /… or path:<command> is left as it is. Paths are resolved alike either way, so no
    identity moves."""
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
    for section, table in (("plot", "plot"), ("file", "file")):
        if isinstance(raw.get(section), dict):
            out[section] = {k: fixed(v, marked(table)[k]) if k in marked(table) else v for k, v in raw[section].items()}
    return out


def _imports(raw: dict, path: Path, assignment: str, chain: tuple[Path, ...]) -> tuple[dict, dict, list]:
    """[file].import = ["common", "Other/run"]: the run starts from those files' tables, in order, and its
    own win (V56, V93); the file being run's presets ([file].presets, the default preset when it names none)
    come before its imports, an imported file's own are not read. Each imported file is read the same way first, so imports nest (V94), depth-first;
    a circle is refused. Returns the merged tables, which file gave each quantity, tool and configuration
    ("b.toml" or, through b, "b.toml ← c.toml") and which preset gave each key of [stats], [ranking], [report]
    and [plot] the file has not ("heimdall:default"), and every imported file's (assignment, name)."""
    own = _as_list(raw.get("file", {}).get("import"))
    presets = presets_of(raw, path) if len(chain) == 1 else []      # the file being run's alone: one layer
    names = presets + own
    if not names:
        if raw.get("file", {}).get("drop"):
            raise HeimdallError("drop removes what an import brought in, and this file imports nothing", where=f"{path}: [file].drop")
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
        part, inner, deeper = _imports(part, source, theirs, (*chain, source.resolve()))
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
    return _over(merged, raw), origins, located


def _run_entries(raw: dict) -> list[str]:
    """The tables an import gives whole: cfgs.<cfg>."""
    return [f"{CFGS}.{k}" for k in raw.get(CFGS, {})]


def _with_imports(raw: dict, path: Path) -> tuple[dict, dict, list]:
    """The file being run, its imports laid under it (V94). Its location is its own: it sets [errand].name
    and assignment itself (that no folder of it is an imported run's is load's to check, V100)."""
    own = raw.get("errand", {})
    if not _as_list(raw.get("file", {}).get("import")):
        if not presets_of(raw, path):
            if raw.get("file", {}).get("drop"):
                raise HeimdallError("drop removes what an import brought in, and this file imports nothing", where=f"{path}: [file].drop")
            return raw, {}, []
        merged, origins, _ = _imports(raw, path, own.get("assignment", ""), (path.resolve(),))
        return merged, origins, []
    if "assignment" not in own:
        raise HeimdallError("a file that imports sets its own [errand].assignment: its location is never imported",
                       where=f"{path}: [errand]")
    merged, origins, located = _imports(raw, path, own["assignment"], (path.resolve(),))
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
    """Each configuration's folder, <A>/<E>/<NN_><label> (as tools.run_dir makes it; NN_ literally
    when the runner numbers it), with its key."""
    out = []
    for key, c in errand.configurations.items():
        folder = f"{c.serial:02d}_{c.folder}" if c.serial is not None else f"NN_{c.folder}" if c.serial_auto else c.folder
        out.append((f"{errand.assignment}/{c.run_folder or errand.name}/{folder}", key))
    return out


def _folders(errand) -> dict[str, str]:
    return dict(_folder_list(errand))


def _clash(one: str, other: str) -> bool:
    """Two folders are one: the same, or a folder the runner numbers (NN_<label>) and any numbered one
    of its label."""
    if one == other:
        return True
    a, b = one.rsplit("/", 1), other.rsplit("/", 1)
    if a[0] != b[0] or not (a[1].startswith("NN_") or b[1].startswith("NN_")):
        return False
    label = lambda name: name.split("_", 1)[1] if "_" in name and (name[:2] == "NN" or name.split("_", 1)[0].isdigit()) else None
    return label(a[1]) is not None and label(a[1]) == label(b[1])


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
                shown = folder if folder == other else f"{folder.rsplit('/', 1)[0]}/NN_{folder.rsplit('/', 1)[1].split('_', 1)[1]}"
                raise HeimdallError(f"configurations '{key}' and '{other_key}' would both write {shown}", where=f"{errand.path}",
                               hint="give one of them another folder (or name); a folder the runner numbers is one configuration's")


def _shared_folders(errand, imported: list[Path]) -> None:
    """V100: an imported run may share this file's [errand].name (its results beside the other's), but no
    configuration of the two may have the same folder, or their points would overwrite each other's."""
    mine = _folders(errand)
    for source in imported:
        try:
            theirs = _folders(_load(str(source), sets=(), text=None, configuration=None, used=False))
        except HeimdallError:                                     # a file that cannot run on its own writes nothing
            continue
        for folder in sorted(f for f in mine if any(_clash(f, t) for t in theirs)):
            other = next(theirs[t] for t in theirs if _clash(folder, t))
            raise HeimdallError(f"[cfgs.{mine[folder]}] and {source.name}'s [cfgs.{other}] would both write "
                           f"{folder}", where=f"{errand.path}: [errand]",
                           hint="give one of them another serial, folder or name: a folder belongs to one configuration")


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


def for_configuration(errand: Errand, name: str | None) -> tuple[Errand, Configuration]:
    """The file read for one configuration (V179): `errand` itself when that configuration sets nothing of its
    own (OWN_TABLES) or `errand` was read with what it sets, else the file read again with it."""
    configuration = errand.pick(name)
    if configuration.own == errand.applied:
        return errand, configuration
    again = load(str(errand.path), sets=list(errand.sets), configuration=configuration.key)
    return again, again.pick(configuration.key)


def check_read_for(errand: Errand, configuration: Configuration) -> None:
    """A configuration planned or drawn from a file read for another (V179): refused, never quietly with the
    other's cards or data."""
    if configuration.own != errand.applied:
        raise HeimdallError(f"configuration '{configuration.key}' sets its own {' and '.join(configuration.own) or 'nothing'}, "
                       "and this file was read for another", where=str(errand.path),
                       hint="(Heimdall's) read it with config.for_configuration(run, name)")


def load(name: str, *, sets: list[str] = (), text: str | None = None, configuration: str | None = None) -> Errand:
    """An errand file, checked. `text` is read in place of the file's. Read for `configuration` (else the
    default one), with its own vars and data (V179)."""
    return _load(name, sets=sets, text=text, configuration=configuration)


def _load(name: str, *, sets, text: str | None, configuration: str | None, used: bool = True) -> Errand:
    """load's body; `used=False` leaves out the check that every quantity is used (a file read for its folders alone)."""
    path = config_file(name)
    if text is None:
        given = _toml(path)
    else:
        try:
            given = _loaded(text, path)
        except tomllib.TOMLDecodeError as error:
            raise HeimdallError(f"not valid TOML: {error}", where=str(path)) from None
    apply_sets(given, list(sets))                 # -D in the file's own names: errand.events, cfgs.pdf.vary
    raw, included, imported = _with_imports(_form(given, path), path)
    key = configuration or (raw.get("errand", {}).get("configuration") if isinstance(raw.get("errand"), dict) else None)
    raw = with_vars(_with_own(raw, _own_of(raw, key)), path)
    errand = parse(raw, path)
    errand.applied = errand.configurations[key].own if key in errand.configurations else {}
    _own_folders(errand)
    _shared_folders(errand, imported)
    errand.included = included
    errand.presets = presets_of(_form(given, path), path)
    errand.imported = _imported_files(_form(given, path), path, errand.assignment)
    table = dict(raw.get("report", {}))
    preset = included.get("report.section", "").startswith(PRESET) and table.pop("section", None)
    report, errand.templates = report_of(table, path, errand.assignment, f"{path}: [report]")
    if preset and not report.get("section"):                # a preset's sections: when neither the file nor its template names any
        report["section"] = preset
    elif preset:
        del included["report.section"]
    errand.report = {k: v for k, v in report.items() if k not in NOT_IN_A_RUN}   # a template's from and output: a recipe's
    errand.sets = list(sets)
    if used:
        _check_used(errand)
    return errand


def heimdall_table(name: str, *, sets: list[str] = ()) -> dict:
    """[heimdall] (V188): the flags an errand file gives the commands that read it, its imports' under its own,
    -D applied as load applies it. {} when it has none."""
    path = config_file(name)
    given = _toml(path)
    apply_sets(given, list(sets))
    raw, _, _ = _with_imports(_form(given, path), path)
    table = raw.get("heimdall", {})
    if not isinstance(table, dict):
        raise HeimdallError("[heimdall] is a table: a command's option = its value", where=f"{path}: [heimdall]",
                       hint='[heimdall.run] journal = true, keep = ["work"]')
    return table


def plot_of(name: str) -> dict:
    """`heimdall plot … --with FILE` (V158), FILE a plot file: its [plot], checked as a run's is, for one drawing in place of the
    run's own. The file is named as a config is (configs/<A>/<E>, ./…, /…); it needs nothing but [file] and [plot]."""
    path = config_file(name)
    raw = _form(_toml(path), path)
    if "plot" not in raw:
        raise HeimdallError("a plot file holds a [plot] table", where=str(path), hint="[plot] and its figures, as an errand file's")
    plot = raw["plot"]
    if "legend" in plot:
        raise HeimdallError("[plot].legend is now part of the style", where=f"{path}: [plot].legend")
    check_plot(plot, f"{path}: [plot]")
    return plot


def _check_used(errand: Errand) -> None:
    """A quantity of this file's own (not an import's) that no configuration varies, fixes or chooses a tool
    by would change nothing: refused, with the fix."""
    used: set[str] = set()
    for configuration in errand.configurations.values():
        used |= {n for entry in configuration.vary for n in (entry if isinstance(entry, list) else [entry])}
        used |= set(configuration.fixed)
        used |= {m[1:] for groups in (configuration.chain, configuration.pre, configuration.post)
                 for group in groups for m in group if m.startswith("@")}
    for name in errand.quantities:
        if name in used or f"quantities.{name}" in errand.included:
            continue
        raise HeimdallError(f"quantity '{name}' is declared but neither varied nor fixed: it would change nothing",
                       where=f"{errand.path}: [quantities.{name}]",
                       hint="give it fixed = \"<tag>\", vary it in a configuration (vary = [...]), or remove it")


def parse(raw: dict, path: Path) -> Errand:
    """An errand file's tables (its imports, vars and -D applied) read into the model: each table by its reader,
    checked by the schema's view of it as written, and nothing kept of the file's form but `raw` itself."""
    where = str(path)
    for key in raw:
        if key not in TABLES:
            raise unknown_table(key, where)

    file_config = raw.get("file", {})
    schema.check(file_config, "file", f"{where}: [file]")
    check_meta(file_config.get("meta", {}), f"{where}: [file.meta]")

    if not isinstance(raw.get("errand"), dict):
        raise HeimdallError("missing [errand]", where=where, hint="every errand file has [errand] name, assignment, configuration")
    errand = copy.deepcopy(_read_errand(raw["errand"], f"{where}: [errand]"))
    cfgs, families = _read_cfgs(raw.get(CFGS, {}), where)
    cfgs = copy.deepcopy(cfgs)
    sweep_on = errand.get("sweep_runs") is True or (isinstance(errand.get("sweep_runs"), list) and bool(errand["sweep_runs"]))
    for required in ("assignment",) + (() if sweep_on else ("configuration",)):
        if required not in errand:
            raise HeimdallError(f"[errand] needs '{required}'", where=f"{where}: [errand]")
    assignment = errand["assignment"]
    # A config under configs/<X>/ belongs to assignment X; one given as ./path elsewhere (tests) need not.
    if path.parent.parent == configs_root() and path.parent.name != assignment:
        raise HeimdallError(f"[errand].assignment is '{assignment}' but the file is in configs/{path.parent.name}/",
                       where=f"{where}: [errand].assignment", hint="they must match")

    prelim = {"commands": errand.pop("commands")} if "commands" in errand else {}   # the points' [prelim] (doc:connections)

    read: dict[str, dict] = {}
    fixed: dict = {}
    compound: dict[str, list[str]] = {}                 # a compound quantity → its fields' quantities, lead first
    for name, table in raw.get("quantities", {}).items():
        made, given, compounded = _read_quantity(name, table, f"{where}: [quantities.{name}]")
        if compounded:
            compound[name] = list(made)
        for qname, q in made.items():
            if qname in read:
                raise HeimdallError(f"two quantities make '{qname}' (a field binds a word another quantity is)",
                               where=f"{where}: [quantities.{name}]")
            read[qname] = q
        fixed.update(given)
    if compound:
        _compounds([errand, *cfgs.values()], compound)

    quantities: dict[str, Quantity] = {}
    for name, table in read.items():
        at = f"{where}: [quantities.{name}]"
        table = dict(table)
        silent = table.pop("silent", False)
        if "values" not in table or not table["values"]:
            raise HeimdallError("a quantity needs values", where=at)
        values = table["values"]
        for listed in ("tags", "labels", "styles"):
            if listed in table and len(table[listed]) != len(values):
                raise HeimdallError(f"'{listed}' must have one entry per value ({len(values)})", where=f"{at}.{listed}")
        for i, look in enumerate(table.get("styles", []), start=1):
            check_curve_style(look, f"{at}.styles[{i}]")
        exclude = table.get("exclude", [])
        for index in exclude:
            if isinstance(index, bool) or not isinstance(index, int) or not 1 <= index <= len(values):
                raise HeimdallError(f"exclude names {index!r}, which is not a value's place", where=f"{at}.exclude",
                               hint=f"1-based: 1 to {len(values)}, as fixed = \"#2\" and --points 2 count")
        if len(set(exclude)) == len(values):
            raise HeimdallError("exclude leaves no value to sweep", where=f"{at}.exclude")
        quantity = Quantity(name=name, values=values, tags=[str(t) for t in table.get("tags", [])],
                                    labels=[str(l) for l in table.get("labels", [])], key=table.get("key"),
                                    styles=[{k: v for k, v in s.items() if v != DEFAULT} for s in table.get("styles", [])],
                                    shape=table.get("shape", ""),
                                    target=_as_list(table.get("target")), format=table.get("format", ""),
                                    description=table.get("description", ""), exclude=sorted(set(exclude)),
                                    silent=silent)
        check_shapes(quantity, at)                                          # V58: the vocabulary's shape
        no_tlatex(quantity.labels, f"{at}.labels")
        quantities[name] = quantity

    tools: dict[str, Tool] = {}
    for tag, table in raw.get("tools", {}).items():
        at = f"{where}: [tools.{tag}]"
        if not isinstance(table, dict):
            raise HeimdallError("a tool is a table", where=at)
        for key in table:                                # a key the table had in v2, not a tool's own option
            if key in V2_TOOL_KEYS:
                raise HeimdallError(f"unknown key '{key}'", where=at, hint=did_you_mean(key, schema.keys("tool"))
                                    or f"known keys: {', '.join(schema.keys('tool'))}")
        extras = schema.check(table, "tool", at, extra=True)
        tools[tag] = Tool(tag=tag, uses=table.get("uses", tag), card=_as_list(table.get("card")),
                          input=_as_list(table.get("input")), output=_as_list(table.get("output")),
                          timeout=float(table.get("timeout", 0)), stall_after=float(table.get("stall_after", 0)),
                          status=table.get("status", ""), executable=table.get("executable", ""),
                          arguments=list(table.get("arguments", [])), consumes=list(table.get("consumes", [])),
                          config=table.get("config"), streamable=table.get("streamable"),
                          consumes_events=table.get("consumes_events"), shards=int(table.get("shards", 1)),
                          settings=dict(table.get("settings", {})), cores=int(table.get("cores", 0)),
                          filters=table.get("filters", ""),
                          extra=extras)
    keep = {tag: table["keep"] for tag, table in raw.get("tools", {}).items() if "keep" in table}

    outputs = {name for tool in tools.values() for name in tool.output}
    for tag, tool in tools.items():                    # an input that names its producer reads its output (v3)
        resolved = []
        for name in tool.input:
            if name in tools and name not in outputs:
                made = tools[name].output
                if len(made) != 1:
                    raise HeimdallError(f"input names '{name}', which writes {len(made)} outputs: name the one it reads",
                                   where=f"{where}: [tools.{tag}].input", hint=", ".join(made) or f"{name} writes none")
                resolved.append(made[0])
            else:
                resolved.append(name)
        tool.input = resolved

    static = fixed                                      # each quantity's own fixed point

    cluster = raw.get("cluster", {})
    check_cluster(cluster, f"{where}: [cluster]")

    configurations: dict[str, Configuration] = {}
    for key, chain in _layers(cfgs, where).items():
        table = chain[0][1]
        at = f"{where}: [{CFGS}.{key}]"
        origins: dict[str, str] = {}

        def inherited(name: str, fallback=None):
            """The most specific layer's value (V56): own, extended, then [errand] (V99); a
            "default" in a layer is the next one's (V55); else the schema's default."""
            layers = chain
            if name in schema.keys("errand"):
                layers = [*layers, ("[errand]", errand)]
            for origin, layer in layers:
                if name in layer and layer[name] != DEFAULT:
                    origins[name] = origin
                    return layer[name]
            origins[name] = "default"
            value = schema.default("cfg", name, schema.default("errand", name))
            return fallback if value is None else value

        def merged(name: str, base: dict) -> dict:
            """A table merged through the layers, parent first (fixed, cluster)."""
            out = dict(base)
            for origin, layer in reversed(chain):
                if isinstance(layer.get(name), dict):
                    out = _deep(out, layer[name])
                    origins[name] = origin
            return out

        tools_entries = inherited("chain")
        if tools_entries is None:
            raise HeimdallError("a configuration needs chain = [...]", where=at,
                           hint="here, in the configuration it extends, or in [errand]")
        vary = _sweeps(inherited("vary", []), f"{at}.vary", quantities)
        swept = {n for entry in vary for n in (entry if isinstance(entry, list) else [entry])}
        plot_points = inherited("plot_points", [])
        for name in plot_points:
            if name not in swept:
                raise HeimdallError(f"plot_points names '{name}', which is not swept here", where=f"{at}.plot_points",
                               hint="pages are cells of the grid of swept quantities (docs/stable/guide/sweeps.md)")
            for entry in (e for e in vary if isinstance(e, Listed) and name in e):     # V154
                if missing := [n for n, row in enumerate(entry.rows, start=1) if name not in row]:
                    raise HeimdallError(f"plot_points names '{name}', which listed point {missing[0]} leaves out",
                                   where=f"{at}.plot_points", hint=f"set {name} in every listed point, or page by another")
        combine = inherited("combine", [])
        axes = {entry for entry in vary if isinstance(entry, str)}
        for name in combine:                                                # C14
            if name not in axes:
                raise HeimdallError(f"combine names '{name}', which is not swept here as an axis of its own",
                               where=f"{at}.combine",
                               hint="the points that differ only in a combined quantity are merged into one (docs/stable/guide/scale.md)")
            if name in plot_points:
                raise HeimdallError(f"'{name}' is both combined and a page axis (plot_points)", where=f"{at}.combine",
                               hint="a combined quantity's points become one curve: it cannot also make pages")
        local_static = merged("fixed", {})
        for name in local_static:
            if name not in quantities:
                raise HeimdallError(f"fixed sets '{name}', which is not a [quantities.<q>] table", where=f"{at}.fixed",
                               hint=did_you_mean(name, quantities))
        for _, layer in chain:
            if "cluster" in layer:
                check_cluster(layer["cluster"], f"{at}.cluster")
        events = inherited("events")
        if events is None:
            raise HeimdallError("no events: set it here or in [errand]", where=at)
        static_values = {k: v for k, v in _deep(static, local_static).items() if v != DEFAULT}   # top-level "default": unset
        if tag := inherited("tag", ""):                                  # "": none, over [errand]'s
            check_tag(tag, f"{where}: {origins['tag']}.tag")
        serial, serial_mode = _serial(inherited("serial"), f"{where}: {origins.get('serial', '[errand]')}.serial")
        configurations[key] = Configuration(
            key=key, folder=table.get("folder") or key, serial=serial, serial_mode=serial_mode,        # V45
            serial_auto=serial is None,
            run_folder=inherited("name") or errand.get("name", ""),                                  # V46
            swept=table.get("swept", True), title=table.get("title", key),
            seed=inherited("seed"),
            description=inherited("description", ""), events=int(events),
            threads=_resolved_threads(int(inherited("threads"))), parallelism=1 if inherited("parallelism") == "auto" else int(inherited("parallelism")),
            parallelism_auto=inherited("parallelism") == "auto",
            vary=vary, plot_points=list(plot_points), combine=list(combine),
            chain=(groups := _groups(tools_entries, f"{at}.chain", tools)),
            post=_groups(inherited("post", []), f"{at}.post", tools),
            pre=_groups(inherited("pre", []), f"{at}.pre", tools),
            generate_cards=_generate_cards(inherited("generate_cards", []), f"{at}.generate_cards", tools),
            fixed=static_values,
            prelim=_inferred(groups, tools, keep, prelim, quantities),           # from the chain
            origins=origins, cluster=merged("cluster", cluster), stages=frozenset(inherited("stages")),
            draw=inherited("draw"), library=inherited("library", False),
            inference={"keep": keep, "base": prelim}, own=_own_of(raw, key), tag=tag)
        check_selectors(configurations[key], quantities, tools, f"{at}.chain")

    a_cfg = "[cfgs.<name>]"
    if isinstance(errand.get("sweep_runs"), list):         # V79: the members, in order
        listed = errand["sweep_runs"]
        for name in listed:
            if name not in configurations:
                raise HeimdallError(f"[errand].sweep_runs names '{name}', which is not a {a_cfg} table",
                               where=f"{where}: [errand].sweep_runs", hint=did_you_mean(name, configurations) or
                               f"configurations: {', '.join(configurations)}")
        if len(set(listed)) != len(listed):
            raise HeimdallError("[errand].sweep_runs names a configuration twice", where=f"{where}: [errand].sweep_runs")
    if sweep_on and not any(c.swept for c in configurations.values()):
        raise HeimdallError("[errand].sweep_runs is on but every configuration has swept = false", where=f"{where}: [errand].sweep_runs",
                       hint="leave one in, or turn the sweep off")
    if "configuration" in errand and errand["configuration"] not in configurations:
        raise HeimdallError(f"[errand].configuration is '{errand['configuration']}', which is not a {a_cfg} table",
                       where=f"{where}: [errand].configuration",
                       hint=did_you_mean(errand["configuration"], configurations)
                       or f"configurations: {', '.join(configurations) or '(none)'}")

    plot, stats, ranking = ({k: v for k, v in raw.get(t, {}).items() if v != DEFAULT} for t in ("plot", "stats", "ranking"))
    if "legend" in plot:
        raise HeimdallError("[plot].legend is now part of the style", where=f"{where}: [plot].legend",
                       hint=f'[plot.style] legend.position = "{plot["legend"]}" (or in the root_style file)')
    check_plot(plot, f"{where}: [plot]")
    check_stats(stats, f"{where}: [stats]")
    check_ranking(ranking, f"{where}: [ranking]")
    if "report" in raw:                                    # V209: what its folders' reports show
        check_report(raw["report"], f"{where}: [report]", run_toml=True)

    unnamed = [key for key, c in configurations.items() if not c.run_folder]
    if unnamed:
        cfg = "cfgs."
        listed = ", ".join(cfg + key for key in unnamed)
        raise HeimdallError(f"{listed} {'has' if len(unnamed) == 1 else 'have'} no errand folder: set [errand] name, or "
                            + " or ".join(f"{cfg}{key}.name" for key in unnamed[:2]) + (", …" if len(unnamed) > 2 else ""),
                            where=f"{where}: [errand]")
    folders = sorted({c.run_folder for c in configurations.values()})
    name = errand.get("name") or (folders[0] if len(folders) == 1 else None)
    return Errand(path=path, assignment=assignment, name=name,
                  serial=errand["serial"] if isinstance(errand.get("serial"), int) else None,
                  configuration=errand.get("configuration"), configurations=configurations,
                  prelim=prelim, fixed=static, tools=tools, quantities=quantities, plot=plot,
                  master_toml=file_config.get("master"), meta=dict(file_config.get("meta", {})), raw=raw, sweep_runs=sweep_on,
                  sweep_list=list(errand["sweep_runs"]) if isinstance(errand.get("sweep_runs"), list) else [],
                  families=families, stats=dict(stats), ranking=dict(ranking))


TEXT_KEYS = ("labels", "legend_header", "x_label", "y_label", "legend")


def check_meta(meta: dict, where: str) -> None:
    """[config.meta] (V97): free keys for people; `versions` names packages of env/stack.toml, each
    with the version (a string) the file was run with. A misspelt package is refused, or its warning
    would never come; a version that differs is only a warning (tools.meta_notes), never a refusal."""
    versions = meta.get("versions", {})
    if not isinstance(versions, dict):
        raise HeimdallError("[config.meta].versions is a table: package = \"version\"", where=f"{where}.versions",
                       hint='versions = { pythia8 = "8.317", rivet = "4.1.3" }')
    known = list(plugins.load(heimdall_root() / "env" / "stack.py", "stack").entries())
    for name, version in versions.items():
        if name not in known:
            raise HeimdallError(f"'{name}' is not a package of env/stack.toml", where=f"{where}.versions",
                           hint=did_you_mean(name, known) or f"packages: {', '.join(known)}")
        if not isinstance(version, str):
            raise HeimdallError(f"{name}'s version is a string (\"8.317\"), so its digits stay as written", where=f"{where}.versions.{name}")


def no_tlatex(value, where: str) -> None:
    """V79 (B5): a label is LaTeX. One written in TLatex is refused, with the LaTeX
    for it (labels.natural)."""
    from .labels import is_tlatex, natural
    for text in value if isinstance(value, list) else [value]:
        if isinstance(text, str) and is_tlatex(text):
            raise HeimdallError(f"'{text}' is TLatex; labels are LaTeX (see V65)", where=where,
                           hint=f"write '{natural(text)}'")


def _plot_texts(table: dict, where: str) -> None:
    for key in TEXT_KEYS:
        if key in table:
            no_tlatex(table[key], f"{where}.{key}")
    for slot, text in table.get("titles", {}).items() if isinstance(table.get("titles"), dict) else ():
        no_tlatex(text, f"{where}.titles.{slot}")
    for name, sub in table.get("figures", {}).items() if isinstance(table.get("figures"), dict) else ():
        if isinstance(sub, dict):
            _plot_texts(sub, f"{where}.figures.{name}")
    if isinstance(table.get("data"), dict):
        _plot_texts(table["data"], f"{where}.data")


def figure_tables(plot: dict) -> dict[str, tuple[dict, str]]:
    """The declared figures, key → (its table, where it was written)."""
    return {key: (table, f"[plot.figures.{key}]") for key, table in plot.get("figures", {}).items()}


#: The keys a [cluster.pre] or [cluster.finish] table may set: a job's resources (doc:scale).
CLUSTER_JOB_KEYS = ("time", "partition", "account", "qos", "constraint", "gres", "memory", "cpus", "sbatch")


def check_cluster(values, where: str) -> None:
    """[cluster] (V114), in an errand file, a configuration or a work dir's heimdall.toml: the schema's keys, and its
    pre and finish tables the resource keys only."""
    if not isinstance(values, dict):
        raise HeimdallError("[cluster] is a table", where=where)
    schema.check(values, "cluster", where)
    for job in ("pre", "finish"):
        if job in values:
            schema.check(values[job], "cluster", f"{where}.{job}", only=CLUSTER_JOB_KEYS)
    _one_line(values, where)


def _one_line(value, where: str) -> None:
    """Every [cluster] string is one line of a job script (an #SBATCH option, a setup line): a newline or another
    control character (a tab aside) would add a line of its own (V194)."""
    if isinstance(value, str) and any((ord(ch) < 32 and ch != "\t") or ord(ch) == 127 for ch in value):
        raise HeimdallError(f"{where} holds a control character (a newline?): each value is one line of the job script",
                       where=where, hint="split it into a list's entries, one line each")
    if isinstance(value, list):
        for i, item in enumerate(value):
            _one_line(item, f"{where}[{i}]")
    elif isinstance(value, dict):
        for key, item in value.items():
            _one_line(item, f"{where}.{key}")


#: A typeset document's densities (framework/schema/latex.toml's [density]; report.toml's [report].density).
DENSITIES = ("compact", "dense", "normal", "roomy", "spacious")


def check_stats(stats: dict, where: str) -> None:
    """[stats] (V168) against the schema, its reference a filter when a table."""
    if not isinstance(stats, dict):
        raise HeimdallError("[stats] is a table", where=where)
    schema.check(stats, "stats", where)
    _check_stats_metrics(stats, where)
    for key, value in (stats.get("summary") or {}).items():
        if key != "density":
            raise HeimdallError(f"[stats.summary] has no key {key}", where=f"{where}.summary.{key}", hint="density")
        if value not in DENSITIES:
            raise HeimdallError(f"no density {value!r}", where=f"{where}.summary.density", hint=", ".join(DENSITIES))
    if isinstance(stats.get("reference"), dict):
        from .sweep import _filter_shape
        _filter_shape(stats["reference"], f"{where}.reference")


# ── a report's recipe ([report]) ─────────────────────────────────────────────────────────

#: What a report's section shows: exactly one of these (framework/schema/report.toml).
def check_ranking(ranking: dict, where: str, *, whole: bool = True) -> None:
    """[ranking] (or a set's `ranking`) against the schema; its metric, mean and threshold names against the registries."""
    if not isinstance(ranking, dict):
        raise HeimdallError("[ranking] is a table", where=where)
    schema.check(ranking, "ranking", where)
    from stats import means, metrics            # numpy loads here, only when a file has a [ranking]
    known = list(metrics.REGISTRY)

    def metric_name(name, at):
        if name not in metrics.REGISTRY:
            raise HeimdallError(f"no metric '{name}'", where=at, hint=did_you_mean(name, known) or "metrics: heimdall explain ranking")

    given = ranking.get("metrics")
    for name in (given if isinstance(given, list) else (given or {})):
        metric_name(name, f"{where}.metrics")
    if isinstance(given, dict):
        for name, weight in given.items():
            if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight < 0:
                raise HeimdallError(f"the weight of '{name}' is a number of zero or more", where=f"{where}.metrics.{name}", hint=f"got {weight!r}")
    for name, pair in (ranking.get("thresholds") or {}).items():
        metric_name(name, f"{where}.thresholds")
        if (not isinstance(pair, list) or len(pair) != 2 or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in pair)
                or pair[0] == pair[1]):
            raise HeimdallError(f"thresholds of '{name}' are [good, bad], two different numbers", where=f"{where}.thresholds.{name}", hint=f"got {pair!r}")
    for glob, weight in (ranking.get("weights") or {}).items():
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight < 0:
            raise HeimdallError(f"the weight of '{glob}' is a number of zero or more", where=f"{where}.weights.{glob}", hint=f"got {weight!r}")
    mean = ranking.get("over_pages")
    if mean is not None and mean not in means.MEANS_BY_NAME:
        raise HeimdallError(f"no mean '{mean}'", where=f"{where}.over_pages", hint=did_you_mean(mean, means.MEANS_BY_NAME) or "means: heimdall explain ranking")
    trim = ranking.get("trim")
    if isinstance(trim, (int, float)) and not isinstance(trim, bool) and trim >= 0.5:
        raise HeimdallError("[ranking].trim is under 0.5", where=f"{where}.trim", hint=f"got {trim!r}; 0.2 trims a fifth off each end")
    gates = [n for n, m in metrics.REGISTRY.items() if m.gate is not None]
    for name in ranking.get("gates") if isinstance(ranking.get("gates"), list) else ():
        if name not in gates:
            raise HeimdallError(f"'{name}' is not a gate metric", where=f"{where}.gates", hint="gates: " + ", ".join(gates))


def _check_stats_metrics(stats: dict, where: str) -> None:
    names = stats.get("metrics")
    if names:
        from stats import metrics
        for name in names:
            if name not in metrics.REGISTRY:
                raise HeimdallError(f"no metric '{name}'", where=f"{where}.metrics", hint=did_you_mean(name, metrics.REGISTRY) or "metrics: heimdall explain ranking")


REPORT_ITEMS = ("pages", "compare", "stats", "bars", "files", "tools")
#: The statistics summary's sections (bars.summary_model): the leaderboard, a category (`category:<name>`), a metric (`<metric>`,
#: or `<metric>:<part>`) and the head to head.
SUMMARY = ("leaderboard", "marginals", "baseline", "head-to-head")
PARTS = ("ranking", "crossed", "table")


def check_stats_key(key: str, at: str) -> None:
    """One entry of a section's `stats`: `leaderboard`, `head-to-head`, `category:<name>`, or a metric with an optional part."""
    from stats import metrics
    statistic, _, part = key.partition(":")
    if statistic == "area":
        raise HeimdallError("stats: 'area' is no longer a summary table", where=f"{at}.stats",
                            hint="its numbers are the area column of statistics.csv")
    if statistic == "category":
        if part not in metrics.CATEGORIES:
            raise HeimdallError(f"stats: no category '{part}'", where=f"{at}.stats",
                                hint=did_you_mean(part, metrics.CATEGORIES) or f"the categories: {', '.join(metrics.CATEGORIES)}")
        return
    if statistic in SUMMARY:
        if part:
            raise HeimdallError(f"stats: '{statistic}' has no parts", where=f"{at}.stats")
        return
    if statistic in metrics.REGISTRY:
        if part and part not in PARTS:
            raise HeimdallError(f"stats: no part '{part}' of {statistic}", where=f"{at}.stats",
                                hint=f"its parts: {', '.join(f'{statistic}:{p}' for p in PARTS)}")
        return
    raise HeimdallError(f"stats: no section {key!r}", where=f"{at}.stats",
                        hint=did_you_mean(statistic, [*SUMMARY, *metrics.REGISTRY]) or f"the sections: {', '.join(SUMMARY)}, category:<name>, <metric>")


#: An errand file's [report] says neither: each folder is its own report's source, built where results/ has it (V209).
NOT_IN_A_RUN = ("from", "output")


def check_report(table, where: str, run_toml: bool = False) -> None:
    """[report], a report's recipe (V209): every key against schema/report.toml, each [[report.section]]
    titled and showing one item, its stats keys known and its plot keys checked as [plot]'s. An errand file's
    names neither from nor output: each of its folders is its report's source, and is built where it is."""
    if not isinstance(table, dict):
        raise HeimdallError("[report] is a table", where=where)
    schema.check(table, "report", where)
    if "accent" in table and not re.fullmatch(r"#[0-9A-Fa-f]{6}", table["accent"]):
        raise HeimdallError(f"accent is a colour as #rrggbb, not {table['accent']!r}", where=f"{where}.accent", hint='accent = "#2a78d6"')
    for key, most in (("size", 12), ("columns", 4)):
        if key in table and table[key] > most:
            raise HeimdallError(f"{key} is at most {most}, not {table[key]}", where=f"{where}.{key}")
    for key in NOT_IN_A_RUN if run_toml else ():
        if key in table:
            raise HeimdallError(f"an errand file's [report] takes no {key}: each folder it writes is its report's source, "
                           "built into reports/ where results/ has it", where=f"{where}.{key}",
                           hint="a recipe of its own (configs/<A>/<E>.toml, [report] alone) takes from and output")
    for number, section in enumerate(table.get("section", []), 1):
        at = f"{where} section {number}"
        schema.check(section, "section", at)
        if "title" not in section:
            raise HeimdallError("a section needs a title", where=at)
        kinds = [k for k in REPORT_ITEMS if k in section]
        if len(kinds) != 1:
            raise HeimdallError(f"a section shows one of {', '.join(REPORT_ITEMS)}" + (f", not {' and '.join(kinds)}" if kinds else ""),
                           where=at, hint='pages = ["d01-*"], or stats = ["leaderboard"], …')
        for key in section.get("stats", []):
            check_stats_key(key, at)
        if "plot" in section:
            if kinds[0] not in ("pages", "stats", "bars"):
                raise HeimdallError(f"plot is a pages, stats or bars section's: the [plot] keys its pages or numbers are drawn with, "
                               f"not a {kinds[0]} section's", where=f"{at}.plot")
            check_plot(section["plot"], f"{at}.plot")
        if "hide" in section and "tools" not in section:
            raise HeimdallError("hide is a tools section's: the varied lines it leaves out", where=f"{at}.hide")


def report_of(table: dict, path: Path, assignment: str, where: str, chain: tuple[Path, ...] = ()) -> tuple[dict, list[Path]]:
    """[report] with its template laid under it (V209): `template` names a recipe as [file].import names a file
    (a bare name beside the file naming it, <A>/<E> another assignment's, ./… the work dir's, heimdall:<name> a preset's
    [report]; .toml optional), whose keys this
    table's replace and whose sections come first; a template naming its own is followed, a circle refused.
    The table (without template), and the templates read."""
    named = table.get("template")
    if not named:
        return dict(table), []
    at = f"{where}.template"
    try:
        source = _import_path(named, assignment, at, path.parent)
    except HeimdallError:
        if isinstance(named, str) and named.startswith(PRESET):
            raise
        raise HeimdallError(f"no report template '{named}'", where=at,
                       hint="a bare name is beside the file naming it; <A>/<E> another assignment's; ./… the work dir's") from None
    chain = chain or (path.resolve(),)
    if source.resolve() in chain:
        raise HeimdallError("report templates go round in a circle: " + " → ".join(p.name for p in (*chain, source.resolve())), where=at)
    data = _toml(source)
    if isinstance(named, str) and named.startswith(PRESET):        # a preset is a recipe by its [report]
        data = {"report": data.get("report", {})}
    if set(data) != {"report"}:
        raise HeimdallError("a report's template is a recipe: a file with a [report] table and nothing else", where=str(source),
                       hint=f"its tables: {', '.join(data) or '(none)'}")
    check_report(data["report"], f"{source}: [report]")
    below, read = report_of(data["report"], source, _assignment_of(source, data, assignment), f"{source}: [report]",
                            (*chain, source.resolve()))
    merged = {k: v for k, v in below.items() if k != "section"}
    merged.update({k: v for k, v in table.items() if k not in ("section", "template")})
    sections = [*below.get("section", []), *table.get("section", [])]
    if sections:
        merged["section"] = sections
    return merged, [source.resolve(), *(p for p in read if p != source.resolve())]


def check_plot(plot: dict, where: str) -> None:
    """[plot] and its figures against the schema, when the file is read (C11, V55): every key, type and
    bound of [plot], [plot.data], [plot.across_from] and [plot.figures.<figure>]. What needs the style (base.toml), the
    objects or a backend is plot.validate's and plot.pages'."""
    _plot_texts(plot, where)
    schema.check(plot, "plot", where)
    schema.check(plot.get("data", {}), "data", f"{where}.data")
    schema.check(plot.get("across_from") or {}, "across_from", f"{where}.across_from")   # V224: as [from] is
    if plot.get("sets") and plot["sets"] != schema.DEFAULT:                 # V159, V163: their shapes, when read
        set_entries(plot["sets"], f"{where}.sets")
    if plot.get("across"):                                                 # V169: the sets across the runs
        set_entries(plot["across"], f"{where}.across")
    for quantity, looks in (plot.get("looks") or {}).items():               # V171: a value's look, by its tag
        if not isinstance(looks, dict):
            raise HeimdallError(f"[plot.looks.{quantity}] is a table: tag = \"#rrggbb\" or {{ colour, line, width }}",
                           where=f"{where}.looks.{quantity}")
        for tag, look in looks.items():
            check_curve_style({"colour": look} if isinstance(look, (str, int)) else look, f"{where}.looks.{quantity}.{tag}")
    for key, (table, written) in figure_tables(plot).items():
        at = f"{where.removesuffix(': [plot]')}: {written}"
        if not isinstance(table, dict):
            raise HeimdallError("a figure is a table", where=at)
        schema.check(table, "figure", at)
        kind, objects, labels = table.get("class", "defined"), table.get("objects"), table.get("labels")
        if table.get("sets") and table["sets"] != schema.DEFAULT and kind not in ("merged", "scan", "compare"):
            set_entries(table["sets"], f"{at}.sets")
        y = table.get("y", "")
        if kind == "sheet":                                # V89: pages laid out, as drawn
            if not table.get("pages"):
                raise HeimdallError("a sheet needs pages = [\"<cell>/<page>\", …]: globs of the pages it lays out",
                               where=f"{at}.pages", hint='pages = ["*/d02-x01-y01"]: that object in every cell')
            extra = sorted(set(table) - {"class", "name", "pages", "columns"})
            if extra:
                raise HeimdallError(f"a sheet takes no {extra[0]}: it lays out pages as their figures drew them", where=f"{at}.{extra[0]}",
                               hint="set it on the figure whose pages the sheet shows")
            continue
        if "pages" in table or "columns" in table:
            raise HeimdallError(f"a {kind} figure draws pages: pages and columns are a sheet's", where=at, hint='class = "sheet"')
        if (kind == "metric") != ("metric" in table) or ("sort" in table and kind != "metric"):   # V160
            raise HeimdallError("a metric figure needs metric = \"chi2_ndf\" | …" if kind == "metric"
                           else f"metric and sort are a metric figure's, not a {kind} figure's",
                           where=f"{at}.metric", hint='class = "metric", metric = "chi2_ndf", objects = ["d01-*"]')
        if kind == "metric":
            extra = sorted(set(table) & {"labels", "over", "op", "x", "y", "configurations", "band", "ratio", "normalise"})
            if extra:
                raise HeimdallError(f"a metric figure takes no {extra[0]}: its page is a number per point", where=f"{at}.{extra[0]}")
        if kind in ("merged", "scan", "compare") and {"sets", "split"} & set(table):     # V159
            own = sorted({"sets", "split"} & set(table))[0]
            raise HeimdallError(f"a {kind} figure pages by plot_points: {own} is a defined or overlay figure's (or [plot]'s)",
                           where=f"{at}.{own}", hint="its members are groups the figure makes, not the run's points")
        if (kind == "scan") != ("x" in table or "y" in table):
            raise HeimdallError("x and y are a scan figure's" if kind != "scan" else "a scan figure needs x and y",
                           where=at, hint='class = "scan", x = "<swept quantity>", y = "sigma"')
        if kind == "scan":
            if "x" not in table or not re.fullmatch(r"sigma|entries|integral|mean|bin:[1-9][0-9]*", y):
                raise HeimdallError(f"a scan figure needs x, and y one of sigma, entries, integral, mean, bin:N (not {y!r})",
                               where=f"{at}.y", hint='y = "sigma"; y = "bin:3", objects = ["d01-x01-y01"]')
        counted = kind == "scan" and table.get("y") in ("sigma", "entries")
        if not objects and not counted:
            raise HeimdallError("a figure needs objects = [\"d02-x01-y01\", …]: the objects its pages are made of",
                           where=f"{at}.objects")
        objects = objects or []
        if kind == "scan":
            if len(objects) > 1 or (not counted and y != "entries" and len(objects) != 1):
                raise HeimdallError(f"y = \"{y}\" reads one object, and the figure names {len(objects)}", where=f"{at}.objects")
            if "labels" in table:
                raise HeimdallError("a scan figure takes no labels", where=f"{at}.labels",
                               hint="its curves are the other curve axes' values, labelled by them")
        if kind == "defined":
            for own in ("labels", "name"):
                if own in table:
                    raise HeimdallError(f"a defined figure takes no {own}", where=f"{at}.{own}",
                                   hint="its pages are the objects' own, named and labelled as the analysis has them; "
                                        "class = \"overlay\" draws several objects on one page")
        if kind != "compare" and "configurations" in table:
            raise HeimdallError(f"a {kind} figure draws one configuration's points: configurations is a compare figure's",
                           where=f"{at}.configurations", hint='class = "compare"')
        if kind == "compare" and labels is not None:
            count = len(table.get("configurations", [])) or None
            if count is not None and len(labels) != count:
                raise HeimdallError(f"a compare figure's labels give one label per configuration ({count})", where=f"{at}.labels")
        if (kind == "derived") != ("op" in table):
            raise HeimdallError("op = \"ratio\" | … is a derived figure's, and it needs one" if kind == "derived"
                           else f"a {kind} figure derives nothing: op is a derived figure's", where=f"{at}.op",
                           hint='class = "derived", op = "ratio", objects = ["d11-x01-y01", "d12-x01-y01"]')
        if kind == "derived":
            wanted = 1 if table["op"].startswith("projection") else 2
            if len(objects) != wanted:
                raise HeimdallError(f"op = \"{table['op']}\" takes {wanted} object{'s' if wanted > 1 else ''}, not {len(objects)}",
                               where=f"{at}.objects")
            if "labels" in table:
                raise HeimdallError("a derived figure takes no labels", where=f"{at}.labels",
                               hint="its object is drawn as any object: its curves are the points")
        if kind == "merged" and "labels" in table:
            raise HeimdallError("a merged figure takes no labels", where=f"{at}.labels",
                           hint="its pages are the objects' own, their curves the merged groups")
        if (kind == "merged") != bool(table.get("over")):
            raise HeimdallError("over = [\"<quantity>\", …] is a merged figure's, and it needs one" if kind == "merged"
                           else f"a {kind} figure merges nothing: over is a merged figure's",
                           where=f"{at}.over", hint='class = "merged", over = ["replica"]: the points merged over replica')
        if kind != "compare" and labels is not None and len(labels) != len(objects):
            raise HeimdallError(f"labels must give one label per object ({len(objects)})", where=f"{at}.labels")

