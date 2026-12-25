"""A step's card and command line (rank 2), doc:connections: the card rendered, the beams ordered, the argv and the outputs
argument, the config extracted, and the seeds added last (`finalise`), because they derive from the identity of
everything else (doc:identity)."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tomli_w
from pathlib import Path
from typing import Any

from . import cards
from core.errand import quantities as qmod
from core.primitives.errors import HeimdallError
from core.primitives.paths import cache_root, placeholders, portable, resolve
from core.errand.sweep import tag_of
from .tools_cards import expand, native, sha256_file
from .tools_folders import MERGER
from .tools_packages import Folder, _OUTPUTS
from .tools_point import PointPlan, Step


#: The point's context file (doc:connections): every tool's card and config, for any program of the point.
CONTEXT_FILE = "context.toml"


def _render(plan: PointPlan, step: Step, errand, master: dict) -> None:
    """The point card (before seeds), extracted config values, flags and Rivet-style options."""
    folder, tool = step.folder, step.tool
    step.identity_parts = {"tag": step.tag, "tool": tool.uses, "exe": portable(step.exe)}
    if step.exe.is_file():
        step.identity_parts["exe_sha256"] = sha256_file(step.exe)
    style = folder.card_style
    bools = folder.get("card", "bools", ["true", "false"])
    lines: list[str] = []
    owners: dict[str, str] = {}
    flags: list[str] = []
    options: dict[str, dict[str, str]] = {}
    config_values: dict[str, Any] = {}
    overrides: list[qmod.Override] = []          # style "render": the values, for render.py
    line_format = folder.get("card", "line", "{key} = {value}")
    rules = folder.spec.get("card", {})
    entries: list[cards.Entry] = []             # the point's settings, for the final config (cards.merge)
    own_cards: list[tuple] = []                 # the point's own cards: (gravity, quantity, its names, who gives them)

    def claim(key: str, value: Any, origin: str, fmt: str = "", gravity: int | None = None) -> None:
        normal = "".join(key.split()).lower()
        if normal in owners and owners[normal] != origin:
            raise HeimdallError(f"'{key}' is set by both {owners[normal]} and {origin}", where=f"[tools.{step.tag}]",
                           hint="one source per native key: pin it in one place (see C8)")
        owners[normal] = origin
        step.card_origins[normal] = origin
        overrides.append(qmod.Override(key, value, origin))
        line = line_format.replace("{key}", key).replace("{value}", native(value, bools, fmt))
        lines.append(line)
        entries.append(cards.setting(key, native(value, bools, fmt), origin, rules, gravity))

    def apply(mapping, value: Any, origin: str) -> None:
        if mapping.check:
            value = qmod.check_provider(mapping.check, value, origin)     # the tool's spelling (V152)
        if mapping.form == "key":
            claim(mapping.key, value, origin, mapping.format, mapping.gravity)
        elif mapping.form == "keys":
            if not isinstance(value, list):                              # one value, every key (V152)
                value = [value] * len(mapping.key)
            if len(value) != len(mapping.key):
                raise HeimdallError(f"{origin}: expected {len(mapping.key)} values for {', '.join(mapping.key)}",
                               where=f"[tools.{step.tag}]")
            for key, item in zip(mapping.key, value):
                claim(key, item, origin, mapping.format, mapping.gravity)
        elif mapping.form == "flag":
            flags.extend([mapping.key, native(value, bools, mapping.format)])
        elif mapping.form == "option":
            options.setdefault(mapping.analysis, {})[mapping.key] = native(value, bools, mapping.format)
        elif mapping.form == "config":
            config_values[mapping.key] = value
        elif mapping.form == "seed":
            step.identity_parts.setdefault("replica", []).append(value)

    for name in ("events", "threads"):
        value = plan.events if name == "events" else plan.threads
        for mapping in qmod.builtin_mappings(master, errand, [step.tag], name):
            apply(mapping, value, f"built-in {name}")
    if tool.settings and style == "none":
        raise HeimdallError(f"a {folder.name} tool has no card for settings", where=f"[tools.{step.tag}].settings",
                       hint="its values are flags or options: give them as its own keys")
    for key, value in tool.settings.items():                                # native settings, as written (V59)
        if value != "default":
            claim(key, value, f"[tools.{step.tag}].settings")
    order = beam_order(plan, errand, folder)               # V62: the card's slots, when it has fixed ones
    for name, found in plan.consumers.items():
        quantity = errand.quantities[name]
        index = plan.values[name]
        origin = f"[quantities.{name}] = {tag_of(quantity, index)}"
        value = quantity.values[index]
        if order and qmod.vocabulary().get(name, {}).get("per_beam") and isinstance(value, list) and len(value) == 2:
            value = [value[i] for i in order]
        for mapping in found:
            if mapping.tag == step.tag and mapping.form == "card":
                if style == "none":
                    raise HeimdallError(f"{folder.name} has no card", where=origin, hint="its values are flags or options")
                own_cards.append((mapping.gravity or 0, name, value if isinstance(value, list) else [value], origin))
            elif mapping.tag == step.tag:
                apply(mapping, value, origin)

    step.identity_parts.update({"flags": flags, "options": options, "config_values": config_values})
    if style in ("append", "render"):
        ext = folder.get("card", "ext", "txt")
        comment = folder.get("card", "comment", "#")
        named = [(card, f"[tools.{step.tag}].card") for card in tool.card]     # the table's, then the point's own
        named += [(card, origin) for _, _, names, origin in sorted(own_cards) for card in names]
        step.card_shared = len(tool.card)
        for card, where in named:
            base = resolve(card, "card", assignment=errand.assignment, folder=errand.folder, where=where)
            if not base.is_file():
                raise HeimdallError("base config not found", where=f"{where}: {base}")
            step.card_base.append(base)
        output_name = (step.outputs[0].path.name if step.outputs          # an export-only step: its table's
                       else Path(tool.output[0]).name if tool.output else "")
        where_footer = f"{folder.name}/tool.toml [card].footer"
        footer_context = {"output_name": output_name, "tag": step.tag,
                          "input": str(step.inputs[0].path) if step.inputs else ""}
        footer = [expand(line, footer_context, where_footer) for line in folder.get("card", "footer", [])
                  if not all(footer_context.get(n, "x") == "" for n in re.findall(r"\{([a-z_]+)\}", line) or ["-"])]
        header = f"{comment} point card for [tools.{step.tag}], point {plan.point.name}, written by heimdall run"
        bases = [b.read_text(encoding="utf-8") for b in step.card_base]
        if style == "append":
            step.card_lines = [header, *lines, *footer]
            step.card_point = plan.out / "cards" / f"{step.tag}.point.{ext}"
            step.card_sources = [*(cards.parse(text, rules, b.name) for b, text in zip(step.card_base, bases)),
                                 cards.Source(tuple(entries), sort=True), cards.given(footer, rules, "the runner (the footer)")]
            step.identity_parts["card"] = cards.identity_lines(cards.merge(step.card_sources, rules, step.tag), rules)   # refuses a key twice; inert left out
        else:                                   # render.py writes the whole card: base and values merged
            read = {}                                    # what the bases' comments tell the runner ([card] directives)
            for b, text in zip(step.card_base, bases):
                for _, place in cards.markers(text, rules, b.name):
                    raise HeimdallError(f"a 'heimdall: settings' line says where the point's lines go in a script, and "
                                        f"{folder.name}'s folder writes this card itself", where=place, hint="take it out")
                for name, found in cards.directives(text, rules, b.name).items():
                    if name in read:
                        raise HeimdallError(f"the directive '{name}' is given twice", where=f"{read[name][1]} and {found[1]}")
                    read[name] = found
            ordered = [o for _, o in sorted(zip(entries, overrides), key=lambda pair: cards.stands(pair[0], rules))]
            text = folder.plugin.card(bases, ordered,
                                      {"point": plan.point.name, "tag": step.tag, "output_name": output_name,
                                       "output": str(step.outputs[0].path) if step.outputs else "",
                                       "base_paths": [str(b) for b in step.card_base],
                                       "owned": list(folder.get("card", "owned", [])),       # V61: the folder's data
                                       "render": folder.spec.get("render", {}), "rules": rules,
                                       "directives": {name: value for name, (value, _) in read.items()},
                                       "base_names": [b.name for b in step.card_base]})
            step.card_lines = [*text.rstrip("\n").splitlines(), *footer]      # the final config: no header
            step.identity_parts["card"] = step.card_lines
        step.card_combined = plan.out / "cards" / f"{step.tag}.{ext}"
        owned = {_normal(k) for k in folder.get("card", "owned", [])} if style == "append" else set()
        parse_line = card_parser(folder)
        for base in step.card_base if owned else ():
            for _, line in _cleaned(base, folder):
                key = parse_line(line)
                if key and key[0] in owned:
                    plan.notes.append(f"{base.name} sets {key[2]}, which the runner sets: the card's value is not used")
        _prepare_key(plan, step, errand)
    elif lines:
        raise HeimdallError(f"{folder.name} has no card, but quantities set native keys on it: {', '.join(lines)}",
                       where=f"[tools.{step.tag}]", hint="target an option or a config key instead")

    # a folder's own options hook (rivet: its analyses and their options, V60)
    hook = folder.hook("options")
    if hook is not None:
        given = hook(dict(tool.extra), options, {"tag": step.tag, "bools": bools, "native": native,
                                                 "info_dirs": _info_dirs(folder)})
        step.identity_parts.update(given.get("identity", {}))
        if "config_data" in given:
            step.config_data = given["config_data"]
        step.placeholders = dict(given.get("placeholders", {}))
        step.texts = dict(given.get("texts", {}))
        others = False
        for pattern in folder.get("identity", "files", []):
            for name, values in given.get("identity_values", {}).items():
                for value in values:
                    path = Path(expand(pattern, {**placeholders(), "exe": str(step.exe), name: value}, folder.name))
                    if path.is_file():
                        step.identity_parts.setdefault("files_sha256", {})[portable(path)] = sha256_file(path)
                        step.loads.append(path)
                    else:
                        others = True
        if others:                                     # one of the tool's own: it must look where they are
            step.loads = []
    step.flags = flags                                  # argv after [command] argv (V63)


def beam_class(pdg: int) -> str:
    return "lepton" if abs(int(pdg)) in (11, 12, 13, 14, 15, 16) else "photon" if int(pdg) == 22 else "hadron"


def beam_order(plan: PointPlan, errand, folder: Folder) -> tuple[int, int] | None:
    """V62: how the run's [beam A, beam B] maps onto a card's fixed slots ([beams] slots), or None when
    the card takes them as given. The run's order is named by the point's beam ids (a per-beam quantity
    of PDG ids: `beams`, or beam_a with beam_b), else it is the vocabulary's `unnamed` order."""
    slots = folder.get("beams", "slots")
    if not slots:
        return None
    vocabulary = qmod.vocabulary()
    classes = None
    for name, index in plan.values.items():
        entry = vocabulary.get(name, {})
        value = errand.quantities[name].values[index]
        if entry.get("per_beam") and entry.get("shape") == ["pdg", "pdg"]:
            classes = [beam_class(v) for v in value]
    if classes is None and "beam_a" in plan.values and "beam_b" in plan.values:
        classes = [beam_class(errand.quantities[n].values[plan.values[n]]) for n in ("beam_a", "beam_b")]
    if classes is None:
        classes = next((e["unnamed"] for e in vocabulary.values() if e.get("unnamed")), ["hadron", "lepton"])
    if sorted(classes) != sorted(slots):
        if classes[0] == classes[1]:
            return None                                   # two of a kind (pp): any order is the card's
        raise HeimdallError(f"{folder.name}'s card takes beams as {slots}, and this point's are {classes}",
                       where=f"tool '{folder.name}' [beams] slots")
    first = classes.index(slots[0])
    return (first, 1 - first)


