"""A page's style (rank 4), doc:plots-style: framework/plot/style/base.toml, and over it only what is
changed: Himinbjorg's style.toml, the work dir's style.toml, the [plot].style_file, then [plot]'s look keys, then its
figure's, each checked against base.toml's keys and types; the palettes, markers, fills and titles a page reads."""

from __future__ import annotations

import copy
import functools
import json
import tomllib
from pathlib import Path

from . import colormaps, hepfiles, look, schema
from .errors import HeimdallError, did_you_mean
from .labels import canonical
from .palettes import load as load_palettes
from .paths import heimdall_root, resolve
from .plot_figures import DEFAULT, TITLE_SLOTS
from .sweep_sets import _filter_shape, check_curve_style, is_colour, values_of  # noqa: F401 (is_colour: test_palettes)
from .sweep_sets import resolve as filter_values


# ── the style: framework/plot/style/base.toml and the layers over it ─────────────────────────────

def _read_style(path: Path, checked: bool = False, branches: bool = False) -> dict:
    """A style file parsed (and with `checked`, its keys checked) once a content: the file is read each time, which is
    cheap, and parsed again only when it changed. Keyed by the text, not the mtime, whose tick of a few ms lets two
    writes share one. The table is shared: callers hand out a copy. `branches`: a house style.toml, whose [stats]
    table is stats' layer (round 41, V544), checked as stats' looks."""
    return _parsed_style(str(path), path.read_text(encoding="utf-8"), checked, branches)


@functools.cache
def _parsed_style(where: str, text: str, checked: bool, branches: bool = False) -> dict:
    """`_read_style`'s cache. A failure is not kept."""
    layer = tomllib.loads(text)
    if checked:
        check_style({k: v for k, v in layer.items() if not (branches and k == STATS)}, where)
        if branches and STATS in layer:
            if not isinstance(layer[STATS], dict):
                raise HeimdallError("a style's [stats] is a table of stats' looks", where=where)
            look.check("stats", layer[STATS], f"{where}: [stats]", look.defaults("stats"))
    return layer


#: A house style.toml's branch of stats' looks (round 41, S1): beside plot's keys at its top.
STATS = "stats"


def base_style() -> dict:
    """framework/plot/style/base.toml: every style key, with its default."""
    path = heimdall_root() / "framework" / "plot" / "style" / "base.toml"
    try:
        return copy.deepcopy(_read_style(path))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise HeimdallError(f"cannot read the base style: {error}", where=str(path)) from None


def palettes() -> dict:
    """framework/plot/palettes.toml's [palettes] (runner.palettes): each name curves.palette takes, its colours first to
    last. mpl reads the same file."""
    return load_palettes().curves


def palette_of(value) -> list[str]:
    """curves.palette's colours: a palette's name (palettes.toml) resolved, a list as it is."""
    if isinstance(value, str):
        known = palettes()
        if value not in known:
            raise HeimdallError(f"curves.palette '{value}' is not a palette", hint=f"one of {', '.join(known)}, "
                                "or a list of colours")
        return list(known[value])
    return list(value)


markers = look.markers                   # data.marker's names (framework/plot/style/markers.toml)


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


#: The keys of an axis's ticks, one grammar each (round 25): labelled ticks ("auto", or a table of `count`, at most N a
#: round step apart, or `interval`, a step of its own; whichever is set last wins) and the gaps a step is cut into
#: ("auto", N, 0 for none). The looks' vocabulary's (framework/schema/look.toml).
TICKS = look.of_kind("plot", "ticks")
MINOR = look.of_kind("plot", "minor")

BASE_ONLY = schema.BASE_ONLY

#: A style layer's own colour maps (design plan 21): [colormaps] at its top, each a name and its stops, named by any
#: colour map key (MAP_KEYS: a name, with _r, or its stops). Not base.toml's: base.toml has none.
MAPS, MAP_KEYS = colormaps.MAPS, colormaps.MAP_KEYS

