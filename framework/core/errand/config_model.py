"""An errand file's typed model (rank 1): `Errand`, its `Configuration`s, `Tool`s and `Quantity`s, and the readers of
its tables into them, and a configuration's Run folder named by its appendixes (doc:errand-file). config.parse
builds it; every module reads it.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import schema
from core.primitives.errors import HeimdallError, did_you_mean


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


def _read_cfgs(cfgs, where: str) -> tuple[dict[str, dict], dict[str, list[str]]]:
    """[cfgs.<name>] (walked), a list-valued events made one configuration per count, <name>_<count>, its folder the
    family's (its count is the default suffix's tag, doc:errand-file). Returns the configurations, and each such family's
    members."""
    out: dict[str, dict] = {}
    families: dict[str, list[str]] = {}
    for name, table in cfgs.items():
        at = f"{where}: [cfgs.{name}]"
        counts = table.get("events")
        if not isinstance(counts, list):
            out[name] = table
            continue
        if not counts or len(set(counts)) != len(counts):
            raise HeimdallError("events lists different counts, one folder each", where=f"{at}.events")
        for count in counts:
            key = f"{name}_{count_name(count)}"
            out[key] = {**copy.deepcopy(table), "events": count, "folder": table.get("folder") or name}
            families.setdefault(name, []).append(key)
    for key, table in out.items():
        if table.get("extends") in families:
            raise HeimdallError(f"'{table['extends']}' has several event counts: a configuration cannot extend it",
                                where=f"{where}: [cfgs.{key}].extends", hint="extend a configuration of one count")
    return out, families


def _to(to, where: str) -> dict:
    """to = { <target> = "<key>" or true }: the quantity's target and key. An entry is a tool table ("pythia"), an
    analysis option ("rivet/photo_eic"), a seed ("pythia/seed") or a card ("pythia/card"); its value is the native
    key, or true for none. When any entry names a target (a "/", or true), the entries are the target list; else only keys,
    for the tools that consume the quantity anyway."""
    if not isinstance(to, dict) or not to or not all(isinstance(v, (str, bool)) and v is not False for v in to.values()):
        raise HeimdallError('to is a table: { pythia = "PDF:pSet" }, { "rivet/photo_eic" = "R" }, { "pythia/seed" = true }, '
                       '{ "pythia/card" = true }', where=where)
    for name, value in to.items():
        tool, _, rest = name.partition("/")
        if rest == "card" and value is True and isinstance(to.get(tool), str):
            raise HeimdallError(f"it gives {tool} a card and a key: its value is a card's name or the key's value, not both",
                                where=where, hint="a quantity of its own for the key")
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
        # a row is a list's entry, not a table of the tree; its fields' values are the quantity's, so only its own keys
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
            several = [tool for tool, key in binding.items() if not isinstance(key, str)]
            if several:
                raise HeimdallError(f"field {field_name} gives {', '.join(several)} more than one native key: "
                                    "a field sets one native key per tool", where=f"{where}.fields",
                                    hint="one field per key, each with its own value in the rows")
            qname, q = (name if n == 0 else f"{name}_{field_name}"), {"key": binding}
        else:
            raise HeimdallError(f"field {field_name} is bound by a vocabulary word or {{ tool = \"key\" }}", where=f"{where}.fields")
        q.update({k: v for k, v in common.items() if k in ("description", "bundles", "gravity") or (k == "label" and n == 0)})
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
    """A compound quantity's name where a configuration (or [errand]) uses it: in fixed each field; in plot_points and
    combine its lead field (the one that names the points). In points it stays its own name, read with its fields."""
    for table in tables:
        if isinstance(table.get("fixed"), dict):
            table["fixed"] = {f: v for k, v in table["fixed"].items() for f in compound.get(k, [k])}
        for key in ("plot_points", "combine"):
            if isinstance(table.get(key), list):
                table[key] = [compound[n][0] if n in compound else n for n in table[key]]
        if isinstance(table.get("combine"), dict):                     # combine's table form: its keys
            table["combine"] = {(compound[n][0] if n in compound else n): m for n, m in table["combine"].items()}


def shard_sizes(events: int, shards: int, shard_events: int) -> list[int]:
    """A plain split's shard sizes (design 22 gate item 9): shard_events S each, the last the remainder, ⌈events ÷ S⌉
    of them; else `shards` N of events ÷ N, the first events mod N one more; [] for no split."""
    if shard_events:
        return [shard_events] * (events // shard_events) + ([events % shard_events] if events % shard_events else [])
    if shards:
        return [events // shards + (i < events % shards) for i in range(shards)]
    return []


def seed_parts(seed: str | int) -> tuple[str, int | None]:
    """A configuration's seed as a plan's two words: its seed type, and the seed an integer gives every point."""
    return ("manual", seed) if isinstance(seed, int) else (seed, None)


DEFAULT = schema.DEFAULT


#: A Run's mark (V223): a short name that tells its configuration folder apart, never part of an identity. A label's
#: value is written the same way.
MARK = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,39}")             # it names folders: never . or ..


def check_mark(mark, where: str | None = None) -> str:
    """A mark as given (`--mark`, a configuration's `mark`, `heimdall mark`) or read back, or a label's value: a letter
    or digit, then letters, digits, `.`, `_`, `+` and `-`, 40 at most; anything else refused, naming the rule."""
    if not isinstance(mark, str) or not MARK.fullmatch(mark):
        raise HeimdallError(f"{mark!r} is not a mark: a letter or digit, then letters, digits, '.', '_', '+' "
                            "and '-', at most 40",
                            where=where, hint="e.g. nlo, run2.v1, pdf+scale")
    return mark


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
    copies: int = 1                                  # K > 1: K processes on a share of the events each (V31; once `shards`)
    settings: dict = field(default_factory=dict)     # native card settings, as written (V59)
    cores: int | None = None                         # cores it keeps busy, for --plan's note (None: estimated, V60; 0: none)
    core_weight: float | None = None                 # the share of them it keeps busy (None: its folder's, else 1); scheduling only
    copy_of: str = ""                                # a copy's table (tools._copies): its cores count with the table's
    merges: str = ""                                 # a copied table's merge: that table, whose [shard] merges its product
    filters: str = ""                                # its own filters.toml (beside the errand file), V61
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
    gravity: int | dict | None = None                  # where its lines stand in a card, or {tool: that}; None: the tool's
    description: str = ""
    label: str = ""                                    # what a reader sees for it (V539): values.quantity_label
    silent: bool = False                               # a compound quantity's later field: not in point names (v3)
    fields: list[str] = field(default_factory=list)    # a compound quantity's field: every one's name, lead first
    derived_from: str | None = None                    # a derived axis's source (doc:plots-sets): plot-time only
    bundles: dict = field(default_factory=dict)        # [quantities.<q>.bundles]: a name → its value indices, resolved


@dataclass(slots=True)
class Configuration:
    key: str
    folder: str                                     # [cfgs.<cfg>].folder, else the table key (V45)
    serial: int | None
    description: str
    events: int                                     # [cfgs.<cfg>].events, one count (a list made a family)
    threads: int
    vary: list                                      # [cfgs.<cfg>].points as axes: str, an entangled list[str], or one Listed (a sum)
    plot_points: list[str]
    chain: list[list[str]]                          # [cfgs.<cfg>].chain: its groups of tool tags
    post: list[list[str]]
    fixed: dict                                     # [cfgs.<cfg>].fixed: quantity → its tag
    prelim: dict
    pre: list[list[str]] = field(default_factory=list)   # tools run once before every point
    generate_cards: list[str] = field(default_factory=list)   # tags (and tag:product) for the context file, beyond the chain
    combine: dict = field(default_factory=dict)         # combined quantity → its mode, "append" or "stack" (V35, design 22)
    shards: int = 0                                     # a plain split (design 22 item 9): its shards, 0 for none
    shard_events: int = 0                               # … and their size, 0 when events ÷ shards sizes them
    spares: int = 0                                     # … and its spare shards (V596): the first `shards` complete merged
    shard_note: str = ""                                # what --plan says of the split: shards set aside
    threads_auto: bool = False                          # threads was 0 (every core of the machine that plans), inherited
                                                        # or a used `threads` quantity's value: refused on a cluster (D8)
    title: str = ""                                     # the `run NN - <title> -` header of a sweep
    run_folder: str = ""                                # <A>/<run_folder>/…: [cfgs.<cfg>].name, else [errand].name (V46)
    seed: str | int = "identity"                        # [cfgs.<cfg>].seed (V39): "identity", "random", "manual" (a
                                                        # swept quantity's seeds), or every point's seed
    origins: dict = field(default_factory=dict)         # key → where its value came from (--show-config, V56)
    cluster: dict = field(default_factory=dict)         # [slurm], this configuration's over the run's (V114); never in an identity
    local: dict = field(default_factory=dict)           # [local], this configuration's over the run's (round 63 P0d); never in an identity
    serial_auto: bool = False                           # numbered, with no serial set: the runner numbers its folder (doc:errand-file)
    stages: frozenset = frozenset({"pre", "points", "combine", "post", "plot", "stats"})   # [errand].stages: the stages a run walks
    draw: list | None = None                            # [errand].draw (V167): the sets its Run draws, else totality
    plot_from: list = field(default_factory=list)       # [errand].plot_from (round 49): the YODA products drawn, else all
    chosen: dict = field(default_factory=dict)          # an axis's value indices, from its points spec; absent: all
    library: object = False                             # [errand].library: pool the generation points (false, true, "fill_only", "existing_only")
    serial_note: str = ""                               # why the runner chose the number it did (--plan)
    serial_mode: str = "append_last"                    # SERIAL_MODES: how the runner numbers a new Run (serial = { auto_mode })
    serial_lines: list = field(default_factory=list)    # what choosing the Run says, at --plan and the run's start
    serial_offer: object = None                         # a Run of this baseline with other points (serials.Offer)
    serial_answer: str = ""                             # its answer: o (overwrite), n (a new serial), "" none asked
    serial_removal: list = field(default_factory=list)  # the points an o removes from that Run, at acceptance
    inference: dict | None = None                       # v3: what infers a resolved chain's interfaces per point (V153)
    own: dict = field(default_factory=dict)             # V179: its own vars and data (OWN_TABLES), over the file's
    needs: dict = field(default_factory=dict)           # the configurations its Run waits for: name → "done" or "ended" (NEEDS)
    mark: str = ""                                      # its folder's mark when a run gives none and it has none (V223)
    prefix: list = field(default_factory=lambda: ["serial"])   # the appendixes (doc:errand-file): names whose tags name
    suffix: list = field(default_factory=list)                 # its Run folder, <prefix>_<folder>_<suffix> (tools_point.name_of)
    stage_weights: dict = field(default_factory=dict)   # [errand.stage_weights] over 04's defaults: the run's progress
    task_weights: dict = field(default_factory=dict)    # [errand.task_weights]: prep, compute, wrap
    chain_weights: dict = field(default_factory=dict)   # [errand.chain_weights]: a tool's tag → its group's weight
    appendix_tags: dict = field(default_factory=dict)          # each appended quantity's tag, and events' count
    appendix_notes: list = field(default_factory=list)         # what reading them says at --plan

    @property
    def numbered(self) -> bool:
        """Whether a serial names its Run folders (doc:errand-file); without one, the configuration has one Run."""
        return SERIAL in (*self.prefix, *self.suffix)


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
        """Its file's folder: where the bare names it gives (cards, filters, imports, its master, a style_file)
        are."""
        return Path(self.path).parent

    def pick(self, name: str | None) -> Configuration:
        wanted = name or self.configuration
        if wanted in self.families:
            raise HeimdallError(f"'{wanted}' is several configurations, one per event count: {', '.join(self.families[wanted])}",
                           where=f"{self.path}", hint=f"name one, e.g. {self.families[wanted][0]}: a Run is one configuration")
        if wanted is None:
            raise HeimdallError("[errand] runs every configuration (sweep_runs) and names none", where=f"{self.path}: [errand]",
                           hint=f"name one: configurations {', '.join(self.configurations)}; a Run is one configuration")
        if wanted not in self.configurations:
            raise HeimdallError(f"no configuration '{wanted}'", where=f"{self.path}: [errand]",
                           hint=did_you_mean(wanted, self.configurations)
                           or f"configurations: {', '.join(self.configurations) or '(none)'}")
        return self.configurations[wanted]

    def runs(self, name: str | None) -> list[str]:
        """The configurations `heimdall run` executes, in order (V38): the one named on the command line,
        even under sweep_runs; else, under [errand].sweep_runs, every configuration, in the
        order of the file; else [errand].configuration."""
        if name in self.families:                       # v3: one configuration per event count
            return list(self.families[name])
        if name:
            return [self.pick(name).key]
        if self.sweep_list:
            return [k for key in self.sweep_list for k in (self.families.get(key) or [self.pick(key).key])]
        if self.sweep_runs:
            return list(self.configurations)
        if self.configuration in self.families:
            return list(self.families[self.configuration])
        return [self.pick(None).key]


#: What a configuration may need of another's Run (design 36, P4): the first is what a bare name means.
NEEDS = ("done", "ended")


#: A name of one of Heimdall's presets: heimdall:<name>, framework/schemas/presets/<name>.toml.
PRESET = "heimdall:"


#: The presets a file that names none is read with.
DEFAULT_PRESETS = [PRESET + "default"]


#: The honorary quantities an appendix may name besides a configuration's quantities (doc:errand-file).
SERIAL, EVENTS = "serial", "events"
COMBINE_MODES = ("append", "stack")                 # a combined quantity's mode (design 22): replicas added, or sub-processes


def _appended(configuration, serial) -> list[str]:
    """A Run folder's parts in order: the prefix's tags, the configuration's folder, the suffix's tags; the serial's tag
    `serial` (an int, written NN; a str, as given), none when it is None."""
    def tag(name: str) -> list[str]:
        if name == SERIAL:
            return [] if serial is None else [f"{serial:02d}" if isinstance(serial, int) else serial]
        return [configuration.appendix_tags[name]]
    return [t for n in configuration.prefix for t in tag(n)] + [configuration.folder] + \
        [t for n in configuration.suffix for t in tag(n)]


def name_of(configuration, serial) -> str:
    """A Run's folder (doc:errand-file): `<prefix tags>_<folder>_<suffix tags>`, joined by `_`; by default `NN_<folder>`,
    `NN_<folder>_<count>` for an events list."""
    return "_".join(_appended(configuration, serial))


def label_of(configuration) -> str:
    """A configuration's Run folder without its serial: how it is named where its serial is not the point."""
    return name_of(configuration, None)


def name_pattern(configuration) -> re.Pattern:
    """Its Run folders' names, the serial's place a group of digits (`(\\d{2,})`), every other tag literal."""
    marker = "\x00"
    return re.compile(re.escape(name_of(configuration, marker)).replace(re.escape(marker), r"(\d{2,})"))
