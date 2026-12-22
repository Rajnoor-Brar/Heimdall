"""The app (round 63 P9b, P9c; design 31 · 06; carried from the prototype's `PrototypeApp`): its tabs in one
`ContentSwitcher`, its themes (`schemas/style/ui_themes.toml`), its keys. It reads files and writes asks; it never
opens a socket. `d`, `q` or Ctrl-C leaves it, and nothing of a Run changes."""

from __future__ import annotations

from pathlib import Path

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import ContentSwitcher

from core.ui import formatting as fmt
from core.ui.screens.watch import WatchView


class HeimdallApp(App):
    CSS_PATH = fmt.TCSS
    TITLE = "Heimdall"

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("d", "quit", "Detach"),
        Binding("ctrl+c", "quit", "Detach", priority=True),
        Binding("t", "toggle_theme", "Theme"),
        Binding("m", "methods", "Methods"),
        Binding("l", "toggle_log", "Log"),
        Binding("s", "ask('stop')", "Stop"),
        Binding("p", "ask('pause')", "Pause"),
        Binding("r", "ask('resume')", "Resume"),
        Binding("k", "ask('kill')", "Kill"),
        Binding("c", "ask('cancel')", "Cancel task"),
        Binding("[", "tab(-1)", "Prev tab"),
        Binding("]", "tab(1)", "Next tab"),
    ]

    def __init__(self, *, tab: str = "watch", record: Path | None = None, refresh: float = 1.0,
                 lost_after: float = 60.0, live: bool = True, views: list | None = None):
        super().__init__()
        for theme in fmt.load_themes():
            self.register_theme(theme)
        self.theme = "rajnoor-light"
        self.first = tab
        self.watch_view = WatchView(record, refresh=refresh, lost_after=lost_after, live=live)
        if views is None:                              # the other tabs (P9c), each a widget with an id view-<tab>
            from core.ui.screens.command import CommandView
            from core.ui.screens.run import RunView
            from core.ui.screens.runs import RunsView
            views = [RunsView(live=live), RunView(), CommandView()]
        self.extra = list(views)

    def compose(self) -> ComposeResult:
        with ContentSwitcher(id="page-switcher", initial=f"view-{self.first}"):
            yield from self.extra
            yield self.watch_view

    def tabs(self) -> list[str]:
        return [w.id for w in self.query_one(ContentSwitcher).children if w.id]

    def action_tab(self, by: int) -> None:
        switcher = self.query_one(ContentSwitcher)
        names = self.tabs()
        here = names.index(switcher.current) if switcher.current in names else 0
        switcher.current = names[(here + by) % len(names)]

    def show_tab(self, tab: str) -> None:
        self.query_one(ContentSwitcher).current = f"view-{tab}"

    def watch_run(self, record: Path) -> None:
        """Watch `record` (from the Runs tab)."""
        self.watch_view.watch_record(record)
        self.show_tab("watch")

    def _on_watch(self) -> bool:
        return self.query_one(ContentSwitcher).current == "view-watch"

    def action_ask(self, verb: str) -> None:
        if self._on_watch():
            self.notify(self.watch_view.ask(verb))

    def action_methods(self) -> None:
        if self._on_watch():
            self.watch_view.toggle_methods()

    def action_toggle_log(self) -> None:
        """`l`: a focused worker or point row's task logs (round 64 P0c), else the staff log folded."""
        if not self._on_watch():
            return
        task = self.watch_view.selected_logs()
        if task is not None and self.watch_view.run is not None:
            from core.ui.screens.logs import TaskLogScreen
            self.push_screen(TaskLogScreen(self.watch_view.record, self.watch_view.run.attempt, task))
            return
        self.watch_view.toggle_log()

    def action_toggle_theme(self) -> None:
        self.theme = "rajnoor-dark" if self.theme == "rajnoor-light" else "rajnoor-light"


def open_app(tab: str = "runs", record: Path | None = None) -> int:
    """The app on `tab` (Runs, or Watch for `record`), until it is left; 0."""
    from core.execution import settings
    runs = settings.runs()
    HeimdallApp(tab=tab, record=record, lost_after=float(runs["lost_after"])).run()
    return 0
