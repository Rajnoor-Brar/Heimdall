"""A page's style (rank 4), doc:plots-style: framework/plot/style/base.toml, and over it only what is
changed: Himinbjorg's style.toml, the work dir's style.toml, the [plot].style_file, then [plot]'s look keys, then its
figure's, each checked against base.toml's keys and types; the palettes, markers, fills and titles a page reads."""

from __future__ import annotations

import copy
import functools
import tomllib
from pathlib import Path

from . import colormaps, hepfiles, schema
from .errors import HeimdallError, did_you_mean
from .labels import canonical
from .palettes import load as load_palettes
from .paths import heimdall_root, resolve
from .plot_figures import CURVE_LINES, DEFAULT, STYLE_CHOICES, STYLE_RANGES, TITLE_SLOTS
from .sweep_sets import COLOUR_HINT, _filter_shape, check_curve_style, fill_style_ok, is_colour, values_of
from .sweep_sets import resolve as filter_values


# ── the style: framework/plot/style/base.toml and the layers over it ─────────────────────────────

def _read_style(path: Path, checked: bool = False) -> dict:
    """A style file parsed (and with `checked`, its keys checked) once a content: the file is read each time, which is
    cheap, and parsed again only when it changed. Keyed by the text, not the mtime, whose tick of a few ms lets two
    writes share one. The table is shared: callers hand out a copy."""
    return _parsed_style(str(path), path.read_text(encoding="utf-8"), checked)


@functools.cache
def _parsed_style(where: str, text: str, checked: bool) -> dict:
    """`_read_style`'s cache. A failure is not kept."""
    layer = tomllib.loads(text)
    if checked:
        check_style(layer, where)
    return layer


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


def markers() -> dict:
    """framework/plot/style/markers.toml: each name data.marker takes, {"mpl": its matplotlib marker, "filled": False
    for an open one}."""
    path = heimdall_root() / "framework" / "plot" / "style" / "markers.toml"
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise HeimdallError(f"cannot read the marker names: {error}", where=str(path)) from None


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


#: The keys of an axis's ticks, one grammar each (round 25): labelled ticks ("auto", or a table of `count`, at most N a
#: round step apart, or `interval`, a step of its own; whichever is set last wins) and the gaps a step is cut into
#: ("auto", N, 0 for none).
TICKS = ("axes.x.ticks", "axes.y.ticks", "ratio.ticks")
MINOR = ("axes.x.minor", "axes.y.minor", "ratio.minor")

BASE_ONLY = schema.BASE_ONLY

#: A style layer's own colour maps (design plan 21): [colormaps] at its top, each a name and its stops, named by any
#: colour map key (MAP_KEYS: a name, with _r, or its stops). Not base.toml's: base.toml has none.
MAPS, MAP_KEYS = colormaps.MAPS, colormaps.MAP_KEYS

#: The values no drawing can use, refused at `check`: (the test, what it asks), for a value of the right kind.
BOUNDS = {
    "axes.frame_width": (lambda v: v > 0, "must be above 0 points"),
    "output.dpi": (lambda v: v > 0, "must be above 0"),
    "output.size": (lambda v: v[0] > 0 and (v[1] == "auto" or v[1] > 0), "each side must be above 0 inches"),
    "ratio.heights": (lambda v: all(h > 0 for h in v), "each height must be above 0"),
    "ratio.gap": (lambda v: v >= 0, "must be 0 or more points"),
    "axes.y.margin": (lambda v: v >= 0, "must be 0 or more"),
}


