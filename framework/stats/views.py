"""Stats' views, the catalogue (round 44 P4, R42 § The catalogue, V560): framework/schemas/views.toml read and chosen.

`catalogue()` is every view, each a `View`. A set's `views = [...]` chooses among them (`chosen`): a plain list
replaces the defaults (each view whose `on` is not false), `"+id"` and `"-id"` add to them and take from them, and
`"+metric:<metric>:<quantity>"` declares a `metric` view. An unknown id is refused as the set is read (`check`). A view
chosen whose analyses were not computed, or whose condition fails (`"varied >= 3"`, `"categories >= 2"`, `"flagged"`), is left out with why,
never an error. Reads tomllib alone: no runner module but its errors."""

from __future__ import annotations

import functools
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from core.primitives.errors import HeimdallError, did_you_mean

PLACES = ("S", "H", "R", "E", "P")                    # the summary, the web page alone, the report, the explorer, plot
SPLITS = ("none", "pair", "quantity", "observable", "matrix", "metric")
KEYS = ("title", "reads", "on", "where", "split", "kind", "composition", "doc")
DECLARED = "metric"
WORDS = {"varied": "quantities varied", "categories": "categories with costs"}      # a condition's fact, said


@dataclass(frozen=True)
class View:
    id: str
    title: str
    reads: tuple
    on: object                                         # True, False, or a condition
    where: tuple
    split: str
    kind: str
    composition: dict = field(hash=False)              # composition and its forms, as plot/figures/forms/compose takes
    doc: str = ""
    declared: tuple = ()                               # a metric view's (metric, quantity)


def _path() -> Path:
    return Path(__file__).resolve().parents[1] / "schemas" / "views.toml"


@functools.cache
def catalogue() -> dict[str, View]:
    """Every view of views.toml, in its order."""
    raw = tomllib.loads(_path().read_text(encoding="utf-8"))["views"]
    out = {}
    for name, entry in raw.items():
        missing = [k for k in KEYS if k not in entry]
        if missing:
            raise HeimdallError(f"views.toml: [views.{name}] lacks {', '.join(missing)}", where=str(_path()))
        composition = {k: v for k, v in entry.items() if k not in KEYS or k == "composition"}
        out[name] = View(name, entry["title"], tuple(entry["reads"]), entry["on"], tuple(entry["where"]), entry["split"],
                         entry["kind"], composition, entry["doc"])
    return out


def _metric(word: str, where: str) -> View:
    """A declared metric view, "metric:<metric>:<quantity>"."""
    from .metrics import REGISTRY
    parts = word.split(":")
    if len(parts) != 3 or not all(parts):
        raise HeimdallError(f"{where} names '{word}': a metric view is declared as \"+metric:<metric>:<quantity>\"",
                            where=where)
    if parts[1] not in REGISTRY:
        raise HeimdallError(f"{where} names '{word}': no metric '{parts[1]}'", where=where,
                            hint=did_you_mean(parts[1], REGISTRY) or "heimdall utils explain ranking")
    base = catalogue()[DECLARED]
    return View(word, f"{parts[1]} over {parts[2]}", base.reads, True, base.where, base.split, base.kind,
                base.composition, base.doc, (parts[1], parts[2]))


def edits(given, where: str) -> tuple[list[str] | None, list[str], list[str]]:
    """A set's `views` read: (the plain list or None, the ids added, the ids taken); each id checked."""
    if not isinstance(given, (list, tuple)) or not all(isinstance(v, str) and v.strip("+-") for v in given):
        raise HeimdallError(f"{where} is a list of view ids: [\"duet\", \"strata\"], or [\"+distribution\", \"-pareto\"]",
                            where=where)
    signed = [v for v in given if v[0] in "+-"]
    if signed and len(signed) != len(given):
        raise HeimdallError(f"{where} mixes view ids with +id and -id", where=where,
                            hint="a plain list replaces the defaults; +id and -id edit them")
    known = catalogue()
    for v in given:
        name = v.lstrip("+-")
        if name.startswith(f"{DECLARED}:"):
            if v.startswith("-"):
                raise HeimdallError(f"{where} takes '{v}': a declared view is only added", where=where)
            _metric(name, where)
        elif name == DECLARED:
            raise HeimdallError(f"{where} names '{DECLARED}' alone: it is declared as \"+metric:<metric>:<quantity>\"",
                                where=where)
        elif name not in known:
            raise HeimdallError(f"{where} names '{name}', which is no view", where=where,
                                hint=did_you_mean(name, list(known)) or f"the views: {', '.join(known)}")
    if signed:
        return None, [v[1:] for v in signed if v[0] == "+"], [v[1:] for v in signed if v[0] == "-"]
    return list(given), [], []


def check(given, where: str) -> None:
    """A set's `views`, refused naming the key when it names a view that does not exist."""
    edits(given, where)


def condition(on, facts: dict) -> str:
    """Why a view's `on` fails on `facts` ({"varied": n, "categories": n, "flagged": bool; a fact None or absent when
    not yet known}), "" when it holds."""
    if on is True or on == "declared":
        return ""
    if on == "flagged":
        return "" if facts.get("flagged") or facts.get("flagged") is None else "no point is flagged by the ensemble"
    if isinstance(on, str) and " >= " in on:                      # "varied >= 3", "categories >= 2"
        fact, need = on.split(" >= ")
        have = facts.get(fact)
        if have is None:                                         # not known before measuring
            return ""
        return "" if have >= int(need) else f"{have} {WORDS.get(fact, fact)}: it needs {need}"
    return "off by default"


def chosen(given, computed: dict, facts: dict, where: str = "views") -> list[tuple[View, str]]:
    """Each view a set considers, with why it is left out ("" when drawn): the defaults (`on` not false, `declared`
    only as declared) or the set's `views` (`given`, None for the defaults). `computed`: {analysis: "" if computed, else
    why not}, as the analyses' `chosen` says it."""
    known = catalogue()
    plain, added, taken = edits(given, where) if given is not None else (None, [], [])
    if plain is not None:
        names, asked = plain, set(plain)
    else:
        names = [n for n, v in known.items() if v.on is not False and v.on != "declared"]
        names = [n for n in names if n not in taken] + [n for n in added if n not in names]
        asked = set(added)
    out = []
    for name in names:
        view = _metric(name, where) if name.startswith(f"{DECLARED}:") else known[name]
        lacking = [a for a in view.reads if computed.get(a, "not computed")]
        if lacking:
            a = lacking[0]
            out.append((view, f"{a} was not computed: {computed.get(a) or 'not computed'}"))
            continue
        why = "" if (name in asked and view.on is False) else condition(view.on, facts)
        out.append((view, why))
    return out
