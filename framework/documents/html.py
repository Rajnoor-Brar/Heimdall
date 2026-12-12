"""framework/documents/html.py — a document as one web page in the one shell (round 43 P3, R43 § The web pages, D15,
D17, D20, D21).

* **The walk** (`render`): the tree, filled, in the tree's order: the title over the page, the contents as a sidebar
  (`data-toc`: the tree's numbers, each section's anchor its id, each linked to its page in the PDF when the typeset's
  pages are known), each part and section (its number, title and ask), each block as its kind shows it, then the
  notes and the terms used. Every id unique; every internal link resolves.
* **The shell** (`web/shell.html.j2`, kind `document`, `gallery` (V601); the explorer is round 57's): a header with the
  breadcrumbs and the set's links, a footer with Heimdall's version, the date and the stamp; light and dark following
  the system, with a toggle (`data-theme`). The CSS (`web/style.css.j2`, from the look's colours) and `web/heimdall.js`
  are inlined: the page is self-contained but for its figures (D15).
* **Figures** are SVG, PNG past `svg_max_kb` (D17), each linked to its PDF, SVG, PNG and CSV where they are.
* **The items** (a table, a ranking, a text, images), moved from plot/figures/webpage.py (gone with the report's own
  pipeline, round 57), unchanged for the same item but for the table's `data-sort`: `scale` (the caller's: a look's paints, its
  bars' reach and colours) colours them.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

import jinja2

from . import ROOT
from . import model as m
from . import prose as p

WEB = ROOT / "web"
#: An SVG larger than this (KB) is shown as its PNG (D17): [web] svg_max_kb's default, schema/documents.toml's.
SVG_MAX_KB = 400


# ── the items (moved from plot/figures/webpage.py, round 43 P3.1) ──────────────────────────────────────────────────

#: TeX's commands as characters, for a label's $…$.
SYMBOLS = {"alpha": "α", "beta": "β", "gamma": "γ", "Gamma": "Γ", "delta": "δ", "Delta": "Δ", "epsilon": "ε",
           "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ", "Theta": "Θ", "kappa": "κ", "lambda": "λ",
           "Lambda": "Λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "Pi": "Π", "rho": "ρ", "sigma": "σ",
           "Sigma": "Σ", "tau": "τ", "phi": "φ", "varphi": "φ", "Phi": "Φ", "chi": "χ", "psi": "ψ", "Psi": "Ψ",
           "omega": "ω", "Omega": "Ω", "ell": "ℓ", "cdot": "·", "times": "×", "pm": "±", "mp": "∓", "to": "→",
           "rightarrow": "→", "leftarrow": "←", "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥", "neq": "≠",
           "approx": "≈", "sim": "∼", "infty": "∞", "sqrt": "√", "langle": "⟨", "rangle": "⟩", "prime": "′",
           "circ": "°", "gg": "≫", "ll": "≪", "propto": "∝", "sum": "Σ", "int": "∫", "partial": "∂"}
SPACES = {",": "\u2009", ";": "\u2005", ":": "\u2005", " ": " ", "!": "", "quad": "\u2003", "qquad": "\u2003\u2003"}

def _math(tex: str) -> str:
    """A $…$ span as HTML: TeX's commands as characters, ^{…} and _{…} raised and lowered."""
    s = html.escape(tex, quote=False)
    s = re.sub(r"\\(?:mathrm|text|textrm|mathit|mathbf|mathsf|rm|it|bf|operatorname)\s*\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\(quad|qquad|[,;:! ])", lambda m: SPACES[m[1]], s)
    s = re.sub(r"\\([A-Za-z]+)", lambda m: SYMBOLS.get(m[1], m[1]), s)
    s = re.sub(r"\^\{([^{}]*)\}", r"<sup>\1</sup>", s)
    s = re.sub(r"_\{([^{}]*)\}", r"<sub>\1</sub>", s)
    s = re.sub(r"\^(\S)", r"<sup>\1</sup>", s)
    s = re.sub(r"_(\S)", r"<sub>\1</sub>", s)
    return s.replace("{", "").replace("}", "")


