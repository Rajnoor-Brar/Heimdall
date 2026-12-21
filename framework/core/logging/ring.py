"""A tool's tail (design 31 03 § Capture, G13 a): its last `[logs] tool_tail` lines, a `\\r`-rewritten line kept at
its last state, as a terminal would show it."""

from __future__ import annotations

import collections


class Ring:
    def __init__(self, size: int):
        self.lines: collections.deque[str] = collections.deque(maxlen=max(int(size), 1))
        self.frame: str | None = None                  # the line a `\r` is rewriting, at its latest state
        self.count = 0                                 # lines kept so far (frames folded)

    def line(self, text: str) -> None:
        """A whole line: it ends the frame before it (a counter's last state is its line's)."""
        self.frame = None
        self.lines.append(text)
        self.count += 1

    def rewrite(self, text: str) -> None:
        """A frame: it replaces the frame before it, never appended."""
        self.frame = text

    def end(self) -> None:
        """The stream's end: a frame left on its line is that line's last state."""
        if self.frame is not None:
            self.line(self.frame)

    def text(self) -> str:
        shown = [*self.lines, *([self.frame] if self.frame is not None else [])]
        return "".join(f"{line}\n" for line in shown)
