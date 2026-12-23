"""Whether what is typed where a Run or an errand goes is there, and in which work dir (round 67.2): the dot beside the
field, and where the command runs. A Run's name is unique only within its work dir, so one is looked for in the work dir
in front first, then in each registered one; a name two of those have is nobody's until it is chosen on the Runs page."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from core.primitives import paths
from core.ui.commands import ERRAND_KINDS, RUN_KINDS, Arg
from core.watcher import runs

KINDS = (*RUN_KINDS, *ERRAND_KINDS)


@dataclass(frozen=True)
class Place:
    """`there`: None for a blank field; `work`: the other work dir a Run is in; `said`: why a name is nobody's."""
    there: bool | None = None
    work: Path | None = None
    said: str = ""


def dot(place: Place) -> str:
    """Always there: the ground's colour until something is typed, green for a name that is there, red for one that is not."""
    return f"[${'surface' if place.there is None else 'success' if place.there else 'error'}]●[/]"


def find(command: str, arg: Arg, name: str, typed: list[str], complete: Callable, only: Path | None = None) -> Place:
    """`only`: the work dir it must be in: that of the Run the line names first, or was opened about."""
    name, here = name.strip(), paths.find_work()
    if not name:
        return Place()
    if name.startswith(("./", "../", "/", "~")) or arg.kind in ERRAND_KINDS and name.endswith(".toml"):
        path = Path(name).expanduser()
        return Place((path if path.is_absolute() else (only or here or Path.cwd()) / path).exists())
    name = name.rstrip("/")
    if only is not None and only != here:
        return Place(True, only) if _in(only, arg.kind, name) else Place(False)
    if name in complete(command, arg.kind, typed, name)[0]:    # what TAB would offer
        return Place(True)
    if only is None and arg.kind in RUN_KINDS and name.count("/") >= 2:
        found = [work for records in runs.records_folders() if (work := records.parent) != here and _in(work, arg.kind, name)]
        if len(found) == 1:
            return Place(True, found[0])
        if found:
            return Place(False, said=f"{len(found)} other work dirs have a {name}: choose it on the Runs page")
    return Place(False)


def _in(work: Path, kind: str, name: str) -> bool:
    """Whether `work` has the Run `name`, or what is named in it (`…/<point>`, `…/<point>/<tag>`)."""
    parts = name.split("/")
    if len(parts) == 3 or kind in ("result", "drawing", "scope"):
        roots = {"result": ("results",), "drawing": ("records", "results")}.get(kind, ("records",))
        return any((work / root / name).is_dir() for root in roots)
    record = work.joinpath("records", *parts[:3])
    return len(parts) == 4 and os.path.lexists(record / "points" / parts[3]) or \
        len(parts) == 5 and (record / "logs" / parts[3] / f"{parts[4]}.log").is_file()
