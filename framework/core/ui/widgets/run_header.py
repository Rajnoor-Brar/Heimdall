"""The Watch tab's header (round 63 P9b; carried from the prototype's `SummaryHeader`): the Run, its state, its
points and failures, its times, its progress bar and rate; and the stage strip. Every number is the watcher's, and
`m` shows each one's method."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Static

from core.ui import formatting as fmt
from core.watcher.view import RunView


class RunHeader(Vertical):
    def __init__(self):
        super().__init__(id="summary-header")
        self.step = 0
        self.methods = False

    def compose(self) -> ComposeResult:
        with Horizontal(id="summary-top-row"):
            yield Static(id="summary-subtitle", markup=False)
        with Vertical(id="summary-meta-band"):
            with Horizontal(id="summary-status-row"):
                yield Static(id="summary-state-pill", classes="status-pill", markup=False)
                yield Static(" · ", classes="summary-sep", markup=False)
                yield Static(id="summary-progress1", markup=False)
                yield Static(" · ", classes="summary-sep", markup=False)
                yield Static(id="summary-errors-pill", classes="errors-pill", markup=False)
            yield Static(id="summary-time-line", markup=False)
        with Horizontal(id="summary-progress-row"):
            yield Static(id="summary-spinner", markup=False)
            yield Static(id="summary-bar", markup=False)
            yield Static(id="summary-rate-label", markup=False)
        yield Static(id="stage-strip", markup=False)
        yield Static(id="summary-methods", markup=False)

    def show(self, run: RunView) -> None:
        self.step += 1
        state = run.verdict if run.ended and run.verdict else run.phase
        if run.ended and run.end:
            state = run.end.get("verdict", state)
        where = f"{run.scheduler}" + (f" · job {run.job}" if run.job else "") + (f" · {run.host}" if run.host else "")
        self.query_one("#summary-subtitle", Static).update(f"{run.aer or run.run} · attempt {run.attempt} · {where}")
        pill = self.query_one("#summary-state-pill", Static)
        pill.update(str(state).upper())
        pill.set_class(state == "done", "-completed")
        points = run.totals.points
        self.query_one("#summary-progress1", Static).update(f"points {points.done}/{points.total}")
        errors = self.query_one("#summary-errors-pill", Static)
        errors.update(f"FAILED {points.failed}")
        errors.set_class(points.failed > 0, "-has-errors")
        seen = "" if run.seen_age_s is None else f"  ·  seen {run.seen_age_s:.0f} s ago"
        self.query_one("#summary-time-line", Static).update(
            f"elapsed {fmt.duration(run.elapsed_s)}  ·  ETA {fmt.eta(run.eta)}{seen}"
            + (f"  ·  {run.unheard}" if run.unheard else ""))
        self.query_one("#summary-spinner", Static).update(f"{fmt.spinner(self.step, str(state))}  {state}")
        events = run.totals.events
        self.query_one("#summary-bar", Static).update(
            f"events {fmt.count(events.done)}/{fmt.count(events.total)}  {fmt.bar(run.progress, 30)} "
            f"{fmt.percent(run.progress)}")
        self.query_one("#summary-rate-label", Static).update(f"·  {fmt.rate(run.rate)}")
        self.query_one("#stage-strip", Static).update("  ".join(
            f"{s.stage} {fmt.spinner(self.step, s.state)} {fmt.percent(s.progress)}" for s in run.stages))
        methods = self.query_one("#summary-methods", Static)
        methods.display = self.methods
        if self.methods:
            methods.update("\n".join([fmt.method("progress", run.progress), fmt.method("rate", run.rate),
                                      fmt.method("ETA", run.eta),
                                      *(fmt.method(f"stage {s.stage}", s.progress) for s in run.stages)]))
