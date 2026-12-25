"""A point planned (rank 2), doc:connections and doc:programs (tool tables, custom tools, standard configurations).

`plan_point` turns (errand, configuration, point) into groups of Steps: argv, environment, files to
write, inputs and outputs, and what to check afterwards; the context a tool's render reads, a chain resolved, the
copies and the connections checked. Nothing is spawned or written here; that is `execute`. Everything the runner
knows about a tool comes from its folder (`tools_folders`); this module never names one.

A point as shards and merges (design 22 P3, doc:scale): `combine` and a plain split make a point of several runs
of its chain, its shards (`units`), each exactly a point of today planned by `plan_point` with its values and its events,
under its point at `points/<point>/shards/<tag>`. The point, merged (`plan_unit`), is planned as a point whose chain is
its merges, a group a level (every append before any stack), then the groups that run once on the merged products; its
identity holds its shards' identities in order and the tree (identity.identity_parts).
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import tomli_w

from core.errand import schema
from core.errand import quantities as qmod
from core.errand.config import check_read_for
from core.errand.config_chain import chain_prelim, fragment_tags, resolve_chain
from core.errand.config_model import Tool, seed_parts, shard_sizes
from core.primitives.errors import HeimdallError, did_you_mean
from core.primitives.paths import heimdall_root, identity_texts, placeholders, resolve, tool_chains
from .tools_packages import Folder
from .tools_folders import folder_of
from core.errand.sweep import Point, tag_of
from .tools_cards import executable_of, expand, shard_handler
from .tools_point import (COMBINED, DEFAULT_SEED_RANGE, INDEX, SHARDS, Interface, PointPlan, Step,
                          point_dirs, run_folders)
from .tools_argv import CONTEXT_FILE, _argv, _config, _prepare_argv, _render



def _check_options(tool, folder: Folder, where: str) -> None:
    schema = folder.spec.get("options", {})
    for key, value in tool.extra.items():
        if key not in schema:
            from core.errand.schema import home_of
            raise HeimdallError(f"unknown key '{key}' for a {folder.name} tool", where=where,
                           hint=home_of(key, "tool") or did_you_mean(key, schema)
                           or (f"{folder.name} takes: {', '.join(schema)}" if schema else f"{folder.name} takes no extra keys"))
        kind = schema[key].get("kind")
        types = {"list": list, "table": dict, "str": str, "int": int, "float": (int, float), "bool": bool, "flag": bool}
        if kind in types and not isinstance(value, types[kind]):
            raise HeimdallError(f"'{key}' must be a {kind}", where=f"{where}.{key}")
    for key, rule in schema.items():
        if rule.get("required") and key not in tool.extra:
            raise HeimdallError(f"a {folder.name} tool needs '{key}'", where=where)


def _generated(errand, configuration, chain: list[str]) -> tuple[list[str], dict[str, list[str]]]:
    """generate_cards (doc:connections): the tool tables beyond the chain whose cards and configs the context file
    gets, and the products asked for ("herwig:run"), each one its folder's [context.products]."""
    tags, products = [], {}
    for entry in configuration.generate_cards:
        tag, _, product = entry.partition(":")
        if tag not in errand.tools:
            raise HeimdallError(f"generate_cards names '{tag}', which is not a tool table", where="generate_cards",
                           hint=did_you_mean(tag, errand.tools))
        if product:
            offered = folder_of(errand.tools[tag]).spec.get("context", {}).get("products", {})
            if product not in offered:
                raise HeimdallError(f"{errand.tools[tag].uses} makes no product '{product}'", where=f"generate_cards: \"{entry}\"",
                               hint=(f"its products: {', '.join(offered)}" if offered else
                                     f"{errand.tools[tag].uses} has none; \"{tag}\" alone gives its card and config"))
            products.setdefault(tag, []).append(product)
        if tag not in chain:
            tags.append(tag)
    return list(dict.fromkeys(tags)), products


def _context_tables(plan: PointPlan, products: dict[str, list[str]]) -> dict[str, dict]:
    """The context file's [tools.<tag>] tables (doc:connections): every rendered tool's card (its parts too), its
    folder's [context] values, and the products asked for (which then are prepared). Configs are added
    when the argv are made."""
    tables: dict[str, dict] = {}
    for tag, step in plan.rendered.items():
        entry: dict[str, Any] = {"tool": step.tool.uses}
        if step.card_combined is not None:
            entry["card"] = str(step.card_combined)
            entry["card_parts"] = [str(p) for p in step.card_base] + ([str(step.card_point)] if step.card_point else [])
        where = f"{step.folder.name}/tool.toml [context]"
        for give, template in step.folder.get("context", "values", {}).items():   # V60: data, not names in the core
            entry[give] = (step.identity_parts.get(template[len("identity:"):], []) if template.startswith("identity:")
                           else expand(template, placeholders(), where))
        if step.config_path is not None:
            entry["config"] = str(step.config_path)
        for product in products.get(tag, []):
            declared = step.folder.spec["context"]["products"][product]
            if declared.get("needs_prepare"):
                if step.prepare_dir is None:
                    raise HeimdallError(f"{step.folder.name}'s product '{product}' needs a prepare step it does not have",
                                   where=where)
                step.prepare_needed = True
            entry[product] = expand(declared["path"], {"prepared": str(step.prepare_dir or ""),
                                                       "card": str(step.card_combined or "")}, where)
        tables[tag] = entry
    return tables


