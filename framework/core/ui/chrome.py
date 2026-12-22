"""The app's frame (round 68; design 34 § The frame): the top bar, the rail, the key bar, and what opens over a page:
a list to pick from, a yes or no, the keys, a plan's words."""

from __future__ import annotations

from typing import Callable

from textual import events, on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen


from core.ui import formatting as fmt
from core.ui.commands import RAIL
from core.ui.widgets.chips import Chip, Chips
from core.ui.widgets.output import Output
from core.ui.widgets.picker import Choice, Picker
from core.ui.widgets.text import Text


def slug(page: str) -> str:
    return page.replace(" ", "-")


class WorkName(Text):
    """The work dir in front; a click changes it."""
    def on_click(self) -> None:
        self.app.action_workdir()


class TopBar(Horizontal):
    def __init__(self):
        super().__init__(id="top")
        self.work, self.live, self.counts = "", 0, ""

    def compose(self) -> ComposeResult:
        yield Text(id="name", markup=False)
        yield WorkName(id="work")

    def draw(self) -> None:
        big = self.app.size.height >= 40 and self.app.size.width >= 100
        self.set_class(big, "big")
        self.query_one("#name", Text).update(fmt.BANNER if big else fmt.SMALL)
        live = f"   [bold $primary]{self.live} live[/]" if self.live else ""
        self.query_one("#work", Text).update(f"work dir [bold $foreground]{fmt.esc(self.work)}[/] ▾{live}\n{fmt.esc(self.counts)}")


class Nav(Text):
    def __init__(self, page: str):
        super().__init__(page, id=f"nav-{slug(page)}", classes="nav" + (" first" if page == "results" else ""))
        self.page = page

    def on_click(self) -> None:
        self.app.go(self.page)


class Rail(Vertical):
    def __init__(self):
        super().__init__(id="rail")

    def compose(self) -> ComposeResult:
        for page in RAIL:
            yield Nav(page)

    def draw(self, page: str, live: int, watching: bool) -> None:
        for nav in self.query(Nav):
            nav.set_class(nav.page == page, "on")
            note = f"{live:>6}" if nav.page == "runs" and live else "     ●" if nav.page == "watch" and watching else ""
            nav.update(f"{nav.page}{note}")


class KeyBar(Text):
    """The keys of the page in front, then the app's; a click on one is its press."""
    APP = (("[ ]", "page"), ("ctrl+p", "any command"), ("t", "theme"), ("?", "keys"), ("q", "quit"))
    PRESSES = {"enter": "enter", "/": "slash", "?": "question_mark", "[ ]": "right_square_bracket", "+ −": "plus", "↑↓": "down"}

    def __init__(self):
        super().__init__(id="keys")
        self.places: list[tuple[int, int, str]] = []

    def draw(self, keys: tuple[tuple[str, str], ...], said: str = "") -> None:
        text, x, self.places = "", 0, []
        size = lambda pairs: sum(len(k) + len(w) + 4 for k, w in pairs)
        room, common = min(self.app.size.width, fmt.FRAME) - 4, list(self.APP)
        own = [k for k in keys if k[0] != "↑↓"] if size(keys) + size(common) > room else list(keys)
        while len(common) > 2 and size(own) + 4 + size(common) > room:   # the page's own stay; ? has them all
            common.pop(next((n for n, k in enumerate(common) if k[0] in ("t", "[ ]", "ctrl+p")), 0))
        while own and size(own) + 4 + size(common) > room:
            own.pop()
        for part in (own, common):
            if part is common and own:
                text += "[$panel]│[/]   "
                x += 4
            for key, word in part:
                self.places.append((x, x + len(key) + len(word) + 1, self.PRESSES.get(key, key)))
                text += f"[bold $foreground]{fmt.esc(key)}[/] {word}   "
                x += len(key) + len(word) + 4
        self.update(text + said)

    def on_click(self, event: events.Click) -> None:
        at = event.get_content_offset(self)
        for start, end, key in self.places if at is not None else ():
            if start <= at.x < end:
                self.app.simulate_key(key)


