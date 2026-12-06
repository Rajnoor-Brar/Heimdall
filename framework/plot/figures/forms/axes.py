"""`axes` (parallel coordinates): a polyline per row across k axes, each axis its own scale. Encoding: `axes` (the
columns, in order), `colour` (a number coloured on its kind's scale), `kind`, `row` (a row's name, in the CSV). Each
axis spans its values' least to greatest (words: equal slots), drawn 0 to 1: a number axis' ends labelled, a words axis' every word (up to `WORDS`, else its ends). A row
with a mark is drawn thicker; with a loss or a cost, the least drawn last, on top. Brushing is the
explorer's (round 43)."""

from __future__ import annotations

from . import Drawn, colour_scale, is_numeric, label, marks, number, ordered

WORDS = 12


def scales(rows: list, columns: list) -> dict:
    """Each axis' scale: ("number", lo, hi) or ("words", [values])."""
    out = {}
    for c in columns:
        values = [r.get(c) for r in rows]
        if is_numeric(values):
            have = [number(v) for v in values if number(v) is not None]
            out[c] = ("number", min(have), max(have))
        else:
            out[c] = ("words", ordered(values))
    return out


def at(value, scale) -> float | None:
    """Where `value` sits on its axis, 0 to 1."""
    if scale[0] == "words":
        names = scale[1]
        return names.index(value) / max(len(names) - 1, 1) if value in names else None
    x = number(value)
    if x is None:
        return None
    lo, hi = scale[1], scale[2]
    return 0.5 if hi == lo else (x - lo) / (hi - lo)


def draw(ax, rows, encoding, look, scale=None) -> Drawn:
    columns = list(encoding["axes"])
    each = scales(rows, columns)
    ck = encoding.get("colour")
    artists, csv = [], []
    if ck:
        shown, norm, cmap = colour_scale([r.get(ck) for r in rows], encoding, look, scale)
    else:
        shown = None
    if ck and encoding.get("kind") in ("loss", "cost"):            # the best on top
        rows = sorted(rows, key=lambda r: -(number(r.get(ck)) if number(r.get(ck)) is not None else float("inf")))
    for r in rows:
        ys = [at(r.get(c), each[c]) for c in columns]
        v = number(r.get(ck)) if ck else None
        colour = cmap(norm(v)) if ck and v is not None else look["colours"]["muted"]
        ms = marks.of(r, encoding)
        artists += ax.plot(range(len(columns)), ys, color=colour, linewidth=1.6 if ms else 0.8, alpha=0.9)
        csv.append({**({encoding["row"]: r.get(encoding["row"])} if encoding.get("row") else {}),
                    **{c: r.get(c) for c in columns}})
    for k, c in enumerate(columns):
        artists.append(ax.axvline(k, color=look["colours"]["ink"], linewidth=0.8))
        s = each[c]
        if s[0] == "words":
            shown_at = s[1] if len(s[1]) <= WORDS else [s[1][0], s[1][-1]]
            ticks = [(at(w, s), label(encoding, str(w))) for w in shown_at]
        else:
            ticks = [(0, f"{s[1]:.4g}"), (1, f"{s[2]:.4g}")]
        for y, text in ticks:
            artists.append(ax.text(k, y, f" {text}", fontsize=look["page"]["small"], va="center", ha="left"))
    ax.set_xticks(range(len(columns)), [label(encoding, c) for c in columns])
    ax.set_yticks([])
    ax.set_ylim(-0.05, 1.05)
    mappable = None
    if ck:
        import matplotlib as mpl
        mappable = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
    went = {}
    for r in rows:
        for m in marks.of(r, encoding):
            went.setdefault(m, []).append(r.get(encoding.get("row", columns[0])))
    cols = (*((encoding["row"],) if encoding.get("row") else ()), *columns)
    return Drawn(artists, went, cols, csv, shown, mappable, [shown.said] if shown and shown.said else [], {"scales": each})
