"""The Runs tab (round 63 P9c; design 31 · 06; carried from the prototype's `runs_view.py`): the Runs found by A17's
scan (`core.watcher.runs`), the newest first: AER, last attempt, its verdict or that it is live, when. Enter
watches the selected one."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Static

from core.ui.widgets.line_table import Column, LineTable
from core.watcher import runs


class RunsTable(LineTable):
    def __init__(self):
        super().__init__([Column("AER", 48), Column("attempt", 7, True), Column("state", 10), Column("at", 22)],
                         id="runs-table")
        self.entries: list[runs.RunEntry] = []

    def show(self, entries: list[runs.RunEntry]) -> int:
        self.entries = entries
        return self.set_rows([(e.aer, str(e.attempt), e.state, e.at) for e in entries],
                             [not e.live for e in entries])

    def key_enter(self) -> None:
        if self.entries and self.cursor < len(self.entries):
            self.app.watch_run(self.entries[self.cursor].record)


class RunsView(Vertical):
    def __init__(self, *, refresh: float = 5.0, live: bool = True):
        super().__init__(id="view-runs")
        self.every, self.live = refresh, live

    def compose(self) -> ComposeResult:
        yield Static("Runs  ·  enter: watch  ·  the registered work dirs' records (A17)", id="runs-title",
                     markup=False)
        yield RunsTable()

    def on_mount(self) -> None:
        self.tick()
        if self.live:
            self.set_interval(self.every, self.tick)

    def tick(self) -> None:
        found = runs.scan()
        self.query_one(RunsTable).show(found)
        if not found:
            self.query_one("#runs-title", Static).update("no Run found in the registered work dirs")
