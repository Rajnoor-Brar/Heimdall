"""A task's logs (round 64 P0c; design 31 · 06 § The watcher): its tools' records, from `core.watcher.logs.task_logs`,
at a chosen criticality and above (`+`, `-`; all at first), and its tools' `.log`, each line worded by the catalogue.
`l` on a worker or point row of the Watch tab opens it; `escape` goes back."""

from __future__ import annotations

from pathlib import Path

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Footer, Static

from core.logging import catalogue
from core.watcher import logs

#: The lines shown at most: the newest.
SHOWN = 2000


class TaskLogScreen(Screen):
    BINDINGS = [Binding("escape", "app.pop_screen", "Back"), Binding("+", "crit(1)", "Fewer"),
                Binding("-", "crit(-1)", "More")]

    def __init__(self, record: Path, attempt: int, task: str):
        super().__init__(id="task-logs")
        self.record, self.attempt, self.task_name = Path(record), attempt, task
        self.min_crit = 0
        self.lines: list[str] = []

    def compose(self) -> ComposeResult:
        yield Static("", id="task-logs-title", markup=False)
        with VerticalScroll(id="task-logs-scroll"):
            yield Static("", id="task-logs-lines", markup=False)
        yield Footer()

    def on_mount(self) -> None:
        self.load()

    def load(self) -> None:
        found, said = logs.task_logs(self.record, self.attempt, logs.point_of(self.task_name), min_crit=self.min_crit)
        self.lines = [logs.render(line) for line in found] + list(said)
        level = catalogue.CRITICALITY[self.min_crit]
        self.query_one("#task-logs-title", Static).update(
            f"{self.task_name} · attempt {self.attempt} · {level} and above · {len(found)} lines")
        shown = self.lines[-SHOWN:] or [f"no logs of {self.task_name} in attempt {self.attempt}"]
        self.query_one("#task-logs-lines", Static).update("\n".join(shown))

    def text(self) -> str:
        return "\n".join(self.lines)

    def action_crit(self, by: int) -> None:
        self.min_crit = max(0, min(len(catalogue.CRITICALITY) - 1, self.min_crit + by))
        self.load()
