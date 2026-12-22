"""Heimdall 2's Runs, as this one meets them (rank 3; design 02 § Old Runs): a Run whose inputs are in `config/`, not
`configs/`. No reader reads one and no launch goes into one; each refuses it by name, with the script that rewrites
its work dir (`utilities.rewrite.records_v3`). What that kept of a Run's old account is in `logs/000-imported/`."""

from __future__ import annotations

import shlex
import sys
from pathlib import Path

from core.primitives.errors import HeimdallError
from core.primitives.paths import SNAPSHOT, heimdall_root

OLD, NEW = "config", "configs"
IMPORTED = "000-imported"


def is_old(record: Path) -> bool:
    return (Path(record) / OLD).is_dir() and not (Path(record) / NEW).is_dir()


def command(records: Path) -> str:
    """The dry run over the work dir whose `records/` this is, as a shell takes it."""
    script = heimdall_root() / "framework" / "utilities" / "rewrite" / "records_v3.py"
    return shlex.join([sys.executable, str(script), str(Path(records).parent), "--dry-run"])


def refuse(record: Path) -> None:
    """Refuse an old Run; anything else passes."""
    record = Path(record)
    if is_old(record):
        raise HeimdallError(f"{'/'.join(record.parts[-3:])} is a Heimdall 2 Run", where=str(record),
                            hint=f"its work dir is rewritten once, a dry run first: {command(record.parents[2])}")


def found(records: Path) -> list[Path]:
    """The old Runs under a `records/`."""
    return sorted(p.parent for p in Path(records).glob(f"*/*/*/{OLD}") if is_old(p.parent)
                  and ((p / SNAPSHOT).is_file() or (p.parent / "points").is_dir() or (p.parent / "points.json").is_file()))
