"""Stats' forms (round 44 P3, R42 K7 K8, V558): a form draws a table and computes nothing. It takes rows (dicts, as an
analysis's CSV reads) and an **encoding** (which column is x, y, colour, text, group, and the form's options) and draws
on one matplotlib axes: `draw(ax, rows, encoding, look, scale=None) -> Drawn`. `contour` alone computes (its field
between the samples). A composition (`compose.py`) places forms on a figure. Matplotlib through `Figure` and
`FigureCanvasAgg`, never pyplot; no mplhep.

Every form's encoding may hold `labels` ({column: its label}: quantities by their labels on axes and titles, slugs in
the CSV) and `marks` (the column whose value says a row's marks: `marks.py`). A colour scale is `scale.range_of`'s over
the values by the encoding's `kind`, floored by the look's least spread for that kind; a composition passes one `scale`
to every panel. Its colour map is the look's `[scale.kind.<kind>] map`."""

from __future__ import annotations

import importlib
import math
from dataclasses import dataclass, field

FORMS = ("grid", "contour", "table", "bars", "intervals", "dots", "tiles", "lines", "steps", "scatter", "axes", "tree")
UNDATED = {"pdf": {"CreationDate": None}, "svg": {"Date": None}}        # the same bytes from the same numbers
RC = {"pdf.fonttype": 42, "ps.fonttype": 42, "svg.hashsalt": "heimdall"}


@dataclass
class Drawn:
    """What a form drew: its artists, the rows each mark went to ({mark: [row keys]}), the CSV it drew (`columns` and
    `rows`, the grid or rows as drawn), its colour scale (a `plot.scale.Range`) and mappable when it shades, and what it
    says (`notes`: a cut, a triangulation, a widened scale)."""
    artists: list = field(default_factory=list)
    marks: dict = field(default_factory=dict)
    columns: tuple = ()
    rows: list = field(default_factory=list)
    scale: object = None
    mappable: object = None
    notes: list = field(default_factory=list)
    extra: dict = field(default_factory=dict)


def module(name: str):
    """A form's module, by its name; a HeimdallError naming the forms for any other."""
    from core.primitives.errors import HeimdallError
    if name not in FORMS:
        raise HeimdallError(f"no form '{name}'", hint=f"the forms: {', '.join(FORMS)}")
    return importlib.import_module(f"{__name__}.{name}")


def draw(name: str, ax, rows: list, encoding: dict, look: dict, scale=None) -> Drawn:
    return module(name).draw(ax, rows, encoding, look, scale)


def label(encoding: dict, column: str) -> str:
    """A column's label: the encoding's `labels`, else its name."""
    return (encoding.get("labels") or {}).get(column, column)


def number(value) -> float | None:
    """A cell read as a number: None where it is empty, a word or not finite."""
    if value is None or isinstance(value, bool) or value == "":
        return None
    try:
        x = float(value)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def is_numeric(values) -> bool:
    """Whether every non-empty value is a number."""
    have = [v for v in values if v is not None and v != ""]
    return bool(have) and all(number(v) is not None or (isinstance(v, float) and math.isnan(v)) for v in have)


def ordered(values) -> list:
    """Distinct values in order: numbers ascending, words as they came."""
    seen = list(dict.fromkeys(v for v in values if v is not None and v != ""))
    return sorted(seen, key=float) if is_numeric(seen) else seen


def colour_scale(values, encoding: dict, look: dict, scale=None):
    """(Range, norm, cmap) for `values` by the encoding's `kind` (default "value"): `scale` when the composition gives
    one, else `range_of` floored by the look's least spread; a log norm when `log` is asked, or by default a loss or a
    cost above 0 spanning more than a factor 100."""
    import matplotlib as mpl
    from painter import scale as scales
    from core.primitives import colormaps
    kind = encoding.get("kind", "value")
    have = [x for x in (number(v) for v in values) if x is not None]
    log = encoding.get("log")
    if log is None:
        log = kind in ("loss", "cost") and bool(have) and min(have) > 0 and max(have) > 100 * min(have)
    shown = scale or scales.range_of(have, kind, scales.least_of(look, kind), log, encoding.get("centre"))
    norm = (mpl.colors.LogNorm if log else mpl.colors.Normalize)(shown.lo, shown.hi)
    kinds = look.get("scale", {}).get("kind", {})
    name = kinds.get(kind, {}).get("map") or kinds["value"]["map"]       # a kind without a map: the value kind's
    cmap = colormaps.colormap(name, where=f"[stats.scale.kind.{kind}] map")
    return shown, norm, cmap


def palette(n: int, look: dict) -> list:
    """n colours for series, segments or groups: the value kind's map evenly placed; the series colour for one."""
    from core.primitives import colormaps
    if n <= 1:
        return [look["colours"]["series"]]
    name = look["scale"]["kind"]["value"]["map"]
    return [colormaps.sample(name, k / (n - 1)) for k in range(n)]


#: A contour's bar's bounds, as a loss is printed (`rank`'s three figures).
BAR_FIGURES = ".3g"


def colour_bar(fig, drawn: Drawn, axes, encoding: dict, look: dict):
    """The figure's colour bar for `drawn`'s mappable, beside `axes` at `layout.bar_pad`, its label the colour's and the
    range its scale's."""
    from matplotlib.contour import ContourSet
    from matplotlib.ticker import FuncFormatter
    bar = fig.colorbar(drawn.mappable, ax=axes, shrink=0.9, pad=look["layout"]["bar_pad"])
    bar.set_label(label(encoding, encoding.get("colour", encoding.get("value", ""))))
    if isinstance(drawn.mappable, ContourSet):              # ticked at its levels' bounds: in a loss's figures, not 1.7293
        bar.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:{BAR_FIGURES}}"))
    return bar


def contrast(rgba, look: dict) -> str:
    """Ink or surface, whichever reads on a cell of colour `rgba`."""
    r, g, b = rgba[:3]
    return look["colours"]["ink"] if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.45 else look["colours"]["surface"]


def figure(look: dict, size: tuple[float, float]):
    """A new figure in the look's surface, on an Agg canvas, the constrained layout."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    fig = Figure(figsize=size, facecolor=look["colours"]["surface"], layout="constrained")
    FigureCanvasAgg(fig)
    return fig


def save(fig, path, look: dict) -> None:
    """The figure at `path`, its format by the suffix, undated: the same numbers give the same bytes."""
    import matplotlib
    fmt = str(path).rsplit(".", 1)[-1]
    with matplotlib.rc_context(RC):
        fig.savefig(path, dpi=look["page"]["dpis"][-1], facecolor=look["colours"]["surface"],
                    **({"metadata": UNDATED[fmt]} if fmt in UNDATED else {}))


def csv_text(columns, rows, header: list[str] = ()) -> str:
    """A drawn table as CSV, its header lines (the colour range, what was said) first, each after "# "."""
    import csv
    import io
    out = io.StringIO()
    for line in header:
        out.write(f"# {line}\n")
    w = csv.DictWriter(out, fieldnames=[str(c) for c in columns], extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for row in rows:
        w.writerow({str(k): ("" if v is None else v) for k, v in row.items()})
    return out.getvalue()


def range_line(drawn: Drawn) -> list[str]:
    """The CSV header's lines for a shaded form: its colour range, and why it was widened."""
    if drawn.scale is None:
        return []
    return [f"colour range {drawn.scale.lo:.6g} to {drawn.scale.hi:.6g}", *([drawn.scale.said] if drawn.scale.said else [])]