def context_text(plan: PointPlan) -> str:
    """The context file: written when the point starts, kept with its record when it ends (V187; a report's tools'
    pages read it, V210)."""
    return (f"# {CONTEXT_FILE} — point {plan.point.name}: every tool's card and config, for any program of it\n"
            "# (HEIMDALL_CONTEXT; docs/stable/internals/connections.md). Written when the point starts, kept with its record.\n\n"
            + tomli_w.dumps({"tools": plan.context_tools}))


def _resolve_chain(errand, configuration, point) -> list[list[str]]:
    """Groups with `@quantity` entries replaced by the point's value of that quantity: a tool tag, or a piece of
    chain spliced in (V19, V153; config_chain.resolve_chain)."""
    def choose(name: str):
        if name not in point.choice and name not in configuration.fixed:
            raise HeimdallError(f"'@{name}' needs {name} varied or fixed", where=schema.key_path("cfgs", configuration.key, "chain"))
        quantity = errand.quantities[name]
        index = point.choice.get(name)
        if index is None:
            index = qmod.select(quantity, configuration.fixed[name], schema.key_path("cfgs", configuration.key, f"fixed.{name}"))
        tag = quantity.tags[index] if index < len(quantity.tags) else str(quantity.values[index])
        return quantity.values[index], f"[quantities.{name}] {tag}"
    return resolve_chain(configuration.chain, choose, errand.tools)


def _builtin_value(errand, name: str, index: int) -> int:
    """A quantity named events or threads (V56: varied or fixed) is the point's event count or thread
    count, in place of the configuration's; it reaches the tools as the built-ins do."""
    value = errand.quantities[name].values[index]
    least = 1 if name == "events" else 0
    if isinstance(value, bool) or not isinstance(value, int) or value < least:
        raise HeimdallError(f"[quantities.{name}] value {value!r} is not an integer ≥ {least}", where=f"[quantities.{name}]")
    if name == "threads" and value == 0:
        import os
        return os.cpu_count() or 1
    return value


def _copies(errand, configuration, groups_tags: list[list[str]], out: Path):
    """`copies = K` on a table (V31; `shards` until round 46): the table becomes K copies in its group, each reading a
    share of the events (`events.s1.hepmc` … `events.sK.hepmc`) and writing its product under the point's
    records/…/points/<point>/shards/ (a folder name in every such point's identity: kept); the folder's merge tool ([copies] merge) runs as its own group right after,
    reading the K products and writing the table's own output. The producer deals its events
    among the K interfaces instead of copying them to each (its folder says [outputs] deal = true).

    Seeds follow the generator's cards, not its argv, so a point with copies has the same events as the
    same point without, and its merged product is the same up to rounding.
    Returns (errand, configuration, groups, deal, copies' products), rewritten for this point only."""
    copied = [tag for group in groups_tags for tag in group if errand.tools[tag].copies > 1]
    if not copied:
        return errand, configuration, groups_tags, {}, set()
    tables = dict(errand.tools)
    quantities = dict(errand.quantities)
    prelim = {key: list(value) for key, value in configuration.prelim.items()}
    groups = [list(group) for group in groups_tags]
    deal: dict[str, str] = {}
    copy_products: set[str] = set()
    for tag in copied:
        tool = errand.tools[tag]
        where = f"{errand.path}: [tools.{tag}].copies"
        folder = folder_of(tool)
        merge = folder.get("copies", "merge")
        if not merge:
            raise HeimdallError(f"a {folder.name} tool cannot run as copies", where=where,
                           hint="its tool folder has no [copies] merge: nothing would put the shares back together")
        if len(tool.input) != 1 or len(tool.output) != 1:
            raise HeimdallError("a tool run as copies reads one input and writes one output", where=where)
        name = tool.input[0]
        kind = "fifo" if name in prelim.get("fifo", []) else "files" if name in prelim.get("files", []) else ""
        if not kind:
            raise HeimdallError(f"'{name}' is neither a FIFO nor a file of the point: no tool of the chain writes it", where=where,
                           hint="a tool run as copies reads its events through an agreed interface, which the producer deals")
        producers = [t for group in groups for t in group if name in tables[t].output]
        if len(producers) != 1:
            raise HeimdallError(f"'{name}' needs exactly one producer in the chain to be dealt", where=where)
        producer = producers[0]
        if not folder_of(tables[producer]).get("outputs", "deal"):
            raise HeimdallError(f"'{producer}' ({tables[producer].uses}) cannot deal its events among copies", where=where,
                           hint="only a producer whose tool folder says [outputs] deal = true (pythia) can feed a tool run as copies")
        head, dot, tail = name.rpartition(".")
        members = [f"{head}.s{i}.{tail}" if dot else f"{name}.s{i}" for i in range(1, tool.copies + 1)]
        prelim[kind] = [m for n in prelim[kind] for m in (members if n == name else [n])]
        deal.update({member: name for member in members})
        tables[producer] = replace(tables[producer], output=[m for o in tables[producer].output
                                                                  for m in (members if o == name else [o])])
        product = Path(tool.output[0])
        copies, parts = [], []
        for i, member in enumerate(members, start=1):
            copy = f"{tag}.{i}"
            if copy in tables:
                raise HeimdallError(f"[tools.{copy}] exists, and it is the name of {tag}'s copy {i}", where=where)
            part = str(out / "shards" / f"{product.stem}.s{i}{product.suffix}")
            tables[copy] = replace(tool, tag=copy, input=[member], output=[part], copies=1, copy_of=tag)
            copies.append(copy)
            parts.append(part)
        copy_products.update(parts)
        quantities = _retarget(quantities, tag, copies)
        joined = f"{tag}.merge"
        tables[joined] = Tool(tag=joined, uses=merge, input=parts, output=list(tool.output), merges=tag)
        for g, group in enumerate(groups):
            if tag in group:
                at = group.index(tag)
                group[at:at + 1] = copies
                groups.insert(g + 1, [joined])
                break
    return (replace(errand, tools=tables, quantities=quantities), replace(configuration, prelim=prelim), groups, deal,
            copy_products)


