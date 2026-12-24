"""The Runs page (round 68; design 34 · 01 § Runs): two cards, Past and under it Current, the newest Run last in each,
as a terminal scrolls (V767). A Run is two lines; the selected one opens in place to its attempts, its stages and what
can be done with it."""

from __future__ import annotations

from pathlib import Path

from textual import events, on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll


from core.ui import formatting as fmt
from core.ui import runs_facts
from core.ui.runs_facts import Facts, Found
from core.ui.widgets.chips import Chip, Chips
from core.ui.widgets.text import Text

LIMITS = {"5": (5, None), "10": (10, None), "20": (20, None), "50": (50, None), "week": (None, 7), "month": (None, 30)}
STATES = ("all", "done", "failed", "stopped")


class Entry(Vertical, can_focus=True):
    """A Run: its two lines, and once selected what is under them."""
    BINDINGS = [Binding("up", "step(-1)", show=False), Binding("down", "step(1)", show=False),
                Binding("enter", "enter", show=False)]

    def __init__(self, facts: Facts):
        super().__init__(classes="entry")
        self.facts = facts

    def compose(self) -> ComposeResult:
        yield Text(classes="facts two")

    def on_mount(self) -> None:
        self.draw()

    def draw(self) -> None:
        f = self.facts
        said = fmt.STATES.get(f.state, (f.state.upper(), ""))[0]
        name = (fmt.muted(f.title + ": ") if f.title else "") + f"[bold]{fmt.esc(f.entry.aer)}[/]"
        self.query_one(".two", Text).update(fmt.row(f.margins[0], fmt.state(f.state) + " " * max(1, 9 - len(said)) + name)
                                              + "\n" + fmt.row(f.margins[1], f.line))
        if self.is_open:
            self.query_one(".more", Text).update("\n".join([*(fmt.row(m, b) for m, b in f.more), fmt.row("", "")]))
            self.query_one(Chips).show(*[(word, [Chip(key, label, tone="danger" if key in ("ask:stop", "ask:kill") else "")
                                                 for key, label in acts]) for word, acts in f.acts])

    @property
    def is_open(self) -> bool:
        return bool(self.query(".more"))

    async def open(self) -> None:
        if not self.is_open:
            self.add_class("on")
            await self.mount(Text(classes="facts more"), Chips(margin=True, apart=1, classes="does"))
            self.draw()

    async def close(self) -> None:
        self.remove_class("on")
        await self.query(".more, .does").remove()

    def on_focus(self) -> None:
        self.page.select(self.facts.entry.record)

    @property
    def page(self) -> "RunsPage":
        return next(a for a in self.ancestors if isinstance(a, RunsPage))

    def on_click(self, event: events.Click) -> None:
        self.focus()

    def action_step(self, by: int) -> None:
        self.page.step(self, by)

    def action_enter(self) -> None:
        """Into what can be done with it."""
        for chips in self.query(Chips):
            chips.focus()

    @on(Chips.Pressed)
    def _act(self, event: Chips.Pressed) -> None:
        event.stop()
        self.page.select(self.facts.entry.record)
        self.app.act(self.facts.entry, event.key)