def check_style(layer: dict, where: str, base: dict | None = None, at: str = "") -> None:
    """A style layer names only keys base.toml has, each a value its rule in the looks' vocabulary takes
    (framework/schema/look.toml, round 41: `look.check`): a number for a number, a pair for a pair, a list for the
    palette, a choice of its choices, a value within its bounds."""
    look.check("plot", layer, where, base_style() if base is None else base, at)


def check_maps(style: dict, where: str) -> None:
    """A merged style's colour map keys (MAP_KEYS), each a name its layers know: matplotlib's, the shipped, or a
    layer's [colormaps] (`check_style` leaves a name to this, since another layer may define it)."""
    for name in MAP_KEYS:
        table, key = name.split(".")
        value = style.get(table, {}).get(key, DEFAULT)
        if value != DEFAULT:
            colormaps.check(f"style '{name}'", value, where, user=style.get(MAPS))


def check_spreads(style: dict, where: str) -> None:
    """A merged style's heat.min_spread on a log z: a percentage only, read as a factor (K11); a number is refused,
    naming the key. A sweep's scale is log by its values, so curves.min_spread is checked where it is drawn."""
    value = style.get("heat", {}).get("min_spread", False)
    if style.get("axes", {}).get("z", {}).get("scale") == "log" and isinstance(value, (int, float)) \
            and not isinstance(value, bool) and value:
        raise HeimdallError(f"style 'heat.min_spread' = {value!r} is a number, and axes.z.scale is log: a log scale's "
                            "least spread is a factor", where=where, hint='a percentage: "1%" spans at least a factor 1.01')


def colormap_of(style: dict, name: str):
    """A page's colour map at the look key `name` (MAP_KEYS'), as matplotlib draws it."""
    table, key = name.split(".")
    return colormaps.colormap(style[table][key], style.get(MAPS), where=f"style '{name}'")


#: A curves.between entry's keys: its two curve filters, then how it is drawn.
#: Where a source file's own texts go: titles.file_native, a place or a list of them (the schema's
#: [titles.file_native]; the developer's, 2026-12-09). It replaced titles.native, refused naming it.
TITLE_FILE, TITLE_OLD = "file_native", "native"
#: A file text's places: a slot, the legend's first line, or not drawn.
FILE_PLACES = (*TITLE_SLOTS, "legend", "none")
#: The tool's own ("native"): mkhtml's, the Title above the frame, the LegendTitle in the legend.
MKHTML_PLACES = ["top_center", "legend"]


def _place(word) -> str:
    """A place as written: `top-left` is `top_left`."""
    return word.replace("-", "_") if isinstance(word, str) else word


def check_titles(titles, where: str) -> None:
    """A titles table ([plot]'s, a set's, a figure's) at plan time: its keys TITLE_SLOTS, each a string, and
    `file_native`, a place of FILE_PLACES or a list of them; `native` refused, naming it."""
    if titles == DEFAULT:
        return
    if not isinstance(titles, dict):
        raise HeimdallError("titles is a table of the slots around the frame", where=f"{where}.titles",
                            hint=f'titles = {{ top_center = "…" }}; its keys: {", ".join(TITLE_SLOTS)}')
    for slot, text in titles.items():
        if slot == TITLE_OLD:
            first = _place(text) if _place(text) in FILE_PLACES else "top_left"
            raise HeimdallError("titles.native is titles.file_native now: a place, or a list of them, for the "
                                "file's Title and LegendTitle in order", where=f"{where}.titles.native",
                                hint=f'titles.file_native = ["{first}", "right_up"]: the Title, then the LegendTitle')
        if slot == TITLE_FILE:
            for word in (text if isinstance(text, list) else [text]):
                if word in (DEFAULT, schema.NATIVE) and not isinstance(text, list):
                    continue
                if _place(word) not in FILE_PLACES:
                    raise HeimdallError(f"titles.file_native: {word!r} is no place",
                                        where=f"{where}.titles.file_native",
                                        hint=did_you_mean(str(_place(word)), list(FILE_PLACES))
                                        or f"a slot ({', '.join(TITLE_SLOTS)}), \"legend\" or \"none\"")
            continue
        if slot not in TITLE_SLOTS:
            raise HeimdallError(f"titles has no slot '{slot}'", where=f"{where}.titles",
                                hint=did_you_mean(slot, list(TITLE_SLOTS)) or f"its slots: {', '.join(TITLE_SLOTS)}")
        if not isinstance(text, str):
            raise HeimdallError(f"titles.{slot} is text", where=f"{where}.titles.{slot}")


