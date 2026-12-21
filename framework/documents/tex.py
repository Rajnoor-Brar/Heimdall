r"""framework/documents/tex.py — a document as a TeX project (round 43 P4, R43 § TeX and latexmk, D11, D18, D19).

* **The items** (a table, a ranking, a text, a view's figures), moved from plot/figures/typeset.py (gone with the
  report's own pipeline, round 57), their TeX unchanged for the same item:
  * a **table** is one `longtable` a column block: the fewest blocks that fit the width (its data columns in order,
    its last `tail` columns on the last block), each with the row labels; its header again on each page, a band (a
    group's name) across it, a cell's fill, ink and weight as the model says, a summing row after a rule;
  * a **ranking** is a table of bars drawn with rules: from 0, or both ways from its base (a ratio's 1), as far as the
    scale's reach; a bar beyond is cut, its value marked, its colour the scale's `colour_of` (V205);
  * a **text** its lines, a formula as display maths after its line; **images** a view's printed pages, each the
    text's width at most.
  `scale` (the caller's: a look's paints, its bars' reach and colours, its text measures) colours and measures them;
  `tex` is the escaper (`tex`: specials escaped, `$…$` kept); `width` the text's width in bp.
* **The walk** (`project`): the tree, filled, as the files of a project latexmk compiles in its folder: `main.tex` (the
  front, each part's title, each section `\input` in the tree's order and its note after it when the work dir holds
  one, then the notes and terms, `back.tex`), `heimdall.sty` (`style`: the look and the layout, a part per engine),
  `sections/NN_<id>.tex`, `tables/<block>.tex`, `latexmkrc`. Its figures are under `figures/`, a link to the views'
  folder (documents/project.py makes it).
* **Our numbers:** `\hdPart` and `\hdSection` set the tree's (model.numbered), not LaTeX's counters, each labelled by
  its anchor (its page read back from the .aux: documents/typeset.py) and a line in the contents, which is its
  bookmark.
"""

from __future__ import annotations

import dataclasses
import hashlib
import re
import tomllib
from pathlib import Path

import jinja2

from . import ROOT
from . import model as m
from . import prose as p

LATEX = ROOT / "latex"
ENGINES = ("lualatex", "pdflatex")

# ── the escaper (moved from plot/figures/layout.py, round 43 P4.1) ────────────────────────────────────────────────

SPECIALS = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "#": r"\#", "_": r"\_", "{": r"\{",
            "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", '"': r"\textquotedbl{}"}


def tex(text: str) -> str:
    """Text for LaTeX: its specials escaped, `$…$` kept as math (an odd `$` is escaped too), and `--` two hyphens, not
    TeX's en dash (a flag: `--json`)."""
    parts = text.split("$")
    if len(parts) % 2 == 0:                  # an odd count of $: no math, all text
        parts = [text.replace("$", "\0")]
    out = []
    for number, part in enumerate(parts):
        if number % 2:
            out.append(f"${part}$")
        else:
            out.append("".join(SPECIALS.get(c, c) for c in part).replace("\0", r"\$").replace("--", "-{}-"))
    return "".join(out)


# ── the items (moved from plot/figures/typeset.py, round 43 P4.1) ──────────────────────────────────────────────────

SIZE = 8.0                      # pt: a table's text, as the preamble's \hdTable sets it
PAD = 5.0                       # bp: a cell's padding, each side (\tabcolsep)
LABEL_MOST = 170.0              # bp: a row label's column, at most (its text wraps)
HEAD_LINES = 3                  # a column header's most lines
RANK_BAR = 190.0                # bp: a ranking's bar track
BAR_HEIGHT = 5.0                # bp
ROW = 14.0                      # bp: a table's row, about (\\arraystretch 1.3 of 10.5)
WHOLE = 14                      # a table of this many rows or fewer starts on a page that holds it whole; a longer one
HEAD_ROWS = 4                   # its title, header and this many rows

#: documents.toml's [density.<level>] (latex.toml's until round 43 P1.3): compact, dense, normal (the default), roomy, spacious.
DENSITY = tomllib.loads((ROOT.parent / "schemas" / "documents.toml").read_text(encoding="utf-8"))["density"]
#: A table's line over its text, as normal sets it (8 pt on 10.5): every level's tables keep it, \arraystretch spacing
#: their rows, so a level's stretch is its body's alone.
TABLE_LEAD = 10.5 / 8.0


def density_of(level: str) -> dict:
    """A level's lengths (DENSITY), refused by name when it is not one."""
    if level not in DENSITY:
        raise ValueError(f"no density {level!r}: one of {', '.join(DENSITY)}")
    return DENSITY[level]


class measured:
    """`scale` (a document.Scale) with a table's text measured at `level`'s table size, where typeset measures at SIZE."""

    def __init__(self, scale, level: str = "normal"):
        self._scale, self._factor = scale, density_of(level)["table"] / SIZE

    def __getattr__(self, name: str):
        return getattr(self._scale, name)

    def width(self, text: str, size: float, bold: bool = False) -> float:
        return self._scale.width(text, size * self._factor, bold)


#: The colour names an item may carry (summary_model's ink on a dark fill), as xcolor's HTML model takes them.
NAMES = {"white": "FFFFFF", "black": "000000"}


