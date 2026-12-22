"""Lines of markup, each made only when it is seen (round 68): the base of a foreman's card, the points, the log and
every list to pick from. A line belongs to an item (its owner) or to none; the arrows and a click move the cursor over
the items, `enter` chooses one. A refresh of thousands of lines costs the lines in view."""

from __future__ import annotations

from collections.abc import Hashable

from textual import events
from textual.binding import Binding
from textual.content import Content
from textual.geometry import Region, Size
from textual.message import Message
from textual.strip import Strip
from textual.visual import Visual
from textual.widget import Widget

#: A line drawn as a rule across the widget.
RULE = "\0rule"


class Rows(Widget, can_focus=True):
    COMPONENT_CLASSES = {"rows--on"}
    BINDINGS = [Binding("up", "move(-1)", show=False), Binding("down", "move(1)", show=False),
                Binding("pageup", "move(-10)", show=False), Binding("pagedown", "move(10)", show=False),
                Binding("home", "end(0)", show=False), Binding("end", "end(-1)", show=False),
                Binding("enter", "choose", show=False)]

    class Moved(Message):
        def __init__(self, rows: "Rows"):
            super().__init__()
            self.rows, self.item = rows, rows.cursor

        @property
        def control(self) -> "Rows":
            return self.rows

    class Chosen(Moved):
        pass

    def __init__(self, *, id: str | None = None, classes: str | None = None):
        super().__init__(id=id, classes=classes)
        self.lines: list[str] = []
        self.owners: list[Hashable | None] = []
        self.items: list[Hashable] = []
        self.cursor: Hashable | None = None
        self._made: dict[tuple, Strip] = {}

    def show(self, lines: list[str], owners: list[Hashable | None] | None = None) -> None:
        """The lines, and whose each is. The cursor stays on its item while that is still there."""
        owners = owners or [None] * len(lines)
        if lines == self.lines and owners == self.owners:
            return
        grown = len(lines) != len(self.lines)
        self.lines, self.owners = lines, owners
        self.items = list(dict.fromkeys(o for o in self.owners if o is not None))
        if self.cursor not in self.items:
            self.cursor = self.first()
        if len(self._made) > 4000:
            self._made.clear()
        self.refresh(layout=grown)

    def first(self) -> Hashable | None:
        """Where the cursor is before anyone moved it."""
        return self.items[0] if self.items else None

    def text(self) -> str:
        """What is written, without its colours (tests, and a copy)."""
        return "\n".join("" if line == RULE else Content.from_markup(line).plain for line in self.lines)

    def get_content_height(self, container: Size, viewport: Size, width: int) -> int:
        return max(1, len(self.lines))

    def notify_style_update(self) -> None:
        super().notify_style_update()
        self._made.clear()

    def lit(self, owner: Hashable | None) -> bool:
        return owner is not None and owner == self.cursor and self.has_focus

    def render_line(self, y: int) -> Strip:
        width = self.content_size.width
        if y >= len(self.lines) or width <= 0:
            return Strip.blank(max(width, 0), self.rich_style)
        line, on = self.lines[y], self.lit(self.owners[y])
        key = (line, on, width, self.app.theme)
        made = self._made.get(key)
        if made is None:
            content = Content.from_markup(f"[$panel]{'─' * width}[/]" if line == RULE else line)
            style = self.get_visual_style("rows--on") if on else self.visual_style
            strips = Visual.to_strips(self, content, width, 1, style, pad=True)
            made = self._made[key] = (strips[0] if strips else Strip.blank(width)).adjust_cell_length(width, style.rich_style)
        return made

    def on_focus(self) -> None:
        self.refresh()

    def on_blur(self) -> None:
        self.refresh()

    def go(self, item: Hashable | None) -> None:
        if item is None or item not in self.items:
            return
        self.cursor = item
        self.refresh()
        self.reveal(item)
        self.post_message(self.Moved(self))

    def reveal(self, item: Hashable) -> None:
        """Scroll whatever holds this so that the item is in view."""
        at = [n for n, owner in enumerate(self.owners) if owner == item]
        if at and self.parent is not None and self.is_attached:
            top = self.virtual_region.y + self.gutter.top + at[0]
            self.parent.scroll_to_region(Region(0, top, 1, len(at)), animate=False, x_axis=False)

    def action_move(self, by: int) -> None:
        if not self.items:
            return self.leave(by)
        at = self.items.index(self.cursor) + by if self.cursor in self.items else 0
        if abs(by) == 1 and not 0 <= at < len(self.items):
            return self.leave(by)
        self.go(self.items[max(0, min(len(self.items) - 1, at))])

    def leave(self, by: int) -> None:
        """An arrow past the first or the last item: a widget that has a neighbour goes to it."""

    def action_end(self, at: int) -> None:
        if self.items:
            self.go(self.items[at])

    def action_choose(self) -> None:
        if self.cursor is not None:
            self.post_message(self.Chosen(self))

    def on_click(self, event: events.Click) -> None:
        at = event.get_content_offset(self)
        if at is None or not 0 <= at.y < len(self.owners) or self.owners[at.y] is None:
            return
        self.focus(scroll_visible=False)
        self.go(self.owners[at.y])
        self.clicked()

    def clicked(self) -> None:
        """A click on an item chooses it."""
        self.action_choose()