class RunsPage(VerticalScroll, can_focus=False):
    KEYS = (("↑↓", "choose"), ("enter", "what to do with it"), ("w", "watch"))
    BINDINGS = [Binding("w", "watch", "watch")]

    def __init__(self):
        super().__init__(id="p-runs", classes="page")
        self.limit, self.state = "10", "all"
        self.found: Found | None = None
        self.chosen: Path | None = None

    def compose(self) -> ComposeResult:
        yield Text(id="old")
        with Vertical(classes="sides"):
            for key, title in (("past", "Past"), ("current", "Current")):
                with Vertical(id=key, classes="card runs"):
                    with Horizontal(classes="titleRow"):
                        yield Text(title, classes="title")
                        if key == "past":
                            yield Chips(self.filters(), id="filters", classes="filters")
                    yield Vertical(classes="entries")

    def filters(self) -> list[tuple[str, list[Chip]]]:
        return [("", [Chip(k, f"latest {k}" if k == next(iter(LIMITS)) else k, on=k == self.limit, tone="quiet") for k in LIMITS]
                 + [Chip(f"state:{k}", k, on=k == self.state, tone="quiet") for k in STATES])]

    @on(Chips.Pressed, "#filters")
    def _filter(self, event: Chips.Pressed) -> None:
        event.stop()
        self.release_anchor()                          # the filters stay in view under the hand
        if event.key.startswith("state:"):
            self.state = event.key.partition(":")[2]
        else:
            self.limit = event.key
        self.query_one("#filters", Chips).show(*self.filters())
        self.app.look()

    def asked_for(self) -> dict:
        """What the look at the Runs is to keep."""
        limit, days = LIMITS[self.limit]
        return {"limit": limit, "days": days, "state": "" if self.state == "all" else self.state}

    async def show(self, found: Found) -> None:
        self.found = found
        current, past = [f for f in found.facts if f.going], [f for f in found.facts if not f.going]
        if self.chosen not in [f.entry.record for f in found.facts]:
            self.chosen = found.facts[-1].entry.record if found.facts else None
        held = self.has_focus_within                   # an entry taken away would hand the focus, and so the choice, to its neighbour
        if held and any(e.facts.entry.record not in [f.entry.record for f in there] for e, there in
                        [(e, current if e.query_ancestor("#current, #past").id == "current" else past) for e in self.query(Entry)]):
            self.screen.set_focus(None)
        await self.fill("past", "Past", past, "no Run has ended here yet" if self.state == "all" else f"no {self.state} Run")
        await self.fill("current", "Current", current, "nothing is running")
        self.query_one("#old", Text).display = bool(found.old)
        self.query_one("#old", Text).update(fmt.muted(f"  {found.old} Heimdall 2 Run{'s' if found.old > 1 else ''} not listed: `heimdall runs` says how to bring them over") if found.old else "")
        for entry in self.query(Entry):
            if entry.facts.entry.record == self.chosen:
                await entry.open()
                self.app.selected = entry.facts.entry
                if held and self.screen.focused is None:
                    entry.focus()
            elif entry.is_open:
                await entry.close()

    async def fill(self, card: str, title: str, facts: list[Facts], nothing: str) -> None:
        """A card's entries: a Run that is there already keeps its entry, only what came is made and what went goes."""
        box = self.query_one(f"#{card} .entries")
        self.query_one(f"#{card} .title", Text).update(f"{title} · {len(facts)}" if facts else title)
        there = {e.facts.entry.record: e for e in box.children if isinstance(e, Entry)}
        wanted = [f.entry.record for f in facts]
        with self.app.batch_update():
            if list(there) != wanted:
                for child in list(box.children):
                    if not isinstance(child, Entry) or child.facts.entry.record not in wanted:
                        await child.remove()
                for n, f in enumerate(facts):
                    entry = there.get(f.entry.record)
                    if entry is None:
                        await box.mount(Entry(f), **({"before": n} if n < len(box.children) else {}))
                    elif box.children[n] is not entry:
                        box.move_child(entry, before=n)
            if not facts and not box.children:
                await box.mount(Text(fmt.row("", fmt.muted(nothing)), classes="entry first"))
            for n, entry in enumerate(e for e in box.children if isinstance(e, Entry)):
                entry.set_class(n == 0, "first")
                entry.facts = facts[n]
                entry.draw()

    def select(self, record: Path) -> None:
        if record != self.chosen:
            self.chosen = record
            self.run_worker(self._select(), group="select", exclusive=True)

    async def _select(self) -> None:
        for entry in self.query(Entry):
            if entry.facts.entry.record == self.chosen:
                self.app.selected = entry.facts.entry
                await entry.open()
                self.call_after_refresh(entry.scroll_visible, animate=False)
            elif entry.is_open:
                await entry.close()

    def step(self, entry: Entry, by: int) -> None:
        them = list(self.query(Entry))
        them[max(0, min(len(them) - 1, them.index(entry) + by))].focus()

    def back(self) -> bool:
        """From a Run's buttons, or the filters, to the Run."""
        if not isinstance(self.screen.focused, Chips):
            return False
        self.home()
        return True

    def enter(self) -> None:
        """The page comes to the front: the focus on its chosen Run, in view; the page's end when that is the last."""
        self.home()
        them = list(self.query(Entry))
        if them and them[-1].facts.entry.record == self.chosen:
            self.anchor()                              # and stays there, whatever comes, until one scrolls up
        elif entry := next((e for e in them if e.facts.entry.record == self.chosen), None):
            self.call_after_refresh(entry.scroll_visible, animate=False)

    def home(self) -> None:
        for entry in self.query(Entry):
            if entry.facts.entry.record == self.chosen:
                entry.focus(scroll_visible=False)

    def action_watch(self) -> None:
        if self.app.selected is not None:
            self.app.act(self.app.selected, "watch")
