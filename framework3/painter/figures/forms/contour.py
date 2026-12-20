"""`contour` (K7): a field between samples, the one form that computes. Encoding: `x`, `y` (both numbers, else refused
naming them), `value`, `kind`; options `fill` (true), `lines` (false: true adds lines at 1.5× and 2× the best, the
least value), `levels` (12).

Samples on a mesh (each x with each y, some missing) are drawn on that mesh, each cell between four samples, a missing
sample's cells masked; scattered samples are triangulated (Delaunay), and the form says so. Either way the field never
passes the outer samples, and the axes leave half the widest mark's width beyond them. The samples are layered on, the
marks over them."""

from __future__ import annotations

from painter.figures.forms import Drawn, colour_scale, is_numeric, label, marks, number

LEVELS = 12
LINES = (1.5, 2.0)


def on_mesh(points: list[tuple[float, float]]) -> bool:
    """Whether the samples sit on a mesh: at least two xs and two ys, and at least half the mesh's nodes sampled."""
    xs, ys = {p[0] for p in points}, {p[1] for p in points}
    return len(xs) >= 2 and len(ys) >= 2 and len(set(points)) * 2 >= len(xs) * len(ys)


def _room(ax, look) -> None:
    """Half the widest mark's width and its outline beyond the outer samples on every side (the developer's,
    2026-12-09), so a mark on an edge or a corner is drawn whole: a margin of the axes' size as laid out so far."""
    pad = (max(look["layout"]["marker"][m] for m in ("best", "top_point", "flagged", "vetoed")) / 2
           + look["layout"]["line"]["edge"]) / 72
    box, (w, h) = ax.get_position(), ax.figure.get_size_inches()
    for artist in ax.collections:                       # a filled contour pins its limits to the samples otherwise,
        artist.sticky_edges.x.clear()                   # on its own axes and on the sides that share them
        artist.sticky_edges.y.clear()
    ax.margins(x=pad / max(box.width * w - 2 * pad, pad), y=pad / max(box.height * h - 2 * pad, pad))


def draw(ax, rows, encoding, look, scale=None) -> Drawn:
    import numpy as np
    from core.primitives.errors import HeimdallError
    xk, yk, vk = encoding["x"], encoding["y"], encoding["value"]
    words = [k for k in (xk, yk) if not is_numeric([row.get(k) for row in rows])]
    if words:
        raise HeimdallError(f"a contour needs numbers on both axes: {' and '.join(words)} are not",
                            hint="draw it as a grid, the default for two quantities")
    have = [(number(r.get(xk)), number(r.get(yk)), number(r.get(vk)), r) for r in rows]
    have = [h for h in have if None not in h[:2]]
    shown, norm, cmap = colour_scale([h[2] for h in have], encoding, look, scale)
    levels = (np.geomspace if norm.__class__.__name__ == "LogNorm" else np.linspace)(shown.lo, shown.hi,
                                                                                      encoding.get("levels", LEVELS) + 1)
    sampled = [h for h in have if h[2] is not None]
    notes = [shown.said] if shown.said else []
    artists, mappable = [], None
    if on_mesh([(h[0], h[1]) for h in have]):
        xs, ys = sorted({h[0] for h in have}), sorted({h[1] for h in have})
        z = np.full((len(ys), len(xs)), np.nan)
        for x, y, v, _ in sampled:
            z[ys.index(y), xs.index(x)] = v
        field = np.ma.masked_invalid(z)
        if encoding.get("fill", True):
            mappable = ax.contourf(xs, ys, field, levels=levels, cmap=cmap, norm=norm, extend="neither")
        lined = field
    elif len(sampled) >= 3:
        from matplotlib.tri import Triangulation
        tri = Triangulation([h[0] for h in sampled], [h[1] for h in sampled])
        notes.append(f"scattered samples: the field triangulated (Delaunay) between {len(sampled)} samples")
        if encoding.get("fill", True):
            mappable = ax.tricontourf(tri, [h[2] for h in sampled], levels=levels, cmap=cmap, norm=norm)
        xs = ys = lined = None
    else:
        raise HeimdallError(f"a contour needs three samples or a mesh: {len(sampled)} here",
                            hint="draw it as a grid, the default for two quantities")
    if mappable is not None:
        artists.append(mappable)
    best = min((h[2] for h in sampled), default=None)
    if encoding.get("lines") and best is not None and best > 0:
        at = [f * best for f in LINES if shown.lo < f * best < shown.hi]
        if at:
            line = (ax.contour(xs, ys, lined, levels=at, colors=look["colours"]["ink"], linewidths=look["layout"]["line"]["rule"])
                    if xs is not None else ax.tricontour(tri, [h[2] for h in sampled], levels=at,
                                                         colors=look["colours"]["ink"], linewidths=look["layout"]["line"]["rule"]))
            artists.append(line)
            notes.append(f"lines at {', '.join(f'{f:g}×' for f in LINES if shown.lo < f * best < shown.hi)} the best, "
                         f"{best:.4g}")
    artists.append(ax.scatter([h[0] for h in have], [h[1] for h in have], s=look["layout"]["marker"]["sample"] ** 2, color=look["colours"]["ink"], zorder=3))
    placed, went = marks.place(ax, [(h[0], h[1], marks.of(h[3], encoding)) for h in have], look,
                               [h[3].get(encoding.get("key", xk)) for h in have])
    artists += placed
    _room(ax, look)
    for which, k in (("x", xk), ("y", yk)):
        getattr(ax, f"set_{which}label")(label(encoding, k))
        if encoding.get(f"log_{which}"):
            getattr(ax, f"set_{which}scale")("log")
    csv = [{xk: h[0], yk: h[1], vk: h[2]} for h in have]
    return Drawn(artists, went, (xk, yk, vk), csv, shown, mappable, notes)
