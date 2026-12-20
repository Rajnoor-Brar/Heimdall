"""`steps`: a binned series, a level across each bin (a histogram's bins are its analysis's, drawn here). Encoding:
`low`, `high` (a bin's edges), `value`, `error` (a bar at the bin's middle), `series` (a dash each), `band` ([low, high]
columns, a shaded band across each bin); options `thresholds` (values drawn as lines, or the column holding them),
`log_y` (true, or "symlog": linear within ±`linthresh`, 10 by default, log past it, said in a note), `log_x` (true, or
the column saying so: a panel's bins in log), `threshold_names` (the column naming them, each written by its line),
`threshold_styles` ({name: a line style}, "--" else), `threshold_legend` (true: the names in a legend, not by the
lines), `look` ("mpl": filled under its outline at a light alpha, a light grid, ticks out; "root": ROOT's histogram, hollow,
ticks inside on all four sides, no grid, a box of its entries, mean and RMS upper right), `legend` ("inside", the
default, or "bottom": the series named in the figure's own row under the axes, three across, one a line when long). Bins that touch are one
line of stairs; a gap between bins breaks it."""

from __future__ import annotations

from painter.figures.forms import Drawn, palette, label, number

#: A series' name longer than this: the bottom legend one name a line.
LONG_NAME = 40
from painter.figures.forms.lines import style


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
            if encoding.get("look") == "mpl":               # filled under its outline
                artists.append(ax.stairs([b[2] for b in run], e, fill=True, color=colours[k], alpha=0.25, linewidth=0))
            edges[s] += e
        by = {(number(r[lk]), number(r[hk])): r for r in mine}
        if ek:
            at = [(lo, hi, v, number(by[lo, hi].get(ek))) for lo, hi, v in bins if v is not None]
            at = [a for a in at if a[3] is not None]
            if at:
                artists.append(ax.errorbar([(a[0] + a[1]) / 2 for a in at], [a[2] for a in at], yerr=[a[3] for a in at],
                                           fmt="none", ecolor=colours[k], elinewidth=look["layout"]["line"]["rule"]))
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
    named = ([n for n in dict.fromkeys(x for r in rows for x in (r.get(encoding["threshold_names"]) or ()))]
             if vertical and encoding.get("threshold_names") else [])
    styles, keyed = encoding.get("threshold_styles") or {}, encoding.get("threshold_legend")
    for k, t in enumerate(lines):
        if t is None:
            continue
        name = named[k] if k < len(named) else None
        artists.append((ax.axvline if vertical else ax.axhline)(t, color=look["colours"]["muted"], linewidth=look["layout"]["line"]["rule"],
                                                                 linestyle=styles.get(name, "--"),
                                                                 label=label(encoding, name) if keyed and name else None))
        if name is not None and not keyed:                                   # its name up the line from its foot, the lower's left of it
            right = t >= max(v for v in lines if v is not None) and len([v for v in lines if v is not None]) > 1
            artists.append(ax.text(t, 0.03, named[k], rotation=90, ha="left" if right else "right", va="bottom",
                                   color=look["colours"]["muted"],
                                   transform=ax.get_xaxis_transform(), fontsize=look["layout"]["text"]["note"]))
    styled(ax, encoding.get("look"), rows, lk, hk, vk, look, artists)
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
    if sk and len(series) > 1 and encoding.get("legend") == "bottom":     # the figure's, a row of its own under the axes
        handles, names = ax.get_legend_handles_labels()
        ax.figure.legend(handles, names, loc="outside lower center", frameon=False,
                         fontsize=look["layout"]["text"]["legend"],
                         ncols=1 if max(map(len, names)) > LONG_NAME else min(len(names), 3))
    elif sk and len(series) > 1:
        ax.legend(fontsize=look["layout"]["text"]["legend"], frameon=False)
    elif keyed and named:                                    # the thresholds named in a legend, not by their lines,
        ax.legend(fontsize=look["layout"]["text"]["legend"], frameon=True, facecolor=look["colours"]["surface"],
                  edgecolor="none", framealpha=0.85)                 # over the bars it may sit on
    columns = (*((sk,) if sk else ()), lk, hk, vk, *((ek,) if ek else ()))
    return Drawn(artists, {}, columns, csv, None, None, notes, {"edges": edges})


def styled(ax, kind, rows, lk, hk, vk, look, artists) -> None:
    """A panel in its `look`: "mpl" a light grid and ticks out; "root" ticks in on all four sides (minor too), no grid,
    and the statistics box: entries, mean and RMS of the bins' middles weighted by their values."""
    if kind == "mpl":
        ax.grid(True, linewidth=look["layout"]["line"]["faint"], alpha=0.35)
        ax.set_axisbelow(True)
        ax.tick_params(direction="out")
    elif kind == "root":
        import math
        ax.minorticks_on()
        ax.tick_params(which="both", direction="in", top=True, right=True)
        low, high = ax.get_ylim()
        ax.set_ylim(low, high + (high - low) * 0.4)       # the box's room above the bars
        bins = [((number(r[lk]) + number(r[hk])) / 2, number(r.get(vk)) or 0.0) for r in rows
                if None not in (number(r.get(lk)), number(r.get(hk)))]
        n = sum(w for _, w in bins)
        mean = sum(x * w for x, w in bins) / n if n else 0.0
        rms = math.sqrt(sum(w * (x - mean) ** 2 for x, w in bins) / n) if n else 0.0
        text = f"Entries  {n:g}\nMean  {mean:.4g}\nRMS  {rms:.4g}"
        artists.append(ax.text(0.97, 0.97, text, transform=ax.transAxes, ha="right", va="top", family="monospace",
                               fontsize=look["layout"]["text"]["note"], color=look["colours"]["ink"],
                               bbox={"boxstyle": "square,pad=0.3", "facecolor": look["colours"]["surface"],
                                     "edgecolor": look["colours"]["ink"], "linewidth": 0.6}))
