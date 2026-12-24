"""A drawing job's pages, said as each is drawn: a view is one job of up to hundreds of pages, and a pass that counts
jobs alone says nothing until it ends.

A job calls `page()` after each page it writes. Who hears it is the pool's (`heard_by`): in the parent's own process a
function, called at once; in a worker a file of the job's, a byte added a page, whose size the parent reads. Nobody
hears a job drawn outside a pass."""

from __future__ import annotations

import contextlib
from pathlib import Path
from typing import Callable

_HEARD: Callable[[], None] | Path | None = None


def page() -> None:
    """One more page of this job is drawn."""
    if isinstance(_HEARD, Path):
        with contextlib.suppress(OSError):             # a count lost is no drawing's failure
            with open(_HEARD, "ab") as out:
                out.write(b".")
    elif _HEARD is not None:
        _HEARD()


@contextlib.contextmanager
def heard_by(who: Callable[[], None] | Path | None):
    """The pages a job in the body draws, heard by `who`."""
    global _HEARD
    before, _HEARD = _HEARD, who
    try:
        yield
    finally:
        _HEARD = before