def _hex(value) -> str:
    """A colour as xcolor's HTML model takes it (RRGGBB): from #rrggbb, (r, g, b) of 0–1, or a name NAMES holds."""
    if isinstance(value, (tuple, list)):
        return "".join(f"{max(0, min(255, round(255 * c))):02X}" for c in value[:3])
    text = str(value)
    if len(text) == 7 and text.startswith("#"):
        return text[1:].upper()
    if text.lower() in NAMES:
        return NAMES[text.lower()]
    raise ValueError(f"no colour {text!r}: #rrggbb, (r, g, b) of 0–1, or one of {', '.join(NAMES)}")


def _inches(text: str, scale) -> float:
    return scale.width(text, SIZE) if text else 0.0


def _width(text: str, scale, lines: int = 1) -> float:
    """bp a text takes at SIZE, over at most `lines` lines (its longest word at least)."""
    if not text:
        return 0.0
    whole = _inches(text, scale)
    longest = max((_inches(w, scale) for w in text.split()), default=whole)
    return 72.0 * max(longest, whole / lines)


def _marks(item, numbers: dict) -> str:
    named = sorted({numbers[k] for k in getattr(item, "notes", ()) if k in numbers})
    return "\\textsuperscript{" + ",".join(str(n) for n in named) + "}" if named else ""


#: A view's figure in the PDF: at most this share of the text's height, its width the text's (round 44 P5.3).
FIGURE_HEIGHT = 0.42


def keep(item) -> float:
    """bp an item's start needs on its page: its title and its rows, all of a short table's, else HEAD_ROWS; a view's
    title and its first figure."""
    if getattr(item, "printed", None):
        return 24.0 + FIGURE_HEIGHT * 700.0
    rows = len(getattr(item, "rows", None) or getattr(item, "names", None) or getattr(item, "lines", None) or [])
    return 24.0 + (12.0 if getattr(item, "subtitle", "") else 0.0) + 3 * ROW + (rows if rows <= WHOLE else HEAD_ROWS) * ROW


def _title(item, numbers: dict, tex) -> list[str]:
    lines = [f"\\hdKeep{{{keep(item):.0f}bp}}", f"\\hdItem{{{tex(item.title)}{_marks(item, numbers)}}}"]
    if getattr(item, "subtitle", ""):
        lines.append(f"\\hdSub{{{tex(item.subtitle)}}}")
    return lines


def _cell(cell, tex, scale) -> str:
    """A table's cell in TeX, its ink and fill painted by `scale`; the look's own ink and surface go without saying."""
    ink, fill = scale.paint(cell.ink), scale.paint(cell.fill)
    text = tex(cell.text) if cell.text not in ("", None) else ""
    if cell.bold and text:
        text = f"\\textbf{{{text}}}"
    if _hex(ink) != _hex(scale.INK) and text:
        text = f"\\textcolor[HTML]{{{_hex(ink)}}}{{{text}}}"
    if getattr(cell, "align", "center") == "left":
        text = "\\raggedright\\arraybackslash " + text
    fill = "" if _hex(fill) == _hex(scale.SURFACE) else f"\\cellcolor[HTML]{{{_hex(fill)}}}"
    return fill + text


def _blocks(widths: list[float], room: float, tail: int) -> list[list[int]]:
    """Column indices a block, the fewest that fit `room` bp, in order; the last `tail` columns together on the
    last block."""
    body = list(range(len(widths) - tail)) if tail else list(range(len(widths)))
    kept = list(range(len(widths) - tail, len(widths))) if tail else []
    blocks: list[list[int]] = [[]]
    for j in body:
        if blocks[-1] and sum(widths[i] for i in blocks[-1]) + widths[j] > room:
            blocks.append([])
        blocks[-1].append(j)
    if kept:
        if blocks[-1] and sum(widths[i] for i in blocks[-1] + kept) > room:
            blocks.append([])
        blocks[-1] += kept
    return [b for b in blocks if b]


def table(item, numbers: dict, scale, tex, width: float) -> list[str]:
    """A table as `longtable` column blocks (see the module's doc)."""
    headers, rows = list(item.headers), [r for r in item.rows if getattr(r, "only", "") != "html"]     # the PDF's rows
    cells = [r for r in rows if not r.band]
    label_w = min(LABEL_MOST, max([_width(r.label, scale) for r in rows] + [_width("point", scale)])) + 2 * PAD
    widths = []
    for j, head in enumerate(headers):
        texts = [r.cells[j].text for r in cells if j < len(r.cells)]
        widths.append(max([_width(head, scale, HEAD_LINES)] + [_width(t, scale) for t in texts]) * 1.06 + 2 * PAD)
    blocks = _blocks(widths, width - label_w - 1, getattr(item, "tail", 0)) if headers else [[]]
    out = _title(item, numbers, tex)
    for k, block in enumerate(blocks):
        spec = f"@{{}}>{{\\raggedright\\arraybackslash}}p{{{label_w - 2 * PAD:.1f}bp}}" + \
            "".join(f">{{\\centering\\arraybackslash}}p{{{widths[j] - 2 * PAD:.1f}bp}}" for j in block)
        head = " & " + " & ".join(f"\\textbf{{{tex(headers[j])}}}" for j in block) + "\\\\"
        span = len(block) + 1
        if k:
            out.append("\\hdBlockGap")
        out += [f"\\begin{{hdTable}}{{{spec}}}", "\\toprule", head, "\\midrule", "\\endfirsthead",
                f"\\multicolumn{{{span}}}{{@{{}}l}}{{\\hdContinued}}\\\\", "\\toprule", head, "\\midrule", "\\endhead",
                "\\bottomrule", "\\endfoot"]
        for row in rows:
            if row.band:
                out.append(f"\\multicolumn{{{span}}}{{@{{}}>{{\\columncolor{{hdband}}[0pt][\\tabcolsep]}}l}}{{\\textbf{{{tex(row.label)}}}}}\\\\")
                continue
            if getattr(row, "pinned", False):
                out.append("\\midrule")
            label = tex(row.label)
            label = f"\\textbf{{{label}}}" if row.bold else label
            out.append(label + " & " + " & ".join(_cell(row.cells[j], tex, scale)
                                                  if j < len(row.cells) else "" for j in block) + "\\\\")
        out.append("\\end{hdTable}")
    return out


