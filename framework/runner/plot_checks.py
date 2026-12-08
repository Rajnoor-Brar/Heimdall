"""The figure checks (rank 4): `validate` with each figure's own checks, the compared documents, a page's texts, its
settings over [plot], the curves' looks and labels, and the endpoints of a page's axes."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from . import derived, schema, statstable
from .errors import HeimdallError, did_you_mean
from .labels import canonical, labels_of
from .plot_data import Member, hepdata_value, rivet_analysis
from .plot_figures import DEFAULT, Figure, PLACEHOLDER, RENAMED, by_class, figures, formats_of
from .plot_style import (check_fill_between, check_style, check_titles, chosen, errand_style, look_of, native_slot,
                         titles_of)
from .sweep import Listed, axes, group_key, group_labels, label_of, split_axes, tag_of
from .sweep_sets import Group, check_legend_names, check_set, chosen_points, set_entries


def validate(errand) -> None:
    """What [plot] needs beyond the schema (config.check_plot has every key, type and bound): the style
    layers against base.toml, mpl's own limits, and [plot.data]'s file and map together. Keys mpl cannot
    honour are errors at plan time, never dropped (v1's LegendXPos)."""
    settings = errand.plot
    where = f"{errand.path}: [plot]"
    errand_style(errand)
    named = [*errand.quantities, *derived.axes(settings, errand.quantities, where)]    # its refusals at plan time too
    for table, at in [(settings, where)] + [(s.keys, s.where or f"{where}.sets.{s.name}") for s in set_entries(
            settings.get("sets"), f"{where}.sets") if isinstance(settings.get("sets"), (dict, list))] \
            + [(f.table, f.where) for f in figures(errand)]:
        if schema.has_path(table, "legend.names"):                     # V537: the names a legend entry may show
            check_legend_names(schema.at_path(table, "legend.names"), named, at)
    derived.refuse_in_by((getattr(errand, "ranking", None) or {}).get("by"), settings, f"{errand.path}: [ranking].by")
    for spec in set_entries(settings.get("sets"), f"{where}.sets") if isinstance(settings.get("sets"), (dict, list)) else ():
        derived.refuse_in_by((spec.ranking or {}).get("by"), settings, f"{where}.sets.{spec.name}.ranking.by")
    check_fill_between(errand, schema.at_path(settings, "curves.between", DEFAULT), where)
    check_titles(settings.get("titles", DEFAULT), where)
    for spec in set_entries(settings.get("sets"), f"{where}.sets") if isinstance(settings.get("sets"), (dict, list)) else ():
        at = spec.where or f"{where}.sets.{spec.name}"
        check_style(look_of(spec.keys), at)
        check_fill_between(errand, schema.at_path(spec.keys, "curves.between", DEFAULT), at)
        check_titles(spec.keys.get("titles", DEFAULT), at)
    for figure in figures(errand):
        check_style(look_of(figure.table), figure.where)
        check_fill_between(errand, schema.at_path(figure.table, "curves.between", DEFAULT), figure.where)
        check_titles(figure.table.get("titles", DEFAULT), figure.where)
    data = settings.get("data", {})
    if "file" in data and not data.get("map"):
        raise HeimdallError("[plot.data] names a file but no map", where=f"{where}.data",
                       hint='reference data are matched only through an explicit map, "d01-x01-y01" = "/REF/…/d01-x01-y01"')
    check_pads(settings.get("pads"), f"{where}.pads")
    check_fits(settings.get("fits"), f"{where}.fits")
    check_label(settings, where)
    for name, figure in (settings.get("figures") or {}).items():
        if isinstance(figure, dict):
            check_pads(figure.get("pads"), f"{where}.figures.{name}.pads")
            check_fits(figure.get("fits"), f"{where}.figures.{name}.fits")
    named = [v for v in (data.get("map") or {}).values() if rivet_analysis(v) or hepdata_value(v)]
    if data.get("map") and "file" not in data and len(named) < len(data["map"]):    # a rivet: or hepdata: value names its file
        raise HeimdallError("[plot.data] has a map but no file", where=f"{where}.data",
                            hint='a map value "rivet:<Analysis>" or "hepdata:<record>/<object>" needs none')


PAD_KEYS = ("reference", "curves", "kind", "range", "height", "label")


def check_pads(pads, where: str) -> None:
    """[[plot.pads]] (round 30): each a table of PAD_KEYS; kind ratio | difference | pull; reference a string;
    curves a list of labels; range two increasing numbers; height a number above 0; label a string."""
    if pads in (None, DEFAULT):
        return
    for n, pad in enumerate(pads, start=1):
        at = f"{where}[{n}]"
        unknown = [k for k in pad if k not in PAD_KEYS]
        if unknown:
            raise HeimdallError(f"a pad has no key '{unknown[0]}'", where=at,
                                hint=did_you_mean(unknown[0], list(PAD_KEYS)) or f"its keys: {', '.join(PAD_KEYS)}")
        number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        given = pad.get("range")
        ok = {"kind": pad.get("kind", "ratio") in ("ratio", "difference", "pull"),
              "reference": isinstance(pad.get("reference", "data"), str),
              "curves": isinstance(pad.get("curves", []), list) and all(isinstance(c, str) for c in pad.get("curves", [])),
              "range": given is None or (isinstance(given, list) and len(given) == 2 and all(map(number, given))
                                         and given[0] < given[1]),
              "height": pad.get("height") is None or (number(pad["height"]) and pad["height"] > 0),
              "label": isinstance(pad.get("label", ""), str)}
        bad = [k for k, v in ok.items() if not v]
        if bad:
            raise HeimdallError(f"a pad's {bad[0]} = {pad.get(bad[0])!r} is not one", where=at,
                                hint={"kind": "ratio | difference | pull", "reference": '"data" or a curve\'s label',
                                      "curves": "a list of curve labels", "range": "[low, high], low < high",
                                      "height": "a number above 0", "label": "a string"}[bad[0]])


LABEL_FIELDS = ("analysis", "summary", "experiment", "year", "energy", "inspire", "run")


def check_label(settings: dict, where: str) -> None:
    """[plot.label] (round 32 C3): its text cites only LABEL_FIELDS, and its place is not the corner legend.position
    names."""
    import string
    label = settings.get("label") or {}
    if not isinstance(label, dict):
        return
    text = label.get("text")
    if isinstance(text, str):
        try:
            cited = [name for _, name, _, _ in string.Formatter().parse(text) if name is not None]
        except ValueError as error:
            raise HeimdallError(f"[plot.label].text is not a text with {{fields}}: {error}", where=f"{where}.label.text") from None
        unknown = [name for name in cited if name not in LABEL_FIELDS]
        if unknown:
            raise HeimdallError(f"[plot.label].text cites {{{unknown[0]}}}, which it may not",
                                where=f"{where}.label.text", hint="it may cite " + ", ".join("{" + f + "}" for f in LABEL_FIELDS))
    corner = (settings.get("legend") or {}).get("position")
    if label.get("show") is True and corner is not None and corner == label.get("place", "top-left"):
        raise HeimdallError(f"[plot.label] sits at {corner}, where the legend is", where=f"{where}.label.place",
                            hint="another corner, or legend.position elsewhere")


FIT_KEYS = ("curve", "model", "range", "draw", "show", "label", "start")


def check_fits(fits, where: str) -> None:
    """[[plot.fits]] (round 31): each a table of FIT_KEYS, its model one the engine takes (pol0–pol5, exp, gauss, power, an
    expression that parses: plot.engine.fit.check), draw line | band, show legend | box | none, range two increasing
    numbers, start a table of numbers. The curve is found when the page is drawn."""
    from plot.engine import fit
    if fits in (None, DEFAULT):
        return
    for n, one in enumerate(fits, start=1):
        at = f"{where}[{n}]"
        unknown = [k for k in one if k not in FIT_KEYS]
        if unknown:
            raise HeimdallError(f"a fit has no key '{unknown[0]}'", where=at,
                                hint=did_you_mean(unknown[0], list(FIT_KEYS)) or f"its keys: {', '.join(FIT_KEYS)}")
        if not isinstance(one.get("model"), str) or not one["model"]:
            raise HeimdallError("a fit names no model", where=at, hint="pol0…pol5, exp, gauss, power, or an expression in x")
        try:
            fit.check(one["model"])
        except HeimdallError as error:
            raise HeimdallError(error.message, where=at, hint=error.hint) from None
        number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        given, start = one.get("range"), one.get("start", {})
        ok = {"draw": one.get("draw", "line") in ("line", "band"), "show": one.get("show", "legend") in ("legend", "box", "none"),
              "range": given is None or (isinstance(given, list) and len(given) == 2 and all(map(number, given))
                                         and given[0] < given[1]),
              "curve": isinstance(one.get("curve", ""), str), "label": isinstance(one.get("label", ""), str),
              "start": isinstance(start, dict) and all(map(number, start.values()))}
        bad = [k for k, v in ok.items() if not v]
        if bad:
            raise HeimdallError(f"a fit's {bad[0]} = {one.get(bad[0])!r} is not one", where=at,
                                hint={"draw": "line | band", "show": "legend | box | none", "range": "[low, high], low < high",
                                      "curve": "a curve's label", "label": "a string",
                                      "start": "{ parameter = number }"}[bad[0]])


def endpoints(name: str, tables: tuple) -> list:
    """axes.x.range or axes.y.range for a page, `[minimum, maximum]`: each end from the most specific table that
    sets it, `"default"` there being the layer below's (V131); at the bottom, `"default"`: the range the engine
    calculates."""
    ranges = [schema.at_path(t, name) for t in tables]
    return [next((r[i] for r in ranges if isinstance(r, list) and r[i] != DEFAULT), DEFAULT) for i in (0, 1)]


def texts_of(errand, plan, batch: str) -> dict[str, str]:
    """What a page text may cite at a point (V66): {batch} (its batch's text), {q:<quantity>} (the label of its value at the
    point, swept or static) and the texts the tools' folders give (rivet: {opt:NAME})."""
    out = {"batch": batch}
    for name, index in plan.values.items():
        if name in errand.quantities:
            out[f"q:{name}"] = label_of(errand.quantities[name], index)
    if isinstance(plan, Member):
        out.update(plan.texts)
    else:
        for step in plan.rendered.values():
            out.update(step.texts)
    return out


def axes_of(configuration) -> tuple[list, list]:
    """The sweep's axes that make pages (plot_points) and those that make curves; a combined axis is
    merged away (V35) and is neither."""
    pages_, curves = split_axes(configuration)                    # a listed group split between them (V154)
    combined = set(configuration.combine)
    return [g for g in pages_ if not set(g) & combined], [g for g in curves if not set(g) & combined]


def check_figures(errand, configuration) -> None:
    """At plan time too: a band (V69), [plot]'s or a figure's, and a merged figure's `over` (V82) name
    curve axes of the configuration, and a figure does not band what it merges."""
    curve_groups = axes_of(configuration)[1]
    listed = {name for group in axes(configuration) if isinstance(group, Listed) for name in group}
    settings = errand.plot or {}
    hint = f"curve axes: {', '.join(g[0] for g in curve_groups) or 'none'} (swept, not plot_points or combined)"
    tables = [("[plot]", settings, ())] + [(f.where.split(": ", 1)[1], f.table, f.over) for f in figures(errand)]
    for at, table, over in tables:
        band = schema.at_path(table, "curves.band", [])
        for key, names in (("curves.band", band if isinstance(band, list) else []), ("over", over)):
            for name in names:
                if not any(name in g for g in curve_groups):
                    raise HeimdallError(f"{at}.{key} names {name}, which is not a curve axis of {configuration.key}",
                                   where=f"{errand.path}: {at}.{key}", hint=hint)
                if name in listed:
                    raise HeimdallError(f"{at}.{key} names {name}, a quantity of a sum of points' terms",
                                   where=f"{errand.path}: {at}.{key}",
                                   hint="a sum's points are not a grid to band or merge across: write points as one product")
        if set(band if isinstance(band, list) else []) & set(over):
            raise HeimdallError(f"{at} both merges and bands {sorted(set(band) & set(over))[0]}", where=f"{errand.path}: {at}.curves.band",
                           hint="a merged axis is one curve already: band another, or merge less")
    from .quantities import static_values
    from .sweep_sets import TOTALITY, named_sets
    from .sweep import points as sweep_points
    known = {TOTALITY, *named_sets(settings.get("sets"))}                        # V167: what [errand].draw picks
    for name in getattr(configuration, "draw", None) or ():
        if name not in known:
            raise HeimdallError(f"draw = [...] names '{name}', which is no set", where=f"{errand.path}: draw",
                           hint=did_you_mean(name, sorted(known)) or f"sets: {', '.join(sorted(known))}")
    def mine(at: str, table: dict):
        """The sets of [plot] this configuration draws or measures (V179), None for every one: a file's sets are
        there to be picked, and one naming a value this configuration has not is another configuration's."""
        if at != "[plot]":
            return None
        draw = getattr(configuration, "draw", None)
        if draw is None and isinstance(table.get("draw"), list):                  # a plot document's own picks
            draw = table["draw"]
        return None if draw is None else {TOTALITY, *draw}

    made = None
    built = derived.axes(settings, errand.quantities, f"{errand.path}: [plot]")    # a set names them as quantities
    named_by = replace(errand, quantities={**errand.quantities, **{n: q for n, (q, _) in built.items()}}) if built else errand
    for at, table, _ in tables:                                                     # V159, V163: what each set names
        if table.get("sets") and table.get("sets") != DEFAULT:
            made = made if made is not None else sweep_points(errand, configuration)
            static = static_values(errand, configuration)
            specs = set_entries(table["sets"], f"{errand.path}: {at}.sets")
            picked = table.get("draw")
            for name in picked if isinstance(picked, list) else ():                  # V167: what it draws
                if name not in {s.name for s in specs}:
                    raise HeimdallError(f"{at}.draw names '{name}', which is no set", where=f"{errand.path}: {at}.draw",
                                   hint=did_you_mean(name, [s.name for s in specs]) or f"sets: {', '.join(s.name for s in specs)}")
            checked = mine(at, table)
            for spec in specs:
                if checked is not None and spec.name not in checked:
                    continue                                                        # its shape is checked: set_entries
                for selector in spec.selectors:
                    shard = isinstance(selector, str) and "/" in selector
                    if shard and not hasattr(configuration, "shards"):
                        continue                    # a document's shards are its members': a drawing matches them
                    chosen_points(errand, made + _shards(errand, configuration, made) if shard else made, selector,
                                  f"{errand.path}: {at}.sets")
                if spec.stats:                                                      # round 50 P1.1: a declared stat set
                    statstable.stat_set_named(errand, spec.stats, f"{errand.path}: {at}.sets.{spec.name}.stats")
                if spec.axes:
                    check_set(named_by, spec, made, set(configuration.combine),
                              values=lambda p: derived.extended({**static, **p.choice}, built))
    for figure in by_class(errand)["compare"]:
        compared(errand, figure)
    for figure in by_class(errand)["scan"]:                                         # V85
        at = f"{errand.path}: {figure.where.split(': ', 1)[1]}.x"
        if not any(figure.x in g for g in curve_groups) or figure.x in listed:
            raise HeimdallError(f"a scan figure's x names {figure.x}, which is not a curve axis of {configuration.key}"
                           + (" of its own (it is in listed points)" if figure.x in listed else ""), where=at, hint=hint)
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in errand.quantities[figure.x].values):
            raise HeimdallError(f"a scan figure's x, {figure.x}, has values that are not numbers", where=at,
                           hint="its values are the x axis: a quantity of numbers (a scan of named values is not drawn yet)")
        if figure.x in (schema.at_path(figure.table, "curves.band") or []):
            raise HeimdallError(f"a scan figure's x, {figure.x}, is its axis: it cannot be banded", where=f"{at.removesuffix('.x')}.curves.band")


