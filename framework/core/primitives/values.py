"""One way to choose a quantity's values (rank 1, doc:sweeps): a set's filters, a configuration's `fixed`, `--points`'
`q=…` and the points grammar all read a value spec here.

A spec is `"all"`, a bundle's name, a tag, a glob of tags, `"!tag"` (or `"!glob"`: left out), a number (a value equal
to it), `"#N"` (the N-th value), or a list of those. Its indices come in the order written, each once; a list of only
exclusions is every other value.
"""

from __future__ import annotations

import fnmatch
import re

from .errors import HeimdallError, did_you_mean

#: The bundle every quantity has: its values in its order. No bundle may take the name.
ALL = "all"


def tag_of(quantity, index: int) -> str:
    if quantity.tags:
        return quantity.tags[index]
    text = re.sub(r"[^A-Za-z0-9.+-]+", "-", str(quantity.values[index])).strip("-")
    return text or f"{quantity.name}{index + 1}"


def label_of(quantity, index: int) -> str:
    return quantity.labels[index] if quantity.labels else tag_of(quantity, index)


def tags(quantity) -> list[str]:
    return [tag_of(quantity, i) for i in range(len(quantity.values))]


def resolve(quantity, spec, where: str, *, said: str = "") -> list[int]:
    """`spec`'s value indices of `quantity`, in the order written. A part naming no value is refused with the tags
    (`said` leads the message: "a set names", by default the quantity's own words)."""
    items = spec if isinstance(spec, list) else [spec]
    named = tags(quantity)
    kept: list[int] = []
    dropped: set[int] = set()
    for item in items:
        negated = isinstance(item, str) and item.startswith("!")
        found = _found(quantity, item[1:] if negated else item, named)
        if not found:
            shown = item[1:] if negated else item
            lead = said or f"[quantities.{quantity.name}]: no value"
            raise HeimdallError(f"{lead} {quantity.name} = {shown!r}, which is no value of it" if said
                                else f"{lead} {shown!r}", where=where,
                                hint=" ".join(filter(None, [did_you_mean(str(shown), named + list(bundles_of(quantity))),
                                                            f"{quantity.name}: {', '.join(named)}"])))
        if negated:
            dropped |= set(found)
        else:
            kept += [i for i in found if i not in kept]
    if not any(not (isinstance(i, str) and i.startswith("!")) for i in items):
        kept = list(range(len(named)))                       # only exclusions: every other value
    return [i for i in kept if i not in dropped]


def one(quantity, spec, where: str, *, said: str = "") -> int:
    """`spec` as exactly one value index: a tag, then `#N`, then an exact value (a fixed value, a listed row), else any
    spec resolving to one value."""
    if isinstance(spec, str):
        if spec in tags(quantity):
            return tags(quantity).index(spec)
        if spec.startswith("#") and spec[1:].isdigit():
            return _numbered(quantity, spec, where)
    for index, value in enumerate(quantity.values):
        if _equal(value, spec):
            return index
    try:
        found = resolve(quantity, spec, where, said=said)
    except HeimdallError:
        choices = tags(quantity)
        raise HeimdallError(f"'{spec}' is not a value of [quantities.{quantity.name}]", where=where,
                            hint=did_you_mean(str(spec), choices) or f"tags: {', '.join(choices)}") from None
    if len(found) != 1:
        raise HeimdallError(f"'{spec}' is {len(found)} values of [quantities.{quantity.name}], and one is wanted", where=where,
                            hint=f"name one tag: {', '.join(tags(quantity)[i] for i in found[:6])}")
    return found[0]


def bundles_of(quantity) -> dict[str, list[int]]:
    return getattr(quantity, "bundles", None) or {}


def _found(quantity, item, named: list[str]) -> list[int]:
    if item == ALL:
        return list(range(len(named)))
    if isinstance(item, (int, float)) and not isinstance(item, bool):
        return [i for i, v in enumerate(quantity.values) if _equal(v, item)]
    if not isinstance(item, str):
        return []
    if item in bundles_of(quantity):
        return list(bundles_of(quantity)[item])
    if item.startswith("#") and item[1:].isdigit():
        index = int(item[1:]) - 1
        return [index] if 0 <= index < len(named) else []
    if any(c in item for c in "*?["):
        return [i for i, t in enumerate(named) if fnmatch.fnmatchcase(t, item)]
    return [i for i, t in enumerate(named) if t == item]


def _numbered(quantity, spec: str, where: str) -> int:
    index = int(spec[1:]) - 1
    if 0 <= index < len(quantity.values):
        return index
    raise HeimdallError(f"{spec} is outside 1..{len(quantity.values)}", where=where)


def _equal(value, given) -> bool:
    if isinstance(value, bool) or isinstance(given, bool):
        return value is given
    if isinstance(value, (int, float)) and isinstance(given, (int, float)):
        return float(value) == float(given)
    return value == given


def read_bundles(quantity, raw: dict, at: str) -> dict[str, list[int]]:
    """`[quantities.<q>].bundles` resolved to value indices: each a list of specs, or `{ tags = [...], include = [...] }`
    (includes first, in the order named, `"all"` among them; then tags; each value once, `!` removing). Refused, naming
    the bundle: a name that is `all` or a tag, an include naming no bundle of the quantity, a cycle, an empty result."""
    named = tags(quantity)
    for name in raw:
        if name == ALL or name in named:
            raise HeimdallError(f"bundle '{name}' of {quantity.name} takes the name of "
                                + ("every value" if name == ALL else "a tag"), where=f"{at}.bundles.{name}",
                                hint="name a bundle apart from its quantity's tags and from 'all'")
    done: dict[str, list[int]] = {}

    def made(name: str, path: list[str]) -> list[int]:
        if name in done:
            return done[name]
        if name in path:
            raise HeimdallError(f"bundles of {quantity.name} include each other: {' → '.join([*path, name])}",
                                where=f"{at}.bundles.{path[0]}")
        given = raw[name]
        table = given if isinstance(given, dict) else {"tags": given}
        here = f"{at}.bundles.{name}"
        specs: list = []
        for included in _as_list(table.get("include")):
            if included == ALL:
                specs += [f"#{i + 1}" for i in range(len(named))]
            elif included in raw:
                specs += [f"#{i + 1}" for i in made(included, [*path, name])]
            else:
                raise HeimdallError(f"bundle '{name}' includes '{included}', which is no bundle of {quantity.name}",
                                    where=f"{here}.include", hint=did_you_mean(str(included), list(raw)) or
                                    f"bundles of {quantity.name}: {', '.join(raw)}")
        specs += _as_list(table.get("tags"))
        if not specs:
            raise HeimdallError(f"bundle '{name}' of {quantity.name} holds no value", where=here)
        found = resolve(quantity, specs, here, said=f"bundle '{name}' names")
        if not found:
            raise HeimdallError(f"bundle '{name}' of {quantity.name} holds no value", where=here)
        done[name] = found
        return found

    return {name: made(name, []) for name in raw}


def _as_list(given) -> list:
    return [] if given is None else given if isinstance(given, list) else [given]
