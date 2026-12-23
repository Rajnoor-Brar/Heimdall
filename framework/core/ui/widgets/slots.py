"""A form's fields (round 68): one for each value, always there while its argument is asked for. An argument that repeats
has `− N +` over its fields; one with set words has them as chips in place of a field,
each on or off where several may be chosen."""

from __future__ import annotations

from textual import events, on
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.message import Message
from textual.widgets import Input, Static

from core.ui import names
from core.ui.commands import Arg
from core.ui.given import Given, name_of
from core.ui.widgets.chips import Chip, Chips
from core.ui.widgets.text import Text


class Slot(Horizontal):
    """One line: a field (`at` its place), or the count over an argument's fields (`at` -1)."""

    class Told(Message):
        """`what`: 'here' (the focus came), 'typed', 'chose' or 'count'."""
        def __init__(self, slot: "Slot", what: str, value: str = ""):
            super().__init__()
            self.slot, self.what, self.value = slot, what, value

    def __init__(self, arg: Arg, at: int, label: str, value: str):
        super().__init__(classes="slot")
        self.arg, self.at, self.label, self.value = arg, at, label, value
        self.key = (name_of(arg), at)
        self.going = False

    def compose(self) -> ComposeResult:
        yield Static(self.label, classes="slotName", markup=False)
        yield Text(names.dot(names.Place()) if self.named else " ", classes="dot")
        if self.at < 0 or self.arg.choices:
            yield Chips(self.chips(), classes="slotChips")
        else:
            yield Input(self.value, placeholder=hint(self.arg), compact=True, select_on_focus=False)

    @property
    def named(self) -> bool:
        """It takes the name of a Run or an errand: its dot says whether there is one."""
        return self.at >= 0 and self.arg.kind in names.KINDS

    def mark(self, place: names.Place) -> None:
        for dot in self.query(".dot"):
            dot.update(names.dot(place))

    def chips(self) -> list[tuple[str, list[Chip]]]:
        if self.at < 0:
            return [("", [Chip("-1", "−"), Chip("0", self.value, tone="count"), Chip("1", "+")])]
        chosen, mark = self.arg.chosen(self.value), self.arg.several
        words = [*self.arg.choices, *(w for w in chosen if w not in self.arg.choices)]
        return [("", [Chip(c, f"{'●' if c in chosen else '○'} {c}" if mark else c, on=c in chosen, tone="flag") for c in words])]

    def give(self, label: str, value: str) -> None:
        self.label, self.value = label, value
        for chips in self.query(Chips):
            chips.show(*self.chips())
        for box in self.query(Input):
            if box.value != value:
                with self.prevent(Input.Changed):
                    box.value = value
                box.cursor_position = len(value)

    def enter(self) -> None:
        for box in self.query("Input, Chips"):
            box.focus()

    def on_descendant_focus(self, event: events.DescendantFocus) -> None:
        self.post_message(self.Told(self, "here"))

    @on(Input.Changed)
    def _typed(self, event: Input.Changed) -> None:
        event.stop()
        if event.value != self.value:
            self.value = event.value
            self.post_message(self.Told(self, "typed", event.value))

    @on(Input.Submitted)
    def _entered(self, event: Input.Submitted) -> None:
        event.stop()
        self.screen.focus_next()

    @on(Chips.Pressed)
    def _pressed(self, event: Chips.Pressed) -> None:
        event.stop()
        if self.at >= 0:
            self.post_message(self.Told(self, "chose", self.arg.pressed(self.value, event.key)))
        elif event.key != "0":
            self.post_message(self.Told(self, "count", event.key))


class Slots(VerticalScroll, can_focus=False):
    """The fields of some arguments, in their order. A field that stays keeps its focus and its cursor."""

    @property
    def there(self) -> list[Slot]:
        return [s for s in self.query(Slot) if not s.going]

    def lay(self, args: list[Arg], given: Given) -> None:
        wanted = []
        for arg in args:
            fields = given.shown(arg)
            if arg.many and not arg.whole:
                wanted.append((arg, -1, plural(arg), str(len(fields))))
                wanted += [(arg, n, f"  {n + 1}", v) for n, v in enumerate(fields)]
            else:
                wanted += [(arg, n, label(arg), v) for n, v in enumerate(fields)]
        have = {slot.key: slot for slot in self.there}
        keys = [(name_of(arg), at) for arg, at, *_ in wanted]
        for key, slot in have.items():
            if key not in keys or slot.arg != next(a for a, at, *_ in wanted if (name_of(a), at) == key):
                slot.going = True
                slot.remove()
        last: Slot | None = None
        for (arg, at, name, value), key in zip(wanted, keys):
            slot = have.get(key)
            if slot is None or slot.going:
                slot = Slot(arg, at, name, value)
                self.mount(slot, **({"after": last} if last is not None else {"before": 0} if self.children else {}))
            else:
                slot.give(name, value)
            last = slot
        self.display = bool(wanted)

    def slot(self, key: tuple[str, int]) -> Slot | None:
        return next((s for s in self.there if s.key == key), None)


def label(arg: Arg) -> str:
    return "set" if arg.flag == "-D" else arg.flag.lstrip("-").replace("-", "_") or arg.tag.lower()


def plural(arg: Arg) -> str:
    name = label(arg)
    return name if arg.flag or arg.kind is None or name.endswith("s") else name + "s"


def hint(arg: Arg) -> str:
    """What a blank field says: what it takes, and its default."""
    if arg.flag == "-D":
        return "key=value"
    if arg.whole:
        return "the command to run there: runs --10" if arg.help.startswith("with do") else "its own words"
    if arg.kind:
        word = "Run" if arg.tag == "RUN" else arg.tag.lower()
        return f"type or pick {'an' if word[:1] in 'aeio' else 'a'} {word}" + ("" if arg.required or arg.flag else ", or none")
    return arg.default or arg.word.lower()
