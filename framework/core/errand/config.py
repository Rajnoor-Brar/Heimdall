"""The errand file: load it, check it strictly, and hand back a typed model (rank 1).

doc:errand-file. The checks here are the ones that need only the file (rules C1, C2,
C3, C5 and the shape of every key). The ones that need the tool folders, the master TOML or the
point are in `quantities`, `tools` and `execute`.

Every error names the file and the key (`where`) and says what to do (`hint`).
"""

from __future__ import annotations

import copy
import graphlib
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from . import schema
from core.primitives.errors import HeimdallError, did_you_mean, say_once
from core.primitives.paths import config_file, configs_root, tool_chains
from .quantities import card_target, check_shapes
from core.primitives.values import one, read_bundles
from .sweep import Listed
from .sweep_sets import check_curve_style
from .config_model import (
    Configuration, DEFAULT, Errand, PRESET, Quantity, TABLES, Tool, V2_TOOL_KEYS, _compounds, _read_cfgs,
    COMBINE_MODES, NEEDS, SERIAL, _read_quantity, check_mark, shard_sizes, unknown_table)
from .config_chain import (
    CFGS, _appendixes, _as_list, _deep, _generate_cards, _groups, _inferred, _layers, _resolved_threads, _serial, _points, _unset,
    apply_sets, check_selectors, file_sets, scoped)
from .config_imports import (
    _clash, _folder_list, _form, _imported_files, _loaded, _own_folders, _own_of, _toml, _with_imports, _with_own,
    presets_of, with_vars)
from .config_check import (
    NOT_IN_A_RUN, _cluster_rules, _report_rules, check_meta, check_plot, no_tlatex, plot_rules, ranking_rules,
    report_of, stats_rules)


