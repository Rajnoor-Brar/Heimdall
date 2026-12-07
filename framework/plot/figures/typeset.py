"""framework/plot/figures/typeset.py — document.py's document typeset in LaTeX: a report's statistics as its own
text, not pictures of other pages.

The model's LaTeX renderer (beside webpage.render, one HTML page): a set's summary and a report's statistics,
the same facts, items and notes, set in the report's fonts and colours (the macros PREAMBLE defines: `\\hdItem`,
`\\hdSub`, `\\hdFacts`, `\\hdNotes`, the colours `hdink`, `hdmuted`, `hdrule`, `hdband`, `hdaccent`).

* `PREAMBLE`, filled by `preamble(font, accent, size, title, density)`: the look every typeset document shares, the
  report's and a set's summary's; each sets its own links after it. `DENSITY`, latex.toml's [density.<level>]: the
  body, a table's text, the lines and the gaps of each level (`density_of`); `measured(scale, level)` measures a
  table's text at its level's size.

* `document(doc, numbers, scale, tex, width)`: its facts, then each section's items, then its notes, numbered as
  `numbers` says (document.note_numbers). `scale` is a document.Scale (a look's colours, its bars' reach, its text widths);
  `tex` the escaper (layout.tex: specials escaped, `$…$` kept); `width` the text's width in bp.
* A **table** is one `longtable` a column block: the fewest blocks that fit the width, as the A4 layout cut them (its
  data columns in order, its last `tail` columns on the last block), each with the row labels; its header again on
  each page, a band (a group's name) across it, a cell's fill (the shading), ink and weight as the model says, a
  summing row after a rule.
* A **ranking** is a table of bars drawn with rules: from 0, or both ways from its base (a ratio's 1), as far as
  document.reach; a bar beyond is cut, its value marked, its colour document.colour_of's (V205).
* **`definition(name, formula, text, tex)`, `paragraph(text, tex)`**: a report's How the numbers are made, a
  statistic's name, its formula as display math (LaTeX, as given), and what it sums over and means; prose, with the
  notes' plain-text symbols (y_ref, Δx, log10 x) set as math.
* **`display(formula)`**: a formula on its own line, after its prose: a text line's (the record's choices), a
  report's method paragraph's.
* **`bars(rows, title, subtitle, panels, scale, tex, width)`**: a page's statistics as a table, a row a curve, a
  column a statistic (`panels`: bars.panels(), (key, label) each), each a small bar and its value: what bars.page
  draws as an image.
"""

from __future__ import annotations

import math
import re
import tomllib
from pathlib import Path

SIZE = 8.0                      # pt: a table's text, as the preamble's \hdTable sets it
PAD = 5.0                       # bp: a cell's padding, each side (\tabcolsep)
LABEL_MOST = 170.0              # bp: a row label's column, at most (its text wraps)
HEAD_LINES = 3                  # a column header's most lines
RANK_BAR = 190.0                # bp: a ranking's bar track
BAR_HEIGHT = 5.0                # bp
ROW = 14.0                      # bp: a table's row, about (\\arraystretch 1.3 of 10.5)
WHOLE = 14                      # a table of this many rows or fewer starts on a page that holds it whole; a longer one
HEAD_ROWS = 4                   # its title, header and this many rows

#: latex.toml's [density.<level>]: compact, dense, normal (the default), roomy, spacious.
DENSITY = tomllib.loads((Path(__file__).resolve().parents[2] / "schema" / "latex.toml").read_text(encoding="utf-8"))["density"]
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