def _retarget(quantities: dict, tag: str, copies: list[str]) -> dict:
    """A quantity aimed at a table run as copies (`target = "rivet/photo_eic"`, `key = {rivet = …}`) is
    aimed at every copy: each one runs the same analysis, with the same options, on its share."""
    out = dict(quantities)
    for name, quantity in quantities.items():
        target = []
        for entry in quantity.target:
            head, sep, rest = entry.partition("/")
            target += [f"{copy}{sep}{rest}" for copy in copies] if head == tag else [entry]
        key = quantity.key
        if isinstance(key, dict) and tag in key:
            key = {**key, **{copy: key[tag] for copy in copies}}
        gravity = quantity.gravity
        if isinstance(gravity, dict) and tag in gravity:
            gravity = {**gravity, **{copy: gravity[tag] for copy in copies}}
        if target != list(quantity.target) or key is not quantity.key or gravity is not quantity.gravity:
            out[name] = replace(quantity, target=target, key=key, gravity=gravity)
    return out


def plan_point(errand, configuration, point, master: dict, *, post: dict | None = None,
               pre: "PointPlan | None" = None, events: int | None = None,
               merging: dict | None = None, selectors: list[str] | None = None) -> PointPlan:
    """The plan of one point. With `post` ({"manifest": Path, "products": {name: [Path]}}) it is a
    stage's (pre or post): no quantities, and an `input` naming a product of the points reads all of
    them. With `pre`, the pre stage's products are inputs the point may name, and its identity is
    part of the point's. `events`: its count over the configuration's and an events quantity's (a shard's
    share, design 22). `merging` ({name: [(shard, Path)]}): a merged point's merges and what runs once
    (plan_unit), each name the shards' product a merge reads; its quantities only those its tools read.
    `selectors`: `@quantity` chain selectors from the uncut chain when a sharded unit cuts `configuration.chain`."""
    check_read_for(errand, configuration)                                       # V179: never another's cards
    out, res = point_dirs(errand, configuration, point)
    groups_tags = _resolve_chain(errand, configuration, point)
    if groups_tags != configuration.chain:                           # chosen by a quantity: its own interfaces (V153)
        configuration = replace(configuration, prelim=chain_prelim(configuration, groups_tags, errand.tools, errand.quantities))
    errand, configuration, groups_tags, deal, copy_products = _copies(errand, configuration, groups_tags, out)
    chain = [tag for group in groups_tags for tag in group]
    for tag in chain:                                  # every table names a standard tool (or refuses)
        folder_of(errand.tools[tag])

    # generate_cards: tables configured but not run, whose cards the context file gives (doc:connections)
    generated, products = _generated(errand, configuration, chain)
    rendered_tags = chain + generated

    # quantities: varied, then fixed where not varied; who consumes each (C7)
    values = dict(point.choice)
    for name, index in ({} if post else qmod.static_values(errand, configuration)).items():
        values.setdefault(name, index)
    if selectors is None:
        selectors = [m[1:] for group in configuration.chain for m in group if m.startswith("@")]
    alternatives = [t for name in selectors if name in errand.quantities for v in errand.quantities[name].values
                    for t in fragment_tags(v) if t in errand.tools]
    configured = {t for t in rendered_tags if folder_of(errand.tools[t]).get("tool", "config_file")}
    if merging is not None:                          # a merged point: the shards took the rest (design 22)
        values = {n: i for n, i in values.items()
                  if n in qmod.BUILTIN or qmod.mappings(errand, master, n, rendered_tags, configured)}
    builtin = {name: _builtin_value(errand, name, values[name]) for name in qmod.BUILTIN if name in values}   # V56
    together = {n: list(entry) for entry in configuration.vary if isinstance(entry, list) for n in entry}   # V180
    consumers = qmod.consumer_table(errand, master, [n for n in values if n not in selectors and n not in builtin],
                                    rendered_tags, alternatives, configured, frozenset(point.choice), point.name,
                                    together)
    for name in [*consumers, *(n for n in (*selectors, *builtin) if n in values)]:
        if errand.quantities[name].gravity is not None:
            known = [t for t, tool in errand.tools.items() if tool.uses in tool_chains()]
            qmod.check_gravity(errand, master, name, known,
                               {t for t in known if folder_of(errand.tools[t]).get("tool", "config_file")}, {*selectors, *builtin})
    consumers.update({name: [] for name in selectors if name in values})   # it chooses the tool itself
    consumers.update({name: [] for name in builtin})                        # it is the point's events or threads

    plan = PointPlan(point=point, values=values, out=out, res=res, prelim=configuration.prelim,
                     groups=[], rendered={}, interfaces={}, consumers=consumers,
                     threads=builtin.get("threads", configuration.threads),
                     events=events if events is not None else builtin.get("events", configuration.events), deal=deal,
                     folders=run_folders(errand, configuration), plot_from=list(configuration.plot_from))
    if post is None:                                   # a point, not a pre, post or combined stage
        plan.seed_type, plan.manual_seed = seed_parts(configuration.seed)

    # the point's interfaces (inferred from its chain) live in its output directory
    for kind in ("fifo", "files"):
        for name in configuration.prelim.get(kind, []):
            if name in plan.interfaces:
                raise HeimdallError(f"'{name}' is made twice for the point", where=schema.key_path("cfgs", configuration.key, "chain"))
            plan.interfaces[name] = Interface(name, resolve(name, "prelim", root=out, where=f"[tools.*].output: '{name}'"),
                                              "fifo" if kind == "fifo" else "file")
    if pre is not None:                               # what the pre stage made, for every point
        plan.upstream = [pre.identity]
        for interface in pre.interfaces.values():
            if interface.kind == "product" and not interface.copy:
                plan.interfaces[interface.name] = Interface(interface.name, interface.path, "pre", producer="")
    for name, pairs in (merging or {}).items():      # what a merge reads: that product of its shards, in order
        plan.interfaces[name] = Interface(name, pairs[0][1], "points", paths=[p for _, p in pairs], names=[n for n, _ in pairs])
    if post:
        plan.context["points"] = str(post["manifest"])
        for name, pairs in post["products"].items():
            plan.interfaces[name] = Interface(name, pairs[0][1], "points", paths=[p for _, p in pairs],
                                              names=[n for n, _ in pairs])

    group_of = {tag: g for g, group in enumerate(groups_tags) for tag in group}
    for tag in rendered_tags:
        tool = errand.tools[tag]
        folder = folder_of(tool)
        where = f"{errand.path}: [tools.{tag}]"
        _check_options(tool, folder, where)
        for pattern in folder.get("checks", "files", []):          # what the tool needs built first
            needed = Path(expand(pattern, placeholders(), f"{folder.name}/tool.toml [checks].files"))
            if not needed.exists():
                raise HeimdallError(f"{folder.name} needs {needed}, which does not exist", where=where,
                               hint=("heimdall build --framework" if needed.is_relative_to(heimdall_root()) else "heimdall build")
                                    + f" (see {folder.dir / 'tool.toml'})")
        step = Step(tag=tag, tool=tool, folder=folder, group=group_of.get(tag, -1),
                    exe=executable_of(tool, folder, errand.assignment))
        step.status = tool.status or folder.get("tool", "status", "none")
        if tool.filters:                                    # your rules, beside the errand file (V61)
            rules = resolve(tool.filters, "filters", assignment=errand.assignment, folder=errand.folder, where=f"{where}.filters")
            step.filters = tomllib.loads(rules.read_text(encoding="utf-8")).get("rule", [])
            step.status = "filters"
        else:                                               # a folder's rules read its output whatever its status (V203)
            step.filters = folder.filters
        step.stall_after = tool.stall_after or 300.0
        step.timeout = tool.timeout
        step.log = out / f"{tag}.log"
        plan.rendered[tag] = step
        if step.group >= 0:
            _outputs(plan, step, errand)
    for name in copy_products:
        plan.interfaces[name].copy = True
    for tag in chain:
        _inputs(plan, plan.rendered[tag], errand)
    _check_connections(plan, errand)

    for tag in rendered_tags:
        _render(plan, plan.rendered[tag], errand, master)
        _prepare_argv(plan, plan.rendered[tag])
    for tag in rendered_tags:
        _config(plan, plan.rendered[tag], errand)
    plan.context_tools = _context_tables(plan, products)
    plan.products = sorted(f"{tag}:{p}" for tag, names in products.items() for p in names)
    for tag in chain:
        _argv(plan, plan.rendered[tag], errand)
        if plan.rendered[tag].prepare_dir is not None:
            plan.rendered[tag].prepare_needed = True   # a chain step always runs its prepare (cached)
    plan.writes[plan.out / CONTEXT_FILE] = context_text(plan)

    plan.groups = [[plan.rendered[tag] for tag in group] for group in groups_tags]
    plan.seed_range = seed_range_of(plan.rendered.values())
    text = identity_texts()                        # a fingerprint (and the seeds from it) names no folder (V137, V158)
    prepared = {tag: str(s.prepare_dir) for tag, s in plan.rendered.items() if s.prepare_dir is not None}
    for tag, step in plan.rendered.items():
        tokens = sorted(((path, "{prepared}" if of == tag else f"{{prepared:{of}}}") for of, path in prepared.items()),
                        key=lambda token: -len(token[0]))
        step.identity_parts = _portable_parts(step.identity_parts, plan, text, tokens)
    return plan