@dataclass(frozen=True)
class Compared:
    """One configuration of a compare figure: `ref` as the figure names it ("cfg", or
    "<A>/<E>:<cfg>" in another errand file, V88), its run and its configuration."""
    ref: str
    errand: object
    configuration: object
    record: bool = False     # "<A>/<E>/<R>": a record, drawn as it recorded its points (V158)
    members: list | None = None   # a plot document's (V165): the other document's members ([] when it has none yet)

    @property
    def own(self) -> bool:
        return ":" not in self.ref and not self.record



def _shards(errand, configuration, made: list) -> list:
    """A sharded configuration's shards (design 22), each a Point named <point>/shards/<tag>: what a set's
    `<point>/<shard>` names. None for a configuration of plain points."""
    from . import tools
    if not tools.sharded(configuration):
        return []
    return [shard for unit in tools.units(errand, configuration, made) for shard in unit.shards]

def compared(errand, figure: Figure) -> list[Compared]:
    """A compare figure's configurations (V83): those it names, else the sweep_runs ones; two at least,
    one of them this file's, every one with the same page and curve axes (another run's page axes with
    the same tags too), so that their pages pair up."""
    from .config import load
    at = f"{figure.where}.configurations"
    if hasattr(errand, "sibling"):                           # a plot document's (V165): the others are documents too
        return _compared_documents(errand, figure, at)
    keys = list(figure.configurations) or (errand.runs(None) if errand.sweep_runs else [])
    if len(keys) < 2:
        raise HeimdallError("a compare figure needs two configurations or more", where=at,
                       hint='configurations = ["a", "b"], or [errand].sweep_runs: its configurations')
    if len(set(keys)) != len(keys):
        raise HeimdallError("a compare figure names a configuration twice", where=at)
    out = []
    for ref in keys:
        if ":" not in ref and ref.count("/") == 2:               # a record (V158): its snapshot's run
            from .paths import configs_at
            from .record_snapshot import read_snapshot, record_of
            try:
                found = record_of(ref)
            except HeimdallError as error:
                raise HeimdallError(f"a compare figure names '{ref}': {error.message}", where=at, hint=error.hint) from None
            if found is None:
                raise HeimdallError(f"a compare figure names '{ref}', which is no record", where=at,
                               hint="a record is <A>/<E>/<R>, a folder of records/ with a snapshot")
            snap = read_snapshot(found)
            with configs_at(found / "config"):                             # V179: read for its configuration
                owner = load(snap["config"], sets=list(snap.get("sets", [])), configuration=snap["configuration"])
            out.append(Compared(ref, owner, owner.configurations[snap["configuration"]], record=True))
            continue
        owner, key = (errand, ref) if ":" not in ref else (None, ref.rsplit(":", 1)[1])
        if owner is errand and key in errand.configurations and errand.configurations[key].own != errand.applied:
            owner = load(str(errand.path), sets=list(errand.sets), configuration=key)       # V179: its own vars and data
        if owner is None:
            try:
                owner = load(ref.rsplit(":", 1)[0], configuration=key)
            except HeimdallError as error:
                raise HeimdallError(f"a compare figure names '{ref}': {error.message}", where=at, hint=error.hint) from None
        if key not in owner.configurations:
            raise HeimdallError(f"a compare figure names '{ref}', which is not a configuration", where=at,
                           hint=did_you_mean(key, list(owner.configurations)) or f"configurations: {', '.join(owner.configurations)}")
        out.append(Compared(ref, owner, owner.configurations[key]))
    if not any(c.own for c in out):
        raise HeimdallError("a compare figure names a configuration of its own file too", where=at,
                       hint="its pages are drawn by that configuration's plot stage, into this errand's compare/")
    shapes = {c.ref: axes_of(c.configuration) for c in out}
    first = out[0]
    for c in out[1:]:
        if shapes[c.ref] != shapes[first.ref]:
            raise HeimdallError(f"a compare figure's configurations differ in their axes: {first.ref} {_shape(shapes[first.ref])}, "
                           f"{c.ref} {_shape(shapes[c.ref])}", where=at,
                           hint="compared configurations sweep the same quantities, with the same plot_points and combine")
    for c in (c for c in out if not c.own):              # another run's batches must be this run's
        for group in shapes[c.ref][0]:
            for name in (group if isinstance(group, Listed) else group[:1]):
                mine, theirs = errand.quantities[name], c.errand.quantities[name]
                if [tag_of(mine, i) for i in range(len(mine.values))] != [tag_of(theirs, i) for i in range(len(theirs.values))]:
                    raise HeimdallError(f"'{c.ref}' has other values of {name}, a page axis, than this file", where=at,
                                   hint="its pages pair with this file's by the page axes' tags")
    if figure.labels and len(figure.labels) != len(out):
        raise HeimdallError(f"a compare figure's labels give one label per configuration ({len(out)})", where=f"{figure.where}.labels")
    return out


