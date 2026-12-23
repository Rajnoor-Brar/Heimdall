"""The Run page (round 68; design 34 · 01 § Run): the line, the errands as a tree, and the chosen errand's card with its
configurations and settings. Each edits the line, and the line typed moves them."""

from __future__ import annotations

import textwrap
from functools import partial

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, VerticalScroll

from core.primitives import paths
from core.primitives.errors import HeimdallError
from core.ui import commands, errand_facts
from core.ui import formatting as fmt
from core.ui.commands import Command, Line
from core.ui.errand_facts import ErrandFacts
from core.ui.widgets.chips import Chip
from core.ui.widgets.form import Form
from core.ui.widgets.picker import Choice, Picker
from core.ui.widgets.rows import Rows
from core.ui.widgets.text import Text

FREQUENT = ("-D", "--points", "--stages", "--with", "--rerun", "--keep", "--mark", "--log-intensity", "--log-packaging")
#: Flags that make `run` say something and launch nothing.
SAYS = ("--plan", "--why", "--show-config", "--card")
ANOTHER = "+"


#: The flags whose meaning a launch's question says again: what they do to a Run that is there.
TOLD = ("--overwrite", "--new-serial", "--rerun")


class Configurations(Rows):
    """An errand's configurations, those the line runs marked, each with its points."""
    def draw(self, facts: ErrandFacts | None) -> None:
        given = facts.configurations if facts else []
        lines, owners = [], []
        width, room = max(self.content_size.width - 2, 20), max(self.parent.size.height, 9)
        said = {key: wrap(about, width) for key, about, _ in given}
        if sum(2 + len(s) for s in said.values()) - 1 > room:
            said = {key: [about] if about else [] for key, about, _ in given}
        if 3 * len(given) > room:                      # a line each, when two and a blank would hide most of them
            wide = min(24, max(len(key) for key, *_ in given))
            for key, about, plain in given:
                on = key in facts.runs
                name = f"[bold $primary]● {fmt.esc(f'{key:<{wide}}')}[/]" if on else f"○ {fmt.esc(f'{key:<{wide}}')}"
                lines.append(f"{name}  " + fmt.muted((f"{_points(facts, key)} · " if on else "") + about))
                owners.append(key)
            given = []
        for n, (key, about, plain) in enumerate(given):
            on = key in facts.runs or bool(facts.record)
            if n:
                lines.append("")
                owners.append(None)
            lines.append(f"[bold $primary]● {fmt.esc(key)}[/]   {fmt.muted('' if facts.record else _points(facts, key))}" if on else
                         f"○ {fmt.esc(key)}" + (fmt.muted("   what a plain run runs") if plain else ""))
            owners.append(key)
            lines += ["  " + fmt.muted(line) for line in said[key]]
            owners += [key] * len(said[key])
        self.show(lines or [fmt.muted("choose an errand")], owners or None)
        if facts and facts.chosen in self.items and not self.has_focus:
            self.cursor = facts.chosen

    def on_resize(self) -> None:
        self.draw(self.screen.query_one(RunPage).facts)

    def leave(self, by: int) -> None:
        if by > 0:
            self.screen.query_one(Options).focus()


class Options(Rows):
    """The chosen configuration's settings; an item is the key `-D` sets."""
    def draw(self, facts: ErrandFacts | None) -> None:
        lines, owners = [], []
        given = facts.settings if facts else []
        wide = max([len(s.value) for s in given if len(s.value) <= 24], default=0)
        room = max(self.content_size.width - 10, 8)
        origins = wide + 2 + max([len(s.origin) for s in given], default=0) <= room      # else the values alone
        for s in given:
            value = f"[bold $primary]{fmt.esc(s.value)}[/]" if s.origin == "-D" else fmt.esc(s.value)
            where = f"the file: {s.files}" if s.files else "" if s.origin == "-D" else s.origin
            if len(s.value) > wide and len(s.value) + 2 + len(where) > room:            # a long one over lines of its own
                parts = wrap(s.value, room)
                lines += [f"{fmt.muted(f'{s.name if n == 0 else str():<9}')} "
                          + (f"[bold $primary]{fmt.esc(part)}[/]" if s.origin == "-D" else fmt.esc(part)) for n, part in enumerate(parts)]
                owners += [s.key] * len(parts)
                continue
            lines.append(f"{fmt.muted(f'{s.name:<9}')} {value}" + (f"{' ' * max(1, wide - len(s.value) + 2)}{fmt.muted(where)}" if origins else ""))
            owners.append(s.key)
        self.show([*lines, fmt.muted("+ another key …")] if lines else [""], [*owners, ANOTHER] if lines else None)

    def on_resize(self) -> None:
        self.draw(self.screen.query_one(RunPage).facts)

    def leave(self, by: int) -> None:
        if by < 0:
            self.screen.query_one(Configurations).focus()


