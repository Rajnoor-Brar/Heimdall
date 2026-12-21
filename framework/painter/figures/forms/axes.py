"""`axes` (parallel coordinates): a polyline per row across k axes, each axis its own scale. Encoding: `axes` (the
columns, in order), `colour` (a number coloured on its kind's scale), `kind`, `row` (a row's name, in the CSV); options
`orders` ({column: its words in order}: the form orders none), `lines` (false: the nodes alone, no line), `nodes`
("axes": each value named beside its axis; "table": a marker a value, named in a table left of the axes; "markers":
a marker a value, unnamed), `inverted` (the columns whose axis runs downward: its
first word, or its least number, on top), `paths`, `fan`, `box` (a frame around it, default
true), `nodes` and `words` ({column: {word: its label}}). Each axis spans its values' least to
greatest (words: equal slots), drawn 0 to 1: a number axis' ends labelled, a words axis' every word (up to `WORDS`,
else its ends). A row with a mark is drawn thicker; with a loss or a cost, the least drawn last, on top. Brushing is
the explorer's (round 43).

`paths`: "straight" (default), "smooth" (each gap an S-curve, leaving and meeting its axes flat) or "field" (smooth,
and the rows sharing a gap's two ends bow apart by their colour's number, pinned at both: field lines between two
charges). `fan` (field's, default 0.6): the widest bundle's width in the space between two neighbouring values of the
tighter axis, a bundle of fewer than `FULL` rows narrower in proportion; above 1 bundles spread past their neighbours.
A bundle's bow is shrunk to stay inside the axes.

`nodes`: "axes" (default: each word named beside its axis) or "table" (a marker each word on its axis; the words
named in a table left of the axes, a column an axis, a row a height, a faint rule along each row)."""

from __future__ import annotations

from painter.figures.forms import Drawn, colour_scale, is_numeric, label, marks, number, ordered

WORDS = 12
#: A field bundle of this many rows or more opens to the whole `fan`; a smaller one in proportion.
FULL = 8
#: Points a gap's curve is drawn through (smooth and field).
STEPS = 40
PATHS = ("straight", "smooth", "field")


def scales(rows: list, columns: list, orders: dict | None = None) -> dict:
    """Each axis' scale: ("number", lo, hi) or ("words", [values]), a words axis in the order given where one is."""
    out = {}
    for c in columns:
        values = [r.get(c) for r in rows]
        if is_numeric(values):
            have = [number(v) for v in values if number(v) is not None]
            out[c] = ("number", min(have), max(have))
        else:
            given = (orders or {}).get(c)
            out[c] = ("words", [*given, *(v for v in ordered(values) if v not in given)] if given else ordered(values))
    return out


def gap(rows: list, column: str, scale) -> float:
    """The space between two neighbouring values on an axis, 0 to 1: a words axis' slot, a number axis' distinct
    values' as if even."""
    n = len(scale[1]) if scale[0] == "words" else len({number(r.get(column)) for r in rows} - {None})
    return 1.0 / max(n - 1, 1)


def bows(rows: list, columns: list, each: dict, ys: list, key, fan: float) -> list[list[float]]:
    """Each row's bow in each gap (field lines): the rows sharing a gap's two ends ordered by `key`, spread over the
    bundle's width about 0; a lone row none. A bundle's bow is shrunk so its curves keep inside -0.05 to 1.05."""
    out = [[0.0] * (len(columns) - 1) for _ in rows]
    for k in range(len(columns) - 1):
        spread = fan * min(gap(rows, columns[k], each[columns[k]]), gap(rows, columns[k + 1], each[columns[k + 1]]))
        bundles: dict = {}
        for i, y in enumerate(ys):
            if y[k] is not None and y[k + 1] is not None:
                bundles.setdefault((round(y[k], 9), round(y[k + 1], 9)), []).append(i)
        for (y0, y1), mates in bundles.items():
            n = len(mates)
            if n < 2:
                continue
            width = spread * min(n, FULL) / FULL
            offsets = [width * ((rank + 0.5) / n - 0.5) for rank in range(n)]
            mid, room = (y0 + y1) / 2, max(offsets)
            shrink = min(1.0, (1.05 - mid) / room if room else 1.0, (mid + 0.05) / room if room else 1.0)
            for rank, i in enumerate(sorted(mates, key=lambda i: key(rows[i]))):
                out[i][k] = offsets[rank] * max(shrink, 0.0)
    return out