def _compared_documents(errand, figure: Figure, at: str) -> list[Compared]:
    """A compare figure drawn from a plot document (V165): this document's configuration, and each other one's
    latest plot document (run.sibling: a configuration of the same errand file, a record, "<config>:<cfg>"); one
    with no document yet has no members (the figure waits). The found ones' axes must match, as compared's."""
    keys = list(figure.configurations)
    if len(keys) < 2:
        raise HeimdallError("a compare figure needs two configurations or more", where=at,
                       hint='configurations = ["a", "b"]: drawn from a plot document, it names them')
    out = []
    for ref in keys:
        record = ":" not in ref and ref.count("/") == 2
        if ref == errand.configuration.key:
            out.append(Compared(ref, errand, errand.configuration))
            continue
        found = errand.sibling(ref)
        out.append(Compared(ref, found[0] if found else None, found[1] if found else None, record=record,
                            members=found[2] if found else []))
    if not any(c.ref == errand.configuration.key for c in out):
        raise HeimdallError("a compare figure names a configuration of its own file too", where=at)
    shapes = {c.ref: axes_of(c.configuration) for c in out if c.configuration is not None}
    for c in out:
        if c.configuration is not None and shapes[c.ref] != shapes[errand.configuration.key]:
            raise HeimdallError(f"a compare figure's configurations differ in their axes: {errand.configuration.key} "
                           f"{_shape(shapes[errand.configuration.key])}, {c.ref} {_shape(shapes[c.ref])}", where=at,
                           hint="compared configurations sweep the same quantities, with the same plot_points and combine")
    if figure.labels and len(figure.labels) != len(out):
        raise HeimdallError(f"a compare figure's labels give one label per configuration ({len(out)})", where=f"{figure.where}.labels")
    return out