def _folders(errand) -> dict[str, str]:
    return dict(_folder_list(errand))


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
    default one), with its own vars and data (V179). A file of `configs/` is checked against the files of the same
    assignment in its other folders: no two may write one Run folder."""
    errand = _load(name, sets=sets, text=text, configuration=configuration)
    _shared_folders(errand, _same_assignment(errand))
    return errand


def _same_assignment(errand) -> list[Path]:
    """The errand files in configs/'s other folders that name `errand`'s assignment (an [errand] without one names
    its folder's)."""
    path = Path(errand.path)
    if path.parent.parent != configs_root():
        return []
    found = []
    for other in sorted(configs_root().glob("*/*.toml")):
        if other.parent == path.parent:
            continue
        try:
            table = tomllib.loads(other.read_text(encoding="utf-8")).get("errand")
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
            continue
        if isinstance(table, dict) and table.get("assignment", other.parent.name) == errand.assignment:
            found.append(other)
    return found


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
    apply_sets(given, file_sets(sets))            # -D of [file]: what is imported
    writers: dict = {}                            # each key path → the file (or -D) that wrote it: a refusal names it
    raw, included, imported = _with_imports(_form(given, path), path, writers)
    raw = dict(raw)
    apply_sets(raw, [s for s in sets if s not in file_sets(sets)])   # the rest last, over the imports
    _form(raw, path)
    for each in sets:
        writers[tuple(each.split("=", 1)[0].strip().split("."))] = f"the command line (-D {each})"
    key = configuration or (raw.get("errand", {}).get("configuration") if isinstance(raw.get("errand"), dict) else None)
    raw = with_vars(_with_own(raw, _own_of(raw, key)), path)
    errand = parse(raw, path, writers)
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
    apply_sets(given, file_sets(sets))
    raw, _, _ = _with_imports(_form(given, path), path)
    raw = dict(raw)
    apply_sets(raw, [s for s in sets if s not in file_sets(sets)])
    table = raw.get("heimdall", {})
    if not isinstance(table, dict):
        raise HeimdallError("[heimdall] is a table: a command's option = its value", where=f"{path}: [heimdall]",
                       hint='[heimdall.run] journal = true, keep = ["work"]')
    return table


def plot_of(name: str) -> dict:
    """`heimdall draw … --with FILE` (V158), FILE a plot file: its [plot], checked as a run's is, for one drawing in place of the
    run's own. The file is named as a config is (configs/<A>/<E>, ./…, /…); it needs nothing but [file] and [plot]."""
    path = config_file(name)
    raw = _form(_toml(path), path)
    if "plot" not in raw:
        raise HeimdallError("a plot file holds a [plot] table", where=str(path), hint="[plot] and its figures, as an errand file's")
    plot = raw["plot"]
    check_plot(plot, f"{path}: [plot]")
    return plot


def _check_used(errand: Errand) -> None:
    """A quantity of this file's own (not an import's) that no configuration varies, fixes or chooses a tool by
    changes nothing: said, not refused (V585), so a configuration commented out leaves its quantities in place. It is
    in no card and no identity; a plot set selecting by it selects nothing and is left out (plotdoc.trim)."""
    used: set[str] = set()
    for configuration in errand.configurations.values():
        used |= {n for entry in configuration.vary for n in (entry if isinstance(entry, list) else [entry])}
        used |= set(configuration.fixed)
        used |= {m[1:] for groups in (configuration.chain, configuration.pre, configuration.post)
                 for group in groups for m in group if m.startswith("@")}
    for name in errand.quantities:
        if name in used or f"quantities.{name}" in errand.included:
            continue
        say_once(f"unused:{errand.path}:{name}",
                 f"quantity '{name}' is declared but no configuration varies or fixes it: unused this run; "
                 f"at {errand.path}: [quantities.{name}]")




def _retired(raw: dict, where: str) -> None:
    """The old names refused, each naming its new form (and `forge/rewrites/old_names.py`, which rewrites a work dir's
    files): a tool table's `shards` is `copies` (design 22), a configuration's `cluster` is `slurm` and a
    `-D cluster.<key>` is `slurm.<key>` (design 19 D11), `pre` and `post` are `before` and `after` (round 49)
    (design 30). A file's `[cluster]` is refused as it is read, config_imports._form."""
    if isinstance(raw.get("cluster"), dict):                     # -D's, after the files were read
        raise _gone("cluster.<key>", "slurm.<key>", where)
    tables = [(raw, where)] + [(table, f"{where}: [cfgs.{key}]") for key, table in raw.get("cfgs", {}).items()
                               if isinstance(table, dict)]
    for table, at in tables:
        if "cluster" in table:
            raise _gone("[cluster]", "[slurm]", at)
        if isinstance(table.get("slurm"), dict) and "scheduler" in table["slurm"]:
            raise HeimdallError("[slurm] scheduler is gone: [slurm] is Slurm's table, and another scheduler would have a "
                                "table of its own", where=f"{at}: [slurm] scheduler", hint="leave scheduler out")
        if isinstance(table.get("stats"), dict) and "bars" in table["stats"]:
            raise HeimdallError("[stats] bars is gone (round 50): a set's spread over its strata is the strata view, "
                                "statistics/<set>/views/strata/", where=f"{at}: [stats] bars", hint="leave bars out")
        _old_stats_forms(table, at)
    stages = [(raw["errand"], f"{where}: [errand]")] if isinstance(raw.get("errand"), dict) else []
    for table, at in [(raw, where), *stages, *tables[1:]]:
        schema.refuse_retired(table, at)
    for table, at in stages + tables[1:]:
        for old, new in (("pre", "before"), ("post", "after")):
            if old in table:
                raise _gone(f"{old} = [...]", f"{new} = [...], or the chain's {{ {new} = [...] }} entry", at)
    for tag, table in raw.get("tools", {}).items():
        if isinstance(table, dict) and "shards" in table:
            raise _gone("[tools.<name>] shards", "copies", f"{where}: [tools.{tag}]")


def _gone(old: str, new: str, where: str) -> HeimdallError:
    """The refusal of a name that went (design 30): `old` is now `new`, and the script that rewrites a work dir."""
    return HeimdallError(f"{old} is now {new}; the old name is no longer read", where=where,
                         hint="forge/rewrites/old_names.py rewrites a work dir's files")


def _old_stats_forms(table: dict, at: str) -> None:
    """Round 42's bridged forms refused, each naming its new form and the script that rewrites it (round 50 P6.1, Z1):
    `over_pages` in [ranking] or a plot set's own `ranking`; `[stats] sets` (or `compute`) naming a plot set. A
    `weights` glob keyed by a page needs the Run's observables: measures.refuse_page_weights."""
    from stats.settings import refuse_over_pages
    from stats.spec import plot_set_named
    refuse_over_pages(table.get("ranking"), f"{at}: [ranking]")
    sets = (table.get("plot") or {}).get("sets") if isinstance(table.get("plot"), dict) else None
    entries = sets.items() if isinstance(sets, dict) else [(e.get("name"), e) for e in sets or () if isinstance(e, dict)]
    for name, entry in entries:
        if isinstance(entry, dict):
            refuse_over_pages(entry.get("ranking"), f"{at}: [plot.sets.{name}].ranking")
    stats = table.get("stats") if isinstance(table.get("stats"), dict) else {}
    declared = stats.get("sets") if isinstance(stats.get("sets"), dict) else {}
    chosen = stats.get("sets") if isinstance(stats.get("sets"), list) else stats.get("compute")
    for name in chosen if isinstance(chosen, list) else ():
        if name not in declared and name in dict(entries):
            raise plot_set_named(name, f"{at}: [stats] sets")


def parse(raw: dict, path: Path, writers: dict | None = None) -> Errand:
    """An errand file's tables (its imports, vars and -D applied) read into the model: each table by its reader,
    checked by the schema's view of it as written, and nothing kept of the file's form but `raw` itself. `writers`:
    each key path's file (an import's, or -D's), which the walk's refusals name."""
    where = str(path)
    _retired(raw, where)
    extras = _walked(raw, where, writers)
    file_config = raw.get("file", {})
    errand, cfgs, families, sweep_on = _errand_table(raw, path, where)
    prelim = {"commands": errand.pop("commands")} if "commands" in errand else {}   # the points' [prelim] (doc:connections)
    quantities, static, compound = _quantities(raw, errand, cfgs, where)
    tools, keep = _tools(raw, extras, where)
    for name, quantity in quantities.items():
        _check_gravity(quantity, tools, f"{where}: [quantities.{name}].gravity")
    cluster = raw.get("slurm", {})
    _cluster_rules(cluster, f"{where}: [slurm]")
    shared = _Shared(raw, errand, quantities, tools, keep, prelim, static, cluster, compound, families)
    configurations = {key: _configuration(key, chain, shared, where) for key, chain in _layers(cfgs, where).items()}
    _check_runs(errand, configurations, where)
    _check_needs(configurations, where)
    plot, stats, ranking = _checked_rules(raw, where)
    _check_named(configurations, where)
    folders = sorted({c.run_folder for c in configurations.values()})
    name = errand.get("name") or (folders[0] if len(folders) == 1 else None)
    return Errand(path=path, assignment=errand["assignment"], name=name,
                  serial=errand["serial"] if isinstance(errand.get("serial"), int) else None,
                  configuration=errand.get("configuration"), configurations=configurations,
                  prelim=prelim, fixed=static, tools=tools, quantities=quantities, plot=plot,
                  master_toml=file_config.get("master"), meta=dict(file_config.get("meta", {})), raw=raw, sweep_runs=sweep_on,
                  sweep_list=list(errand["sweep_runs"]) if isinstance(errand.get("sweep_runs"), list) else [],
                  families=families, stats=dict(stats), ranking=dict(ranking))


def _walked(raw: dict, where: str, writers: dict | None = None) -> dict:
    """parse's first stage: every table known and at its place, by the schema's walk, and [file.meta] checked; the
    walk's extras (a tool table's own options) returned."""
    for key in raw:
        if key not in TABLES:
            raise unknown_table(key, where)
    # every table at its place; the readers keep the rules across keys. A "default" in [plot] (and its tree's tables),
    # [stats] or [ranking] is a key left unset (as the readers take them), so the walk sees them without it
    unset = {t: _unset(raw[t], t == "plot") for t in ("plot", "stats", "ranking") if isinstance(raw.get(t), dict)}
    extras = schema.walk({**raw, **unset}, "errand", where, owner=(writers or {}).get)
    check_meta(raw.get("file", {}).get("meta", {}), f"{where}: [file.meta]")
    return extras


def _errand_table(raw: dict, path: Path, where: str) -> tuple[dict, dict, dict, bool]:
    """[errand] and the configurations' tables, copied, with what [errand] must hold: (errand, cfgs, families,
    whether it sweeps its runs)."""
    if not isinstance(raw.get("errand"), dict):
        raise HeimdallError("missing [errand]", where=where, hint="every errand file has [errand] name, assignment, configuration")
    errand = copy.deepcopy(raw["errand"])
    cfgs, families = _read_cfgs(raw.get(CFGS, {}), where)
    cfgs = copy.deepcopy(cfgs)
    sweep_on = errand.get("sweep_runs") is True or (isinstance(errand.get("sweep_runs"), list) and bool(errand["sweep_runs"]))
    if "assignment" not in errand and path.parent.parent == configs_root():
        errand["assignment"] = path.parent.name               # a file under configs/<X>/: X, unless it names another
    for required in ("assignment",) + (() if sweep_on else ("configuration",)):
        if required not in errand:
            raise HeimdallError(f"[errand] needs '{required}'", where=f"{where}: [errand]",
                                hint="a file outside configs/<folder>/ names its assignment" if required == "assignment" else None)
    return errand, cfgs, families, sweep_on


def _quantities(raw: dict, errand: dict, cfgs: dict, where: str) -> tuple[dict[str, Quantity], dict, dict]:
    """[quantities]: each table read (a compound's fields its quantities too, its words laid into [errand] and the
    configurations), then each made a Quantity and checked: (quantities, each quantity's own fixed point, each
    compound quantity's fields, lead first)."""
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
    quantities = {name: _quantity(name, table, f"{where}: [quantities.{name}]") for name, table in read.items()}
    for fields in compound.values():
        for name in fields:
            quantities[name].fields = fields
    return quantities, fixed, compound


def _quantity(name: str, table: dict, at: str) -> Quantity:
    """One read quantity table made a Quantity, its lists, looks, bundles and shape checked."""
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
    quantity = Quantity(name=name, values=values, tags=[str(t) for t in table.get("tags", [])],
                                labels=[str(l) for l in table.get("labels", [])], key=table.get("key"),
                                styles=[{k: v for k, v in s.items() if v != DEFAULT} for s in table.get("styles", [])],
                                shape=table.get("shape", ""),
                                target=_as_list(table.get("target")), format=table.get("format", ""),
                                gravity=table.get("gravity"), description=table.get("description", ""), label=table.get("label", ""),
                                silent=silent)
    quantity.bundles = read_bundles(quantity, table.get("bundles", {}), at)
    check_shapes(quantity, at)                                          # V58: the vocabulary's shape
    _check_cards(quantity, at)
    no_tlatex(quantity.labels, f"{at}.labels")
    no_tlatex(quantity.label, f"{at}.label")
    return quantity


def _check_cards(quantity: Quantity, at: str) -> None:
    """A quantity that gives a tool its cards (`to = { "<tool>/card" = true }`): each value a name, or names."""
    tool = next((t for t in map(card_target, quantity.target) if t and not (isinstance(quantity.key, dict) and t in quantity.key)), "")
    if not tool:
        return
    if quantity.format:
        raise HeimdallError("format writes a value, and a card is read as it is", where=f"{at}.format", hint="leave it out")
    for n, value in enumerate(quantity.values, start=1):
        names = value if isinstance(value, list) else [value]
        if not names or not all(isinstance(name, str) and name for name in names):
            tag = f" ({quantity.tags[n - 1]})" if quantity.tags else ""
            raise HeimdallError(f"point {n}{tag} gives {tool} no card: {value!r}", where=f"{at}.points",
                                hint='a value is a card\'s name, or a list of names: value = "soft.cmnd"')


def _check_gravity(quantity: Quantity, tools: dict, at: str) -> None:
    """A gravity per tool: each an integer, and each name a tool table's or a tool folder's, as `to`'s are."""
    for name, gravity in quantity.gravity.items() if isinstance(quantity.gravity, dict) else ():
        known = [*tools, *(tool.uses for tool in tools.values()), *tool_chains()]
        if name not in known:
            raise HeimdallError(f"gravity names '{name}', which is no tool", where=at, hint=did_you_mean(name, known))
        if type(gravity) is not int:
            shown = str(gravity).lower() if isinstance(gravity, bool) else repr(gravity)
            raise HeimdallError(f"the gravity of {name} is {shown}, not an integer", where=at, hint="lower comes earlier: { pythia = -1 }")


def _tools(raw: dict, extras: dict, where: str) -> tuple[dict[str, Tool], dict]:
    """[tools]: each table made a Tool (a v2 key refused), and an input that names its producer made that producer's
    output (v3): (tools, each tool's `keep`)."""
    tools: dict[str, Tool] = {}
    for tag, table in raw.get("tools", {}).items():
        at = f"{where}: [tools.{tag}]"
        own = extras.get(f"tools.{tag}", {})
        for key in own:                                  # a key the table had in v2, not a tool's own option
            if key in V2_TOOL_KEYS:
                raise HeimdallError(f"unknown key '{key}'", where=at, hint=did_you_mean(key, schema.keys("tool"))
                                    or f"known keys: {', '.join(schema.keys('tool'))}")
        tools[tag] = Tool(tag=tag, uses=table.get("uses", tag), card=_as_list(table.get("card")),
                          input=_as_list(table.get("input")), output=_as_list(table.get("output")),
                          timeout=float(table.get("timeout", 0)), stall_after=float(table.get("stall_after", 0)),
                          status=table.get("status", ""), executable=table.get("executable", ""),
                          arguments=list(table.get("arguments", [])), consumes=list(table.get("consumes", [])),
                          config=table.get("config"), streamable=table.get("streamable"),
                          consumes_events=table.get("consumes_events"), copies=int(table.get("copies", 1)),
                          settings=dict(table.get("settings", {})), cores=None if table.get("cores") is None else int(table["cores"]),
                          core_weight=None if table.get("core_weight") is None else float(table["core_weight"]),
                          filters=table.get("filters", ""),
                          extra=own)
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
    return tools, keep


@dataclass
class _Shared:
    """What every configuration of one errand file is read against: the file, [errand], its quantities and tools,
    the tools' `keep`, the points' [prelim], each quantity's own fixed point, and [slurm]."""
    raw: dict
    errand: dict
    quantities: dict
    tools: dict
    keep: dict
    prelim: dict
    static: dict
    cluster: dict
    compound: dict                                    # a compound quantity → its fields' quantities, lead first
    families: dict = field(default_factory=dict)      # a configuration with several event counts → its configurations


class _Layered:
    """One configuration's layers (own, extended, then [errand] for its keys), each key's value taken from the most
    specific, and where each came from (`origins`)."""

    def __init__(self, chain: list, errand: dict):
        self.chain, self.errand, self.origins = chain, errand, {}

    def inherited(self, name: str, fallback=None):
        """The most specific layer's value (V56): own, extended, then [errand] (V99); a
        "default" in a layer is the next one's (V55); else the schema's default."""
        layers = self.chain
        if name in schema.keys("errand"):
            layers = [*layers, ("[errand]", self.errand)]
        for origin, layer in layers:
            if name in layer and layer[name] != DEFAULT:
                self.origins[name] = origin
                return layer[name]
        self.origins[name] = "default"
        value = schema.default("cfg", name, schema.default("errand", name))
        return fallback if value is None else value

    def merged(self, name: str, base: dict) -> dict:
        """A table merged through the layers, parent first (fixed, cluster)."""
        out = dict(base)
        for origin, layer in reversed(self.chain):
            if isinstance(layer.get(name), dict):
                out = _deep(out, layer[name])
                self.origins[name] = origin
        return out


def _combine_modes(given, at: str) -> dict[str, str]:
    """`combine` (design 22 P3): { <quantity> = "append" | "stack" }, each combined quantity's mode; the list form,
    `["replica"]`, is every one "append", what it meant before (V35)."""
    if isinstance(given, list):
        return {name: "append" for name in given}
    for name, mode in given.items():
        if mode not in COMBINE_MODES:
            raise HeimdallError(f"combine.{name} = {mode!r}: a mode is {' or '.join(map(repr, COMBINE_MODES))}", where=f"{at}.{name}",
                                hint="append: replicas of one process, their statistics added; stack: sub-processes, "
                                     "their cross sections added")
    return dict(given)


def _split(events, shards, shard_events, spares, at: str) -> tuple[int, int, int, int, str]:
    """A plain split and its spares (V596): (events, shards, shard_events, spares, what --plan says). Spares need a
    split of shards of one size: the first N complete are merged, whichever they are, so each must hold as many."""
    events, shards, shard_events, note = _split_sizes(events, shards, shard_events, at)
    spares = int(spares or 0)
    if spares and not shards:
        raise HeimdallError("spares need a plain split (shards or shard_events)", where=f"{at}.spares",
                            hint=f"shard_events = <a size> with spares = {spares}: that many more shards of the size")
    if spares and len(set(shard_sizes(events, 0 if shard_events else shards, shard_events))) > 1:
        how = f"shards of {shard_events:,}" if shard_events else f"{shards} shards"
        step = shard_events or shards
        below, above = events // step * step, -(-events // step) * step
        raise HeimdallError(f"spares need shards of one size: {events:,} events in {how} are not", where=f"{at}.spares",
                            hint=f"events = {below:,} or {above:,} splits evenly (the first shards complete are merged, "
                                 "whichever they are); or spares = 0 here")
    return events, shards, shard_events, spares, note


def _split_sizes(events, shards, shard_events, at: str) -> tuple[int, int, int, str]:
    """A plain split (design 22 gate item 9): (events, shards, shard_events, what --plan says). With shard_events the
    shard size wins: ⌈events ÷ S⌉ shards, `shards` set aside when it disagrees; with shards alone, events ÷ N each;
    with both and no events, events = N × S."""
    for name, value in (("shards", shards), ("shard_events", shard_events)):
        if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 1):
            raise HeimdallError(f"{name} is a count of at least 1", where=f"{at}.{name}")
    if events is None:
        if not (shards and shard_events):
            raise HeimdallError("no events: set it here or in [errand]", where=at,
                                hint="or shards and shard_events, whose product it then is")
        return shards * shard_events, shards, shard_events, ""
    events = int(events)
    if shard_events:
        made = -(-events // shard_events)
        note = (f"shards = {shards} set aside: shard_events = {shard_events:,} makes {made} shard(s) of {events:,} events"
                if shards and shards != made else "")
        return events, made, shard_events, note
    if shards and shards > events:
        raise HeimdallError(f"shards = {shards} is more than the {events:,} events", where=f"{at}.shards")
    return events, shards or 0, 0, ""


def _configuration(key: str, chain: list, shared: _Shared, where: str) -> Configuration:
    """One configuration read through its layers into a Configuration, and its chain's selectors checked."""
    table = chain[0][1]
    at = f"{where}: [{CFGS}.{key}]"
    layered = _Layered(chain, shared.errand)
    inherited, origins = layered.inherited, layered.origins
    tools_entries = inherited("chain")
    if tools_entries is None:
        raise HeimdallError("a configuration needs chain = [...]", where=at,
                       hint="here, in the configuration it extends, or in [errand]")
    tools_entries, before, after = scoped(tools_entries, f"{at}.chain")
    for scope, entry in (("before", before), ("after", after)):
        if entry is not None and scope in table and "chain" in table:
            raise HeimdallError(f"both {scope} = [...] and the chain's {{ {scope} = [...] }} entry", where=at,
                                hint="keep the chain's entry")
    before = before if before is not None and "before" not in table else inherited("before", [])
    after = after if after is not None and "after" not in table else inherited("after", [])
    local_static = layered.merged("fixed", {})
    for name in local_static:
        if name not in shared.quantities:
            raise HeimdallError(f"fixed sets '{name}', which is not a [quantities.<q>] table", where=f"{at}.fixed",
                           hint=did_you_mean(name, shared.quantities))
    static_values = {k: v for k, v in _deep(shared.static, local_static).items() if v != DEFAULT}   # top-level "default": unset
    vary, chosen, plot_points, combine = _axes(inherited, at, shared.quantities, shared.compound, static_values)
    for _, layer in chain:
        if "slurm" in layer:
            _cluster_rules(layer["slurm"], f"{at}.slurm")
    events, shards, shard_events, spares, shard_note = _split(inherited("events"), inherited("shards"),
                                                              inherited("shard_events"), inherited("spares"), at)
    if mark := inherited("mark", ""):                                # "": none, over [errand]'s
        check_mark(mark, f"{where}: {origins['mark']}.mark")
    serial, serial_mode = _serial(inherited("serial"), f"{where}: {origins.get('serial', '[errand]')}.serial")
    swept = {n for entry in vary for n in ([entry] if isinstance(entry, str) else entry)}
    prefix, suffix, appendix_tags, appendix_notes = _appendixes(
        inherited("prefix"), inherited("suffix"), table, any(key in m for m in shared.families.values()), int(events),
        swept, static_values, shared.quantities, at)
    tools, keep, prelim = shared.tools, shared.keep, shared.prelim
    configuration = Configuration(
        key=key, folder=table.get("folder") or key, serial=serial, serial_mode=serial_mode,        # V45
        serial_auto=serial is None and SERIAL in (*prefix, *suffix),
        run_folder=inherited("name") or shared.errand.get("name", ""),                           # V46
        title=table.get("title", key),
        seed=inherited("seed"),
        description=inherited("description", ""), events=int(events),
        threads=_resolved_threads(int(inherited("threads"))),
        threads_auto=int(inherited("threads")) == 0 or (
            "threads" in shared.quantities and ("threads" in swept or "threads" in static_values
                                                 or any("threads" in getattr(e, "names", ()) for e in vary))
            and any(type(v) is int and v == 0 for v in shared.quantities["threads"].values)),
        vary=vary, chosen=chosen, plot_points=list(plot_points), combine=combine,
        shards=shards, shard_events=shard_events, spares=spares, shard_note=shard_note,
        chain=(groups := _groups(tools_entries, f"{at}.chain", tools)),
        post=_groups(after, f"{at}.after", tools),
        pre=_groups(before, f"{at}.before", tools),
        generate_cards=_generate_cards(inherited("generate_cards", []), f"{at}.generate_cards", tools),
        fixed=static_values,
        prelim=_inferred(groups, tools, keep, prelim, shared.quantities),     # from the chain
        origins=origins, cluster=layered.merged("slurm", shared.cluster), local=layered.merged("local", dict(shared.raw.get("local") or {})),
        stages=frozenset("plot" if s == "plots" else s for s in inherited("stages")),
        draw=inherited("draw"), plot_from=list(inherited("plot_from", [])), library=inherited("library", False),
        inference={"keep": keep, "base": prelim}, own=_own_of(shared.raw, key), mark=mark,
        needs=_needs(inherited("needs"), shared.families, f"{where}: {origins.get('needs', at)}.needs"),
        prefix=prefix, suffix=suffix, appendix_tags=appendix_tags, appendix_notes=appendix_notes,
        stage_weights=_weights("stage_weights", inherited("stage_weights"), STAGE_WEIGHTS,
                               f"{where}: {origins['stage_weights']}"),
        task_weights=_weights("task_weights", inherited("task_weights"), TASK_WEIGHTS,
                              f"{where}: {origins['task_weights']}"),
        chain_weights=_weights("chain_weights", inherited("chain_weights"), tuple(tools),
                               f"{where}: {origins['chain_weights']}"))
    check_selectors(configuration, shared.quantities, tools, f"{at}.chain")
    return configuration


#: The keys of [errand.stage_weights] and [errand.task_weights] (design 31 · 04): a stage, a task's phase.
STAGE_WEIGHTS = ("pre", "prepare", "points", "combine", "post", "stats", "plot", "report", "pack", "sync")
TASK_WEIGHTS = ("prep", "compute", "wrap")


def _weights(name: str, value, known: tuple[str, ...], where: str) -> dict[str, float]:
    """A weight table (design 31 · 04) over its defaults, key by key: each weight a number ≥ 0, a key not in `known`
    refused naming the nearest. A stage's and a task's weights sum above 0; a chain's all 0 count equally."""
    if not isinstance(value, dict):
        raise HeimdallError(f"{name} is a table of weights, not {value!r}", where=f"{where}.{name}")
    for key, weight in value.items():
        if key not in known:
            raise HeimdallError(f"unknown key '{key}' in {name}", where=f"{where}.{name}",
                                hint=did_you_mean(key, known) or f"one of {', '.join(known)}")
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight < 0:
            raise HeimdallError(f"{name}.{key} = {weight!r}: a weight is a number ≥ 0", where=f"{where}.{name}")
    weights = {k: float(v) for k, v in {**(schema.default("errand", name) or {}), **value}.items()}
    if name != "chain_weights" and not sum(weights.values()) > 0:
        raise HeimdallError(f"{name}: its weights sum to 0", where=f"{where}.{name}", hint="give one a weight above 0")
    return weights


def _axes(inherited, at: str, quantities: dict, compound: dict, fixed: dict) -> tuple[list, dict, list, list]:
    """A configuration's points, read into the sweep's axes (`vary` inside the code), checked with plot_points and
    combine: (vary, chosen, plot_points, combine). One product is its axes, a quantity each (a compound's fields one
    entangled group), `chosen` the value indices each takes; a sum of terms is one Listed group, a quantity a row
    leaves out taking its fixed value (Q6), a row given twice kept once (its `collapsed`)."""
    listed = _points(inherited("points", []), f"{at}.points", quantities, compound)
    chosen: dict[str, list[int]] = {}
    if listed is None:
        vary: list = []
    elif len(listed.terms) == 1:
        vary = [fields[0] if len(fields) == 1 else list(fields) for fields, _ in listed.terms[0]]
        chosen = {fields[0]: list(found) for fields, found in listed.terms[0]}
    else:
        given = {n: one(quantities[n], fixed[n], f"{at}.fixed.{n}") for n in listed if n in fixed}
        rows: list[dict] = []
        collapsed: list[dict] = []
        for row in listed.rows:
            full = {n: row[n] if n in row else given[n] for n in listed if n in row or n in given}
            (collapsed if full in rows else rows).append(full)
        vary = [Listed(list(listed), rows, collapsed)]
    swept = {n for entry in vary for n in (entry if isinstance(entry, list) else [entry])}
    plot_points = inherited("plot_points", [])
    for name in plot_points:
        if name not in swept:
            raise HeimdallError(f"plot_points names '{name}', which is not swept here", where=f"{at}.plot_points",
                           hint="pages are batches: each a combination of the swept quantities (docs/stable/guide/sweeps.md)")
        for entry in (e for e in vary if isinstance(e, Listed) and name in e):     # V154
            if missing := [n for n, row in enumerate(entry.rows, start=1) if name not in row]:
                raise HeimdallError(f"plot_points names '{name}', which listed point {missing[0]} leaves out",
                               where=f"{at}.plot_points", hint=f"set {name} in every term, fix it, or page by another")
    combine = _combine_modes(inherited("combine", []), f"{at}.combine")
    axes = {entry for entry in vary if isinstance(entry, str)}
    for name in combine:                                                # C14
        if name not in axes:
            raise HeimdallError(f"combine names '{name}', which is not swept here as an axis of its own",
                           where=f"{at}.combine",
                           hint="the points that differ only in a combined quantity are merged into one (docs/stable/guide/scale.md)")
        if name in plot_points:
            raise HeimdallError(f"'{name}' is both combined and a page axis (plot_points)", where=f"{at}.combine",
                           hint="a combined quantity's points become one curve: it cannot also make pages")
    return vary, chosen, plot_points, combine


def _check_runs(errand: dict, configurations: dict, where: str) -> None:
    """[errand]'s sweep_runs and configuration name configurations there are."""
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
    if "configuration" in errand and errand["configuration"] not in configurations:
        raise HeimdallError(f"[errand].configuration is '{errand['configuration']}', which is not a {a_cfg} table",
                       where=f"{where}: [errand].configuration",
                       hint=did_you_mean(errand["configuration"], configurations)
                       or f"configurations: {', '.join(configurations) or '(none)'}")


def _needs(value, families: dict, where: str) -> dict[str, str]:
    """`needs` as name → what is asked of its Run: a bare name asks `done`; a family's name asks it of each of its."""
    given = value if isinstance(value, dict) else dict.fromkeys([value] if isinstance(value, str) else value or [], NEEDS[0])
    for name, rule in given.items():
        if rule not in NEEDS:
            raise HeimdallError(f"needs asks '{name}' to be {rule!r}: {' or '.join(NEEDS)}", where=where)
    return {one: rule for name, rule in given.items() for one in families.get(name, [name])}


def _check_needs(configurations: dict, where: str) -> None:
    """Each `needs` names configurations there are, and none waits, by way of others, for itself."""
    for key, configuration in configurations.items():
        for name in configuration.needs:
            if name not in configurations:
                raise HeimdallError(f"needs names '{name}', which is not a configuration", where=f"{where}: [{CFGS}.{key}].needs",
                                    hint=did_you_mean(name, configurations) or f"configurations: {', '.join(configurations)}")
    try:
        graphlib.TopologicalSorter({key: c.needs for key, c in configurations.items()}).prepare()
    except graphlib.CycleError as error:
        loop = error.args[1][::-1]
        raise HeimdallError(f"needs goes round in a circle: {' → '.join(loop)}", where=f"{where}: [{CFGS}.{loop[0]}].needs",
                            hint="`extends` hands needs on; needs = [] is none") from None


def _checked_rules(raw: dict, where: str) -> tuple[dict, dict, dict]:
    """[plot], [stats] and [ranking] (their "default"s unset) and [report] checked across their keys: (plot, stats,
    ranking)."""
    plot, stats, ranking = (_unset(raw.get(t, {}), t == "plot") for t in ("plot", "stats", "ranking"))
    plot_rules(plot, f"{where}: [plot]")
    stats_rules(stats, f"{where}: [stats]")
    ranking_rules(ranking, f"{where}: [ranking]")
    if "report" in raw:                                    # V209: what its folders' reports show
        _report_rules(raw["report"], f"{where}: [report]", run_toml=True)
    return plot, stats, ranking


def _check_named(configurations: dict, where: str) -> None:
    """Every configuration has its errand folder's name."""
    unnamed = [key for key, c in configurations.items() if not c.run_folder]
    if unnamed:
        cfg = "cfgs."
        listed = ", ".join(cfg + key for key in unnamed)
        raise HeimdallError(f"{listed} {'has' if len(unnamed) == 1 else 'have'} no errand folder: set [errand] name, or "
                            + " or ".join(f"{cfg}{key}.name" for key in unnamed[:2]) + (", …" if len(unnamed) > 2 else ""),
                            where=f"{where}: [errand]")
