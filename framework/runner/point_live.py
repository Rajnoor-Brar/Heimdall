"""A point's present (design 29 P1.2; rank 3): `points/<p>/live.json` in its records, beside its `attempts.jsonl`,
overwritten whole every `[runs] live_every` seconds by a thread of the point's own while it runs, and gone when it
ends, before its attempt is recorded. What a watch reads for a running point: never its history.

It holds who runs it, the attempt, its stage, each tool's phase, count, total, rate and time left, and the point's
own: its slowest tool's (the one with the most time left; a unit with no count gives its phase alone). The rate is
the writer's, by its own clock. One writer a file: the point's lock is held while it runs."""

from __future__ import annotations

import json
import os
import socket
import threading
from pathlib import Path

from . import launch
from .fileio import iso, write_atomic
from .record import record_dir

LIVE = "live.json"


def live_file(plan) -> Path:
    return record_dir(plan) / LIVE


def _left(state) -> float | None:
    """A tool's seconds left: its count to go at its rate; None without a count, a total or a rate."""
    if state.done is None or not state.total or not state.rate:
        return None
    return max(state.total - state.done, 0) / state.rate


def snapshot(plan, states: list, attempt: int, since: str) -> dict:
    """What `live.json` holds now (the module's docstring)."""
    tools = [{"tag": s.tag, "phase": s.phase, "done": s.done, "total": s.total, "rate": s.rate, "eta": _left(s),
              "running": s.running, **({"exit": s.exit} if s.exit is not None else {})} for s in states]
    timed = [t for t in tools if t["running"] and t["eta"] is not None]
    slowest = max(timed, key=lambda t: t["eta"]) if timed else \
        next((t for t in reversed(tools) if t["running"]), tools[-1] if tools else None)   # between groups: the last
    own = {k: slowest[k] if slowest else None for k in ("phase", "done", "total", "rate", "eta")}   # before its tools: none
    return {"point": plan.point.name, "host": socket.gethostname(), "pid": os.getpid(), "attempt": attempt,
            "since": since, "at": iso(), **({"stage": plan.point.stage} if plan.point.stage else {}),
            "tool": slowest["tag"] if slowest else None, **own, "tools": tools}


class Writer:
    """`live.json` for one running point: written at once, then every `every` seconds, from `states` (its tools'
    ToolStates, as its PointStop tracks them); `close` stops it and removes the file, under one lock, so no write
    lands after it."""

    def __init__(self, plan, states: list, attempt: int, since: str, every: float | None = None):
        self.plan, self.states, self.attempt, self.since = plan, states, attempt, since
        self.every = every if every is not None else launch.runs_settings()["live_every"]
        self.path = live_file(plan)
        self._lock, self._closed, self._ring = threading.Lock(), False, threading.Event()
        self._thread = threading.Thread(target=self._loop, name=f"heimdall-live-{plan.point.name}", daemon=True)

    def start(self) -> Writer:
        self.write()
        self._thread.start()
        return self

    def write(self) -> None:
        with self._lock:
            if self._closed:
                return
            try:
                write_atomic(self.path, json.dumps(snapshot(self.plan, list(self.states), self.attempt, self.since),
                                                   default=str) + "\n")
            except OSError:                              # a view: one that cannot be written is skipped, never fatal
                pass

    def _loop(self) -> None:
        while not self._ring.wait(self.every):
            self.write()

    def close(self) -> None:
        with self._lock:
            self._closed = True
            self.path.unlink(missing_ok=True)
        self._ring.set()
        if self._thread.is_alive() and self._thread is not threading.current_thread():
            self._thread.join(2.0)


#: The writers of the points running in this process, by their file: `close(plan)` ends one wherever the point ends.
_OPEN: dict[Path, Writer] = {}
_OPEN_LOCK = threading.Lock()


def open_for(plan, states: list, attempt: int, since: str) -> Writer:
    writer = Writer(plan, states, attempt, since)
    with _OPEN_LOCK:
        old = _OPEN.pop(writer.path, None)
        _OPEN[writer.path] = writer
    if old is not None:
        old.close()
    return writer.start()


def now(name: str) -> dict | None:
    """The running point `name`'s snapshot, from its writer in this process (its job's state.json line); None if none."""
    with _OPEN_LOCK:
        writer = next((w for w in _OPEN.values() if w.plan.point.name == name), None)
    return None if writer is None else snapshot(writer.plan, list(writer.states), writer.attempt, writer.since)


def close(plan) -> None:
    """The point ended: its `live.json` gone (before its attempt's line, design 29 P1.2). Nothing when none is open."""
    with _OPEN_LOCK:
        writer = _OPEN.pop(live_file(plan), None)
    if writer is not None:
        writer.close()