# The look of every document Heimdall typesets (a report, a set's summary): fonts, colours, sizes and spaces as
# macros (\hd…), which the body uses alone. @FONT@, @ACCENT@, @SIZE@, @LINE@, @TITLE@ and the density's @TABLE@,
# @TABLELINE@, @PARSKIP@, @DISPLAY@, @DISPLAYPLUS@ and @SHORT@ are filled by preamble().
PREAMBLE = r"""\documentclass[a4paper]{article}
%% Made by heimdall u-res report: every file it names is in this folder, so it compiles here as it is (pdflatex, twice).
%% Its look is set here, once: the fonts, sizes, colours and spaces as macros (\hd…), which the body uses alone.
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{textcomp}
\usepackage{lmodern}
\usepackage{tgheros}
@FONT@
\renewcommand{\ttdefault}{lmtt}
\usepackage[a4paper,left=18mm,right=18mm,top=22mm,bottom=20mm,headheight=14pt,headsep=8mm,footskip=11mm]{geometry}
\usepackage[table]{xcolor}
\usepackage{graphicx,array,longtable,booktabs}
\usepackage{fvextra}
\usepackage{enumitem}
\usepackage{titlesec,titletoc}
\usepackage{fancyhdr,lastpage}
\usepackage[letterspace=60]{microtype}
\usepackage[hidelinks,bookmarksdepth=2]{hyperref}
%% colours: ink, muted (taglines, captions, labels, notes), rules, a band's fill, the accent, code's numbers and words
\definecolor{hdink}{HTML}{0B0B0B}
\definecolor{hdmuted}{HTML}{52514E}
\definecolor{hdrule}{HTML}{E4E3DF}
\definecolor{hdframe}{HTML}{A3A29D}
\definecolor{hdband}{HTML}{EFEEEA}
\definecolor{hdaccent}{HTML}{@ACCENT@}
\definecolor{hdnumber}{HTML}{0B6E4F}
\definecolor{hdkeyword}{HTML}{7B3FB5}
%% sizes: \hdSize{pt}{line}; the body @SIZE@ on @LINE@
\newcommand\hdSize[2]{\fontsize{#1}{#2}\selectfont}
\makeatletter
\renewcommand\normalsize{\@setfontsize\normalsize{@SIZE@}{@LINE@}\abovedisplayskip @DISPLAY@pt plus @DISPLAYPLUS@pt\belowdisplayskip @DISPLAY@pt plus @DISPLAYPLUS@pt%
  \abovedisplayshortskip @SHORT@pt\belowdisplayshortskip @SHORT@pt}
\newcommand\hdContents{\@starttoc{toc}}
%% \hdKeep{len}: a new page unless len is left on this one (no penalty, unlike needspace's: TeX never prefers it)
\newcommand\hdKeep[1]{\par\begingroup\setlength{\dimen@}{#1}\dimen@ii\pagegoal\advance\dimen@ii-\pagetotal
  \ifdim\dimen@>\dimen@ii\ifdim\dimen@ii>\z@\vfil\fi\break\fi\endgroup}
\makeatother
\setlength{\parindent}{0pt}
\setlength{\parskip}{@PARSKIP@pt}
\setlength{\unitlength}{1bp}
\setcounter{tocdepth}{2}
\color{hdink}
%% the page: the title left and the section right over a rule; "page n of N" centred under the body
\newcommand\hdHeadFont{\sffamily\hdSize{7.5}{9}\color{hdmuted}}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\hdHeadFont @TITLE@}
\fancyhead[R]{\hdHeadFont\leftmark}
\fancyfoot[C]{\hdHeadFont page \thepage\ of \pageref*{LastPage}}
\renewcommand\headrulewidth{0.5pt}
\renewcommand\headrule{{\color{hdrule}\hrule height\headrulewidth width\headwidth\vskip-\headrulewidth}}
\fancypagestyle{front}{\fancyhf{}\renewcommand\headrulewidth{0pt}\fancyfoot[C]{\hdHeadFont page \thepage\ of \pageref*{LastPage}}}
\renewcommand\sectionmark[1]{\markboth{\thesection\quad #1}{}}
%% titles: a section starts a page, its number in the accent
\titleformat{\section}{\sffamily\hdSize{15}{18}\bfseries}{\textcolor{hdaccent}{\thesection}}{0.55em}{}
\titlespacing*{\section}{0pt}{0pt}{6pt}
\titleformat{\subsection}{\sffamily\hdSize{11}{14}\bfseries}{}{0pt}{}
\titlespacing*{\subsection}{0pt}{16pt}{4pt}
\titlecontents{section}[1.7em]{\addvspace{5pt}\sffamily\hdSize{9.5}{13}\bfseries}%
  {\contentslabel[\textcolor{hdaccent}{\thecontentslabel}]{1.7em}}{\hspace*{-1.7em}}{\hfill\contentspage}
\titlecontents{subsection}[1.7em]{\sffamily\hdSize{8.5}{11.5}\color{hdmuted}}{}{}{\titlerule*[5pt]{\hbox{.}}\contentspage}
%% tables: booktabs rules, rows 1.3 lines high, 5pt each side of a cell, set left
\setlength{\tabcolsep}{5pt}
\renewcommand{\arraystretch}{1.3}
\setlength{\aboverulesep}{0pt}
\setlength{\belowrulesep}{0pt}
\setlength{\heavyrulewidth}{0.6pt}
\setlength{\lightrulewidth}{0.4pt}
\setlength{\LTleft}{0pt}
\setlength{\LTright}{\fill}
\setlength{\LTpre}{3pt}
\setlength{\LTpost}{0pt}
\arrayrulecolor{hdframe}
\newenvironment{hdTable}[1]{\par\sffamily\hdSize{@TABLE@}{@TABLELINE@}\begin{longtable}{#1}}{\end{longtable}\par}
\newcommand\hdContinued{\textit{\color{hdmuted}(continued)}}
\newcommand\hdBlockGap{\par\vspace{8pt}}
\newcommand\hdSmall{\hdSize{7}{9}}
\newcommand\hdMuted[1]{\textcolor{hdmuted}{#1}}
%% text: a kicker (a block's name, small capitals in the accent), a tagline, a section's note, an item's title
\newcommand\hdKicker[1]{{\sffamily\hdSize{7.5}{9}\bfseries\color{hdaccent}\textls{\MakeUppercase{#1}}}}
\newcommand\hdTitle[1]{{\sffamily\hdSize{22}{26}\bfseries #1\par}}
\newcommand\hdSubtitle[1]{{\sffamily\hdSize{12.5}{16}\color{hdmuted}\raggedright#1\par}}
\newcommand\hdTagline[1]{{\sffamily\hdSize{8}{11}\color{hdmuted}\raggedright#1\par}}
\newcommand\hdNote[1]{{\hdSize{9}{13.5}\color{hdmuted}#1\par}\vspace{10pt}}
\newcommand\hdBlockTitle[2]{\par\addvspace{16pt}{\sffamily\hdSize{11}{14}\bfseries #1}\hspace{0.6em}{\sffamily\hdSize{8}{10}\color{hdmuted}#2}\par\vspace{4pt}}
\newcommand\hdLabel[2]{\par\addvspace{9pt}{\sffamily\hdSize{8}{10}\bfseries #1}\hspace{0.5em}{\hdSize{7.5}{9}\ttfamily\color{hdmuted}#2}\par\vspace{3pt}}
\newcommand\hdItem[1]{\par\addvspace{12pt}{\sffamily\hdSize{9.5}{12}\bfseries #1\par}\vspace{2pt}}
\newcommand\hdSub[1]{{\sffamily\hdSize{8}{10.5}\color{hdmuted}#1\par}\vspace{2pt}}
\newcommand\hdStatSection[1]{\par\addvspace{16pt}{\sffamily\hdSize{11}{14}\bfseries #1\par}\vspace{2pt}}
%% How the numbers are made: a statistic's name, its formula in display, what it means; a paragraph of prose
\newcommand\hdDefinition[3]{\par\addvspace{14pt}{\sffamily\hdSize{10}{13}\bfseries #1\par}\vspace{6pt}%
  {\centering\hdSize{11}{15}$\displaystyle #2$\par}\vspace{8pt}#3\par}
\newcommand\hdPara[1]{\par\addvspace{6pt}#1\par}
%% a set's sub-header: its name and source, then a line a fact (Pages, Curves, Fixed); a grid's caption; a panel's label
\newcommand\hdFact[2]{\par\hangindent=4.6em\hangafter=1\noindent\makebox[4.6em][l]{\textcolor{hdmuted}{#1}}#2\par}
\newcommand\hdSetHead[3]{\par\addvspace{18pt}{\sffamily\hdSize{11}{14}\bfseries #1}\hspace{0.7em}%
  {\hdSize{7.5}{9}\ttfamily\color{hdmuted}#2}\par\vspace{4pt}{\sffamily\hdSize{8.5}{12}#3\par}\vspace{8pt}}
\newcommand\hdCaption[1]{{\sffamily\hdSize{8.5}{11}\bfseries #1\par}\vspace{4pt}}
\newcommand\hdPanel{\sffamily\hdSize{7.5}{9}\color{hdmuted}}
\newcommand\hdGridGap{\par\vspace{8pt}}
\newenvironment{hdFacts}{\begin{itemize}[leftmargin=1.1em,itemsep=1pt,parsep=0pt,topsep=2pt,label={\textcolor{hdmuted}{\textbullet}}]%
  \sffamily\hdSize{8.5}{12}}{\end{itemize}}
\newenvironment{hdNotes}{\par\addvspace{14pt}{\color{hdrule}\rule{\linewidth}{0.5pt}}\par\vspace{4pt}\hdKicker{Notes}\par\vspace{2pt}%
  \begin{itemize}[leftmargin=1.8em,labelsep=0.4em,itemsep=3pt,parsep=0pt,topsep=2pt,align=left]\hdSize{7.5}{11}\color{hdmuted}}{\end{itemize}}
\newenvironment{hdFlags}{\begin{itemize}[leftmargin=1.1em,itemsep=2pt,parsep=0pt,topsep=3pt,label={\textcolor{hdmuted}{\textbullet}}]%
  \sffamily\hdSize{8}{11}\color{hdmuted}\itshape}{\end{itemize}}
%% code: Latin Modern Typewriter 7.5 on 9.5, a rule at its left; keys bold in the accent, = and : muted, numbers and
%% words (on, off, true, false) their own colours, comments muted italic
\newcommand\hdCode{\fontsize{7.5}{9.5}\selectfont}
\fvset{fontsize=\hdCode,breaklines,breakafter={/_:=,.-},frame=leftline,framerule=1.5pt,rulecolor=\color{hdrule},framesep=8pt,xleftmargin=2pt}
\newcommand\hdK[1]{\textcolor{hdaccent}{\bfseries #1}}
\newcommand\hdP[1]{\textcolor{hdmuted}{#1}}
\newcommand\hdN[1]{\textcolor{hdnumber}{#1}}
\newcommand\hdB[1]{\textcolor{hdkeyword}{#1}}
\newcommand\hdC{\color{hdmuted}\itshape}
\newcommand\hdBS{\char`\\}
\newcommand\hdLB{\char`\{}
\newcommand\hdRB{\char`\}}
"""