def _portable_parts(value, plan: PointPlan, text, tokens=()):
    """A step's identity parts with the point's folders as {out} and {res}, a prepare step's .cache/ folder as
    {prepared} (another step's as {prepared:<tag>}, `tokens`), and every other path under a known root written
    with its placeholder: moving Himinbjorg or a work dir changes no fingerprint and no seed (doc:identity)."""
    if isinstance(value, str):
        for path, token in tokens:
            value = value.replace(path, token)
        return text(value.replace(str(plan.out), "{out}").replace(str(plan.res), "{res}"))
    if isinstance(value, list):
        return [_portable_parts(v, plan, text, tokens) for v in value]
    if isinstance(value, dict):
        return {(_portable_parts(k, plan, text, tokens) if isinstance(k, str) else k): _portable_parts(v, plan, text, tokens)
                for k, v in value.items()}
    return value


def seed_range_of(steps) -> tuple[int, int]:
    """The seeds every seeded step accepts: the intersection of their folders' [card] seed_range (a
    step is seeded when its folder writes seed lines or its argv takes {seed})."""
    lo, hi = DEFAULT_SEED_RANGE
    for step in steps:
        if not (step.folder.get("card", "seed") or any("{seed}" in a for a in step.folder.get("command", "argv", []))):
            continue
        a, b = step.folder.get("card", "seed_range", DEFAULT_SEED_RANGE)
        lo, hi = max(lo, int(a)), min(hi, int(b))
    if hi - lo < 1:
        raise HeimdallError(f"the seeded tools of this point accept no common seed range ({lo} … {hi})",
                       hint="see their folders' [card] seed_range")
    return lo, hi


