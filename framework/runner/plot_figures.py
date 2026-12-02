"""The plot stage's vocabulary (rank 4): a `Page` and a `Figure`, the figures an errand declares (`figures`, `by_class`,
`group`) and mpl, which draws them, with the choices `[plot]` reads from the schema."""

from __future__ import annotations

import copy
from contextlib import contextmanager
from contextvars import ContextVar
import fnmatch
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import hepfiles, schema
from .sweep_sets import CURVE_FILLS


FORMATS = tuple(schema.keys("output")["formats"]["choices"])


LEGENDS = ("auto", "top-right", "top-left", "bottom-right", "bottom-left", "best", "out-right", "out-left", "out-top", "out-bottom")


#: The legend's first line (V51), page text as the titles are. [plot] sets it for every page, a figure
#: ([plot.figures.<figure>]) for its own: it inherits [plot]'s value and may override it.


#: A page's seven title slots ([plot.titles], a set's and a figure's over it key by key): the top three, then the
#: axes.scale's (x, y): "auto" is the page's own, its .plot's LogX or LogY.
#: A heat map's x and y take only the first three: its cells are drawn by ROOT's COLZ.
AXIS_SCALES = ("auto", "linear", "log", "symlog", "logit")


#: right edge's four, turned to read downward (top to bottom, and beside the ratio pad).
TITLE_SLOTS = ("top_left", "top_center", "top_right", "right_up", "right_middle", "right_bottom", "right_ratio")


RIGHT_SLOTS = TITLE_SLOTS[3:]


DEFAULT = schema.DEFAULT  # "keep it as it is" (V55): a child's is its parent's; [plot]'s sets nothing


PLACEHOLDER = re.compile(r"\{(cell|[a-z]+:[A-Za-z0-9_.:+-]+)\}")    # V66; a LaTeX group never has the colon


#: `heimdall plot --working` (round 35 P7d.2): true inside the command, which draws each page's working file too.
WORKING: ContextVar[bool] = ContextVar("working", default=False)


@contextmanager
def working_on():
    token = WORKING.set(True)
    try:
        yield
    finally:
        WORKING.reset(token)


def drawing_settings(settings: dict | None) -> dict:
    """What the drawing processes take: [plot], and "working" where the command asks for the working files."""
    return {**(settings or {}), "working": True} if WORKING.get() else (settings or {})


def formats_of(settings: dict) -> list[str]:
    """[plot].formats; "default" is pdf (mkhtml writes pdf and png whatever it is given)."""
    value = schema.at_path(settings, "output.formats", schema.plot_default("output.formats"))
    return ["pdf"] if value == DEFAULT else list(value)


STYLE_CHOICES = {"output.font": ("palatino", "serif", "sans", "mono"), "axes.grid": ("none", "major", "both"),
                 **{f"axes.{a}.scale": AXIS_SCALES for a in "xy"}, "axes.z.scale": ("auto", "linear", "log"),
                 "ratio.scale": ("linear", "log"), "legend.data_marker": ("special", "common"),
                 "axes.edge_labels": ("inside", "centred", "drop"),
                 **{k: ("auto", "none", "major", "both") for k in ("axes.x.grid", "axes.y.grid", "ratio.grid")},
                 "axes.x.integer": ("centre", "left", "right"),
                 "legend.quantities": ("none", "header", "corner"),
                 "legend.quantities_at": ("top-left", "top-right", "bottom-left", "bottom-right"),
                 **{f"axes.grid_look.{w}.style": ("solid", "dashed", "dotted", "dashdot") for w in ("major", "minor")},
                 "curves.errors": ("bars", "band", "none"),
                 "data.errors": ("split", "total"),
                 "axes.y.exponent": ("label", "corner", "off"),
                 "axes.x.flow": ("none", "arrows", "bins"),
                 "curves.fill": CURVE_FILLS, "legend.position": LEGENDS, "heat.map": ("viridis", "cividis")}


#: curves.lines' styles (a curve's own `line`, Paint's names).
CURVE_LINES = ("solid", "dashed", "dashdot", "dotted")


#: The style's numbers that have a range, (low, high), both allowed.
STYLE_RANGES = {"curves.band_alpha": (0, 1), "curves.fill_alpha": (0, 1), "curves.alpha": (0, 1), "data.alpha": (0, 1),
                **{f"axes.grid_look.{w}.alpha": (0, 1) for w in ("major", "minor")}}


COUNTERS = hepfiles.COUNTERS