def check_style(layer: dict, where: str, base: dict | None = None, at: str = "") -> None:
    """A style layer names only keys base.toml has, each a value of the same kind: a number for a
    number, a pair for a pair, a list for the palette. legend.position is "auto", a corner or [x, y]."""
    base = base_style() if base is None else base
    for key, value in layer.items():
        name = f"{at}.{key}" if at else key
        if not at and key == MAPS:                  # the layer's own colour maps (plan 21)
            colormaps.check_user(value, where)
            continue
        if key in base and value == DEFAULT:        # set nothing: the layer below, at last base.toml, decides
            continue
        if key not in base:
            raise HeimdallError(f"the style has no key '{name}'", where=where,
                           hint=did_you_mean(key, list(base)) or f"framework/plot/style/base.toml has: {', '.join(base)}")
        mine = base[key]
        if name in BASE_ONLY:
            raise HeimdallError(f"style '{name}' is base.toml's own: no style sets it", where=where,
                                hint="ratio.range and ratio.limits, above 0, are a log ratio pad's to set")
        if name in TICKS:                           # "auto" | {count = N} | {interval = x} (round 25)
            if not ticks_ok(value):
                raise HeimdallError(f"style '{name}' = {value!r} is not \"auto\", {{ count = N }} (1 to 99) or "
                                    f"{{ interval = x }} (above 0)", where=where,
                                    hint=f"{name} = {{ count = {value} }}" if isinstance(value, int) else "")
            continue
        if isinstance(mine, dict) or isinstance(value, dict):
            if not (isinstance(mine, dict) and isinstance(value, dict)):
                raise HeimdallError(f"style '{name}' must be {'a table' if isinstance(mine, dict) else 'a value'}", where=where)
            check_style(value, where, mine, name)
            continue
        if name == "legend.position" and isinstance(value, list):
            ok = len(value) == 2 and all(_number(v) for v in value)
        elif name == "output.size":                 # [width, height], or [width, "auto"] with output.aspect
            ok = isinstance(value, list) and len(value) == 2 and _number(value[0]) and (_number(value[1]) or value[1] == "auto")
        elif name == "output.aspect":
            ok = value == "auto" or (_number(value) and value > 0)
        elif name == "axes.symlog_linear":
            ok = _number(value) and value > 0
        elif name == "curves.palette":              # a palette's name, or the colours themselves
            ok = isinstance(value, str) or isinstance(value, list) and bool(value)
        elif name in MAP_KEYS:                      # a colour map: a name (with _r), or its stops (plan 21)
            mine_maps = layer.get(MAPS) if not at else None
            colormaps.check(f"style '{name}'", value, where, names_too=False, user=mine_maps)
            continue
        elif name == "curves.colormap_range":       # a part of the map, 0 <= lo < hi <= 1 (plan 21)
            ok = isinstance(value, list) and len(value) == 2 and all(_number(v) for v in value) and 0 <= value[0] < value[1] <= 1
        elif name in MINOR:
            ok = value == "auto" or (isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 99)
        elif name == "curves.fill_style":           # solid | outline | hatch:<pattern> (round 28)
            ok = fill_style_ok(value)
        elif name == "legend.header_gap":           # points, or "auto": the entries' own gap (round 28)
            ok = value == "auto" or (_number(value) and value >= 0)
        elif name == "legend.scale":
            ok = _number(value) and value > 0
        elif name == "axes.x.category_rotation":    # degrees, or "auto": 0, or 45 where the names collide
            ok = value == "auto" or (_number(value) and -90 <= value <= 90)
        elif name == "curves.colour_by":            # "auto", a quantity's name, or false (round 33)
            ok = value is False or (isinstance(value, str) and bool(value))
        elif name == "curves.colour_by_after":      # a whole number of curves
            ok = isinstance(value, int) and not isinstance(value, bool) and value >= 0
        elif name == "axes.x.flow_max":             # a whole number of curves, at least 1 (round 32 C7)
            ok = isinstance(value, int) and not isinstance(value, bool) and value >= 1
        elif name == "axes.title_pad":              # points, or "auto", each side
            ok = isinstance(value, list) and len(value) == 2 and all(v == "auto" or (_number(v) and v >= 0) for v in value)
        elif _number(mine):
            ok = _number(value)
        elif isinstance(mine, list):
            ok = isinstance(value, list) and bool(value) and (
                len(value) == len(mine) and all(_number(v) for v in value) if all(_number(v) for v in mine)
                else all(isinstance(v, (str, int)) and not isinstance(v, bool) for v in value))
        else:
            ok = type(value) is type(mine)
        if not ok:
            raise HeimdallError(f"style '{name}' = {value!r} is not of the kind base.toml gives it ({mine!r})", where=where)
        if name in BOUNDS and not BOUNDS[name][0](value):
            raise HeimdallError(f"style '{name}' = {value!r}: {BOUNDS[name][1]}", where=where)
        if name in STYLE_CHOICES and isinstance(value, str) and value not in STYLE_CHOICES[name]:
            raise HeimdallError(f"style '{name}' must be one of {', '.join(STYLE_CHOICES[name])}, not '{value}'", where=where)
        if name == "data.marker" and value not in markers():
            raise HeimdallError(f"style 'data.marker' = {value!r} is not a marker", where=where,
                                hint=f"one of {', '.join(markers())}")
        if name == "output.background" and value != "none" and not is_colour(value):
            raise HeimdallError(f"style 'output.background' = {value!r} is not a colour", where=where,
                                hint=COLOUR_HINT + ', or "none" for no background')
        if name == "curves.palette" and isinstance(value, str):
            if value not in palettes():
                raise HeimdallError(f"style 'curves.palette' = {value!r} is not a palette", where=where,
                                    hint=f"one of {', '.join(palettes())} (framework/plot/palettes.toml), or a list of colours")
        elif name in ("curves.palette", "data.colour") and not all(map(is_colour, value if isinstance(value, list) else [value])):
            raise HeimdallError(f"style '{name}' = {value!r} is not a colour", where=where, hint=COLOUR_HINT)
        if name == "curves.lines" and any(v not in CURVE_LINES for v in value):
            raise HeimdallError(f"style 'curves.lines' takes {', '.join(CURVE_LINES)}, not {value!r}", where=where)
        if name in STYLE_RANGES and not STYLE_RANGES[name][0] <= value <= STYLE_RANGES[name][1]:
            raise HeimdallError(f"style '{name}' = {value!r} must be from {STYLE_RANGES[name][0]} to {STYLE_RANGES[name][1]}",
                                where=where)