def path(y: list, bow: list, paths: str):
    """A row's polyline: its points at the axes (straight), or each gap's S-curve plus its bow (smooth, field)."""
    if paths == "straight":
        return list(range(len(y))), y
    import numpy as np
    t = np.linspace(0.0, 1.0, STEPS)
    s, arch = t * t * (3 - 2 * t), np.sin(np.pi * t)
    xs, out, joined = [], [], False
    for k in range(len(y) - 1):
        if y[k] is None or y[k + 1] is None:                  # a value missing: the line broken, as straight's is
            xs, out, joined = [*xs, k + 0.5], [*out, float("nan")], False
            continue
        cut = 1 if joined else 0
        xs += list(k + t[cut:])
        out += list((y[k] + (y[k + 1] - y[k]) * s + bow[k] * arch)[cut:])
        joined = True
    return xs, out


def at(value, scale) -> float | None:
    """Where `value` sits on its axis, 0 to 1 (1 to 0 on an inverted one, its scale ending "inverted")."""
    flip = (lambda y: 1.0 - y) if scale[-1] == "inverted" else (lambda y: y)       # noqa: E731
    if scale[0] == "words":
        names = scale[1]
        return flip(names.index(value) / max(len(names) - 1, 1)) if value in names else None
    x = number(value)
    if x is None:
        return None
    lo, hi = scale[1], scale[2]
    return 0.5 if hi == lo else flip((x - lo) / (hi - lo))


def draw(ax, rows, encoding, look, scale=None) -> Drawn:
    columns = list(encoding["axes"])
    each = scales(rows, columns, encoding.get("orders"))
    each.update({c: (*each[c], "inverted") for c in encoding.get("inverted") or () if c in each})
    paths, fan = encoding.get("paths", "straight"), float(encoding.get("fan", 0.6))
    if paths not in PATHS:
        raise ValueError(f"axes: paths is one of {', '.join(PATHS)}, not {paths!r}")
    drawn_lines = encoding.get("lines", True) is not False      # false: the nodes alone, no line and no colour bar
    ck = encoding.get("colour") if drawn_lines else None
    artists, csv = [], []
    if ck:
        shown, norm, cmap = colour_scale([r.get(ck) for r in rows], encoding, look, scale)
    else:
        shown = None
    if ck and encoding.get("kind") in ("loss", "cost"):            # the best on top
        rows = sorted(rows, key=lambda r: -(number(r.get(ck)) if number(r.get(ck)) is not None else float("inf")))
    ys = [[at(r.get(c), each[c]) for c in columns] for r in rows]
    worth = lambda r: number(r.get(ck)) if ck and number(r.get(ck)) is not None else 0.0          # noqa: E731
    bowed = bows(rows, columns, each, ys, worth, fan) if paths == "field" else [[0.0] * len(columns)] * len(rows)
    reach = [0.0, 1.0]                                  # the paths' lowest and highest, drawn or not: both pages alike
    for y, bow in zip(ys, bowed):
        along = [float(v) for v in path(y, bow, paths)[1] if v is not None and v == v]   # a gap's NaN aside
        if along:
            reach = [min(reach[0], min(along)), max(reach[1], max(along))]
    for r, y, bow in zip(rows, ys, bowed) if drawn_lines else ():
        v = number(r.get(ck)) if ck else None
        colour = cmap(norm(v)) if ck and v is not None else look["colours"]["muted"]
        ms = marks.of(r, encoding)
        artists += ax.plot(*path(y, bow, paths), color=colour, linewidth=look["layout"]["line"]["emphasis"] if ms else look["layout"]["line"]["rule"], alpha=0.9)
    for r in rows:                                          # what each row is, drawn as a line or not
        csv.append({**({"point": r["point"]} if encoding.get("row") != "point" and "point" in r else {}),   # its point (round 50)
                    **({encoding["row"]: r.get(encoding["row"])} if encoding.get("row") else {}),
                    **{c: r.get(c) for c in columns}})
    ink, nodes, words, table = look["colours"]["ink"], encoding.get("nodes", "axes"), encoding.get("words") or {}, {}
    for k, c in enumerate(columns):
        artists.append(ax.axvline(k, color=ink, linewidth=look["layout"]["line"]["rule"]))
        s = each[c]
        if s[0] == "words" and nodes in ("table", "markers"):   # a marker a value, its name in the table's row
            for w in s[1] if nodes == "table" else ():
                table.setdefault(round(at(w, s), 9), {})[c] = (words.get(c) or {}).get(str(w)) or label(encoding, str(w))
            artists += ax.plot([k] * len(s[1]), [at(w, s) for w in s[1]], "o", color=ink, zorder=3,
                               markersize=look["layout"]["marker"]["node"])
            continue
        if s[0] == "words":
            shown_at = s[1] if len(s[1]) <= WORDS else [s[1][0], s[1][-1]]
            ticks = [(at(w, s), (words.get(c) or {}).get(str(w)) or label(encoding, str(w))) for w in shown_at]
            if not drawn_lines:                             # the nodes alone: each a marker, named beside it
                artists += ax.plot([k] * len(s[1]), [at(w, s) for w in s[1]], "o", color=ink, zorder=3,
                                   markersize=look["layout"]["marker"]["node"])
        else:
            ticks = [(at(s[1], s), f"{s[1]:.4g}"), (at(s[2], s), f"{s[2]:.4g}")]
        for y, text in ticks:
            artists.append(ax.text(k, y, f" {text}", fontsize=look["layout"]["text"]["note"], va="center", ha="left"))
    ax.set_xticks(range(len(columns)), [label(encoding, c) for c in columns])
    ax.set_yticks([])
    ax.set_ylim(reach[0] - 0.05, reach[1] + 0.05)      # a bowed path never past the frame (the developer's, 2026-12-09)
    if not encoding.get("box", True):
        for side in ax.spines.values():
            side.set_visible(False)
        ax.tick_params(axis="x", length=0)
    if table:
        named = [c for c in columns if any(c in row for row in table.values())]
        for level in table:
            artists.append(ax.axhline(level, color=look["colours"]["muted"], linewidth=look["layout"]["line"]["faint"], linestyle=":", zorder=0))
        held = ax.add_artist(_Table(ax, [label(encoding, c) for c in named],
                                    {level: [row.get(c, "") for c in named] for level, row in table.items()},
                                    look["layout"]["text"]["note"], ink))
        held.set_clip_on(False)                             # left of the axes: the layout makes room for it
        artists.append(held)
    mappable = None
    if ck:
        import matplotlib as mpl
        mappable = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
    went = {}
    for r in rows:
        for m in marks.of(r, encoding):
            went.setdefault(m, []).append(r.get(encoding.get("row", columns[0])))
    cols = (*((encoding["row"],) if encoding.get("row") else ()), *columns)
    notes = [shown.said] if shown and shown.said else []
    if paths != "straight" and drawn_lines:
        bowed_by = f", fan {fan:g}: a bundle bowed apart by {ck or 'its order'}" if paths == "field" else ""
        notes.append(f"paths: {paths}{bowed_by}")
    return Drawn(artists, went, cols, csv, shown, mappable, notes, {"scales": each, "paths": paths})


