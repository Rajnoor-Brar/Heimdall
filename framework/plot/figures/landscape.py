"""The tuning landscape drawn (round 34 P7c.2, F1): statistics/<set>/landscape/<x>-<y>.<fmt>, a page a pair of the
quantities a set varies, from stats/landscape.py's numbers. The pairs' lowest losses filled by `tricontourf` on a
Delaunay triangulation (made where each axis is drawn: in log10 on a log axis), the points that ran as dots, the
vetoed as crosses, the best starred and the top `best_n` ringed; each quantity's side curves above (x) and at the right
(y), its values' best, mean and worst loss over their ranked points; the colour scale and the legend in the corner
between them. Beside each page, <x>-<y>.csv: the pairs' best, mean and worst loss as three matrices side by side. A
quantity of words (a square a pair), fewer than three pairs, or pairs on one line: a scatter coloured by loss, and the
page says why. Loaded by its path, as bars.py is (statstable.landscape_module). Matplotlib, Agg."""

from __future__ import annotations

import csv
import math
from pathlib import Path

from runner import colormaps, plugins

_here = Path(__file__).parent
document = plugins.load(_here / "document.py", "document")

UNDATED = {"pdf": {"CreationDate": None}, "svg": {"Date": None}}        # the same bytes from the same numbers
LEVELS = 12
SIDES = (("best L", "-", "ink", "o"), ("mean L", "--", "ink", "D"), ("worst L", ":", "muted", "v"))  # a side's three
                                             # curves, each its look's colour and its own marker, at its lowest loss


def name_of(landscape) -> str:
    """The page's file name, without its suffix: "<x>-<y>"."""
    return f"{landscape.x.quantity}-{landscape.y.quantity}"


def _norm(losses):
    """The losses' colour scale: logarithmic where they are all above 0 and span more than a factor 100."""
    import matplotlib as mpl
    lo, hi = min(losses), max(losses)
    if lo > 0 and hi > 100 * lo:
        return mpl.colors.LogNorm(lo, hi)
    return mpl.colors.Normalize(lo, hi if hi > lo else lo + 1.0)


def _drawn_at(axis, values):
    """Where values sit on an axis as the triangulation sees it: log10 on a log axis."""
    import numpy as np
    v = np.asarray(values, dtype=float)
    return np.log10(v) if axis.log else v


def why_flat(landscape) -> str:
    """Why the pairs cannot be filled ("" when they can): a quantity of words (no continuum between its values), fewer
    than three pairs, or all on one line."""
    import numpy as np
    words = [a.quantity for a in (landscape.x, landscape.y) if not a.numeric]
    if words:
        return f"{' and '.join(words)}: values not numbers, each pair drawn as a square"
    if len(landscape.cells) < 3:
        return f"{len(landscape.cells)} pair(s) of values: too few to fill, drawn as points"
    x = _drawn_at(landscape.x, [c[0] for c in landscape.cells])
    y = _drawn_at(landscape.y, [c[1] for c in landscape.cells])
    a = np.column_stack([x - x.mean(), y - y.mean()])
    if np.linalg.matrix_rank(a, tol=1e-9 * max(1.0, float(np.abs(a).max()))) < 2:
        return "the pairs lie on one line: drawn as points"
    return ""


def _set_axis(ax, which: str, axis) -> None:
    """An axis' scale and ticks: log for a log quantity, the values' labels at their places for one of words."""
    if axis.log:
        getattr(ax, f"set_{which}scale")("log")
    elif not axis.numeric:
        getattr(ax, f"set_{which}ticks")(list(axis.at), [str(v) for v in axis.values],
                                         **({"rotation": 90} if which == "x" else {}))
    getattr(ax, f"set_{which}label")(axis.shown)                      # its label (V539)


