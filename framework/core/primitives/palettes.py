"""framework/schemas/style/palettes.toml, read once (rank 0): every colour Heimdall draws with, and the terminal's styles.

`load()` is the one reader on the Python side: the curves' palettes (`plot_style.palettes`, the mpl backend),
axes.grid's colours (the mpl backend), a working file's (round 35), the report's colours (framework/painter/figures,
report.py) and the terminal's styles (house_status). A colour that is not #rrggbb, or #rrggbbaa where a palette allows it, is refused,
naming its key: the report's colours are opaque.
"""

from __future__ import annotations

import functools
import re
import tomllib
from dataclasses import dataclass, field

from . import colormaps
from .errors import HeimdallError
from .paths import heimdall_root

COLOUR = re.compile(r"#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?")
OPAQUE = re.compile(r"#[0-9a-fA-F]{6}")
#: [report]'s keys, each one colour, or (above, below) for the cut bars.
REPORT = ("ink", "muted", "grid", "surface", "series", "accent", "bar_above", "bar_below", "bar_too_big", "bar_wild",
          "code_number", "code_keyword")
#: [report]'s colour maps (design plan 21): a colour map's name or stops, core.primitives.colormaps's.
REPORT_MAPS = ("scale", "ratio")
PAIRS = ("bar_too_big", "bar_wild")
#: [working]'s keys (round 35): a page's working file.
WORKING = ("shade", "span", "box")


@dataclass(frozen=True)
class Palettes:
    curves: dict[str, list[str]]           # [palettes]: a name, its colours first to last
    grid: dict[str, str]                   # [grid]: major, minor
    report: dict[str, object]              # [report]: REPORT's keys and REPORT_MAPS'
    terminal: dict[str, dict[str, str]]    # [terminal]: state and count, each word's rich style
    working: dict[str, str] = field(default_factory=dict)    # [working]: WORKING's keys

    def rgb(self, key: str) -> tuple[float, float, float]:
        """A [report] colour as matplotlib's (r, g, b), each 0 to 1."""
        colour = str(self.report[key])
        return tuple(int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))


def path():
    return heimdall_root() / "framework" / "schemas" / "style" / "palettes.toml"


@functools.cache
def load() -> Palettes:
    where = path()
    try:
        table = tomllib.loads(where.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise HeimdallError(f"cannot read the palettes: {error}", where=str(where)) from None

    def refuse(key: str, value, what: str):
        raise HeimdallError(f"{key} = {value!r} is not {what}", where=str(where))

    curves = table.get("palettes", {})
    for name, colours in curves.items():
        if not (isinstance(colours, list) and colours and all(isinstance(c, str) and COLOUR.fullmatch(c) for c in colours)):
            refuse(f"palettes.{name}", colours, "a list of #rrggbb or #rrggbbaa")
    grid = table.get("grid", {})
    for key in ("major", "minor"):
        if not (isinstance(grid.get(key), str) and OPAQUE.fullmatch(grid[key])):
            refuse(f"grid.{key}", grid.get(key), "#rrggbb")
    report = table.get("report", {})
    for key in REPORT:
        value = report.get(key)
        ok = (isinstance(value, list) and len(value) == 2 and all(isinstance(v, str) and OPAQUE.fullmatch(v) for v in value)
              if key in PAIRS else isinstance(value, str) and OPAQUE.fullmatch(value))
        if not ok:
            refuse(f"report.{key}", value, "two opaque colours, #rrggbb" if key in PAIRS else "an opaque colour, #rrggbb")
    for key in REPORT_MAPS:
        colormaps.check(f"report.{key}", report.get(key), str(where))
    working = table.get("working", {})
    for key in WORKING:
        if not (isinstance(working.get(key), str) and COLOUR.fullmatch(working[key])):
            refuse(f"working.{key}", working.get(key), "#rrggbb or #rrggbbaa")
    terminal = table.get("terminal", {})
    for part in ("state", "count"):
        if not isinstance(terminal.get(part), dict):
            refuse(f"terminal.{part}", terminal.get(part), "a table of words and their styles")
    return Palettes(curves=curves, grid=grid, report=report, terminal=terminal, working=working)
