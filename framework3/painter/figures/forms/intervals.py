"""`intervals`: a dot and its range per row, a second thinner range, rows gathered in sections. Encoding: `row`,
`centre`, `low`, `high`, and optionally `low2`, `high2` (the second range), `section` (rows under their section's name,
sections in the order they come); options `reference` (a value drawn as a line), `log`, `headers` (false: no section's name, a side's), `legend` ({"dot", "bold",
"thin": what each says; "marks": {a mark's NAMES name: what it says here}}: a legend of them, and of the marks drawn). The rows' order is the table's, top to bottom."""

from __future__ import annotations

from painter.figures.forms import Drawn, label, marks, number


def draw(ax, rows, encoding, look, scale=None) -> Drawn:
    rk, ck, lo, hi = encoding["row"], encoding["centre"], encoding["low"], encoding["high"]
    lo2, hi2, sk = encoding.get("low2"), encoding.get("high2"), encoding.get("section")
    ink, muted = look["colours"]["ink"], look["colours"]["muted"]
    sections = list(dict.fromkeys(r.get(sk) for r in rows)) if sk else [None]
    artists, ticks, names, at, keys, csv, y = [], [], [], [], [], [], 0
    headers = []
    for s in sections:
        if s is not None:
            headers.append((y, s))
        if s is not None and encoding.get("headers", True):     # a side sharing the main's rows: the main's alone
            artists.append(ax.text(0.0, y, label(encoding, str(s)), transform=ax.get_yaxis_transform(), ha="right",
                                   va="center", fontsize=look["layout"]["text"]["mark"], fontweight="bold", color=ink))
        if s is not None:
            y += 1                                        # its row kept either way: the sides' rows the main's
        for r in (r for r in rows if not sk or r.get(sk) == s):
            c, a, b = number(r.get(ck)), number(r.get(lo)), number(r.get(hi))
            if lo2 and hi2 and None not in (number(r.get(lo2)), number(r.get(hi2))):
                artists += ax.plot([number(r[lo2]), number(r[hi2])], [y, y], color=muted, linewidth=look["layout"]["line"]["rule"])
            if a is not None and b is not None:
                artists += ax.plot([a, b], [y, y], color=ink, linewidth=look["layout"]["line"]["bold"], solid_capstyle="butt")
            if c is not None:
                artists += ax.plot([c], [y], "o", color=ink, markersize=look["layout"]["marker"]["dot"])
                at.append((c, y, marks.of(r, encoding)))
                keys.append(r.get(rk))
            ticks.append(y)
            names.append(marks.text(label(encoding, str(r.get(rk))), marks.of(r, encoding)))
            csv.append({k: r.get(k) for k in (sk, rk, ck, lo, hi, lo2, hi2) if k})
            y += 1
    placed, went = marks.place(ax, [m for m in at if m[2]], look, [k for k, m in zip(keys, at) if m[2]])
    artists += placed
    if (ref := encoding.get("reference")) is not None:
        artists.append(ax.axvline(float(ref), color=muted, linewidth=look["layout"]["line"]["rule"], linestyle="--"))
    if said := encoding.get("legend"):
        from matplotlib.lines import Line2D
        parts = {"dot": Line2D([], [], color=ink, marker="o", markersize=look["layout"]["marker"]["dot"], linestyle="none"),
                 "bold": Line2D([], [], color=ink, linewidth=look["layout"]["line"]["bold"], solid_capstyle="butt"),
                 "thin": Line2D([], [], color=muted, linewidth=look["layout"]["line"]["rule"])}
        handles = [parts[k] for k in ("dot", "bold", "thin") if said.get(k)] + list(placed)
        ax.legend(handles, [said[k] for k in ("dot", "bold", "thin") if said.get(k)] + [(said.get("marks") or {}).get(a.get_label(), a.get_label()) for a in placed],
                  fontsize=look["layout"]["text"]["legend"], frameon=False)
    ax.set_yticks(ticks, names)
    ax.set_ylim(y - 0.5, -0.5)
    if encoding.get("log"):
        ax.set_xscale("log")
    ax.set_xlabel(label(encoding, ck))
    columns = tuple(k for k in (sk, rk, ck, lo, hi, lo2, hi2) if k)
    return Drawn(artists, went, columns, csv, None, None, [], {"sections": [h[1] for h in headers]})
