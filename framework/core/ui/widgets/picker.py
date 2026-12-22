"""What an argument may be, to pick from (round 68; the prototype's errand and Run trees): names with slashes as a
tree, others a line each, a note at the right of each. `/` filters; `enter` or a click picks."""

from __future__ import annotations

from dataclasses import dataclass

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, VerticalScroll
from textual.content import Content
from textual.message import Message
from textual.widgets import Input, Static

from core.ui import formatting as fmt
from core.ui import tree
from core.ui.widgets.rows import Rows


@dataclass(frozen=True)
class Choice:
    value: str
    note: str = ""                                     # markup
    label: str = ""                                    # what is shown in place of the value, outside a tree
    short: str = ""                                    # the note where there is no room for it


class Picker(Vertical):
    BINDINGS = [Binding("slash", "find", "find")]

    class Chosen(Message):
        def __init__(self, picker: "Picker", value: str):
            super().__init__()
            self.picker, self.value = picker, value

        @property
        def control(self) -> "Picker":
            return self.picker

    def __init__(self, title: str = "", *, id: str | None = None, classes: str = ""):
        super().__init__(id=id, classes=f"card picker {classes}".strip())
        self.title_text = title
        self.choices: list[Choice] = []
        self.on: set[str] = set()
        self.as_tree = False
        self.said = ""

    def compose(self) -> ComposeResult:
        yield Static(self.title_text, classes="title", markup=False)
        yield Input(placeholder="find", classes="find", compact=True)
        with VerticalScroll(classes="list", can_focus=False):
            yield Rows()

    @property
    def rows(self) -> Rows:
        return self.query_one(Rows)

    def show(self, title: str, choices: list[Choice], *, on: set[str] = frozenset(), tree: bool = False,
             said: str = "") -> None:
        """The choices; `on`: those given already; `said`: what to read when there is none."""
        fresh = [c.value for c in choices] != [c.value for c in self.choices]
        self.title_text, self.choices, self.on, self.as_tree, self.said = title, choices, set(on), tree, said
        self.draw()
        if fresh and self.children and (given := next((c.value for c in choices if c.value in self.on), None)):
            self.rows.cursor = given
            self.call_after_refresh(self.rows.reveal, given)

    def draw(self) -> None:
        if not self.children:                          # shown before it was made: `on_mount` draws it
            return
        self.query_one(".title", Static).update(self.title_text)
        words = self.query_one(".find", Input).value.lower().split()
        found = [c for c in self.choices if all(w in f"{c.value} {c.label}".lower() for w in words)]
        if words:                                      # a name that begins so comes before one that only has it
            found.sort(key=lambda c: not (c.label or c.value).lower().rpartition("/")[2].startswith(words[-1]))
        if self.as_tree and not words:
            by = {c.value: c for c in found}
            drawn = [(f"[$muted]{fmt.esc(branch)}[/]", label, by[name], len(branch) + len(label))
                     for branch, label, name in tree.rows([c.value for c in found])]
        else:
            drawn = [("", c.label or c.value, c, len(c.label or c.value)) for c in found]
        wide = min(max((n for *_, n in drawn), default=0), 60)
        room = self.rows.content_size.width
        cut = bool(room) and any(c.short and wide + 2 + len(Content.from_markup(c.note).plain) > room for *_, c, _ in drawn)
        lines = [f"{branch}{self.name_of(label, c)}{' ' * (wide - n + 2)}{c.short if cut and c.short else c.note}" for branch, label, c, n in drawn]
        if not lines:
            lines = [fmt.muted(line) for line in ("nothing has that in its name" if words else self.said).split("\n")]
        self.rows.show(lines, [c.value for _, _, c, _ in drawn] or None)

    def name_of(self, label: str, choice: Choice) -> str:
        return f"[bold $primary]{fmt.esc(label)}[/]" if choice.value in self.on else fmt.esc(label)

    def on_mount(self) -> None:
        self.query_one(".find").display = False
        self.draw()

    def on_resize(self) -> None:
        self.draw()

    def action_find(self) -> None:
        find = self.query_one(".find", Input)
        find.display = True
        find.focus()

    def on_input_changed(self, event: Input.Changed) -> None:
        event.stop()
        self.draw()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self.rows.focus()

    def key_escape(self) -> None:
        find = self.query_one(".find", Input)
        if find.display:
            find.value = ""
            find.display = False
            self.rows.focus()

    def on_rows_chosen(self, event: Rows.Chosen) -> None:
        event.stop()
        self.post_message(self.Chosen(self, event.item))

    def on_rows_moved(self, event: Rows.Moved) -> None:
        event.stop()
