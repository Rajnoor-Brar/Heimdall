"""The Run tab (round 63 P9c; carried from the prototype's `run_view.py` and `aer_view.py`): a `heimdall run`
composed (its errand, configuration, `-D` keys, `--with`, `--points`), shown as the command it is, and launched
detached; then Watch opens on its Run. The AER picker lists the errands under this work dir's `errands/`."""

from __future__ import annotations

import shlex
from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Input, Select, Static

from core.primitives import paths


def errands() -> list[str]:
    """The errands of this work dir, as `heimdall run` names them (`<assignment>/<errand>`)."""
    root = paths.find_work()
    if root is None or not (root / "errands").is_dir():
        return []
    return sorted(p.relative_to(root / "errands").with_suffix("").as_posix()
                  for p in (root / "errands").rglob("*.toml") if not p.name.startswith("_"))


def command(errand: str, configuration: str, sets: list[str], scheduler: str, points: str) -> list[str]:
    """The composed command's words (after `heimdall`)."""
    words = ["run", errand] + ([configuration] if configuration else [])
    for item in sets:
        words += ["-D", item]
    if points:
        words += ["--points", points]
    if scheduler != "direct":
        words += ["--with", scheduler]
    return words + ["--detach"]


class RunView(Vertical):
    def __init__(self):
        super().__init__(id="view-run")

    def compose(self) -> ComposeResult:
        found = errands()
        yield Static("compose a run", id="run-title", markup=False)
        yield Select([(e, e) for e in found], prompt="errand (the AER picker)", id="run-errand", allow_blank=True)
        yield Input(placeholder="configuration (the errand's default when empty)", id="run-configuration")
        yield Input(placeholder="-D keys, space separated: errand.events=2000 …", id="run-sets")
        yield Input(placeholder="--points (all when empty)", id="run-points")
        yield Select([("direct", "direct"), ("slurm", "slurm")], value="direct", id="run-with", allow_blank=False)
        yield Static("", id="run-command", markup=False)
        with Horizontal(id="run-actions"):
            yield Button("launch", id="run-launch")

    def words(self) -> list[str] | None:
        errand = self.query_one("#run-errand", Select).value
        if not isinstance(errand, str):
            return None
        return command(errand, self.query_one("#run-configuration", Input).value.strip(),
                       shlex.split(self.query_one("#run-sets", Input).value),
                       str(self.query_one("#run-with", Select).value),
                       self.query_one("#run-points", Input).value.strip())

    def on_input_changed(self, event) -> None:
        self._said()

    def on_select_changed(self, event) -> None:
        self._said()

    def _said(self) -> None:
        words = self.words()
        self.query_one("#run-command", Static).update("heimdall " + shlex.join(words) if words else "pick an errand")

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id != "run-launch":
            return
        event.stop()
        words = self.words()
        if words is None:
            self.app.notify("pick an errand first")
            return
        view = self.app.query_one("#view-cmd")
        self.app.show_tab("cmd")
        code = await view.run_command(shlex.join(words))
        if code == 0:
            self.app.show_tab("runs")
