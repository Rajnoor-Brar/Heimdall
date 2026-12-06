"""The one error type (rank 0).

Every refusal the runner makes is a `HeimdallError`: a message, *where* it applies (a config key, a file,
a point), and a *hint* saying what to do. `cli` catches it, prints `render()`, and exits 2 before
anything ran (or 1 once points have run). Nothing else prints error text.
"""

from __future__ import annotations

import difflib
from collections.abc import Iterable


_SAID: set[str] = set()


def say_retired(old: str, new: str, where: str = "") -> None:
    """An old name still read, said once a process on stderr: `<old>` is now `<new>`, the old name going on
    2027-01-01, as every alias with that date (groups.now for a command's)."""
    import sys
    if old in _SAID:
        return
    _SAID.add(old)
    print(f"heimdall: {old} is now {new} (the old name is read until 2027-01-01){f'; at {where}' if where else ''}",
          file=sys.stderr)


def say_once(key: str, line: str) -> None:
    """A notice said once a process on stderr, as `heimdall: <line>`: a file read again in the same run says it once."""
    import sys
    if key in _SAID:
        return
    _SAID.add(key)
    print(f"heimdall: {line}", file=sys.stderr)


class HeimdallError(Exception):
    def __init__(self, message: str, *, where: str | None = None, hint: str | None = None):
        super().__init__(message)
        self.message = message
        self.where = where
        self.hint = hint

    def render(self) -> str:
        lines = [f"heimdall: {self.message}"]
        if self.where:
            lines.append(f"  where: {self.where}")
        if self.hint:
            lines.append(f"  hint:  {self.hint}")
        return "\n".join(lines)

    def __str__(self) -> str:
        return self.render()


def did_you_mean(word: str, choices: Iterable[str]) -> str | None:
    """A hint for a misspelt key or name, or None when nothing is close."""
    close = difflib.get_close_matches(word, list(choices), n=3, cutoff=0.6)
    if not close:
        return None
    return "did you mean " + " or ".join(f"'{c}'" for c in close) + "?"