def _shape(shape) -> str:
    pages_, curves = shape
    return f"(pages: {', '.join(g[0] for g in pages_) or 'none'}; curves: {', '.join(g[0] for g in curves) or 'none'})"


def check_plot_from(errand, configuration, plans) -> None:
    """Round 49 at plan time: each output `plot_from` names is a YODA product some point writes, so a typo costs no
    point run; refused naming the YODA products the points have."""
    from .plot_data import is_yoda
    if not configuration.plot_from:
        return
    written = list(dict.fromkeys(i.name for p in plans for i in p.interfaces.values()
                                 if i.kind == "product" and not i.copy and is_yoda(i.path)))
    for name in configuration.plot_from:
        if name not in written:
            raise HeimdallError(f"plot_from names '{name}', which no point writes as a YODA product",
                                where=f"{errand.path}: {schema.key_path('cfgs', configuration.key, 'plot_from')}",
                                hint=f"the points' YODA products: {', '.join(written) or 'none'}")


def check_texts(errand, plans) -> None:
    """V66 at plan time: every placeholder the errand file's texts cite ([plot] and its children, the
    quantities' labels) is one the points have, so a typo costs no point run. Whether a page text has one
    value on its page is known only with the pages, at the plot stage."""
    if not errand.plot:
        return
    cited: list[tuple[str, str]] = []

    def walk(value, at):
        if isinstance(value, str):
            cited.extend((m.group(1), at) for m in PLACEHOLDER.finditer(value))
        elif isinstance(value, dict):
            for k, v in value.items():
                walk(v, f"{at}.{k}")
        elif isinstance(value, list):
            for v in value:
                walk(v, at)
    walk(errand.plot, "[plot]")
    for name, quantity in errand.quantities.items():
        walk(quantity.labels, f"[quantities.{name}].labels")
    known = {"batch"} | {k for plan in plans for k in texts_of(errand, plan, "")}
    for key, at in cited:
        refuse_renamed(key, f"{errand.path}: {at}")
        if key not in known:
            raise HeimdallError(f"a page text cites {{{key}}}, which is nothing the points have", where=f"{errand.path}: {at}",
                           hint=did_you_mean(key, sorted(known)) or f"they have: {', '.join('{' + k + '}' for k in sorted(known))}")