def _shown(value: float) -> str:
    return f"{value:,.0f}" if 100 <= abs(value) < 1e6 else f"{value:.3g}"


def _bar(offset: float, span: float, track: float, both: bool, colour: str) -> str:
    """A bar in a picture `track` bp wide: from its left, or both ways from its middle; an axis line at 0."""
    drawn = min(span, max(-span if both else 0.0, offset))
    if both:
        middle = track / 2
        length = abs(drawn) / span * middle if span else 0.0
        x = middle - length if drawn < 0 else middle
        axis = middle
    else:
        length = drawn / span * track if span else 0.0
        x, axis = 0.0, 0.0
    return (f"\\begin{{picture}}({track:.1f},{BAR_HEIGHT + 2:.1f})"
            f"\\put({x:.2f},1){{\\textcolor[HTML]{{{_hex(colour)}}}{{\\rule{{{max(length, 0.0):.2f}bp}}{{{BAR_HEIGHT}bp}}}}}}"
            f"\\put({axis:.2f},0){{\\textcolor{{hdrule}}{{\\rule{{0.5bp}}{{{BAR_HEIGHT + 2:.1f}bp}}}}}}"
            "\\end{picture}")


def ranking(item, numbers: dict, scale, tex, width: float) -> list[str]:
    """A ranking as a table of bars (see the module's doc)."""
    values = list(item.values)
    base = item.base
    offsets = [v - base if base else max(v, 0.0) for v in values]
    span = scale.reach(offsets) or (0.05 if base else 1.0)
    absurd = scale.absurd_from(offsets)
    label_w = min(LABEL_MOST + 40, max([_width(n, scale) for n in item.names] + [60.0])) + 2 * PAD
    value_w = max([_width(_shown(v), scale) for v in values] + [30.0]) + 18 + 2 * PAD
    track = max(60.0, min(RANK_BAR, width - label_w - value_w - 2 * PAD))
    spec = (f"@{{}}>{{\\raggedright\\arraybackslash}}p{{{label_w - 2 * PAD:.1f}bp}}"
            f">{{\\raggedright\\arraybackslash}}p{{{track:.1f}bp}}>{{\\raggedleft\\arraybackslash}}p{{{value_w - 2 * PAD:.1f}bp}}")
    head = "\\textbf{point (pages)} & & \\textbf{value}\\\\"
    out = _title(item, numbers, tex)
    out += [f"\\begin{{hdTable}}{{{spec}}}", "\\toprule", head, "\\midrule", "\\endfirsthead",
            "\\multicolumn{3}{@{}l}{\\hdContinued}\\\\", "\\toprule", head, "\\midrule", "\\endhead", "\\bottomrule", "\\endfoot"]
    for name, value, offset in zip(item.names, values, offsets):
        both = bool(base)
        drawn = min(span, max(-span if both else 0.0, offset))
        colour = scale.colour_of(offset, span, absurd, *item.colours)
        said = _shown(value) if drawn == offset else (scale.CUT[0] + _shown(value) if drawn >= 0 else _shown(value) + scale.CUT[1])
        out.append(f"{tex(name)} & {_bar(offset, span, track, both, colour)} & {tex(said)}\\\\")
    out.append("\\end{hdTable}")
    return out


def text(item, numbers: dict, tex) -> list[str]:
    """A text item: its lines, a paragraph each. An aside (a table's "Made by") is one block, never broken across a page:
    no break inside its paragraphs, nor between them, so no line of it is left alone."""
    out = _title(item, numbers, tex)
    body: list[str] = []
    for line in item.lines:
        number, said, _, bold, formula = (list(line) + ["", "", "", False, ()])[:5]
        if not said:
            continue
        if isinstance(bold, str) and said.startswith(bold):            # a lead: bold, the rest as it is
            said = "\\textbf{" + prose(bold, tex) + "}" + prose(said[len(bold):], tex)
        else:
            said = "\\textbf{" + prose(said, tex) + "}" if bold else prose(said, tex)
        body.append((f"\\hdMuted{{{number}.}}~" if number else "") + said + "\\par")
        if formula:
            body.append(display(formula[0]))
    if getattr(item, "aside", False) and body:
        return out + ["{\\interlinepenalty=10000", *(b + "\\nopagebreak" for b in body[:-1]), body[-1] + "}"]
    return out + body


#: The notes' plain-text symbols, set as math in prose (the longest first).
PROSE_MATH = (("|log10 r|", r"$|\log_{10} r|$"), ("log10 x", r"$\log_{10} x$"), ("y_ref", r"$y_{\mathrm{ref}}$"),
              ("σ_ref", r"$\sigma_{\mathrm{ref}}$"), ("Δx", r"$\Delta x$"))