class Over(ModalScreen):
    """What opens over a page; `escape` closes it."""
    BINDINGS = [Binding("escape", "dismiss", "back"), Binding("ctrl+c", "app.quit", show=False, priority=True)]


class PickScreen(Over):
    def __init__(self, title: str, choices: list[Choice], then: Callable[[str], None], said: str = ""):
        super().__init__()
        self.words, self.choices, self.then, self.said = title, choices, then, said

    def compose(self) -> ComposeResult:
        yield Picker(self.words, classes="over")

    def on_mount(self) -> None:
        picker = self.query_one(Picker)
        picker.show(self.words, self.choices, said=self.said)
        picker.rows.focus()

    @on(Picker.Chosen)
    def _chosen(self, event: Picker.Chosen) -> None:
        event.stop()
        self.dismiss()
        self.then(event.value)


class AskScreen(Over):
    """A question in the key bar's place: `enter` is yes, `escape` no."""
    BINDINGS = [Binding("enter,y", "yes", "yes"), Binding("n", "dismiss", "no")]

    def __init__(self, question: str, yes: str, then: Callable[[], None]):
        super().__init__(classes="asking")
        self.question, self.yes, self.then = question, yes, then

    def compose(self) -> ComposeResult:
        with Horizontal(id="ask"):
            yield Text(self.question, id="question", markup=False)
            yield Chips([("", [Chip("yes", f"enter  {self.yes}", tone="danger"), Chip("no", "esc  no")])], id="answers")

    def on_mount(self) -> None:
        self.query_one(Chips).can_focus = False

    @on(Chips.Pressed)
    def _pressed(self, event: Chips.Pressed) -> None:
        event.stop()
        self.action_yes() if event.key == "yes" else self.dismiss()

    def action_yes(self) -> None:
        self.dismiss()
        self.then()


class KeysScreen(Over):
    """Every key, by page (`?`)."""
    BINDINGS = [Binding("question_mark,q,enter", "dismiss", "back")]

    def __init__(self, groups: list[tuple[str, tuple[tuple[str, str], ...]]]):
        super().__init__()
        self.groups = groups

    def compose(self) -> ComposeResult:
        with VerticalScroll(classes="card over"):
            yield Text("Keys", classes="title")
            lines = []
            for name, keys in self.groups:
                lines += [fmt.row(name if n == 0 else "", f"[bold]{fmt.esc(f'{key:<8}')}[/] {word}") for n, (key, word) in enumerate(keys)]
                lines.append(fmt.row("", ""))
            yield Text("\n".join(lines[:-1]), classes="pad")


class PlanScreen(Over):
    """What `run` says without running: the plan, why, the resolved values; and a launch as it begins."""
    BINDINGS = [Binding("y", "copy", "copy")]
    TABS = (("--plan", "Plan"), ("--why", "Why"), ("--show-config", "Resolved values"))

    def __init__(self, start: Callable[[Output, str], None], tab: str = ""):
        super().__init__()
        self.start, self.tab = start, tab

    def compose(self) -> ComposeResult:
        with Vertical(classes="over plan"):
            if self.tab:
                yield Chips(self.chips(), classes="chips tabs")
            yield Output()

    def chips(self) -> list[tuple[str, list[Chip]]]:
        return [("", [Chip(flag, word, on=flag == self.tab) for flag, word in self.TABS])]

    def on_mount(self) -> None:
        self.start(self.query_one(Output), self.tab)

    @on(Chips.Pressed, ".tabs")
    def _tab(self, event: Chips.Pressed) -> None:
        event.stop()
        if self.query_one(Output).going:
            return
        self.tab = event.key
        self.query_one(".tabs", Chips).show(*self.chips())
        self.start(self.query_one(Output), self.tab)

    def action_copy(self) -> None:
        self.query_one(Output).action_copy()