def refuse_renamed(key: str, where: str) -> None:
    """A placeholder renamed (`RENAMED`: {cell} is {batch}, round 50) refused naming its successor and the script."""
    if key in RENAMED:
        raise HeimdallError(f"a page text cites {{{key}}}, which is {{{RENAMED[key]}}} (round 50): a set's page folders are "
                            "its batches", where=where,
                            hint=f"write {{{RENAMED[key]}}} (forge/rewrites/stats_forms.py rewrites it)")


def filler(known: list[dict[str, str]], where: str):
    """A function filling a text's placeholders from the points it speaks for: a page's (all its curves'
    points: a value must be the same at every one) or a curve's (its own point)."""
    def fill(text: str) -> str:
        def one(match):
            key = match.group(1)
            refuse_renamed(key, where)
            values = {k.get(key) for k in known}
            if None in values:
                cited = sorted({k for d in known for k in d})
                raise HeimdallError(f"a page text cites {{{key}}}, which is nothing the points have", where=where,
                               hint=did_you_mean(key, cited) or f"they have: {', '.join('{' + k + '}' for k in cited)}")
            if len(values) > 1:
                raise HeimdallError(f"a page text cites {{{key}}}, which differs between the curves of the page: "
                               f"{', '.join(sorted(values))}", where=where,
                               hint="cite it in the curves' labels (a quantity's labels), or make it a plot_points axis")
            return values.pop()
        return PLACEHOLDER.sub(one, text) if isinstance(text, str) else text
    return fill