def wrap(text: str, width: int) -> list[str]:
    return textwrap.wrap(text, width, break_on_hyphens=False)


def _points(facts: ErrandFacts, key: str) -> str:
    n, every = facts.runs.get(key, 0), facts.every if key == facts.chosen else 0
    return f"{n:,} of {every:,} points" if every > n else f"{n:,} point{'' if n == 1 else 's'}"


def what_runs(facts: ErrandFacts) -> str:
    """What the line runs, in a few words: `pdf · 4 points`, `13 configurations · 57 points`."""
    if len(facts.runs) == 1:
        (key,) = facts.runs
        return f"{key} · {_points(facts, key)}"
    total = sum(facts.runs.values())
    return f"{len(facts.runs)} configurations · {total:,} point{'' if total == 1 else 's'}"


def facts_of(line: Line) -> ErrandFacts:
    """The line's errand as `heimdall run` would read it now."""
    try:
        return errand_facts.read(line.words[0], line.words[1] if len(line.words) > 1 else None, line.values("-D"),
                                 next(iter(line.values("--points")), None))
    except HeimdallError as error:
        return ErrandFacts(line.words[0], said=error.message)
    except Exception as error:                         # a file that breaks its reader is the user's to see
        return ErrandFacts(line.words[0], said=str(error))


