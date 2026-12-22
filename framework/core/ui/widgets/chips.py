"""Chips (round 68): words to press, laid out in rows that follow the width, in groups that may share the margin's
rule. One widget whatever their number. The mouse presses one; with the focus, the arrows move and `enter` presses."""

from __future__ import annotations

from dataclasses import dataclass

from textual import events
from textual.binding import Binding
from textual.content import Content
from textual.geometry import Size
from textual.message import Message
from textual.strip import Strip
from textual.visual import Visual
from textual.widget import Widget

from core.ui import formatting as fmt


@dataclass(frozen=True)
class Chip:
    key: str
    label: str
    on: bool = False
    tone: str = ""                                     # '', 'go' (the page's main act), 'danger', 'quiet', 'flag', 'count'


def _style(chip: Chip, lit: bool) -> str:
    """How a chip is drawn; `lit`: under the cursor or the mouse. A flag that is on is blue and stays so, so one that is
    only under the cursor has blue letters, no more."""
    if chip.tone == "count":
        return "bold $foreground"
    if chip.tone == "flag" and (chip.on or lit):
        return f"bold{' underline' if lit else ''} $surface on $primary" if chip.on else "bold $primary on $panel"
    if lit:
        return "bold $surface on $error" if chip.tone == "danger" else "bold $surface on $primary"
    if chip.tone == "go":
        return "bold $surface on $primary"
    if chip.on:
        return "bold $background on $foreground"
    if chip.tone == "danger":
        return "bold $error on $panel"
    return "$muted" if chip.tone == "quiet" else "$foreground on $panel"


class Chips(Widget, can_focus=True):
    BINDINGS = [Binding("left", "step(-1)", show=False), Binding("right", "step(1)", show=False),
                Binding("up", "line(-1)", show=False), Binding("down", "line(1)", show=False),
                Binding("enter,space", "press", show=False)]

    class Pressed(Message):
        def __init__(self, chips: "Chips", key: str):
            super().__init__()
            self.chips, self.key = chips, key

        @property
        def control(self) -> "Chips":
            return self.chips

    class Pointed(Message):
        """The mouse, or with the focus the cursor, is on another chip ('' for none)."""
        def __init__(self, chips: "Chips", key: str):
            super().__init__()
            self.chips, self.key = chips, key

        @property
        def control(self) -> "Chips":
            return self.chips

    def __init__(self, groups: list[tuple[str, list[Chip]]] | None = None, *, margin: bool = False, apart: int = 0,
                 id: str | None = None, classes: str | None = None):
        super().__init__(id=id, classes=classes)
        self.groups, self.margin, self.apart = groups or [], margin, apart
        self.cursor = 0
        self.hover: str | None = None

    @property
    def all(self) -> list[Chip]:
        return [chip for _, chips in self.groups for chip in chips]

    def show(self, *groups: tuple[str, list[Chip]]) -> None:
        if list(groups) == self.groups:
            return
        before = self.shape() if self.is_mounted else None
        self.groups = list(groups)
        self.cursor = max(0, min(self.cursor, len(self.all) - 1))
        self.refresh(layout=before is None or before != self.shape())

    def shape(self) -> tuple:
        """The room it takes: its rows, and how wide it is where that is its own."""
        return len(self.plan(self.content_size.width or 80)), self.styles.is_auto_width and self.get_content_width(self.app.size, self.app.size)

    def plan(self, width: int) -> list[tuple[str | None, list[tuple[int, Chip]]]]:
        """The rows: (the margin's word, or None for a blank row; each chip with where it starts)."""
        out: list[tuple[str | None, list[tuple[int, Chip]]]] = []
        left = fmt.MARGIN + 3 if self.margin else 0
        apart = 0 if self.screen.has_class("short") else self.apart
        for n, (word, chips) in enumerate(self.groups):
            out += [(None, [])] * (apart if n else 0)
            row, x = [], left
            out.append((word, row))
            for chip in chips:
                size = len(chip.label) + 2
                if row and x + size > width:
                    row, x = [], left
                    out.append(("", row))
                row.append((x, chip))
                x += size + 1
        return out

    def get_content_width(self, container: Size, viewport: Size) -> int:
        return sum(len(c.label) + 3 for c in self.all) - 1 + (fmt.MARGIN + 3 if self.margin else 0)

    def get_content_height(self, container: Size, viewport: Size, width: int) -> int:
        return max(1, len(self.plan(width)))

    def render_line(self, y: int) -> Strip:
        width = self.content_size.width
        rows = self.plan(width)
        if y >= len(rows) or width <= 0:
            return Strip.blank(max(width, 0), self.rich_style)
        word, chips = rows[y]
        if word is None:
            word, chips = "", []
        text = fmt.row(word or "", "") if self.margin else ""
        x = fmt.MARGIN + 3 if self.margin else 0
        here = self.all[self.cursor].key if self.has_focus and self.all else None
        for start, chip in chips:
            text += " " * (start - x) + f"[{_style(chip, chip.key in (here, self.hover))}] {fmt.esc(chip.label)} [/]"
            x = start + len(chip.label) + 2
        return Visual.to_strips(self, Content.from_markup(text), width, 1, self.visual_style, pad=True)[0]

    def at(self, x: int, y: int) -> Chip | None:
        rows = self.plan(self.content_size.width)
        if not 0 <= y < len(rows):
            return None
        return next((chip for start, chip in rows[y][1] if start <= x < start + len(chip.label) + 2), None)

    def under(self, event: events.MouseEvent) -> Chip | None:
        offset = event.get_content_offset(self)
        return self.at(offset.x, offset.y) if offset is not None else None

    def on_mouse_move(self, event: events.MouseMove) -> None:
        chip = self.under(event)
        if (key := chip.key if chip else None) != self.hover:
            self.hover = key
            self.point()

    def on_leave(self) -> None:
        self.hover = None
        self.point()

    def on_focus(self) -> None:
        self.point()

    def on_blur(self) -> None:
        self.point()

    def point(self) -> None:
        self.refresh()
        here = self.all[self.cursor].key if self.has_focus and self.all else ""
        self.post_message(self.Pointed(self, self.hover or here))

    def on_click(self, event: events.Click) -> None:
        if (chip := self.under(event)) is not None:
            event.stop()
            self.press(chip.key)

    def press(self, key: str) -> None:
        keys = [c.key for c in self.all]
        if key in keys:
            self.cursor = keys.index(key)
            self.refresh()
            self.post_message(self.Pressed(self, key))

    def action_press(self) -> None:
        if self.all:
            self.press(self.all[self.cursor].key)

    def action_step(self, by: int) -> None:
        self.cursor = max(0, min(len(self.all) - 1, self.cursor + by))
        self.point()

    def action_line(self, by: int) -> None:
        """To the row above or below, the nearest chip; past the last row, out of the widget."""
        rows = [chips for _, chips in self.plan(self.content_size.width) if chips]
        here = next((n for n, r in enumerate(rows) if any(c.key == self.all[self.cursor].key for _, c in r)), 0)
        if not rows or not 0 <= here + by < len(rows):
            return self.leave(by)
        x = next(x for x, c in rows[here] if c.key == self.all[self.cursor].key)
        near = min(rows[here + by], key=lambda pair: abs(pair[0] - x))[1]
        self.cursor = [c.key for c in self.all].index(near.key)
        self.point()

    def leave(self, by: int) -> None:
        self.screen.focus_next() if by > 0 else self.screen.focus_previous()