FONTS = {"sans": "\n".join([r"\renewcommand{\familydefault}{\sfdefault}", r"\usepackage[T1]{sansmath}",
                            r"\SetSymbolFont{letters}{sans}{OML}{lmm}{m}{it}", r"\SetSymbolFont{symbols}{sans}{OMS}{lmsy}{m}{n}",
                            r"\SetMathAlphabet{\mathsfsl}{sans}{T1}{qhv}{m}{it}", r"\DeclareSymbolFont{hdgreek}{OT1}{lmss}{m}{n}",
                            *(rf'\DeclareMathSymbol{{\{name}}}{{\mathord}}{{hdgreek}}{{"{k:02X}}}' for k, name in
                              enumerate("Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega".split())),
                            r"\sansmath"]),
         "serif": "\n".join([r"\usepackage{tgtermes}", r"\renewcommand{\familydefault}{\rmdefault}"])}

def preamble(font: str, accent: str, size: float | None, title: str, density: str = "normal") -> str:
    """PREAMBLE with a document's look filled in: its font ("sans" or "serif", FONTS), its accent (#rrggbb), its body's
    size in pt (None: the density's body), its running title, already TeX, and its density's table text, lines and gaps
    (the body's line `stretch` times its size). The report's and the summary's."""
    level = density_of(density)
    size = level["body"] if size is None else size
    stretch, table, display = level["stretch"], level["table"], level["display"]
    filled = {"@FONT@": FONTS[font], "@ACCENT@": accent.lstrip("#").upper(), "@SIZE@": f"{size:g}",
              "@LINE@": f"{round(size * stretch, 1):g}", "@TABLELINE@": f"{round(table * TABLE_LEAD, 1):g}",
              "@TABLE@": f"{table:g}", "@PARSKIP@": f"{level['parskip']:g}", "@DISPLAYPLUS@": f"{round(display / 3, 1):g}",
              "@DISPLAY@": f"{display:g}", "@SHORT@": f"{round(display / 2, 1):g}", "@TITLE@": title}
    out = PREAMBLE
    for key, value in filled.items():
        out = out.replace(key, value)
    return out


