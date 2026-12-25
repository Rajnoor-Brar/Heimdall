"""Quantities: the master TOML, static values, and who consumes what (rank 1).

doc:errand-file, doc:sweeps. A quantity renders nothing by itself. It reaches a tool
through a mapping:
  * from the master TOML, by tool type: [quantities.<tool>.compatible_quantities].<q>;
  * or from the quantity's own `key` table ({<tag or tool> = key});
  * or explicitly through `target` = "<tag>", "<tag>/<analysis>" (a Rivet analysis option) or
    "<tag>/seed" (a replica: it only changes the seed) or "<tag>/card" (a point's own cards, after the table's).

A quantity that is active (swept, or given a static value) and reaches no tool is an error (rule
C7), because a value that changes a directory name and nothing else is the silent failure v1 kept
finding.
"""

from __future__ import annotations

import copy
import functools
import tomllib
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, NamedTuple

from core.primitives import plugins, values
from . import schema
from core.primitives.errors import HeimdallError, did_you_mean
from core.primitives.paths import heimdall_root, resolve, tool_chains

@functools.cache
def shipped_vocabulary() -> dict:
    """framework/schemas/quantities.toml: what each quantity name means, for every tool (V58)."""
    path = heimdall_root() / "framework" / "schemas" / "quantities.toml"
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise HeimdallError(f"cannot read the quantity vocabulary: {error}", where=str(path)) from None


#: What a folder's quantities.toml entry may say to declare a name the vocabulary lacks.
DECLARING = ("shape", "unit", "doc", "per_beam", "unnamed", "label")
_VOCABULARY: tuple[dict, dict] | None = None             # (the chains it was made from, the vocabulary)


def vocabulary() -> dict:
    """The vocabulary: Heimdall's names, and the ones a tool folder declares (an entry of its
    quantities.toml with a `shape`, for a name Heimdall's lacks: a study's own word, mapped by its own
    tool). A declared name then binds as any: [quantities.<name>] needs no key or target."""
    global _VOCABULARY
    chains = tool_chains()
    if _VOCABULARY is None or _VOCABULARY[0] is not chains:
        _VOCABULARY = (chains, _declared(chains))
    return _VOCABULARY[1]


def _declared(chains: dict) -> dict:
    shipped = shipped_vocabulary()
    out, where = dict(shipped), {}
    for name, chain in sorted(chains.items()):
        for _, folder in reversed(chain):
            path = folder / "quantities.toml"
            if not path.is_file():
                continue
            for key, entry in _read(path).items():
                if not isinstance(entry, dict) or "shape" not in entry:
                    continue
                declared = {k: entry[k] for k in DECLARING if k in entry}
                if key in shipped:
                    raise HeimdallError(f"{name} declares '{key}', which Heimdall's vocabulary has", where=str(path),
                                   hint="map it without shape, unit, label and doc: its meaning is the vocabulary's")
                _check_shape_text(declared["shape"], f"{path}: {key}.shape")
                if key in where and {k: v for k, v in out[key].items() if k != "declared"} != declared:
                    raise HeimdallError(f"'{key}' is declared twice, differently", where=str(path), hint=f"and in {where[key]}")
                out[key], where[key] = {**declared, "declared": str(path)}, path
    return out


#: The built-in quantities: the runner provides them, and they need no consumer (doc:sweeps).
BUILTIN = tuple(name for name, entry in shipped_vocabulary().items() if entry.get("builtin"))


class Override(NamedTuple):
    """One value a tool receives, and who asked. A NamedTuple, so it unpacks either way (L26)."""
    key: str
    value: Any
    origin: str


@dataclass(frozen=True)
class Mapping:
    """How one quantity reaches one tool."""
    tag: str
    form: str            # key | keys | flag | config | option | seed | card
    key: Any = None      # the native key(s), flag, config key or option name
    format: str = ""
    analysis: str = ""   # for form = option
    check: str = ""      # a provider check on the value (C10), e.g. "lhapdf"
    gravity: int | None = None   # where its card lines stand, the quantity's own; None: what the tool says of each