def text_of(label: str) -> str:
    """A label as HTML: its text escaped, its $…$ spans as _math reads them (an odd dollar is a dollar)."""
    parts = str(label).split("$")
    if len(parts) % 2 == 0:
        return html.escape(str(label), quote=False)
    return "".join(_math(part) if k % 2 else html.escape(part, quote=False) for k, part in enumerate(parts))


def colour(value) -> str:
    """A colour for CSS: a name or #hex as it is, an (r, g, b) of 0–1 as #hex."""
    if isinstance(value, (tuple, list)):
        return "#" + "".join(f"{max(0, min(255, round(255 * c))):02x}" for c in value[:3])
    return html.escape(str(value), quote=True)


def anchor(prefix: str, key: str) -> str:
    return f"{prefix}-" + re.sub(r"[^A-Za-z0-9_-]", "-", key)


def _notes(item, numbers: dict) -> str:
    named = sorted({numbers[k] for k in item.notes if k in numbers})
    if not named:
        return ""
    links = ", ".join(f'<a href="#note-{n}">{n}</a>' for n in named)
    return f'<p class="notes">{"Notes" if len(named) > 1 else "Note"} {links}</p>'


def _caption(item) -> str:
    sub = f'<span class="sub">{text_of(item.subtitle)}</span>' if getattr(item, "subtitle", "") else ""
    return f'<figcaption><span class="title">{text_of(item.title)}</span>{sub}</figcaption>'


def _table(table, numbers: dict, scale) -> list[str]:
    heads = "".join(f'<th data-col="{j}">{text_of(h)}</th>' for j, h in enumerate(table.headers))
    out = [f'<figure class="item" id="{anchor("i", table.key)}">', _caption(table),
           '<div class="scroll"><table class="sortable" data-sort>',
           f'<thead><tr><th class="label" data-col="-1" title="the table\'s own order"></th>{heads}</tr></thead>']
    body, at = [], 0
    for row in table.rows:
        if getattr(row, "only", "") == "pdf":
            continue
        if row.band:
            if body:
                out.append("<tbody>" + "".join(body) + "</tbody>")
            body = [f'<tr class="band"><th colspan="{len(table.headers) + 1}">{text_of(row.label)}</th></tr>']
            continue
        cells = []
        for cell in row.cells:
            kinds = " ".join(k for k, on in (("b", cell.bold), ("l", getattr(cell, "align", "center") == "left")) if on)
            style = ";".join(f"{name}:{colour(value)}" for name, value, plain in (
                ("background", scale.paint(cell.fill), scale.SURFACE), ("color", scale.paint(cell.ink), scale.INK))
                             if colour(value) != plain)              # the look's own colours go without saying
            cells.append(f'<td{f" class={chr(34)}{kinds}{chr(34)}" if kinds else ""}'
                         f'{f" style={chr(34)}{style}{chr(34)}" if style else ""}>{text_of(cell.text)}</td>')
        kinds = " ".join(k for k, on in (("pin", getattr(row, "pinned", False)),) if on)
        label = f'<th class="label{" b" if row.bold else ""}">{text_of(row.label)}</th>'
        body.append(f'<tr data-i="{at}"{f" class={chr(34)}{kinds}{chr(34)}" if kinds else ""}>{label}{"".join(cells)}</tr>')
        at += 1
    if body:
        out.append("<tbody>" + "".join(body) + "</tbody>")
    out += ["</table></div>", _notes(table, numbers), "</figure>"]
    return out


def shown(value: float) -> str:
    """A number as the PDF shows it (document.shown)."""
    return f"{value:,.0f}" if 100 <= abs(value) < 1e6 else f"{value:.3g}"