def _hex(value) -> str:
    """A colour as xcolor's HTML model takes it (RRGGBB): from #rrggbb, (r, g, b) of 0–1, or a name Matplotlib knows
    ("white")."""
    if isinstance(value, (tuple, list)):
        return "".join(f"{max(0, min(255, round(255 * c))):02X}" for c in value[:3])
    text = str(value)
    if len(text) == 7 and text.startswith("#"):
        return text[1:].upper()
    from matplotlib.colors import to_hex
    return to_hex(text)[1:].upper()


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
    out = _title(item, numbers, tex)
    for line in item.lines:
        number, said, _, bold, formula = (list(line) + ["", "", "", False, ()])[:5]
        if not said:
            continue
        if isinstance(bold, str) and said.startswith(bold):            # a lead: bold, the rest as it is
            said = "\\textbf{" + prose(bold, tex) + "}" + prose(said[len(bold):], tex)
        else:
            said = "\\textbf{" + prose(said, tex) + "}" if bold else prose(said, tex)
        out.append((f"\\hdMuted{{{number}.}}~" if number else "") + said + "\\par")
        if formula:
            out.append(display(formula[0]))
    return out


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
    for path, caption in item.printed:
        if path in getattr(item, "missing", ()):            # its job failed this pass: an older file is not set either
            out += ["\\par\\hdSub{(not drawn)}\\par", *([f"\\hdSub{{{tex(caption)}}}"] if caption else [])]
            continue
        shown = (f"\\includegraphics[width=\\linewidth,height={FIGURE_HEIGHT}\\textheight,keepaspectratio]"
                 f"{{{Path(path).as_posix()}}}")
        out += [f"\\par\\IfFileExists{{{Path(path).as_posix()}}}{{\\noindent{shown}}}{{\\hdSub{{(not drawn)}}}}\\par",
                *([f"\\hdSub{{{tex(caption)}}}"] if caption else [])]
    return out


