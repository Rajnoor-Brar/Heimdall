"""Which of its views a command shows (rank 9, round 67.1): `plain` lines, a `dashboard` (Rich, in the terminal) or
the `console` (the app). `heimdall -p|-d|-c <command>` asks for one (`groups.view_of`, kept here by `asked`); off a
terminal it is plain, unless the dashboard was asked for by name. The command says its own default."""

from __future__ import annotations

import contextlib
import os
import sys

_ASKED: str | None = None


def ask(view: str | None) -> None:
    """The view asked for on this command line; None: none was."""
    global _ASKED
    _ASKED = view


def asked() -> str | None:
    return _ASKED


@contextlib.contextmanager
def asking(view: str | None):
    """`ask`, for a while."""
    before = _ASKED
    ask(view)
    try:
        yield
    finally:
        ask(before)


def on_terminal() -> bool:
    return bool(sys.stdin and sys.stdin.isatty() and sys.stdout.isatty() and os.environ.get("TERM") != "dumb")


def view(default: str = "dashboard", *, live: bool = False) -> str:
    """The view to show: the one asked for, else `default`; plain off a terminal. A `live` one is never drawn off a
    terminal: it moves the cursor."""
    if _ASKED == "plain":
        return "plain"
    if not on_terminal():
        return "dashboard" if _ASKED == "dashboard" and not live else "plain"
    return _ASKED or default