def _ranking(ranking, numbers: dict, scale) -> list[str]:
    """A ranking as a table, a bar in each row's cell: from 0, or from its base both ways (a ratio's 1), as far as
    `scale`.reach; a bar beyond is cut at the cell's end, its value marked, and coloured as the PDF's (V205)."""
    values = ranking.values
    offsets = [v - ranking.base if ranking.base else max(v, 0.0) for v in values]
    span, absurd = (scale.reach(offsets) or (0.05 if ranking.base else 1.0)), scale.absurd_from(offsets)
    out = [f'<figure class="item" id="{anchor("i", ranking.key)}">', _caption(ranking),
           '<div class="scroll"><table class="sortable" data-sort>',
           '<thead><tr><th class="label" data-col="-1" title="the ranking\'s own order">point (pages)</th>'
           '<th data-col="0">value</th></tr></thead><tbody>']
    for i, (name, value, offset) in enumerate(zip(ranking.names, values, offsets)):
        drawn = min(span, max(-span if ranking.base else 0.0, offset))
        if ranking.base:
            share = drawn / span * 50
            left, wide, axis = 50 + min(share, 0.0), abs(share), '<span class="axis" style="left:50%"></span>'
        else:
            left, wide, axis = 0.0, drawn / span * 100, '<span class="axis" style="left:0"></span>'
        fill = colour(scale.colour_of(offset, span, absurd, *ranking.colours))
        said = shown(value) if drawn == offset else \
            (scale.CUT[0] + shown(value) if drawn >= 0 else shown(value) + scale.CUT[1])
        out.append(f'<tr data-i="{i}"><th class="label">{text_of(name)}</th><td class="bar" data-v="{value!r}">'
                   f'<span class="track">{axis}<span class="fill" style="left:{left:.2f}%;width:{wide:.2f}%;'
                   f'background:{fill}"></span></span><span>{html.escape(said)}</span></td></tr>')
    out += ["</tbody></table></div>", _notes(ranking, numbers), "</figure>"]
    return out


def _said(text: str, bold) -> str:
    """A text line: bold whole (`bold` True), or its lead bold (`bold` the string it starts with)."""
    if isinstance(bold, str) and text.startswith(bold):
        return f"<strong>{text_of(bold)}</strong>{text_of(text[len(bold):])}"
    return f"<strong>{text_of(text)}</strong>" if bold else text_of(text)


def formula(plain: str) -> str:
    """A formula's plain form on its own line, after the prose it belongs to."""
    return f'<p class="formula">{html.escape(plain, quote=False)}</p>'


def _text(text, numbers: dict) -> list[str]:
    lines = "".join(f"<p>{_said(line[1], line[3] if len(line) > 3 else False)}</p>"
                    + (formula(line[4][1]) if len(line) > 4 and line[4] else "")
                    for line in text.lines if line[1])
    return [f'<figure class="item" id="{anchor("i", text.key)}">', _caption(text), lines, _notes(text, numbers),
            "</figure>"]


def _images(item) -> list[str]:
    """Images beside the summary (round 34; a view's figures, round 44 P5.3), each a link to its file around it, its
    caption under it with a link to its CSV when it has one; one the summary leaves to the web page loaded lazily."""
    def one(src, caption, csv="", lazy=False):
        at = html.escape(src, quote=True)
        table = f' · <a href="{html.escape(csv, quote=True)}">CSV</a>' if csv else ""
        later = ' loading="lazy"' if lazy else ""
        return (f'<p><a href="{at}"><img src="{at}" alt="{html.escape(caption, quote=True)}" style="max-width:100%"'
                f"{later}></a><br>{text_of(caption)}{table}</p>")
    shown = "".join(one(*entry) for entry in item.files)
    return [f'<figure class="item" id="{anchor("i", item.key)}">', _caption(item), shown, "</figure>"]


def _item(item, numbers: dict, scale) -> list[str]:
    if hasattr(item, "files"):
        return _images(item)
    if hasattr(item, "headers"):
        return _table(item, numbers, scale)
    if hasattr(item, "values"):
        return _ranking(item, numbers, scale)
    return _text(item, numbers)


# ── the walk ───────────────────────────────────────────────────────────────────────────────────────────────────────