def check_maps(style: dict, where: str) -> None:
    """A merged style's colour map keys (MAP_KEYS), each a name its layers know: matplotlib's, the shipped, or a
    layer's [colormaps] (`check_style` leaves a name to this, since another layer may define it)."""
    for name in MAP_KEYS:
        table, key = name.split(".")
        value = style.get(table, {}).get(key, DEFAULT)
        if value != DEFAULT:
            colormaps.check(f"style '{name}'", value, where, user=style.get(MAPS))


def colormap_of(style: dict, name: str):
    """A page's colour map at the look key `name` (MAP_KEYS'), as matplotlib draws it."""
    table, key = name.split(".")
    return colormaps.colormap(style[table][key], style.get(MAPS), where=f"style '{name}'")


#: A curves.between entry's keys: its two curve filters, then how it is drawn.
#: The analysis's own Title's slot: titles.native, a slot or "none" (the schema's [titles.native]).
TITLE_NATIVE = "native"


def check_titles(titles, where: str) -> None:
    """A titles table ([plot]'s, a set's, a figure's) at plan time: its keys TITLE_SLOTS, each a string, and
    `native`, a slot or "none"."""
    if titles == DEFAULT:
        return
    if not isinstance(titles, dict):
        raise HeimdallError("titles is a table of the slots around the frame", where=f"{where}.titles",
                            hint=f'titles = {{ top_center = "…" }}; its keys: {", ".join(TITLE_SLOTS)}')
    for slot, text in titles.items():
        if slot == TITLE_NATIVE:
            if text not in (*TITLE_SLOTS, "none", DEFAULT):
                raise HeimdallError(f"titles.native = {text!r} is no slot", where=f"{where}.titles.native",
                                    hint=did_you_mean(str(text), [*TITLE_SLOTS, "none"]) or f"a slot ({', '.join(TITLE_SLOTS)}) or \"none\"")
            continue
        if slot not in TITLE_SLOTS:
            raise HeimdallError(f"titles has no slot '{slot}'", where=f"{where}.titles",
                                hint=did_you_mean(slot, list(TITLE_SLOTS)) or f"its slots: {', '.join(TITLE_SLOTS)}")
        if not isinstance(text, str):
            raise HeimdallError(f"titles.{slot} is text", where=f"{where}.titles.{slot}")


def titles_of(tables: tuple, title: str) -> dict:
    """A page's seven slots, each from the most specific of `tables` that sets it (a figure's titles, then the set's
    over [plot]'s, V55's rule per slot); the analysis's own Title (`title`, the .plot's) is the slot titles.native
    names (top_left unless set) when none does."""
    layers = tuple(t.get("titles") if isinstance(t.get("titles"), dict) else {} for t in tables)
    native = native_slot(tables)
    return {slot: chosen(slot, title if slot == native else "", title if slot == native else "", layers)
            for slot in TITLE_SLOTS}


