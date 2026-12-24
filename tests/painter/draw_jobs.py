"""Module-level jobs for tests/runner/test_draw_pool.py: a forkserver worker imports them by this dotted name."""

from __future__ import annotations

import os
import time
from pathlib import Path


def record(name: str, seconds: float, *, writes) -> int:
    """Sleeps `seconds`; writes `name`, its start and end (ns) to its one file; returns its pid."""
    start = time.monotonic_ns()
    time.sleep(seconds)
    Path(writes[0]).write_text(f"{name} {start} {time.monotonic_ns()}\n", encoding="utf-8")
    return os.getpid()


def content(text: str, *, writes) -> int:
    """Its file holds `text`, the same bytes wherever it runs."""
    Path(writes[0]).write_text(text, encoding="utf-8")
    return os.getpid()


def paged(pages: int, seconds: float, *, writes) -> int:
    """A view of `pages` pages, each said as it is drawn."""
    from painter.draw import ticks
    for _ in range(pages):
        time.sleep(seconds)
        ticks.page()
    Path(writes[0]).write_text("drawn", encoding="utf-8")
    return os.getpid()


def pid(seconds: float = 0.0) -> int:
    time.sleep(seconds)
    return os.getpid()


def environ(name: str) -> str | None:
    """The job's view of an environment variable; then it sets one, which the next job must not see."""
    seen = os.environ.get(name)
    os.environ["DRAW_JOBS_LEFT"] = "left"
    return seen


def left() -> str | None:
    return os.environ.get("DRAW_JOBS_LEFT")


def fails(why: str) -> None:
    raise ValueError(why)


def dies(code: int, seconds: float = 0.0) -> None:
    time.sleep(seconds)
    os._exit(code)


def forgets(*, writes) -> None:
    """Writes nothing of what it said it would."""


def scribbles(seconds: float, *, writes) -> int:
    """Writes its file again and again for `seconds`, opening it anew each time, as a slow drawing would."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        Path(writes[0]).write_text(f"{time.monotonic_ns()}\n", encoding="utf-8")
        time.sleep(0.02)
    return os.getpid()
