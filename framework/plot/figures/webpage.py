"""framework/plot/figures/webpage.py — document.py's document as one self-contained HTML page (V199): a report's
statistics, until round 57 (a set's summary.html is the documents engine's, round 43, V599).

The same facts, contents, sections, tables, rankings and notes, without pages: a table is whole, however wide, and
scrolls on its own, its header row and its label column sticky. A click on a column's header sorts the table by
it (numbers as numbers, then text; –, ref and blanks last), again the other way; a grouped table sorts within
each of its bands (a <tbody> each), a pinned row (a mean) stays last, and the label column's header puts the table
back in its order. Each item links its notes. Inline CSS and script; no external file or library.

`render(document, numbers, scale)`: the page's text, `numbers` the notes' numbers (document.note_numbers), `scale`
document.py itself, for its bars' reach and colours (V205). Items are read by their fields (a table's headers and
rows, a ranking's names and values), not by their class.
"""

from __future__ import annotations

import html

# The items, moved to documents/html.py (round 43 P3.1), read from there until the report moves (round 57).
from documents.html import (SPACES, SYMBOLS, _caption, _images, _math, _notes, _ranking, _said, _table,  # noqa: F401
                            _text, anchor, colour, formula, shown, text_of)

CSS = """
:root { color-scheme: light; --ink: #0b0b0b; --muted: #52514e; --grid: #e4e3df; --surface: #fcfcfb; --band: #efeeea;
  --link: #14457a; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--surface); color: var(--ink);
  font: 14px/1.45 system-ui, -apple-system, "Segoe UI", "DejaVu Sans", sans-serif; }
header, nav, main, #notes { max-width: 1200px; margin: 0 auto; padding: 0 16px; }
header { padding-top: 24px; }
.kicker { margin: 0; color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: .06em; }
h1 { margin: 4px 0 8px; font-size: 22px; font-weight: 600; overflow-wrap: anywhere; }
h2 { margin: 32px 0 8px; font-size: 18px; font-weight: 600; }
.facts p { margin: 2px 0; }
nav ol { margin: 4px 0; padding-left: 20px; }
nav > ol > li { font-weight: 600; }
nav ol ol { font-weight: 400; }
a { color: var(--link); }
figure { margin: 16px 0 24px; }
figcaption { margin-bottom: 6px; }
figcaption .title { display: block; font-weight: 600; }
figcaption .sub { display: block; color: var(--muted); font-size: 12px; }
.scroll { overflow: auto; max-height: 85vh; max-width: 100%; border: 1px solid var(--grid); }
table { border-collapse: separate; border-spacing: 0; font-size: 12px; font-variant-numeric: tabular-nums; }
th, td { padding: 3px 6px; border-right: 1px solid var(--grid); border-bottom: 1px solid var(--grid);
  white-space: nowrap; text-align: center; }
thead th { position: sticky; top: 0; z-index: 2; background: var(--surface); font-weight: 500; cursor: pointer;
  user-select: none; white-space: normal; min-width: 3.2em; max-width: 10em; vertical-align: bottom; }
thead th[data-dir="up"]::after { content: " ▲"; font-size: 9px; }
thead th[data-dir="down"]::after { content: " ▼"; font-size: 9px; }
th.label { position: sticky; left: 0; z-index: 1; background: var(--surface); text-align: left; font-weight: 400; }
thead th.label { z-index: 3; }
tr.band th { position: sticky; left: 0; background: var(--band); text-align: left; font-weight: 600; }
.b, th.label.b { font-weight: 700; }
td.l { text-align: left; }
td.bar { min-width: 260px; text-align: left; }
.track { position: relative; display: inline-block; vertical-align: middle; width: 200px; height: 10px; }
.track .fill { position: absolute; top: 0; height: 10px; }
.track .axis { position: absolute; top: -2px; width: 1px; height: 14px; background: var(--muted); }
td.bar span { margin-left: 6px; }
p.notes { margin: 4px 0 0; color: var(--muted); font-size: 12px; }
p.formula { margin: 4px 0 10px; text-align: center; font-family: "Cambria Math", "STIX Two Math", serif; }
#notes ol { padding-left: 28px; }
#notes li { margin: 4px 0; }
#notes li:target { background: var(--band); }
footer { height: 32px; }
"""