def _prepare_key(plan: PointPlan, step: Step, errand) -> None:
    """[prepare]: a cache entry per card, .cache/<A>/<tool>/<key>/. The key is the final config before seeds
    and the binary, without the lines setting `ignore` keys (the event count, say), so every point, replica and
    rerun with the same physics shares one integration, and a comment in a base card builds nothing again."""
    spec = step.folder.spec.get("prepare")
    if not spec:
        return
    ignore = spec.get("ignore", [])
    if spec.get("key", "card") == "base":        # what is built depends on the base card only (MadGraph)
        rules = step.folder.spec.get("card", {})
        step.card_lines_for_key = [line.strip() for base in step.card_base
                                   for _, line in cards.cleaned(base.read_text(encoding="utf-8"), rules)]
    else:
        step.card_lines_for_key = step.identity_parts["card"]
    pattern = re.compile(r"\s*(?:set\s+)?(" + "|".join(map(re.escape, ignore)) + r")\s*[:=\s]") if ignore else None
    keyed = [line for line in step.card_lines_for_key if not (pattern and pattern.match(line))]
    text = "\n".join([step.folder.name, step.identity_parts.get("exe_sha256", str(step.exe)), *keyed])
    step.prepare_dir = cache_root() / errand.assignment / step.folder.name / hashlib.sha256(text.encode()).hexdigest()[:16]
    step.identity_parts["prepare"] = step.prepare_dir.name
    if step.folder.card_style == "render" and hasattr(step.folder.plugin, "prepare_card"):
        ext = step.folder.get("card", "ext", "txt")
        step.prepare_card = plan.out / "cards" / f"{step.tag}.prepare.{ext}"


