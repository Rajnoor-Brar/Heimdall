"""A placed report written as LaTeX (rank 4): the preamble, the front pages, the given settings highlighted, and each
section's grids and tables.
"""

from __future__ import annotations

import re
from pathlib import Path

from .report_place import (
    BUILT, Configs, GAP, KEYS_PER_TABLE, Placed, Prose, TEXT_W, Typeset, _breakable, _layout, _rows)
from .report_plan import METHOD_TITLE, Plan, Section, SetHead, _fell_lines, _typeset
from .report_sources import COMMENTS, _value


#: report.tex's preamble: its look, every size, colour and space set here once, as macros the body uses.
#: @…@ are the look's (Look): the fonts, the body's size and line, the accent, the title in the running header.
#: The fonts (Look.font): TeX Gyre Heros throughout, math in it too (sansmath; Greek capitals from Latin Modern
#: Sans, lowercase from Latin Modern's math); or TeX Gyre Termes for the body, the titles, tables and labels sans.
def _preamble(plan: Plan) -> str:
    """report.tex's preamble with the plan's look filled in (typeset.preamble)."""
    look = plan.look
    title = plan.title if len(plan.title) <= 80 else plan.title[:78].rstrip() + "…"
    return _typeset().preamble(look.font, look.accent, look.size, _layout().tex(title), look.density)


def _front(plan: Plan) -> list[str]:
    """The front page: a kicker, the title, the subtitle, the tagline (by what, when, which Heimdall); the sources
    (a table, each with when its document was written), flags, what was drawn for the report; the contents."""
    tex = _layout().tex
    lines = [r"\thispagestyle{front}", r"\hdKicker{Heimdall report}\par\vspace{8pt}", rf"\hdTitle{{{tex(plan.title)}}}"]
    if plan.subtitle:
        lines += [r"\vspace{5pt}", rf"\hdSubtitle{{{_breakable(plan.subtitle)}}}"]
    lines += [r"\vspace{8pt}", r"\hdTagline{Made by \texttt{heimdall report " + _breakable(plan.name) + "} " + BUILT + ".}",
              rf"\hdBlockTitle{{Sources}}{{{len(plan.sources)} result folder{'s' if len(plan.sources) != 1 else ''}}}",
              r"\begin{hdTable}{@{}r>{\raggedright\arraybackslash}p{64mm}>{\raggedright\arraybackslash}p{30mm}"
              r"rr>{\raggedright\arraybackslash}p{34mm}@{}}",
              r"\toprule", r" & \textbf{Source} & \textbf{Configuration} & \textbf{Points} & \textbf{Events} & \textbf{Compared against}\\",
              r"\midrule", r"\endhead", r"\bottomrule", r"\endfoot"]
    flags = []
    for number, source in enumerate(plan.sources, 1):
        f = source.facts()
        drawn = " · ".join(part for part in (f["written"][:16].replace("T", " "), f"Heimdall {f['heimdall']}" if f["heimdall"] else "") if part)
        lines.append(f"\\hdMuted{{{number}}} & \\texttt{{{_breakable(f['address'])}}}"
                     + (f"\\newline{{\\hdSmall\\color{{hdmuted}} {tex(drawn)}}}" if drawn else "")
                     + f" & {_breakable(f['configuration'] or source.doc.name)}"
                     + (f"\\newline{{\\hdSmall\\color{{hdmuted}} mark {tex(f['mark'])}}}" if f["mark"] else "")
                     + f" & {f['complete']}/{f['points']}"
                     + f" & {tex(f['events'] or '?')} & {tex(f['against'])}\\\\")
        if f["incomplete"]:
            shown = ", ".join(f["incomplete"][:6]) + (" …" if len(f["incomplete"]) > 6 else "")
            flags.append(f"\\texttt{{{_breakable(f['address'])}}}: {len(f['incomplete'])} of {f['points']} point(s) not "
                         f"complete ({_breakable(shown)}); its pages show the complete ones.")
        copied = any(fig.source is not None and fig.source.folder == source.folder and fig.file is not None
                     and fig.file.is_relative_to(source.folder) for s in plan.sections for g in s.grids for fig in g.figures)
        if f["stale"] and copied:
            flags.append(f"\\texttt{{{_breakable(f['address'])}}}: its points are newer than its pages; "
                         f"\\texttt{{heimdall plot {_breakable(f['address'])}}} redraws them.")
    lines.append(r"\end{hdTable}")
    if flags:
        lines += [r"\begin{hdFlags}", *(r"\item " + flag for flag in flags), r"\end{hdFlags}"]
    if plan.drawings:
        lines += [r"\hdBlockTitle{Drawn for this report}{into its cache, never into results/}", r"\begin{hdFacts}",
                  *(r"\item \texttt{" + _breakable(d.source.address) + "}" + _breakable(d.describe()[len(d.source.address):])
                    for d in plan.drawings),
                  *(r"\item " + _breakable(line) for line in _fell_lines(plan)), r"\end{hdFacts}"]
    if plan.look.contents:
        lines += [r"\vspace{20pt}", r"\hdKicker{Contents}\par\vspace{4pt}", r"\hdContents"]
    return lines + [r"\clearpage"]


