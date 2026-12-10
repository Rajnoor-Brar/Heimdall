"""`grid` (K7, V559): a cell per (row, column), coloured by its number through `scale.range_of`, hatched where no row
has the pair. Encoding: `row`, `column`, `colour` (the number), `text` (what a cell prints; else its number), `kind`;
options `row_order` and `column_order` (an order given, as a clustering's: the form orders nothing), `row_values` and
`column_values` (the cells it holds beyond its rows', ordered as its own: a facet's panels alike), `column_groups`
({group: [columns]}, drawn apart with their names above, each on the lowest level it overlaps no other on),
`row_groups` ({group: [rows]}, a rule between them), `log`, `mark_cells` (a row's marks on its cell, not its
row's label), `digits` (a printed number's significant figures, 3), `least` (a magnitude below it printed "·") and `mark_scale` (the
marks' area, times), `mark_room` and `mark_follow` (in a cell whose narrower side is under `mark_room` pt, the
marks' width times that ratio to the power `mark_follow`), `top_inset` (a top point's ring that share of its cell in
from its top left corner, a cell of the best point's left as it is; else the centre). A marked cell's number sits at its bottom left at
`layout.text.cell_marked`.

A numeric axis' cells span the midpoints between neighbouring values, its outer cells as wide as their neighbour's
half gap either side; a quantity spanning more than a factor 100 (all above 0) sits on a log axis, its midpoints in
log; words take equal slots. A cell's value is printed up to `layout.print_most` cells a side, in cells of at least
`layout.cell_room` (points) at `layout.text.cell`."""

from __future__ import annotations

import math

from . import Drawn, colour_scale, contrast, is_numeric, label, marks, number, ordered

def log_axis(values: list) -> bool:
    xs = [float(v) for v in values]
    return bool(xs) and min(xs) > 0 and max(xs) > 100 * min(xs)


def edges(values: list, log: bool) -> list[float]:
    """The cells' edges along a numeric axis of sorted `values`: midpoints, the outer ones a half gap out."""
    xs = [math.log10(float(v)) if log else float(v) for v in values]
    if len(xs) == 1:
        out = [xs[0] - 0.5, xs[0] + 0.5]
    else:
        mids = [(a + b) / 2 for a, b in zip(xs, xs[1:])]
        out = [xs[0] - (xs[1] - xs[0]) / 2, *mids, xs[-1] + (xs[-1] - xs[-2]) / 2]
    return [10 ** e for e in out] if log else out


def _mark_area(encoding: dict, look: dict, room: tuple[float, float]) -> float:
    """The marks' area factor: `mark_scale`, and in a cell whose narrower side is under `mark_room` (pt), their width
    times (side / mark_room) to the power `mark_follow` (1 follows the cell, 0 never shrinks; between, gently)."""
    scale = float(encoding.get("mark_scale", 1.0))
    full, follow = encoding.get("mark_room"), float(encoding.get("mark_follow", 0.0))
    if not full or not follow:
        return scale
    return scale * min(1.0, min(room) / float(full)) ** (2 * follow)


def _inset(xe, ye, i: int, j: int, share: float, xlog: bool, ylog: bool, ax) -> tuple[float, float]:
    """A point `share` of cell (i, j) in from its top left corner, as drawn (a log axis' share in its logarithm)."""
    def toward(a, b, log):
        return a * (b / a) ** share if log else a + (b - a) * share
    left, right = sorted((xe[j], xe[j + 1]))
    low, high = sorted((ye[i], ye[i + 1]))
    top, bottom = (low, high) if ax.yaxis_inverted() else (high, low)
    return toward(left, right, xlog), toward(top, bottom, ylog)


def _axis(values: list, numeric: bool):
    """(edges, centres, log) of an axis: numeric by its values, words in slots 0, 1, …"""
    if numeric:
        log = log_axis(values)
        e = edges(values, log)
        return e, [float(v) for v in values], log
    return [k - 0.5 for k in range(len(values) + 1)], list(range(len(values))), False


