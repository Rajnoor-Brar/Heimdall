"""Files written whole, lines appended whole, and lines read back: the one writer and reader of what Heimdall
records (rank 0, the standard library alone).

doc:live-records. A file is written to `<name>.<pid>.<thread>.tmp` beside it, then renamed over it, so a reader never
sees half of it and two writers on one tree never rename each other's; the temporary file goes on any failure. A JSON
line is appended in one `write`, under an flock when asked. A reader of JSON lines takes each line that is an object
and counts those that are not, a torn last line (a write still going, or cut short) passed over uncounted. Two
writers keep their own: `shellrc`, loaded by its path from recipes/build_stack.py, and `record_snapshot`'s staged
folder.
"""

from __future__ import annotations

import fcntl
import json
import os
import threading
from pathlib import Path


def write_atomic(path: Path, text: str, *, mode: int | None = None) -> None:
    """`text` written whole, then renamed over `path` (`mode` set first, when given); nothing left on a failure."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        partial.write_text(text, encoding="utf-8")
        if mode is not None:
            os.chmod(partial, mode)
        partial.replace(path)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise


def encode(obj) -> str:
    """One JSON line's text: anything JSON does not know (a Path, a time) written as its text."""
    return json.dumps(obj, default=str)


def append_line(path: Path, obj, *, lock: bool = False) -> None:
    """`obj` appended to `path` as one JSON line, in one write (O_APPEND); under an flock with `lock`."""
    data = (encode(obj) + "\n").encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        if lock:
            fcntl.flock(fd, fcntl.LOCK_EX)
        os.write(fd, data)
    finally:
        os.close(fd)


def read_lines(path: Path) -> tuple[list[dict], int]:
    """A JSON-lines file's objects, in order, and how many lines were not one; a torn last line (no newline after
    it) is passed over and not counted. An OSError (no file) is the caller's."""
    lines = Path(path).read_text(encoding="utf-8").split("\n")
    out: list[dict] = []
    bad = 0
    for number, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            obj = None
        if isinstance(obj, dict):
            out.append(obj)
        elif number < len(lines) - 1:
            bad += 1
    return out, bad