def page_settings(settings: dict, path: str, rel: str, output: Path, with_data: bool,
                  child: dict | None = None, fill=lambda text: text, own_ranges: bool = False) -> tuple[dict, dict]:
    """A page's [page] table: labels from the analysis's .plot, its figure's own values (`child`), and the
    [plot] values, their placeholders filled (`fill`, V66). `own_ranges`: axes.x.range and axes.y.range from the
    figure alone (a heat map's). Returns it and the figure's values."""
    labels = labels_of(path)
    override = override_of(child)

    def pick(name, ours, native, tables=(override, settings)):
        return chosen(name, ours, native, tables)

    def ours(name):
        return schema.plot_default(name)

    title, header = labels.get("Title", ""), labels.get("LegendTitle", "")     # as mkhtml (V51); LaTeX, as all text (V65)
    # the analysis's own text at titles.native's slot (round 25): its Title, else its LegendTitle, which then leaves the
    # legend unless legend.header is set; kept in the legend when the slot is "none" or another text holds it
    header_set = any(schema.at_path(t, "legend.header", DEFAULT) != DEFAULT for t in (override, settings))
    own = title or ("" if header_set else header)
    slot = native_slot((override, settings))
    moved = not title and bool(own) and slot != "none" and titles_of((override, settings), own)[slot] == own
    x_label, y_label = labels.get("XLabel", ""), labels.get("YLabel", "")
    log_x, log_y = labels.get("LogX") == "1", labels.get("LogY") == "1"
    ratio = labels["RatioPlot"] == "1" if labels.get("RatioPlot") in ("0", "1") else with_data   # mkhtml's rule
    titles = {slot: canonical(fill(text)) for slot, text in titles_of((override, settings), own).items()}
    ranges = (override,) if own_ranges else (override, settings)
    page = {                                            # the page's document, written from the tree
        "name": rel, "output": str(output), "formats": formats_of(settings),
        "titles": {slot: text for slot, text in titles.items() if text},     # the slots drawn
        "legend_header": "" if moved else canonical(fill(pick("legend.header", header, header))),
        "x_label": canonical(fill(pick("axes.x.label", x_label, x_label))),
        "y_label": canonical(fill(pick("axes.y.label", y_label, y_label))),
        "logx": log_x, "logy": log_y,                   # the .plot's; the style's axes.<a>.scale may override them
        "y_gutter": _gutter(pick("axes.y.gutter", ours("axes.y.gutter"), DEFAULT)),
        "x_gutter": _gutter(pick("axes.x.gutter", DEFAULT, DEFAULT)),
        "categories": list(pick("axes.x.categories", [], [])),          # round 27: a numeric object's bins named
        "x_range": endpoints("axes.x.range", ranges), "y_range": endpoints("axes.y.range", ranges),
        "ratio": bool(pick("ratio.show", ours("ratio.show"), ratio)),
        "pads": [dict(p) for p in pick("pads", [], [])],               # round 30: each against its own reference
        "fits": [dict(f) for f in pick("fits", [], [])],               # round 31: each curve's fits
        "ratio_label": "MC/Data" if with_data else "Ratio",
        "normalise": pick("curves.normalise", ours("curves.normalise"), False),             # V68: "area" or false
        "void_empty": bool(pick("curves.void_empty", ours("curves.void_empty"), False)),   # neither tool voids by itself
        "min_entries": int(pick("curves.min_entries", ours("curves.min_entries"), 0)),
        "auto_range": bool(pick("axes.auto_range", ours("axes.auto_range"), False)),       # the tool's own range
        "range_pad": int(pick("axes.range_pad", ours("axes.range_pad"), 0)),
    }
    if pick("label.show", ours("label.show"), False) is True:         # round 32 C3: only where shown
        page["label_block"] = {"text": pick("label.text", "", ""), "place": pick("label.place", ours("label.place"), "top-left")}
    return page, override