def file_places(tables: tuple) -> list[str]:
    """titles.file_native of the most specific of `tables` that sets it, as a list of places; "native" mkhtml's."""
    layers = tuple(t.get("titles") if isinstance(t.get("titles"), dict) else {} for t in tables)
    value = chosen(TITLE_FILE, schema.default("titles", TITLE_FILE), MKHTML_PLACES, layers)
    return [_place(w) for w in (value if isinstance(value, list) else [value])]


def placed_texts(tables: tuple, texts: list[str]) -> tuple[dict, str]:
    """A file's texts (its Title, then its LegendTitle, those it has) at their places in order: ({slot: text}, the
    legend's text); a place past the texts ignored, a text past the places, or at "none", not drawn."""
    slots, legend = {}, ""
    for text, place in zip(texts, file_places(tables)):
        if place in TITLE_SLOTS:
            slots.setdefault(place, text)
        elif place == "legend" and not legend:
            legend = text
    return slots, legend


def titles_of(tables: tuple, native: dict) -> dict:
    """A page's seven slots, each from the most specific of `tables` that sets it (a figure's titles, then the set's
    over [plot]'s, V55's rule per slot); a slot none sets the file's text placed there (`native`, placed_texts')."""
    layers = tuple(t.get("titles") if isinstance(t.get("titles"), dict) else {} for t in tables)
    return {slot: chosen(slot, native.get(slot, ""), native.get(slot, ""), layers) for slot in TITLE_SLOTS}


#: A curves.between entry's keys; its fill_style and hatch as a curve style's (round 47).
FILL_BETWEEN_KEYS = ("from", "to", "colour", "alpha", "label", "fill_style", "hatch_colour", "hatch_alpha", "hatch_width")
FILL_BETWEEN_LOOK = ("fill_style", "hatch_colour", "hatch_alpha", "hatch_width")


def check_fill_between(errand, entries, where: str) -> None:
    """A curves.between list ([plot]'s, a set's, a figure's) at plan time: each entry's keys FILL_BETWEEN_KEYS; `from` and
    `to` curve filters naming the errand's quantities and tags; `colour` a colour (sweep_sets.COLOUR); `alpha` from 0 to
    1; `label` text; `fill_style`, `hatch_colour`, `hatch_alpha`, `hatch_width` as a curve style's. Which curves they
    match is each page's (fill_between_of)."""
    if entries == DEFAULT:
        return
    if not isinstance(entries, list):
        raise HeimdallError("curves.between is a list of { from, to, colour, alpha, label }", where=f"{where}.curves.between")
    for k, entry in enumerate(entries, 1):
        at = f"{where}.curves.between[{k}]"
        if not isinstance(entry, dict):
            raise HeimdallError("a curves.between entry is a table, { from, to, colour, alpha, label }", where=at)
        for key in entry:
            if key not in FILL_BETWEEN_KEYS:
                raise HeimdallError(f"a curves.between entry has no key '{key}'", where=at,
                                    hint=did_you_mean(key, list(FILL_BETWEEN_KEYS)) or f"its keys: {', '.join(FILL_BETWEEN_KEYS)}")
        for end in ("from", "to"):
            if end not in entry:
                raise HeimdallError(f"a curves.between entry needs {end}, a curve filter", where=at,
                                    hint='from = { scale = "up" }, to = { scale = "down" }')
            for q, what in _filter_shape(entry[end], f"{at}.{end}").items():
                filter_values(errand, q, what, f"{at}.{end}")
        if "colour" in entry:
            check_curve_style({"colour": entry["colour"]}, at)
        check_curve_style({k: entry[k] for k in FILL_BETWEEN_LOOK if k in entry}, at)
        if "alpha" in entry and not (_number(entry["alpha"]) and 0 <= entry["alpha"] <= 1):
            raise HeimdallError(f"curves.between alpha = {entry['alpha']!r} must be from 0 to 1", where=at)
        if "label" in entry and not isinstance(entry["label"], str):
            raise HeimdallError("a curves.between label is text", where=at)


