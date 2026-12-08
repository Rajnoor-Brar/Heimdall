"""`steps`: a binned series, a level across each bin (a histogram's bins are its analysis's, drawn here). Encoding:
`low`, `high` (a bin's edges), `value`, `error` (a bar at the bin's middle), `series` (a dash each), `band` ([low, high]
columns, a shaded band across each bin); options `thresholds` (values drawn as lines, or the column holding them),
`log_y` (true, or "symlog": linear within ±`linthresh`, 10 by default, log past it, said in a note), `log_x` (true, or
the column saying so: a panel's bins in log). Bins that touch are one
line of stairs; a gap between bins breaks it."""

from __future__ import annotations

from . import Drawn, palette, label, number
from .lines import style


def runs(bins: list[tuple[float, float, float]]) -> list[list[tuple[float, float, float]]]:
    """Bins (low, high, value) sorted, in runs whose edges touch."""
    out: list = []
    for b in sorted(bins):
        if out and out[-1][-1][1] == b[0]:
            out[-1].append(b)
        else:
            out.append([b])
    return out


def symlog_ticks(limits: tuple[float, float], lin: float, most: int = 4) -> list[float]:
    """Ticks on a symlog axis: 0, and ±1 and ±`lin` when two decades or fewer lie past it; past it decades, at most `most` a side, evenly stepped."""
    import math
    top = max(math.log10(max(map(abs, limits))), math.log10(lin))
    decades = list(range(math.floor(math.log10(lin)) + 1, math.floor(top) + 1))
    out = [0.0, *(t for t in (1.0, lin) if t < max(map(abs, limits)) and len(decades) <= 2)]   # else they crowd 0
    step = max(1, math.ceil(len(decades) / most))
    out += [10.0 ** d for d in decades[::-1][::step]]
    return sorted({s * t for t in out for s in (1, -1) if limits[0] <= s * t <= limits[1]})


def draw(ax, rows, encoding, look, scale=None) -> Drawn:
    lk, hk, vk = encoding["low"], encoding["high"], encoding["value"]
    ek, sk, band = encoding.get("error"), encoding.get("series"), encoding.get("band")
    series = list(dict.fromkeys(r.get(sk) for r in rows)) if sk else [None]
    colours = palette(len(series), look)
    artists, csv, edges = [], [], {}
    for k, s in enumerate(series):
        mine = [r for r in rows if (not sk or r.get(sk) == s) and None not in (number(r.get(lk)), number(r.get(hk)))]
        bins = [(number(r[lk]), number(r[hk]), number(r.get(vk))) for r in mine]
        dash, _ = style(k)
        edges[s] = []
        for run in runs([b for b in bins if b[2] is not None]):
            e = [run[0][0], *(b[1] for b in run)]
            artists.append(ax.stairs([b[2] for b in run], e, linestyle=dash, color=colours[k],
                                     linewidth=look["layout"]["line_width"],
                                     label=None if s is None or edges[s] else label(encoding, str(s))))
            edges[s] += e
        by = {(number(r[lk]), number(r[hk])): r for r in mine}
        if ek:
            at = [(lo, hi, v, number(by[lo, hi].get(ek))) for lo, hi, v in bins if v is not None]
            at = [a for a in at if a[3] is not None]
            if at:
                artists.append(ax.errorbar([(a[0] + a[1]) / 2 for a in at], [a[2] for a in at], yerr=[a[3] for a in at],
                                           fmt="none", ecolor=colours[k], elinewidth=0.8))
        if band:
            for lo, hi, _ in bins:
                a, b = number(by[lo, hi].get(band[0])), number(by[lo, hi].get(band[1]))
                if a is not None and b is not None:
                    artists.append(ax.fill_between([lo, hi], [a, a], [b, b], color=colours[k], alpha=0.18, linewidth=0))
        point = {"point": mine[0]["point"]} if sk and sk != "point" and mine and "point" in mine[0] else {}  # its point (round 50)
        csv += [{**point, **({sk: s} if sk else {}), lk: lo, hk: hi, vk: v,
                 **({ek: by[lo, hi].get(ek)} if ek else {})} for lo, hi, v in bins]
    given = encoding.get("thresholds") or ()
    lines = ([number(v) for v in dict.fromkeys(x for r in rows for x in (r.get(given) or ()))] if isinstance(given, str)
             else [float(v) for v in given])
    vertical = isinstance(given, str)                     # a column's thresholds are values of the bins' axis
    for t in (t for t in lines if t is not None):
        artists.append((ax.axvline if vertical else ax.axhline)(t, color=look["colours"]["muted"], linewidth=0.8,
                                                                 linestyle="--"))
    log_x = encoding.get("log_x")
    if log_x is True or (isinstance(log_x, str) and any(str(r.get(log_x)) in ("True", "true", "1") for r in rows)):
        ax.set_xscale("log")
    else:
        from matplotlib.ticker import MaxNLocator
        ax.xaxis.set_major_locator(MaxNLocator(5))           # a small panel's numbers apart
    notes = []
    if encoding.get("log_y") == "symlog":
        lin = float(encoding.get("linthresh", 10))
        ax.set_yscale("symlog", linthresh=lin)
        ax.set_yticks(symlog_ticks(ax.get_ylim(), lin))
        notes.append(f"y linear within ±{lin:g}, logarithmic past it")
    elif encoding.get("log_y"):
        ax.set_yscale("log")
    ax.set_ylabel(label(encoding, vk))
    if sk and len(series) > 1:
        ax.legend(fontsize=look["layout"]["text"]["legend"], frameon=False)
    columns = (*((sk,) if sk else ()), lk, hk, vk, *((ek,) if ek else ()))
    return Drawn(artists, {}, columns, csv, None, None, notes, {"edges": edges})
