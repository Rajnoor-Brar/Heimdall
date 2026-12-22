"""`bars`: a bar per row from a baseline. Encoding: `row`, `length`, and `segment` (stacked: a row's segments end to
end) or `group` (grouped: side by side in the row's slot); options `signed` (below the baseline in bar_below's colour),
`top` (the first N rows, in the table's order), `cap` (a bar past it cut there, ▸ at its end), `orientation`
("horizontal", the default, or "vertical"), `base` (0). The rows' order is the table's."""

from __future__ import annotations

from painter.figures.forms import Drawn, label, marks, number, ordered, palette

CAP = "▸"


def draw(ax, rows, encoding, look, scale=None) -> Drawn:
    rk, lk = encoding["row"], encoding["length"]
    by = encoding.get("segment") or encoding.get("group")
    stacked = bool(encoding.get("segment"))
    names = list(dict.fromkeys(r.get(rk) for r in rows))[:encoding.get("top")]
    parts = ordered([r.get(by) for r in rows]) if by else [None]
    colours = dict(zip(parts, palette(len(parts), look)))
    base, cap = float(encoding.get("base", 0.0)), encoding.get("cap")
    horizontal = encoding.get("orientation", "horizontal") == "horizontal"
    bar = ax.barh if horizontal else ax.bar
    width = 0.8 / (1 if stacked or not by else len(parts))
    artists, csv, ends, cut = [], [], {}, []
    for i, name in enumerate(names):
        mine = [r for r in rows if r.get(rk) == name]
        start = base
        for k, part in enumerate(parts):
            r = next((m for m in mine if not by or m.get(by) == part), None)
            x = number(r.get(lk)) if r else None
            if x is None:
                continue
            at = i if stacked or not by else i - 0.4 + width * (k + 0.5)
            left = start if stacked else base
            drawn = x if cap is None or abs(left + x - base) <= cap else (cap - (left - base)) * (1 if x >= 0 else -1)
            colour = look["colours"]["bar_below"] if encoding.get("signed") and x < 0 else colours[part]
            artists.append(bar(at, drawn, width, left, color=colour, label=None if part is None else str(part)))
            if drawn != x:
                end = left + drawn
                artists.append(ax.text(*((end, at) if horizontal else (at, end)), CAP, ha="left" if horizontal else "center",
                                       va="center" if horizontal else "bottom", fontsize=look["layout"]["text"]["mark"],
                                       color=look["colours"]["ink"]))
                cut.append(name)
            csv.append({**({"point": r["point"]} if rk != "point" and "point" in r else {}),       # a label's point (round 50)
                        rk: name, **({by: part} if by else {}), lk: x})
            ends[name] = left + x
            if stacked:
                start += x
    shown = [marks.text(label(encoding, str(n)), marks.of(next(r for r in rows if r.get(rk) == n), encoding))
             for n in names]
    (ax.set_yticks if horizontal else ax.set_xticks)(range(len(names)), shown)
    if horizontal:
        ax.invert_yaxis()                                  # the table's first row on top
    (ax.set_xlabel if horizontal else ax.set_ylabel)(label(encoding, lk))
    if by and len(parts) > 1:                            # a part's colour named once
        handles: dict = {}
        for a in artists:
            if hasattr(a, "patches"):
                handles.setdefault(a.get_label(), a)
        ax.legend(list(handles.values()), [label(encoding, n) for n in handles], fontsize=look["layout"]["text"]["legend"],
                  frameon=False, ncols=min(len(handles), 4), loc="lower center", bbox_to_anchor=(0.5, 1.0))
    went = {}
    for n in names:
        for m in marks.of(next(r for r in rows if r.get(rk) == n), encoding):
            went.setdefault(m, []).append(n)
    notes = [f"{len(set(cut))} bar(s) cut at {cap:g} ({CAP})"] if cut else []
    return Drawn(artists, went, (rk, *((by,) if by else ()), lk), csv, None, None, notes, {"ends": ends})