def fill_between_of(errand, entries, folded: list, yodas: dict, name: str, fill=lambda text: text) -> list[dict]:
    """A page's curves.between, resolved (the page document's fill_between): each entry's `from` and `to` as the index of the one curve of `folded` (the
    page's (plan, object, band members)) each matches, with its colour, alpha and label (`fill`ed, as page text).
    Refused, naming the page, when a filter matches no curve or several, or the two are binned differently."""
    out = []
    for k, entry in enumerate([] if entries == DEFAULT else entries or [], 1):
        at = f"{name}: curves.between[{k}]"
        ends = []
        for end in ("from", "to"):
            wanted = {q: set(filter_values(errand, q, what, f"{at}.{end}")) for q, what in _filter_shape(entry[end], at).items()}
            found = [i for i, (plan, _, _) in enumerate(folded) if all(values_of(plan).get(q) in v for q, v in wanted.items())]
            if len(found) != 1:
                raise HeimdallError(f"{at}.{end} matches {len(found)} curve(s) of the page, not one", where=at,
                                    hint="name a value of each curve axis that varies on the page")
            ends.append(found[0])
        (a, a_object, _), (b, b_object) = folded[ends[0]], folded[ends[1]][:2]
        a_edges, b_edges = hepfiles.edges(yodas[a.point.name], a_object), hepfiles.edges(yodas[b.point.name], b_object)
        differ = hepfiles.first_difference(a_edges, b_edges) if a_edges is not None and b_edges is not None else None
        if differ is not None:
            raise HeimdallError(f"{at}: its two curves are binned differently: {len(b_edges) - 1} bins against "
                                f"{len(a_edges) - 1}, the first difference at edge {differ}", where=at,
                                hint="a fill between two curves is bin by bin: name two curves with one binning")
        out.append({"from": ends[0], "to": ends[1], **({"colour": entry["colour"]} if "colour" in entry else {}),
                    **({"alpha": entry["alpha"]} if "alpha" in entry else {}),
                    **{k: entry[k] for k in FILL_BETWEEN_LOOK if k in entry},
                    **({"label": canonical(fill(entry["label"]))} if "label" in entry else {})})
    return out


def scale_of(document: dict, axis: str, style: dict | None = None) -> str:
    """A page's scale on `axis` ("x", "y", "z"), as mpl resolves it: the style's axes.<axis>.scale
    (`style` the page's whole, else the document's own layer over base.toml's "auto"), with "auto" the page's own log
    flag."""
    chosen = (style if style is not None else document.get("style", {})).get("axes", {}).get(axis, {}).get("scale", "auto")
    return chosen if chosen not in ("auto", DEFAULT) else "log" if document.get("page", {}).get(f"log{axis}") else "linear"


def _check_fills(name: str, document: dict, style: dict) -> None:
    """A page's fills: `fill = "zero"` (a curve's look's, else its style's curves.fill) needs a linear or symlog y
    axis, since y = 0 is on neither a log nor a logit one."""
    if scale_of(document, "y", style) not in ("log", "logit"):
        return
    for curve in document["curve"]:
        fill = curve.get("style", {}).get("fill", DEFAULT)
        if (style["curves"]["fill"] if fill == DEFAULT else fill) == "zero":
            raise HeimdallError(f'{name}: fill = "zero" needs a linear or symlog y axis: "axis" fills to the frame\'s bottom',
                                where=f"{name}: curve {curve['label']!r}", hint='fill = "axis", or axes.y.scale = "linear"')


ticks_ok = look.ticks_ok                # an axis's `ticks` grammar


last_ticks = look.last_ticks


