"""The points library as an assignment's row (rank 4, round 67.1): how many points, their size, those no Run links, and
when `heimdall library verify` last checked it. That last one is noted here, in `<work>/.cache/library/<A>.json`: the
library itself is `core.tools.library`'s, and holds nothing of this."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

from core.primitives import fileio, paths
from core.tools import library


@dataclass
class Shelf:
    """An assignment's library."""
    assignment: str
    points: int
    complete: int
    unused: int                                        # linked by no Run: what `prune` removes
    size: int | None                                   # bytes; None: not asked
    verified: float | None                             # when it was last verified, epoch seconds; None: never here
    problems: int = 0                                  # what that found


def _note(assignment: str) -> Path:
    return paths.cache_root() / "library" / f"{assignment}.json"


def note(tally: dict[str, int]) -> None:
    """`verify` has checked these assignments' libraries, and found so many problems in each."""
    for assignment, problems in tally.items():
        fileio.write_atomic(_note(assignment), json.dumps({"at": time.time(), "problems": problems}) + "\n")


def shelves(sizes: bool = True, scope: str = "") -> list[Shelf]:
    """Every assignment's library, or `scope`'s. `sizes`: their size too, which looks at every file."""
    rows, out = library.list_rows(scope), []
    for assignment in library.assignments(scope):
        mine = [row for row in rows if row["assignment"] == assignment]
        try:
            said = json.loads(_note(assignment).read_text(encoding="utf-8"))
            verified, problems = float(said["at"]), int(said["problems"])
        except (OSError, ValueError, KeyError, TypeError):
            verified, problems = None, 0
        size = paths.disk_size(paths.records_root() / assignment / "library") if sizes else None
        out.append(Shelf(assignment, len(mine), sum(row["complete"] for row in mine), sum(not row["linked_by"] for row in mine),
                         size, verified, problems))
    return out