def web_file(path: str, folder: Path, max_kb: int = SVG_MAX_KB) -> str:
    """A figure's file for the web page (D17), relative to the page's `folder`: its SVG when there is one no larger than
    `max_kb`, else its PNG, else the path as given."""
    given = Path(path)
    svg, png = given.with_suffix(".svg"), given.with_suffix(".png")
    if (folder / svg).is_file() and (folder / svg).stat().st_size <= max_kb * 1024:
        return svg.as_posix()
    if (folder / png).is_file():
        return png.as_posix()
    return given.as_posix()


def _links(path: str, csv: str, folder: Path) -> str:
    given = Path(path)
    found = [(fmt.upper(), given.with_suffix(f".{fmt}").as_posix()) for fmt in ("pdf", "svg", "png", "eps")
             if (folder / given.with_suffix(f".{fmt}")).is_file()]
    found += [("CSV", csv)] if csv else []
    return " · ".join(f'<a href="{html.escape(at, quote=True)}">{name}</a>' for name, at in found)


def _view(item, folder: Path, max_kb: int, cut: int) -> list[str]:
    """A view's figures: each its web file, linked to its other formats and its CSV; past the PDF's `cut`, said so."""
    out = [f'<figure class="item view" id="{anchor("i", item.key)}" data-figure>', _caption(item)]
    for k, entry in enumerate(item.files):
        path, caption, csv, lazy = (list(entry) + ["", False])[:4]
        at = html.escape(web_file(path, folder, max_kb), quote=True)
        later = ' loading="lazy"' if lazy or k >= 4 else ""
        out.append(f'<div class="figure"><a href="{at}"><img src="{at}" alt="{html.escape(caption, quote=True)}"{later}>'
                   f'</a><p class="caption">{text_of(caption)}<span class="formats">{_links(path, csv, folder)}</span></p></div>')
    if cut and len(item.files) > cut:
        out.append(f'<p class="cut">The PDF holds the first {cut} of these {len(item.files)}; this page holds every one.</p>')
    out.append("</figure>")
    return out


def _grid(item, folder: Path, max_kb: int) -> list[str]:
    """A grid (a report's pages, compare figures, files; round 57): its set's head when it starts one, its caption, then
    its figures, `columns` a row, each its image (loaded lazily past the first row; a PDF alone embedded) linked to its
    file, its label under it with its other formats and its CSV."""
    out = [f'<figure class="item grid" id="{anchor("i", item.key)}" data-figure style="--columns:{max(1, item.columns)}">']
    if item.head:
        facts = "".join(f"<dt>{html.escape(what)}</dt><dd>{'<br>'.join(text_of(line) for line in lines)}</dd>"
                        for what, lines in item.facts)
        out.append(f'<div class="head"><h4>{text_of(item.head)}</h4>' + (f"<dl>{facts}</dl>" if facts else "") + "</div>")
    if item.title or item.subtitle:
        out.append(_caption(item))
    out.append('<div class="panels">')
    for k, (file, image, label, page, csv) in enumerate(item.figures):
        shown = html.escape(web_file(image or file, folder, max_kb), quote=True)
        to = html.escape(file + (f"#page={page}" if page else ""), quote=True)
        later = ' loading="lazy"' if k >= item.columns else ""
        view = f'<object data="{shown}" type="application/pdf"><a href="{to}">{text_of(label)}</a></object>' \
            if shown.endswith(".pdf") else f'<a href="{to}"><img src="{shown}" alt="{html.escape(label, quote=True)}"{later}></a>'
        out.append(f'<div class="panel">{view}'
                   f'<p class="caption">{text_of(label)}<span class="formats">{_links(file, csv, folder)}</span></p></div>')
    out += ["</div>", "</figure>"]
    return out


