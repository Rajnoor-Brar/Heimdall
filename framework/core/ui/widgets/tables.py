"""The Watch tab's tables (round 63 P9b; design 31 · 06): foremen, a foreman's workers (each tool a bar, or a spinner
when its total is unknown), points. Each is a `LineTable`; each cell is the watcher's number as written."""

from __future__ import annotations

from core.ui import formatting as fmt
from core.ui.widgets.line_table import Column, LineTable
from core.watcher.view import ForemanView, PointView, WorkerView


class ForemanTable(LineTable):
    HEARD = 14                                         # wider while a pending job says how long and why

    def __init__(self):
        super().__init__([Column("foreman", 8), Column("job", 9), Column("host", 12), Column("state", 9),
                          Column("health", 8), Column("busy", 9, True), Column("progress", 8, True),
                          Column("rate", 12, True), Column("heard", self.HEARD)], id="foreman-table")

    def show(self, foremen: tuple[ForemanView, ...]) -> int:
        heard = [f.unheard or (f.said.removeprefix("pending ") if f.pending is not None else "") for f in foremen]
        self.columns[-1] = Column("heard", max([self.HEARD, *map(len, heard)]))
        rows = [(f.foreman, f.job or fmt.NONE, f.host or fmt.NONE, f.state if f.pending is None else "pending",
                 f.health or fmt.NONE, f"{f.busy}/{f.slots}", fmt.percent(f.progress), fmt.rate(f.rate), said)
                for f, said in zip(foremen, heard)]
        return self.set_rows(rows, [bool(f.unheard) or f.state in ("lost", "gone") for f in foremen])


class WorkerTable(LineTable):
    BAR = 16

    def __init__(self):
        super().__init__([Column("worker", 11), Column("state", 10), Column("task", 22), Column("tool", 8),
                          Column("", self.BAR), Column("count", 15, True), Column("rate", 12, True),
                          Column("eta", 8, True), Column("rss", 8, True)], id="worker-table")
        self.step = 0
        self.owners: list[WorkerView] = []             # each row's worker (a worker has a row a tool)

    def show(self, workers: list[WorkerView]) -> int:
        self.step += 1
        rows, muted, self.owners = [], [], []
        for w in workers:
            tools = w.tools or ()
            if not tools:
                rows.append((w.worker, w.state, w.task or "", "", "", "", fmt.rate(w.rate), fmt.eta(w.eta),
                             _mb(w.rss_mb)))
                muted.append(bool(w.unheard))
                self.owners.append(w)
            for n, t in enumerate(tools):
                drawn = (f"{fmt.spinner(self.step, t.state)} {t.state}" if t.spinner
                         else fmt.bar(w.progress if len(tools) == 1 else None, self.BAR))
                counted = fmt.count(t.count) if t.spinner else f"{fmt.count(t.count)}/{fmt.count(t.total)}"
                rows.append((w.worker if n == 0 else "", w.state if n == 0 else "", (w.task or "") if n == 0 else "",
                             t.tag, drawn, counted, fmt.rate(t.rate), fmt.duration(t.eta_s),
                             _mb(w.rss_mb) if n == 0 else ""))
                muted.append(bool(w.unheard))
                self.owners.append(w)
        return self.set_rows(rows, muted)


class PointTable(LineTable):
    def __init__(self):
        super().__init__([Column("point", 28), Column("state", 18), Column("progress", 8, True),
                          Column("events", 15, True), Column("shards", 9, True), Column("rate", 12, True),
                          Column("eta", 8, True), Column("holder", 11)], id="point-table")

    def show(self, points: tuple[PointView, ...]) -> int:
        rows = [(p.point, f"{fmt.spares(p.shards.waiting)}, waiting" if p.state == "open" and p.shards.waiting else p.state,
                 fmt.percent(p.progress) if p.in_launch else "",
                 f"{fmt.count(p.events.done)}/{fmt.count(p.events.total)}" if p.in_launch else "",
                 f"{p.shards.done}/{p.shards.quorum}" if p.in_launch and p.shards.total > 1 else "",
                 fmt.rate(p.rate) if p.in_launch else "", fmt.duration(p.eta_s) if p.in_launch else "",
                 p.holder or "") for p in points]
        return self.set_rows(rows, [not p.in_launch for p in points])


def _mb(value: float | None) -> str:
    return fmt.NONE if value is None else f"{value:,.0f} MB"
