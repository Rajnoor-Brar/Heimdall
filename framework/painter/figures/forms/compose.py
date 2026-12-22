"""Compositions (round 44 P3.4, K8, V558): forms placed on a figure. `compose(spec, tables, look)` takes a view's
composition (P4's `views.toml` entry: `composition` and its forms, each `{form, encoding, table}`, `table` naming one
of `tables`, default "") and returns its figures, `Out`s, each with what its forms drew. On `subplot_mosaic`, the
constrained layout.

- `layer`: `forms` drawn in order on one axes.
- `sides`: a `main` form and forms on its edges (`top`, `bottom` share its x; `left`, `right` its y), `layout.bar_gap`
  between them; with `top` and `right`, the main's marks named in the corner between them; the sides' legends one
  above the figure, under the spec's `title`, `subtitle` its title; a grid main
  whose encoding holds `aspect` its cells that wide to their height.
- `facets`: `form` a panel per stratum of `by` (one quantity: panels in a near-square grid; two: rows × columns; more:
  duets' split, Q3); one colour scale across the panels; `PAGE` panels a page, more pages past it; a panel's title its
  strata, or its first row's value of the encoding's `title` column; one quantity's panels in `rows` rows, else
  `columns` across (else a near-square grid), each `aspect` wide to its height when given, the figure `width`
  inches wide when given (else `layout.figure_width`); `legend_once`: the first panel's legend alone. With `strip = true` and the encoding's `strip_row`
  and `strip_column` columns (round 52 P3.3): a row's text named once in a strip above it, a column's over the top
  row's panels alone, no panel's own title; `layout.row_gap` between the rows; a grid's `aspect` its cells' shape; a
  grid's marks (`mark_cells`) named once under the panels.
- `repeat`: `form` over `encodings`, a panel each; or over `pairs` (quantities) as a triangle, a panel a pair (x, y),
  its table the form's `table` with {x} and {y} filled when it names them; the left column's y and the bottom row's x
  named alone; a grid's `aspect` its cells' shape, every panel's cells one size; the marks named in the empty top
  right, or with `legend_corner` every panel's legend there as one, `subtitle` its title.
- `concat`: `panels` side by side (`columns` a row), nothing shared.
- `split`: `form` a figure per value of `by`.
- `link` is the explorer's (round 43): refused.

Every shaded panel of one figure takes one scale, `range_of` over the union of its panels' values, and the figure one
colour bar."""

from __future__ import annotations

import itertools
import math
import textwrap
from dataclasses import dataclass, field

from painter.figures.forms import colour_bar, colour_scale, draw, figure, is_numeric, label, ordered

COMPOSITIONS = ("layer", "sides", "facets", "repeat", "concat", "split")
PAGE = 36
LABELLED = ("bars", "intervals", "dots", "grid", "table")      # forms whose `row` is a label a row


@dataclass
class Out:
    """A composed figure: its `name` in its view's folder ("" for the view's one figure), the figure, and its panels'
    drawings ({panel: Drawn}) and notes."""
    name: str
    figure: object
    drawn: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)


def compose(spec: dict, tables: dict, look: dict) -> list[Out]:
    from core.primitives.errors import HeimdallError
    kind = spec.get("composition", "layer")
    if kind == "link":
        raise HeimdallError("a view cannot link its panels: `link` is the explorer's", hint="compose it with facets or concat")
    if kind not in COMPOSITIONS:
        raise HeimdallError(f"no composition '{kind}'", hint=f"the compositions: {', '.join(COMPOSITIONS)}")
    import matplotlib
    from painter.figures.forms.fit import clipped, fit, texts
    with matplotlib.rc_context(texts(look)):                # every text its [layout.text] size (round 52 P2.1)
        outs = globals()[f"_{kind}"](spec, tables, look)
        for out in outs:
            fit(out, look)                                  # a labelled panel keeps its share (P2.2)
            out.notes += clipped(out.figure)                # what still runs past the edge, said (P2.3)
    return outs


