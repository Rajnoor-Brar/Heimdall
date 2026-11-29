"""The terminal's colours (rank 5): SGR codes painted on text (`paint`, `render`) and a number's cell."""

from __future__ import annotations

import json
import math
from pathlib import Path


#: SGR codes of the listing's colour (never left to a library: `[N]` is no markup, and a test reads them).
SGR = {"bold": "1", "dim": "2", "red": "31", "green": "32", "yellow": "33", "blue": "34", "magenta": "35", "cyan": "36",
       "grey": "90", "bright-yellow": "93", "bright-blue": "94", "bright-cyan": "96"}


def paint(text: str, style: str, on: bool) -> str:
    return f"\x1b[{SGR[style]}m{text}\x1b[0m" if on and text else text


# ── one renderer for the listings ───────────────────────────────────────────────────────────────────

def render(rows: list[dict], columns: list[tuple[str, str]], *, as_json: bool, plain: bool = True,
           indent: str = "") -> str:
    """A listing's rows as a table (each column's title over its cells, aligned, the last left ragged; `plain`: no
    bold title row; the caller asks house_status.wants_colour), or with `as_json` as JSON: a list of one object per row, keyed by the columns' keys, a non-finite
    number as null. The JSON of `status`, `runs`, `ls`, `library list`, `tools` and `stack status` (`--json`)."""
    keys = [key for key, _ in columns]
    if as_json:
        return json.dumps([{key: _finite(row.get(key)) for key in keys} for row in rows], indent=2, allow_nan=False, ensure_ascii=False)
    table = [[title for _, title in columns]] + [[_cell(row.get(key)) for key in keys] for row in rows]
    widths = [max(len(line[i]) for line in table) for i in range(len(keys))]
    lines = [indent + " ".join(cell if i == len(keys) - 1 else f"{cell:{widths[i]}}" for i, cell in enumerate(line)).rstrip()
             for line in table]
    lines[0] = paint(lines[0], "bold", not plain)
    return "\n".join(lines)


def _finite(value):
    """A value as JSON holds it: a non-finite number as None, inside lists and tables too."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {k: _finite(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_finite(v) for v in value]
    if isinstance(value, Path):
        return str(value)
    return value


def _cell(value) -> str:
    """A value as a table's cell: none as -, a list joined by commas, a table as `key (value)`, joined so."""
    if value is None or value == "":
        return "-"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, dict):
        return ", ".join(f"{k} ({v})" for k, v in value.items()) or "-"
    if isinstance(value, (list, tuple)):
        return ", ".join(map(str, value)) or "-"
    return str(value)