def figure(landscape, look: dict):
    """The landscape's figure in `look` (stats', resolved: its colours, and its [landscape] map, a colour map's name or
    stops: runner.colormaps): the map at the lower left, x's side curves above it, y's at its right, and in the corner
    between them the colour scale over the legend. Axes in that order: map, top, side, corner, colour bar."""
    import matplotlib as mpl
    import numpy as np
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    scale = document.Scale(look)
    ink, muted, surface = scale.INK, scale.MUTED, scale.SURFACE
    fig = Figure(figsize=(7.2, 6.6), facecolor=surface)
    FigureCanvasAgg(fig)
    grid = fig.add_gridspec(2, 2, width_ratios=(4.0, 1.7), height_ratios=(1.7, 4.0), wspace=0.06, hspace=0.06)
    ax = fig.add_subplot(grid[1, 0])
    xs, ys, losses = (np.array([c[k] for c in landscape.cells], dtype=float) for k in range(3))
    norm, cmap = _norm(losses), colormaps.colormap(look["landscape"]["map"], where="[stats] landscape_map")
    flat = why_flat(landscape)
    if flat:
        square = not (landscape.x.numeric and landscape.y.numeric)
        shown = ax.scatter(xs, ys, c=losses, cmap=cmap, norm=norm, s=420 if square else 60, marker="s" if square else "o",
                           edgecolors=ink, linewidths=0.4, zorder=2)
        ax.margins(0.12)
        for which, axis in (("x", landscape.x), ("y", landscape.y)):
            if not axis.numeric:                            # a word: a slot of its own, ½ either side
                getattr(ax, f"set_{which}lim")(-0.5, len(axis.values) - 0.5)
    else:
        from matplotlib.tri import Triangulation
        triangles = Triangulation(_drawn_at(landscape.x, xs), _drawn_at(landscape.y, ys)).triangles
        if isinstance(norm, mpl.colors.LogNorm):
            levels = np.geomspace(norm.vmin, norm.vmax, LEVELS + 1)
        else:
            levels = np.linspace(norm.vmin, norm.vmax, LEVELS + 1)
        shown = ax.tricontourf(Triangulation(xs, ys, triangles), losses, levels=levels, cmap=cmap, norm=norm, zorder=1)
    if landscape.vetoed:
        ax.scatter([v[0] for v in landscape.vetoed], [v[1] for v in landscape.vetoed], marker="x", s=14,
                   color=muted, linewidths=0.8, zorder=3, label="vetoed")
    ax.scatter([r[0] for r in landscape.ran], [r[1] for r in landscape.ran], s=6, color=ink, zorder=4, label="ran")
    ring = [landscape.at(p) for p in landscape.top[1:]]
    if ring:
        ax.scatter([r[0] for r in ring], [r[1] for r in ring], s=90, facecolors="none", edgecolors=ink, linewidths=1.0,
                   zorder=5, label=f"top {len(landscape.top)}")
    bx, by = landscape.at(landscape.best)
    ax.scatter([bx], [by], marker="*", s=220, color=surface, edgecolors=ink, linewidths=1.0, zorder=6, label="best")
    _set_axis(ax, "x", landscape.x)
    _set_axis(ax, "y", landscape.y)

    top = fig.add_subplot(grid[0, 0], sharex=ax)
    side = fig.add_subplot(grid[1, 1], sharey=ax)
    corner = fig.add_subplot(grid[0, 1])
    corner.set_axis_off()
    _marginal(top, landscape.x, landscape.sides[0], 0, norm, scale)
    _marginal(side, landscape.y, landscape.sides[1], 1, norm, scale)
    bar = corner.inset_axes((0.06, 0.80, 0.88, 0.09))        # the colour scale across the corner's top
    colour = fig.colorbar(shown, cax=bar, orientation="horizontal")
    if not isinstance(norm, mpl.colors.LogNorm):           # round ticks, not the levels' edges
        colour.set_ticks([v for v in mpl.ticker.MaxNLocator(4).tick_values(norm.vmin, norm.vmax)
                          if norm.vmin <= v <= norm.vmax])
    colour.ax.tick_params(labelsize=7)
    colour.ax.xaxis.set_label_position("top")
    colour.set_label("loss L (lowest over the pair)" if landscape.profiled else "loss L", fontsize=8)
    handles, labels = ax.get_legend_handles_labels()            # the map's marks, then the side curves'
    curves, names = top.get_legend_handles_labels()
    corner.legend(handles + curves, labels + names, loc="upper left", bbox_to_anchor=(0.0, 0.58), ncol=2,
                  frameon=False, fontsize=7, borderaxespad=0.0, handletextpad=0.3, columnspacing=0.8)
    title = f"{landscape.x.shown} × {landscape.y.shown}"
    said = [f"profiled over {', '.join(landscape.profiled)}: each pair its lowest loss"] if landscape.profiled else []
    said += [flat] if flat else []
    top.set_title(title + ("\n" + "; ".join(said) if said else ""), fontsize=9, color=ink, loc="left")
    return fig