@dataclass
class Page:
    name: str            # "<set>/<cell>/<object>" (V164), unique in a drawing; "<cell>/<object>" with no set
    config: Path         # its document, as written
    output: Path         # without extension: <root>/<rel>
    cell: str = ""       # the cell within its set: the plot_points tags, a set's page axes' tags; "" with one
    object: str = ""     # the YODA path without analysis options: what the page is of
    document: dict = field(default_factory=dict)    # its document: what the engine reads and mpl draws
    sources: list = field(default_factory=list)     # each curve's YODA …
    variants: list = field(default_factory=list)    # … and its object there (options included)
    data: tuple | None = None                       # (reference YODA, its object path)
    overrides: set = field(default_factory=set)     # the keys its figure set
    ranges: dict = field(default_factory=dict)      # its ranges.json (the engine's); empty: the engine refused it
    computed: object = None                          # the engine's PageNumbers (round 23): what mpl draws
    style: dict = field(default_factory=dict)       # base.toml with the page's [style] over it
    overlay: str = ""                                # an overlay figure's name: curves are several objects (V51)
    bands: list = field(default_factory=list)        # per curve: its band members' (YODA, object), V69
    metric: str = ""                                 # legend.metric: the number after each curve's entry (V160) …
    plain: list = field(default_factory=list)        # … and the curves' labels without it
    set: str = ""                                    # its set (V164): totality, a [plot].sets entry; "" none (compare)
    rel: str = ""                                    # its name within its set: "<cell>/<object>"
    root: Path | None = None                         # its set's folder: <root>/<rel> (plots/<set>, compare/<name>)
    numbers: Path | None = None                      # its set's statistics folder (statistics/<set>)
    merged: dict = field(default_factory=dict)       # a set's merged curves on it: {curve name: the points it is made of}
    runs: dict = field(default_factory=dict)         # across: each curve's Run as it is named, {curve name: "03·nlo"}
    weight: float | None = None                      # its figure's `weight` in a point's loss; None: [ranking].weights', else 1


@dataclass(frozen=True)
class Figure:
    """A recipe for pages (V80): [plot.figures.<key>]."""
    key: str
    kind: str                # its class: defined, overlay, merged, compare, derived, scan, sheet
    type: str                # what is drawn; "" from the objects
    name: str                # its pages' file stem (an overlay's; a defined figure's pages are the objects')
    objects: tuple           # globs
    labels: tuple            # an overlay's, one per object
    table: dict              # what it sets for its pages: [plot]'s page keys, x_label, y_label, style
    where: str
    over: tuple = ()         # a merged figure's: the axes it merges (V82)
    configurations: tuple = ()   # a compare figure's (V83); () under sweep_runs: its configurations
    op: str = ""             # a derived figure's (V84)
    x: str = ""              # a scan figure's quantity … (V85)
    y: str = ""              # … and the number it reads of each point
    table_pages: tuple = ()  # a sheet's page globs … (V89)
    columns: int = 0         # … and its columns
    metric: str = ""         # a metric figure's number … (V160)
    sort: bool = False       # … best first
    weight: float | None = None   # its pages' weight in a point's loss


#: The figures parsed of a [plot] table (a drawing reads them many times), by the table and its file: (the table,
#: a copy of it as parsed, the figures). A table changed since, in place or anew, is parsed again; the last few kept.
_PARSED: dict[tuple[int, str], tuple[dict, dict, tuple]] = {}


def figures(errand) -> list[Figure]:
    """The declared figures, in file order, parsed once a [plot] table. The implicit one, [plot].objects as defined
    pages, is pages()'."""
    plot = errand.plot or {}
    key = (id(plot), str(errand.path))
    if (hit := _PARSED.get(key)) is not None and hit[0] is plot and hit[1] == plot:
        return list(hit[2])
    out = _parsed(errand, plot)
    if len(_PARSED) >= 16:
        _PARSED.pop(next(iter(_PARSED)))
    _PARSED[key] = (plot, copy.deepcopy(plot), tuple(out))
    return out


def by_class(errand) -> dict[str, list[Figure]]:
    """The declared figures by class (every class of figure_classes.toml), each in file order."""
    return group(figures(errand))


def group(declared) -> dict[str, list[Figure]]:
    """Figures by class, each class in their order; a class none has is an empty list."""
    out: dict[str, list[Figure]] = {name: [] for name in schema.figure_classes()}
    for figure in declared:
        out[figure.kind].append(figure)
    return out


def _parsed(errand, plot: dict) -> list[Figure]:
    from .config_check import figure_tables
    out = []
    for key, (table, written) in figure_tables(plot).items():
        out.append(Figure(key=key, kind=table.get("class", "defined"), type=table.get("type", ""), name=table.get("name", key),
                          objects=tuple(table.get("objects", ())), labels=tuple(table.get("labels", ())),
                          table={k: v for k, v in table.items() if k not in schema.FIGURE_OWN}, where=f"{errand.path}: {written}",
                          over=tuple(table.get("over", ())), configurations=tuple(table.get("configurations", ())),
                          op=table.get("op", ""), x=table.get("x", ""), y=table.get("y", ""),
                          table_pages=tuple(table.get("pages", ())), columns=table.get("columns", 0),
                          metric=table.get("metric", ""), sort=bool(table.get("sort", False)), weight=table.get("weight")))
    return out


def _matches(path: str, glob: str, fulls=()) -> bool:
    """An object glob against the short name (d01-x01-y01), the option-free path, or any variant's path."""
    return (fnmatch.fnmatch(path.rsplit("/", 1)[-1], glob) or fnmatch.fnmatch(path, glob)
            or any(fnmatch.fnmatch(f, glob) for f in fulls))


def mpl():
    """What draws every page (round 24): framework/plot/mpl/backend.py, draw(cells, settings, say) -> failed pages.
    Imported when first asked for, as matplotlib is heavy."""
    from plot.mpl import backend
    return backend