class RunPage(Vertical):
    KEYS = (("↑↓", "choose"), ("enter", "take it"), ("/", "find"), ("p", "plan"), ("r", "RUN"), ("e", "the line"))
    BINDINGS = [Binding("p", "do('plan')", "plan"), Binding("r", "do('run')", "RUN"), Binding("e", "line", "the line"),
                Binding("slash", "find", "find"), Binding("y", "copy", "copy the line"), Binding("left", "beside(-1)", show=False), Binding("right", "beside(1)", show=False)]

    def __init__(self, command: Command):
        super().__init__(id="p-run", classes="page")
        self.command = command
        self.facts: ErrandFacts | None = None
        self.names: list[tuple[str, int, str]] = []
        self.files: tuple | None = None                # the errand files as they were read
        self.counting = False                          # a launch is being counted, to ask about it

    def compose(self) -> ComposeResult:
        yield Form(self.command, frequent=FREQUENT, acts=(Chip("plan", "Plan"), Chip("run", "RUN", tone="go")), page=True)
        with Vertical(classes="halves"):
            yield Picker("Errands", id="errands", classes="left")
            with VerticalScroll(classes="right", can_focus=False):
                with Vertical(id="configurations", classes="card"):
                    yield Text("Configurations", classes="title", markup=False)
                    with VerticalScroll(classes="inside", can_focus=False):
                        yield Configurations()
                with Vertical(id="options", classes="card"):
                    yield Text("Options", classes="title", markup=False)
                    yield Options()

    @property
    def form(self) -> Form:
        return self.query_one(Form)

    def on_mount(self) -> None:
        self.draw_card(None)
        self.load()

    # ── the errands ──

    def load(self) -> None:
        if paths.find_work() is None:
            self.query_one(Picker).show("Errands", [], said="this folder is in no work dir\npress W to go to one, or `heimdall setup <dir>` makes one")
            return
        self.query_one(Picker).show("Errands", [], said="reading configs/ …")
        self.run_worker(self._load, thread=True, group="errands", exclusive=True, exit_on_error=False)

    def _load(self) -> None:
        try:
            self.files = errand_facts.state_of_files()  # before they are read: one written meanwhile is read again
            names, wrong = errand_facts.errands(), ""
        except Exception as error:                     # said on the page: a file that breaks the reader is the user's to see
            names, wrong = [], str(error)
        self.app.call_from_thread(self.loaded, names, wrong)

    def look(self) -> None:
        """The errand files again, where one was written, made or taken away since: what is shown is what would run."""
        if self.files is not None and paths.find_work() is not None:
            self.run_worker(self._look, thread=True, group="errands", exclusive=True, exit_on_error=False)

    def _look(self) -> None:
        if errand_facts.state_of_files() != self.files:
            self._load()
            self.app.call_from_thread(self.read)

    def loaded(self, names: list[tuple[str, int, str]], wrong: str = "") -> None:
        self.names = names
        self.draw_errands(wrong)
        self.app.draw_frame()
        if names and not self.form.line.words:
            name = next((n for n, _, bad in names if not bad), names[0][0])
            self.query_one(Picker).rows.cursor = name
            self.choose(name)

    def draw_errands(self, wrong: str = "") -> None:
        notes = {name: f"[$error]does not load[/]" if bad else fmt.muted(str(n)) for name, n, bad in self.names}
        chosen = "/".join(self.form.line.words[0].removesuffix(".toml").removeprefix("configs/").split("/")[:2]) if self.form.line.words else ""
        self.query_one(Picker).show(f"Errands · {len(self.names)}" if self.names else "Errands",
                                    [Choice(name, notes[name], short="[$error]![/]" if bad else " ") for name, _, bad in self.names], on={chosen}, tree=True,
                                    said=wrong or "no errand file in configs/")

    @on(Picker.Chosen, "#errands")
    def _errand(self, event: Picker.Chosen) -> None:
        event.stop()
        self.choose(event.value)
        if self.screen.has_class("low"):
            self.show_card(True)
        self.query_one(Configurations).focus(scroll_visible=False)

    def choose(self, name: str) -> None:
        """An errand: its name on the line. What was said of another (its configuration, `-D`, `--points`) goes."""
        line = self.form.line
        if line.words[:1] != [name]:
            line = line.without("-D", "--points")
            line.words = [name]
        self.form.set_line(line)

    # ── the card ──

    def read(self) -> None:
        """The line's errand as its `-D` leave it, read beside the page."""
        line = self.form.line
        if self.form.wrong:
            return
        if not line.words:
            self.facts, self.form.note = None, ""
            return self.draw_card(None)
        self.run_worker(lambda: self.app.call_from_thread(self.have_read, line, facts_of(line)),
                        thread=True, group="errand", exclusive=True, exit_on_error=False)

    def have_read(self, line: Line, facts: ErrandFacts) -> None:
        if commands.compose(line) != commands.compose(self.form.line):
            return                                     # the line is another by now: its own answer comes
        self.facts = facts
        self.draw_card(facts)
        self.form.note = f"[$error]{fmt.esc(facts.said)}[/]" if facts.said else self.points_said(facts)
        self.form.draw()

    def draw_card(self, facts: ErrandFacts | None) -> None:
        said = "" if not facts else f"{facts.name} · {len(facts.configurations)}" + (
            f", {'all' if len(facts.runs) == len(facts.configurations) else len(facts.runs)} run" if len(facts.runs) > 1 else "")
        self.query_one("#configurations .title", Text).update(said or "Configurations")
        self.query_one("#options .title", Text).update(f"Options of {facts.chosen}" if facts and facts.chosen else "Options")
        self.query_one("#options").display = bool(facts and facts.settings)
        self.query_one(Configurations).draw(facts)
        self.query_one(Options).draw(facts)

    def points_said(self, facts: ErrandFacts) -> str:
        if facts.record:
            now = next((f.line for f in (self.app.found.facts if self.app.found else []) if f.entry.aer == facts.record and not f.title), "")
            return f"{fmt.muted(f'takes up {fmt.esc(facts.record)}: what is complete in it is not run again.')}" + (f"  Now: {now}" if now else "")
        if not facts.runs:
            return ""
        if len(facts.runs) > 1:
            return fmt.muted(f"{what_runs(facts)}: a configuration chosen runs alone")
        names = facts.points if len(facts.points) <= 3 else [*facts.points[:2], "…", facts.points[-1]]
        return fmt.muted(f"{what_runs(facts)}: {', '.join(names).replace(', …,', ' …')}")

    @on(Form.Changed)
    def _changed(self, event: Form.Changed) -> None:
        event.stop()
        if self.names:
            self.draw_errands()
        self.read()

    @on(Rows.Chosen)
    def _chosen(self, event: Rows.Chosen) -> None:
        event.stop()
        name = event.item
        if isinstance(event.rows, Configurations):     # the one on the line comes off it: what a plain run runs, again
            if self.facts is None or not self.facts.record:
                self.form.set_line(self.form.line.with_word(1, "" if self.form.line.words[1:2] == [name] else name))
        elif name == ANOTHER:
            self.app.pick("Which key?", [Choice(k, fmt.muted(doc), k) for k, doc in errand_facts.keys()],
                          self.form.set_key)
        else:
            self.form.set_key(name)

    @on(Form.Asked)
    def _asked(self, event: Form.Asked) -> None:
        """The errand's or the configuration's chip: to where it is chosen."""
        event.stop()
        self.show_card(event.n > 0)
        (self.query_one(Configurations) if event.n else self.query_one(Picker).rows).focus()

    def action_beside(self, by: int) -> None:
        """From one of the three lists to the one beside it."""
        lists = [self.query_one(Picker).rows, self.query_one(Configurations), self.query_one(Options)]
        if self.screen.focused in lists and 0 <= (to := lists.index(self.screen.focused) + by) < len(lists):
            lists[to].focus()

    def show_card(self, on: bool) -> None:
        """In a low and narrow window the card opens over the tree."""
        self.set_class(on, "carded")

    def back(self) -> bool:
        """What is open in the page, closed; False when nothing is."""
        over = self.has_class("carded") and self.screen.has_class("low") and self.screen.has_class("narrow")     # the card, over the tree
        if self.query_one(Picker).unfind():
            return True
        if not over and not self.form.leave():
            return False
        self.show_card(False)
        self.home()
        return True

    # ── running ──

    def action_do(self, key: str) -> None:
        self.form.run_it(key)

    def action_line(self) -> None:
        self.form.query_one(".line").focus()

    def action_find(self) -> None:
        self.show_card(False)
        self.query_one(Picker).action_find()

    @on(Form.Ran)
    def _ran(self, event: Form.Ran) -> None:
        event.stop()
        line = self.form.line
        if event.key == "plan" or any(line.has(f) for f in SAYS):
            return self.app.say_plan(line)
        self.ask_launch(line)

    def ask_launch(self, line: Line) -> None:
        """A launch is asked about, with what it runs, read now and not when it was last drawn."""
        if not self.counting:
            self.counting = True
            self.run_worker(lambda: self.app.call_from_thread(self.counted, line, facts_of(line)), thread=True, group="launch", exit_on_error=False)

    def counted(self, line: Line, facts: ErrandFacts) -> None:
        self.counting = False
        about = [f"[$error]{fmt.esc(facts.said)}[/]"] if facts.said else []
        about += [f"[bold]{fmt.esc(what_runs(facts))}[/]"] if facts.runs else ["What is complete in it is not run again."] if facts.record else []
        if len(facts.runs) > 1:
            about.append(fmt.muted(fmt.esc(", ".join(facts.runs))))
        work = paths.find_work()
        about += ["", fmt.muted(f"in {fmt.home(work)}") if work else ""]
        about += [f"[bold]{flag}[/] {fmt.muted(fmt.esc(self.command.option(flag).help))}" for flag in TOLD if line.has(flag)]
        about += [fmt.muted(f"$ {fmt.esc(commands.compose(line))}")]
        self.app.confirm(f"Launch {line.words[0] if line.words else ''}?", "Launch", partial(self.app.launch, line), about="\n".join(about),
                         danger=bool(facts.said) or line.has("--overwrite"))

    def action_copy(self) -> None:
        self.app.copy(self.form.text, "the line")

    def enter(self) -> None:
        self.look()
        self.home()

    def home(self) -> None:
        self.query_one(Picker).rows.focus(scroll_visible=False)

    def give(self, line: Line) -> None:
        """A line from another page (Run again)."""
        self.form.set_line(line)