def _rows(form: dict, tables: dict) -> list:
    return tables[form.get("table", "")]


def tall(form: dict, tables: dict, least: float, look: dict) -> float:
    """A panel's height: `least`, or more when its form names a `row` with more labels than fit (`layout.row` each)."""
    column = form["encoding"].get("row")
    if form["form"] not in LABELLED or not isinstance(column, str):
        return least
    n = len(dict.fromkeys(r.get(column) for r in tables.get(form.get("table", ""), [])))
    return max(least, look["layout"]["row"] * n + look["layout"]["frame"])


def facet_height(form: dict, tables: dict, look: dict) -> float:
    """A row of facets' height: a panel's labelled rows, and its column words' room when they stand on end."""
    column = form["encoding"].get("column")
    words = isinstance(column, str) and not is_numeric([r.get(column) for r in _rows(form, tables)])
    return tall(form, tables, look["layout"]["panel"], look) + (look["layout"]["words"] if words else 0.0)


def aligned(form: dict, rows: list) -> dict:
    """A grid's encoding for facets: the whole table's rows and columns as the cells every panel holds (its
    `row_values`, `column_values`), so only the outer panels need label them; any other form's as it is."""
    if form["form"] != "grid":
        return form["encoding"]
    e = form["encoding"]
    return {**e, **{f"{side}_values": [r.get(e[side]) for r in rows] for side in ("row", "column")
                    if not e.get(f"{side}_order") and isinstance(e.get(side), str)}}


def _hide_shared(ax, edge: str) -> None:
    """A side's axis shared with the main: its tick labels and its label the main's alone."""
    if edge in ("top", "bottom"):
        ax.tick_params(axis="x", labelbottom=False, labeltop=False)
        ax.set_xlabel("")
    else:
        ax.tick_params(axis="y", labelleft=False, labelright=False)
        ax.set_ylabel("")


def shared(panels: list[tuple[dict, list]], look: dict):
    """One colour scale over panels ((encoding, rows)): their shaded values' union; None when none shades."""
    shading = [(e, rows) for e, rows in panels if e.get("colour") or e.get("value")]
    if not shading:
        return None
    e = shading[0][0]
    column = e.get("colour") or e.get("value")
    return colour_scale([r.get(column) for _, rows in shading for r in rows], e, look)[0]


def _finish(out: Out, look: dict, encoding: dict | None = None) -> Out:
    """The figure's colour bar (once, for its first shaded panel, beside all its axes) and its notes gathered."""
    fig = out.figure
    shaded = next((d for d in out.drawn.values() if d.mappable is not None), None)
    if shaded is not None:
        colour_bar(fig, shaded, list(fig.axes), encoding or {}, look)
    out.notes = list(dict.fromkeys(n for d in out.drawn.values() for n in d.notes))
    return out


def _layer(spec, tables, look):
    forms, size = spec["forms"], look["layout"]
    fig = figure(look, (size["figure_width"] + spec.get("wider", 0.0),
                        spec.get("height") or max(tall(f, tables, size["panel"] * 1.6, look) for f in forms)))
    ax = fig.subplot_mosaic([["main"]])["main"]
    scale = shared([(f["encoding"], _rows(f, tables)) for f in forms], look)
    out = Out("", fig, {f"{k}:{f['form']}": draw(f["form"], ax, _rows(f, tables), f["encoding"], look, scale)
                        for k, f in enumerate(forms)})
    return [_finish(out, look, forms[0]["encoding"])]


