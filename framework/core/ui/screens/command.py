"""A command page (round 68; design 34 · 01 § The command pages): its commands as chips, one form for all, made from the
parser; under it what its next argument may be, and under that what the command says. Each command keeps its line and its
output while the app is open."""

from __future__ import annotations

import shlex
from dataclasses import dataclass, field
from pathlib import Path

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical

from core.primitives import paths
from core.ui import about, commands, errand_facts, sites_facts
from core.ui import formatting as fmt
from core.ui.commands import Arg, Command, Line
from core.ui.runs_facts import work_of
from core.ui.widgets.chips import Chip, Chips
from core.ui.widgets.form import Form
from core.ui.widgets.output import Output, Said
from core.ui.widgets.picker import Choice, Picker

#: A command whose form is long shows these first, the rest under `more`.
FREQUENT = {"draw": ("--plots", "--stats", "--report", "--sets", "--points", "--plan"),
            "show": ("--each", "--all", "--json"),
            "rank": ("--by", "--baseline", "--trim", "--sets", "--detail", "--method", "--json"),
            "setup": ("--assignment", "--git", "--example", "--refresh")}
FILES = ("file", "data_file", "provenance", "recipe", "dir", "errand_file")


@dataclass
class Kept:
    text: str = ""
    said: Said = field(default_factory=Said)
    about: tuple[str, Path] | None = None              # the Run it was opened about, and its work dir


