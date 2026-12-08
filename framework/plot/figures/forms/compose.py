"""Compositions (round 44 P3.4, K8, V558): forms placed on a figure. `compose(spec, tables, look)` takes a view's
composition (P4's `views.toml` entry: `composition` and its forms, each `{form, encoding, table}`, `table` naming one
of `tables`, default "") and returns its figures, `Out`s, each with what its forms drew. On `subplot_mosaic`, the
constrained layout.

- `layer`: `forms` drawn in order on one axes.
- `sides`: a `main` form and forms on its edges (`top`, `bottom` share its x; `left`, `right` its y).
- `facets`: `form` a panel per stratum of `by` (one quantity: panels in a near-square grid; two: rows × columns; more:
  duets' split, Q3); one colour scale across the panels; `PAGE` panels a page, more pages past it; a panel's title its
  strata, or its first row's value of the encoding's `title` column.
- `repeat`: `form` over `encodings`, a panel each; or over `pairs` (quantities) as a triangle, a panel a pair (x, y),
  its table the form's `table` with {x} and {y} filled when it names them.
- `concat`: `panels` side by side (`columns` a row), nothing shared.
- `split`: `form` a figure per value of `by`.
- `link` is the explorer's (round 43): refused.

Every shaded panel of one figure takes one scale, `range_of` over the union of its panels' values, and the figure one
colour bar."""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field

from . import colour_bar, colour_scale, draw, figure, is_numeric, label, ordered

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
    from runner.errors import HeimdallError
    kind = spec.get("composition", "layer")
    if kind == "link":
        raise HeimdallError("a view cannot link its panels: `link` is the explorer's", hint="compose it with facets or concat")
    if kind not in COMPOSITIONS:
        raise HeimdallError(f"no composition '{kind}'", hint=f"the compositions: {', '.join(COMPOSITIONS)}")
    import matplotlib
    from .fit import clipped, fit, texts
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
    rows = [["." if "left" in spec else None, "top", "." if "right" in spec else None]] if "top" in spec else []
    rows.append(["left" if "left" in spec else None, "main", "right" if "right" in spec else None])
    if "bottom" in spec:
        rows.append(["." if "left" in spec else None, "bottom", "." if "right" in spec else None])
    mosaic = [[c for c in row if c is not None] for row in rows]
    size = look["layout"]
    ratio = size["side_ratio"]
    above = "top" in spec or "bottom" in spec                       # the main then ratio/(ratio+1) of the height
    main = tall(spec["main"], tables, size["panel"] * (1.65 if above else 2.2), look)
    fig = figure(look, (size["figure_width"], spec.get("height") or (main * (ratio + 1) / ratio if above else main)))
    axs = fig.subplot_mosaic(mosaic, width_ratios=[ratio if "main" in [r[k] for r in mosaic] else 1.0   # the main's
                                                   for k in range(len(mosaic[0]))],                     # column and row
                             height_ratios=[ratio if "main" in row else 1.0 for row in mosaic])        # to a side's 1
    for e in edges:
        (axs[e].sharex if e in ("top", "bottom") else axs[e].sharey)(axs["main"])
    drawn = {"main": draw(spec["main"]["form"], axs["main"], _rows(spec["main"], tables), spec["main"]["encoding"], look)}
    for e in edges:
        drawn[e] = draw(spec[e]["form"], axs[e], _rows(spec[e], tables), spec[e]["encoding"], look)
        _hide_shared(axs[e], e)
    return [_finish(Out("", fig, drawn), look, spec["main"]["encoding"])]


def strata(rows: list, by: list[str]) -> tuple[list, list]:
    """The panels' row keys and column keys over `by`: one quantity, rows [()] and a column its values (a near-square
    grid when placed); two, a row a value of the first, a column a value of the second; more, duets' split (Q3)."""
    from runner.errors import HeimdallError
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
        n_across = len(across) if down != [()] else math.ceil(math.sqrt(len(mine)))
        n_across = min(n_across, len(mine)) or 1
        grid = [[f"p{k}" if k < len(mine) else "." for k in range(r, r + n_across)] for r in range(0, len(mine), n_across)]
        fig = figure(look, (look["layout"]["figure_width"], facet_height(form, tables, look) * len(grid)))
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
            ax.set_title(str(subset[0].get(titled, "")) if titled and subset else
                         ", ".join(f"{label(form['encoding'], q)} {v}" for q, v in key.items()), fontsize=look["layout"]["text"]["title"])
        outs.append(_finish(Out(f"page-{page + 1}" if len(cells) > per else "", fig, drawn), look, form["encoding"]))
    return outs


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
    fig = figure(look, (look["layout"]["figure_width"], look["layout"]["panel"] * len(grid)))
    axs = fig.subplot_mosaic(grid)
    scale = shared([(e, panel_rows[n]) for n, e in encodings.items()], look) if spec.get("one_scale", True) else None
    drawn = {name: draw(form["form"], axs[name], panel_rows[name], e, look, scale) for name, e in encodings.items()}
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