def _prepare_argv(plan: PointPlan, step: Step) -> None:
    """The prepare command, run in the cache entry: for chain steps and export-only ones alike."""
    if step.prepare_dir is None:
        return
    context = {**placeholders(), "exe": str(step.exe), "card": str(step.card_combined or ""),
               "prepared": str(step.prepare_dir), "out": str(plan.out),
               "prepare_card": str(step.prepare_card or step.card_combined or "")}
    argv = []
    for template in step.folder.spec["prepare"].get("argv", []):
        piece = expand(template, context, f"{step.folder.name}/tool.toml [prepare].argv")
        argv.extend(piece if isinstance(piece, list) else [piece] if piece != "" else [])
    step.prepare_argv = argv


def _info_dirs(folder: Folder) -> list[Path]:
    dirs = [Path(expand(d, placeholders(), folder.name)) for d in folder.get("checks", "info_dirs", [])]
    command = folder.get("checks", "info_dirs_command")
    if command:
        key = " ".join(command)
        if key not in _OUTPUTS:
            try:
                _OUTPUTS[key] = subprocess.run(command, capture_output=True, text=True, timeout=30, encoding="utf-8").stdout.strip()
            except (OSError, subprocess.SubprocessError):
                _OUTPUTS[key] = ""
        dirs += [Path(d) for d in _OUTPUTS[key].split(":") if d]
    return dirs


