"""recipes/engine/machine_toml.py — one job: a machine.toml's text with one key set, everything else as it was (its
comments, its order, its other tables). The installer saves its answers through it, bifrost its base packages.

Standard library only, as build_stack.py.
"""

from __future__ import annotations

import json
import re


def value_text(value) -> str:
    """A value as TOML writes it: a string quoted, a list of them bracketed, a number or a boolean bare."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return f"[{', '.join(value_text(v) for v in value)}]"
    return json.dumps(value)


def blanked(line: str) -> str:
    """`line` with each string's characters blanked, at the same places: its brackets and # are the code's."""
    return re.sub(r'"(?:[^"\\]|\\.)*"', lambda m: '"' + "_" * (len(m.group()) - 2) + '"', line)


def set_value(text: str, table: str, key: str, value) -> str:
    """`text` with `[<table>] key = value`: the key's lines replaced where they are (a list to its closing bracket,
    the comment after it kept), else one line put after the table's last, else the table added at the end."""
    line = f"{key} = {value_text(value)}"
    lines = text.splitlines()
    header = next((i for i, l in enumerate(lines) if re.match(rf"\s*\[{re.escape(table)}\]\s*(#.*)?$", l)), None)
    if header is None:
        return text.rstrip("\n") + ("\n\n" if text.strip() else "") + f"[{table}]\n{line}\n"
    end = next((i for i in range(header + 1, len(lines)) if re.match(r"\s*\[", lines[i])), len(lines))
    at = next((i for i in range(header + 1, end) if re.match(rf"\s*{re.escape(key)}\s*=", lines[i])), None)
    if at is None:                                                 # after the table's last line, its blank
        last = end                                                 # lines and the next table's comments left below
        while last > header + 1 and (not lines[last - 1].strip() or lines[last - 1].lstrip().startswith("#")):
            last -= 1
        lines.insert(last, line)
        return "\n".join(lines) + "\n"
    stop, depth = at, 0
    for stop in range(at, end):                                    # a list may span lines: to its closing bracket
        code = blanked(lines[stop]).split("#")[0]
        depth += code.count("[") - code.count("]")
        if depth <= 0:
            break
    bare = blanked(lines[stop])                                    # a comment is a # outside the strings
    comment = lines[stop][bare.index("#"):] if "#" in bare else ""
    lines[at:stop + 1] = [line + (f"   {comment}" if comment else "")]
    return "\n".join(lines) + "\n"
