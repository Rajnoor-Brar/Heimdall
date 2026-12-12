"""framework/documents/cards.py — a tool's card as a document shows it (round 57 P1.1, V210; moved from
runner/report_tex.py and report_html.py): a line read for highlighting, `key = value` (Pythia, a context's options) or
`key: value` (YAML, at any depth, a list's `- ` before it), Herwig's commands, a number, a word, a comment after the
value; its key bold in the accent, `=` or `:` muted, a number or a word coloured, a comment muted italic, anything else
as it is. `tex_line` for heimdall.sty's Verbatim (its \\hdK, \\hdP, \\hdN, \\hdB, \\hdC), `html_line` as spans.
"""

from __future__ import annotations

import html
import re

#: What starts a comment line in a card.
COMMENTS = ("#", "!", "//", "%")
_KEYED = re.compile(r"(\s*(?:-\s+)?)([A-Za-z_][\w:.\-/\[\]]*)(\s*)(=|:(?=\s|$))(\s*)(.*)")
_COMMAND = re.compile(r"(\s*)(set|insert|create|cd|read|saverun|newdef|erase|do|get|mkdir|library)(\s.*|$)")
_NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
WORDS = ("on", "off", "true", "false", "yes", "no")
#: Text for Verbatim[commandchars=\\\{\}]: its \, { and } as heimdall.sty's \hdBS, \hdLB and \hdRB.
VERBATIM = {"\\": r"\hdBS{}", "{": r"\hdLB{}", "}": r"\hdRB{}"}


def comment_at(line: str) -> int:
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


def _parts(line: str) -> list[tuple[str, str]]:
    """A line as (its role, its text) pieces: "" as it is, K a key, P its mark, N a number, B a word, C a comment."""
    at = comment_at(line)
    body, comment = (line[:at], line[at:]) if at >= 0 else (line, "")
    tail = [("C", comment)] if comment else []

    def word(text: str) -> list[tuple[str, str]]:
        bare = text.strip()
        role = "N" if _NUMBER.fullmatch(bare) else "B" if bare.lower() in WORDS else ""
        if not role:
            return [("", text)]
        lead, _, rest = text.partition(bare)
        return [("", lead), (role, bare), ("", rest)]
    keyed = _KEYED.fullmatch(body)
    if keyed:
        lead, key, space, mark, after, value = keyed.groups()
        trailing = value[len(value.rstrip()):]
        return [("", lead), ("K", key), ("", space), ("P", mark), ("", after),
                *(word(value.rstrip()) if value.strip() else []), ("", trailing), *tail]
    command = _COMMAND.fullmatch(body)
    if command:
        lead, name, rest = command.groups()
        parts = rest.rsplit(" ", 1)
        said = [("", parts[0] + " "), *word(parts[1])] if len(parts) == 2 and parts[1].strip() else [("", rest)]
        return [("", lead), ("B", name), *said, *tail]
    return [("", body), *tail]


def _escaped(text: str) -> str:
    return "".join(VERBATIM.get(c, c) for c in text)


def tex_line(line: str) -> str:
    """A card's line for heimdall.sty's Verbatim[commandchars=\\\\\\{\\}], highlighted."""
    out = []
    for role, text in _parts(line):
        if not text:
            continue
        out.append(_escaped(text) if not role else "{\\hdC " + _escaped(text) + "}" if role == "C"
                   else f"\\hd{role}{{{_escaped(text)}}}")
    return "".join(out)


def html_line(line: str) -> str:
    """A card's line for the web page, highlighted as spans the shell's CSS colours (`code .k`, …)."""
    return "".join(html.escape(text) if not role else f'<span class="{role.lower()}">{html.escape(text)}</span>'
                   for role, text in _parts(line) if text)