def _sides(spec, tables, look):
    edges = [e for e in ("top", "bottom", "left", "right") if e in spec]
    rows = [["." if "left" in spec else None, "top", "corner" if "right" in spec else None]] if "top" in spec else []
    rows.append(["left" if "left" in spec else None, "main", "right" if "right" in spec else None])
    if "bottom" in spec:
        rows.append(["." if "left" in spec else None, "bottom", "." if "right" in spec else None])
    mosaic = [[c for c in row if c is not None] for row in rows]
    size = look["layout"]
    ratio = size["side_ratio"]
    above = "top" in spec or "bottom" in spec                       # the main then ratio/(ratio+1) of the height
    main = tall(spec["main"], tables, size["panel"] * (1.65 if above else 2.2), look)
    if aspect := spec["main"]["encoding"].get("aspect"):           # the cells' shape (round 52 P3.1)
        main = _aspect_height(spec, tables, look, aspect)
    fig = figure(look, (size["figure_width"], spec.get("height") or (main * (ratio + 1) / ratio if above else main)))
    fig.get_layout_engine().set(w_pad=size["bar_gap"] / 2, h_pad=size["bar_gap"] / 2, wspace=0, hspace=0)
    axs = fig.subplot_mosaic(mosaic, width_ratios=[ratio if "main" in [r[k] for r in mosaic] else 1.0   # the main's
                                                   for k in range(len(mosaic[0]))],                     # column and row
                             height_ratios=[ratio if "main" in row else 1.0 for row in mosaic])        # to a side's 1
    for e in edges:
        (axs[e].sharex if e in ("top", "bottom") else axs[e].sharey)(axs["main"])
    drawn = {"main": draw(spec["main"]["form"], axs["main"], _rows(spec["main"], tables), spec["main"]["encoding"], look)}
    for e in edges:
        drawn[e] = draw(spec[e]["form"], axs[e], _rows(spec[e], tables), spec[e]["encoding"], look)
        _hide_shared(axs[e], e)
    if "corner" in axs:                                 # the marks named beside the top side, in the corner it leaves
        axs["corner"].axis("off")
        _marks_legend([axs["main"]], axs["corner"], look)
    _one_legend(fig, [axs["main"], *(axs[e] for e in edges)], spec, look)
    return [_finish(Out("", fig, drawn), look, spec["main"]["encoding"])]


def _corner_legend(panels: list, corner, spec: dict, look: dict) -> None:
    """The panels' legends as one on `corner` (each label once, in the order met), the spec's `subtitle` its title."""
    handles: dict = {}
    for ax in panels:
        if (legend := ax.get_legend()) is not None:
            for h, t in zip(legend.legend_handles, legend.get_texts()):
                handles.setdefault(t.get_text(), h)
            legend.remove()
    text = look["layout"]["text"]
    if handles or spec.get("subtitle"):
        room = corner.get_position().width * corner.figure.get_figwidth() * 72 / (text["note"] * 0.55)
        title = textwrap.fill(spec["subtitle"], max(int(room), 20)) if spec.get("subtitle") else None
        corner.legend(list(handles.values()), list(handles), loc="upper left", frameon=False, fontsize=text["legend"],
                      title=title, title_fontsize=text["note"], ncols=2 if len(handles) > 12 else 1,
                      borderaxespad=0.0, alignment="left")


def _marks_legend(panels: list, corner, look: dict) -> None:
    """The panels' marks (★ ○ × ◆, by marks.NAMES, each once in MARKS' order) named on `corner` (an empty axes, or
    the figure: under it), and out of any other legend."""
    from painter.figures.forms.marks import MARKS, NAMES
    marked = {}
    for a in (a for ax in panels for a in ax.collections if a.get_label() in NAMES.values()):
        marked.setdefault(a.get_label(), a)
        a.set_label("_" + a.get_label())              # a panel's own legend then leaves it out
    if marked:
        names = [NAMES[m] for m in MARKS if NAMES[m] in marked]
        where = (dict(loc="outside lower center", ncols=len(names)) if corner is corner.figure     # a figure's
                 else dict(loc="center left", borderaxespad=0.0))                                  # an empty axes'
        corner.legend([marked[n] for n in names], names, frameon=False, fontsize=look["layout"]["text"]["legend"],
                      handletextpad=0.3, **where)