class CommandPage(Vertical):
    KEYS = (("tab", "next part"), ("↑↓", "choose"), ("/", "find"), ("x", "RUN"), ("e", "the line"), ("i", "about"), ("f", "full"), ("y", "copy line"), ("Y", "copy output"))
    BINDINGS = [Binding("x", "do", "RUN"), Binding("e", "line", "the line"), Binding("slash", "find", "find"),
                Binding("y", "copy", "copy the line"), Binding("Y", "copy_said", "copy what it said"), Binding("f", "full", "output full"), Binding("i", "about", "about")]

    def __init__(self, page: str, known: dict[str, Command]):
        super().__init__(id="p-" + page.replace(" ", "-"), classes="page command")
        self.page_name = page
        self.known = {name: known[name] for name in commands.PAGES[page]}
        self.kept = {name: Kept() for name in self.known}
        self.current = next(iter(self.known))
        self.folder = ""                               # where a file is picked from, under the work dir
        self.served_for: tuple | None = None           # what the list to pick from is about

    def compose(self) -> ComposeResult:
        yield Chips(self.tabs(), classes="chips tabs")
        with Vertical(classes="halves"):
            with Vertical(classes="left"):
                yield Form(self.known[self.current], frequent=FREQUENT.get(self.current, ()))
                yield Picker(classes="serve")
            yield Output(about=self.about)

    def about(self, width: int) -> list[tuple[str, str | None]]:
        return about.lines(self.known[self.current], width, self.chosen())

    def chosen(self) -> dict[str, str]:
        """What a line to start from may be about: the Run chosen on the other pages, else the newest."""
        chosen = self.app.selected or next(iter(self.app.found.entries if self.app.found else []), None)
        run = chosen.aer if chosen is not None else ""
        parts = run.split("/")
        return {"run": run, "errand": "/".join(parts[:2]) if len(parts) > 2 else "", "assignment": parts[0]}

    @on(Output.Started)
    def _started(self, event: Output.Started) -> None:
        event.stop()
        self.form.set_line(commands.parse(self.known[self.current], event.text))
        self.remove_class("carded", "full")
        self.form.query_one(".acts").focus()

    def tabs(self) -> list[tuple[str, list[Chip]]]:
        return [("", [Chip(name, name, on=name == self.current, tone="quiet") for name in self.known])]

    @property
    def form(self) -> Form:
        return self.query_one(Form)

    @on(Chips.Pressed, ".tabs")
    def _tab(self, event: Chips.Pressed) -> None:
        event.stop()
        self.open(event.key)

    def open(self, name: str, words: list[str] | None = None, work: Path | None = None, run: bool = False) -> None:
        """`name`'s form as it was left, or about `words`, flags too (a Run chosen elsewhere, in `work`)."""
        self.kept[self.current].text = self.form.text
        self.current = name
        kept = self.kept[name]
        self.query_one(".tabs", Chips).show(*self.tabs())
        self.remove_class("carded", "full")
        self.form.frequent = FREQUENT.get(name, ())
        self.folder = ""
        if words is not None:
            kept.about = next(((word, work) for word in words if work is not None and not word.startswith("-")), None)
        self.form.set_command(self.known[name], kept.text)
        self.form.about = kept.about
        self.query_one(Output).show(kept.said)
        if words is not None:
            self.form.set_line(commands.parse(self.known[name], shlex.join(["heimdall", *self.known[name].words, *words])))
        elif not self.form.line.words:
            self.start_with_the_run()
        self.serve()
        if run:
            self.form.run_it("run")

    def action_about(self) -> None:
        """What the command is for, or what it said; in a low window, where neither is in view, the first."""
        hidden = self.screen.has_class("low") and not self.has_class("carded")
        self.query_one(Output).turn("about" if hidden else "")
        self.add_class("carded")
        if self.query_one(Output).view == "about":     # its arrows and PageDown
            self.call_after_refresh(self.query_one("Output .about").focus)

    def action_full(self) -> None:
        """The output over the whole page, and back."""
        self.toggle_class("full")

    def start_with_the_run(self) -> None:
        """A command about one Run, opened with nothing given: the Run selected on the other pages."""
        chosen, first = self.app.selected, next(iter(self.known[self.current].positionals), None)
        if chosen is not None and first is not None and \
                (first.kind == "shown" or first.required and first.kind in ("record", "deep", "result", "drawing")):
            work = work_of(chosen)
            self.kept[self.current].about = self.form.about = (chosen.aer, work) if work is not None else None
            self.form.set_line(Line(self.known[self.current], [chosen.aer]))

    # ── what the next argument may be ──

    def serve(self) -> None:
        self.form.look()
        arg = self.form.target()
        picker = self.query_one(Picker)
        picker.display = arg is not None
        self.set_class(picker.display, "serving")
        if not picker.display:
            return
        title, given = f"Pick {_a(arg)}", self.form.values()
        if arg.kind in commands.RUN_KINDS:
            self.served_for = None
            return self.serve_runs(picker, title, given)
        about = (self.current, arg, self.folder, self.form.line.words[:1] if arg.kind == "fetched" else None)
        if about != self.served_for:                   # the same thing read again changes nothing until it differs
            self.served_for = about
            picker.wait()
        self.run_worker(lambda: self._serve(arg, title, given), thread=True, group="serve", exclusive=True, exit_on_error=False)

    def serve_runs(self, picker: Picker, title: str, given: set[str]) -> None:
        """This work dir's Runs, their states beside them; another's when the Run given is there."""
        found = self.app.found
        work = self.form.work() or paths.find_work()
        there = [e for e in (found.entries if found else []) if work is None or e.records.parent == work or work_of(e) is None]
        picker.show(title, [Choice(e.aer, fmt.state_note(e.state, e.at), short=fmt.state_dot(e.state)) for e in sorted(there, key=lambda e: e.aer.rsplit("/", 1)[0])],
                    on=given, tree=True, said="no Run in this work dir yet")

    def _serve(self, arg: Arg, title: str, given: set[str]) -> None:
        choices, said = [], "nothing to pick from here: type it"
        try:
            if arg.kind == "errand":
                choices = [Choice(name, fmt.muted(str(n)) if not bad else "[$error]does not load[/]") for name, n, bad in errand_facts.errands()]
            elif arg.kind == "fetched":
                site = (self.form.line.words or [""])[0]
                choices, said = [Choice(run) for run in sites_facts.fetched(site, paths.find_work())], f"nothing is fetched from {site or 'it'} yet: retrieve does"
            elif arg.kind in FILES:
                title, choices = f"{title} · {self.folder or 'the work dir'}", self.files(arg)
                given = {v.rpartition("/")[2] for v in given if v.rpartition("/")[0] == self.folder}
            else:
                typed = self.form.line.words
                found, _ = self.app.candidates(self.current, arg.kind, typed, "")
                choices = [Choice(c, self.note_of(arg, c)) for c in found]
        except Exception as error:                     # a reader that breaks says so, and the field still takes a value
            said = str(error)
        self.app.call_from_thread(self.served, arg, title, choices, given, said)

    def note_of(self, arg: Arg, value: str) -> str:
        if arg.kind != "schema_key":
            return ""
        from core.errand import schema
        return fmt.muted(schema.keys(value.rpartition(".")[0] or "cfg").get(value.rpartition(".")[2], {}).get("doc", ""))

    def files(self, arg: Arg) -> list[Choice]:
        """The folder's own folders, then the files the kind takes, by the completer's own pattern."""
        work = paths.find_work() or Path.cwd()
        here = work / self.folder
        _, directive = self.app.candidates(self.current, arg.kind, [], "")
        pattern = directive.partition(":")[2] or "*"
        pattern = {"errand_file": "*.toml", "recipe": "*.toml", "provenance": "provenance.json"}.get(arg.kind, pattern)
        inside = sorted((p for p in here.iterdir() if not p.name.startswith(".")), key=lambda p: p.name.lower())
        out = [Choice("../", fmt.muted("up"))] if self.folder else []
        out += [Choice("./", fmt.muted("this folder"))] if arg.kind == "dir" else []
        out += [Choice(p.name + "/", fmt.muted("folder")) for p in inside if p.is_dir()]
        if arg.kind != "dir":
            names = _patterns(pattern)
            out += [Choice(p.name) for p in inside if p.is_file() and any(p.match(n) for n in names)]
        return out

    def served(self, arg: Arg, title: str, choices: list[Choice], given: set[str], said: str) -> None:
        if self.is_mounted and self.form.target() == arg:
            self.query_one(Picker).show(title, choices, on=given, tree=arg.kind in ("errand", "fetched"), said=said)

    @on(Picker.Chosen)
    def _picked(self, event: Picker.Chosen) -> None:
        event.stop()
        arg, value = self.form.target(), event.value
        if arg is None:
            return
        if arg.kind in FILES:
            if value == "../":
                self.folder = str(Path(self.folder).parent) if "/" in self.folder else ""
                return self.serve()
            if value.endswith("/") and value != "./":
                self.folder = str(Path(self.folder) / value[:-1])
                return self.serve()
            value = str(Path(self.folder) / value)     # from the work dir, where the command runs
            if arg.kind == "errand_file" and value.startswith("configs/"):
                value = value.removeprefix("configs/").removesuffix(".toml")
        self.form.fill(value)

    @on(Form.Changed)
    def _changed(self, event: Form.Changed) -> None:
        event.stop()
        self.kept[self.current].text = self.form.text
        self.serve()

    # ── running ──

    @on(Form.Ran)
    def _ran(self, event: Form.Ran) -> None:
        event.stop()
        kept = self.kept[self.current]
        self.add_class("carded")
        self.call_after_refresh(self.query_one(Output).scroll_visible, animate=False)
        self.query_one(Output).carry_out(self.form.line, self.form.work_now() or paths.find_work(), kept.said)

    def action_do(self) -> None:
        self.form.run_it("run")

    def action_line(self) -> None:
        self.form.query_one(".line").focus()

    def action_find(self) -> None:
        if self.query_one(Picker).display:
            self.query_one(Picker).action_find()

    def action_copy(self) -> None:
        self.app.copy(self.form.text, "the line")

    def action_copy_said(self) -> None:
        self.query_one(Output).action_copy_said()

    def back(self) -> bool:
        """What is open in the page, closed, the last opened first; False when nothing is."""
        over = self.has_class("full") or self.has_class("carded") and self.screen.has_class("low")   # the output, over the form
        self.remove_class("full", "carded")
        if not over:
            if self.query_one(Picker).unfind():
                return True
            if not self.form.leave():
                return False
        self.call_after_refresh(self.home)
        return True

    def enter(self) -> None:
        if not self.form.line.words and not self.form.line.options:
            self.open(self.current)
        self.home()

    def home(self) -> None:
        """The focus on what is first to move in."""
        picker = self.query_one(Picker)
        (picker.rows if picker.display else self.form.query_one(".args")).focus(scroll_visible=False)


def _patterns(pattern: str) -> list[str]:
    """A bash extglob of the completer (`*.@(a|b)`) as plain globs."""
    head, at, rest = pattern.partition("@(")
    if not at:
        return [pattern]
    inner, _, tail = rest.partition(")")
    return [f"{head}{word}{tail}" for word in inner.split("|")]


def _a(arg: Arg) -> str:
    word = {"RUN": "Run"}.get(arg.tag, arg.tag.lower())
    return f"{'an' if word[:1] in 'aeio' else 'a'} {word}"