def _card(item) -> list[str]:
    """What a tool was given (round 57, V210): its flags, its options and its card's lines alike, highlighted, then what
    varied as a table or each point's lines; each file beside it linked."""
    from .cards import html_line
    code = lambda lines: "<pre>" + "\n".join(html_line(line) for line in lines) + "</pre>"    # noqa: E731
    link = lambda what: (f' (<a href="{html.escape(item.files[what], quote=True)}">'              # noqa: E731
                         f"{html.escape(Path(item.files[what]).name)}</a>)" if what in item.files else "")
    out = [f'<figure class="item card" id="{anchor("i", item.key)}">', _caption(item)]
    out += [f'<p class="flags">{text_of(flag)}</p>' for flag in item.flags]
    if item.options:
        out += ["<p>Its options, alike in every point:</p>", code(item.options)]
    if item.baseline:
        out += [f"<p>Its card, alike in every point{link('baseline')}:</p>", code(item.baseline)]
    if not (item.rows or item.lines):
        return out + ["<p>Nothing else varied from point to point.</p>", "</figure>"]
    out.append(f"<p>What varied, point by point{link('varied')}:</p>")
    if item.keys:
        head = "".join(f"<th><code>{html.escape(k)}</code></th>" for k in item.keys)
        rows = "".join(f'<tr><th class="label">{text_of(label)}</th>' +
                       "".join(f"<td><code>{html.escape(str(row.get(k, '—')))}</code></td>" for k in item.keys) + "</tr>"
                       for label, row in item.rows)
        out.append(f'<div class="scroll"><table><thead><tr><th class="label">Point</th>{head}</tr></thead>'
                   f"<tbody>{rows}</tbody></table></div>")
    else:
        out += [line for label, own in item.lines if own for line in (f"<p><strong>{text_of(label)}</strong></p>", code(own))]
    return out + ["</figure>"]


def _tiles(data: dict) -> list[str]:
    tiles = "".join(f'<div class="tile"><span class="value">{html.escape(str(v))}</span>'
                    f'<span class="label">{html.escape(label)}</span></div>' for v, label in data.get("tiles", ()))
    facts = "".join(f"<p>{text_of(f)}</p>" for f in data.get("facts", ()))
    return [f'<div class="tiles">{tiles}</div>' if tiles else "", f'<div class="facts">{facts}</div>' if facts else ""]


def _record(items: list, numbers: dict) -> list[str]:
    """The method record: each stage a Text whose key is its anchor (`method-<stage>`, prose.method's target)."""
    out = []
    for item in items:
        lines = "".join(f"<p>{_said(line[1], line[3] if len(line) > 3 else False)}</p>"
                        + (formula(line[4][1]) if len(line) > 4 and line[4] else "") for line in item.lines if line[1])
        out += [f'<div class="record" id="{html.escape(item.key, quote=True)}">',
                f"<h4>{text_of(item.title)}</h4>" if item.title else "", lines, _notes(item, numbers), "</div>"]
    return out


def _block(block, data, numbers: dict, scale, voice, folder: Path, max_kb: int) -> list[str]:
    kind = block.KIND
    if kind == "prose":
        return [f'<div class="prose" id="{html.escape(block.id, quote=True)}">{voice.render(block.template, data)}</div>']
    if kind == "tiles":
        return _tiles(data)
    if kind == "view":
        return [line for item in data for line in _view(item, folder, max_kb, block.cut)]
    if kind == "table":
        return [line for item in data for line in _item(item, numbers, scale)]
    if kind == "record":
        return _record(data, numbers)
    if kind in ("pages", "compare") or (kind == "files" and isinstance(data, list)):
        return [line for item in data for line in _grid(item, folder, max_kb)]
    if kind == "tools":
        return [line for item in data for line in _card(item)]
    if kind == "files":
        return _images(data)
    if kind == "raw":
        return [data]
    return []


def shown_blocks(section, filled) -> list:
    """A section's blocks the web page shows: not the PDF's alone, with data."""
    return [b for b in section.blocks if b.only != "pdf" and filled.has(b.id)]