def _printed(value: float, encoding: dict) -> str:
    """A cell's number: to `digits` significant figures (3), a magnitude below `least` a dot."""
    if (least := encoding.get("least")) is not None and abs(value) < float(least):
        return LEAST
    return f"{value:.{int(encoding.get('digits', 3))}g}"


#: A cell's number below the encoding's `least`.
LEAST = "·"


def draw(ax, rows, encoding, look, scale=None) -> Drawn:
    import numpy as np
    from matplotlib.patches import Rectangle
    from matplotlib.ticker import NullLocator
    r, c, v = encoding["row"], encoding["column"], encoding["colour"]
    ys = encoding.get("row_order") or ordered(encoding.get("row_values") or [row.get(r) for row in rows])
    xs = encoding.get("column_order") or ordered(encoding.get("column_values") or [row.get(c) for row in rows])
    cell = {(row.get(r), row.get(c)): row for row in rows}
    values = np.full((len(ys), len(xs)), np.nan)
    for i, y in enumerate(ys):
        for j, x in enumerate(xs):
            if (y, x) in cell and number(cell[y, x].get(v)) is not None:
                values[i, j] = number(cell[y, x][v])
    shown, norm, cmap = colour_scale(values[np.isfinite(values)].tolist(), encoding, look, scale)
    xe, xc, xlog = _axis(xs, is_numeric(xs) and not encoding.get("column_order"))
    ye, yc, ylog = _axis(ys, is_numeric(ys) and not encoding.get("row_order"))
    mesh = ax.pcolormesh(xe, ye, np.ma.masked_invalid(values), cmap=cmap, norm=norm, edgecolors=look["colours"]["surface"],
                         linewidths=look["layout"]["line"]["seam"])
    artists, hatched = [mesh], []
    for i in range(len(ys)):
        for j in range(len(xs)):
            if not np.isfinite(values[i, j]):
                hole = Rectangle((xe[j], ye[i]), xe[j + 1] - xe[j], ye[i + 1] - ye[i], hatch="////", fill=False,
                                 edgecolor=look["colours"]["muted"], linewidth=0.0)
                ax.add_patch(hole)
                artists.append(hole)
                hatched.append((ys[i], xs[j]))
    box = ax.get_position()                               # a cell's room in points, as the axes is placed now
    room = (box.width * ax.figure.get_figwidth() * 72 / len(xs), box.height * ax.figure.get_figheight() * 72 / len(ys))
    size = look["layout"]
    most, least = size["print_most"], size["cell_room"]
    if len(ys) <= most and len(xs) <= most and room[0] >= least[0] and room[1] >= least[1]:
        text = encoding.get("text")
        for i, y in enumerate(ys):
            for j, x in enumerate(xs):
                if np.isfinite(values[i, j]):
                    word = cell[y, x].get(text) if text else _printed(values[i, j], encoding)
                    colour = contrast(cmap(norm(values[i, j])), look)
                    if encoding.get("mark_cells") and (y, x) in cell and marks.of(cell[y, x], encoding):
                        low, left = min(ye[i], ye[i + 1]), min(xe[j], xe[j + 1])     # its mark in the middle: the
                        dx, dy = abs(xe[j + 1] - xe[j]) * 0.05, abs(ye[i + 1] - ye[i]) * 0.05   # number at its corner
                        artists.append(ax.text(left + dx, low + dy, str(word), ha="left", va="bottom", color=colour,
                                               fontsize=size["text"]["cell_marked"]))
                        continue
                    artists.append(ax.text(xc[j], yc[i], str(word), ha="center", va="center", fontsize=size["text"]["cell"],
                                           color=colour))
    for which, log, at, names in (("x", xlog, xc, xs), ("y", ylog, yc, ys)):
        if log:
            getattr(ax, f"set_{which}scale")("log")
        if len(names) <= look["layout"]["print_most"] or not is_numeric(names):            # ticks at the sampled values, each a cell
            shown_names = [marks.text(label(encoding, str(n)), marks.of(_first(rows, r, n), encoding))
                           if which == "y" and not encoding.get("mark_cells") else label(encoding, f"{float(n):g}" if is_numeric([n]) else str(n)) for n in names]
            getattr(ax, f"set_{which}ticks")(at, shown_names,
                                             **({"rotation": 90} if which == "x" and not is_numeric(names) else {}))
            if log:
                getattr(ax, f"{which}axis").set_minor_locator(NullLocator())
    ax.set_xlim(xe[0], xe[-1])
    ax.set_ylim(ye[0], ye[-1])
    ax.set_xlabel(label(encoding, c))
    ax.set_ylabel(label(encoding, r))
    names = []
    for group, members in (encoding.get("column_groups") or {}).items():
        at = [xs.index(m) for m in members if m in xs]
        if at:
            ax.axvline(min(at) - 0.5, color=look["colours"]["ink"], linewidth=look["layout"]["line"]["rule"])
            names.append(((min(at) + max(at)) / 2, label(encoding, group)))
    if names:
        levels = ax.add_artist(_Levels(ax, names, look["layout"]["text"]["cell"]))
        levels.set_clip_on(False)                         # outside the axes: the layout makes room for it
        artists.append(levels)
    for members in list((encoding.get("row_groups") or {}).values())[1:]:
        at = [ys.index(m) for m in members if m in ys]
        if at:                                            # a rule where a group of rows begins
            ax.axhline(min(at) - 0.5, color=look["colours"]["ink"], linewidth=look["layout"]["line"]["rule"])
    went = {}
    if encoding.get("mark_cells"):
        inset = encoding.get("top_inset")              # a top point's ring toward its cell's top left; the best's as it is
        cells = [(i, j, m) for i, y in enumerate(ys) for j, x in enumerate(xs)
                 if (y, x) in cell and (m := marks.of(cell[y, x], encoding))]
        at = [(*(_inset(xe, ye, i, j, float(inset), xlog, ylog, ax) if inset is not None and "best" not in m
                 else (xc[j], yc[i])), m) for i, j, m in cells]
        placed, went = marks.place(ax, at, look, [(yc[i], xc[j]) for i, j, _ in cells], _mark_area(encoding, look, room))
        artists += placed
    else:
        for y in ys:
            for m in marks.of(_first(rows, r, y), encoding):
                went.setdefault(m, []).append(y)
    csv = [{r: y, **{x: (None if not np.isfinite(values[i, j]) else float(values[i, j])) for j, x in enumerate(xs)}}
           for i, y in enumerate(ys)]
    return Drawn(artists, went, (r, *xs), csv, shown, mesh, [shown.said] if shown.said else [],
                 {"hatched": hatched, "shape": (len(ys), len(xs))})


