"""The colour maps (rank 0, design plan 21): one registry for every key that takes a colour map (heat.map,
curves.colormap, [stats] landscape_map, palettes.toml's [report] scale and ratio), every map from a TOML file or from
matplotlib; no map's name or table is written in Python.

- matplotlib's own: their names in framework/schemas/style/colormaps_matplotlib.toml, generated from `matplotlib.colormaps`
  (`make colormaps`), so a name is checked without importing matplotlib;
- framework/schemas/style/colormaps.toml: [crameri], Fabio Crameri's tables; [heimdall], Heimdall's own (the report's scales);
- a style layer's [colormaps] (`user`): a name and its stops.

A colour map's value is a name (any of them, `_r` for its reverse) or its stops: a list of colours, each "#rrggbb" or
"#rrggbbaa", or a one-entry table { "<position>" = colour }. A plain colour is spaced evenly between its positioned
neighbours, the ends at 0 and 1 unless positioned; positions rise, each from 0 to 1; at least two stops.
"""

from __future__ import annotations

import functools
import re
import tomllib

from .errors import HeimdallError
from .paths import heimdall_root

COLOUR = re.compile(r"#[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?")
REVERSED = "_r"
STOPS_HINT = 'a list of colours, each "#rrggbb" or {"0.3" = "#rrggbb"} at a position: map = ["#ffffff", {"0.3" = "#fdd49e"}, "#7f0000"]'
SOURCES = ("matplotlib", "crameri", "heimdall")
#: The style's look keys that take a colour map (base.toml's), and a style layer's own maps' table.
MAP_KEYS = ("heat.map", "curves.colormap")
MAPS = "colormaps"


def _folder():
    return heimdall_root() / "framework" / "schemas" / "style"


def _read(name: str) -> dict:
    where = _folder() / name
    try:
        return tomllib.loads(where.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise HeimdallError(f"cannot read the colour maps: {error}", where=str(where)) from None


@functools.cache
def shipped() -> dict[str, dict[str, list]]:
    """Every shipped map by its source: {"matplotlib": {name: []}, "crameri": {name: stops}, "heimdall": {…}}. A
    matplotlib map's stops are matplotlib's, so its entry is empty. Each shipped table is checked once."""
    names = _read("colormaps_matplotlib.toml").get("matplotlib", {}).get("names", [])
    own = _read("colormaps.toml")
    out = {"matplotlib": {n: [] for n in names}}
    for source in SOURCES[1:]:
        out[source] = {}
        for name, stops in own.get(source, {}).items():
            stops_of(stops, f"colormaps.toml [{source}] {name}")
            out[source][name] = stops
    return out


def source_of(name: str) -> str:
    """The source of a shipped map's name (its `_r` too), or ""."""
    base = name[:-len(REVERSED)] if name.endswith(REVERSED) else name
    return next((s for s in SOURCES if base in shipped()[s]), "")


def known(user: dict | None = None) -> list[str]:
    """Every map's name, shipped and the user's, without the `_r` each also has."""
    return [n for s in SOURCES for n in shipped()[s]] + list(user or {})


def stops_of(value: list, where: str) -> list[tuple[float, str]]:
    """A list of stops as (position, colour), each position placed: a plain colour evenly between its positioned
    neighbours. Refused, naming `where`, when it is not stops (STOPS_HINT)."""
    if not isinstance(value, list) or len(value) < 2:
        raise HeimdallError(f"{where}: a colour map's stops are a list of at least two", where=where, hint=STOPS_HINT)
    at: list = []
    colours: list[str] = []
    for item in value:
        if isinstance(item, str):
            at.append(None)
            colours.append(item)
            continue
        if not isinstance(item, dict) or len(item) != 1:
            raise HeimdallError(f"{where}: a stop {item!r} is a colour or one {{\"<position>\" = colour}}", where=where,
                                hint=STOPS_HINT)
        (key, colour), = item.items()
        if isinstance(colour, dict):                  # {0.3 = …}, unquoted: TOML's dotted key {"0": {"3": …}}
            raise HeimdallError(f"{where}: a stop's position must be quoted: {{0.3 = …}} reads as a dotted key", where=where,
                                hint='{"0.3" = "#ff2200"}')
        try:
            position = float(key)
        except ValueError:
            raise HeimdallError(f"{where}: a stop's position {key!r} is not a number", where=where, hint=STOPS_HINT) from None
        if not 0.0 <= position <= 1.0:
            raise HeimdallError(f"{where}: a stop's position {key} is not from 0 to 1", where=where)
        at.append(position)
        colours.append(colour)
    for colour in colours:
        if not (isinstance(colour, str) and COLOUR.fullmatch(colour)):
            raise HeimdallError(f"{where}: {colour!r} is not a colour", where=where,
                                hint='write it as "#rrggbb", or "#rrggbbaa" with an alpha')
    if at[0] is None:
        at[0] = 0.0
    if at[-1] is None:
        at[-1] = 1.0
    known_at = [i for i, p in enumerate(at) if p is not None]
    for a, b in zip(known_at, known_at[1:]):
        if at[b] < at[a]:
            raise HeimdallError(f"{where}: the stops' positions fall ({at[a]} then {at[b]})", where=where,
                                hint="positions rise from the first stop to the last")
        for i in range(a + 1, b):
            at[i] = at[a] + (at[b] - at[a]) * (i - a) / (b - a)
    return list(zip(at, colours))


def check(name: str, value, where: str, user: dict | None = None, names_too: bool = True) -> None:
    """A colour map key's value: a known name (with `_r`), or its stops. `names_too=False` leaves an unknown name to
    the merged style (a name another layer's [colormaps] defines)."""
    if isinstance(value, list):
        stops_of(value, f"{where}: {name}")
        return
    if not isinstance(value, str) or not value:
        raise HeimdallError(f"{name} = {value!r} is a colour map's name or its stops", where=where, hint=STOPS_HINT)
    base = value[:-len(REVERSED)] if value.endswith(REVERSED) else value
    if names_too and not source_of(value) and base not in (user or {}):
        raise HeimdallError(f"{name} = {value!r} is not a colour map", where=where,
                            hint="docs/reference/colormaps.md lists every name (each also with _r, reversed); "
                                 "or name a style's [colormaps], or give the stops")


def check_user(table, where: str) -> None:
    """A style layer's [colormaps]: each a new name (none of matplotlib's or the shipped) and its stops."""
    if not isinstance(table, dict):
        raise HeimdallError("[colormaps] is a table of names and their stops", where=where,
                            hint='[colormaps]\nember = ["#ffffff", "#ef6548", "#7f0000"]')
    for name, stops in table.items():
        if name.endswith(REVERSED):
            raise HeimdallError(f"colormaps.{name}: a name ending _r is the reverse of another", where=where)
        if source_of(name):
            raise HeimdallError(f"colormaps.{name} is {source_of(name)}'s already", where=where,
                                hint="give your own map a name of its own")
        stops_of(stops, f"{where}: colormaps.{name}")


def stops(value, user: dict | None = None, where: str = "the style") -> list[tuple[float, str]] | None:
    """A map's stops as (position, colour), reversed for `_r`; None for a matplotlib map (its own)."""
    if isinstance(value, list):
        return stops_of(value, where)
    reverse = value.endswith(REVERSED)
    base = value[:-len(REVERSED)] if reverse else value
    source = source_of(value)
    if source == "matplotlib":
        return None
    table = shipped()[source][base] if source else (user or {}).get(base)
    if table is None:
        check("colour map", value, where, user)
    placed = stops_of(table, where)
    return [(1.0 - p, c) for p, c in reversed(placed)] if reverse else placed


def colormap(value, user: dict | None = None, where: str = "the style"):
    """A matplotlib Colormap: matplotlib's own by name; a shipped table of 256 even stops as listed; any other stops
    interpolated linearly."""
    import matplotlib as mpl
    placed = stops(value, user, where)
    if placed is None:
        return mpl.colormaps[value]
    name = value if isinstance(value, str) else "stops"
    even = len(placed) == 256 and all(abs(p - i / 255) < 1e-9 for i, (p, _) in enumerate(placed))
    if even:
        return mpl.colors.ListedColormap([c for _, c in placed], name=name)
    return mpl.colors.LinearSegmentedColormap.from_list(name, [(p, c) for p, c in placed], N=256)


def rgb(colour: str) -> tuple[float, ...]:
    """'#rrggbb' or '#rrggbbaa' as (r, g, b), each 0 to 1."""
    return tuple(int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))


