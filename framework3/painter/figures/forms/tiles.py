"""`tiles`: headline numbers, each with its label above and its note below. Encoding: `label`, `value`, `note`;
options `format` (a format spec for numbers, ".4g"), `across` (tiles a line, 4). A row a tile, in the table's order."""

from __future__ import annotations

from painter.figures.forms import Drawn, number

ACROSS = 4


def draw(ax, rows, encoding, look, scale=None) -> Drawn:
    import math
    lk, vk, nk = encoding["label"], encoding["value"], encoding.get("note")
    across = min(encoding.get("across", ACROSS), max(len(rows), 1))
    lines = max(math.ceil(len(rows) / across), 1)
    ink, muted = look["colours"]["ink"], look["colours"]["muted"]
    big, small = look["layout"]["text"]["figure"], look["layout"]["text"]["note"]
    ax.set_axis_off()
    artists, places = [], []
    for k, r in enumerate(rows):
        x, y = (k % across + 0.5) / across, 1 - (k // across + 0.5) / lines
        v = number(r.get(vk))
        shown = format(v, encoding.get("format", ".4g")) if v is not None else str(r.get(vk) if r.get(vk) is not None else "–")
        artists.append(ax.text(x, y + 0.18 / lines, str(r.get(lk)), ha="center", va="bottom", fontsize=small, color=muted,
                               transform=ax.transAxes))
        artists.append(ax.text(x, y, shown, ha="center", va="center", fontsize=big, color=ink, fontweight="bold",
                               transform=ax.transAxes))
        if nk and r.get(nk):
            artists.append(ax.text(x, y - 0.18 / lines, str(r[nk]), ha="center", va="top", fontsize=small, color=muted,
                                   transform=ax.transAxes))
        places.append((x, y))
    csv = [{c: r.get(c) for c in (lk, vk, nk) if c} for r in rows]
    return Drawn(artists, {}, tuple(c for c in (lk, vk, nk) if c), csv, None, None, [], {"places": places})
