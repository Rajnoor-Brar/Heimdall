"""recipes/progress.py — one job: the build's progress, drawn. Bars, and a board of lines redrawn in place on a
terminal (stderr); off one (a pipe, a log, a Slurm job, HEIMDALL_PLAIN set), only the lines that settle, once each.
build_stack.py feeds it: the downloads' bytes, the base's packages, each package's stage (doc:live-installer).

Standard library only, as build_stack.py.
"""

from __future__ import annotations

import os
import re
import sys
import threading
import time
from pathlib import Path

PARTS = ("", "▏", "▎", "▍", "▌", "▋", "▊", "▉")


def live(stream=None) -> bool:
    """Whether lines are redrawn in place: a terminal, and HEIMDALL_PLAIN not set."""
    stream = stream or sys.stderr
    return stream.isatty() and not os.environ.get("HEIMDALL_PLAIN")


def bar(done: float, width: int = 24) -> str:
    """A bar `done` (0 to 1) full, in eighths."""
    done = max(0.0, min(1.0, done))
    full = int(done * width)
    part = PARTS[int((done * width - full) * 8)] if full < width else ""
    return "█" * full + part + "░" * (width - full - len(part))


def clock(seconds: float) -> str:
    seconds = int(max(0, seconds))
    return (f"{seconds // 3600}:{seconds // 60 % 60:02d}:{seconds % 60:02d}" if seconds >= 3600
            else f"{seconds // 60}:{seconds % 60:02d}")


def size(count: float) -> str:
    """Bytes as a person reads them."""
    for unit, scale in (("GB", 2**30), ("MB", 2**20), ("kB", 2**10)):
        if count >= scale:
            value = count / scale
            return f"{value:.1f} {unit}" if value < 10 else f"{value:.0f} {unit}"
    return f"{int(count)} B"


class Board:
    """Lines redrawn in place on a terminal; `settle` puts a finished line above them, which is all a pipe gets."""

    def __init__(self, stream=None, redraw: bool | None = None):
        self.stream = stream or sys.stderr
        self.live = live(self.stream) if redraw is None else redraw
        self.drawn = 0
        self.lock = threading.Lock()

    def _clear(self) -> None:
        if self.drawn:
            self.stream.write(f"\x1b[{self.drawn}F\x1b[J")
            self.drawn = 0

    def draw(self, lines: list[str]) -> None:
        if not self.live:
            return
        with self.lock:
            self._clear()
            if lines:
                self.stream.write("\n".join(lines) + "\n")
            self.drawn = len(lines)
            self.stream.flush()

    def settle(self, line: str) -> None:
        with self.lock:
            if self.live:
                self._clear()
            self.stream.write(line + "\n")
            self.stream.flush()

    def clear(self) -> None:
        with self.lock:
            if self.live:
                self._clear()
                self.stream.flush()


class Downloads:
    """Files fetched at once: each one's bytes, its total when the server says it, and the whole. Thread-safe;
    drawn at most ten times a second. A file settles as `✓ name  size  sha256 ok  time`."""

    def __init__(self, board: Board, files: int, now=time.monotonic):
        self.board, self.files, self.now = board, files, now
        self.live: dict[str, dict] = {}
        self.finished, self.got, self.started, self.drawn_at = 0, 0, now(), 0.0
        self.lock = threading.Lock()

    def start(self, name: str, total: int | None, have: int = 0) -> None:
        """A file begins (again: a retry or the next mirror), `have` bytes already there (a resumed .part)."""
        with self.lock:
            old = self.live.get(name)
            if old:
                self.got -= old["got"]
            self.live[name] = {"got": have, "total": total, "since": self.now(), "from": have}
            self.got += have
        self.draw()

    def add(self, name: str, count: int) -> None:
        with self.lock:
            self.live[name]["got"] += count
            self.got += count
        self.draw()

    def done(self, name: str, note: str) -> None:
        """A file finished: its line settles (`note`: "sha256 ok", or why it was refused)."""
        with self.lock:
            file = self.live.pop(name, {"got": 0, "since": self.now()})
            self.finished += 1
        mark = "✓" if not note.startswith("✗") else ""
        self.board.settle(f"  {mark or '✗'} {name:<34} {size(file['got']):>8}  {note.lstrip('✗ ')}  "
                          f"{clock(self.now() - file['since'])}")
        self.draw(force=True)

    def lines(self) -> list[str]:
        out = []
        for name, f in sorted(self.live.items()):
            rate = (f["got"] - f["from"]) / max(self.now() - f["since"], 1e-3)
            if f["total"]:
                left = (f["total"] - f["got"]) / rate if rate > 0 else 0
                out.append(f"  {name:<34} {bar(f['got'] / f['total'])} {size(f['got']):>8} of {size(f['total']):<8} "
                           f"{size(rate)}/s  {clock(left)} left")
            else:
                out.append(f"  {name:<34} {'':24} {size(f['got']):>8}  {size(rate)}/s")
        known = [f for f in self.live.values() if f["total"]]
        if known and len(known) == len(self.live):
            total = sum(f["total"] for f in known)
            done = sum(f["got"] for f in known)
            out.append(f"  {'all ' + str(self.files):<34} {bar(done / total if total else 1)} "
                       f"{self.finished} of {self.files} done  {clock(self.now() - self.started)}")
        else:
            out.append(f"  {'all ' + str(self.files):<34} {self.finished} of {self.files} done, "
                       f"{size(self.got)}  {clock(self.now() - self.started)}")
        return out

    def draw(self, force: bool = False) -> None:
        if not self.board.live:
            return
        moment = self.now()
        if not force and moment - self.drawn_at < 0.1:
            return
        self.drawn_at = moment
        with self.lock:
            lines = self.lines()
        self.board.draw(lines)