def prose(text: str, tex) -> str:
    """A note's text for a paragraph: its symbols as math, the rest escaped."""
    for word, latex in PROSE_MATH:
        text = text.replace(word, latex)
    return tex(text)


def paragraph(text: str, tex) -> str:
    return f"\\hdPara{{{prose(text, tex)}}}"


def display(formula: str) -> str:
    """A formula (LaTeX math, as given) on its own line, after the prose it belongs to."""
    return f"\\[ {formula} \\]"


def definition(name: str, formula: str, text: str, tex) -> list[str]:
    """A statistic defined: its name, its formula (LaTeX math, set in display), then what it sums over and means."""
    return ["\\hdKeep{120bp}", f"\\hdDefinition{{{tex(name)}}}{{{formula}}}{{{prose(text, tex)}}}"]


def images(item, numbers: dict, tex) -> list[str]:
    """A view's figures the PDF sets (its `printed`), each the text's width at most, FIGURE_HEIGHT of its height, its
    caption under it; a file not drawn (none there, or in `item.missing`: its job failed this pass) is said, not
    typeset. An included PDF's file name and page are kept out of the summary (pdfTeX's PTEX keys), so its bytes are the
    same wherever the set is."""
    out = [r"\ifdefined\pdfsuppressptexinfo\pdfsuppressptexinfo=14\fi", *_title(item, numbers, tex)]
    for path, caption, *page in item.printed:
        if path in getattr(item, "missing", ()):            # its job failed this pass: an older file is not set either
            out += ["\\par\\hdSub{(not drawn)}\\par", *([f"\\hdSub{{{tex(caption)}}}"] if caption else [])]
            continue
        which = f",page={page[0]}" if page and str(path).endswith(".pdf") else ""   # a view's one PDF: its page (round 52)
        shown = (f"\\includegraphics[width=\\linewidth,height={FIGURE_HEIGHT}\\textheight,keepaspectratio{which}]"
                 f"{{{Path(path).as_posix()}}}")
        out += [f"\\par\\IfFileExists{{{Path(path).as_posix()}}}{{\\noindent{shown}}}{{\\hdSub{{(not drawn)}}}}\\par",
                *([f"\\hdSub{{{tex(caption)}}}"] if caption else [])]
    return out


#: Characters pdflatex sets as they are (T1, textcomp); MATH's as math; any other is declared, shown as ?, so a
#: card in any script never stops a document.
SAFE = set("–—‘’“”…•·±×÷→←€µ")
MATH = {**{c: f"\\{n}" for c, n in zip("αβγδεζηθικλμνξπρστυφχψωΓΔΘΛΞΠΣΥΦΨΩ",
                                        ("alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi pi rho "
                                         "sigma tau upsilon phi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma Upsilon "
                                         "Phi Psi Omega").split())},
        "∞": r"\infty", "−": "-", "≤": r"\leq", "≥": r"\geq", "≈": r"\approx", "≠": r"\neq", "≡": r"\equiv",
        "√": r"\surd", "∑": r"\sum", "∫": r"\int", "∂": r"\partial", "∈": r"\in", "⊕": r"\oplus", "⊗": r"\otimes",
        "∝": r"\propto", "∼": r"\sim", "↔": r"\leftrightarrow", "↑": r"\uparrow", "↓": r"\downarrow",
        "⌈": r"\lceil", "⌉": r"\rceil", "⌊": r"\lfloor", "⌋": r"\rfloor", "○": r"\circ", "⇒": r"\Rightarrow", "ℓ": r"\ell", "ħ": r"\hbar",
        "⁺": "^{+}", "⁻": "^{-}", "⁰": "^{0}", "⁴": "^{4}", "⁵": "^{5}", "⁶": "^{6}", "⁷": "^{7}", "⁸": "^{8}",
        "⁹": "^{9}", "₀": "_{0}", "₁": "_{1}", "₂": "_{2}", "₃": "_{3}", "₄": "_{4}"}


def unicode(texts: list[str]) -> list[str]:
    """Each character pdflatex would stop at (outside Latin-1, Latin Extended-A and SAFE): as its math when MATH
    knows it (χ, Δ, ≤, …), else as ?."""
    odd = sorted({c for text in texts for c in text if ord(c) >= 0x180 and c not in SAFE})
    return [f"\\DeclareUnicodeCharacter{{{ord(c):04X}}}{{" + (f"\\ensuremath{{{MATH[c]}}}" if c in MATH else "?") + "}"
            for c in odd]


def _item(item, numbers: dict, scale, tex, width: float) -> list[str]:
    if getattr(item, "printed", None):
        return images(item, numbers, tex)
    if hasattr(item, "headers"):
        return table(item, numbers, scale, tex, width)
    if hasattr(item, "values"):
        return ranking(item, numbers, scale, tex, width)
    return text(item, numbers, tex)


#: pdflatex's fonts by the look's family (the report's and heimdall.sty's): sans math in Latin Modern's letters.
FONTS = {"sans": "\n".join([r"\renewcommand{\familydefault}{\sfdefault}", r"\usepackage[T1]{sansmath}",
                            r"\SetSymbolFont{letters}{sans}{OML}{lmm}{m}{it}", r"\SetSymbolFont{symbols}{sans}{OMS}{lmsy}{m}{n}",
                            r"\SetMathAlphabet{\mathsfsl}{sans}{T1}{qhv}{m}{it}", r"\DeclareSymbolFont{hdgreek}{OT1}{lmss}{m}{n}",
                            *(rf'\DeclareMathSymbol{{\{name}}}{{\mathord}}{{hdgreek}}{{"{k:02X}}}' for k, name in
                              enumerate("Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega".split())),
                            r"\sansmath"]),
         "serif": "\n".join([r"\usepackage{tgtermes}", r"\renewcommand{\familydefault}{\rmdefault}"])}