def merge_style(*layers: dict, at: str = "") -> dict:
    """Later layers win, key by key, into nested tables; a "default" value sets nothing. An axis's `ticks` is
    one value, never merged: the layer that sets it last wins whole (`look.merge`)."""
    return look.merge("plot", *layers, at=at)


#: Where a page's style comes from, in order (style_of): what an error over the merged style names.
STYLE_LAYERS = "the style: base.toml, then the house's style.toml, [plot].style_file, [plot]'s look keys, the figure's"


def style_of(*layers: dict, base: dict | None = None) -> dict:
    """A page's whole style: base.toml with each layer over it, key by key, in this order (the house's style.toml,
    [plot].style_file, [plot]'s look keys, the figure's). What the mpl backend draws from (Page.style)
    for a page whose [style] is the layers merged. `base`: base.toml as read."""
    style = look.resolve("plot", *layers, base=base_style() if base is None else base, checked=False)   # checked where read
    output = style["output"]
    if (output["aspect"] != "auto") != (output["size"][1] == "auto"):
        given = {key: any(look.DEFAULT != (layer.get("output") or {}).get(key, look.DEFAULT) for layer in layers)
                 for key in ("size", "aspect")}
        said = {key: f"output.{key} = {json.dumps(output[key])} ({'set by a style layer' if given[key] else 'base.toml default'})"
                for key in given}
        width = output["size"][0]
        hint = (f'size = [{width}, "auto"] to keep aspect {output["aspect"]}, or aspect = "auto" to keep the height'
                if output["aspect"] != "auto" else 'aspect = "auto" takes size = [width, height]: give a height, or aspect a number')
        raise HeimdallError(f"the style's {said['size']} and {said['aspect']} do not agree", where=STYLE_LAYERS,
                            hint=f"[output] in a style layer: {hint}")
    return style


def log_ratio_ends(ratio: dict) -> tuple[list, list]:
    """A log ratio pad's range and limits: plot.engine.ratio.log_ends (the engine's, which the drawing reads too)."""
    from plot.engine.ratio import log_ends
    return log_ends(ratio)


def style_file(value: str, assignment: str = "", where: str = "", folder: Path | None = None) -> dict:
    """A style layer from a file: [plot].style_file (beside the errand file, `folder`; configs/<A>/… without one),
    or `heimdall plot --style`."""
    path = (resolve(value, "style_file", assignment=assignment, folder=folder, where=where) if assignment or folder
            else Path(value).resolve())
    if path.suffix != ".toml":
        path = path.with_name(path.name + ".toml")
    try:
        layer = tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError:
        raise HeimdallError(f"no style file {path}", where=where or str(path)) from None
    except tomllib.TOMLDecodeError as error:
        raise HeimdallError(f"cannot parse the style file: {error}", where=str(path)) from None
    check_style(layer, str(path))
    return layer


def house_style() -> dict:
    """The style's layers over base.toml that are not a run's: Himinbjorg's style.toml (every work
    dir's on this machine), then the work dir's style.toml (its studies'), each checked; a [stats] table is stats'
    (`house_stats`), not plot's."""
    return merge_style(*({k: v for k, v in layer.items() if k != STATS} for layer in _house_layers()))


def house_stats() -> dict:
    """Stats' layer of the house's style.toml files (V544): each one's [stats] table, Himinbjorg's then the work dir's."""
    return look.merge("stats", *(layer.get(STATS, {}) for layer in _house_layers()))


def stats_look(stats: dict | None = None) -> dict:
    """Stats' whole look (V544): framework/stats/style.toml, the house's [stats] layers, then the errand's own look keys,
    `[stats] landscape_map` and `summary.density` (S1: they keep their names, read as the errand's layer)."""
    stats = stats or {}
    errand: dict = {}
    if stats.get("landscape_map", DEFAULT) != DEFAULT:
        errand["landscape"] = {"map": stats["landscape_map"]}
    if density := (stats.get("summary") or {}).get("density"):
        errand["summary"] = {"density": density}
    return look.resolve("stats", house_stats(), errand, checked=False)     # each checked where it was read


