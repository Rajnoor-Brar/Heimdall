"""A Run, a point and a tool named on the command line (rank 3, round 64 P10b): today's `house_status.log_target`,
moved below the readers so `u-rec diff`, `mark` and the printers name a Run alike."""

from __future__ import annotations

from pathlib import Path

from core.primitives.errors import HeimdallError
from core.primitives.paths import records_root, results_root
from core.tools import old_runs


def log_target(target: str) -> tuple[Path, str | None, str | None]:
    """`heimdall log`'s argument (V202): a record, `<A>/<E>/<R>`, then a point and a tool, as names
    (`Demo/jets/01_pdf/MSTW08lo/pythia`) or as a path under records/ or results/ (a point's logs/<point>/<tag>.log
    too). (the record's folder, the point or None, the tool or None)."""
    path = Path(target).expanduser()
    parts = None
    if path.is_absolute() or target.startswith(("./", "../")) or path.exists():
        resolved = path.resolve()
        for root in (records_root().resolve(), results_root().resolve()):
            if resolved.is_relative_to(root):
                parts = list(resolved.relative_to(root).parts)
                break
    if parts is None:
        parts = [part for part in target.split("/") if part]
    if len(parts) < 3:
        raise HeimdallError(f"'{target}' names no record", hint="a record is <A>/<E>/<R> (heimdall runs names them), then "
                       "a point and a tool: heimdall log Demo/jets/01_pdf/MSTW08lo/pythia")
    record = records_root() / Path(*parts[:3])
    if not record.is_dir():
        raise HeimdallError(f"no record {'/'.join(parts[:3])}", where=str(record))
    old_runs.refuse(record)
    rest = parts[3:]
    if rest and rest[0] in ("logs", "points"):
        rest = rest[1:]
    tag = rest[1].removesuffix(".log").removesuffix(".full") if len(rest) > 1 else None
    return record, (rest[0] if rest else None), tag