def _read(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise HeimdallError(f"not valid TOML: {error}", where=str(path)) from None


_MASTER: tuple[dict, dict] | None = None              # (the chains it was made from, the master)


def _folders_master() -> dict:
    """Every tool folder's quantities.toml, as one master: {quantities: {<tool>: {compatible_quantities}}}.
    A folder maps only names the vocabulary has (V58); a nearer folder's over the one it extends."""
    global _MASTER
    chains = tool_chains()
    if _MASTER is None or _MASTER[0] is not chains:
        _MASTER = (chains, _master_of())
    return _MASTER[1]


def _master_of() -> dict:
    master: dict = {"quantities": {}}
    known = vocabulary()
    for name, chain in sorted(tool_chains().items()):
        table: dict = {}
        for _, folder in reversed(chain):                 # the extended folder's, then the nearer's over it
            path = folder / "quantities.toml"
            if not path.is_file():
                continue
            mapped = _read(path)
            unknown = [key for key in mapped if key not in known]
            if unknown:
                raise HeimdallError(f"{name} maps {', '.join(unknown)}, which the vocabulary does not have",
                               where=str(path), hint="add it to framework/schemas/quantities.toml, with its shape")
            table.update(mapped)
        if table:
            master["quantities"][name] = {"compatible_quantities": table}
    return master


def load_master(assignment: str, master_toml: str | None, folder: Path | None = None) -> dict:
    """The tool folders' mappings (framework/standard/tools/<tool>/quantities.toml), overlaid key by key by the assignment's
    master if [file].master names one ([quantities.<tool>.compatible_quantities], as before), a bare name beside
    the errand file (`folder`)."""
    master = copy.deepcopy(_folders_master())
    read = _read
    if master_toml:
        overlay_path = resolve(master_toml, "master", assignment=assignment, folder=folder, where="[file].master")
        if not overlay_path.exists():
            raise HeimdallError("the assignment's master TOML does not exist", where=str(overlay_path))
        overlay = read(overlay_path)
        for tool, table in overlay.get("quantities", {}).items():
            target = master.setdefault("quantities", {}).setdefault(tool, {}).setdefault("compatible_quantities", {})
            target.update(table.get("compatible_quantities", {}))
    return master


def compatible(master: dict, tool_type: str) -> dict:
    return master.get("quantities", {}).get(tool_type, {}).get("compatible_quantities", {})


def select(quantity, selector: Any, where: str) -> int:
    """A fixed value or a listed row's selector → a value index (values.one): a tag, #N, an exact value, or a spec of
    one value."""
    return values.one(quantity, selector, where)


def static_values(errand, configuration) -> dict[str, int]:
    """quantity → value index for every fixed value (each quantity's own, then the configuration's). A drawing's (a
    plot document's, no chain) leaves out a fixed quantity it keeps no [quantities] table for: one no point varies."""
    out = {}
    for name, selector in configuration.fixed.items():
        if name not in errand.quantities and not hasattr(configuration, "chain"):
            continue                                    # a configuration's is refused at load: config._configuration
        out[name] = select(errand.quantities[name], selector, f"{errand.path}: {schema.key_path('cfgs', configuration.key, 'fixed.' + name)}")
    return out


def card_tool(quantity) -> str:
    """The tool a quantity gives cards to (`to = { "pythia/card" = true }`), else "": with a key in place of true, it is
    an option of an analysis called card."""
    keyed = quantity.key if isinstance(quantity.key, dict) else {}
    return next((tag for tag, _, rest in (t.partition("/") for t in quantity.target) if rest == "card" and tag not in keyed), "")


def mappings(errand, master: dict, name: str, tags: list[str], configured: set = frozenset()) -> list[Mapping]:
    """Every way quantity `name` reaches the tools `tags` of this configuration, each with the quantity's gravity for
    that tool: its table's name over its folder's. `configured`: the tags whose folder writes a config file
    ([tool] config_file: custom, module), where a target lands as a config key."""
    found, given = _reached(errand, master, name, tags, configured), errand.quantities[name].gravity
    if given is None:
        return found
    return [replace(m, gravity=given.get(m.tag, given.get(errand.tools[m.tag].uses)) if isinstance(given, dict) else given)
            for m in found]


def check_gravity(errand, master: dict, name: str, tags: list[str], configured: set = frozenset(),
                  apart: set = frozenset()) -> None:
    """A gravity orders a card's lines, so its quantity (one field of it, a compound one's) writes one in some tool table.
    `apart`: the quantities whose value the runner takes for itself, the tool chosen, the events and the threads."""
    quantity = errand.quantities[name]
    if quantity.gravity is None or any(m.form in ("key", "keys", "card") for field in quantity.fields or [name] if field not in apart
                                       for m in mappings(errand, master, field, tags, configured)):
        return
    where = f"{errand.path}: [quantities.{name}].gravity"
    if name in BUILTIN:
        raise HeimdallError(f"a quantity's gravity does not move {name}: the runner writes its line", where=where,
                            hint="leave it out; [card.gravity] in the work dir's tools/<tool>/tool.toml places a setting by its name")
    raise HeimdallError("gravity orders a card's lines, and this quantity writes none", where=where, hint="leave it out")


def _reached(errand, master: dict, name: str, tags: list[str], configured: set) -> list[Mapping]:
    quantity = errand.quantities[name]
    out: list[Mapping] = []
    if quantity.target:
        for target in quantity.target:
            tag, _, rest = target.partition("/")
            if tag not in errand.tools:
                raise HeimdallError(f"target '{target}' names no tool table", where=f"{errand.path}: [quantities.{name}].target",
                               hint=did_you_mean(tag, errand.tools))
            if tag not in tags:
                continue
            tool = errand.tools[tag]
            key = quantity.key.get(tag, quantity.key.get(tool.uses)) if isinstance(quantity.key, dict) else quantity.key
            if rest == "seed":
                out.append(Mapping(tag, "seed"))
            elif rest == "card" and not key:
                out.append(Mapping(tag, "card"))
            elif rest:
                if not key:
                    raise HeimdallError(f"target '{target}' is an analysis option: give its name in key",
                                   where=f"{errand.path}: [quantities.{name}]")
                out.append(Mapping(tag, "option", key, quantity.format, analysis=rest))
            elif tag in configured:
                out.append(Mapping(tag, "config", key or name, quantity.format))
            elif key:
                out.append(Mapping(tag, "key", key, quantity.format))
            elif name in compatible(master, tool.uses):
                out.append(_from_master(tag, compatible(master, tool.uses)[name], f"master: {tool.uses}.{name}"))
            else:
                raise HeimdallError(f"target '{target}': no key, and the master has no mapping of '{name}' for {tool.uses}",
                               where=f"{errand.path}: [quantities.{name}]", hint="give key = \"<native key>\"")
        return out
    if isinstance(quantity.key, str):
        raise HeimdallError("a string key needs a target", where=f"{errand.path}: [quantities.{name}].key",
                       hint="write key = { <tool or its table's name> = \"...\" }, or add target = \"<name>\"")
    for tag in tags:
        tool = errand.tools[tag]
        if isinstance(quantity.key, dict) and (tag in quantity.key or tool.uses in quantity.key):
            out.append(Mapping(tag, "key", quantity.key.get(tag, quantity.key.get(tool.uses)), quantity.format))
        elif name in compatible(master, tool.uses):
            out.append(_from_master(tag, compatible(master, tool.uses)[name], f"master: {tool.uses}.{name}"))
        elif name in tool.consumes:
            out.append(Mapping(tag, "config", name, quantity.format))
    return out


def _from_master(tag: str, entry: dict, where: str) -> Mapping:
    """A folder's (or a master's) mapping: a card key, several, a flag, or a key of an exec or module tool's
    config (`config = "cuts.window"`, dotted keys nest). A folder that renders its card maps plain keys and
    applies them in its render.py."""
    forms = [f for f in ("key", "keys", "flag", "config") if f in entry]
    if len(forms) != 1:
        raise HeimdallError("a master mapping takes exactly one of key, keys, flag, config", where=where)
    return Mapping(tag, forms[0], entry[forms[0]], entry.get("format", ""), check=entry.get("check", ""))


def builtin_mappings(master: dict, errand, tags: list[str], name: str) -> list[Mapping]:
    """events/threads reach a tool only through the master (they need no consumer)."""
    return [_from_master(tag, compatible(master, errand.tools[tag].uses)[name], f"master: {errand.tools[tag].uses}.{name}")
            for tag in tags if name in compatible(master, errand.tools[tag].uses)]


def consumer_table(errand, master: dict, active: list[str], tags: list[str],
                   alternatives: list[str] = (), configured: set = frozenset(), varied: frozenset = frozenset(),
                   point: str = "", together: dict | None = None) -> dict[str, list[Mapping]]:
    """quantity → mappings, and rule C7: an active quantity must reach at least one tool.

    In a chain that chooses a tool by a quantity (`"@generator"`, V19), a fixed value that only another
    alternative consumes (Sherpa's BEAMS, say, on a Herwig point) is accepted with no mapping here:
    it reaches a tool in this configuration, just not in this point's chain. A varied one is refused
    (V151): the points it makes would differ only by their seeds, unless another quantity varied with it
    (`together`: its entangled group, a compound's fields, V180) reaches one of this point's tools: each
    generator its own field of one switch."""
    table = {}
    for name in active:
        found = mappings(errand, master, name, tags, configured)
        if not found and alternatives and mappings(errand, master, name, list(alternatives), configured):
            read_with = [o for o in (together or {}).get(name, ()) if o != name and o in active
                         and mappings(errand, master, o, tags, configured)]
            if name in varied and not read_with:
                raise HeimdallError(f"{point}: [quantities.{name}] is varied, but no tool of this point reads it "
                               f"({', '.join(tags)}): its points would differ only by their seeds",
                               where=f"{errand.path}: [quantities.{name}]",
                               hint=f"write points as a sum, {name} only in the terms whose tools read it (points = "
                                    "[{ … }, { … }], docs/stable/guide/sweeps.md), or vary it in a configuration of its own")
            table[name] = []
            continue
        if not found:
            raise HeimdallError(f"[quantities.{name}] is set but no tool in this chain consumes it",
                           where=f"{errand.path}: [quantities.{name}]",
                           hint=f"tools here: {', '.join(tags)}. Give it a `to` (v2: a target or key), a master mapping, "
                                "or drop it: a value that changes nothing is refused (see C7)")
        table[name] = found
    return table


# ── shapes: a vocabulary quantity's values (V58) ─────────────────────────────────────────────

def _fits(value, shape) -> bool:
    if isinstance(shape, list):
        return isinstance(value, list) and len(value) == len(shape) and all(_fits(v, s) for v, s in zip(value, shape))
    for kind in shape.split("|"):
        if isinstance(value, bool):
            if kind == "bool":
                return True
            continue
        if kind == "float" and isinstance(value, (int, float)):
            return True
        if kind == "int" and isinstance(value, int):
            return True
        if kind == "pdg" and isinstance(value, int) and value != 0:
            return True
        if kind == "str" and isinstance(value, str):
            return True
    return False


def _check_shape_text(shape, where: str) -> None:
    kinds = {"float", "int", "pdg", "str", "bool"}
    parts = shape if isinstance(shape, list) else [shape]
    for part in parts:
        if not isinstance(part, str) or not set(part.split("|")) <= kinds:
            raise HeimdallError(f"shape {shape!r} is not one", where=where,
                           hint='"float", "int", "pdg", "str" or "bool", several joined by "|", or a list of them')


def _shape_text(shape) -> str:
    names = {"float": "a number", "int": "an integer", "pdg": "a PDG id", "str": "a string", "bool": "true or false"}
    if isinstance(shape, list):
        return f"a list of {len(shape)}: [{', '.join(_shape_text(s) for s in shape)}]"
    return " or ".join(names[k] for k in shape.split("|"))


def check_shapes(quantity, where: str) -> None:
    """A quantity the vocabulary names takes values of its shape (V58): `energies = [[275, 18]]`, not
    `[275, 18]` or `[[275]]`. A quantity of the user's own may state its shape (`shape = "pdg"`, V76),
    in the same grammar; else it is unchecked."""
    entry = vocabulary().get(quantity.name)
    if quantity.shape:
        if entry is not None and quantity.shape != entry["shape"]:
            raise HeimdallError(f"[quantities.{quantity.name}] says shape = {quantity.shape!r}; the vocabulary's is "
                           f"{entry['shape']!r}", where=where, hint="leave it out: a vocabulary quantity's shape is its own")
        _check_shape_text(quantity.shape, f"{where}.shape")
        entry = {"shape": quantity.shape}
    if entry is None:
        return
    for place, value in enumerate(quantity.values, start=1):
        if not _fits(value, entry["shape"]):
            unit = f" in {entry['unit']}" if entry.get("unit") else ""
            raise HeimdallError(f"[quantities.{quantity.name}] value {place} is {value!r}, not {_shape_text(entry['shape'])}{unit}",
                           where=where, hint=entry.get("doc", ""))


def quantity_label(quantity, *, axis: bool = False) -> str:
    """What a reader sees for a quantity (V539, V540): its own `label`, else the vocabulary's for its name (a derived
    axis's is its own, built from its source's: derived.axes), else its name. On an axis (`axis`), `label [unit]` when
    the vocabulary gives a unit the label does not hold. A pseudo-quantity (@run, @mark, …) is its name."""
    name = quantity.name
    if name.startswith("@"):
        return name
    entry = vocabulary().get(name) or {}
    label = quantity.label or entry.get("label") or name
    unit = entry.get("unit")
    return f"{label} [{unit}]" if axis and unit and unit not in label else label


# ── providers: things a value needs installed (doc:tool-contract, category 1) ─────────────────────────────

def _provider(name: str):
    """<name>/provider.py (V60): a provider's checks, loaded by name, from the nearest folder that has one."""
    path = next((d / "provider.py" for _, d in tool_chains().get(name, []) if (d / "provider.py").is_file()), None)
    if path is None:
        raise HeimdallError(f"no provider '{name}': no {name}/provider.py on the tool search path (heimdall tools)")
    return plugins.load(path, "provider")


def check_provider(kind: str, value, where: str):
    """Refuse at plan time a value whose provider is missing (C10): `check = "<provider>:<form>"` in a tool
    folder's quantities.toml, e.g. "lhapdf:pythia" (framework/standard/tools/lhapdf/provider.py). Returns the value as
    that tool writes it: the provider's spelling of it (V152), else the value given."""
    provider, _, form = kind.partition(":")
    if not form:
        raise HeimdallError(f"a provider check is '<provider>:<form>', not '{kind}'", where=where)
    written = _provider(provider).check(form, value, where)
    return value if written is None else written