def _aspect_height(spec: dict, tables: dict, look: dict, aspect: float) -> float:
    """A sides' main panel's height for its grid's cells `aspect` wide to their height: the width the main is given
    (side_ratio of the columns, less a frame's margins) over its columns, times its rows; its column words' room."""
    size, e = look["layout"], spec["main"]["encoding"]
    rows = _rows(spec["main"], tables)
    across = len(dict.fromkeys(r.get(e.get("column")) for r in rows)) or 1
    down = len(dict.fromkeys(r.get(e.get("row")) for r in rows)) or 1
    columns = 1 + ("left" in spec) + ("right" in spec)
    wide = (size["figure_width"] - size["frame"]) * size["side_ratio"] / (size["side_ratio"] + columns - 1) * 0.8
    words = not is_numeric([r.get(e.get("column")) for r in rows])
    return wide / across / aspect * down + size["frame"] / 2 + (size["words"] if words else 0.0)


def _one_legend(fig, axes: list, spec: dict, look: dict) -> None:
    """The legends of `axes` as one above them, on the uppermost (each label once, in the order met; the main's
    first), the spec's
    `subtitle` its title, the spec's `title` the figure's; nothing when neither a legend nor a title is there."""
    handles: dict = {}
    for ax in axes:
        if (legend := ax.get_legend()) is not None:
            for h, t in zip(legend.legend_handles, legend.get_texts()):
                handles.setdefault(t.get_text(), h)
            legend.remove()
    text = look["layout"]["text"]
    if spec.get("title"):
        fig.suptitle(spec["title"], fontsize=text["title"])
    if handles or spec.get("subtitle"):                 # on the uppermost axes, so the layout makes room under the title
        top = min(axes or fig.axes, key=lambda ax: -ax.get_position().y1)
        room = top.get_position().width * fig.get_figwidth() * 72 / (text["note"] * 0.55)   # its width in characters
        subtitle = textwrap.fill(spec["subtitle"], max(int(room * 0.9), 20)) if spec.get("subtitle") else None
        top.legend(list(handles.values()), list(handles), loc="lower center", bbox_to_anchor=(0.5, 1.0),
                   ncols=min(max(len(handles), 1), 3), frameon=False, fontsize=text["legend"], title=subtitle,
                   title_fontsize=text["note"])


def strata(rows: list, by: list[str]) -> tuple[list, list]:
    """The panels' row keys and column keys over `by`: one quantity, rows [()] and a column its values (a near-square
    grid when placed); two, a row a value of the first, a column a value of the second; more, duets' split (Q3)."""
    from core.primitives.errors import HeimdallError
    from stats.analyses.duets import split
    values = {q: ordered([r.get(q) for r in rows]) for q in by}
    if len(by) == 1:
        return [()], [(v,) for v in values[by[0]]]
    down, across, averaged = ((by[0],), (by[1],), ()) if len(by) == 2 else split({q: len(values[q]) for q in by})
    if averaged:
        raise HeimdallError(f"{len(by)} quantities make too many panels: {', '.join(averaged)} would have to be averaged",
                            hint="facet the table its analysis averaged (duets' matrix), or fewer quantities")
    return ([tuple(v) for v in itertools.product(*(values[q] for q in down))],
            [tuple(v) for v in itertools.product(*(values[q] for q in across))])


def panels_of(spec: dict, tables: dict) -> tuple[list, list, list]:
    """A facets composition's panels, (down, across) keys each, with its strata (down, across)."""
    down, across = strata(_rows(spec["form"], tables), list(spec["by"]))
    return ([((), a) for a in across] if down == [()] else [(d, a) for d in down for a in across]), down, across


def names(spec: dict, tables: dict) -> list[str]:
    """The figures' names `compose` makes, without drawing them: a facets' pages past PAGE panels, a split's items,
    else one figure ("")."""
    kind = spec.get("composition", "layer")
    if kind == "facets":
        n = len(panels_of(spec, tables)[0])
        per = spec.get("page", PAGE)
        return [f"page-{k + 1}" for k in range(math.ceil(n / per))] if n > per else [""]
    if kind == "split":
        return [str(v) for v in ordered([r.get(spec["by"]) for r in _rows(spec["form"], tables)])]
    return [""]


