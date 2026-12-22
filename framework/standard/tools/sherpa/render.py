"""framework/standard/tools/sherpa/render.py — Sherpa's point card: the base YAML deep-merged with the point's
values, written whole (doc:tool-contract, L12).

Sherpa's card is a tree, so "base plus overrides" is a merge, not v1's append-and-last-wins. A key
names a path into it, `EPA:Q2Max`, and may index a list, `PDF_SET[0]` (Sherpa's lists are per
beam: an override replaces one entry, never appends). The card on disk is the card that ran.

* `MPI_PDF_SET` follows `PDF_SET`: Sherpa's MPI reads its own key and falls back to a compiled
  default that is not installed here (v1, P7-S02). An override of `PDF_SET` moves `MPI_PDF_SET`
  with it when the two agreed before, and a card without `MPI_PDF_SET` gets a copy.
* The plan owns the run control: a base card setting BEAMS, BEAM_ENERGIES, RANDOM_SEED, EVENTS,
  EVENT_OUTPUT or RESULT_DIRECTORY is refused, so a point never silently inherits one.
* The card written is the final config (cards.dump_tree): mappings by sorted key, lists in order, no
  comments. A key twice in one mapping of a base is refused (cards.load_tree).
"""

from __future__ import annotations

import copy
import re
from typing import Any

from core.tools import cards
from runner.errors import HeimdallError

_STEP = re.compile(r"^(?P<name>[^\[\]]+)(?:\[(?P<index>\d+)\])?$")


def merge(base: dict, other: dict) -> dict:
    """Deep merge: a mapping recurses, anything else (a list included) replaces."""
    out = copy.deepcopy(base)
    for key, value in other.items():
        out[key] = merge(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else copy.deepcopy(value)
    return out


def assign(document: dict, path: str, value: Any, origin: str = "") -> None:
    """`EPA:Q2Max = 1` or `PDF_SET[0] = X` inside the tree, making mappings on the way."""
    steps = [s for s in re.split(r"[:.]", path) if s]
    node: Any = document
    for i, step in enumerate(steps):
        match = _STEP.match(step)
        if not match:
            raise HeimdallError(f"'{path}' is not a Sherpa key path", where=origin)
        name, index, last = match["name"], match["index"], i == len(steps) - 1
        if not isinstance(node, dict):                  # an entry a list or a word, where the path goes on by name
            held = "a list" if isinstance(node, list) else f"{node!r}"
            raise HeimdallError(f"'{path}': {':'.join(steps[:i])} is {held} in the card, not a mapping holding {name}",
                                where=origin, hint=f"the base card's {':'.join(steps[:i])} must hold {name}, or the key "
                                                   "must name the entry that does")
        if index is None:
            if last:
                node[name] = value
            else:
                node = node.setdefault(name, {})
                if not isinstance(node, dict):
                    raise HeimdallError(f"'{path}': {name} is not a mapping in the card", where=origin)
            continue
        entries = node.get(name)
        if not isinstance(entries, list) or int(index) >= len(entries):
            raise HeimdallError(f"'{path}': the card has no {name}[{index}]", where=origin,
                           hint=f"{name} must be a list in the base card with an entry {index}")
        if last:
            entries[int(index)] = value
        else:
            node = entries[int(index)]


def card(bases: list[str], overrides: list, context: dict) -> str:
    """The whole card before seeds: the bases merged in order, then the overrides."""
    document: dict = {}
    for text, name in zip(bases, context.get("base_names") or [f"base {i + 1}" for i in range(len(bases))]):
        loaded = cards.load_tree(text, name) or {}
        if not isinstance(loaded, dict):
            raise HeimdallError("a Sherpa base card must be a YAML mapping", where=context.get("tag", "sherpa"))
        owned = [k for k in loaded if k in context["owned"]]
        if owned:
            raise HeimdallError(f"the base card sets {', '.join(owned)}, which the plan owns",
                           where=f"[tools.{context.get('tag', 'sherpa')}].card",
                           hint="beams, energies, seed, events and outputs come from quantities and the runner")
        document = merge(document, loaded)
    for key, value, origin in overrides:               # the runner's Override, unpacked (L26)
        if key == "sqrts":                               # symmetric beams: Sherpa wants each beam's energy
            key, value = "BEAM_ENERGIES", [float(value) / 2, float(value) / 2]
        before = copy.deepcopy(document.get("PDF_SET"))
        assign(document, key, value, origin)
        if key.startswith("PDF_SET"):
            if "MPI_PDF_SET" not in document or document.get("MPI_PDF_SET") == before:
                document["MPI_PDF_SET"] = copy.deepcopy(document["PDF_SET"])
    return cards.dump_tree(document)
