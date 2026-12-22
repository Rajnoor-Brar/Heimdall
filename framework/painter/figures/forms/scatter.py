"""`scatter`: a mark per row. Encoding: `x`, `y`, `class` (a marker each), `x_error`, `y_error`, `join` (the column
whose true rows are joined, in `join_order`'s order, else x's); options `joined` ("straight", the default, or "step"),
`join_label` (the joined line's legend entry), `reference` ("diagonal": y = x; or a number: a level), `log_x`,
`log_y`, `legend` ("inside", the default, or "right": outside the axes on the right, the marks' names with the
classes'). The marks over the rows."""

from __future__ import annotations

from painter.figures.forms import Drawn, label, marks, number, ordered
from painter.figures.forms.lines import MARKERS


def truthy(value) -> bool:
    return value is True or (isinstance(value, str) and value.lower() in ("true", "yes", "1")) or value == 1


def draw(ax, rows, encoding, look, scale=None) -> Drawn:
    xk, yk, ck = encoding["x"], encoding["y"], encoding.get("class")
    have = [r for r in rows if number(r.get(xk)) is not None and number(r.get(yk)) is not None]
    classes = ordered([r.get(ck) for r in have]) if ck else [None]
    ink, series = look["colours"]["ink"], look["colours"]["series"]
    artists = []
    for k, c in enumerate(classes):
        mine = [r for r in have if not ck or r.get(ck) == c]
        artists.append(ax.scatter([number(r[xk]) for r in mine], [number(r[yk]) for r in mine], s=look["layout"]["marker"]["point"] ** 2,
                                  marker=MARKERS[k % len(MARKERS)], color=series, linewidths=0,
                                  label=None if c is None else label(encoding, str(c))))
    xe, ye = encoding.get("x_error"), encoding.get("y_error")
    if xe or ye:
        errs = [r for r in have if (not xe or number(r.get(xe)) is not None) and (not ye or number(r.get(ye)) is not None)]
        if errs:
            artists.append(ax.errorbar([number(r[xk]) for r in errs], [number(r[yk]) for r in errs],
                                       xerr=[number(r[xe]) for r in errs] if xe else None,
                                       yerr=[number(r[ye]) for r in errs] if ye else None, fmt="none", ecolor=series,
                                       elinewidth=look["layout"]["line"]["rule"]))
    joined = []
    if jk := encoding.get("join"):
        order = encoding.get("join_order") or xk
        joined = sorted((r for r in have if truthy(r.get(jk))), key=lambda r: number(r.get(order)) or 0.0)
        if len(joined) > 1:
            artists += ax.plot([number(r[xk]) for r in joined], [number(r[yk]) for r in joined], color=ink, linewidth=look["layout"]["line_width"],
                               drawstyle="steps-post" if encoding.get("joined") == "step" else "default",
                               label=encoding.get("join_label"))
    ref = encoding.get("reference")
    if ref == "diagonal":
        artists.append(ax.axline((0, 0), slope=1, color=look["colours"]["muted"], linewidth=look["layout"]["line"]["rule"], linestyle="--"))
    elif ref is not None:
        artists.append(ax.axhline(float(ref), color=look["colours"]["muted"], linewidth=look["layout"]["line"]["rule"], linestyle="--"))
    placed, went = marks.place(ax, [(number(r[xk]), number(r[yk]), marks.of(r, encoding)) for r in have], look,
                               [r.get(encoding.get("key", xk)) for r in have])
    artists += placed
    for which, k in (("x", xk), ("y", yk)):
        getattr(ax, f"set_{which}label")(label(encoding, k))
        if encoding.get(f"log_{which}"):
            getattr(ax, f"set_{which}scale")("log")
    if encoding.get("legend") == "right":                 # every class and mark named, beside the axes
        ax.legend(fontsize=look["layout"]["text"]["legend"], frameon=False, loc="center left",
                  bbox_to_anchor=(1.0, 0.5), borderaxespad=1.0, labelspacing=0.8, handletextpad=0.6,
                  title=label(encoding, ck) if ck else None, title_fontsize=look["layout"]["text"]["legend"])
    elif ck and len(classes) > 1:
        ax.legend(fontsize=look["layout"]["text"]["legend"], frameon=False)
    columns = tuple(c for c in (xk, yk, ck, xe, ye, jk) if c)
    return Drawn(artists, went, columns, [{c: r.get(c) for c in columns} for r in have], None, None, [],
                 {"joined": [(number(r[xk]), number(r[yk])) for r in joined]})
