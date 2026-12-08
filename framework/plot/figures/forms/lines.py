"""`lines`: series over an ordered axis. Encoding: `x`, `y`, `series` (a line each, told apart by its dash and its
marker, never by colour alone), `band` ([low, high] columns: a shaded band about each line); options `log_x`, `log_y`,
`along` ("x"; "y": the ordered axis is y, as on a figure's right edge), `ink` (every series in ink, told apart by its
dash and marker alone: the first solid, the second dashed, the third dotted), `mark_least` (a series' marker at its
least value alone, the rest of the line bare), `mark_ends` (every marker small, its least and greatest value's large),
`grid` (a light grid). A series' points are joined in the ordered
axis' order (numbers ascending, words as they come)."""

from __future__ import annotations

from . import Drawn, palette, is_numeric, label, number, ordered

DASHES = ("-", "--", ":", "-.", (0, (5, 1, 1, 1, 1, 1)), (0, (1, 3)))
MARKERS = ("o", "s", "^", "D", "v", "P")


def style(k: int) -> tuple:
    """The k-th series' dash and marker."""
    return DASHES[k % len(DASHES)], MARKERS[k % len(MARKERS)]


def draw(ax, rows, encoding, look, scale=None) -> Drawn:
    if encoding.get("along") == "y":                       # the ordered axis up the side: x and y swapped back
        return _along_y(ax, rows, encoding, look)
    xk, yk, sk, band = encoding["x"], encoding["y"], encoding.get("series"), encoding.get("band")
    series = list(dict.fromkeys(r.get(sk) for r in rows)) if sk else [None]
    xs_all = ordered([r.get(xk) for r in rows])
    numeric = is_numeric(xs_all)
    place = (lambda v: float(v)) if numeric else (lambda v: xs_all.index(v))
    colours = [look["colours"]["ink"]] * len(series) if encoding.get("ink") else palette(len(series), look)
    artists, csv, dashes = [], [], {}
    for k, s in enumerate(series):
        mine = sorted((r for r in rows if (not sk or r.get(sk) == s) and r.get(xk) in xs_all and number(r.get(yk)) is not None),
                      key=lambda r: place(r.get(xk)))
        x, y = [place(r[xk]) for r in mine], [number(r[yk]) for r in mine]
        dash, marker = style(k)
        least, ends = encoding.get("mark_least"), encoding.get("mark_ends")
        size = look["layout"]["marker"]["tiny"] if ends else look["layout"]["marker_size"]
        line, = ax.plot(x, y, linestyle=dash, marker=None if least else marker, markersize=size,
                        color=colours[k], linewidth=look["layout"]["line_width"],
                        label=None if s is None else label(encoding, str(s)))
        artists.append(line)
        if (least or ends) and y:                          # the line's lowest value marked large (and its highest)
            picked = {min(range(len(y)), key=y.__getitem__)}
            if ends:
                picked.add(max(range(len(y)), key=y.__getitem__))
            artists += ax.plot([x[i] for i in sorted(picked)], [y[i] for i in sorted(picked)], linestyle="none",
                               marker=marker, color=colours[k], markersize=look["layout"]["marker"]["extreme"])
        dashes[s] = dash
        if band:
            lo = [number(r.get(band[0])) for r in mine]
            hi = [number(r.get(band[1])) for r in mine]
            if None not in lo + hi:
                artists.append(ax.fill_between(x, lo, hi, color=colours[k], alpha=0.18, linewidth=0))
        csv += [{**({sk: s} if sk else {}), xk: r[xk], yk: number(r[yk]),
                 **({band[0]: r.get(band[0]), band[1]: r.get(band[1])} if band else {})} for r in mine]
    if not numeric:
        ax.set_xticks(range(len(xs_all)), [label(encoding, str(v)) for v in xs_all])
    if encoding.get("grid"):
        ax.grid(True, linewidth=look["layout"]["line"]["faint"], alpha=0.35)
        ax.set_axisbelow(True)
    for which in ("x", "y"):
        if encoding.get(f"log_{which}"):
            getattr(ax, f"set_{which}scale")("log")
    ax.set_xlabel(label(encoding, xk))
    ax.set_ylabel(label(encoding, yk))
    if sk and len(series) > 1:
        ax.legend(fontsize=look["layout"]["text"]["legend"], frameon=False)
    columns = (*((sk,) if sk else ()), xk, yk, *(tuple(band) if band else ()))
    return Drawn(artists, {}, columns, csv, None, None, [], {"dashes": dashes})


def _along_y(ax, rows, encoding, look) -> Drawn:
    """`lines` with the ordered axis y: drawn on a scratch frame of x and y swapped, then each line's data swapped."""
    swapped = {**encoding, "x": encoding["y"], "y": encoding["x"], "along": "x"}
    for which in ("x", "y"):
        swapped.pop(f"log_{which}", None)
    d = draw(ax, rows, swapped, look)
    for line in ax.lines:
        x, y = line.get_xdata(), line.get_ydata()
        line.set_data(y, x)
    xs = ordered([r.get(encoding["y"]) for r in rows])
    if not is_numeric(xs):
        from matplotlib.ticker import AutoLocator, ScalarFormatter
        ax.xaxis.set_major_locator(AutoLocator())        # the words' slots were x on the scratch frame: x is the value
        ax.xaxis.set_major_formatter(ScalarFormatter())
        ax.set_yticks(range(len(xs)), [label(encoding, str(v)) for v in xs])
    ax.set_xlabel(label(encoding, encoding["x"]))
    ax.set_ylabel(label(encoding, encoding["y"]))
    ax.relim()
    ax.autoscale_view()
    return d
