"""A command's form (round 68; design 34 § The command pages): its line, which is the truth, and under it a field for each
value and a chip for each flag (`core.ui.given`). A chosen flag stays lit, its field under the chips. All of it is made
from the parser's own arguments (`core.ui.commands`), so no command has a form of its own."""

from __future__ import annotations

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.widgets import Input

from core.ui import commands
from core.ui import formatting as fmt
from core.ui.commands import Arg, Command, Line
from core.ui.given import Given, name_of
from core.ui.widgets.chips import Chip, Chips
from core.ui.widgets.slots import Slot, Slots, label
from core.ui.widgets.text import Text

MORE = "more"
#: A chip shows this much of its value.
SHOWN = 24


class Form(Vertical):
    class Changed(Message):
        """The line is another, or another argument is asked for."""
        def __init__(self, form: "Form"):
            super().__init__()
            self.form = form

    class Ran(Message):
        def __init__(self, form: "Form", key: str):
            super().__init__()
            self.form, self.key = form, key

    class Asked(Message):
        """The chip of the positional `n` was pressed, on a page that has its own place to choose it."""
        def __init__(self, form: "Form", n: int):
            super().__init__()
            self.form, self.n = form, n

    def __init__(self, command: Command, *, frequent: tuple[str, ...] = (), acts: tuple[Chip, ...] = (Chip("run", "RUN", tone="go"),),
                 page: bool = False, id: str | None = None):
        super().__init__(id=id, classes="form card pad")
        self.command, self.frequent, self.acts = command, frequent, acts
        self.page = page                               # the page shows the command's help and chooses its words itself
        self.line = Line(command)
        self.kept: dict[str, Given] = {}               # each command's fields, as they were left
        self.wrong = ""                                # why the text is no line of the command
        self.more = False
        self.at: tuple[str, int] | None = None         # the field one is in, or was last
        self.pointed: Arg | None = None                # the flag whose chip the cursor or the mouse is on
        self.note = ""                                 # the page's own words under the form, markup

    def compose(self) -> ComposeResult:
        if not self.page:
            yield Text(classes="help", markup=False)
        with Horizontal(classes="lineRow"):
            yield Input(classes="line", compact=True, select_on_focus=False)
            yield Chips([("", list(self.acts))], classes="acts")
        yield Slots(classes="slots given")
        for kind, name in (("words", "errand"), ("takes", "options"), ("bare", "flags")):
            with Horizontal(classes=f"group {kind}"):
                yield Text(name, classes="groupName", markup=False)
                yield Chips(classes=f"args {kind}")
            if kind == "takes":
                yield Slots(classes="slots flags")
        yield Text(classes="said")

    def on_mount(self) -> None:
        self.set_line(self.line)

    @property
    def given(self) -> Given:
        return self.kept.setdefault(self.command.name, Given(self.command))

    # ── the line ──

    def set_command(self, command: Command, text: str = "") -> None:
        """Another command's form, its fields as they were left; `text`: its line then."""
        self.command, self.at, self.more, self.note, self.pointed = command, None, False, "", None
        self.line, self.wrong = Line(command), ""
        if text:
            self.read(text)
        self.write(text or commands.compose(self.line))
        self.draw()

    def set_line(self, line: Line, tell: bool = True) -> None:
        """A line from elsewhere: into the fields."""
        self.given.read(line)
        self.take(line, tell)

    def take(self, line: Line, tell: bool = True) -> None:
        self.line, self.wrong = line, ""
        self.write(commands.compose(line))
        self.draw()
        if tell:
            self.post_message(self.Changed(self))

    def write(self, text: str) -> None:
        shown = self.query_one(".line", Input)
        if shown.value != text:
            with self.prevent(Input.Changed):
                shown.value = text
            shown.cursor_position = len(text)

    @property
    def text(self) -> str:
        return self.query_one(".line", Input).value

    def read(self, text: str) -> None:
        try:
            self.line, self.wrong = commands.parse(self.command, text), ""
            self.given.read(self.line)
        except ValueError as error:
            self.wrong = str(error)

    @on(Input.Changed, ".line")
    def _typed(self, event: Input.Changed) -> None:
        event.stop()
        self.read(event.value)
        self.draw()
        self.post_message(self.Changed(self))

    @on(Input.Submitted, ".line")
    def _entered(self, event: Input.Submitted) -> None:
        event.stop()
        self.run_it(self.acts[-1].key)

    def run_it(self, key: str) -> None:
        """Run the line as it reads, unless it is no line or a field that must be filled is not."""
        if self.wrong:
            return self.draw()
        if (wanted := self.given.wants()) is not None:
            arg, at = wanted
            if self.page and not arg.flag:
                self.post_message(self.Asked(self, self.command.positionals.index(arg)))
            else:
                self.enter((name_of(arg), at))
            self.query_one(".said", Text).update(
                f"[$error]{fmt.esc(arg.flag)} has no value: give it one, or press it again to leave it out[/]" if arg.flag else
                f"[$error]it needs {_a(arg.tag)}[/]")
            return
        self.post_message(self.Ran(self, key))

    # ── the chips and the fields ──

    def draw(self) -> None:
        given, command = self.given, self.command
        if not self.page:
            self.query_one(".help", Text).update(command.help)
        words = [Chip(f"word:{n}", f"{arg.tag.lower()} {self._short(' '.join(given.of(arg))) or ('?' if arg.required else '…')}",
                      on=bool(given.of(arg)), tone="flag") for n, arg in enumerate(command.positionals)] if self.page else []
        shown = [a for a in command.options if self.more or not self.frequent or a.flag in self.frequent or a.flag in given.lit]
        order = {flag: n for n, flag in enumerate(self.frequent)}
        shown.sort(key=lambda a: order.get(a.flag, len(order)))
        lit = lambda a: a.flag in given.lit
        groups = {"words": words, "takes": [Chip(f"flag:{a.flag}", f"{label(a)} =", on=lit(a), tone="flag") for a in shown if a.takes],
                  "bare": [Chip(f"flag:{a.flag}", f"{'●' if lit(a) else '○'} {label(a)}", on=lit(a), tone="flag") for a in shown if not a.takes]}
        if self.frequent and len(self.frequent) < len(command.options):
            groups["bare" if groups["bare"] else "takes"].append(Chip(MORE, "less" if self.more else "more ▾", tone="quiet"))
        for kind, chips in groups.items():
            self.query_one(f".group.{kind}").display = bool(chips)
            self.query_one(f".args.{kind}", Chips).show(("", chips))
        self.query_one(".given", Slots).lay([] if self.page else list(command.positionals), given)
        self.query_one(".flags", Slots).lay([a for a in shown if a.takes and a.flag in given.lit], given)
        self.say()

    def say(self) -> None:
        """Why the line is none, else what the chip pointed at or the field one is in is for, else the page's note."""
        said = f"[$error]{fmt.esc(self.wrong)}[/]" if self.wrong else self.note
        if not self.wrong and self.line.unknown:
            said = f"[$warning]heimdall {self.command.name} has no {fmt.esc(' '.join(self.line.unknown))}[/]"
        elif not self.wrong and (arg := self.pointed or (self.asked() if self.has_focus_within else None)) is not None:
            said = about(arg)
        self.query_one(".said", Text).update(said)

    @staticmethod
    def _short(text: str) -> str:
        return text if len(text) <= SHOWN else "…" + text[1 - SHOWN:]

    @on(Chips.Pressed, ".acts")
    def _act(self, event: Chips.Pressed) -> None:
        event.stop()
        self.run_it(event.key)

    @on(Chips.Pointed)
    def _pointed(self, event: Chips.Pointed) -> None:
        event.stop()
        what, _, name = event.key.partition(":")
        pointed = self.command.option(name) if what == "flag" else None
        if pointed != self.pointed:
            self.pointed = pointed
            self.say()

    @on(Chips.Pressed, ".args")
    def _arg(self, event: Chips.Pressed) -> None:
        event.stop()
        self.press(event.key)

    def press(self, key: str) -> None:
        if key == MORE:
            self.more = not self.more
            return self.draw()
        what, _, name = key.partition(":")
        if what == "word":
            self.post_message(self.Asked(self, int(name)))
            return
        arg = self.command.option(name)
        self.given.press(arg)
        self.at = (name, 0) if arg.takes and name in self.given.lit else None
        self.take(self.given.line(self.line))
        if self.at:
            self.enter(self.at)

    def enter(self, key: tuple[str, int]) -> None:
        """Into a field, once it is there."""
        def there() -> None:
            for slots in self.query(Slots):
                if (slot := slots.slot(key)) is not None:
                    slot.enter()
        self.call_after_refresh(there)

    @on(Slot.Told)
    def _told(self, event: Slot.Told) -> None:
        event.stop()
        arg, at = event.slot.arg, event.slot.at
        if event.what == "here":
            if (key := event.slot.key if at >= 0 else None) != self.at:
                self.at = key
                self.say()
                self.post_message(self.Changed(self))
            return
        if event.what == "count":
            self.given.count(arg, int(event.value))
            if event.value == "1":
                self.enter((name_of(arg), len(self.given.shown(arg)) - 1))
            elif arg.flag and not self.given.shown(arg):
                self.query_one(".args.takes").focus()
        else:
            self.given.put(arg, at, event.value)
        self.take(self.given.line(self.line))

    def set_key(self, key: str) -> None:
        """A field for `-D key=…`: the one it has, else a new one."""
        arg = self.command.option("-D")
        if "-D" not in self.given.lit:
            self.given.press(arg)
        fields = self.given.fields["-D"]
        at = next((n for n, v in enumerate(fields) if v.partition("=")[0].strip() == key), None)
        if at is None:
            at = next((n for n, v in enumerate(fields) if not v.strip()), len(fields))
            fields[at:at + 1] = [f"{key}="]
        self.at = ("-D", at)
        self.draw()
        self.enter(self.at)

    def key_down(self) -> None:
        if isinstance(self.screen.focused, Input):     # chips move their own cursor
            self.screen.focus_next()

    def key_up(self) -> None:
        if isinstance(self.screen.focused, Input):
            self.screen.focus_previous()

    def leave(self) -> bool:
        """Out of the field one is in, or of the line; False when one is in none. The page says where the focus goes."""
        inside = isinstance(self.screen.focused, Input) and self.has_focus_within
        if self.at is None and not inside:
            return False
        self.at = None
        self.say()
        self.post_message(self.Changed(self))
        return True

    # ── what a picker fills ──

    def asked(self) -> Arg | None:
        """The argument whose field one is in."""
        if self.at is None:
            return None
        return self.command.option(self.at[0]) or next((a for a in self.command.positionals if a.dest == self.at[0]), None)

    def target(self) -> Arg | None:
        """The argument a picker serves: the field's, else the first that is blank, else the last; of those that have
        something to pick from. So the picker stays while one types in another field."""
        if (arg := self.asked()) is not None and arg.kind:
            return arg
        kinds = [a for a in self.command.positionals if a.kind]
        blank = [a for a in kinds if not self.given.of(a)]
        return blank[0] if blank else kinds[-1] if kinds else None

    def values(self) -> set[str]:
        arg = self.target()
        return set(self.given.of(arg)) if arg is not None else set()

    def fill(self, value: str) -> None:
        """The picker's choice into its field."""
        arg = self.target()
        if arg is None:
            return
        at = self.at[1] if self.at is not None and self.at[0] == name_of(arg) else None
        after = self.given.pick(arg, at, value)
        self.at = (name_of(arg), after) if after is not None else None
        self.take(self.given.line(self.line))


def about(arg: Arg) -> str:
    """What an argument is for, as markup: its name, its own help, its default."""
    name = f"[bold]{fmt.esc(arg.flag or arg.tag.lower())}[/]"
    choices = f" {'Any' if arg.several else 'One'} of {', '.join(arg.choices)}." if arg.choices and arg.choices[-1] not in arg.help else ""
    default = f" By default {arg.default}." if arg.default and "default" not in arg.help else ""
    return f"{name}  " + fmt.muted(f"{arg.help[:1].upper()}{arg.help[1:]}{'' if arg.help.endswith('.') or not arg.help else '.'}{choices}{default}")


def _a(tag: str) -> str:
    word = "Run" if tag == "RUN" else tag.lower()
    return f"{'an' if word[:1] in 'aeio' else 'a'} {word}"