LOCKED = re.compile(r"^\s+- conda: (\S+)", re.M)


def base_phase(lock: Path, meta: Path, since: float) -> tuple[str, float | None]:
    """Where `pixi install` is, from what it leaves (it prints nearly nothing to a log): solving until its lock file
    is written (or there from before); then fetching and linking, each package the lock lists linked when its
    conda-meta record appears. `since`: when the step began, as time.time() gives it."""
    try:
        listed = len(set(LOCKED.findall(lock.read_text(encoding="utf-8"))))
        fresh = lock.stat().st_mtime >= since - 1
    except OSError:
        listed, fresh = 0, False
    linked = len(list(meta.glob("*.json"))) if meta.is_dir() else 0
    if not listed or not fresh and not linked:
        return "solving", None
    return f"fetching and linking: {min(linked, listed)} of {listed} packages", min(linked, listed) / listed


#: The build's own counts in its log: ninja's and make's `[k/n]`, CMake's `[ p%]`.
OBJECTS = re.compile(r"\[\s*(\d+)/(\d+)\]")
PERCENT = re.compile(r"\[\s*(\d+)%\]")


def compiled(tail: list[str]) -> tuple[str, float | None]:
    """How far the compile is, from the log's last lines: "k of n objects" or "p%", and its fraction; ("", None)."""
    for line in reversed(tail):
        if m := OBJECTS.search(line):
            done, total = int(m[1]), int(m[2])
            if total:
                return f"{done} of {total} objects", done / total
        if m := PERCENT.search(line):
            return f"{m[1]}%", int(m[1]) / 100
    return "", None


class Run:
    """The packages a build goes through, each weighted by its estimate in minutes (its recipe's `minutes`, else its
    last build's): the whole's bar, elapsed, and the time left when every estimate is known."""

    def __init__(self, estimates: list[tuple[str, float | None]], now=time.monotonic):
        self.names = [n for n, _ in estimates]
        known = [m for _, m in estimates if m]
        self.known = len(known) == len(estimates)
        fill = sum(known) / len(known) if known else 1.0           # an unknown one weighs as the known ones do
        self.weight = {n: (m or fill) for n, m in estimates}
        self.finished: set[str] = set()
        self.now, self.started = now, now()

    def finish(self, name: str) -> None:
        self.finished.add(name)

    def line(self, name: str, fraction: float | None, since: float, log: Path) -> str:
        """`[i/n] bar  elapsed  left  log`: `fraction` is the current package's, from its compile; without one, its
        time against its estimate (at most nine tenths of it)."""
        if fraction is None:
            fraction = min((self.now() - since) / 60 / self.weight.get(name, 1.0), 0.9)
        total = sum(self.weight.values()) or 1.0
        done = sum(self.weight[n] for n in self.finished) + self.weight.get(name, 0) * fraction
        elapsed = self.now() - self.started
        left = f"{clock((total - done) * 60)} left" if self.known else "time left not known"
        position = self.names.index(name) + 1 if name in self.names else len(self.finished) + 1
        return f"  [{position}/{len(self.names)}] {bar(done / total)}  {clock(elapsed)}  {left}  {log}"
