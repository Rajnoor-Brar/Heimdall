"""The looks' vocabulary (rank 4, round 41, V544, doc:plots-style): framework/schemas/look.toml, every look key of each
owner, its kind and the choices or range of its own; the grammars a kind names (`CHECKS`); and `check`, a style layer
walked against an owner's defaults and checked key by key.

Names and rules only: each owner's values are its own, plot's in framework/schemas/style/base.toml, stats' in
framework/stats/style.toml. A refusal's words are the style's since round 25: "the style has no key", "is not of the
kind base.toml gives it", "must be one of", a bound's own words (`says`), "must be from … to …".
"""

from __future__ import annotations

import functools
import tomllib
from pathlib import Path

from core.primitives import colormaps
from core.errand import schema
from core.primitives.errors import HeimdallError, did_you_mean
from core.primitives.palettes import load as load_palettes
from core.primitives.paths import heimdall_root
from core.errand.sweep_sets import COLOUR_HINT, fill_style_ok, is_colour

TYPES = ("number", "int", "bool", "str", "list", "pair", "any")
DEFAULT = "default"                 # a layer's value that sets nothing: the layer below decides
#: Each owner: its defaults' file (named in an unknown key's hint) and the keys only that file sets.
OWNERS = {"plot": ("framework/schemas/style/base.toml", tuple(schema.BASE_ONLY)),
          "stats": ("framework/stats/style.toml", ())}


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


# ── the file ────────────────────────────────────────────────────────────────────────────────────

@functools.cache
def vocabulary() -> dict:
    """look.toml, checked: each kind's type known and its check a grammar of CHECKS; each key's kind a kind."""
    path = heimdall_root() / "framework" / "schemas" / "look.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise HeimdallError(f"cannot read the looks' vocabulary: {error}", where=str(path)) from None
    kinds = data.get("kinds", {})
    for name, kind in kinds.items():
        if kind.get("type") not in TYPES:
            raise HeimdallError(f"look.toml: kind '{name}' has type {kind.get('type')!r}", where=str(path),
                                hint=f"one of {', '.join(TYPES)}")
        if "check" in kind and kind["check"] not in CHECKS:
            raise HeimdallError(f"look.toml: kind '{name}' names the check '{kind['check']}', which is none",
                                where=str(path), hint=did_you_mean(kind["check"], list(CHECKS)) or f"one of {', '.join(CHECKS)}")
    for owner, keys in data.get("keys", {}).items():
        for key, spec in keys.items():
            if spec.get("kind") not in kinds:
                raise HeimdallError(f"look.toml: [keys.{owner}] '{key}' is of the kind {spec.get('kind')!r}, which is none",
                                    where=str(path), hint=did_you_mean(str(spec.get("kind")), list(kinds)) or "")
    return data


def keys(owner: str) -> dict:
    """An owner's look keys, dotted, each its spec as look.toml writes it."""
    return vocabulary().get("keys", {}).get(owner, {})


def kind_of(owner: str, dotted: str) -> dict:
    """A key's rule: its kind's, with the key's own over it (`kind` names the kind)."""
    spec = keys(owner)[dotted]
    return {**vocabulary()["kinds"][spec["kind"]], **spec}


def choices(owner: str) -> dict:
    """{dotted key: its choices}, the keys that have them (plot_figures.STYLE_CHOICES)."""
    return {k: tuple(s["choices"]) for k, s in keys(owner).items() if "choices" in s}


def ranges(owner: str) -> dict:
    """{dotted key: (min, max)}, the keys told "must be from … to …" (plot_figures.STYLE_RANGES)."""
    return {k: (s["min"], s["max"]) for k, s in keys(owner).items() if s.get("range")}


def of_kind(owner: str, kind: str) -> tuple:
    """The keys of one kind, as look.toml lists them (plot_style.TICKS, MINOR)."""
    return tuple(k for k, s in keys(owner).items() if s["kind"] == kind)


# ── the grammars ────────────────────────────────────────────────────────────────────────────────

