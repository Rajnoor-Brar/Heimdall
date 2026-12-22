"""A table drawn by Textual's Line API (round 63 P9b; design 31 · 06 § Large runs): a `ScrollView` whose
`render_line` draws only the rows in view, never a `DataTable` updated cell by cell. `set_rows` compares each row
with the last and refreshes only the lines that changed; `rendered` counts the lines drawn (a test reads it)."""

from __future__ import annotations

from dataclasses import dataclass

from rich.segment import Segment
from rich.style import Style
from textual.geometry import Region, Size
from textual.scroll_view import ScrollView
from textual.strip import Strip


@dataclass(frozen=True)
class Column:
    title: str
    width: int
    right: bool = False


class LineTable(ScrollView, can_focus=True):
    """Columns, a header line, and rows of cells (text); `cursor` the selected row."""

    DEFAULT_CSS = """
    LineTable { height: 1fr; scrollbar-size-vertical: 1; }
    """

    def __init__(self, columns: list[Column], *, id: str | None = None, classes: str | None = None):
        super().__init__(id=id, classes=classes)
        self.columns = columns
        self.rows: list[tuple[str, ...]] = []
        self.muted: list[bool] = []
        self.cursor = 0
        self.rendered = 0

    def _line(self, cells: tuple[str, ...]) -> str:
        out = []
        for column, cell in zip(self.columns, cells):
            text = cell[:column.width]
            out.append(text.rjust(column.width) if column.right else text.ljust(column.width))
        return " ".join(out)

    def set_rows(self, rows: list[tuple[str, ...]], muted: list[bool] | None = None) -> int:
        """New rows; only the lines whose row changed are refreshed. How many were."""
        muted = muted or [False] * len(rows)
        changed = 0
        if len(rows) != len(self.rows):
            self.rows, self.muted = list(rows), list(muted)
            self.virtual_size = Size(self.width_of(), len(rows) + 1)
            self.cursor = min(self.cursor, max(len(rows) - 1, 0))
            self.refresh()
            return len(rows)
        for index, (old, new, was, now) in enumerate(zip(self.rows, rows, self.muted, muted)):
            if old != new or was != now:
                self.rows[index], self.muted[index] = new, now
                self.refresh_row(index)
                changed += 1
        return changed

    def width_of(self) -> int:
        return sum(c.width for c in self.columns) + max(len(self.columns) - 1, 0)

    def refresh_row(self, index: int) -> None:
        y = index + 1 - self.scroll_offset.y
        if 0 <= y < self.size.height:
            self.refresh(Region(0, y, self.size.width, 1))

    def render_line(self, y: int) -> Strip:
        self.rendered += 1
        width = self.size.width
        if y == 0:
            header = self._line(tuple(c.title for c in self.columns))
            return Strip([Segment(header[:width].ljust(width), Style(bold=True))])
        index = y - 1 + self.scroll_offset.y
        if index >= len(self.rows):
            return Strip.blank(width, Style())
        text = self._line(self.rows[index])[self.scroll_offset.x:][:width].ljust(width)
        style = Style(reverse=True) if index == self.cursor and self.has_focus else \
            Style(dim=True) if self.muted[index] else Style()
        return Strip([Segment(text, style)])

    def key_down(self) -> None:
        self.move(1)

    def key_up(self) -> None:
        self.move(-1)

    def move(self, by: int) -> None:
        if not self.rows:
            return
        old, self.cursor = self.cursor, max(0, min(len(self.rows) - 1, self.cursor + by))
        self.refresh_row(old)
        self.refresh_row(self.cursor)
        self.scroll_to_region(Region(0, self.cursor + 1, 1, 1), animate=False)