def contents(document: m.Document, numbers: dict, pages: dict, pdf: str) -> list[str]:
    """The sidebar: the tree's parts and sections, numbered, each linked to its anchor and to its PDF page."""
    depth = document.layout.get("contents_depth", 2)
    if not depth:
        return []

    def link(ident: str, title: str, number: str) -> str:
        to_pdf = f' <a class="pdf" href="{html.escape(pdf, quote=True)}#page={pages[ident]}" title="its page in the PDF">' \
            f"p.{pages[ident]}</a>" if pdf and ident in pages else ""
        n = f'<span class="n">{number}</span> ' if number else ""
        return f'<a href="#{ident}">{n}{text_of(title)}</a>{to_pdf}'
    out = ['<nav id="contents" data-toc>', "<h2>Contents</h2>", "<ol>"]
    for part in document.parts:
        inner = ""
        if depth >= 2 and part.sections:
            inner = "<ol>" + "".join(f"<li>{link(s.id, s.title, numbers.get(s.id, ''))}</li>" for s in part.sections) + "</ol>"
        out.append(f"<li>{link(m.anchor(part), part.title, numbers.get(m.anchor(part), ''))}{inner}</li>")
    out += ["</ol>", "</nav>"]
    return out


def body(document: m.Document, filled, scale, folder: Path, pages: dict | None = None, pdf: str = "") -> tuple[str, str]:
    """The page's main and its sidebar, as HTML: the tree in order, filled (`filled`: model.Filled), its figures
    found under `folder` (the page's own), its sections linked to `pages` of `pdf` when given."""
    numbers, notes = m.numbered(document), m.note_numbers(document, filled)
    voice, max_kb = p.Prose("html"), int(document.layout.get("web", {}).get("svg_max_kb", SVG_MAX_KB))
    out = []
    for part in document.parts:
        number = numbers.get(m.anchor(part), "")
        out += [f'<section class="part" id="{m.anchor(part)}">',
                f'<h2 class="part-title">{f"<span class=n>{number}</span> " if number else ""}{text_of(part.title)}</h2>']
        for section in part.sections:
            n = numbers.get(section.id, "")
            out += [f'<section class="section" id="{section.id}" data-section>',
                    f'<h3>{f"<span class=n>{n}</span> " if n else ""}{text_of(section.title)}</h3>']
            if section.ask:
                out.append(f'<div class="ask">{voice.render(section.ask, filled.fields.get(section.id, {}))}</div>')
            if section.note:
                out.append(f'<p class="ask">{text_of(section.note)}</p>')
            for block in shown_blocks(section, filled):
                out += _block(block, filled.data[block.id], notes, scale, voice, folder, max_kb)
            out.append("</section>")
        out.append("</section>")
    if notes:
        out += ['<section id="notes">', "<h2>Notes</h2>", "<ol>"]
        out += [f'<li id="note-{n}" value="{n}">{text_of(filled.notes[key])}</li>'
                for key, n in sorted(notes.items(), key=lambda kv: kv[1])]
        out += ["</ol>", "</section>"]
    if voice.used:
        out += ['<section id="terms">', "<h2>Terms</h2>", "<dl>"]
        out += [f'<dt id="{at}">{word}</dt><dd>{said}</dd>' for at, word, said in voice.definitions()]
        out += ["</dl>", "</section>"]
    return "\n".join(line for line in out if line), "\n".join(contents(document, numbers, pages or {}, pdf))


def _env() -> jinja2.Environment:
    """The shell's environment: strict, no autoescape (the shell escapes its fields with `e`; the body is HTML already)."""
    return jinja2.Environment(loader=jinja2.FileSystemLoader(str(WEB)), undefined=jinja2.StrictUndefined,
                              autoescape=False, trim_blocks=True, lstrip_blocks=True)


def style(colours: dict) -> str:
    """The page's CSS from the look's colours (its ink, muted, gridline, surface and accent), dark ones beside."""
    return _env().get_template("style.css.j2").render(c=colours)


def script() -> str:
    return (WEB / "heimdall.js").read_text(encoding="utf-8")