def _outputs(plan: PointPlan, step: Step, errand) -> None:
    for name in step.tool.output:
        if name in plan.interfaces and plan.interfaces[name].kind == "points":
            raise HeimdallError(f"'{name}' is the name of the points' product", where=f"[tools.{step.tag}].output",
                           hint="a post tool writes a new file; it reads the points' products with input = \"" + name + "\"")
        if name in plan.interfaces and plan.interfaces[name].producer:
            raise HeimdallError(f"'{name}' is written by both {plan.interfaces[name].producer} and {step.tag}",
                           where=f"[tools.{step.tag}].output", hint="every output has exactly one writer (see C6)")
        if name in plan.interfaces:
            interface = plan.interfaces[name]
        else:                                          # not an agreed interface: a product (doc:paths)
            final = resolve(name, "output", root=plan.res, where=f"[tools.{step.tag}].output")
            interface = Interface(name, final, "product")
            plan.interfaces[name] = interface
            step.products.append((final, final.with_name(final.stem + ".partial" + final.suffix)))
        interface.producer, interface.group = step.tag, step.group
        step.outputs.append(interface)
    if step.folder.get("tool", "produces_events") and step.outputs and step.folder.get("outputs", "sidecar"):
        step.sidecar = Path(expand(step.folder.get("outputs", "sidecar"),
                                   {"output": str(step.outputs[0].path)}, step.folder.name))


def _inputs(plan: PointPlan, step: Step, errand) -> None:
    for name in step.tool.input:
        interface = plan.interfaces.get(name)
        if interface is None:                          # a path: bare names under the point's output dir
            path = resolve(name, "input", root=plan.out, where=f"[tools.{step.tag}].input")
            interface = Interface(name, path, "file")
            plan.interfaces[name] = interface
        interface.readers.append(step.tag)
        step.inputs.append(interface)


