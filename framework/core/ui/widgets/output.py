"""What a command says (round 68; design 34 § How a command runs): its line, its output as it comes, its exit and its
time, and the answers it leaves: `Do it` after a command that only said what it would do, the flags a refusal names."""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.widgets import Log, Static

from core.ui import commands
from core.ui import formatting as fmt
from core.ui.child import Child
from core.ui.commands import Line
from core.ui.widgets.chips import Chip, Chips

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
    BINDINGS = [Binding("y", "copy", "copy")]

    def __init__(self, *, id: str | None = None, empty: str = "what the command says appears here"):
        super().__init__(id=id, classes="card output")
        self.empty = empty
        self.said = Said()

    def compose(self) -> ComposeResult:
        yield Static("Output", classes="title", markup=False)
        yield Log(classes="lines", max_lines=20000)
        yield Static(classes="foot")
        yield Chips(classes="answers")

    def on_mount(self) -> None:
        self.show(self.said)

    def show(self, said: Said) -> None:
        """Another command's output, as it was left (it goes on being written while its command is at work)."""
        self.said = said
        log = self.query_one(Log)
        log.clear()
        log.write_lines([row for line in said.lines or [self.empty] for row in self.folded(line)])
        self.draw()

    def draw(self) -> None:
        said, going = self.said, self.said.child is not None and self.said.child.going
        self.query_one(".foot", Static).update("[$primary]at work …[/]" if going else said.foot)
        chips = [Chip(STOP, "Stop it", tone="danger")] if going else \
            [Chip(str(n), label, tone="go" if n == 0 else "") for n, (label, _) in enumerate(said.answers)]
        self.query_one(".answers", Chips).show(("", chips))
        self.query_one(".answers").display = bool(chips)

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
        said.child = Child(line.argv(), said.work)
        said.lines, said.foot, said.answers = [f"$ {commands.compose(line)}", ""], "", []
        self.show(said)
        self.app.run_worker(self._go(said, line, then), group="commands", exit_on_error=False)

    async def _go(self, said: Said, line: Line, then: Line | None) -> None:
        def add(text: str) -> None:
            said.lines.append(text)
            if self.said is said and self.is_mounted:
                self.query_one(Log).write_lines(self.folded(text))
        child = said.child
        try:
            code = await child.run(add, columns=max(60, self.query_one(Log).scrollable_content_region.width or 100))
        except OSError as error:
            add(str(error))
            code = child.code = 127
        tone = "success" if code == 0 else "error"
        said.foot = f"[$muted]{fmt.esc(commands.compose(line))}[/]\n[${tone}]exit {code}[/] [$muted]· {child.took:.1f} s[/]"
        said.answers = [("Do it", then)] if then is not None and code == 0 else \
            [(label, line.toggled(flag)) for label, flag in commands.answers(line, child.said())] if code else []
        if self.said is said and self.is_mounted:
            self.draw()
        if said.done is not None and then is None:
            said.done(child)

    @on(Chips.Pressed, ".answers")
    def _answer(self, event: Chips.Pressed) -> None:
        event.stop()
        if event.key == STOP:
            return self.said.child.end()
        self.start(self.said.answers[int(event.key)][1])

    def action_copy(self) -> None:
        self.app.copy_to_clipboard("\n".join(self.said.lines) + "\n")
        self.app.notify("copied")
