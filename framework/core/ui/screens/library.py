"""The Library page (round 67.1; V757): the points library as one view: the assignments' libraries, the points of the chosen
one, and what can be done, a key each. What changes something is shown first, by the command itself, then asked (`Output`)."""

from __future__ import annotations

from datetime import datetime

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, VerticalScroll

from core.offices import libraries
from core.primitives import paths
from core.primitives.errors import HeimdallError
from core.tools import library
from core.ui import commands
from core.ui import formatting as fmt
from core.ui.commands import Command, Line
from core.ui.widgets.chips import Chip, Chips
from core.ui.widgets.output import Output
from core.ui.widgets.picker import Choice
from core.ui.widgets.rows import Rows
from core.ui.widgets.text import Text

#: An action's key and its button, in their order.
ACTS = {"verify": ("v", "Verify"), "adopt": ("a", "Adopt a Run …"), "prune": ("p", "Prune"), "archive": ("z", "Archive"),
        "reinstate": ("u", "Reinstate …")}


class LibraryPage(Vertical):
    KEYS = (("↑↓", "choose"), *((key, name) for name, (key, _) in ACTS.items()), ("y", "copy line"), ("Y", "copy output"))
    BINDINGS = [*(Binding(key, f"act('{name}')", name) for name, (key, _) in ACTS.items()),
                Binding("y", "copy", "copy the line"), Binding("Y", "copy_said", "copy what it said")]

    def __init__(self, page: str, known: dict[str, Command]):
        super().__init__(id="p-library", classes="page library")
        self.known = {name: known[name] for name in commands.PAGES[page]}
        self.shelves: list[libraries.Shelf] | None = None          # None: not read yet
        self.chosen: str | None = None
        self.points: dict[str, list[dict]] = {}

    def compose(self) -> ComposeResult:
        with Vertical(classes="card", id="shelves"):
            yield Text("Library", classes="title")
            with VerticalScroll(can_focus=False):
                yield Rows()
            yield Chips([("", [Chip(name, label) for name, (_, label) in ACTS.items()])], classes="does")
        with Vertical(classes="card", id="points-of"):
            yield Text(classes="title")
            with VerticalScroll(can_focus=False):
                yield Rows()
        yield Output(empty="")

    def on_mount(self) -> None:
        self.query_one(Output).display = False
        self.draw()

    # ── what there is ──

    def load(self) -> None:
        """The libraries read again, beside the page: their sizes look at every file."""
        self.run_worker(self._load, thread=True, group="library", exclusive=True, exit_on_error=False)

    def _load(self) -> None:
        try:
            if paths.find_work() is None:
                found, points = [], {}
            else:
                found = libraries.shelves(sizes=False)              # what is quick to know first, then the sizes
                points = {shelf.assignment: library.list_rows(shelf.assignment) for shelf in found}
                self.app.call_from_thread(self.have, found, points)
                found = libraries.shelves()
        except (HeimdallError, OSError) as error:
            self.app.call_from_thread(self.app.notify, str(error), severity="error")
            return
        self.app.call_from_thread(self.have, found, points)

    def have(self, found: list[libraries.Shelf], points: dict[str, list[dict]]) -> None:
        before = {shelf.assignment: shelf.size for shelf in self.shelves or []}
        for shelf in found:
            shelf.size = shelf.size if shelf.size is not None else before.get(shelf.assignment)
        self.shelves, self.points = found, points
        if self.chosen not in points:
            self.chosen = found[0].assignment if found else None
        self.draw()

    def draw(self) -> None:
        rows = self.query_one("#shelves Rows", Rows)
        if not self.shelves:
            rows.show([fmt.muted("reading …" if self.shelves is None else "no points library yet: a Run's points go into it as they are made")])
        else:
            width = max(10, *(len(s.assignment) for s in self.shelves))
            head = fmt.muted(f"{'':<{width}}  {'points':>8}  {'size':>9}  {'unused':>7}  verified")
            rows.show([head, *(self.shelf(s, width) for s in self.shelves)], [None, *(s.assignment for s in self.shelves)])
        mine = self.points.get(self.chosen or "", [])
        self.query_one("#points-of .title", Text).update(f"[bold]Points of {fmt.esc(self.chosen)}[/]" if self.chosen else "Points")
        self.query_one("#points-of Rows", Rows).show([line for row in mine for line in self.point(row)] or [fmt.muted("none")],
                                                    [row["entry"] for row in mine for _ in (0, 1)] or None)

    @staticmethod
    def shelf(s: libraries.Shelf, width: int) -> str:
        when = fmt.muted("never here") if s.verified is None else fmt.when(datetime.fromtimestamp(s.verified).astimezone().isoformat())
        size = "…" if s.size is None else paths.human_size(s.size)
        unused = f"[$warning]{s.unused:>7,}[/]" if s.unused else fmt.muted(f"{'none':>7}")
        return (f"[bold]{fmt.esc(f'{s.assignment:<{width}}')}[/]  {s.points:>8,}  {size:>9}  {unused}  {when}"
                + (f"  [bold $error]{s.problems} problem{'s' if s.problems != 1 else ''}[/]" if s.problems else "")
                + (f"  [$warning]{s.points - s.complete:,} incomplete[/]" if s.points != s.complete else ""))

    @staticmethod
    def point(row: dict) -> tuple[str, str]:
        """A point: its key, its coordinates and events; then the Runs that link it."""
        coordinates = " ".join(f"{k}={v}" for k, v in row["coordinates"].items())
        events = "—" if row["events"] is None else fmt.count(row["events"])
        runs = row["linked_by"]
        said = ", ".join(runs[:4]) + (f" and {len(runs) - 4} more" if len(runs) > 4 else "")
        return (fmt.row(row["entry"][:16], f"{fmt.esc(coordinates) or '—'}  " + fmt.muted(f"{events} events · seed {'—' if row['seed'] is None else row['seed']}")
                        + ("" if row["complete"] else "  [bold $warning]incomplete[/]")),
                fmt.row("", fmt.muted(said) if runs else "[$warning]no Run links it[/]"))

    @on(Rows.Moved, "#shelves Rows")
    def _moved(self, event: Rows.Moved) -> None:
        event.stop()
        if event.item != self.chosen:
            self.chosen = event.item
            self.draw()

    # ── what is done ──

    @on(Chips.Pressed, ".does")
    def _press(self, event: Chips.Pressed) -> None:
        event.stop()
        self.action_act(event.key)

    def action_act(self, name: str) -> None:
        """The action on the chosen assignment; `adopt` and `reinstate` ask first of what."""
        if name == "adopt":
            ended = [e for e in (self.app.found.entries if self.app.found else []) if not e.live and e.records == paths.records_root().resolve()]
            return self.app.pick("Adopt the points of which Run?", [Choice(e.aer, fmt.muted(fmt.when(e.at)), e.aer) for e in ended],
                                 lambda aer: self.carry_out(name, [aer]), "no Run of this work dir has ended")
        if name == "reinstate":
            folder = paths.work_root() / "archives"
            packed = sorted(folder.glob("*.tar.gz"), reverse=True)
            return self.app.pick("Reinstate which archive?", [Choice(p.name, fmt.muted(paths.human_size(p.stat().st_size)), p.name) for p in packed],
                                 lambda file: self.carry_out(name, [file]), "no archive in this work dir's archives/")
        if self.chosen is None:
            return self.app.notify("there is no library yet", severity="warning")
        self.carry_out(name, [self.chosen])

    def carry_out(self, name: str, words: list[str]) -> None:
        self.show(True)
        self.query_one(Output).carry_out(Line(self.known[name], words), paths.find_work(), done=lambda _: self.load())

    def open(self, name: str, words: list[str] | None = None) -> None:
        """An action asked for by its name elsewhere; `list` is the page itself."""
        if name == "list":
            return
        self.carry_out(name, words) if words else self.action_act(name)

    def show(self, output: bool) -> None:
        """What an action says, in the points' place, or the points."""
        self.query_one(Output).display = output
        self.query_one("#points-of").display = not output

    def back(self) -> bool:
        """What an action said is over the points: back to them."""
        if not self.query_one(Output).display:
            return False
        self.show(False)
        self.home()
        return True

    def action_copy(self) -> None:
        self.query_one(Output).action_copy()

    def action_copy_said(self) -> None:
        self.query_one(Output).action_copy_said()

    def enter(self) -> None:
        self.load()
        self.home()

    def home(self) -> None:
        self.query_one("#shelves Rows", Rows).focus(scroll_visible=False)
