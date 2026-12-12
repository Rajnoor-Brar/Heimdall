"""framework/plot/figures/typeset.py — document.py's document typeset in LaTeX: a report's statistics as its own
text, not pictures of other pages.

The model's LaTeX renderer (beside webpage.render, one HTML page): a set's summary and a report's statistics,
the same facts, items and notes, set in the report's fonts and colours (the macros PREAMBLE defines: `\\hdItem`,
`\\hdSub`, `\\hdFacts`, `\\hdNotes`, the colours `hdink`, `hdmuted`, `hdrule`, `hdband`, `hdaccent`).

* `PREAMBLE`, filled by `preamble(font, accent, size, title, density)`: the look every typeset document shares, the
  report's and a set's summary's; each sets its own links after it. `DENSITY`, documents.toml's [density.<level>]: the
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
"""

from __future__ import annotations

# The items, the density and the escaper's characters, moved to documents/tex.py (round 43 P4.1); read from there
# until the report moves (round 57).
from documents.tex import (BAR_HEIGHT, DENSITY, FIGURE_HEIGHT, FONTS, HEAD_LINES, HEAD_ROWS, LABEL_MOST,  # noqa: F401
                           MATH, PAD, PROSE_MATH, RANK_BAR, ROW, SAFE, SIZE, TABLE_LEAD, WHOLE, _bar, _blocks, _cell,
                           _hex, _inches, _item, _marks, _shown, _title, _width, definition, density_of, display,
                           images, keep, measured, paragraph, prose, ranking, table, text, unicode)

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

def preamble(font: str, accent: str, size: float | None, title: str, density: str = "normal") -> str:
    """PREAMBLE with a document's look filled in: its font ("sans" or "serif", FONTS), its accent (#rrggbb), its body's
    size in pt (None: the density's body), its running title, already TeX, and its density's table text, lines and gaps
    (the body's line `stretch` times its size). The report's and the summary's."""
    level = density_of(density)
    size = level["body"] if size is None else size
    stretch, table_size, gap = level["stretch"], level["table"], level["display"]
    filled = {"@FONT@": FONTS[font], "@ACCENT@": accent.lstrip("#").upper(), "@SIZE@": f"{size:g}",
              "@LINE@": f"{round(size * stretch, 1):g}", "@TABLELINE@": f"{round(table_size * TABLE_LEAD, 1):g}",
              "@TABLE@": f"{table_size:g}", "@PARSKIP@": f"{level['parskip']:g}", "@DISPLAYPLUS@": f"{round(gap / 3, 1):g}",
              "@DISPLAY@": f"{gap:g}", "@SHORT@": f"{round(gap / 2, 1):g}", "@TITLE@": title}
    out = PREAMBLE
    for key, value in filled.items():
        out = out.replace(key, value)
    return out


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
