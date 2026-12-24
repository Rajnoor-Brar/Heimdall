"""Asks (rank 5, round 62 P6c; design 31 · 02 § Asks): what `heimdall runs` says to a live launch, as files.

`write` makes `live/asks/<ms>-<verb>.ask` (TOML: `verb`, `args`, `at`), first as a `.tmp` made with
`O_CREAT|O_EXCL`, then renamed in, so the overseer never reads half of one. `waiting` lists them in order, each with
its owner's uid; the overseer applies them within `state_every` and moves each to `asks/done/` or `asks/refused/`."""

from __future__ import annotations

import os
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path

import tomli_w

VERBS = ("stop", "pause", "resume", "kill", "cancel", "foremen")
FOLDER, DONE, REFUSED = "asks", "done", "refused"


@dataclass(frozen=True)
class Ask:
    path: Path
    verb: str
    args: dict
    at_ms: int
    uid: int


def folder(record: Path) -> Path:
    return Path(record) / "live" / FOLDER


def write(record: Path, verb: str, args: dict | None = None) -> Path:
    """An ask, written whole; its path."""
    if verb not in VERBS:
        raise ValueError(f"no ask {verb!r} (one of {', '.join(VERBS)})")
    here = folder(record)
    here.mkdir(parents=True, exist_ok=True)
    at = int(time.time() * 1000)
    text = tomli_w.dumps({"verb": verb, "args": dict(args or {}), "at": at})
    while True:
        path = here / f"{at}-{verb}.ask"
        tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        try:
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        except FileExistsError:
            at += 1
            continue
        if path.exists():
            os.close(fd)
            os.unlink(tmp)
            at += 1
            continue
        break
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)
    return path


def waiting(record: Path) -> list[Ask]:
    """The asks not yet applied, oldest first. One that does not parse is an ask of verb `?`, to be refused."""
    here = folder(record)
    if not here.is_dir():
        return []
    out = []
    for path in sorted(here.glob("*.ask"), key=lambda p: (int(p.name.split("-", 1)[0]), p.name)):
        uid = path.stat().st_uid
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
            out.append(Ask(path, str(data["verb"]), dict(data.get("args", {})), int(data["at"]), uid))
        except (tomllib.TOMLDecodeError, KeyError, ValueError, TypeError):
            out.append(Ask(path, "?", {}, 0, uid))
    return out


def left_over(record: Path, attempt: int) -> int:
    """What was asked of `attempt` and never read, its overseer gone (`runs -ss` ends it with the job), moved into its
    logs as `asks.left/`: the next attempt obeys what is asked of it alone. How many."""
    left = list(folder(record).glob("*.ask")) if folder(record).is_dir() else []
    if left:
        kept = Path(record) / "logs" / f"{attempt:03d}" / f"{FOLDER}.left"
        kept.mkdir(parents=True, exist_ok=True)
        for path in left:
            os.replace(path, kept / path.name)
    return len(left)


def file_away(ask: Ask, where: str) -> Path:
    """An ask moved to `asks/done/` or `asks/refused/`."""
    target = ask.path.parent / where / ask.path.name
    target.parent.mkdir(exist_ok=True)
    os.replace(ask.path, target)
    return target
