"""What a command says (round 68; design 34 § How a command runs): its line, its output as it comes, its exit and its
time, and the answers it leaves: `Do it` after a command that only said what it would do, the flags a refusal names."""

from __future__ import annotations

import re
import textwrap
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, VerticalScroll
from textual.message import Message
from textual.widgets import Log

from core.ui import commands
from core.ui import formatting as fmt
from core.ui.child import Child, child
from core.ui.commands import Line
from core.ui.widgets.chips import Chip, Chips
from core.ui.widgets.rows import Rows
from core.ui.widgets.text import Text

STOP = "stop"


@dataclass
class Said:
    """One command's output, kept while the app is open."""
    lines: list[str] = field(default_factory=list)
    foot: str = ""
    answers: list[tuple[str, Line]] = field(default_factory=list)
    child: Child | None = None
    work: Path | None = None
    done: Callable[[Child], None] | None = None


class Output(Vertical):
    BINDINGS = [Binding("y", "copy", "copy the line"), Binding("Y", "copy_said", "copy what it said")]

    class Started(Message):
        """A line of the About was chosen to start from."""
        def __init__(self, text: str):
            super().__init__()
            self.text = text

    def __init__(self, *, id: str | None = None, empty: str = "what the command says appears here",
                 about: Callable[[int], list[tuple[str, str | None]]] | None = None):
        super().__init__(id=id, classes="card output")
        self.empty = empty
        self.about = about                             # the command's own words for a width, shown until it has run
        self.view = "output" if about is None else "about"
        self.said = Said()

    def compose(self) -> ComposeResult:
        if self.about is None:
            yield Text("Output", classes="title", markup=False)
        else:
            yield Chips(classes="views")
            with VerticalScroll(classes="about"):       # its arrows and PageDown
                yield Rows()
        yield Log(classes="lines", max_lines=20000)
        yield Text(classes="foot")
        yield Chips(classes="answers")

    def on_mount(self) -> None:
        self.show(self.said)
        self.set_interval(1.0, self.beat)

    def show(self, said: Said) -> None:
        """Another command's output, as it was left (it goes on being written while its command is at work)."""
        self.said = said
        if self.about is not None:
            self.view = "output" if said.lines else "about"
        log = self.query_one(Log)
        log.clear()
        log.write_lines([row for line in said.lines or [self.empty] for row in self.folded(line)])
        self.draw()

    def draw(self) -> None:
        said, going = self.said, self.said.child is not None and self.said.child.going
        shown = self.view == "output"
        if self.about is not None:
            self.query_one(".views", Chips).show(("", [Chip("about", "About", on=not shown, tone="quiet"), Chip("output", "Output", on=shown, tone="quiet")]))
            self.query_one(".about").display = not shown
            self.explain()
        self.query_one(Log).display = shown
        self.query_one(".foot", Text).update(self.at_work() if going else said.foot if shown else "")
        self.query_one(".foot").display = shown or going
        chips = [Chip(STOP, "Stop it", tone="danger")] if going else \
            [Chip(str(n), label, tone="danger" if commands.deed(line) else "go" if n == 0 else "") for n, (label, line) in enumerate(said.answers)]
        self.query_one(".answers", Chips).show(("", chips))
        self.query_one(".answers").display = bool(chips) and (shown or going)

    def at_work(self) -> str:
        child = self.said.child
        took = int(time.monotonic() - child.since)
        return f"[$primary]at work …[/]{fmt.muted(f' {fmt.spoken(took)}') if took else ''}" + (
            fmt.muted("  a job of its own: it goes on if you leave (page jobs)") if child.stays else "")

    def beat(self) -> None:
        """The seconds it has been at work: one that says nothing for long has not hung."""
        if self.going:
            self.query_one(".foot", Text).update(self.at_work())

    def explain(self) -> None:
        """The command's About for the width there is."""
        rows = self.query_one(Rows)
        if self.about is not None and (width := rows.content_size.width or self.size.width - 8) > 0:
            said = self.about(width - 1)               # off the scrollbar
            rows.show([text for text, _ in said], [start for _, start in said])

    def on_resize(self) -> None:
        self.explain() if self.about is not None else None

    def turn(self, view: str = "") -> None:
        """The other of the two views, or the one named."""
        if self.about is not None:
            self.view = view or ("about" if self.view == "output" else "output")
            self.draw()

    @on(Chips.Pressed, ".views")
    def _view(self, event: Chips.Pressed) -> None:
        event.stop()
        self.turn(event.key)

    @on(Rows.Chosen)
    def _start(self, event: Rows.Chosen) -> None:
        event.stop()
        self.post_message(self.Started(event.item))

    def folded(self, line: str) -> list[str]:
        """A sentence longer than the panel on several rows; a table's row stays one, and scrolls."""
        width = self.query_one(Log).scrollable_content_region.width - 2
        body = line.strip()
        if width < 20 or len(line) <= width or len(re.findall(r"\S {2,}\S", body)) > 1:
            return [line]
        indent = " " * (len(line) - len(line.lstrip()))
        return textwrap.wrap(body, width, initial_indent=indent, subsequent_indent=indent + "  ", break_on_hyphens=False)

    @property
    def going(self) -> bool:
        return self.said.child is not None and self.said.child.going

    def carry_out(self, line: Line, work: Path | None, said: Said | None = None,
                  done: Callable[[Child], None] | None = None) -> None:
        """Run `line`: what deletes or changes only says so first; what talks takes the terminal."""
        if self.going:
            self.app.notify("the one before it is still at work: Stop it, or wait", severity="warning")
            return
        if said is not None:
            self.said = said
        self.said.work, self.said.done = work, done
        if commands.in_terminal(line):
            return self.app.step_aside(line, work)
        self.start(*commands.first_step(line))

    def start(self, line: Line, then: Line | None = None) -> None:
        said = self.said
        said.child = child(line.argv(), said.work)
        said.child.begin()
        self.app.working.append(said.child)
        said.lines, said.foot, said.answers = [f"$ {commands.compose(line)}", ""], "", []
        self.show(said)
        self.app.run_worker(self._go(said, line, then), group="commands", exit_on_error=False)

    async def _go(self, said: Said, line: Line, then: Line | None) -> None:
        def add(text: str) -> None:
            said.lines.append(text)
            if self.said is said and self.is_mounted:
                self.query_one(Log).write_lines(self.folded(text))
        ran = said.child
        try:
            code = await ran.run(add, columns=max(60, self.query_one(Log).scrollable_content_region.width or 100))
        except OSError as error:
            add(str(error))
            code = ran.code = 127
        finally:
            ran.code = 1 if ran.code is None else ran.code
            self.app.working.remove(ran)
        tone = "success" if code == 0 else "error"
        said.foot = f"[$muted]{fmt.esc(commands.compose(line))}[/]\n[${tone}]exit {code}[/] [$muted]· {ran.took:.1f} s[/]"
        said.answers = ([] if commands.nothing(ran.said()) else [("Do it", then), *commands.variants(line)]) if then is not None and code == 0 else \
            [(label, line.toggled(flag)) for label, flag in commands.answers(line, ran.said())] if code else []
        if self.said is said and self.is_mounted:
            self.draw()
        if said.done is not None and then is None:
            said.done(ran)

    @on(Chips.Pressed, ".answers")
    def _answer(self, event: Chips.Pressed) -> None:
        event.stop()
        if event.key == STOP:
            return self.said.child.end()
        label, line = self.said.answers[int(event.key)]
        if label in {word for words in commands.VARIANTS.values() for word, _ in words}:
            return self.start(*commands.first_step(line))
        if (deed := commands.deed(line)) is not None:
            return self.app.confirm(deed.question, deed.yes, lambda: self.start(line), about=deed.about)
        self.start(line)

    def action_copy(self) -> None:
        self.app.copy(self.said.lines[0].removeprefix("$ ") if self.said.lines else "", "the line")

    def action_copy_said(self) -> None:
        self.app.copy("\n".join(self.said.lines[2:]), "what it said")