def native_slot(tables: tuple) -> str:
    """titles.native of the most specific of `tables` that sets it: the slot of the analysis's own Title, or "none";
    "native" is mkhtml's place, top_center."""
    layers = tuple(t.get("titles") if isinstance(t.get("titles"), dict) else {} for t in tables)
    return chosen(TITLE_NATIVE, schema.default("titles", TITLE_NATIVE), "top_center", layers)


FILL_BETWEEN_KEYS = ("from", "to", "colour", "alpha", "label")


def check_fill_between(errand, entries, where: str) -> None:
    """A curves.between list ([plot]'s, a set's, a figure's) at plan time: each entry's keys FILL_BETWEEN_KEYS; `from` and
    `to` curve filters naming the errand's quantities and tags; `colour` a colour (sweep_sets.COLOUR); `alpha` from 0 to
    1; `label` text. Which curves they match is each page's (fill_between_of)."""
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


def ticks_ok(value) -> bool:
    """An axis's `ticks`: "auto", or a table of `count` (a whole 1 to 99), `interval` (a number above 0) or both."""
    if value == "auto":
        return True
    if not isinstance(value, dict) or not value or set(value) - {"count", "interval"}:
        return False
    count, interval = value.get("count", 1), value.get("interval", 1.0)
    return (isinstance(count, int) and not isinstance(count, bool) and 1 <= count <= 99
            and _number(interval) and interval > 0)


def last_ticks(value):
    """`ticks` as set last: a table keeps only its last key (count or interval, as written), so a later layer's
    either one overrides the other; "auto" overrides both."""
    if isinstance(value, dict) and value:
        key = list(value)[-1]
        return {key: value[key]}
    return value


def merge_style(*layers: dict, at: str = "") -> dict:
    """Later layers win, key by key, into nested tables; a "default" value sets nothing. An axis's `ticks` is
    one value, never merged: the layer that sets it last wins whole (`last_ticks`)."""
    out: dict = {}
    for layer in layers:
        for key, value in layer.items():
            name = f"{at}.{key}" if at else key
            if value == DEFAULT:
                continue
            if name in TICKS:
                out[key] = last_ticks(value)
                continue
            out[key] = merge_style(out.get(key, {}), value, at=name) if isinstance(value, dict) else value
    return out


def style_of(*layers: dict, base: dict | None = None) -> dict:
    """A page's whole style: base.toml with each layer over it, key by key, in this order (the house's style.toml,
    [plot].style_file, [plot]'s look keys, the figure's). What the mpl backend draws from (Page.style)
    for a page whose [style] is the layers merged. `base`: base.toml as read."""
    style = merge_style(base_style() if base is None else base, *layers)
    output = style["output"]
    if (output["aspect"] != "auto") != (output["size"][1] == "auto"):
        raise HeimdallError(f"the style's output.size = {output['size']!r} and output.aspect = {output['aspect']!r} do not agree",
                            where="the style", hint='a number output.aspect takes output.size = [width, "auto"], and only it')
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
    dir's on this machine), then the work dir's style.toml (its studies'), each checked."""
    from .paths import find_work, himinbjorg
    layers = []
    for path in (himinbjorg() / "style.toml", *([find_work() / "style.toml"] if find_work() else [])):
        if path.is_file():
            try:
                layers.append(copy.deepcopy(_read_style(path, checked=True)))
            except tomllib.TOMLDecodeError as error:
                raise HeimdallError(f"cannot parse the style file: {error}", where=str(path)) from None
    return merge_style(*layers)


def errand_style(errand) -> dict:
    """What a run changes of the base style: the machine's and the work dir's style.toml, its style_file, then
    [plot]'s own look keys."""
    settings = errand.plot
    where = f"{errand.path}: [plot]"
    named = settings.get("style_file", DEFAULT)
    layer = style_file(named, errand.assignment, f"{where}.style_file", getattr(errand, "folder", None)) if named != DEFAULT else {}
    check_style(look_of(settings), where)
    merged = merge_style(house_style(), layer, look_of(settings))
    check_maps(merge_style(base_style(), merged), where)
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