def sample(value, fraction: float, user: dict | None = None, where: str = "the style") -> tuple[float, ...]:
    """The (r, g, b) at `fraction` (0 to 1, clipped) of a map: between two stops, linearly and exactly (the report's
    shades as before plan 21); a matplotlib map by matplotlib."""
    f = min(max(float(fraction), 0.0), 1.0)
    placed = stops(value, user, where)
    if placed is None:
        import matplotlib as mpl
        return tuple(float(v) for v in mpl.colormaps[value](f)[:3])
    for (p0, c0), (p1, c1) in zip(placed, placed[1:]):
        if f <= p1:
            t = 0.0 if p1 == p0 else (f - p0) / (p1 - p0)
            return tuple(a + (b - a) * t for a, b in zip(rgb(c0), rgb(c1)))
    return rgb(placed[-1][1])


def matplotlib_names() -> list[str]:
    """matplotlib's map names without their `_r`, sorted: colormaps_matplotlib.toml's, as `make colormaps` writes it."""
    import matplotlib
    every = set(matplotlib.colormaps)
    return sorted((n for n in every if not (n.endswith(REVERSED) and n[:-len(REVERSED)] in every)), key=str.lower)


def write_matplotlib_names() -> None:
    """framework/schemas/style/colormaps_matplotlib.toml, generated: never written by hand."""
    import matplotlib
    names = matplotlib_names()
    lines = ["# framework/schemas/style/colormaps_matplotlib.toml: GENERATED by `make colormaps` (runner.colormaps) from",
             f"# matplotlib {matplotlib.__version__}'s colormaps; never edit by hand. Each name also has its _r, reversed.",
             "", "[matplotlib]", "names = ["]
    for i in range(0, len(names), 8):
        lines.append("    " + ", ".join(f'"{n}"' for n in names[i:i + 8]) + ",")
    lines.append("]")
    (_folder() / "colormaps_matplotlib.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write_matplotlib_names()