# ── the page ───────────────────────────────────────────────────────────────────────────────────────────────────────

#: A paper's (width, height) in bp, portrait.
PAPER = {"a4": (595.28, 841.89), "letter": (612.0, 792.0)}
MM = 72 / 25.4                                  # bp in a mm
#: A head's or a foot's field as TeX (`title`, `section`, `page`; `date` and `version` from the fill's meta).
FIELDS = {"title": r"\hdDocTitle", "section": r"\leftmark", "page": r"\hdPageOf"}


def text_width(layout: dict) -> float:
    """The text's width in bp, as the layout's paper, orientation and margins leave it: a table's and a figure's (the
    prose's columns, layout.columns, never hold one)."""
    width, height = PAPER[layout["paper"]]
    return (height if layout["orientation"] == "landscape" else width) - (layout["margins"][0] + layout["margins"][1]) * MM


def _places(fields: list[str], meta: dict, alone: str) -> list[tuple[str, str]]:
    """A head's or foot's fields at fancyhdr's places: one `alone` (L or C); else the first left, the last right, any
    between centred, joined by a dot."""
    said = [FIELDS.get(f) or (tex(meta.get("date", "")) if f == "date" else tex(f"Heimdall {meta.get('version', '')}".strip()))
            for f in fields]
    if len(said) <= 1:
        return [(alone, s) for s in said]
    middle = [("C", r"\enspace·\enspace ".join(said[1:-1]))] if len(said) > 2 else []
    return [("L", said[0]), *middle, ("R", said[-1])]


def _env() -> jinja2.Environment:
    """heimdall.sty's environment: strict; << >>, <% %> and <# #>, which TeX's braces leave alone."""
    return jinja2.Environment(loader=jinja2.FileSystemLoader(str(LATEX)), undefined=jinja2.StrictUndefined,
                              autoescape=False, block_start_string="<%", block_end_string="%>",
                              variable_start_string="<<", variable_end_string=">>", comment_start_string="<#",
                              comment_end_string="#>", trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=True)


def style(document: m.Document, scale, engine: str, title: str, meta: dict | None = None, texts=()) -> str:
    """heimdall.sty: `document`'s layout (paper, margins, density, font, size, head and foot, parts, contents depth),
    the look's colours (`scale`'s ink, muted and accent), `title` (TeX) heading its pages, a part for `engine`; under
    pdflatex each character of `texts` it cannot set declared (`unicode`). Under lualatex the PDF's /ID is the
    document's own (its id, title and stamp), not LuaTeX's, made from the file's path: the same input, the same bytes."""
    if engine not in ENGINES:
        raise ValueError(f"no TeX engine {engine!r}: one of {', '.join(ENGINES)}")
    layout, meta = document.layout, meta or {}
    level = density_of(layout["density"])
    size = layout.get("size") or level["body"]
    stretch, table_size, gap = level["stretch"], level["table"], level["display"]
    return _env().get_template("heimdall.sty.j2").render(
        engine=engine, document=document.id, font=layout["font"], fonts=FONTS[layout["font"]],
        unicode=unicode(list(texts)) if engine == "pdflatex" else [], paper=layout["paper"],
        orientation=layout["orientation"], margins=[f"{x:g}" for x in layout["margins"]],
        pdftitle=title, title=title, ink=_hex(scale.INK), muted=_hex(scale.MUTED), accent=_hex(scale.ACCENT),
        size=f"{size:g}", line=f"{round(size * stretch, 1):g}", density=layout["density"],
        table=f"{table_size:g}", tableline=f"{round(table_size * TABLE_LEAD, 1):g}", parskip=f"{level['parskip']:g}",
        display=f"{gap:g}", displayplus=f"{round(gap / 3, 1):g}", short=f"{round(gap / 2, 1):g}",
        tocdepth=max(0, layout["contents_depth"] - 1), parts=layout["parts"],
        head=_places(layout["header"], meta, "L"), foot=_places(layout["footer"], meta, "C"),
        trailer="<" + hashlib.md5(f"{document.id}\0{title}\0{meta.get('stamp', '')}".encode()).hexdigest().upper() + ">")


# ── the walk ───────────────────────────────────────────────────────────────────────────────────────────────────────

def slug(ident: str) -> str:
    """An id as a file name's stem TeX inputs (no dot: TeX would read it as an extension)."""
    return re.sub(r"[^A-Za-z0-9-]+", "-", ident).strip("-") or "x"


def shown_blocks(section, filled) -> list:
    """A section's blocks the PDF shows: not the web page's alone, with data."""
    return [b for b in section.blocks if b.only != "html" and filled.has(b.id)]


def _local(path, views: Path | None) -> str:
    """A figure's path as the project names it: under `figures/` (the link to the views' folder) when it is there."""
    if views is not None:
        try:
            return "figures/" + Path(path).resolve().relative_to(Path(views).resolve()).as_posix()
        except ValueError:
            pass
    return Path(path).as_posix()