def ticks_ok(value) -> bool:
    """An axis's `ticks`: "auto", or a table of `count` (a whole 1 to 99), `interval` (a number above 0) or both."""
    if value == "auto":
        return True
    if not isinstance(value, dict) or not value or set(value) - {"count", "interval"}:
        return False
    count, interval = value.get("count", 1), value.get("interval", 1.0)
    return _int(count) and 1 <= count <= 99 and _number(interval) and interval > 0


def markers() -> dict:
    """framework/schemas/style/markers.toml: each name data.marker takes, {"mpl": its matplotlib marker, "filled": False
    for an open one}."""
    path = heimdall_root() / "framework" / "schemas" / "style" / "markers.toml"
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise HeimdallError(f"cannot read the marker names: {error}", where=str(path)) from None


def _ticks(name, value, spec, where, maps):
    if not ticks_ok(value):
        raise HeimdallError(f"style '{name}' = {value!r} is not \"auto\", {{ count = N }} (1 to 99) or "
                            f"{{ interval = x }} (above 0)", where=where,
                            hint=f"{name} = {{ count = {value} }}" if isinstance(value, int) else "")
    return True


def _spread(name, value, spec, where, maps):
    from painter.scale import spread_of
    try:
        spread_of(value)
    except ValueError:
        raise HeimdallError(f"style '{name}' = {value!r} is not a least spread", where=where,
                            hint='a number 0 or more (0.5), a percentage of the larger end ("1%"), or false') from None
    return True


def _colormap(name, value, spec, where, maps):
    colormaps.check(f"style '{name}'", value, where, names_too=False, user=maps)
    return True


def _palette(name, value, spec, where, maps):
    if not (isinstance(value, str) or isinstance(value, list) and bool(value)):
        return False
    if isinstance(value, str):
        known = load_palettes().curves
        if value not in known:
            raise HeimdallError(f"style '{name}' = {value!r} is not a palette", where=where,
                                hint=f"one of {', '.join(known)} (framework/schemas/style/palettes.toml), or a list of colours")
    elif not all(map(is_colour, value)):
        raise HeimdallError(f"style '{name}' = {value!r} is not a colour", where=where, hint=COLOUR_HINT)
    return True


def _colour(name, value, spec, where, maps):
    if not is_colour(value):
        raise HeimdallError(f"style '{name}' = {value!r} is not a colour", where=where, hint=COLOUR_HINT)
    return True


def _colours(name, value, spec, where, maps):
    if not all(map(is_colour, value)):
        raise HeimdallError(f"style '{name}' = {value!r} is not a colour", where=where, hint=COLOUR_HINT)
    return True


def _background(name, value, spec, where, maps):
    if value != "none" and not is_colour(value):
        raise HeimdallError(f"style '{name}' = {value!r} is not a colour", where=where,
                            hint=COLOUR_HINT + ', or "none" for no background')
    return True


def _marker(name, value, spec, where, maps):
    if value not in markers():
        raise HeimdallError(f"style '{name}' = {value!r} is not a marker", where=where, hint=f"one of {', '.join(markers())}")
    return True


def _lines(name, value, spec, where, maps):
    names = spec["names"]
    if any(v not in names for v in value):
        raise HeimdallError(f"style '{name}' takes {', '.join(names)}, not {value!r}", where=where)
    return True


def _categories() -> dict:
    from stats.metrics import CATEGORIES
    return CATEGORIES


#: The grammars a kind's `check` names. Each (name, value, spec, where, maps) -> False when the value is not of its kind
#: (told in the kind's words), True when it is; one with words of its own raises them.
CHECKS = {
    "ticks": _ticks,
    "minor": lambda n, v, s, w, m: v == "auto" or (_int(v) and 0 <= v <= 99),
    "legend_position": lambda n, v, s, w, m: (len(v) == 2 and all(_number(x) for x in v)) if isinstance(v, list) else isinstance(v, str),
    "output_size": lambda n, v, s, w, m: isinstance(v, list) and len(v) == 2 and _number(v[0]) and (_number(v[1]) or v[1] == "auto"),
    "title_pad": lambda n, v, s, w, m: isinstance(v, list) and len(v) == 2 and all(x == "auto" or (_number(x) and x >= 0) for x in v),
    "unit_range": lambda n, v, s, w, m: isinstance(v, list) and len(v) == 2 and all(_number(x) for x in v) and 0 <= v[0] < v[1] <= 1,
    "fill_style": lambda n, v, s, w, m: fill_style_ok(v),
    "colour_by": lambda n, v, s, w, m: v is False or (isinstance(v, str) and bool(v)),
    "spread": _spread,
    "category_pairs": lambda n, v, s, w, m: v in ("all", "top") or (isinstance(v, list) and bool(v) and all(
        isinstance(p, list) and len(p) == 2 and p[0] != p[1] and all(x in _categories() for x in p) for p in v)),
    "colormap": _colormap,
    "palette": _palette,
    "colour": _colour,
    "colours": _colours,
    "background": _background,
    "marker": _marker,
    "lines": _lines,
}