SCRIPT = """
(function () {
  function value(row, col) {
    var cell = row.cells[col + 1];
    if (!cell) return null;
    var text = (cell.dataset.v !== undefined ? cell.dataset.v : cell.textContent).trim();
    if (text === "" || text === "\\u2013" || text === "ref") return null;
    var number = parseFloat(text.replace(/,/g, "").replace("%", ""));
    return isNaN(number) ? text : number;
  }
  function compare(x, y) {
    if (typeof x === "number" && typeof y === "number") return x - y;
    if (typeof x === "number") return -1;
    if (typeof y === "number") return 1;
    return String(x).localeCompare(String(y));
  }
  Array.prototype.forEach.call(document.querySelectorAll("table.sortable"), function (table) {
    var heads = table.tHead.rows[0].cells;
    Array.prototype.forEach.call(heads, function (th) {
      th.addEventListener("click", function () {
        var col = +th.dataset.col, up = th.dataset.dir !== "up";
        Array.prototype.forEach.call(heads, function (h) { delete h.dataset.dir; });
        if (col >= 0) th.dataset.dir = up ? "up" : "down";
        Array.prototype.forEach.call(table.tBodies, function (body) {
          var rows = Array.prototype.filter.call(body.rows, function (r) { return !r.classList.contains("band"); });
          var pinned = rows.filter(function (r) { return r.classList.contains("pin"); });
          var free = rows.filter(function (r) { return !r.classList.contains("pin"); });
          free.sort(function (a, b) {
            var order = a.dataset.i - b.dataset.i;
            if (col < 0) return order;
            var x = value(a, col), y = value(b, col);
            if (x === null || y === null) return x === y ? order : x === null ? 1 : -1;
            return (up ? compare(x, y) : compare(y, x)) || order;
          });
          free.concat(pinned).forEach(function (r) { body.appendChild(r); });
        });
      });
    });
  });
})();
"""


def _item(item, numbers: dict, scale) -> list[str]:
    if hasattr(item, "files"):
        return _images(item)
    if hasattr(item, "headers"):
        return _table(item, numbers, scale)
    if hasattr(item, "values"):
        return _ranking(item, numbers, scale)
    return _text(item, numbers)


def render(document, numbers: dict, scale) -> str:
    """`document` as one HTML page: its heading and facts, its contents (each section, and the items of a section
    of a few), its sections, its notes numbered as `numbers` says; its colours painted by `scale` (document.Scale)."""
    heading = text_of(document.heading or "Statistics")
    out = ["<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           f"<title>Statistics: {html.escape(document.heading or 'summary')}</title>", f"<style>{CSS}</style>",
           "</head>", "<body>", "<header>", '<p class="kicker">Statistics</p>', f"<h1>{heading}</h1>",
           '<div class="facts">' + "".join(f"<p>{text_of(f)}</p>" for f in document.facts) + "</div>", "</header>",
           '<nav id="contents">', "<h2>Contents</h2>", "<ol>"]
    for item in getattr(document, "front", []):
        out.append(f'<li><a href="#{anchor("i", item.key)}">{text_of(item.title)}</a></li>')
    for section in document.sections:
        listed = [i for i in section.items if not getattr(i, "aside", False)]
        if not listed:
            continue
        inner = ""
        if 1 < len(listed) <= 8:
            inner = "<ol>" + "".join(f'<li><a href="#{anchor("i", i.key)}">{text_of(i.title)}</a></li>'
                                     for i in listed) + "</ol>"
        out.append(f'<li><a href="#{anchor("s", section.key)}">{text_of(section.title)}</a>{inner}</li>')
    if numbers:
        out.append('<li><a href="#notes">Notes</a></li>')
    out += ["</ol>", "</nav>", "<main>"]
    if getattr(document, "front", []):
        out.append(f'<section id="{anchor("s", "front")}">')
        for item in document.front:
            out += _item(item, numbers, scale)
        out.append("</section>")
    for section in document.sections:
        if not section.items:
            continue
        out += [f'<section id="{anchor("s", section.key)}">', f"<h2>{text_of(section.title)}</h2>"]
        for item in section.items:
            out += _item(item, numbers, scale)
        out.append("</section>")
    out.append("</main>")
    if numbers:
        out += ['<section id="notes">', "<h2>Notes</h2>", "<ol>"]
        out += [f'<li id="note-{n}" value="{n}">{text_of(document.notes[key])}</li>'
                for key, n in sorted(numbers.items(), key=lambda kv: kv[1])]
        out += ["</ol>", "</section>"]
    out += ["<footer></footer>", f"<script>{SCRIPT}</script>", "</body>", "</html>", ""]
    return "\n".join(line for line in out if line)
