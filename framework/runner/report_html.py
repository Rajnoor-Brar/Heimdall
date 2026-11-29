"""A placed report written as HTML (rank 4): its index page, with the given settings highlighted.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

from . import statstable, viewer
from .palettes import load as load_palettes
from .report_place import Configs, Prose, STATS, Typeset
from .report_plan import METHOD_TITLE, Plan, Section, _fell_lines, slug
from .report_sources import _value
from .report_tex import _method_at, highlight


def _highlight_html(line: str) -> str:
    """A card's line as index.html shows it: highlight's colours as spans."""
    marked = highlight(line)
    out, at = [], 0
    pattern = re.compile(r"\\hd(K|P|N|B)\{((?:[^{}]|\\hd(?:LB|RB|BS)\{\})*)\}|\{\\hdC (.*)\}$|\\hd(LB|RB|BS)\{\}")
    report = load_palettes().report
    colours = {"K": "var(--accent-code)", "P": "var(--muted)", "N": report["code_number"], "B": report["code_keyword"]}
    for found in pattern.finditer(marked):
        out.append(html.escape(marked[at:found.start()]))
        if found[1]:
            inner = re.sub(r"\\hd(LB|RB|BS)\{\}", lambda m: {"LB": "{", "RB": "}", "BS": "\\"}[m[1]], found[2])
            weight = ";font-weight:600" if found[1] == "K" else ""
            out.append(f'<span style="color:{colours[found[1]]}{weight}">{html.escape(inner)}</span>')
        elif found[3] is not None:
            inner = re.sub(r"\\hd(LB|RB|BS)\{\}", lambda m: {"LB": "{", "RB": "}", "BS": "\\"}[m[1]], found[3])
            out.append(f'<span style="color:var(--muted);font-style:italic">{html.escape(inner)}</span>')
        else:
            out.append(html.escape({"LB": "{", "RB": "}", "BS": "\\"}[found[4]]))
        at = found.end()
    return "".join(out) + html.escape(marked[at:])


def _given_html(shown: Configs, out: Path, accent: str) -> str:
    """A tool's configuration as index.html shows it: its notes, its options, its baseline (highlighted) and what
    varied, as text."""
    item, esc = shown.given, html.escape
    link = lambda path: f'<a href="{esc(path.relative_to(out).as_posix(), quote=True)}">{esc(path.name)}</a>'   # noqa: E731
    code = lambda lines: (f'<pre style="--accent-code:{accent}">'                                            # noqa: E731
                          + "\n".join(_highlight_html(line) for line in lines) + "</pre>")
    parts = [f"<p>{item.points()} complete point(s)</p>", *(f"<p><em>{esc(note)}</em></p>" for note in item.notes)]
    if item.options:
        parts.append("<p>Its options, alike in every point:</p>" + code([f"{k} = {_value(v)}" for k, v in item.options.items()]))
    if shown.baseline is not None:
        parts.append(f"<p>Its card, alike in every point ({link(shown.baseline)}):</p>{code(item.baseline)}")
    if not any(own for _, _, own in item.varied):
        return "\n".join([*parts, "<p>Nothing else varied from point to point.</p>"])
    parts.append(f"<p>What varied, point by point ({link(shown.varied)}):</p>")
    table = item.table()
    if table is None:
        parts += [f"<p><strong>{esc(label)}</strong></p>{code(own)}" for _, label, own in item.varied if own]
    else:
        keys, rows = table
        parts.append("<table><tr><th>Point</th>" + "".join(f"<th><code>{esc(k)}</code></th>" for k in keys) + "</tr>"
                     + "".join(f"<tr><td>{esc(label)}</td>" + "".join(f"<td><code>{esc(row.get(k, '—'))}</code></td>" for k in keys)
                               + "</tr>" for (_, label, _), row in zip(item.varied, rows)) + "</table>")
    return "\n".join(parts)


def shown_text(label: str) -> str:
    """A label as index.html's titles show it, plain Unicode: its $…$ as the statistics' pages read them
    (webpage.text_of: `$k_T$` → kT, `$\\sqrt{s}$` → √s), tags dropped."""
    return html.unescape(re.sub(r"<[^>]+>", "", statstable.bars().webpage.text_of(label)))


def _index(plan: Plan, placed: list[tuple[Section, list]], method: Prose | None, out: Path) -> Path:
    """index.html (the viewer): a block a grid, its panels the PNGs, a set's facts under its first grid's title,
    and a block a tool's configuration, as text, How the numbers are made where the PDF has it; the sources and their
    summaries' pages up front."""
    blocks = []
    at = _method_at(plan, placed) if method else -1
    for number, (section, grids) in enumerate(placed, 1):
        if number - 1 == at:
            blocks.append(viewer.Shown("method", METHOD_TITLE, [], body=method.html))
        for k, grid in enumerate(grids, 1):
            if isinstance(grid, Configs):
                blocks.append(viewer.Shown(f"s{number:02d}-{k:03d}", f"{shown_text(section.title)}: {grid.given.caption}", [],
                                           body=_given_html(grid, out, plan.look.accent)))
                continue
            if isinstance(grid, Typeset):
                link = lambda path: (f'<a href="{html.escape(path.relative_to(out).as_posix(), quote=True)}">'   # noqa: E731
                                     f"{html.escape(path.name)}</a>")
                said = [f"<p>Typeset in <a href=\"report.pdf\">report.pdf</a>"
                        + (f"; as one page: {link(grid.page)}" if grid.page else "") + ".</p>",
                        "<p>Its numbers: " + ", ".join(link(p) for p in grid.data) + "</p>"]
                blocks.append(viewer.Shown(f"s{number:02d}-{k:03d}", f"{shown_text(section.title)}: {shown_text(grid.title)}", [],
                                           body="\n".join(said)))
                continue
            panels = [(label or (f"page {n}" if len(grid.pngs) > 1 else ""), png) for n, (label, png)
                      in enumerate(zip(grid.labels, grid.pngs), 1)]
            notes = [f"{what}: " + "; ".join(shown_text(line) for line in lines) for what, lines in grid.head.facts] if grid.head else []
            blocks.append(viewer.Shown(f"s{number:02d}-{k:03d}", f"{shown_text(section.title)}: {shown_text(grid.title)}", panels, notes))
    if at == len(placed):
        blocks.append(viewer.Shown("method", METHOD_TITLE, [], body=method.html))
    summaries = {p.name: p for p in sorted((out / STATS / "summaries").glob("*.html"))} if (out / STATS / "summaries").is_dir() else {}
    rows = []
    for source in plan.sources:
        f = source.facts()
        links = [f'<a href="{STATS}/summaries/{html.escape(n, quote=True)}">{html.escape(n.split("__", 1)[1][:-5])}</a>'
                 for n in summaries if n.startswith(slug(source.address) + "__")]
        marked = f" [{html.escape(f['mark'])}]" if f["mark"] else ""
        rows.append(f"<tr><td><code>{html.escape(f['address'])}</code></td><td>{html.escape(f['configuration'])}{marked}</td>"
                    f"<td>{f['complete']}/{f['points']}</td><td>{html.escape(f['events'])}</td><td>{html.escape(f['against'])}</td>"
                    f"<td>{' · '.join(links)}</td></tr>")
    front = ('    <header><h2>Sources</h2><span class="more"><a href="report.pdf">report.pdf</a></span></header>\n'
             '    <table><tr><th>Source</th><th>Configuration</th><th>Points</th><th>Events</th><th>Compared against</th>'
             '<th>Statistics summary</th></tr>\n    ' + "\n    ".join(rows) + "\n    </table>")
    fell = _fell_lines(plan)
    if fell:
        front += "\n    <p>Drawn for this report:</p>\n    <ul>" + "".join(f"<li>{html.escape(line)}</li>" for line in fell) + "</ul>"
    return viewer.page(out / "index.html", plan.title, blocks, front)