# ── a layer checked ─────────────────────────────────────────────────────────────────────────────

def _typed(kind: str, value, default) -> bool:
    if kind == "number":
        return _number(value)
    if kind == "int":
        return _int(value)
    if kind == "bool":
        return isinstance(value, bool)
    if kind == "str":
        return isinstance(value, str)
    if kind == "pair":
        return isinstance(value, list) and len(value) == 2 and all(_number(v) for v in value)
    if kind == "list":                    # shaped as the default: numbers of its length, or names
        return isinstance(value, list) and bool(value) and (
            len(value) == len(default) and all(_number(v) for v in value) if all(_number(v) for v in default)
            else all(isinstance(v, (str, int)) and not isinstance(v, bool) for v in value))
    return True


def _within(value, spec) -> bool:
    """`above`, `min` and `max`: of a number, or of each number of a list."""
    numbers = [v for v in value if _number(v)] if isinstance(value, list) else [value] if _number(value) else []
    return all(("above" not in spec or v > spec["above"]) and ("min" not in spec or v >= spec["min"])
               and ("max" not in spec or v <= spec["max"]) for v in numbers)


def check_value(owner: str, name: str, value, default, where: str, maps=None) -> None:
    """One key's value against its rule (`kind_of`): its type and grammar, its bounds, its choices, its range."""
    spec = kind_of(owner, name)
    check = CHECKS.get(spec.get("check", ""))
    bounded = any(b in spec for b in ("above", "min", "max"))
    if spec.get("auto") and value == "auto":
        ok = True
    else:
        ok = _typed(spec["type"], value, default) and (check is None or check(name, value, spec, where, maps))
        if ok and bounded and not spec.get("says") and not spec.get("range"):
            ok = _within(value, spec)
    if spec.get("check") in ("ticks", "colormap"):
        return
    if not ok:
        raise HeimdallError(f"style '{name}' = {value!r} is not of the kind {OWNERS[owner][0].rpartition('/')[2]} "
                            f"gives it ({default!r})", where=where)
    if spec.get("says") and not _within(value, spec):
        raise HeimdallError(f"style '{name}' = {value!r}: {spec['says']}", where=where)
    if "choices" in spec and isinstance(value, str) and value not in spec["choices"]:
        raise HeimdallError(f"style '{name}' must be one of {', '.join(spec['choices'])}, not '{value}'", where=where)
    if spec.get("range") and not spec["min"] <= value <= spec["max"]:
        raise HeimdallError(f"style '{name}' = {value!r} must be from {spec['min']} to {spec['max']}", where=where)