def _view(item, numbers: dict, views, cut: int, columns: int) -> list[str]:
    """A view's printed pages, the first `cut` (0: all), said when cut; `columns` of them a row (layout.grid)."""
    printed = [(_local(path, views), caption, *page) for path, caption, *page in item.printed]
    shown = printed[:cut] if cut else printed
    missing = {_local(path, views) for path in getattr(item, "missing", ())}     # its job failed this pass

    def holding(printed: list):
        made = dataclasses.replace(item, printed=printed)
        made.missing = missing
        return made
    item = holding(shown)
    if columns <= 1:
        out = images(item, numbers, tex)
    else:
        lead = 1 + len(_title(item, numbers, tex))
        out = images(holding([]), numbers, tex)
        width = rf"\dimexpr(\linewidth-{columns - 1}\columnsep)/{columns}\relax"
        for k, entry in enumerate(shown):
            figure = images(holding([entry]), numbers, tex)[lead:]
            out += [rf"\begin{{minipage}}[t]{{{width}}}", *figure, r"\end{minipage}"]
            out.append(r"\par\vspace{6pt}" if (k + 1) % columns == 0 or k + 1 == len(shown) else r"\hfill")
    if len(shown) < len(printed):
        out.append(f"\\hdSub{{This PDF holds the first {len(shown)} of these {len(printed)}; the web page holds every one.}}")
    return out


def _tiles(data: dict) -> list[str]:
    out = []
    if data.get("tiles"):
        out += [r"\begin{hdTiles}", *(f"\\hdTile{{{tex(str(v))}}}{{{tex(label)}}}" for v, label in data["tiles"]),
                r"\end{hdTiles}"]
    if data.get("facts"):
        out += [r"\begin{hdFacts}", *(f"\\item {tex(fact)}" for fact in data["facts"]), r"\end{hdFacts}"]
    return out


def _files(item, numbers: dict, views) -> list[str]:
    """A files block: its figures when the PDF sets them, else its files named."""
    if getattr(item, "printed", None):
        return _view(item, numbers, views, 0, 1)
    out = _title(item, numbers, tex)
    out += [f"\\hdSub{{\\texttt{{{tex(str(entry[0]))}}}}}" for entry in item.files]
    return out


def _breakable(text: str) -> str:
    """Text that may break after a / or an _ (an address, a folder's name)."""
    return tex(text).replace("/", "/\\allowbreak{}").replace("\\_", "\\_\\allowbreak{}")


def _setting(name: str) -> str:
    """A setting's name in a narrow column: it may break after a : and between words (Multiparton|Interactions:|pT0Ref,
    as report_tex's did)."""
    return re.sub(r"(?<=[a-z])(?=[A-Z][a-z])", r"\\allowbreak{}", _breakable(name).replace(":", r":\allowbreak{}"))


def _graphic(file: str, page: int) -> str:
    return (r"\includegraphics[width=\linewidth,height=0.42\textheight,keepaspectratio" + (f",page={page}" if page else "")
            + f"]{{{file}}}")


def grid(item) -> list[str]:
    """A grid (round 57): its set's head when it starts one, its caption, then its figures `columns` a row, each the
    column's width at most, its label under it; the head, the caption and the first row kept on one page. Its paths
    are the document folder's, as the project's `figures/` link keeps them."""
    columns = max(1, item.columns)
    out = [r"\hdKeep{0.5\textheight}"]
    if item.head:
        out.append(f"\\hdItem{{{_breakable(item.head)}}}")
        if item.facts:
            out += [r"\begin{hdFacts}", *(f"\\item \\textbf{{{tex(what)}}}: " + r"\newline ".join(tex(line) for line in lines)
                                         for what, lines in item.facts), r"\end{hdFacts}"]
    if item.title or item.subtitle:
        out.append(f"\\hdSub{{{tex(' · '.join(x for x in (item.title, item.subtitle) if x))}}}")
    width = rf"\dimexpr(\linewidth-{columns - 1}\columnsep)/{columns}\relax"
    for k, (file, _image, label, page, _csv) in enumerate(item.figures):
        out += [rf"\begin{{minipage}}[t]{{{width}}}\centering", _graphic(file, page),
                *([rf"\par{{\hdSmall {_breakable(label)}}}"] if label else []), r"\end{minipage}"]
        out.append(r"\par\vspace{6pt}" if (k + 1) % columns == 0 or k + 1 == len(item.figures) else r"\hfill")
    return out


#: A varied table's key columns on a page; more are carried on in a further table, the points again.
KEYS_PER_TABLE = 5