def _check_connections(plan: PointPlan, errand) -> None:
    """C6 (doc:connections): FIFOs inside one group, one reader each, never into a non-streamable tool; files
    between groups; every input made by someone earlier or already on disk."""
    for interface in plan.interfaces.values():
        where = f"[tools.*].output: '{interface.name}'"
        readers = [plan.rendered[r] for r in interface.readers if r in plan.rendered]
        if interface.kind in ("points", "pre"):        # made before the point starts: pre, or every point
            continue
        if interface.kind == "fifo":
            if not interface.producer:
                raise HeimdallError(f"FIFO '{interface.name}' has no writer", where=where,
                               hint="name it in a tool's output; a FIFO nobody writes blocks its reader for ever")
            if len(readers) != 1:
                raise HeimdallError(f"FIFO '{interface.name}' has {len(readers)} readers; a FIFO has exactly one",
                               where=where, hint="fan out with a list output on the producer, one FIFO per reader")
            reader = readers[0]
            if reader.group != interface.group:
                raise HeimdallError(f"FIFO '{interface.name}' connects {interface.producer} and {reader.tag} across groups",
                               where=where, hint=f"put them in one group, [\"{interface.producer}\", \"{reader.tag}\"], "
                                                  "or put the reader in a later group, so it reads a file: a reader in another group "
                                                  "leaves the writer blocked")
            streamable = reader.tool.streamable if reader.tool.streamable is not None else reader.folder.get("tool", "streamable", False)
            if not streamable:
                raise HeimdallError(f"'{reader.tag}' cannot read a FIFO", where=where,
                               hint="its tool folder says streamable = false, as Delphes skips a zero-length input: "
                                    "put it in a later group, so it reads a file")
        else:
            for reader in readers:
                if interface.producer:
                    if interface.group > reader.group:
                        raise HeimdallError(f"'{reader.tag}' reads '{interface.name}' before {interface.producer} writes it",
                                       where=where, hint="the writer must be in an earlier group")
                    if interface.group == reader.group:
                        raise HeimdallError(f"'{reader.tag}' and {interface.producer} share file '{interface.name}' in one group",
                                       where=where, hint="within a group the interface is a FIFO; between groups a file")
                elif interface.kind == "file" and interface.name not in plan.prelim.get("files", []) \
                        and not interface.path.exists():
                    raise HeimdallError(f"'{reader.tag}' reads '{interface.name}', which nothing writes and does not exist",
                                   where=f"[tools.{reader.tag}].input", hint=f"expected at {interface.path}")


# ── a point as shards and merges (design 22 P3, doc:scale) ─────────────────────────────────────────



@dataclass
class Unit:
    """One merged point before it is planned: its Point and its shards, each a Point under it, with its events
    (None: the configuration's or its events quantity's) and its index in a plain split (0: none)."""
    point: Point
    shards: list[Point] = field(default_factory=list)
    events: list[int | None] = field(default_factory=list)
    index: list[int] = field(default_factory=list)
    members: list[Point] = field(default_factory=list)     # the sweep's point each shard is, in shard order
    quorum: int = 0                                         # with spares (V596): the shards merged, the first complete; 0: all


def sharded(configuration) -> bool:
    """Whether a configuration's points are made of shards: it combines a quantity, or splits."""
    return bool(configuration.combine or configuration.shards or configuration.shard_events)


def modes(configuration) -> dict[str, str]:
    """Each combined quantity's mode, the plain split's index an append."""
    return {**configuration.combine, **({INDEX: "append"} if configuration.shards or configuration.shard_events else {})}


def _events_of(errand, configuration, point: Point) -> int:
    """A sweep point's events: its events quantity's value, varied or fixed, else the configuration's."""
    index = point.choice.get("events", qmod.static_values(errand, configuration).get("events"))
    if index is None or "events" not in errand.quantities:
        return configuration.events
    return _builtin_value(errand, "events", index)


def units(errand, configuration, points: list[Point]) -> list[Unit]:
    """The merged points of a sharded configuration, in the order of their first sweep point: the points that differ
    only in the combined quantities, each its shards (a sweep point, or with a split its N shards). A merged point is
    named by its other swept quantities' tags, `combined` when there are none (a split alone keeps the point's name)."""
    where = f"{errand.path}: {schema.key_path('cfgs', configuration.key, 'combine')}"
    combined = configuration.combine
    if (configuration.shards or configuration.shard_events) and "events" in combined:
        raise HeimdallError("a split and combine = { events = … } both size the shards", where=where,
                            hint="split by shards and shard_events, or combine the events quantity, not both")
    if (configuration.shards or configuration.shard_events) and configuration.seed == "manual":
        raise HeimdallError('a split\'s shards differ only by their seeds, and seed = "manual" gives them one', where=where,
                            hint='seed = "identity" (the default) gives each shard its own')
    swept = [n for entry in configuration.vary for n in (entry if isinstance(entry, list) else [entry])]
    kept = [n for n in swept if n not in combined]
    appended = [n for n, m in combined.items() if m == "append" and n != "events"]
    stacked = [n for n, m in combined.items() if m == "stack"]
    groups: dict[tuple, list[Point]] = {}
    for point in points:
        groups.setdefault(tuple(point.choice.get(n, -1) for n in kept), []).append(point)
    taken = {p.name for p in points}
    out = []
    for number, (key, members) in enumerate(groups.items(), start=1):
        choice = {q: i for q, i in zip(kept, key) if i != -1}
        name = "_".join(tag_of(errand.quantities[q], choice[q]) for q in kept
                        if q in choice and not errand.quantities[q].silent) or (COMBINED if combined else members[0].name)
        if combined and name in taken and len(members) > 1:
            raise HeimdallError(f"the point '{name}' would share a folder with a sweep point", where=where,
                                hint="give the swept quantities distinct tags (see C11)")
        unit = Unit(Point(index=number, name=name, choice=choice, page=members[0].page))
        for member in members:
            tags = [tag_of(errand.quantities[q], member.choice[q]) for q in swept if q in combined
                    and q in member.choice and not errand.quantities[q].silent]      # in the sweep's order, as a name
            sizes = shard_sizes(_events_of(errand, configuration, member), 0 if configuration.shard_events
                                else configuration.shards, configuration.shard_events)
            if sizes and configuration.spares:          # spares (V596): more of the one size, after the split's
                unit.quorum = len(sizes)
                sizes = sizes + [sizes[0]] * configuration.spares
            if sizes:                                   # a plain split: shard k of its own size
                shares = list(enumerate(sizes, start=1))
            elif appended:                              # events ÷ the appended shards of one stacked component
                siblings = [m for m in members if all(m.choice.get(q) == member.choice.get(q) for q in stacked)]
                shares = [(0, shard_sizes(_events_of(errand, configuration, member), len(siblings), 0)[siblings.index(member)])]
            else:                                       # stacked, or combined events: its own count
                shares = [(0, None)]
            for k, events in shares:
                tag = "_".join(tags + ([f"{INDEX}{k}"] if k else [])) or "point"
                unit.shards.append(Point(index=number, name=f"{name}/{SHARDS}/{tag}", choice=member.choice, page=member.page))
                unit.events.append(events)
                unit.index.append(k)
                unit.members.append(member)
        out.append(unit)
    return out


