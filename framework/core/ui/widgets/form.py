"""A command's form (round 68; design 34 § The command pages): its line, which is the truth, and chips and a field that
edit it. All of it is made from the parser's own arguments (`core.ui.commands`), so no command has a form of its own."""

from __future__ import annotations

import shlex

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.widgets import Input, Static

from core.ui import commands
from core.ui import formatting as fmt
from core.ui.commands import Arg, Command, Line
from core.ui.widgets.chips import Chip, Chips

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

    def __init__(self, command: Command, *, frequent: tuple[str, ...] = (), acts: tuple[Chip, ...] = (Chip("run", "RUN", tone="go"),),
                 helped: bool = True, id: str | None = None):
        super().__init__(id=id, classes="form card pad")
        self.command, self.frequent, self.acts, self.helped = command, frequent, acts, helped
        self.line = Line(command)
        self.wrong = ""                                # why the text is no line of the command
        self.more = False
        self.field: tuple[str, str] | None = None      # ('flag', '--points'), ('word', '0') or ('set', 'errand.events')
        self.note = ""                                 # the page's own words under the form, markup

    def compose(self) -> ComposeResult:
        if self.helped:
            yield Static(classes="help", markup=False)
        with Horizontal(classes="lineRow"):
            yield Input(classes="line", compact=True, select_on_focus=False)
            yield Chips([("", list(self.acts))], classes="acts")
        yield Chips(classes="args", apart=1)
        with Horizontal(classes="fieldRow"):
            yield Static(classes="fieldName", markup=False)
            yield Input(classes="field", compact=True)
        yield Chips(classes="choices")
        yield Static(classes="said")

    def on_mount(self) -> None:
        self.set_line(self.line)

    # ── the line ──

    def set_command(self, command: Command, text: str = "") -> None:
        """Another command's form; `text`: its line as it was left."""
        self.command, self.field, self.more, self.note = command, None, False, ""
        self.line, self.wrong = Line(command), ""
        if text:
            self.read(text)
        self.write(text or commands.compose(self.line))
        self.draw()

    def set_line(self, line: Line, tell: bool = True) -> None:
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
        """Run the line as it reads, unless it is no line or lacks an argument."""
        if self.wrong:
            return self.draw()
        if (missing := self.line.missing()) is not None:
            self.open_field("word", str(self.command.positionals.index(missing)))
            self.query_one(".said", Static).update(f"[$error]it needs {_a(missing.tag)}[/]")
            return
        self.post_message(self.Ran(self, key))

    # ── the chips ──

    def draw(self) -> None:
        if self.helped:
            self.query_one(".help", Static).update(self.command.help)
        words = [Chip(f"word:{n}", f"{arg.tag.lower()} {self._short(' '.join(self.words_of(n))) or ('?' if arg.required else '…')}",
                      on=bool(self.words_of(n))) for n, arg in enumerate(self.command.positionals)]
        shown = [a for a in self.command.options if self.more or not self.frequent or a.flag in self.frequent
                 or self.line.has(a.flag)]
        order = {flag: n for n, flag in enumerate(self.frequent)}
        shown.sort(key=lambda a: order.get(a.flag, len(order)))
        flags = [Chip(f"flag:{a.flag}", self._label(a), on=self.line.has(a.flag)) for a in shown]
        if self.frequent and len(self.frequent) < len(self.command.options):
            flags.append(Chip(MORE, "less" if self.more else "more ▾", tone="quiet"))
        self.query_one(".args", Chips).show(*[("", group) for group in (words, flags) if group])
        self.query_one(".args").display = bool(words or flags)
        self.query_one(".fieldRow").display = self.field is not None
        self.query_one(".choices").display = bool(self.field and self.query_one(".choices", Chips).all)
        said = f"[$error]{fmt.esc(self.wrong)}[/]" if self.wrong else self.note
        if not self.wrong and self.line.unknown:
            said = f"[$warning]heimdall {self.command.name} has no {fmt.esc(' '.join(self.line.unknown))}[/]"
        if self.field and not self.wrong:
            said = self._about()
        self.query_one(".said", Static).update(said)
        self.query_one(".said").display = bool(said)

    def words_of(self, n: int) -> list[str]:
        """The words given for the positional `n` (the last takes what is left when it takes several)."""
        arg = self.command.positionals[n]
        return self.line.words[n:] if arg.many else self.line.words[n:n + 1]

    def _label(self, arg: Arg) -> str:
        name = "set" if arg.flag == "-D" else arg.flag.lstrip("-")
        if not arg.takes or not self.line.has(arg.flag):
            return name
        return f"{name} {self._short(' '.join(self.line.values(arg.flag)))}"

    @staticmethod
    def _short(text: str) -> str:
        return text if len(text) <= SHOWN else "…" + text[1 - SHOWN:]

    @on(Chips.Pressed, ".acts")
    def _act(self, event: Chips.Pressed) -> None:
        event.stop()
        self.run_it(event.key)

    @on(Chips.Pressed, ".args")
    def _arg(self, event: Chips.Pressed) -> None:
        event.stop()
        self.press(event.key)

    def press(self, key: str) -> None:
        if key == MORE:
            self.more = not self.more
            return self.draw()
        what, _, name = key.partition(":")
        if what == "flag" and not self.command.option(name).takes:
            return self.set_line(self.line.toggled(name))
        if self.field == (what, name):
            return self.close_field()
        self.open_field(what, name)

    # ── the field: one argument's value ──

    def open_field(self, what: str, name: str, value: str | None = None) -> None:
        self.field = (what, name)
        given = value if value is not None else " ".join(self.words_of(int(name))) if what == "word" else \
            shlex.join(self.line.values(name)) if self.command.option(name) and self.command.option(name).many \
            else " ".join(self.line.values(name)) if what == "flag" else self.line.sets().get(name, "")
        arg = self.asked()
        choices = arg.choices if arg else ()
        self.query_one(".choices", Chips).show(("", [Chip(c, c, on=c == given) for c in choices]))
        self.query_one(".fieldName", Static).update(name if what == "set" else (arg.flag or arg.tag.lower()))
        field = self.query_one(".field", Input)
        with self.prevent(Input.Changed):
            field.value = given
        field.placeholder = "" if what == "set" else arg.default or arg.word
        self.draw()
        self.query_one(".choices").focus() if choices else field.focus()
        self.post_message(self.Changed(self))

    def asked(self) -> Arg | None:
        """The argument whose value the field has."""
        if self.field is None or self.field[0] == "set":
            return None
        return self.command.option(self.field[1]) if self.field[0] == "flag" else self.command.positionals[int(self.field[1])]

    def _about(self) -> str:
        arg = self.asked()
        about = arg.help if arg else "enter sets it with -D; empty takes it away"
        return fmt.muted(about) if about else ""

    def close_field(self) -> None:
        self.field = None
        self.draw()
        self.query_one(".args").focus()
        self.post_message(self.Changed(self))

    def give(self, value: str) -> None:
        """The field's value into the line."""
        what, name = self.field
        line = self.line.with_value(name, value) if what == "flag" else \
            self.line.with_set(name, value or None) if what == "set" else \
            self.line.with_words(int(name), commands.split(value)) if self.command.positionals[int(name)].many else \
            self.line.with_word(int(name), value.strip())
        self.field = None
        self.set_line(line)
        self.query_one(".args").focus()

    @on(Input.Submitted, ".field")
    def _given(self, event: Input.Submitted) -> None:
        event.stop()
        self.give(event.value)

    @on(Input.Changed, ".field")
    def _typing(self, event: Input.Changed) -> None:
        event.stop()

    @on(Chips.Pressed, ".choices")
    def _chose(self, event: Chips.Pressed) -> None:
        event.stop()
        self.give("" if event.key in (self.line.values(self.field[1]) if self.field[0] == "flag" else []) else event.key)

    def key_escape(self) -> None:
        if self.field is not None:
            self.close_field()
        else:
            self.screen.set_focus(None)

    # ── what a picker fills ──

    def target(self) -> Arg | None:
        """The argument a picker serves: the field's, else the first missing, else the last with a kind."""
        if (arg := self.asked()) is not None:
            return arg
        if (arg := self.line.missing()) is not None:
            return arg
        kinds = [a for a in self.command.positionals if a.kind or a.choices]
        empty = [a for a in kinds if not self.words_of(self.command.positionals.index(a))]
        return empty[0] if empty else kinds[-1] if kinds else None

    def given(self) -> set[str]:
        arg = self.target()
        if arg is None:
            return set()
        return set(self.line.values(arg.flag) if arg.flag else self.words_of(self.command.positionals.index(arg)))

    def fill(self, value: str) -> None:
        """The picker's choice into its argument; one of several is added, or taken away when given."""
        arg = self.target()
        if arg is None:
            return
        self.field = None
        if arg.flag:
            return self.set_line(self.line.with_value(arg.flag, value))
        at = self.command.positionals.index(arg)
        if arg.many:
            words = self.words_of(at)
            return self.set_line(self.line.with_words(at, [w for w in words if w != value] if value in words else [*words, value]))
        self.set_line(self.line.with_word(at, value))


def _a(tag: str) -> str:
    word = "Run" if tag == "RUN" else tag.lower()
    return f"{'an' if word[:1] in 'aeio' else 'a'} {word}"