def render(document: m.Document, filled, scale, folder: Path, pages: dict | None = None, pdf: str = "") -> str:
    """`document` as one page in the shell (kind `document`): self-contained but for its figures."""
    main, sidebar = body(document, filled, scale, folder, pages, pdf)
    meta = filled.meta
    title = next((filled.data.get(b.id) for b in document.front if b.KIND == "title" and filled.has(b.id)), None) or {}
    page = _env().get_template("shell.html.j2").render(
        kind="document", title=title.get("title") or document.title, subtitle=title.get("subtitle", ""),
        kicker=title.get("kicker", ""), crumbs=meta.get("crumbs", ()), links=meta.get("links", ()),
        version=meta.get("version", ""), date=meta.get("date", ""), stamp=meta.get("stamp", ""),
        css=style(meta.get("colours") or {}), js=script(), main=main, sidebar=sidebar)
    return page.rstrip() + "\n"


def gallery(title: str, sections: list, folder: Path, meta: dict) -> str:
    """A gallery (round 57 P4, V601) in the shell (kind `gallery`): a set's pages or the sets drawn in a folder.
    `sections`: (heading, what) in order, `what` a model.Grid (a batch's pages) or a list of (label, [(text, href)])
    (a set each, its links); each section a `data-section`, the sidebar their list (`data-toc`). `meta` as a
    document's: crumbs, links, version, date, stamp, colours."""
    main, toc = [], []
    for heading, what in sections:
        ident = anchor("s", heading or "pages")
        out = [f'<section class="section" id="{ident}" data-section>'] + ([f"<h3>{text_of(heading)}</h3>"] if heading else [])
        if isinstance(what, m.Grid):
            out += _grid(what, folder, SVG_MAX_KB)
        else:
            out += ['<ul class="sets">'] + [f"<li>{text_of(label)}: " + " · ".join(
                f'<a href="{html.escape(href, quote=True)}">{html.escape(text)}</a>' for text, href in links) + "</li>"
                for label, links in what] + ["</ul>"]
        main += out + ["</section>"]
        toc.append(f'<li><a href="#{ident}">{text_of(heading or title)}</a></li>')
    sidebar = ['<nav id="contents" data-toc>', "<ol>", *toc, "</ol>", "</nav>"] if len(toc) > 1 else []
    page = _env().get_template("shell.html.j2").render(
        kind="gallery", title=title, subtitle="", kicker="", crumbs=meta.get("crumbs", ()), links=meta.get("links", ()),
        version=meta.get("version", ""), date=meta.get("date", ""), stamp=meta.get("stamp", ""),
        css=style(meta.get("colours") or {}), js=script(), main="\n".join(main), sidebar="\n".join(sidebar))
    return page.rstrip() + "\n"


def _slider(kind: str, key: str, label: str, value: float) -> str:
    shown = f"{value:g}"
    return (f'<label class="slider"><span title="{html.escape(key, quote=True)}">{text_of(label)}</span>'
            f'<input type="range" min="0" max="{max(4.0, 2 * value):g}" step="0.05" value="{shown}" '
            f'data-weight="{kind}" data-key="{html.escape(key, quote=True)}" data-recorded="{shown}"><output>{shown}</output></label>')