class _Levels:
    """Column groups' names above a grid, each on the lowest level it overlaps no other on, measured when drawn (the
    axes' final size is known only then): an artist of its own, its extent its names' for the layout."""

    def __new__(cls, ax, names: list, size: float):
        from matplotlib.artist import Artist
        from matplotlib.text import Text

        class Levels(Artist):
            def __init__(self):
                super().__init__()
                self.texts = [Text(x, 1.01, name, transform=ax.get_xaxis_transform(), ha="center", va="bottom",
                                   fontsize=size) for x, name in names]
                for t in self.texts:
                    t.set_figure(ax.figure)

            def _place(self, renderer):
                ends: list[float] = []                    # each level's right end, in pixels
                for t in self.texts:
                    t.set_y(1.01)
                    box = t.get_window_extent(renderer)
                    level = next((n for n, end in enumerate(ends) if end + 4 <= box.x0), len(ends))
                    ends[level:level + 1] = [box.x1]
                    t.set_y(1.01 + level * 1.2 * box.height / max(ax.get_window_extent(renderer).height, 1.0))

            def draw(self, renderer):
                self._place(renderer)
                for t in self.texts:
                    t.draw(renderer)

            def get_window_extent(self, renderer=None):
                from matplotlib.transforms import Bbox
                renderer = renderer or ax.figure.canvas.get_renderer()
                self._place(renderer)
                return Bbox.union([t.get_window_extent(renderer) for t in self.texts])

            def get_tightbbox(self, renderer=None):
                return self.get_window_extent(renderer)

        return Levels()


def _first(rows: list, column: str, value) -> dict:
    return next((row for row in rows if row.get(column) == value), {})