def _literal(text: str) -> str:
    """Text for LaTeX as it is written ($ too), breakable after /, _ and : (a card's key or value: `LHAPDF6:NNPDF23`)."""
    return _breakable(text.replace("$", "\0")).replace(":", ":\\allowbreak{}")


def _setting(text: str) -> str:
    """A setting's name as a column's header: `_literal`, breakable too inside a word, before a capital after a small letter
    (`Multiparton\\allowbreak{}Interactions:\\allowbreak{}pT0Ref`), as a narrow column needs."""
    return re.sub(r"(?<=[a-z]{2})(?=[A-Z])", r"\\allowbreak{}", _literal(text))


#: A card's line read for highlighting: `key = value` (Pythia, a context's options) or `key: value`
#: (YAML, at any depth, a list's `- ` before it), Herwig's commands, a number, a word, a comment after the value.
_KEYED = re.compile(r"(\s*(?:-\s+)?)([A-Za-z_][\w:.\-/\[\]]*)(\s*)(=|:(?=\s|$))(\s*)(.*)")


_COMMAND = re.compile(r"(\s*)(set|insert|create|cd|read|saverun|newdef|erase|do|get|mkdir|library)(\s.*|$)")


_NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


WORDS = ("on", "off", "true", "false", "yes", "no")


VERBATIM = {"\\": r"\hdBS{}", "{": r"\hdLB{}", "}": r"\hdRB{}"}


def _escaped(text: str) -> str:
    """Text for Verbatim[commandchars=\\\\\\{\\}]: its \\, { and } as the preamble's \\hdBS, \\hdLB and \\hdRB."""
    return "".join(VERBATIM.get(c, c) for c in text)


def _comment_at(line: str) -> int:
    """Where a line's comment starts: its first character that is not a space, on a comment line; else a ! or #
    after a space, outside quotes (Pythia's, YAML's); -1 when it has none."""
    stripped = line.lstrip()
    if stripped.startswith(COMMENTS):
        return len(line) - len(stripped)
    quote = ""
    for at, char in enumerate(line):
        if quote:
            quote = "" if char == quote else quote
        elif char in "\"'":
            quote = char
        elif char in "!#" and at and line[at - 1].isspace():
            return at
    return -1


def _word(text: str) -> str:
    """A value as it is highlighted: a number, a word (on, off, true, …), else as it is."""
    bare = text.strip()
    if _NUMBER.fullmatch(bare):
        return text.replace(bare, rf"\hdN{{{bare}}}", 1)
    if bare.lower() in WORDS:
        return text.replace(bare, rf"\hdB{{{bare}}}", 1)
    return _escaped(text)


def highlight(line: str) -> str:
    """A card's line for Verbatim[commandchars=\\\\\\{\\}]: its key bold in the accent, `=` or `:` muted,
    a number or a word coloured, a comment muted italic; anything else as it is."""
    at = _comment_at(line)
    body, comment = (line[:at], line[at:]) if at >= 0 else (line, "")
    tail = "{\\hdC " + _escaped(comment) + "}" if comment else ""
    keyed = _KEYED.fullmatch(body)
    if keyed:
        lead, key, space, mark, after, value = keyed.groups()
        trailing = value[len(value.rstrip()):]
        return (_escaped(lead) + rf"\hdK{{{_escaped(key)}}}" + space + rf"\hdP{{{mark}}}" + after
                + (_word(value.rstrip()) if value.strip() else "") + trailing + tail)
    command = _COMMAND.fullmatch(body)
    if command:
        lead, word, rest = command.groups()
        parts = rest.rsplit(" ", 1)
        rest = _escaped(parts[0]) + " " + _word(parts[1]) if len(parts) == 2 and parts[1].strip() else _escaped(rest)
        return lead + rf"\hdB{{{word}}}" + rest + tail
    return _escaped(body) + tail