def _item(item, numbers: dict, scale, tex, width: float) -> list[str]:
    if getattr(item, "printed", None):
        return images(item, numbers, tex)
    if hasattr(item, "headers"):
        return table(item, numbers, scale, tex, width)
    if hasattr(item, "values"):
        return ranking(item, numbers, scale, tex, width)
    return text(item, numbers, tex)


def document(doc, numbers: dict, scale, tex, width: float) -> list[str]:
    """A document's facts, its sections' items (each section's title over them when it has several), its notes."""
    out: list[str] = []
    if doc.facts:
        out += ["\\begin{hdFacts}", *(f"\\item {tex(fact)}" for fact in doc.facts), "\\end{hdFacts}"]
    for item in getattr(doc, "front", []):
        out += text(item, numbers, tex)
    for section in doc.sections:
        items = [i for i in section.items if getattr(i, "only", "") != "html"]     # round 34: the web page's alone
        if not items:
            continue
        if len(doc.sections) > 1 or len(items) > 1:
            out.append(f"\\hdKeep{{{30 + keep(items[0]):.0f}bp}}")
            if items[0].title.split("\n")[0] != section.title:        # a title said once, not over itself
                out.append(f"\\hdStatSection{{{tex(section.title)}}}")
        for item in items:
            out += _item(item, numbers, scale, tex, width)
    if numbers:
        out += ["\\begin{hdNotes}"]
        out += [f"\\item[{n}.] {tex(doc.notes[key])}" for key, n in sorted(numbers.items(), key=lambda kv: kv[1])]
        out.append("\\end{hdNotes}")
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

