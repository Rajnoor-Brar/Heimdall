"""The files plot reads, by their ending (round 51, doc:live-formats): one table, asked by every reader.

A `yoda` file is read by YODA as it is (`.yoda`, `.yoda.gz`, `.yoda.h5`); a `foreign` one is converted to a `.yoda`
file first (`.root`, a member's or overlay's curve). The ending alone decides a file's kind, never its content.
"""

from __future__ import annotations

from pathlib import Path

#: Each ending a reader accepts, and its kind: `yoda` (YODA reads it as it is) or `foreign` (converted first).
ENDINGS = {".yoda": "yoda", ".yoda.gz": "yoda", ".yoda.h5": "yoda", ".root": "foreign"}

#: The endings YODA reads as they are: a chain's products plot draws.
YODA_ENDINGS = tuple(e for e, k in ENDINGS.items() if k == "yoda")


def ending(path) -> str | None:
    """The table's ending `path` has (the longest, should two match), else None; a bare ending is no file."""
    name = Path(str(path)).name
    found = [e for e in ENDINGS if name.endswith(e) and len(name) > len(e)]
    return max(found, key=len) if found else None


def kind(path) -> str | None:
    """`yoda`, `foreign`, or None for a file plot does not read."""
    end = ending(path)
    return ENDINGS[end] if end else None


def readable(path) -> bool:
    """Whether plot reads this file: a YODA file, or one it converts."""
    return kind(path) is not None


def is_yoda(path) -> bool:
    """Whether YODA reads this file as it is."""
    return kind(path) == "yoda"


def said() -> str:
    """The endings, as a refusal names them: `.yoda, .yoda.gz, .yoda.h5 or .root`."""
    names = list(ENDINGS)
    return ", ".join(names[:-1]) + f" or {names[-1]}"


def glob() -> str:
    """The endings as a bash extglob of file names, for completion: `@(*.yoda|*.yoda.gz|…)`."""
    return "@(" + "|".join(f"*{e}" for e in ENDINGS) + ")"
