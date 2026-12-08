"""The files plot reads, by their ending (round 51, doc:live-formats): one table, asked by every reader.

A `yoda` file is read by YODA as it is (`.yoda`, `.yoda.gz`, `.yoda.h5`); a `foreign` one is converted to a `.yoda`
file first (`.root`, `.csv`, `.tsv`). The ending alone decides a file's kind, never its content.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

#: Each ending a reader accepts, and its kind: `yoda` (YODA reads it as it is) or `foreign` (converted first).
ENDINGS = {".yoda": "yoda", ".yoda.gz": "yoda", ".yoda.h5": "yoda", ".root": "foreign", ".csv": "foreign",
           ".tsv": "foreign"}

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


# ── CSV and TSV (round 51 P2): a table of bins, converted to Estimate1Ds ───────────────────────────────────────

#: A table's own columns; errors are `err`, `err+`/`err-`, `err_<source>`, `err_<source>+`/`err_<source>-`.
TABLE_COLUMNS = ("path", "xlow", "xhigh", "y")
_ERR = re.compile(r"^err(?:_(\w+))?([+-]?)$")


def _refused(path: Path, line: int | None, said: str):
    from .errors import HeimdallError
    where = f"{path}:{line}" if line else str(path)
    return HeimdallError(f"{path.name}: {said}", where=where,
                         hint="a table's header names xlow, xhigh, y, its errors (err, err+/err-, err_<source>…) "
                              "and an optional path (doc:live-formats)")


def _errors(path: Path, line: int, header: list[str]) -> dict[str, tuple[str | None, str | None]]:
    """Each error source a header names (`` for `err`), its (minus, plus) columns: one column for both when symmetric.
    An unknown column, or one side of an asymmetric pair without the other, is refused."""
    sides: dict[str, dict[str, str]] = {}
    for column in header:
        if column in TABLE_COLUMNS:
            continue
        match = _ERR.match(column)
        if not match:
            raise _refused(path, line, f"unknown column '{column}'")
        sides.setdefault(match.group(1) or "", {})[match.group(2)] = column
    out = {}
    for source, got in sides.items():
        if "" in got and len(got) > 1:
            raise _refused(path, line, f"'{got['']}' is given both whole and by side")
        if "" in got:
            out[source] = (got[""], got[""])
        elif "+" in got and "-" in got:
            out[source] = (got["-"], got["+"])
        else:
            given, missing = (got["+"], "-") if "+" in got else (got["-"], "+")
            raise _refused(path, line, f"'{given}' without '{given[:-1]}{missing}'")
    return out


def table_objects(path) -> list:
    """The Estimate1Ds a `.csv` or `.tsv` table holds (round 51 P2.1): one per `path` column value, in the order first
    met (else one, `/<file stem>`); each row a bin [xlow, xhigh) with value y and its errors as sources (`err` the
    unnamed one, `err_<source>` that source: `stat` is the engine's statistical part). Rows of an object must
    increase without overlap; a gap between them is a bin with no value (each
    source there none, so every bin has the sources the table names). `#` lines are comments. Refused, naming the
    line: no header, an unknown column, a missing edge, a non-number, edges that overlap or do not increase, one
    side of an error without the other."""
    import yoda
    path = Path(path)
    delimiter = "\t" if path.name.endswith(".tsv") else ","
    with path.open(newline="", encoding="utf-8") as handle:
        lines = [(n, text) for n, text in enumerate(handle, 1) if text.strip() and not text.lstrip().startswith("#")]
    if not lines:
        raise _refused(path, None, "no header row (and no rows)")
    rows = list(zip((n for n, _ in lines), csv.reader([t for _, t in lines], delimiter=delimiter)))
    head_line, header = rows[0]
    header = [c.strip() for c in header]
    if not {"xlow", "xhigh", "y"} <= set(header):
        missing = ", ".join(c for c in ("xlow", "xhigh", "y") if c not in header)
        raise _refused(path, head_line, f"no header row naming {missing}")
    errors = _errors(path, head_line, header)

    def number(line: int, cells: dict, column: str) -> float:
        text = (cells.get(column) or "").strip()
        if not text:
            raise _refused(path, line, f"no value in '{column}'")
        try:
            return float(text)
        except ValueError:
            raise _refused(path, line, f"'{text}' in '{column}' is not a number") from None

    objects: dict[str, list[tuple]] = {}
    for line, cells in rows[1:]:
        if len(cells) != len(header):
            raise _refused(path, line, f"{len(cells)} cells under a header of {len(header)}")
        cells = dict(zip(header, cells))
        name = (cells.get("path") or "").strip() or f"/{path.name.split('.')[0]}"
        if not name.startswith("/"):
            name = "/" + name
        lo, hi = number(line, cells, "xlow"), number(line, cells, "xhigh")
        if not hi > lo:
            raise _refused(path, line, f"xhigh {hi:g} is not above xlow {lo:g}")
        bins = objects.setdefault(name, [])
        if bins and lo < bins[-1][1]:
            raise _refused(path, line, f"the bin [{lo:g}, {hi:g}) overlaps or precedes [{bins[-1][0]:g}, "
                                       f"{bins[-1][1]:g}) of {name}")
        errs = {s: (abs(number(line, cells, m)), abs(number(line, cells, p))) for s, (m, p) in errors.items()}
        bins.append((lo, hi, number(line, cells, "y"), errs))

    out = []
    for name, bins in objects.items():
        edges = [bins[0][0]]
        at = []                                             # each row's bin, 1-based, gaps between them unset
        for lo, hi, _, _ in bins:
            if lo > edges[-1]:
                edges.append(lo)
            edges.append(hi)
            at.append(len(edges) - 1)
        estimate = yoda.Estimate1D(edges, name)
        for gap in sorted(set(range(1, len(edges))) - set(at)):   # no value, each source none: `stat` stays whole
            for source in errors:
                estimate.bin(gap).setErr((0.0, 0.0), source)
        for index, (_, _, y, errs) in zip(at, bins):
            b = estimate.bin(index)
            b.setVal(y)
            for source, (down, up) in errs.items():
                b.setErr((-down, up), source)
        out.append(estimate)
    return out


# ── Converted once (round 51 P2.2) ────────────────────────────────────────────────────────────────────────────

def foreign_text(path) -> str:
    """A foreign file's objects as YODA text: a table's Estimate1Ds (table_objects); a ROOT file's curve
    (hepfiles.root_text)."""
    path = Path(path)
    if ending(path) in (".csv", ".tsv"):
        import io

        import yoda
        out = io.StringIO()
        yoda.writeYODA(table_objects(path), out)
        return out.getvalue()
    from . import hepfiles
    return hepfiles.root_text(path)


def as_yoda(path, folder) -> Path:
    """The file YODA reads for `path`: a `yoda` kind as it is; a `foreign` one converted to
    `folder`/<name>.<sha16>.yoda (sha16 of its full path, so two files of one name never meet), stamped by the
    source's size and mtime beside it and converted again once either changes (R3)."""
    import hashlib
    path = Path(path).resolve()
    if is_yoda(path):
        return path
    if kind(path) is None:
        from .errors import HeimdallError
        raise HeimdallError(f"{path.name} is no file plot reads", where=str(path), hint=f"plot reads {said()}")
    key = hashlib.sha256(str(path).encode()).hexdigest()[:16]
    target = Path(folder) / f"{path.name.split('.')[0]}.{key}.yoda"
    stamp = target.with_suffix(".stamp")
    held = path.stat()
    digest = f"{held.st_size} {held.st_mtime_ns}"
    if target.is_file() and stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == digest:
        return target
    text = foreign_text(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".partial")
    partial.write_text(text, encoding="utf-8")
    partial.replace(target)
    stamp.write_text(digest, encoding="utf-8")
    return target