def _verbatim(lines: list[str]) -> list[str]:
    """Lines of a card, or of options, highlighted in a Verbatim."""
    return [r"\begin{Verbatim}[commandchars=\\\{\}]", *(highlight(line) for line in lines), r"\end{Verbatim}"]


def _given_tex(shown: Configs, out: Path) -> list[str]:
    """A tool's configuration in report.tex: its tag and source, its points and notes; its options alike and its
    card's baseline, highlighted (fvextra: long lines broken at spaces and after / _ : = , . -); then what varied:
    tables of at most KEYS_PER_TABLE keys, the points' column in each, or each point's lines."""
    tex, item = _layout().tex, shown.given
    lines = [r"\hdKeep{110bp}\phantomsection\addcontentsline{toc}{subsection}{" + tex(item.caption) + "}",
             rf"\hdBlockTitle{{{tex(item.tag)}}}{{\texttt{{{_breakable(item.source.address)}}} · {item.points()} complete point(s)}}"]
    if item.notes:
        lines += [r"\begin{hdFlags}", *(r"\item " + tex(note) for note in item.notes), r"\end{hdFlags}"]
    if item.options:
        lines += [r"\hdLabel{Options, alike in every point}{}", *_verbatim([f"{k} = {_value(v)}" for k, v in item.options.items()])]
    if shown.baseline is not None:
        rel = shown.baseline.relative_to(out).as_posix()
        lines += [r"\hdLabel{Its card, alike in every point}{" + _breakable(rel) + "}", *_verbatim(item.baseline)]
    if not any(own for _, _, own in item.varied):
        return lines + [r"\hdLabel{Nothing else varied from point to point}{}"]
    rel = shown.varied.relative_to(out).as_posix()
    lines.append(r"\hdLabel{What varied, point by point}{" + _breakable(rel) + "}")
    table = item.table()
    if table is None:
        for _, label, own in item.varied:
            if own:
                lines += [rf"{{\sffamily\hdSize{{8}}{{10}}\bfseries {tex(label)}\par}}\vspace{{2pt}}", *_verbatim(own)]
        return lines
    keys, rows = table
    for start in range(0, len(keys), KEYS_PER_TABLE):
        shown_keys = keys[start:start + KEYS_PER_TABLE]
        n = len(shown_keys)
        point = 110.0 if n > 2 else 160.0
        width = (TEXT_W - 10.0 * n - point - 5.0) / n
        spec = rf"@{{}}>{{\raggedright\arraybackslash}}p{{{point:.0f}bp}}" + \
            "".join(rf">{{\raggedright\arraybackslash\ttfamily}}p{{{width:.0f}bp}}" for _ in shown_keys)
        head = r"\textbf{Point} & " + " & ".join(r"\textbf{\texttt{" + _setting(k) + "}}" for k in shown_keys) + r"\\"
        lines += ([r"\hdBlockGap"] if start else []) + [
            rf"\begin{{hdTable}}{{{spec}}}", r"\toprule", head, r"\midrule", r"\endfirsthead",
            rf"\multicolumn{{{n + 1}}}{{@{{}}l}}{{\hdContinued}}\\", r"\toprule", head, r"\midrule", r"\endhead",
            r"\bottomrule", r"\endfoot",
            *(_breakable(label) + " & " + " & ".join(_literal(row[k]) if k in row else r"\hdMuted{—}" for k in shown_keys) + r"\\"
              for (_, label, _), row in zip(item.varied, rows)),
            r"\end{hdTable}"]
    return lines


def _head_tex(head: SetHead) -> list[str]:
    """A set's sub-header: its name and source, then its facts, a line each."""
    tex = _layout().tex
    facts = "".join(rf"\hdFact{{{what}}}{{" + r"\newline ".join(tex(line) for line in lines) + "}" for what, lines in head.facts)
    return [rf"\hdSetHead{{{tex(head.set)}}}{{{_breakable(head.address)}}}{{{facts}}}"]