def _cut(errand, configuration, point: Point) -> tuple[list[list[str]], list[list[str]]]:
    """A shard's chain and what runs once (design 22): the groups up to and including the last with a tool whose
    folder declares a [shard] handler run per shard; the groups after it run once, on the merged products."""
    groups = _resolve_chain(errand, configuration, point)
    last = max((g for g, group in enumerate(groups) if any(folder_of(errand.tools[t]).spec.get("shard") for t in group)),
               default=len(groups) - 1)
    return groups[:last + 1], groups[last + 1:]


def shortened(unit: Unit, most: int) -> Unit:
    """`unit` with each split's shards after the first `most` left out: what has no split (index 0) is whole."""
    kept = [n for n, k in enumerate(unit.index) if k <= most]
    if len(kept) == len(unit.index):
        return unit
    picked = {name: [getattr(unit, name)[n] for n in kept] for name in ("shards", "members", "events", "index")}
    return replace(unit, **picked, quorum=0)


def plan_unit(errand, configuration, unit: Unit, master: dict, pre=None, key=None):
    """A merged point's plan: its shards planned as points, then its merges and what runs once. `key`: the library key
    of a shard plan (library.key), when the configuration pools its points."""
    selectors = [m[1:] for group in configuration.chain for m in group if m.startswith("@")]
    _, once = _cut(errand, configuration, unit.shards[0])
    shards = []
    for point, events, k in zip(unit.shards, unit.events, unit.index):
        each, point_once = _cut(errand, configuration, point)
        if point_once != once:
            raise HeimdallError("a unit's shards must share what runs once after the merge",
                                where=f"{errand.path}: {schema.key_path('cfgs', configuration.key, 'chain')}",
                                hint="keep every group after the last [shard] tool the same across combined shards")
        shard_conf = configuration if not once else replace(
            configuration, chain=each, prelim=chain_prelim(configuration, each, errand.tools, errand.quantities))
        plan = plan_point(errand, shard_conf, point, master, pre=pre, events=events, selectors=selectors)
        if k > 1:                                       # shard 1 carries none: an unsharded point of its size (item 10)
            seeded = [s for s in plan.rendered.values() if s.folder.get("tool", "produces_events")]
            if not seeded:
                raise HeimdallError("a split's shards differ only by their seeds, and this chain has no event generator",
                                    where=f"{errand.path}: {schema.key_path('cfgs', configuration.key, 'shards')}")
            for step in seeded:                         # the index enters as a replica does
                step.identity_parts.setdefault("replica", []).append(k)
        shards.append(plan)
    merged = _merged(errand, configuration, unit, shards, once, master)
    merged.shards, merged.quorum = shards, unit.quorum
    return merged


def table_of(step) -> str:
    """The table whose [shard] merges a step's product: a copied table's, for its copies' merge."""
    return step.tool.merges or step.tool.copy_of or step.tag