def _facets(spec, tables, look):
    form, by = spec["form"], list(spec["by"])
    rows = _rows(form, tables)
    cells, down, across = panels_of(spec, tables)
    per = spec.get("page", PAGE)
    scale = shared([(form["encoding"], rows)], look)
    outs = []
    for page in range(math.ceil(len(cells) / per) or 1):
        mine = cells[page * per:(page + 1) * per]
        n_across = (len(across) if down != [()] else math.ceil(len(mine) / spec["rows"]) if spec.get("rows")
                    else spec.get("columns") or math.ceil(math.sqrt(len(mine))))
        n_across = min(n_across, len(mine)) or 1
        grid = [[f"p{k}" if k < len(mine) else "." for k in range(r, r + n_across)] for r in range(0, len(mine), n_across)]
        striped = bool(spec.get("strip")) and down != [()] and form["encoding"].get("strip_row")
        if striped:
            fig, axs = _striped(grid, mine, rows, form, by, tables, look, n_across)
        else:
            wide = spec.get("width") or look["layout"]["figure_width"]
            tall_ = (facet_height(form, tables, look) if not spec.get("aspect") else   # a panel `aspect` wide to tall
                     wide / n_across / float(spec["aspect"]) + look["layout"]["frame"] / 3)
            fig = figure(look, (wide, tall_ * len(grid)))
            axs = fig.subplot_mosaic(grid)
        drawn, encoding = {}, aligned(form, rows)
        for k, (d, a) in enumerate(mine):
            key = dict(zip(by, (*d, *a)))
            subset = [r for r in rows if all(r.get(q) == v for q, v in key.items())]
            ax = axs[f"p{k}"]
            drawn[" · ".join(f"{q}={v}" for q, v in key.items())] = draw(form["form"], ax, subset, encoding, look,
                                                                          scale)
            if encoding is not form["encoding"]:            # the same cells each: the outer panels say them
                if k % n_across:
                    _hide_shared(ax, "right")
                if k + n_across < len(mine):
                    _hide_shared(ax, "top")
            titled = form["encoding"].get("title")
            if striped:
                if k < n_across and subset:                 # the top row's panels name their columns, wrapped to one
                    size = look["layout"]["text"]["label"]
                    room = (look["layout"]["figure_width"] - look["layout"]["frame"]) / n_across * 72 / (size * 0.55)
                    ax.set_title(textwrap.fill(str(subset[0].get(form["encoding"]["strip_column"], "")),
                                               max(int(room), 8), break_long_words=False, break_on_hyphens=False), fontsize=size)
                continue
            size = look["layout"]["text"]["title"]               # wrapped to its panel's width
            room = (fig.get_figwidth() - look["layout"]["frame"]) / n_across * 72 / (size * 0.55)
            ax.set_title(textwrap.fill(str(subset[0].get(titled, "")) if titled and subset else
                                       ", ".join(f"{label(form['encoding'], q)} {v}" for q, v in key.items()),
                                       max(int(room), 8), break_long_words=False, break_on_hyphens=False), fontsize=size)
        if spec.get("legend_once"):                         # one legend, the first panel's: the others' alike
            for ax in [axs[f"p{k}"] for k in range(1, len(mine))]:
                if ax.get_legend() is not None:
                    ax.get_legend().remove()
        if form["encoding"].get("mark_cells"):              # the marks named once, under the panels
            _marks_legend(list(fig.axes), fig, look)
        outs.append(_finish(Out(f"page-{page + 1}" if len(cells) > per else "", fig, drawn), look, form["encoding"]))
    return outs