def override_of(child: dict | None) -> dict:
    """What a figure's own table sets for its pages: any key of [plot]'s tree marked `page` in the schema (its
    tables' too: axes.x.label, a look key). The implicit figure sets nothing of its own."""
    return {k: v for k, v in (child or {}).items() if k not in schema.FIGURE_OWN}


def _gutter(value):
    return value if value == "default" else float(value)


def _banded(curves: list, curve_groups: list, band: list, of_plan) -> list:
    """V69: the page's curves with the band quantities folded: one curve per value of the other curve
    axes (and per variant of the object, `of_plan(plan, full)` its place), the band axes' first value,
    with the others as its members. Without `band`: every curve, no members."""
    if not band:
        return [(plan, full, []) for plan, full in curves]
    banded = [g for g in curve_groups if set(g) & set(band)]
    rest = [g for g in curve_groups if g not in banded]
    groups: dict = {}
    for plan, full in curves:
        key = (tuple(group_key(g, plan.point.choice) for g in rest), of_plan(plan, full))
        groups.setdefault(key, []).append((plan, full))
    out = []
    for members in groups.values():
        members.sort(key=lambda pf: tuple(group_key(g, pf[0].point.choice) for g in banded))
        out.append((*members[0], members[1:]))
    return out


def _errand_of(errand, plan):
    """The run whose quantities a member's choice indexes: its own, for another run's (V88)."""
    return plan.context.get("errand") or errand


