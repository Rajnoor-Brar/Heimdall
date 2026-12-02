"""The tuning landscape drawn (round 34 P7c.2, F1): statistics/<set>/landscape/<x>-<y>.<fmt>, a page a pair of the
quantities a set varies, from stats/landscape.py's numbers. The pairs' lowest losses filled by `tricontourf` on a
Delaunay triangulation (made where each axis is drawn: in log10 on a log axis), the points that ran as dots, the
vetoed as crosses, the best starred and the top `best_n` ringed; each quantity's Marginal as a side curve, its values'
lowest loss (the Marginals' untrimmed best). A quantity of words (a square a pair), fewer than three pairs, or pairs on
one line: a scatter coloured by loss, and the page says why. Loaded by its path, as bars.py is (statstable.landscape_module). Matplotlib, Agg."""

from __future__ import annotations

import math
from pathlib import Path

from runner import plugins

_here = Path(__file__).parent
document = plugins.load(_here / "document.py", "document")
INK, MUTED, GRID, SURFACE = document.INK, document.MUTED, document.GRID, document.SURFACE

COLORMAP = "viridis_r"                       # low loss bright: the eye goes to the best
UNDATED = {"pdf": {"CreationDate": None}, "svg": {"Date": None}}        # the same bytes from the same numbers
LEVELS = 12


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
    getattr(ax, f"set_{which}label")(axis.quantity)


def figure(landscape):
    """The landscape's figure: the map, its colour bar, a marginal above (x) and one at the right (y)."""
    import matplotlib as mpl
    import numpy as np
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from mpl_toolkits.axes_grid1 import make_axes_locatable

    fig = Figure(figsize=(6.4, 5.6), facecolor=SURFACE)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(1, 1, 1)
    xs, ys, losses = (np.array([c[k] for c in landscape.cells], dtype=float) for k in range(3))
    norm, cmap = _norm(losses), mpl.colormaps[COLORMAP]
    flat = why_flat(landscape)
    if flat:
        square = not (landscape.x.numeric and landscape.y.numeric)
        shown = ax.scatter(xs, ys, c=losses, cmap=cmap, norm=norm, s=420 if square else 60, marker="s" if square else "o",
                           edgecolors=INK, linewidths=0.4, zorder=2)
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
                   color=MUTED, linewidths=0.8, zorder=3, label="vetoed")
    ax.scatter([r[0] for r in landscape.ran], [r[1] for r in landscape.ran], s=6, color=INK, zorder=4, label="ran")
    ring = [landscape.at(p) for p in landscape.top[1:]]
    if ring:
        ax.scatter([r[0] for r in ring], [r[1] for r in ring], s=90, facecolors="none", edgecolors=INK, linewidths=1.0,
                   zorder=5, label=f"top {len(landscape.top)}")
    bx, by = landscape.at(landscape.best)
    ax.scatter([bx], [by], marker="*", s=220, color=SURFACE, edgecolors=INK, linewidths=1.0, zorder=6, label="best")
    _set_axis(ax, "x", landscape.x)
    _set_axis(ax, "y", landscape.y)

    divider = make_axes_locatable(ax)
    top = divider.append_axes("top", size="22%", pad=0.08, sharex=ax)
    side = divider.append_axes("right", size="22%", pad=0.08, sharey=ax)
    bar = divider.append_axes("right", size="5%", pad=0.5)
    handles, labels = ax.get_legend_handles_labels()            # above the side curve: clear of the x labels
    top.legend(handles, labels, loc="center left", bbox_to_anchor=(1.03, 0.5), ncol=2, frameon=False, fontsize=7,
               borderaxespad=0.0, handletextpad=0.3, columnspacing=0.8)
    _marginal(top, landscape.x, landscape.marginals[0], landscape.cells, 0, norm)
    _marginal(side, landscape.y, landscape.marginals[1], landscape.cells, 1, norm)
    colour = fig.colorbar(shown, cax=bar)
    if not isinstance(norm, mpl.colors.LogNorm):           # round ticks, not the levels' edges
        colour.set_ticks([v for v in mpl.ticker.MaxNLocator(6).tick_values(norm.vmin, norm.vmax)
                          if norm.vmin <= v <= norm.vmax])
    colour.set_label("loss L (lowest over the pair)" if landscape.profiled else "loss L")
    title = f"{landscape.x.quantity} × {landscape.y.quantity}"
    said = [f"profiled over {', '.join(landscape.profiled)}: each pair its lowest loss"] if landscape.profiled else []
    said += [flat] if flat else []
    top.set_title(title + ("\n" + "; ".join(said) if said else ""), fontsize=9, color=INK, loc="left")
    return fig


def _marginal(ax, axis, marginal, cells, k: int, norm) -> None:
    """A quantity's side curve: each value's lowest loss, the Marginal's untrimmed best where the ranking has one
    (its own points' lowest otherwise), at the value's place; the loss axis as the map's colour scale."""
    import matplotlib as mpl
    best = {}
    if marginal is not None:
        best = {row.value: row.best for row in marginal.rows if row.best == row.best}
    for c in cells:                                   # a value with no Marginal row: its pairs' lowest
        value = axis.values[axis.at.index(c[k])]
        if value not in best:
            best[value] = min(c[2], best.get(value, math.inf))
    at = sorted((axis.of(v), loss) for v, loss in best.items())
    where, loss = [a for a, _ in at], [b for _, b in at]
    line = 1.0 if axis.numeric else 0.0                       # no line between words
    if k == 0:
        ax.plot(where, loss, marker="o", markersize=3, color=INK, linewidth=line)
        ax.set_ylabel("best L", fontsize=8)
        ax.tick_params(labelbottom=False, labelsize=7)
        if isinstance(norm, mpl.colors.LogNorm):
            ax.set_yscale("log")
    else:
        ax.plot(loss, where, marker="o", markersize=3, color=INK, linewidth=line)
        ax.set_xlabel("best L", fontsize=8)
        ax.tick_params(labelleft=False, labelsize=7)
        if isinstance(norm, mpl.colors.LogNorm):
            ax.set_xscale("log")
    ax.grid(True, color=GRID, linewidth=0.5)
    if not isinstance(norm, mpl.colors.LogNorm):           # no loss tick in the quarter at the map's joint
        lo, hi = ax.get_ylim() if k == 0 else ax.get_xlim()
        ticks = [v for v in mpl.ticker.MaxNLocator(4).tick_values(lo, hi) if lo + 0.25 * (hi - lo) <= v <= hi]
        (ax.set_yticks if k == 0 else ax.set_xticks)(ticks)


def draw(landscapes: list, folder: Path, formats: list[str]) -> list[Path]:
    """Each landscape's page into `folder`, in each of `formats` (png, pdf, svg; png when none is): the files written."""
    import matplotlib
    formats = [f for f in formats if f in ("png", "pdf", "svg")] or ["png"]
    written = []
    if not landscapes:
        return written
    folder.mkdir(parents=True, exist_ok=True)
    with matplotlib.rc_context({"pdf.fonttype": 42, "ps.fonttype": 42, "svg.hashsalt": "heimdall"}):
        for landscape in landscapes:
            fig = figure(landscape)
            for fmt in formats:
                path = folder / f"{name_of(landscape)}.{fmt}"
                fig.savefig(path, dpi=150, facecolor=SURFACE, bbox_inches="tight",
                            **({"metadata": UNDATED[fmt]} if fmt in UNDATED else {}))
                written.append(path)
    return written
