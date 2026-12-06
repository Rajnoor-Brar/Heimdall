"""`steps`: a binned series, a level across each bin (a histogram's bins are its analysis's, drawn here). Encoding:
`low`, `high` (a bin's edges), `value`, `error` (a bar at the bin's middle), `series` (a dash each), `band` ([low, high]
columns, a shaded band across each bin); options `thresholds` (values drawn as lines), `log_y`. Bins that touch are one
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
            artists.append(ax.stairs([b[2] for b in run], e, linestyle=dash, color=colours[k], linewidth=1.2,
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
        csv += [{**({sk: s} if sk else {}), lk: lo, hk: hi, vk: v,
                 **({ek: by[lo, hi].get(ek)} if ek else {})} for lo, hi, v in bins]
    for t in encoding.get("thresholds") or ():
        artists.append(ax.axhline(float(t), color=look["colours"]["muted"], linewidth=0.8, linestyle="--"))
    if encoding.get("log_y"):
        ax.set_yscale("log")
    ax.set_ylabel(label(encoding, vk))
    if sk and len(series) > 1:
        ax.legend(fontsize=look["page"]["small"], frameon=False)
    columns = (*((sk,) if sk else ()), lk, hk, vk, *((ek,) if ek else ()))
    return Drawn(artists, {}, columns, csv, None, None, [], {"edges": edges})
