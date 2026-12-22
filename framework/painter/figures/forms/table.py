"""`table`: rows × columns of text, each column in its format, the marks before a row's first cell. Encoding:
`columns` (in order), `formats` ({column: a format spec, as "{:.3g}"'s inside}), `shade` ({column: its kind}: the cell
coloured on its kind's scale), `cut` (`CUT`). The rows come in their table's order: the form sorts nothing.

The cut rule: the first `cut` rows, and every vetoed row after them; the form says how many it left out."""

from __future__ import annotations

from painter.figures.forms import Drawn, colour_scale, label, marks, number

CUT = 25


def kept(rows: list, encoding: dict) -> list:
    """The rows shown: the first `cut`, then every vetoed one."""
    cut = encoding.get("cut", CUT)
    return [row for k, row in enumerate(rows) if k < cut or "vetoed" in marks.of(row, encoding)]


def cell(value, fmt: str | None) -> str:
    x = number(value)
    if value is None or value == "":
        return "–"
    if fmt and x is not None:
        return format(x, fmt)
    return str(value)


def draw(ax, rows, encoding, look, scale=None) -> Drawn:
    columns = list(encoding["columns"])
    formats = encoding.get("formats") or {}
    shown = kept(rows, encoding)
    text = [[cell(row.get(c), formats.get(c)) for c in columns] for row in shown]
    for line, row in zip(text, shown):
        line[0] = marks.text(line[0], marks.of(row, encoding))
    surface = look["colours"]["surface"]
    colours = [[surface] * len(columns) for _ in shown]
    scales = {}
    for c, kind in (encoding.get("shade") or {}).items():
        if c in columns:
            rng, norm, cmap = colour_scale([row.get(c) for row in shown], {**encoding, "kind": kind}, look,
                                           (scale or {}).get(c) if isinstance(scale, dict) else None)
            scales[c] = rng
            for k, row in enumerate(shown):
                if number(row.get(c)) is not None:
                    colours[k][columns.index(c)] = cmap(norm(number(row[c])))
    ax.set_axis_off()
    artists = []
    if shown:
        t = ax.table(cellText=text, cellColours=colours, colLabels=[label(encoding, c) for c in columns],
                     loc="upper center", cellLoc="left", edges="horizontal")
        t.auto_set_font_size(False)
        t.set_fontsize(look["layout"]["text"]["note"])
        artists.append(t)
    went = {}
    for row in shown:
        for m in marks.of(row, encoding):
            went.setdefault(m, []).append(row.get(columns[0]))
    left = len(rows) - len(shown)
    notes = [f"{left} of {len(rows)} rows left out: the first {encoding.get('cut', CUT)} and every vetoed shown"] if left else []
    first = next(iter(scales.values()), None)
    return Drawn(artists, went, tuple(columns), [{c: row.get(c) for c in columns} for row in shown], first, None, notes,
                 {"scales": scales})
