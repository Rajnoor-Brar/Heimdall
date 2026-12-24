"""The Jobs page (round 67.1; V754): the work dir's long actions, at work and ended (`core.offices.jobs`), and the chosen
one's steps and output as they come; the newest job is the last, as a terminal scrolls (V767). It reads their files: leaving it, or the app, ends no job."""

from __future__ import annotations

import time

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, VerticalScroll
from textual.widgets import Log

from core.offices import jobs
from core.primitives import paths
from core.primitives.errors import HeimdallError
from core.ui import formatting as fmt
from core.ui.widgets.chips import Chip, Chips
from core.ui.widgets.rows import Rows
from core.ui.widgets.text import Text

#: A step's bar, in cells: in a window as wide as cards need, and in a narrow one.
BAR, SHORT = 24, 6


class JobsPage(Vertical):
    KEYS = (("↑↓", "choose"), ("s", "stop"), ("y", "copy line"), ("Y", "copy output"))
    BINDINGS = [Binding("s", "stop", "stop"), Binding("y", "copy", "copy the line"), Binding("Y", "copy_said", "copy what it said")]

    def __init__(self, job: str | None = None):
        super().__init__(id="p-jobs", classes="page jobs")
        self.found: list[jobs.Job] = []
        self.chosen: str | None = job
        self.steps: jobs.Steps | None = None
        self.tail: jobs.Tail | None = None
        self.said: list[str] = []
        self.over = False                              # the chosen one's end has been read

    def compose(self) -> ComposeResult:
        with Vertical(classes="card", id="job-list"):
            yield Text("Jobs", classes="title")
            with VerticalScroll(can_focus=False):
                yield Rows(classes="list")
        with Vertical(classes="card output", id="job"):
            yield Text(classes="title head")
            yield Rows(classes="steps")
            yield Log(classes="lines", max_lines=20000)
            yield Chips(classes="answers")

    def on_mount(self) -> None:
        self.query_one("#job-list VerticalScroll").anchor()           # a job that comes is in view, until one scrolls up
        self.tick()

    def tick(self) -> None:
        """The files again."""
        self.found = jobs.every()[::-1] if paths.find_work() is not None else []
        if self.job is None and self.found:
            self.chosen, self.steps = self.found[-1].name, None
        states = {job.name: job.state for job in self.found}
        width = max((len(job.name) for job in self.found), default=0)
        self.query_one(".list", Rows).show(
            [f"{fmt.state(states[j.name])}{' ' * max(1, 10 - len(fmt.STATES.get(states[j.name], (states[j.name],))[0]))}"
             f"[bold]{fmt.esc(j.name):<{width}}[/]  {fmt.muted(f'{fmt.spoken(j.took):>12}')}  {fmt.esc(j.line)}" for j in self.found]
            or [fmt.muted("none yet: draw, report, build, and the library's long actions run here")],
            [j.name for j in self.found] or None)
        self.query_one("#job").display = self.job is not None
        self.draw()

    @property
    def job(self) -> jobs.Job | None:
        return next((job for job in self.found if job.name == self.chosen), None)

    def choose(self, name: str | None) -> None:
        if name is not None and name != self.chosen:
            self.chosen, self.steps = name, None
            self.draw()

    def draw(self) -> None:
        job, log = self.job, self.query_one(Log)
        if job is None:
            return
        if self.steps is None:                         # another than before
            self.steps, self.tail, self.over = jobs.Steps(job.folder / "steps.jsonl"), jobs.Tail(job.output), False
            self.said = []
            log.clear()
            self.query_one(".list", Rows).cursor = job.name
            self.call_after_refresh(self.query_one(".list", Rows).reveal, job.name)
        state = job.state                              # asked before the files are read: what an ended one wrote is all there
        if not self.over:
            new = self.tail.look(last=state != "running")
            self.said += new
            log.write_lines(new)
            self.over = state != "running"
        rows = self.steps.look()
        code = "" if job.code is None else fmt.muted(f" · exit {job.code}")
        self.query_one(".head", Text).update(f"{fmt.state(state)}  {fmt.esc(job.line)}  {fmt.muted(fmt.spoken(job.took))}{code}")
        self.query_one(".steps", Rows).show([self.step(row, BAR if self.app.size.width >= 110 else SHORT) for row in rows])
        self.query_one(".steps").display = bool(rows)
        chips = [Chip("stop", "Stop it", tone="danger")] if state == "running" else []
        self.query_one(".answers", Chips).show(("", chips))
        self.query_one(".answers").display = bool(chips)

    @staticmethod
    def step(row: jobs.Step, bar: int = BAR) -> str:
        ended = row.state == "ended"
        value = 1.0 if ended else row.done / row.total if row.total else 0.0
        count = f"{row.done:,}/{row.total:,}" if row.total is not None else f"{row.done:,}" if row.done else ""
        took = fmt.duration((row.until or time.time()) - row.since)
        note = " · ".join(part for part in (row.of, row.note) if part)
        return fmt.row(took, f"{fmt.esc(f'{row.name:<12}')} {fmt.strip(value, bar, 'success' if ended else 'primary')} "
                             f"{count:>{13 if bar == BAR else 7}} {fmt.esc(row.unit)}{'s' if row.unit and row.total != 1 else ''}  {fmt.muted(note)}", width=9)

    @on(Rows.Moved, ".list")
    def _moved(self, event: Rows.Moved) -> None:
        event.stop()
        self.choose(event.item)

    @on(Chips.Pressed, ".answers")
    def _stop(self, event: Chips.Pressed) -> None:
        event.stop()
        self.action_stop()

    def action_stop(self) -> None:
        job = self.job
        if job is not None and job.live:
            self.app.confirm(f"Stop {job.name}?", "Stop it", lambda: self.stop(job), no="Keep it running",
                             about=f"[bold]{fmt.esc(job.line)}[/]\nIt ends as ctrl-c ends it in a terminal; what is whole is kept.")

    def stop(self, job: jobs.Job) -> None:
        """The job that was asked about, whichever is chosen by now."""
        try:
            job.stop()
        except HeimdallError as error:
            self.app.notify(error.message, severity="warning")
        self.tick()

    def action_copy(self) -> None:
        self.app.copy(self.job.line if self.job is not None else "", "the line")

    def action_copy_said(self) -> None:
        self.app.copy("\n".join(self.said), "what it said")

    def back(self) -> bool:
        return False

    def enter(self) -> None:
        self.tick()
        self.home()
        if self.chosen:
            self.call_after_refresh(self.query_one(".list", Rows).reveal, self.chosen)

    def home(self) -> None:
        self.query_one(".list", Rows).focus(scroll_visible=False)