def _grid_tex(grid: Placed, out: Path) -> list[str]:
    """A grid: its set's sub-header when it starts one, its caption, then its rows, a picture each (the sub-header,
    the caption and the first row kept on one page)."""
    layout = _layout()
    cw, ch, rows = _rows(grid)
    row_h = ch + grid.label
    lines = []
    head = 0.0
    if grid.head is not None:
        head = 50.0 + 13.0 * sum(len(lines_) for _, lines_ in grid.head.facts)
    lines.append(rf"\hdKeep{{{head + (15.0 if grid.caption else 0.0) + row_h + 4:.0f}bp}}")
    if grid.toc:
        lines.append(rf"\phantomsection\addcontentsline{{toc}}{{subsection}}{{{layout.tex(grid.toc)}}}")
    if grid.head is not None:
        lines += _head_tex(grid.head)
    if grid.caption:
        lines.append(rf"\hdCaption{{{layout.tex(grid.caption)}}}")
    for k, (start, end) in enumerate(rows):
        names = [f.relative_to(out).as_posix() for f in grid.files[start:end]]
        lines += ([rf"\par\vspace{{{GAP:g}bp}}"] if k else []) + [
            rf"\noindent\begin{{picture}}({TEXT_W:.2f},{row_h:.2f})",
            *layout.picture(names, grid.labels[start:end], (TEXT_W, row_h), grid.columns, 1, cw, ch, grid.label,
                            "", 0.0, GAP, grid.options[start:end], style=r"\hdPanel"),
            r"\end{picture}"]
    return lines + [r"\hdGridGap"]


def _typeset_tex(item: Typeset, out: Path) -> list[str]:
    """Statistics typeset: its title (in the contents) and where its numbers are, then its LaTeX."""
    tex = _layout().tex
    rel = [p.relative_to(out).as_posix() for p in item.data]
    where = rel[0] if len(rel) == 1 else f"{rel[0].rsplit('/', 1)[0]}/, a CSV a page" if rel else ""
    return [r"\hdKeep{120bp}\phantomsection\addcontentsline{toc}{subsection}{" + tex(item.toc or item.title) + "}",
            rf"\hdBlockTitle{{{_breakable(item.title)}}}{{{tex(item.tagline)}}}",
            *([r"\hdTagline{its numbers: \texttt{" + _breakable(where) + "}"
                + (r" · each metric's formula and meaning: \hyperref[hd:method]{" + METHOD_TITLE
                   + r", page~\pageref*{hd:method}}" if item.refer else "") + r"}\vspace{2pt}"] if where else []),
            *item.lines, r"\hdGridGap"]


def _method_at(plan: Plan, placed: list) -> int:
    """Where How the numbers are made goes among the sections: right after what was run (the tools sections), which
    come first, or last with it."""
    return sum(1 for section, _ in placed if section.context) if plan.context == "first" else len(placed)


def _tex(plan: Plan, placed: list[tuple[Section, list]], method: Prose | None, out: Path) -> str:
    """report.tex, with BUILT for when and by what it was made: its preamble (the look), its front page, then
    each section on a new page, its note, its grids a row of panels at a time, each file named relative to the
    folder; How the numbers are made, unnumbered, after what was run."""
    tex = _layout().tex
    lines = [r"\hypersetup{pdftitle={" + tex(plan.title) + "}}", r"\begin{document}", *_front(plan)]
    at = _method_at(plan, placed) if method else -1
    for number, (section, grids) in enumerate([*placed, (None, [])]):
        if number == at:
            lines += [r"\clearpage", rf"\section*{{{METHOD_TITLE}}}\markboth{{{METHOD_TITLE}}}{{}}",
                      rf"\phantomsection\label{{hd:method}}\addcontentsline{{toc}}{{section}}{{{METHOD_TITLE}}}", *method.lines]
        if section is None:
            break
        lines += [r"\clearpage", f"\\section{{{tex(section.title)}}}"]
        if section.note:
            lines.append(rf"\hdNote{{{tex(section.note)}}}")
        for grid in grids:
            lines += _given_tex(grid, out) if isinstance(grid, Configs) else _typeset_tex(grid, out) \
                if isinstance(grid, Typeset) else _grid_tex(grid, out)
    body = "\n".join([*lines, r"\end{document}", ""])
    return "\n".join([_preamble(plan), *_typeset().unicode([body, plan.title]), body])