def _marginal(ax, axis, side: dict, k: int, norm, scale) -> None:
    """A quantity's side curves: each value's best, mean and worst loss over its ranked points (stats/landscape.py's
    side profile), at the value's place; the loss axis as the map's colour scale. Each curve a line with one marker,
    at its lowest loss. Words: points, no line between, the lowest marked larger."""
    import matplotlib as mpl
    at = sorted((axis.of(v), numbers) for v, numbers in side.items())
    where = [a for a, _ in at]
    for j, (label, style, role, marker) in enumerate(SIDES):
        colour = scale.colours[role]
        loss = [numbers[j] for _, numbers in at]
        lowest = min(range(len(loss)), key=lambda i: loss[i] if math.isfinite(loss[i]) else math.inf)
        xy = (where, loss) if k == 0 else (loss, where)
        face = colour if j == 0 else scale.SURFACE
        if axis.numeric:
            ax.plot(*xy, linestyle=style, marker=marker, markevery=[lowest], markersize=5, markerfacecolor=face,
                    color=colour, linewidth=1.0, label=label)
        else:                                                 # no line between words: each point, the lowest larger
            ax.plot(*xy, linestyle="none", marker=marker, markersize=3, markerfacecolor=face, color=colour, label=label)
            ax.plot(xy[0][lowest], xy[1][lowest], linestyle="none", marker=marker, markersize=6, markerfacecolor=face,
                    color=colour, label="_lowest")
    if k == 0:
        ax.set_ylabel("L", fontsize=8)
        ax.tick_params(labelbottom=False, labelsize=7)
        if isinstance(norm, mpl.colors.LogNorm):
            ax.set_yscale("log")
    else:
        ax.set_xlabel("L", fontsize=8)
        ax.tick_params(labelleft=False, labelsize=7)
        if isinstance(norm, mpl.colors.LogNorm):
            ax.set_xscale("log")
    ax.grid(True, color=scale.GRID, linewidth=0.5)
    if not isinstance(norm, mpl.colors.LogNorm):           # no loss tick in the quarter at the map's joint
        lo, hi = ax.get_ylim() if k == 0 else ax.get_xlim()
        ticks = [v for v in mpl.ticker.MaxNLocator(4).tick_values(lo, hi) if lo + 0.25 * (hi - lo) <= v <= hi]
        (ax.set_yticks if k == 0 else ax.set_xticks)(ticks)


BLOCKS = (("best L (lowest over the pair's ranked points)", 2), ("mean L (arithmetic, over the pair's ranked points)", 4),
          ("worst L (highest over the pair's ranked points)", 5))     # a csv block's corner, and its cell's index


def write_csv(landscape, path: Path) -> Path:
    """<x>-<y>.csv: the pairs' best, mean and worst loss as three matrices side by side, x's values across the one top
    row (each block's), y's down the one left column, in the order they sit on their axes; each block's corner says
    how its numbers are made; a pair no ranked point has is empty. 10 significant digits."""
    xs = sorted(landscape.x.values, key=landscape.x.of)
    ys = sorted(landscape.y.values, key=landscape.y.of)
    cell = {(c[0], c[1]): c for c in landscape.cells}
    head = []
    for b, (name, _) in enumerate(BLOCKS):
        head += [f"{landscape.y.quantity} \\ {landscape.x.quantity}: {name}" if b == 0 else name, *xs]
    rows = [head]
    for y in ys:
        row = []
        for b, (_, k) in enumerate(BLOCKS):
            row.append(y if b == 0 else "")
            for x in xs:
                c = cell.get((landscape.x.of(x), landscape.y.of(y)))
                row.append("" if c is None else "%.10g" % c[k])
        rows.append(row)
    with path.open("w", encoding="utf-8", newline="") as out:
        csv.writer(out, lineterminator="\n").writerows(rows)
    return path


def formats_of(formats: list[str]) -> list[str]:
    """The formats a landscape is drawn in: png, pdf and svg of `formats`, png when none is."""
    return [f for f in formats if f in ("png", "pdf", "svg")] or ["png"]


def outputs(landscape, folder: Path, formats: list[str]) -> list[Path]:
    """A landscape's figure's files, a format each (its csv is write_csv's)."""
    return [folder / f"{name_of(landscape)}.{fmt}" for fmt in formats_of(formats)]


#: The look's sections a landscape reads (round 41 P5.2, V545): all it is given, and all its stamp holds.
USES = ("colours", "page", "landscape")


def draw_one(landscape, folder: Path, formats: list[str], look: dict, *, writes) -> list[Path]:
    """One landscape's figure as a drawing job (round 41, draw.pool): each of `outputs`' files written as the job's
    partial one, `writes`."""
    _save(landscape, list(zip(outputs(landscape, folder, formats), writes)), look)
    return outputs(landscape, folder, formats)


def _save(landscape, paths: list[tuple[Path, Path]], look: dict) -> None:
    """The figure in `look`, saved for each (file, written as): a PNG at the look's last resolution."""
    import matplotlib
    with matplotlib.rc_context({"pdf.fonttype": 42, "ps.fonttype": 42, "svg.hashsalt": "heimdall"}):
        fig = figure(landscape, look)
        for path, to in paths:
            fig.savefig(to, dpi=look["page"]["dpis"][-1], facecolor=look["colours"]["surface"], bbox_inches="tight",
                        **({"metadata": UNDATED[path.suffix[1:]]} if path.suffix[1:] in UNDATED else {}))


def draw(landscapes: list, folder: Path, formats: list[str], *, look: dict) -> list[Path]:
    """Each landscape's page into `folder`, in each of `formats` (png, pdf, svg; png when none is), in `look` (stats',
    resolved: figure's), a PNG at its last resolution, and its csv (write_csv): the files written."""
    written = []
    if not landscapes:
        return written
    folder.mkdir(parents=True, exist_ok=True)
    for landscape in landscapes:
        made = outputs(landscape, folder, formats)
        _save(landscape, [(path, path) for path in made], look)
        written += [*made, write_csv(landscape, folder / f"{name_of(landscape)}.csv")]
    return written