def _curve_look(errand, plan, curve_groups, looks=None) -> dict:
    """A curve's own look (V67): the styles of its curve axes' values at its point, a later axis's key
    over an earlier's, each under [plot.looks]' look of its tag (V171). Empty: the page style's palette, in turn."""
    errand = _errand_of(errand, plan)
    look: dict = {}
    for group in curve_groups:
        for name in group:
            if name not in errand.quantities or name not in plan.point.choice:
                continue
            quantity, index = errand.quantities[name], plan.point.choice[name]
            if quantity.styles:
                look.update(quantity.styles[index])
            given = (looks or {}).get(name, {}).get(tag_of(quantity, index)) if looks not in (None, DEFAULT) else None
            if given is not None:
                look.update({"colour": given} if isinstance(given, (str, int)) else {k: v for k, v in given.items() if v != DEFAULT})
    return look


def _curve_label(errand, plan, curve_groups, fill=lambda text: text, blank: bool = False) -> str:
    """The curve axes' labels at its point, after its own (a compared configuration's, V83); the run's
    name when it has neither, and "" when `blank` (legend.names naming nothing, V537)."""
    if isinstance(plan, Group):                           # a merge's curve: the axes it keeps, then its own label
        labels = [canonical(fill(label)) for g in curve_groups if g[0] in errand.quantities and g[0] in plan.values
                  for label in group_labels(errand.quantities, g, plan.values)]
        return ", ".join(labels + [canonical(fill(plan.label))])
    errand = _errand_of(errand, plan)
    own = [canonical(fill(plan.context["curve_label"]))] if plan.context.get("curve_label") else []
    known = {**(getattr(plan, "values", None) or {}), **plan.point.choice}   # a fixed quantity's value too
    serial = plan.context.get("run", "").partition("·")[0] if plan.context.get("run", "").count("·") else ""
    labels = [canonical(fill(f"{serial}·{label}" if serial and g[0] == "@mark" else label))      # across: a Run is always named
              for g in curve_groups if g[0] in errand.quantities and g[0] in known
              for label in group_labels(errand.quantities, g, known)]
    return ", ".join(own + labels) or ("" if blank else _errand_shown(errand))


def _errand_shown(errand) -> str:
    from .config_imports import shown_name
    return getattr(errand, "name", None) or shown_name(errand)