def card(item) -> list[str]:
    """What a tool was given (round 57, V210; runner/report_tex.py's, moved): its tag and source, its flags; its options
    alike and its card's lines alike, highlighted (documents/cards.py); then what varied, tables of at most
    KEYS_PER_TABLE keys (the points' column in each), or each point's lines."""
    from .cards import tex_line
    verbatim = lambda lines: [r"\begin{Verbatim}[commandchars=\\\{\}]", *(tex_line(x) for x in lines), r"\end{Verbatim}"]  # noqa: E731
    where = lambda what: f" (\\texttt{{{_breakable(item.files[what])}}})" if what in item.files else ""  # noqa: E731
    out = [r"\hdKeep{110bp}", f"\\hdItem{{{tex(item.title)}}}"]
    out += [f"\\hdSub{{{_breakable(item.subtitle)}}}"] if item.subtitle else []
    out += [r"\begin{hdFacts}", *(f"\\item {tex(flag)}" for flag in item.flags), r"\end{hdFacts}"] if item.flags else []
    if item.options:
        out += [r"\hdSub{Its options, alike in every point}", *verbatim(item.options)]
    if item.baseline:
        out += [f"\\hdSub{{Its card, alike in every point{where('baseline')}}}", *verbatim(item.baseline)]
    if not (item.rows or item.lines):
        return out + [r"\hdSub{Nothing else varied from point to point}"]
    out.append(f"\\hdSub{{What varied, point by point{where('varied')}}}")
    if not item.keys:
        for label, own in item.lines:
            if own:
                out += [rf"{{\sffamily\hdSize{{8}}{{10}}\bfseries {tex(label)}\par}}\vspace{{2pt}}", *verbatim(own)]
        return out
    for start in range(0, len(item.keys), KEYS_PER_TABLE):
        keys = item.keys[start:start + KEYS_PER_TABLE]
        point = 0.22 if len(keys) > 2 else 0.32
        width = (0.98 - point) / len(keys)
        spec = (rf"@{{}}>{{\raggedright\arraybackslash}}p{{{point}\linewidth}}" +
                "".join(rf">{{\raggedright\arraybackslash\ttfamily}}p{{{width:.3f}\linewidth}}" for _ in keys))
        head = r"\textbf{Point} & " + " & ".join(r"\textbf{\texttt{" + _setting(k) + "}}"
                                                 for k in keys) + r"\\"
        out += ([r"\hdBlockGap"] if start else []) + [
            rf"\begin{{hdTable}}{{{spec}}}", r"\toprule", head, r"\midrule", r"\endfirsthead",
            rf"\multicolumn{{{len(keys) + 1}}}{{@{{}}l}}{{\hdContinued}}\\", r"\toprule", head, r"\midrule", r"\endhead",
            r"\bottomrule", r"\endfoot",
            *(_breakable(label) + " & " + " & ".join(_breakable(str(row[k])).replace(":", r":\allowbreak{}") if k in row
                                                     else r"\hdMuted{—}" for k in keys) + r"\\"
              for label, row in item.rows),
            r"\end{hdTable}"]
    return out


#: The blocks set in the prose's columns when layout.columns is 2; a table or a figure is across the page.
FLOWING = ("prose", "tiles", "record", "raw")


class Walk:
    """One walk of a filled tree: its notes' numbers, its prose's voice (a term linked where it is first used), its
    tables' files, and what it lists (layout.figures_list, tables_list)."""

    def __init__(self, document: m.Document, filled: m.Filled, scale, views: Path | None):
        self.document, self.filled, self.views = document, filled, views
        self.layout = document.layout
        self.scale = measured(scale, self.layout["density"])
        self.width = text_width(self.layout)
        self.notes = m.note_numbers(document, filled)
        self.voice = p.Prose("tex")
        self.tables: dict[str, str] = {}

    def _listed(self, kind: str, title: str) -> list[str]:
        if not self.layout[f"{kind}s_list"]:
            return []
        to = {"figure": "lof", "table": "lot"}[kind]
        return [rf"\phantomsection\addcontentsline{{{to}}}{{{kind}}}{{\protect\numberline{{}}{tex(title)}}}"]

    def block(self, block, section) -> list[str]:
        """A block's TeX; a table block's items in their own file, `tables/<block>.tex`, which it inputs."""
        data, kind = self.filled.data[block.id], block.KIND
        if kind in ("view", "table"):                                    # an item the web page's alone (round 34)
            data = [item for item in data if getattr(item, "only", "") != "html"]
        if kind == "prose":
            return [self.voice.render(block.template, data), r"\par"]
        if kind == "tiles":
            return _tiles(data)
        if kind == "view":
            columns = int(self.layout["grid"].get(section.id, 1))
            return [line for item in data for line in (*self._listed("figure", item.title),
                                                       *_view(item, self.notes, self.views, block.cut, columns))]
        if kind == "table":
            lines = []
            for item in data:
                lines += [*self._listed("table", item.title), *_item(item, self.notes, self.scale, tex, self.width)]
            name = f"tables/{slug(block.id)}.tex"
            self.tables[name] = "\n".join([f"% {block.id}: made by Heimdall", *lines, ""])
            return [f"\\input{{{name}}}"]
        if kind == "record":
            return [line for item in data for line in (f"\\hypertarget{{{item.key}}}{{}}", *text(item, self.notes, tex))]
        if kind in ("pages", "compare") or (kind == "files" and isinstance(data, list)):
            return [line for item in data for line in (*self._listed("figure", item.head or item.title), *grid(item))]
        if kind == "tools":
            return [line for item in data for line in card(item)]
        if kind == "files":
            return _files(data, self.notes, self.views)
        if kind == "raw":
            return [data]
        return []

    def section(self, section, number: str) -> str:
        lines = [f"% {section.id}: {section.title} (made by Heimdall; your notes go in the work dir's "
                 f"notes/{self.document.id}/{section.id}.tex)",
                 f"\\hdSection{{{number}}}{{{tex(section.title)}}}{{{section.id}}}"]
        if section.ask:
            lines.append(f"\\hdAsk{{{self.voice.render(section.ask, self.filled.fields.get(section.id, {}))}}}")
        if section.note:
            lines.append(f"\\hdNote{{{tex(section.note)}}}")
        flowing = False                                     # in the prose's columns (layout.columns 2)
        for block in shown_blocks(section, self.filled):
            flows = self.layout["columns"] > 1 and block.KIND in FLOWING
            if flows != flowing:
                lines.append(r"\begin{multicols}{2}" if flows else r"\end{multicols}")
                flowing = flows
            lines += self.block(block, section)
        if flowing:
            lines.append(r"\end{multicols}")
        return "\n".join(lines) + "\n"

    def front(self) -> list[str]:
        """The front blocks: the title (its own page when layout.title_page), the contents and the lists."""
        out = []
        for block in self.document.front:
            if block.only == "html" or not self.filled.has(block.id):
                continue
            data = self.filled.data[block.id]
            if block.KIND == "title":
                said = data if isinstance(data, dict) else {}
                out += [r"\thispagestyle{front}"]
                out += [r"\vspace*{0.22\textheight}"] if self.layout["title_page"] else []
                out += [f"\\hdKicker{{{tex(said['kicker'])}}}\\par\\vspace{{8pt}}"] if said.get("kicker") else []
                out += [f"\\hdTitle{{{tex(said.get('title') or self.document.title)}}}"]
                out += [r"\vspace{5pt}", f"\\hdSubtitle{{{tex(said['subtitle'])}}}"] if said.get("subtitle") else []
                out += [r"\clearpage"] if self.layout["title_page"] else []
            elif block.KIND == "contents":
                depth = block.depth or self.layout["contents_depth"]
                if depth:
                    out += [r"\vspace{14pt}", r"\hdKicker{Contents}\par\vspace{4pt}",
                            f"\\setcounter{{tocdepth}}{{{depth - 1}}}", r"\hdContents"]
                for kind, to in (("figures", "lof"), ("tables", "lot")):
                    if self.layout[f"{kind}_list"]:
                        out += [r"\vspace{10pt}", f"\\hdKicker{{{kind.title()}}}\\par\\vspace{{4pt}}",
                                f"\\makeatletter\\@starttoc{{{to}}}\\makeatother"]
                out.append(r"\vspace{10pt}")
            elif block.KIND == "raw":
                out.append(data)
        return out

    def back(self) -> str:
        """The notes, numbered as their items first name them, and the terms the prose used, each its anchor."""
        out = []
        if self.notes:
            out += [r"\begin{hdNotes}", *(f"\\item[{n}.] {tex(self.filled.notes[key])}"
                                          for key, n in sorted(self.notes.items(), key=lambda kv: kv[1])), r"\end{hdNotes}"]
        if self.voice.used:
            out += [r"\begin{hdTerms}", *(f"\\item[\\hypertarget{{{at}}}{{{word}}}] {said}"
                                          for at, word, said in self.voice.definitions()), r"\end{hdTerms}"]
        return "\n".join(out) + "\n" if out else ""


