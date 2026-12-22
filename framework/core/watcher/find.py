"""Finding a Run's staff and reading their `.state` (rank 6, round 63 P9a; design 31 · 06 § The watcher; 02 § The
tree, § `.state` snapshots): `live/overseer.state` and `live/foremen/*.state` while a launch runs, else its last view
in `logs/<attempt>/state/` and `attempts.jsonl`'s `end` line.

The count of foremen and workers is what is found, nothing assumed. A file is re-read only when its `stat` changed
and re-decoded state counts only when its `seq` moved. The watcher's one measurement (R7) is here: the time since it
last saw a file's `seq` move, on its own monotonic clock. It never reads a file's `written_ms` against its own clock,
since the writer may be on another host."""

from __future__ import annotations

import json
import socket
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from core.logging import state as statemod
from core.primitives import processes

LIVE, LOGS = "live", "logs"
OVERSEER, FOREMEN, ENDPOINT = "overseer.state", "foremen", "endpoint"
ATTEMPTS = "attempts.jsonl"


def attempts(record: Path) -> list[dict]:
    """`logs/attempts.jsonl`'s lines, oldest first; a torn last line is left out."""
    path = Path(record) / LOGS / ATTEMPTS
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def last_attempt(record: Path) -> int | None:
    """The newest attempt that began."""
    begun = [line["attempt"] for line in attempts(record) if line.get("kind") == "begin"]
    return max(begun) if begun else None


def end_line(record: Path, attempt: int) -> dict | None:
    """An attempt's `end` line, once it has one."""
    return next((line for line in reversed(attempts(record))
                 if line.get("kind") == "end" and line.get("attempt") == attempt), None)


CHAIN_GONE = "chain gone"


def queued(record: Path) -> bool | None:
    """A chain's Run (`sweep_runs`) begun and neither submitted nor ended: True while its chain lives, False once that
    process is gone and nothing will start it. None: no such Run, or a chain on another host."""
    lines = attempts(record)
    begin = next((line for line in reversed(lines) if line.get("kind") == "begin"), None)
    if begin is None or not begin.get("chain_pid") or begin.get("host") != socket.gethostname():
        return None
    if any(line.get("attempt") == begin.get("attempt") and line.get("kind") in ("submitted", "end") for line in lines):
        return None
    return processes.alive(int(begin["chain_pid"]), str(begin.get("chain_started", "")))


def awaited(record: Path) -> str | None:
    """The job of the overseer a Run waits for: the last one handed over at its time limit, and the next has not started."""
    path = Path(record) / LIVE / OVERSEER
    try:
        state = statemod.read(path, statemod.OverseerState)
    except (OSError, ValueError):
        return None
    return state.successor if state.phase == "handed over" else None


_ended: dict[str, tuple[float, str]] = {}               # a job: when Slurm was asked, and the state it ended in ("": not)
_asking: set[str] = set()
ASK_EVERY = 60.0


def awaited_ended(job: str, *, wait: bool) -> str:
    """The state the awaited overseer's job ended in, "" while Slurm does not say it has: it was cancelled, or failed
    before it began. Slurm is asked once a minute at most, in a thread unless `wait`: a screen never waits for it."""
    at, state = _ended.get(job, (float("-inf"), ""))
    if state or time.monotonic() - at < ASK_EVERY or job in _asking:
        return state

    def ask() -> None:
        from core.execution import slurm
        try:
            said = slurm.sacct(job)[0]
            _ended[job] = time.monotonic(), said if said in slurm.ENDED else ""
        finally:
            _asking.discard(job)
    _asking.add(job)
    if wait:
        ask()
    else:
        threading.Thread(target=ask, daemon=True, name=f"sacct-{job}").start()
    return _ended.get(job, (0.0, ""))[1]


def forget_ended() -> None:
    _ended.clear()


@dataclass
class Staff:
    """Where a Run's `.state` files are: `live/` while it runs (`ended` False), its attempt's `state/` once ended."""
    record: Path
    attempt: int | None
    ended: bool
    overseer: Path | None
    foremen: list[Path] = field(default_factory=list)


def staff(record: Path) -> Staff:
    """The `.state` files to read now (06): `live/`'s when it has an endpoint or a `.state`, else the last attempt's
    `logs/<attempt>/state/`."""
    record = Path(record)
    live = record / LIVE
    found = sorted((live / FOREMEN).glob("*.state")) if (live / FOREMEN).is_dir() else []
    overseer = live / OVERSEER
    attempt = last_attempt(record)
    if (live / ENDPOINT).exists() or overseer.exists() or found:
        return Staff(record, attempt, False, overseer if overseer.exists() else None, found)
    if attempt is None:
        return Staff(record, None, True, None, [])
    folder = record / LOGS / f"{attempt:03d}" / "state"
    kept = folder / OVERSEER
    return Staff(record, attempt, True, kept if kept.exists() else None,
                 sorted((folder / FOREMEN).glob("*.state")) if (folder / FOREMEN).is_dir() else [])


@dataclass
class Seen:
    """One file as the watcher last saw it: its `stat`, its struct, and when (its own clock) its `seq` last moved."""
    stat: tuple | None = None
    state: statemod.State | None = None
    moved_at: float | None = None


class Reader:
    """`.state` files read as they change: `read(path, kind)` gives the struct and the seconds since its `seq` last
    moved, by `clock` (monotonic seconds; a test's own)."""

    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self.clock = clock
        self.seen: dict[Path, Seen] = {}

    def read(self, path: Path, kind: type[statemod.State]) -> tuple[statemod.State | None, float | None]:
        seen = self.seen.setdefault(Path(path), Seen())
        try:
            info = Path(path).stat()
        except OSError:
            return seen.state, self.age(path)
        stat = (info.st_ino, info.st_size, info.st_mtime_ns)
        if stat != seen.stat:
            try:
                state = statemod.read(path, kind)
            except (OSError, ValueError):                 # renamed away between the stat and the read
                return seen.state, self.age(path)
            seen.stat = stat
            if seen.state is None or state.seq != seen.state.seq:
                seen.moved_at = self.clock()
            seen.state = state
        return seen.state, self.age(path)

    def age(self, path: Path) -> float | None:
        """Seconds since this watcher saw `path`'s `seq` move: its own clock against its own clock."""
        seen = self.seen.get(Path(path))
        if seen is None or seen.moved_at is None:
            return None
        return self.clock() - seen.moved_at

    def forget(self, keep: set[Path]) -> None:
        for path in [p for p in self.seen if p not in keep]:
            del self.seen[path]