def _striped(grid: list, mine: list, rows: list, form: dict, by: list, tables: dict, look: dict, n_across: int):
    """A striped facets page's figure and axes: a strip row (an axes without a frame, its row's text) above each row
    of panels, `layout.row_gap` between the rows, a panel's height its cells' at the grid's `aspect` (else a facet
    row's height)."""
    size, e = look["layout"], form["encoding"]
    panel = facet_height(form, tables, look)
    if (aspect := e.get("aspect")) and form["form"] == "grid":
        across = len(dict.fromkeys(r.get(e["column"]) for r in rows)) or 1
        down = len(dict.fromkeys(r.get(e["row"]) for r in rows)) or 1
        wide = (size["figure_width"] - size["frame"]) / n_across * 0.85
        words = not is_numeric([r.get(e["column"]) for r in rows])
        panel = wide / across / aspect * down + (size["words"] if words else 0.0) + size["frame"] / 4
    strip = size["text"]["label"] / 72 * 1.9
    mosaic, ratios = [], []
    for k, row in enumerate(grid):
        mosaic += [[f"s{k}"] * len(row), row]
        ratios += [strip, panel]
    fig = figure(look, (size["figure_width"], sum(ratios) + size["row_gap"] * len(grid)))
    fig.get_layout_engine().set(h_pad=size["row_gap"] / 2)
    axs = fig.subplot_mosaic(mosaic, height_ratios=ratios)
    for k in range(len(grid)):
        d, c = mine[k * n_across]
        key = dict(zip(by, (*d, *c)))
        first = next((r for r in rows if all(r.get(q) == v for q, v in key.items())), {})
        ax = axs.pop(f"s{k}")
        ax.set_axis_off()
        ax.text(0.5, 0.5, str(first.get(e["strip_row"], "")), ha="center", va="center", transform=ax.transAxes,
                fontsize=size["text"]["label"], color=look["colours"]["ink"])
    return fig, axs