#: A set's summary's look: its font, its body's size in pt (None: its density's); its accent is its scale's (the look's).
LOOK = {"font": "sans", "size": None}
#: The text's width in bp, as PREAMBLE's geometry leaves it: A4, 18 mm each side.
TEXT_W = 595.28 - 2 * 18 * 72 / 25.4
#: The summary's sections: each starts a page, is in the contents and heads its pages, over PREAMBLE's \hdStatSection.
SECTIONS = (r"\let\hdStatSectionBase\hdStatSection",
            r"\renewcommand\hdStatSection[1]{\clearpage\phantomsection\addcontentsline{toc}{section}{#1}\markboth{#1}{}"
            r"\hdStatSectionBase{#1}}")


def summary(doc, numbers: dict, scale, tex, width: float = TEXT_W, look: dict | None = None,
            density: str = "normal") -> str:
    """A set's summary as a whole .tex file: PREAMBLE in `look` (LOOK's keys and the accent, `scale`'s by default; a
    size None is the density's body) and
    `density`, its links coloured in the accent; a title, the contents (a line a section, each a link), then the
    document as `document` sets it, its tables measured at the density's size, each section on a page of its own."""
    look = {**LOOK, "accent": scale.ACCENT, **(look or {})}
    scale = measured(scale, density)
    heading = tex(doc.heading) if doc.heading else "Statistics"
    lines = [preamble(look["font"], look["accent"], look["size"], heading, density),
             r"\hypersetup{colorlinks,linkcolor=hdaccent,urlcolor=hdaccent,pdftitle={Statistics" +
             (": " + heading if doc.heading else "") + "}}", *SECTIONS, r"\begin{document}", r"\thispagestyle{front}",
             r"\hdKicker{Heimdall statistics}\par\vspace{8pt}", r"\hdTitle{Statistics}"]
    if doc.heading:
        lines += [r"\vspace{5pt}", rf"\hdSubtitle{{{heading}}}"]
    if sum(1 for section in doc.sections if section.items) > 1:
        lines += [r"\vspace{14pt}", r"\hdKicker{Contents}\par\vspace{4pt}", r"\hdContents", r"\vspace{10pt}"]
    lines += [*document(doc, numbers, scale, tex, width), r"\end{document}", ""]
    return "\n".join([lines[0], *unicode(lines[1:]), *lines[1:]])

#: The smallest a narrow column's header is set, pt.
HEAD_LEAST = 5.5


