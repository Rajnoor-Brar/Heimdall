"""The Watch tab (round 63 P9b; design 31 · 06; carried from the prototype's `watch_view.py`): one Run, from
`core.watcher`, every `[ui] refresh`. Its header and stage strip, its foremen, the selected foreman's workers, its
points, the staff's log.

`l` on a worker or point row opens that task's logs (`screens.logs`, round 64 P0c); elsewhere it folds the staff's.
Asks are files: `s` stop, `p` pause, `r` resume, `k` kill, `c` cancel the selected worker's task, each written to
`live/asks/` by `core.execution.asks` as the CLI writes it. The app never opens a staff socket."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Callable

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Static

from core.execution import asks
from core.watcher import find, logs, view
from core.ui.widgets.log_panel import LogPanel
from core.ui.widgets.run_header import RunHeader
from core.ui.widgets.tables import ForemanTable, PointTable, WorkerTable


class WatchView(Vertical):
    """`record`: the Run's folder; None until one is chosen."""

    def __init__(self, record: Path | None, *, refresh: float = 1.0, lost_after: float = 60.0,
                 clock: Callable[[], float] = time.monotonic, live: bool = True):
        super().__init__(id="view-watch")
        self.record = Path(record) if record else None
        self.every, self.lost_after, self.live = refresh, lost_after, live
        self.reader = find.Reader(clock)
        self.run: view.RunView | None = None
        self.min_crit = logs.WARNING
        self.log_lines: list[logs.Line] = []
        self.said = ""

    def compose(self) -> ComposeResult:
        with Vertical(id="watch-overview-pane"):
            yield RunHeader()
            yield Static("", id="watch-said", markup=False)
        yield ForemanTable()
        yield WorkerTable()
        yield PointTable()
        yield LogPanel()

    def on_mount(self) -> None:
        self.tick()
        if self.live:
            self.set_interval(self.every, self.tick)

    def watch_record(self, record: Path) -> None:
        self.record, self.reader, self.log_lines = Path(record), find.Reader(self.reader.clock), []
        self.tick()

    def tick(self) -> None:
        """Read the Run's files and redraw what moved."""
        if self.record is None:
            self.query_one("#watch-said", Static).update("no Run chosen: pick one on the Runs tab")
            return
        run = view.watch(self.record, self.reader, lost_after=self.lost_after)
        self.run = run
        if run is None:
            self.query_one("#watch-said", Static).update(f"{self.record}: no state written yet")
            return
        self.query_one(RunHeader).show(run)
        self.query_one("#watch-said", Static).update(self.said)
        foremen = self.query_one(ForemanTable)
        foremen.show(run.foremen)
        chosen = run.foremen[foremen.cursor] if run.foremen and foremen.cursor < len(run.foremen) else None
        self.query_one(WorkerTable).show(list(chosen.workers) if chosen else [])
        self.query_one(PointTable).show(run.points)
        since = self.log_lines[-1].ts_us + 1 if self.log_lines else None
        found, said = logs.staff_logs(self.record, run.attempt, min_crit=self.min_crit, since=since)
        self.log_lines += found
        self.query_one(LogPanel).show(self.log_lines, said=said)

    def selected_task(self) -> str | None:
        """The task of the worker row selected (its first tool's row carries it)."""
        table = self.query_one(WorkerTable)
        if not table.rows:
            return None
        for index in range(table.cursor, -1, -1):
            task = table.rows[index][2]
            if task:
                return task
        return None

    def selected_logs(self) -> str | None:
        """The task whose logs `l` opens: the focused worker row's (its task), or the focused point row's (its point);
        None when neither table has the focus or its row has no task."""
        workers, points = self.query_one(WorkerTable), self.query_one(PointTable)
        if workers.has_focus and workers.cursor < len(workers.owners):
            return workers.owners[workers.cursor].task or None
        if points.has_focus and self.run is not None and points.cursor < len(self.run.points):
            return self.run.points[points.cursor].point
        return None

    def ask(self, verb: str) -> str:
        """An ask written to `live/asks/`; what to say."""
        if self.record is None:
            return "no Run chosen"
        args = {}
        if verb == "cancel":
            task = self.selected_task()
            if task is None:
                self.said = "cancel: select a worker's task first"
                return self.said
            args = {"task": task}
        path = asks.write(self.record, verb, args)
        self.said = f"asked {verb}{' ' + args['task'] if args else ''}: {path.name}"
        self.query_one("#watch-said", Static).update(self.said)
        return self.said

    def toggle_methods(self) -> None:
        header = self.query_one(RunHeader)
        header.methods = not header.methods
        if self.run is not None:
            header.show(self.run)

    def toggle_log(self) -> None:
        self.query_one(LogPanel).toggle()