def check(owner: str, layer: dict, where: str, defaults: dict, at: str = "") -> None:
    """A style layer names only keys its owner's defaults have, each a value its rule takes (`check_value`); a table for
    a table. `defaults`: the owner's (plot's base.toml, stats' style.toml); a layer's own [colormaps], at its top, is
    checked whole, and a map key's name left to the merged style (plot_style.check_maps)."""
    file, own_only = OWNERS[owner]
    for key, value in layer.items():
        name = f"{at}.{key}" if at else key
        if not at and key == colormaps.MAPS:        # the layer's own colour maps (plan 21)
            colormaps.check_user(value, where)
            continue
        if not at and key == VIEW and owner == "stats" and isinstance(value, dict):   # a view's own [layout] keys
            _check_views(value, where, defaults)
            continue
        if key in defaults and value == DEFAULT:   # set nothing: the layer below, at last the defaults, decides
            continue
        if key not in defaults:
            raise HeimdallError(f"the style has no key '{name}'", where=where,
                                hint=did_you_mean(key, list(defaults)) or f"{file} has: {', '.join(defaults)}")
        mine = defaults[key]
        if name in own_only:
            raise HeimdallError(f"style '{name}' is {Path(file).name}'s own: no style sets it", where=where,
                                hint="ratio.range and ratio.limits, above 0, are a log ratio pad's to set")
        if name in keys(owner) and kind_of(owner, name)["type"] == "any" or not (isinstance(mine, dict) or isinstance(value, dict)):
            check_value(owner, name, value, mine, where)
            continue
        if not (isinstance(mine, dict) and isinstance(value, dict)):
            raise HeimdallError(f"style '{name}' must be {'a table' if isinstance(mine, dict) else 'a value'}", where=where)
        check(owner, value, where, mine, name)


#: stats' table of a view's own [layout] keys, [view.<view>] (the developer's, 2026-12-09): `layout_of` lays them over.
VIEW = "view"


def _check_views(layer: dict, where: str, defaults: dict) -> None:
    """[view.<view>]: each a view of the catalogue, each holding [layout]'s keys alone."""
    from stats import views
    known = list(views.catalogue())
    for name, keys in layer.items():
        if name not in known:
            raise HeimdallError(f"the style has no view '{name}' for [{VIEW}.{name}]", where=where,
                                hint=did_you_mean(name, known) or f"the views: {', '.join(known)}")
        if not isinstance(keys, dict):
            raise HeimdallError(f"style '{VIEW}.{name}' must be a table of [layout]'s keys", where=where)
        check("stats", keys, where, defaults.get("layout", {}), "layout")


def layout_of(look: dict, view_id: str) -> dict:
    """A view's [layout]: stats' [layout] with its own [view.<view>] over it (a declared view's, `metric:<m>:<q>`, its
    family's, `metric`, then its own)."""
    own = look.get(VIEW, {})
    return merge("stats", look.get("layout", {}), own.get(view_id.partition(":")[0], {}) if ":" in view_id else {},
                 own.get(view_id, {}), at="layout")


# ── an owner's look: its defaults with the layers over them ──────────────────────────────────────

def last_ticks(value):
    """`ticks` as set last: a table keeps only its last key (count or interval, as written), so a later layer's
    either one overrides the other; "auto" overrides both."""
    if isinstance(value, dict) and value:
        key = list(value)[-1]
        return {key: value[key]}
    return value


def merge(owner: str, *layers: dict, at: str = "") -> dict:
    """Later layers win, key by key, into nested tables; a "default" value sets nothing. A `ticks` key is one value,
    never merged: the layer that sets it last wins whole (`last_ticks`)."""
    out: dict = {}
    whole = of_kind(owner, "ticks")
    for layer in layers:
        for key, value in layer.items():
            name = f"{at}.{key}" if at else key
            if value == DEFAULT:
                continue
            if name in whole:
                out[key] = last_ticks(value)
                continue
            out[key] = merge(owner, out.get(key, {}), value, at=name) if isinstance(value, dict) else value
    return out


def defaults(owner: str) -> dict:
    """An owner's defaults, a fresh copy: plot's base.toml, stats' framework/stats/style.toml."""
    import copy
    return copy.deepcopy(_defaults(owner, (heimdall_root() / OWNERS[owner][0]).read_text(encoding="utf-8")))


@functools.cache
def _defaults(owner: str, text: str) -> dict:
    return tomllib.loads(text)


def resolve(owner: str, *layers: dict, base: dict | None = None, checked: bool = True) -> dict:
    """An owner's whole look (V544): its defaults (`base`, when the caller has read them), then each layer, the last
    winning, key by key. Each layer is checked against the owner's keys unless the caller checked it where it was
    read (`checked=False`)."""
    base = defaults(owner) if base is None else base
    if checked:
        for layer in layers:
            check(owner, layer, f"the {owner} look", base)
    return merge(owner, base, *layers)