def _merged(errand, configuration, unit: Unit, shards: list, once: list[list[str]], master: dict):
    """The merged point's plan: a merge per product of the shards and level (every append before any stack, one level
    a mode), each with its handler and the mode's options, into the point's own product; then what runs once."""
    where = f"{errand.path}: {schema.key_path('cfgs', configuration.key, 'combine')}"
    combined = modes(configuration)
    levels = [(mode, [q for q, m in combined.items() if m == mode]) for mode in ("append", "stack")
              if mode in combined.values()]
    first = shards[0]
    products = [i for i in first.interfaces.values() if i.kind == "product" and not i.copy]
    once_tags = [t for group in once for t in group]
    for name in configuration.combine:
        if name not in qmod.BUILTIN and (read := [t for t in once_tags if qmod.mappings(errand, master, name, [t])]):
            raise HeimdallError(f"{', '.join(read)} run(s) once on the merged products and read {name}, which the shards "
                                "differ in", where=where, hint=f"put {read[0]} in a group before the merge, or do not combine {name}")
    tables: dict[str, Tool] = {}
    merging: dict[str, list] = {}
    keep: dict[str, bool] = {}
    groups: list[list[str]] = []
    tree = []
    shard_tags = [p.point.name.rsplit("/", 1)[1] for p in shards]

    def outer(at: int, of: int) -> tuple:
        """Shard `of`'s tags in the quantities of the levels after `at`: what tells its level-`at` merge apart."""
        later = [q for _, qs in levels[at + 1:] for q in qs]
        return tuple(f"{INDEX}{unit.index[of]}" if q == INDEX else tag_of(errand.quantities[q], unit.members[of].choice[q])
                     for q in later)

    for product in products:
        producer = first.rendered[product.producer]
        table = table_of(producer)
        uses = errand.tools[table].uses if table in errand.tools else producer.tool.uses
        before: dict[tuple, str] = {}                  # the level before's outputs, by their key
        for at, (mode, quantities) in enumerate(levels):
            handler, settings = shard_handler(uses, mode, (product.name,))
            last = at == len(levels) - 1
            keyed: dict[tuple, list[int]] = {}
            for of in range(len(shards)):
                keyed.setdefault(outer(at, of), []).append(of)
            level = {"level": at + 1, "mode": mode, "combines": quantities, "product": product.name, "merges": []}
            made: dict[tuple, str] = {}
            for key, members in keyed.items():
                suffix = "".join(f".{k}" for k in key)
                tag = f"{table}.{mode}{suffix}"
                if tag in errand.tools or tag in tables:
                    raise HeimdallError(f"[tools.{tag}] exists, and it is the name of a merge of {table}'s shards", where=where)
                stem, dot, ext = product.name.rpartition(".")
                output = product.name if last else f"merges/{stem if dot else product.name}{suffix}{dot}{ext if dot else ''}"
                if at == 0:
                    source = f"{product.name} of the shards{suffix}"
                    merging[source] = [(shard_tags[of], shards[of].interfaces[product.name].path) for of in members]
                    inputs = [source]
                else:                                   # the level before's merges this one's key holds
                    inputs = [name for k, name in before.items() if k[len(quantities):] == key]
                tables[tag] = Tool(tag=tag, uses=handler, input=inputs, output=[output],
                                   extra={k: v for k, v in settings.items() if k != "args"})
                keep[tag] = last
                made[key] = output
                if at == len(groups):
                    groups.append([])
                groups[at].append(tag)
                level["merges"].append({"tag": tag, "shards": [shard_tags[of] for of in members],
                                        "args": list(settings.get("args", []))})
            before = made
            tree.append(level)
    merged_errand = replace(errand, tools={**errand.tools, **tables})
    chain = groups + once
    inference = None if configuration.inference is None else {
        "keep": {**configuration.inference["keep"], **{t: False for t, kept in keep.items() if not kept}},
        "base": configuration.inference["base"]}
    merged_conf = replace(configuration, chain=chain, pre=[], post=[], combine={}, shards=0, shard_events=0, spares=0,
                          generate_cards=[], inference=inference, vary=[])
    merged_conf = replace(merged_conf, prelim=chain_prelim(merged_conf, chain, merged_errand.tools, errand.quantities))
    append = "append" in combined.values()
    stack_parts = len({tuple(m.choice.get(q) for q in combined if combined[q] == "stack") for m in unit.members}) or 1
    total = sum(s.events for s in shards[:unit.quorum or None]) // (stack_parts if "stack" in combined.values() else 1)
    probe = replace(unit.point, choice={**unit.shards[0].choice, **unit.point.choice})
    plan = plan_point(merged_errand, merged_conf, probe, master, events=total if append else first.events,
                            merging=merging)
    plan.point = unit.point
    plan.seed_type = "identity"                         # a merged point has no seed of its own
    for level in tree:
        for merge in level["merges"]:
            if merge["args"]:                           # a mode's args, appended to the handler's own
                step = plan.rendered[merge["tag"]]
                step.argv += merge["args"]
                step.identity_parts["argv"] = [*step.identity_parts.get("argv", []), *merge["args"]]
    plan.tree = tree
    return plan


def units_of(plans: list) -> list:
    """What runs, in order: each merged point's shards, then the point (its merges and what runs once); a plain point."""
    return [u for p in plans for u in [*p.shards, p]]


def shards_of(plans: list) -> list:
    """Every shard and plain point: what is seeded and keyed in the library, a point of today each."""
    return [u for p in plans for u in (p.shards or [p])]
