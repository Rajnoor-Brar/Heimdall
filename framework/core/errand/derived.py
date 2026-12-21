"""Derived axes, [plot.derived] (doc:plots-sets): a plot-time quantity cut from the parts of another
quantity's list values. `axes` builds them from a [plot] and the quantities it is drawn with; plotdoc.with_derived
adds them to a loaded document, plot_checks.validate refuses a bad one before anything is planned."""

from __future__ import annotations

from .config_model import Quantity
from core.primitives.errors import HeimdallError, did_you_mean
from .quantities import quantity_label
from .sweep import tag_of


#: A derived axis's keys (doc:plots-sets): its source quantity, the part of each list value, its formats, its own label (V541).
KEYS = ("from", "part", "tag", "label", "axis_label")


def _formatted(form: str, part, what: str, name: str, source: str, tag: str, here: str) -> str:
    try:
        return form.format(part)
    except (ValueError, IndexError, KeyError, TypeError) as error:
        raise HeimdallError(f"{name}'s {what} \"{form}\" cannot format {source}'s value {tag}'s part {part!r}: {error}",
                            where=here, hint="{} is the part as it is; {:02d} takes a whole number") from None


def axes(plot: dict | None, quantities: dict, where: str) -> dict[str, tuple[Quantity, list[int]]]:
    """[plot.derived] (doc:plots-sets): each derived axis, a quantity whose values are the distinct `part`s
    of its source's list values, in the order they first appear, tagged and labelled by its formats; and, for each
    of the source's values in turn, the index of its part. Its label is `axis_label`, else its source's label with the part
    (`$E$ (part 1)`), and a part's label without `label` is `<its label> = <part>` (V541). Refused, naming the source's value by its tag: a name
    already a quantity's, a source that is no quantity, a value that is not a list or too short, a format that
    fails on a part, two parts with one tag. A derived axis already among `quantities` (a loaded document's) is
    kept as it is."""
    out: dict[str, tuple[Quantity, list[int]]] = {}
    table = (plot or {}).get("derived") or {}
    if not isinstance(table, dict):
        raise HeimdallError("[plot.derived] must be a table of derived axes", where=f"{where}.derived",
                            hint='[plot.derived.beam1] from = "energies", part = 0')
    for name, entry in table.items():
        here = f"{where}.derived.{name}"
        if name in quantities and quantities[name].derived_from is None:
            raise HeimdallError(f"{name} is already a quantity: a derived axis takes a name of its own", where=here)
        if not isinstance(entry, dict):
            raise HeimdallError(f"[plot.derived.{name}] must be a table", where=here, hint='{ from = "energies", part = 0 }')
        unknown = [k for k in entry if k not in KEYS]
        if unknown:
            raise HeimdallError(f"unknown key '{unknown[0]}'", where=here,
                                hint=did_you_mean(unknown[0], KEYS) or f"known keys: {', '.join(KEYS)}")
        source, part = entry.get("from"), entry.get("part", 0)
        if not isinstance(source, str) or source not in quantities or quantities[source].derived_from is not None:
            plain = [q for q, qq in quantities.items() if qq.derived_from is None]
            raise HeimdallError(f"{name}'s from = {source!r} is no quantity", where=here,
                                hint=(did_you_mean(source, plain) if isinstance(source, str) else None)
                                or f"the quantities: {', '.join(plain)}")
        if isinstance(part, bool) or not isinstance(part, int) or part < 0:
            raise HeimdallError(f"{name}'s part must be a whole number from 0", where=here, hint=f"got {part!r}")
        for key in ("tag", "label", "axis_label"):
            if key in entry and not isinstance(entry[key], str):
                raise HeimdallError(f"{name}'s {key} must be a string" + (", a format of the part" if key != "axis_label" else ""), where=here,
                                    hint=f"got {entry[key]!r}")
        quantity = quantities[source]
        parts, index, first = [], [], {}
        for i, value in enumerate(quantity.values):
            tag = tag_of(quantity, i)
            if not isinstance(value, list):
                raise HeimdallError(f"{source}'s value {tag} is {value!r}, not a list: {name} takes its part {part}",
                                    where=here, hint="a derived axis cuts a quantity whose values are lists")
            if part >= len(value):
                raise HeimdallError(f"{source}'s value {tag} has {len(value)} part(s): {name}'s part = {part} is past its end",
                                    where=here, hint=f"part counts from 0: 0 … {len(value) - 1}")
            if value[part] not in parts:
                parts.append(value[part])
                first[len(parts) - 1] = tag
            index.append(parts.index(value[part]))
        tags = [_formatted(entry["tag"], p, "tag", name, source, first[k], here) if "tag" in entry else str(p)
                for k, p in enumerate(parts)]
        axis_label = entry.get("axis_label") or f"{quantity_label(quantity)} (part {part})"      # V541
        labels = [_formatted(entry["label"], p, "label", name, source, first[k], here) if "label" in entry
                  else f"{axis_label} = {p}" for k, p in enumerate(parts)]
        for k, tag in enumerate(tags):
            if tags.index(tag) != k:
                raise HeimdallError(f"{name}'s parts {parts[tags.index(tag)]!r} ({source}'s value {first[tags.index(tag)]}) "
                                    f"and {parts[k]!r} ({source}'s value {first[k]}) both have the tag {tag}", where=here,
                                    hint="a tag format tells every part apart: {} keeps the part as it is")
        out[name] = (Quantity(name, parts, tags=tags, labels=labels, derived_from=source, label=axis_label), index)
    return out


def refuse_in_by(by, plot: dict | None, where: str | None = None) -> None:
    """`[ranking].by` (or `--by`) naming a derived axis of `plot`: refused, for now. A marginal is over a quantity's
    values, the axes a sweep chose."""
    table = (plot or {}).get("derived") or {}
    for name in [by] if isinstance(by, str) else list(by or ()):
        if isinstance(table, dict) and name in table:
            source = (table[name] or {}).get("from") if isinstance(table[name], dict) else None
            raise HeimdallError(f"{name} is a derived axis; marginals take quantities ({source})", where=where,
                                hint=f"by = [\"{source}\"] shows the marginal of its source")


def extended(values: dict, built: dict) -> dict:
    """A point's values (quantity → index) with each derived axis of `built` (axes') whose source it has."""
    out = dict(values)
    for name, (quantity, index) in built.items():
        at = values.get(quantity.derived_from)
        if isinstance(at, int) and 0 <= at < len(index):
            out[name] = index[at]
    return out