def _label_plane(fig, below: list, left: list) -> None:
    """A duet overview's quantity labels each on one plane (the developer's, 2026-12-15): every row's name the same
    distance left of its panel, every column's the same distance below it, each clear of the longest value label on that
    side of any panel, instead of each hugging its own tick labels. The offsets are in points, set in each axes' own units."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    scale = 72 / fig.dpi

    def reach(axes, which: str) -> float:
        axis = [getattr(ax, f"{which}axis") for ax in axes]
        grown = [max((t.get_window_extent(renderer).width if which == "y" else t.get_window_extent(renderer).height
                      for t in a.get_ticklabels() if t.get_text()), default=0.0) * scale for a in axis]
        tick = axis[0].get_major_ticks()[0] if axis else None
        return max(grown, default=0.0) + (tick.get_pad() + tick.tick1line.get_markersize() if tick else 0.0) + \
            float(plt_rc("axes.labelpad"))

    down, side = reach(below, "x"), reach(left, "y")
    for ax in below:
        ax.xaxis.set_label_coords(0.5, -down / (ax.get_window_extent(renderer).height * scale), transform=ax.transAxes)
        ax.xaxis.label.set_va("top")
    for ax in left:
        ax.yaxis.set_label_coords(-side / (ax.get_window_extent(renderer).width * scale), 0.5, transform=ax.transAxes)
        ax.yaxis.label.set_va("bottom")


def plt_rc(name: str):
    import matplotlib
    return matplotlib.rcParams[name]


def _repeat(spec, tables, look):
    form = spec["form"]
    rows = tables.get(form.get("table", ""), [])
    if pairs := spec.get("pairs"):
        k = len(pairs)
        grid = [[f"{pairs[i]}|{pairs[j + 1]}" if i <= j else "." for i in range(k - 1)] for j in range(k - 1)]
        encodings = {f"{pairs[i]}|{pairs[j]}": {**form["encoding"], "x": pairs[i], "y": pairs[j], "column": pairs[i],
                                                 "row": pairs[j]} for i in range(k) for j in range(i + 1, k)}
        named = form.get("table", "")
        panel_rows = {n: tables[named.format(x=e["x"], y=e["y"])] if "{" in named else rows for n, e in encodings.items()}
    else:
        encodings = {f"e{n}": {**form["encoding"], **e} for n, e in enumerate(spec["encodings"])}
        grid = [list(encodings)]
        panel_rows = dict.fromkeys(encodings, rows)
    size, ratios = look["layout"], {}
    height = size["panel"] * len(grid)
    if pairs and form["form"] == "grid" and (aspect := form["encoding"].get("aspect")):
        counts = {q: len(dict.fromkeys(r.get(q) for n, e in encodings.items() if q in (e["x"], e["y"])
                                       for r in panel_rows[n])) or 1 for q in pairs}
        across, down = [counts[q] for q in pairs[:-1]], [counts[q] for q in pairs[1:]]
        ratios = {"width_ratios": across, "height_ratios": down}        # a cell the same size in every panel
        wide = (size["figure_width"] - size["frame"]) * 0.8
        height = wide / sum(across) / float(aspect) * sum(down) + size["frame"] + size["words"]
    elif pairs:                                         # any other form's panels near square
        height = (size["figure_width"] - size["frame"]) + size["frame"] / 2
    if pairs and len(grid) > 1 and (form["encoding"].get("mark_cells") or spec.get("legend_corner")):
        m = max(1, (k - 1) // 2)                        # the triangle's empty top right block: the legend there
        for j in range(m):
            for i in range(k - 1 - m, k - 1):
                grid[j][i] = "corner"
    fig = figure(look, (size["figure_width"], height))
    axs = fig.subplot_mosaic(grid, **ratios)
    scale = shared([(e, panel_rows[n]) for n, e in encodings.items()], look) if spec.get("one_scale", True) else None
    drawn = {name: draw(form["form"], axs[name], panel_rows[name], e, look, scale) for name, e in encodings.items()}
    if pairs:                                   # a row shares its y, a column its x: the outer panels name them alone
        for j, row in enumerate(grid):
            for i, name in enumerate(row):
                if name not in (".", "corner"):
                    if i > 0:
                        _hide_shared(axs[name], "right")
                    if j < len(grid) - 1:
                        _hide_shared(axs[name], "top")
    if pairs and form["form"] == "grid":
        _label_plane(fig, [axs[n] for n in grid[-1] if n not in (".", "corner")],
                     [axs[row[0]] for row in grid if row[0] not in (".", "corner")])
    if "corner" in axs:
        axs["corner"].axis("off")
        if form["encoding"].get("mark_cells"):
            _marks_legend([axs[name] for name in drawn], axs["corner"], look)
        else:                                           # the panels' legends as one, its title the spec's subtitle
            _corner_legend([axs[name] for name in drawn], axs["corner"], spec, look)
    return [_finish(Out("", fig, drawn), look, form["encoding"])]


def _concat(spec, tables, look):
    panels = spec["panels"]
    across = spec.get("columns", len(panels))
    grid = [[f"p{k}" if k < len(panels) else "." for k in range(r, r + across)] for r in range(0, len(panels), across)]
    fig = figure(look, (look["layout"]["figure_width"], look["layout"]["panel"] * len(grid)))
    axs = fig.subplot_mosaic(grid)
    drawn = {f"p{k}": draw(p["form"], axs[f"p{k}"], _rows(p, tables), p["encoding"], look) for k, p in enumerate(panels)}
    out = Out("", fig, drawn)
    out.notes = list(dict.fromkeys(n for d in drawn.values() for n in d.notes))
    for d, k in ((d, k) for k, d in enumerate(drawn.values()) if d.mappable is not None):
        colour_bar(fig, d, axs[f"p{k}"], panels[k]["encoding"], look)                 # nothing shared: a bar a panel
    return [out]


def _split(spec, tables, look):
    form, by = spec["form"], spec["by"]
    rows = _rows(form, tables)
    outs = []
    for item in ordered([r.get(by) for r in rows]):
        fig = figure(look, (look["layout"]["figure_width"], look["layout"]["panel"] * 1.6))
        ax = fig.subplot_mosaic([["main"]])["main"]
        d = draw(form["form"], ax, [r for r in rows if r.get(by) == item], form["encoding"], look)
        ax.set_title(f"{label(form['encoding'], by)} {item}", fontsize=look["layout"]["text"]["title"])
        outs.append(_finish(Out(str(item), fig, {str(item): d}), look, form["encoding"]))
    return outs