def explorer(data: dict, meta: dict, folder: Path) -> str:
    """A stat set's explorer (round 57 P7, D9) in the shell (kind `explorer`), `data` documents/explorer.payload's,
    embedded (D16). Live: the weights (a slider a category, a group, an observable in no group), the order's shift from
    the recorded one, the live views (`data-live`: leaderboard, parallel, duet, the observables' boards), the snippet
    (`data-copy`); recorded: the reasons, at the top. Then every view of the set as drawn, each marked recorded."""
    from . import explorer as dexplorer
    chain, main, toc = data["chain"], [], []

    def section(ident: str, title: str, body: list, extra: str = "") -> None:
        main.extend([f'<section class="section" id="{ident}" data-section{extra}>', f"<h3>{text_of(title)}</h3>", *body,
                     "</section>"])
        toc.append(f'<li><a href="#{ident}">{text_of(title)}</a></li>')
    if not data["live"]:
        section("recorded-mode", "Recorded", ['<p class="why">This page shows the set as it was recorded: '
                                             + "; ".join(text_of(w) for w in data["recorded"]) + ".</p>"])
    else:
        grouped = {o for members in chain["groups"].values() for o in members}
        sliders = ['<div class="sliders"><h4>Categories</h4>']
        sliders += [_slider("category", k, k, w) for k, w in chain["category_weights"].items()]
        if chain["groups"]:
            sliders.append("<h4>Groups</h4>")
            sliders += [_slider("group", g, g, 1.0) for g in chain["groups"]]
        sliders.append("<h4>Observables</h4>")
        sliders += [_slider("observable", o, o.rsplit("/", 1)[-1], w * chain["split"].get(o, 1))
                    for o, w in chain["weights"].items() if o not in grouped]
        sliders += ["</div>", '<p><button type="button" data-reset>Recorded weights</button></p>',
                    '<p class="shift" data-shift>The order is the recorded one.</p>']
        section("weights", "Weights", sliders, " data-explorer")
        titles = {"leaderboard": "Leaderboard", "parallel": "Parallel coordinates", "duet": "Duets",
                  "observables": "Each observable's board"}
        notes = {"leaderboard": "Each point's loss, its bar split by its categories' shares; ★ the leader; vetoed points "
                                "last, as recorded.",
                 "parallel": "A line a point over each quantity and its loss; drag along an axis to keep the points within.",
                 "duet": "Each pair of quantities: a cell each pair of values, its best loss (darker is lower).",
                 "observables": "One observable's points by their loss on it, under the weights above."}
        for view in dexplorer.LIVE:
            if view == "parallel" and not data["quantities"] or view == "duet" and len(data["quantities"]) < 2:
                continue
            picker = ('<select data-board>' + "".join(f'<option value="{html.escape(o, quote=True)}">{html.escape(o)}</option>'
                                                      for o in data["observables"]) + "</select>") if view == "observables" else ""
            section(f"live-{view}", titles[view], [f'<figure class="item live" data-live="{view}">',
                                                   f'<figcaption><span class="sub">{notes[view]}</span></figcaption>',
                                                   picker, '<div class="canvas"></div>', "</figure>"])
        section("snippet", "Snippet", [f'<p>These weights as <code>[stats.sets.{html.escape(data["set"])}]</code> reads them: '
                                       "put them in the errand and run its statistics again.</p>",
                                       '<pre id="snippet-text" data-snippet></pre>',
                                       '<p><button type="button" data-copy="snippet-text">Copy</button></p>'])
    figures = []
    for k, entry in enumerate(data["views"]):
        at, csv, ident = html.escape(entry["path"], quote=True), entry.get("csv", ""), anchor("r", f"{entry['view']}-{k}")
        figures += [f'<figure class="item view recorded" id="{ident}" data-figure>',
                    f'<figcaption><span class="title">{text_of(entry["title"])}</span><span class="sub">recorded</span></figcaption>',
                    f'<div class="figure"><a href="{at}"><img src="{at}" alt="{html.escape(entry["caption"], quote=True)}" loading="lazy"></a>'
                    f'<p class="caption">{text_of(entry["caption"])}<span class="formats">{_links(entry["path"], csv, folder)}</span></p></div>',
                    "</figure>"]
    if figures:
        section("recorded", "Recorded views", figures)
    main.append(f'<script type="application/json" id="explorer-data">{dexplorer.embedded(data)}</script>')
    sidebar = ['<nav id="contents" data-toc>', "<ol>", *toc, "</ol>", "</nav>"]
    page = _env().get_template("shell.html.j2").render(
        kind="explorer", title="Explorer", subtitle=data["heading"] or data["set"], kicker="", crumbs=meta.get("crumbs", ()),
        links=meta.get("links", ()), version=meta.get("version", ""), date=meta.get("date", ""), stamp=meta.get("stamp", ""),
        css=style(meta.get("colours") or {}), js=script(), main="\n".join(main), sidebar="\n".join(sidebar))
    return page.rstrip() + "\n"
