"""The Watch tab's log panel (round 63 P9b; carried from the prototype's `LogPanel`): the staff's logs at a chosen
criticality and above, worded by the catalogue, or a selected task's tools' logs; `l` folds it."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical, VerticalScroll
from textual.reactive import reactive
from textual.widgets import Static

from core.watcher.logs import Line


class LogPanel(Vertical):
    collapsed: reactive[bool] = reactive(False, init=False)

    def __init__(self):
        super().__init__(id="log-panel")
        self.title = "staff log · warning and above"
        self.lines: list[str] = []

    def compose(self) -> ComposeResult:
        yield Static(classes="log-title", markup=False)
        with VerticalScroll(id="log-panel-scroll"):
            yield Static("", id="log-panel-lines", markup=False)

    def on_mount(self) -> None:
        self._title()

    def show(self, lines: list[Line], title: str | None = None, said: list[str] | None = None) -> None:
        self.lines = [f"{l.crit} {l.staff or '-':<10} {l.code:<24} {l.text}" for l in lines] + list(said or [])
        if title:
            self.title = title
        self.query_one("#log-panel-lines", Static).update("\n".join(self.lines[-500:]))
        self._title()

    def toggle(self) -> None:
        self.collapsed = not self.collapsed

    def watch_collapsed(self, collapsed: bool) -> None:
        self.set_class(collapsed, "-collapsed")
        self._title()

    def _title(self) -> None:
        if self.is_mounted:
            chevron = "▸" if self.collapsed else "▾"
            self.query_one(".log-title", Static).update(f"{chevron} {self.title}  ·  {len(self.lines)} lines")
