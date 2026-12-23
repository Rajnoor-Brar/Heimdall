"""A task's logs (round 64 P0c; design 31 · 06 § The watcher): its tools' records, from `core.watcher.logs.task_logs`,
at a chosen criticality and above (`+`, `-`; all at first), and its tools' `.log`, each line worded by the catalogue. It
opens at its newest line and follows it while that is in view (round 67.2).
`l` on a worker or point row of the Watch tab opens it; `escape` goes back."""

from __future__ import annotations

from pathlib import Path

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Footer, Static

from core.logging import catalogue, read
from core.watcher import logs

#: The lines shown at most: the newest.
SHOWN = 2000


class TaskLogScreen(Screen):
    BINDINGS = [Binding("escape,q", "app.back", "Back"), Binding("+", "crit(1)", "Fewer"),
                Binding("-", "crit(-1)", "More")]

    def __init__(self, record: Path, attempt: int, task: str):
        super().__init__(id="task-logs")
        self.record, self.attempt, self.task_name = Path(record), attempt, task
        self.min_crit = 0
        self.lines: list[str] = []
        self.as_read: tuple | None = None              # its files' sizes and times, and the criticality, as last read

    def compose(self) -> ComposeResult:
        yield Static("", id="task-logs-title", markup=False)
        with VerticalScroll(id="task-logs-scroll"):
            yield Static("", id="task-logs-lines", markup=False)
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#task-logs-scroll").focus()
        self.load(end=True)
        self.set_interval(1.0, self.follow)

    def files(self) -> tuple:
        out = []
        for path in read.point_logs(logs.attempt_folder(self.record, self.attempt), logs.point_of(self.task_name)):
            try:
                stat = path.stat()
            except OSError:
                continue
            out.append((path, stat.st_size, stat.st_mtime_ns))
        return self.min_crit, *out

    def follow(self) -> None:
        if self.files() != self.as_read:
            self.load(end=self.query_one("#task-logs-scroll").is_vertical_scroll_end)

    def load(self, end: bool = False) -> None:
        """Its files read again; `end`: at the newest line after."""
        self.as_read = self.files()
        found, said = logs.task_logs(self.record, self.attempt, logs.point_of(self.task_name), min_crit=self.min_crit)
        self.lines = [logs.render(line) for line in found] + list(said)
        level = catalogue.CRITICALITY[self.min_crit]
        some = f"the newest {SHOWN:,} of {len(self.lines):,}" if len(self.lines) > SHOWN else f"{len(found):,}"
        self.query_one("#task-logs-title", Static).update(
            f"{self.task_name} · attempt {self.attempt} · {level} and above · {some} lines")
        shown = self.lines[-SHOWN:] or [f"no logs of {self.task_name} in attempt {self.attempt}"]
        self.query_one("#task-logs-lines", Static).update("\n".join(shown))
        if end:
            self.query_one("#task-logs-scroll").scroll_end(animate=False)

    def text(self) -> str:
        return "\n".join(self.lines)

    def action_crit(self, by: int) -> None:
        self.min_crit = max(0, min(len(catalogue.CRITICALITY) - 1, self.min_crit + by))
        self.load(end=True)