def project(document: m.Document, filled: m.Filled, scale, engine: str | None = None,
            views: Path | None = None) -> dict[str, str]:
    """`document` (shown: model.shown), filled, as its project's files {path in the project: text}: main.tex,
    heimdall.sty, sections/NN_<id>.tex, tables/<block>.tex, back.tex, latexmkrc. `engine` the layout's when None;
    `views` the folder its figures are under (the project links it as `figures/`)."""
    engine = engine or document.layout["engine"]
    walk, numbers = Walk(document, filled, scale, views), m.numbered(document)
    files: dict[str, str] = {}
    body = walk.front()
    k = 0
    for part in document.parts:
        if part.appendix and not any(q.appendix for q in document.parts[:document.parts.index(part)]):
            body.append(r"\hdAppendix")
        body.append(f"\\hdPart{{{numbers.get(m.anchor(part), '')}}}{{{tex(part.title)}}}{{{m.anchor(part)}}}")
        for section in part.sections:
            k += 1
            name = f"sections/{k:02d}_{slug(section.id)}.tex"
            files[name] = walk.section(section, numbers.get(section.id, ""))
            body += [f"\\input{{{name}}}", f"\\IfFileExists{{notes/{slug(section.id)}.tex}}{{\\input{{notes/{slug(section.id)}.tex}}}}{{}}"]
    back = walk.back()
    if back:
        files["back.tex"] = back
        body.append(r"\input{back.tex}")
    files.update(walk.tables)
    said = next((filled.data[b.id] for b in document.front if b.KIND == "title" and filled.has(b.id)), None)
    heading = tex((said.get("title") if isinstance(said, dict) else "") or document.title or document.id)
    layout = document.layout
    options = [f"{layout['paper']}paper", *(["landscape"] if layout["orientation"] == "landscape" else [])]
    files["main.tex"] = "\n".join([
        f"% {document.title or document.id}: made by Heimdall, rebuilt at every build. latexmk typesets it here (latexmkrc).",
        f"% Your notes go in the work dir's notes/{document.id}/<section>.tex: each is input after its section.",
        f"\\documentclass[{','.join(options)}]{{article}}", r"\usepackage{heimdall}", r"\begin{document}",
        *body, r"\end{document}", ""])
    files["heimdall.sty"] = style(document, scale, engine, heading, filled.meta, texts=list(files.values()))
    files["latexmkrc"] = "\n".join([f"# Made by Heimdall: `latexmk` here typesets main.tex with {engine}.",
                                    "@default_files = ('main.tex');", f"$pdf_mode = {4 if engine == 'lualatex' else 1};",
                                    "$max_repeat = 6;", ""])
    return files