def _Table(ax, header: list, rows: dict, size: float, ink):
    """The nodes' table, left of the axes: a column a words axis, headed by its name, a row each height a value sits
    at (data y), each cell the value of its column there. Its columns are as wide as their widest text, measured when
    drawn (the axes' final size is known only then); its extent is its texts' for the layout."""
    from matplotlib.artist import Artist
    from matplotlib.text import Text
    from matplotlib.transforms import Bbox

    class Table(Artist):
        def __init__(self):
            super().__init__()
            make = lambda y, text, **kw: Text(0, y, text, transform=ax.get_yaxis_transform(), ha="left",  # noqa: E731
                                              fontsize=size, color=ink, **{"va": "center", **kw})
            self.columns = [[make(1.06, h, fontweight="bold", va="bottom"),
                             *(make(level, cells[j]) for level, cells in rows.items())] for j, h in enumerate(header)]
            for column in self.columns:
                for t in column:
                    t.set_figure(ax.figure)

        def _place(self, renderer):
            wide = max(ax.get_window_extent(renderer).width, 1.0)
            gap = 1.2 * size * ax.figure.dpi / 72
            widths = [max(t.get_window_extent(renderer).width for t in column) for column in self.columns]
            x = -(sum(widths) + gap * len(widths)) / wide
            for column, w in zip(self.columns, widths):
                for t in column:
                    t.set_x(x)
                x += (w + gap) / wide

        def texts(self):
            return [t for column in self.columns for t in column]

        def draw(self, renderer):
            self._place(renderer)
            for t in self.texts():
                t.draw(renderer)

        def get_window_extent(self, renderer=None):
            renderer = renderer or ax.figure.canvas.get_renderer()
            self._place(renderer)
            return Bbox.union([t.get_window_extent(renderer) for t in self.texts()])

        def get_tightbbox(self, renderer=None):
            return self.get_window_extent(renderer)

    return Table()
