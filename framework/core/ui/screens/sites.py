"""The Sites page (round 68): each site as a card with what is known of it here and what can be done with it, over the
site commands' forms. The app reaches no site itself: a button is a command, as everywhere."""

from __future__ import annotations

from dataclasses import replace

from textual import events, on
from textual.app import ComposeResult
from textual.containers import Vertical


from core.primitives.errors import HeimdallError
from core.ui import commands, sites_facts
from core.ui import formatting as fmt
from core.ui.commands import Command
from core.ui.screens.command import CommandPage
from core.ui.sites_facts import ACTS, SiteFacts
from core.ui.widgets.chips import Chip, Chips
from core.ui.widgets.text import Text

NONE = """[bold]No site yet[/]

A site is another machine that runs this work dir's studies, in a copy of it there: its twin.
Two tables make one, then the button [bold]Make the twin[/] appears here:

[$primary]{machine}[/]
  \\[sites.hpc]
  ssh  = \\["hpc"]              [$muted]# Hosts of ~/.ssh/config, tried in order[/]
  with = "slurm"              [$muted]# or direct[/]

[$primary]heimdall.toml, in the work dir[/]
  \\[sites.hpc]
  work = "/users/me/jets"     [$muted]# where its twin goes[/]"""


class SiteChips(Chips):
    """A site's buttons; an arrow past their first or last row goes to the next site."""
    def action_line(self, by: int) -> None:
        before = self.cursor
        super().action_line(by)
        if self.cursor == before:
            self.query_ancestor(SiteCard).page.step(by)


class SiteCard(Vertical):
    """A site: one line, and the chosen one open to what is known of it and its buttons."""
    def __init__(self, facts: SiteFacts):
        super().__init__(classes="site card")
        self.facts = facts

    def compose(self) -> ComposeResult:
        yield Text("\n".join(self.facts.lines), classes="facts")
        yield SiteChips([("", [Chip(key, label) for key, label in self.facts.acts])], classes="does")

    def give(self, facts: SiteFacts) -> None:
        self.facts = facts
        self.query_one(".facts", Text).update("\n".join(facts.lines))
        self.query_one(Chips).show(("", [Chip(key, label) for key, label in facts.acts]))

    def on_descendant_focus(self, event: events.DescendantFocus) -> None:
        self.page.select(self.facts.name)

    def on_click(self) -> None:
        if self.page.site != self.facts.name:
            self.page.select(self.facts.name)
            self.call_after_refresh(self.query_one(Chips).focus)

    @property
    def page(self) -> "SitesPage":
        return next(a for a in self.ancestors if isinstance(a, SitesPage))

    @on(Chips.Pressed)
    def _act(self, event: Chips.Pressed) -> None:
        event.stop()
        self.page.act(self.facts, event.key)

    @on(Chips.Pointed)
    def _pointed(self, event: Chips.Pointed) -> None:
        event.stop()


class SitesPage(CommandPage):
    def __init__(self, page: str, known: dict[str, Command]):
        try:
            self.sites, self.wrong = sites_facts.names(), ""
        except HeimdallError as error:
            self.sites, self.wrong = [], str(error)
        self.plain = {name: known[name] for name in commands.PAGES[page]}
        super().__init__(page, {name: self.with_sites(command) for name, command in self.plain.items()})
        self.site = self.sites[0] if self.sites else ""

    def with_sites(self, command: Command) -> Command:
        """The command with the sites as what its `site` may be, and a fetched Run as what `unify` takes."""
        return replace(command, positionals=tuple(
            replace(a, choices=tuple(self.sites)) if a.dest == "site" and self.sites else
            replace(a, kind="fetched") if (command.name, a.dest) == ("unify", "run") else a for a in command.positionals))

    def compose(self) -> ComposeResult:
        yield Vertical(id="sites")
        yield from super().compose()

    async def on_mount(self) -> None:
        await self.look()

    async def look(self) -> None:
        """The cards made anew from what is on disk; the focus stays with its site."""
        box = self.query_one("#sites")
        try:                                           # tried again each time: the file may have been put right since
            facts, names, self.wrong = sites_facts.every(), sites_facts.names(), ""
        except HeimdallError as error:
            facts, names, self.wrong = [], self.sites, str(error)
        if names != self.sites:
            self.sites, text = names, self.form.text
            self.site = self.site if self.site in names else next(iter(names), "")
            self.known = {name: self.with_sites(command) for name, command in self.plain.items()}
            self.form.set_command(self.known[self.current], text)
        cards = list(self.query(SiteCard))
        if cards and [c.facts.name for c in cards] == [f.name for f in facts]:
            for card, given in zip(cards, facts):
                card.give(given)
            return
        await box.remove_children()
        from core.primitives import paths
        await box.mount_all([SiteCard(f) for f in facts] or
                            [Text(f"[$error]{fmt.esc(self.wrong)}[/]" if self.wrong else NONE.format(machine=fmt.esc(str(paths.machine_file()))),
                                    classes="site card on none")])
        self.mark()

    def mark(self) -> None:
        for card in self.query(SiteCard):
            card.set_class(card.facts.name == self.site, "on")

    def select(self, name: str) -> None:
        """A site chosen: the form in front is about it."""
        if name == self.site:
            return
        self.site = name
        self.mark()
        arg = next((a for a in self.known[self.current].positionals if a.dest == "site"), None)
        if arg is not None and self.form.given.of(arg):
            self.form.given.put(arg, 0, name)
            self.form.take(self.form.given.line(self.form.line))
        self.query_one("Output").explain()

    def step(self, by: int) -> None:
        cards = list(self.query(SiteCard))
        at = [c.facts.name for c in cards].index(self.site) + by
        if 0 <= at < len(cards):
            self.select(cards[at].facts.name)
            self.call_after_refresh(cards[at].query_one(Chips).focus)

    def act(self, facts: SiteFacts, key: str) -> None:
        self.select(facts.name)
        _, name, words, runs, _ = ACTS[key]
        self.open(name, words.format(site=facts.name, errand=self.chosen()["errand"], slurm=" --with slurm" if facts.slurm else "").split(),
                  run=runs)
        if not runs:
            self.form.query_one(".acts").focus()

    def chosen(self) -> dict[str, str]:
        return super().chosen() | {"site": self.site}

    def start_with_the_run(self) -> None:
        """A form opened with nothing given is about the chosen site; `site` waits for what to do."""
        arg = next(iter(self.known[self.current].positionals), None)
        if self.site and arg is not None and arg.dest == "site":
            self.form.given.put(arg, 0, self.site)
            self.form.take(self.form.given.line(self.form.line))

    def enter(self) -> None:
        self.run_worker(self.look(), group="look", exclusive=True)
        cards = list(self.query(SiteCard))
        for card in cards:
            if card.facts.name == self.site:
                return card.query_one(Chips).focus(scroll_visible=False)
        super().enter()