def _config(plan: PointPlan, step: Step, errand) -> None:
    """A folder with [tool] config_file (exec, module): its table's config and the consumed values, as
    config/<tag>.toml (its first argument, and in the context file), for every rendered tool (doc:programs)."""
    tool, folder = step.tool, step.folder
    if not folder.get("tool", "config_file"):
        return
    data = dict(tool.config or {})
    consumed = {k: v for k, v in step.identity_parts.get("config_values", {}).items()}
    quantities_table = {k: v for k, v in consumed.items() if k in errand.quantities}
    for key, value in consumed.items():
        if key not in errand.quantities:
            target = data
            *head, last = key.split(".")
            for part in head:
                target = target.setdefault(part, {})
            target[last] = value
    if quantities_table:
        data["quantities"] = quantities_table
    if data or tool.config is not None or folder.get("tool", "config_always"):   # a kit program always takes one
        step.config_path = plan.out / "config" / f"{step.tag}.toml"
        step.config_data = data
        step.identity_parts["config"] = tomli_w.dumps(data)


def _argv(plan: PointPlan, step: Step, errand) -> None:
    folder, tool = step.folder, step.tool
    context: dict[str, Any] = {
        **placeholders(), "out": str(plan.out), "res": str(plan.res), "exe": str(step.exe),
        "threads": plan.threads, "events": plan.events,
        "input": str(step.inputs[0].path) if step.inputs else "",
        "inputs": [str(p) for i in step.inputs for p in (i.paths if i.kind == "points" else [i.path])],
        "named_inputs": [f"{n}={p}" for i in step.inputs if i.kind == "points" for n, p in zip(i.names, i.paths)],
        "input_sidecar": _upstream_sidecar(plan, step),
        "output_name": step.outputs[0].path.name if step.outputs else "",
        "prepared": str(step.prepare_dir or ""),
        "seed": "{seed}",                      # filled in by finalise: seeds derive from the identity
        "output": str(step.outputs[0].path) if step.outputs else "",
        "outputs": _outputs_argument(step, plan.deal),
        "display_every": max(100, plan.events // 1000),      # [command] display: a progress line per ~1000th
        # a product's partial; an output that is no product (a merge's intermediate, design 22) is written in place
        "partial:": {"output": str(step.products[0][1]) if step.products else
                     str(step.outputs[0].path) if step.outputs else ""},
        "in:": {i.name: str(i.path) for i in step.inputs},
        "file:": {name: str(i.path) for name, i in plan.interfaces.items() if i.kind in ("fifo", "file")},
        "q:": {name: str(errand.quantities[name].values[i]) for name, i in plan.values.items()},
        "cards": [str(p) for p in step.card_base] + ([str(step.card_point)] if step.card_point else []),
        "card": str(step.card_combined or ""),
        "context": str(plan.out / CONTEXT_FILE),             # the context file (doc:connections); also $HEIMDALL_CONTEXT
        "context:": {f"{tag}.{key}": value for tag, table in plan.context_tools.items() for key, value in table.items()},
        **step.placeholders,
        **plan.context,
    }
    if folder.get("tool", "category") == MERGER:       # a merger's inputs are its shards: {shards} (design 22 P2)
        context["shards"] = context["inputs"]
    # every option the tool folder declares is a placeholder too: its value, or empty when unset
    for key, rule in folder.spec.get("options", {}).items():
        if key in context:
            continue
        if rule.get("kind") == "flag":                 # { kind = "flag", flag = "-e", default = true }
            context[key] = [rule["flag"]] if tool.extra.get(key, rule.get("default", False)) else []
            continue
        value = tool.extra.get(key, [] if rule.get("kind") == "list" else "")
        context[key] = [str(v) for v in value] if isinstance(value, list) else str(value)

    if folder.get("tool", "config_file"):
        context["config"] = str(step.config_path) if step.config_path else ""
        context["arguments"] = [expand(str(a), context, f"[tools.{step.tag}].arguments") for a in tool.arguments]
        context["arguments"] = [x for a in context["arguments"] for x in (a if isinstance(a, list) else [a])]

    argv: list[str] = []
    for template in folder.get("command", "argv", ["{exe}"]):
        piece = expand(template, context, f"{folder.name}/tool.toml [command].argv")
        if isinstance(piece, list):
            argv.extend(piece)
        elif piece != "":
            argv.append(piece)
    argv.extend(step.flags)
    step.argv = argv
    step.env = {k: expand(v, context, f"{folder.name}/tool.toml [command].env")
                for k, v in folder.get("command", "env", {}).items()}
    if folder.get("command", "cwd"):                  # Whizard generates where its library and grids are
        step.cwd = Path(expand(folder.get("command", "cwd"), context, f"{folder.name}/tool.toml [command].cwd"))
    if folder.get("outputs", "written") == "requested":
        step.sidecar_written = plan.events          # it always makes what it is asked for, or fails
    step.identity_parts["argv"] = [a.replace(str(plan.out), "{out}").replace(str(plan.res), "{res}") for a in argv]
    # [command] display: what changes only how the tool prints its progress, after the identity took the argv,
    # so a point that ran without it is the same point (Sherpa's BATCH_MODE, V156)
    for template in folder.get("command", "display", []):
        piece = expand(template, context, f"{folder.name}/tool.toml [command].display")
        step.argv.extend(piece if isinstance(piece, list) else [piece] if piece != "" else [])

    # the count check: a consumer of events reads its count back and compares it with the producer's sidecar
    consumes = tool.consumes_events if tool.consumes_events is not None else folder.get("tool", "consumes_events", False)
    reader = folder.get("outputs", "event_count")
    if consumes and reader and step.products and step.inputs:
        producer = plan.rendered.get(step.inputs[0].producer)
        if producer is not None and producer.sidecar is not None:
            key = str(step.inputs[0].path) if step.inputs[0].name in plan.deal else None   # a copy: its share
            step.count_check = (step.products[0][1], producer.sidecar, reader, key)
    elif tool.merges and step.products and step.inputs:     # a copies' merge (design 22 P6): the copied tool's count
        copy = plan.rendered.get(step.inputs[0].producer)    # of the merged product is every share's, the producer's
        reader = copy.folder.get("outputs", "event_count") if copy is not None else None
        producer = plan.rendered.get(copy.inputs[0].producer) if copy is not None and copy.inputs else None
        if reader and producer is not None and producer.sidecar is not None:
            step.count_check = (step.products[0][1], producer.sidecar, reader, None)


def _outputs_argument(step: Step, deal: dict[str, str]) -> str:
    """`{outputs}`: every output, comma-separated; the members of a deal group joined by `+`
    (App_Pythia sends each event to one member of a group, and to every group)."""
    items: list[str] = []
    at: dict[str, int] = {}
    for interface in step.outputs:
        if set(str(interface.path)) & {",", "+"}:
            raise HeimdallError(f"an output path of [tools.{step.tag}] contains ',' or '+', which separate its outputs",
                           where=str(interface.path),
                           hint="rename what puts it there: the errand's name or serial, a configuration, a quantity tag, "
                                "or $HEIMDALL_RECORDS")
        group = deal.get(interface.name)
        if group is not None and group in at:
            items[at[group]] += "+" + str(interface.path)
            continue
        if group is not None:
            at[group] = len(items)
        items.append(str(interface.path))
    return ",".join(items)


def _upstream_sidecar(plan: PointPlan, step: Step) -> str:
    """The first input's producer sidecar, when it is written before this step starts: a file from
    an earlier group. In one group (a FIFO) it appears only after the stream ends."""
    if not step.inputs or not step.inputs[0].producer:
        return ""
    producer = plan.rendered.get(step.inputs[0].producer)
    if producer is None or producer.sidecar is None or producer.group >= step.group:
        return ""
    return str(producer.sidecar)


def finalise(plan: PointPlan, seed: int) -> None:
    """Write the seed lines into every generator card, and collect the files to write."""
    plan.seed = seed
    seeds = [seed + i for i in range(plan.threads)]
    for step in plan.rendered.values():
        step.argv = [a.replace("{seed}", str(seed)) for a in step.argv]
        if step.card_combined is None:
            continue
        prepared = str(step.prepare_dir or "")
        lines = [line.replace("{seed}", str(seed)).replace("{prepared}", prepared) for line in step.card_lines]
        seeding = []
        if step.folder.get("card", "seed", []):
            context = {"seed": seed, "seeds": seeds}
            seeding = [expand(line, context, step.folder.name) for line in step.folder.get("card", "seed", [])]
            if plan.threads > 1:
                seeding += [expand(line, context, step.folder.name) for line in step.folder.get("card", "seed_parallel", [])]
        point_text = "\n".join(lines + seeding) + "\n"
        if step.card_point is None:                # style "render": the card is whole already
            plan.writes[step.card_combined] = point_text
            if step.prepare_card is not None:
                plan.writes[step.prepare_card] = step.folder.plugin.prepare_card(
                    lines + seeding, [b.read_text(encoding="utf-8") for b in step.card_base],
                    {"prepared": prepared, "base_paths": [str(b) for b in step.card_base], "tag": step.tag,
                     "rules": step.folder.spec.get("card", {})})
            continue
        rules = step.folder.spec.get("card", {})
        merged = cards.merge([*step.card_sources, cards.given(seeding, rules, "the runner (the seed)")], rules)
        step.card_final = (cards.final(merged, rules), merged.overrode)
        final = [e.line.replace("{seed}", str(seed)).replace("{prepared}", prepared) for e in step.card_final[0]]
        plan.writes[step.card_combined] = "\n".join(final) + "\n"
        if rules.get("order") == "free":           # what each setting is, where from and what it overrode
            plan.writes[step.card_combined.with_suffix(".json")] = json.dumps(cards.sidecar(merged, rules), indent=1) + "\n"
        plan.writes[step.card_point] = point_text
    for step in plan.rendered.values():
        if step.config_path is not None:
            plan.writes[step.config_path] = tomli_w.dumps(step.config_data or {})


def _normal(key: str) -> str:
    return "".join(key.split()).lower()


def card_parser(folder: Folder):
    """A function line → (normal key, value, key as written) or None, by the folder's grammar (cards.grammar)."""
    read = cards.grammar(folder.spec.get("card", {}))

    def parse(line: str):
        parsed = read(line)
        return (_normal(parsed[0]), parsed[1], parsed[0]) if parsed else None
    return parse


def _cleaned(base: Path, folder: Folder):
    """(line number, line) of a base card's settings: no blank lines or comments (cards.cleaned, V54)."""
    return cards.cleaned(base.read_text(encoding="utf-8"), folder.spec.get("card", {}))
