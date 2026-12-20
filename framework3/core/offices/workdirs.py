"""The work dirs this machine knows: <Himinbjorg>/workdirs.toml (rank 1; doc:environment).

`heimdall utils recognise` records a work dir there under a title, its heimdall.toml's [work] name (else its folder's
name), and `gjallarhorn <title>` goes to it. `heimdall utils setup` records the work dir it makes. One table per title:

    ["Study"]
    path = "/home/me/Github/Study"
    recognised = "2026-10-14"

`$HEIMDALL_WORKDIRS` replaces the file (the tests point it into forge/scratch/). Standard library only: the shell
reads the titles with sed (gjallarhorn's completion), so the file is written by hand, one title per header.
"""

from __future__ import annotations

import contextlib
import datetime
import fcntl
import json
import os
import tomllib
from pathlib import Path

from core.primitives import fileio
from core.primitives import paths
from core.primitives.errors import HeimdallError, did_you_mean

FILE_VAR = "HEIMDALL_WORKDIRS"
#: Folders a scan does not enter: a work dir's own records and outputs, and build trees.
SKIP = {"results", "records", "logs", "build", "node_modules", "__pycache__"}
#: How deep below the folder it starts from a scan looks.
DEPTH = 4


def registry_file() -> Path:
    """$HEIMDALL_WORKDIRS, else Himinbjorg's workdirs.toml."""
    given = os.environ.get(FILE_VAR)
    return Path(given).expanduser() if given else paths.himinbjorg() / "workdirs.toml"


def load() -> dict[str, dict]:
    """Every recorded title, with its path and the day it was recognised; {} before the first."""
    file = registry_file()
    if not file.is_file():
        return {}
    try:
        data = tomllib.loads(file.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise HeimdallError(f"cannot read {file}: {error}", hint="fix it by hand, or remove it and recognise again")
    for title, entry in data.items():
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            raise HeimdallError(f"[\"{title}\"] has no path", where=str(file))
    return data


def save(entries: dict[str, dict]) -> Path:
    """The registry, written whole: titles in order, each a quoted header (gjallarhorn's completion reads them)."""
    file = registry_file()
    lines = ["# workdirs.toml: the work dirs this machine knows, written by `heimdall utils recognise` and",
             "# `heimdall utils setup`; `gjallarhorn <title>` goes to one. Edit with heimdall utils recognise --as / --forget."]
    for title in sorted(entries, key=str.casefold):
        entry = entries[title]
        lines += ["", f"[{json.dumps(title, ensure_ascii=False)}]", f"path = {json.dumps(entry['path'], ensure_ascii=False)}",
                  f"recognised = {json.dumps(entry.get('recognised', ''))}"]
    fileio.write_atomic(file, "\n".join(lines) + "\n")
    return file


@contextlib.contextmanager
def edit():
    """The registry's entries to change, saved when the block ends well and changed them; an flock on `workdirs.toml.lock` beside it
    is held from the read to the write, so two commands recognising at once both keep their entry."""
    file = registry_file()
    file.parent.mkdir(parents=True, exist_ok=True)
    with open(file.with_name(file.name + ".lock"), "a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        entries = load()
        before = json.dumps(entries, sort_keys=True)
        yield entries
        if json.dumps(entries, sort_keys=True) != before:
            save(entries)


def enclosing(path: Path) -> Path | None:
    """The work dir `path` is, or is inside (Heimdall's own test fixtures are not), whatever $HEIMDALL_WORK says."""
    return paths._search(str(path.expanduser().resolve()))


def state(entry: dict) -> str:
    """Where a recorded work dir stands: "work dir", "missing" or "no longer a work dir"."""
    where = Path(entry["path"])
    return "work dir" if paths.is_work(where) else "missing" if not where.exists() else "no longer a work dir"


def record(root: Path, title: str | None = None) -> tuple[str, str]:
    """Record the work dir `root`: (its title, what happened): "recorded", "known", "renamed from <old>"
    or "moved from <old path>". A title another existing work dir holds is refused."""
    root = root.expanduser().resolve()
    title = title or paths.work_meta(root)["name"]
    if not title.strip() or "\n" in title or '"' in title:
        raise HeimdallError(f"'{title}' cannot be a title", hint="a title is one line, without quotes: --as <title>")
    with edit() as entries:
        held = next((t for t, e in entries.items() if Path(e["path"]) == root), None)
        if held == title:
            return title, "known"
        if title in entries:
            other = Path(entries[title]["path"])
            if paths.is_work(other):
                raise HeimdallError(f"the title '{title}' is another work dir's: {other}", where=str(root),
                                    hint=f"heimdall utils recognise {root} --as <another title>")
            happened = f"moved from {other}"
        else:
            happened = f"renamed from {held}" if held else "recorded"
        if held:
            del entries[held]
        entries[title] = {"path": str(root), "recognised": datetime.date.today().isoformat()}
    return title, happened


def scan(start: Path, depth: int = DEPTH) -> list[Path]:
    """The work dirs at or below `start`, `depth` folders deep at most: not inside hidden folders, a work
    dir's results/, records/, logs/ or build/, Heimdall's checkout or Himinbjorg."""
    start = start.expanduser().resolve()
    avoid = {paths.heimdall_root().resolve(), paths.himinbjorg().expanduser().resolve()}
    found: list[Path] = []

    def walk(folder: Path, left: int) -> None:
        if folder in avoid:
            return
        if paths.is_work(folder):
            found.append(folder)                                       # work dirs do not nest
            return
        if left == 0:
            return
        try:
            children = sorted((entry for entry in os.scandir(folder)
                               if entry.is_dir(follow_symlinks=False) and not entry.name.startswith(".")
                               and entry.name not in SKIP), key=lambda entry: entry.name)
        except OSError:                                                # unreadable: passed over
            return
        for child in children:
            walk(Path(child.path), left - 1)

    walk(start, depth)
    return found


def path_of(title: str) -> Path:
    """Where the work dir of `title` is (gjallarhorn's question); an unknown title or a gone path is refused."""
    entries = load()
    if title not in entries:
        raise HeimdallError(f"no work dir titled '{title}'",
                       hint=did_you_mean(title, entries) or ("heimdall utils recognise --list shows them" if entries
                                                             else "record one: heimdall utils recognise <work dir>"))
    where = Path(entries[title]["path"])
    if not paths.is_work(where):
        raise HeimdallError(f"'{title}' was {where}, which is {state(entries[title])} now",
                       hint=f"heimdall utils recognise <its new place>, or heimdall utils recognise --forget {json.dumps(title)}")
    return where


def forget(title: str) -> Path:
    """Take a title out of the registry; returns where it pointed."""
    with edit() as entries:
        if title not in entries:
            raise HeimdallError(f"no work dir titled '{title}'", hint=did_you_mean(title, entries) or "heimdall utils recognise --list")
        where = Path(entries.pop(title)["path"])
    return where