def _narrow(names: list[str], inner: float, scale, tex) -> list[str]:
    """Bold headers for columns `inner` bp wide: breakable after a hyphen and in a first word, all at one size, small enough
    that the widest word of any fits (TeX hyphenates neither a word before a hyphen nor every word), down to HEAD_LEAST."""
    widest = 1.1 * max((_width(w, scale) for n in names for w in re.split(r"(?<=-)|\s+", n) if w), default=0.0)  # bold
    size = max(HEAD_LEAST, SIZE * inner / widest) if widest > inner else 0.0
    small = f"\\hdSize{{{size:.1f}}}{{{size + 1.5:.1f}}}" if size else ""
    return ["\\textbf{" + small + "\\hspace{0pt}" + tex(n).replace("-", "-\\hspace{0pt}") + "}" for n in names]


def bars(rows: list[dict], title: str, subtitle: str, panels, scale, tex, width: float) -> list[str]:
    """A page's statistics as a table: a row a curve (the reference's marked), a column a statistic, each a bar
    from 0 (both ways when one is below it) as far as document.reach, and its value; a value missing is a dash."""
    def number(value):
        try:
            value = float(value)
        except (TypeError, ValueError):
            return None
        return value if math.isfinite(value) or math.isinf(value) else None

    label_w = min(LABEL_MOST - 30, max([_width(str(r.get("curve", "")), scale) for r in rows] + [60.0])) + 2 * PAD
    column = (width - label_w) / len(panels)
    value_w = 38.0
    track = max(14.0, column - value_w - 2 * PAD)
    spec = f"@{{}}>{{\\raggedright\\arraybackslash}}p{{{label_w - 2 * PAD:.1f}bp}}" + \
        "".join(f">{{\\raggedright\\arraybackslash}}p{{{column - 2 * PAD:.1f}bp}}" for _ in panels)
    head = "\\textbf{curve} & " + " & ".join(_narrow([name for _, name in panels], column - 2 * PAD, scale, tex)) + "\\\\"
    out = [f"\\hdKeep{{{36 + 3 * ROW + len(rows) * ROW * 1.2:.0f}bp}}", f"\\hdItem{{{tex(title)}}}"] + \
        ([f"\\hdSub{{{tex(subtitle)}}}"] if subtitle else [])
    out += [f"\\begin{{hdTable}}{{{spec}}}", "\\toprule", head, "\\midrule", "\\endfirsthead",
            f"\\multicolumn{{{len(panels) + 1}}}{{@{{}}l}}{{\\hdContinued}}\\\\", "\\toprule", head, "\\midrule", "\\endhead",
            "\\bottomrule", "\\endfoot"]
    scales = {}
    for key, _ in panels:
        found = [v for v in (number(r.get(key)) for r in rows if not _true(r.get("is_reference"))) if v is not None and math.isfinite(v)]
        scales[key] = (scale.reach(found) or 1.0, scale.absurd_from(found), any(v < 0 for v in found))
    for row in rows:
        label = tex(str(row.get("curve", "")))
        if _true(row.get("is_reference")):
            out.append(f"\\textit{{{label}}} & " + " & ".join("\\hdMuted{reference}" if k == 0 else "" for k in range(len(panels))) + "\\\\")
            continue
        cells = []
        for key, _ in panels:
            value = number(row.get(key))
            if value is None:
                cells.append("\\hdMuted{–}")
                continue
            span, absurd, both = scales[key]
            if math.isinf(value):
                cells.append("\\hdMuted{" + ("∞" if value > 0 else "−∞") + "}")
                continue
            drawn = min(span, max(-span if both else 0.0, value))
            said = _shown(value) if drawn == value else (scale.CUT[0] + _shown(value) if drawn >= 0 else _shown(value) + scale.CUT[1])
            colour = scale.colour_of(value, span, absurd)
            cells.append(f"{_bar(value, span, track, both, colour)}\\hspace{{3bp}}{{\\hdSmall {tex(said)}}}")
        out.append(label + " & " + " & ".join(cells) + "\\\\")
    out.append("\\end{hdTable}")
    return out


def _true(value) -> bool:
    return value is True or str(value).strip().lower() == "true"