def stats_formats(errand) -> list[str]:
    """Stats' drawings' formats: `[stats] formats`, else (`default`) [plot]'s (plot_figures.formats_of)."""
    from .plot_figures import formats_of
    value = (getattr(errand, "stats", None) or {}).get("formats", DEFAULT)
    return formats_of(errand.plot) if value == DEFAULT else list(value)


def _house_layers() -> list[dict]:
    from .paths import find_work, himinbjorg
    layers = []
    for path in (himinbjorg() / "style.toml", *([find_work() / "style.toml"] if find_work() else [])):
        if path.is_file():
            try:
                layers.append(copy.deepcopy(_read_style(path, checked=True, branches=True)))
            except tomllib.TOMLDecodeError as error:
                raise HeimdallError(f"cannot parse the style file: {error}", where=str(path)) from None
    return layers


def errand_style(errand) -> dict:
    """What a run changes of the base style: the machine's and the work dir's style.toml, its style_file, then
    [plot]'s own look keys."""
    settings = errand.plot
    where = f"{errand.path}: [plot]"
    named = settings.get("style_file", DEFAULT)
    layer = style_file(named, errand.assignment, f"{where}.style_file", getattr(errand, "folder", None)) if named != DEFAULT else {}
    check_style(look_of(settings), where)
    merged = merge_style(house_style(), layer, look_of(settings))
    whole = merge_style(base_style(), merged)
    check_maps(whole, where)
    check_spreads(whole, where)
    return merged


def look_of(table: dict, base: dict | None = None) -> dict:
    """The look keys of a table of [plot]'s tree ([plot], a set's keys, a figure's): its keys that are base.toml's at
    the same path, nested as base.toml nests them; a style layer. Its other keys are the runner's (what is drawn)."""
    top, base = base is None, base_style() if base is None else base
    out = {}
    for key, value in table.items() if isinstance(table, dict) else ():
        if top and key == MAPS:                     # a [plot]'s own colour maps: a style layer's (plan 21)
            out[key] = value
            continue
        if key not in base:
            continue
        if isinstance(base[key], dict):
            if isinstance(value, dict) and (inner := look_of(value, base[key])):
                out[key] = inner
        else:
            out[key] = value
    return out


def without_look(table: dict, base: dict | None = None) -> dict:
    """A table of [plot]'s tree with its look keys taken out (look_of's): what is drawn, a table emptied by it gone."""
    top, base = base is None, base_style() if base is None else base
    out = {}
    for key, value in table.items():
        if top and key == MAPS or key in base and not isinstance(base[key], dict):
            continue
        if key in base and isinstance(value, dict):
            if inner := without_look(value, base[key]):
                out[key] = inner
            continue
        out[key] = value
    return out


def lay_under(layer: dict, table: dict) -> dict:
    """`table` (a [plot]) with a style layer's look keys under its own: a key it leaves out, or sets to "default", is the
    layer's (a style_file laid into a document's [plot])."""
    out = dict(table)
    for key, value in layer.items():
        if isinstance(value, dict):
            out[key] = lay_under(value, out[key] if isinstance(out.get(key), dict) else {})
        elif out.get(key, DEFAULT) == DEFAULT:
            out[key] = value
    return out


def chosen(name: str, ours, native, tables: tuple):
    """V55: the most specific table that sets a value wins. "default" keeps it as it is: in a child
    (an object's or an overlay's table) it is the parent's value, as if the key were absent; in the
    last table (the top level) it is `native`, set nothing: what the drawing tool does by itself. An errand
    file's own "default" is left out at load (config_chain._unset), so there it is only the layer below.
    "native" (doc:errand-file) is `native` at any level. Nothing set anywhere is `ours`, the runner's default (the schema's). `name` is a path of [plot]'s
    tree ("axes.y.gutter")."""
    for table in tables:
        value = schema.at_path(table, name, DEFAULT)
        if value != DEFAULT:
            return native if value == schema.NATIVE else value
    return native if schema.at_path(tables[-1], name) == DEFAULT else ours
