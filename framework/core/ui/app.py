"""The app (round 68; design 34, from the prototype): one frame round its pages. It reads files, writes asks, and does
everything else by the command whose line it shows (`core.ui.child`). It opens no socket, and leaving it changes nothing
of a Run. `core.cli.app` opens it and gives it the commands, which stand above it."""

from __future__ import annotations

import os
import re
import shlex
import subprocess
import time
from functools import partial
from pathlib import Path
from typing import Callable

from textual import events
from textual.app import App, ComposeResult, SuspendNotSupported
from textual.binding import Binding
from textual.command import DiscoveryHit, Hit, Hits, Provider
from textual.containers import Horizontal
from textual.widgets import ContentSwitcher, Input

from core.execution import asks
from core.primitives import paths
from core.primitives.errors import HeimdallError
from core.ui import commands, runs_facts, settings
from core.ui import formatting as fmt
from core.ui.child import ROOTS, Child, environment, heimdall
from core.ui.chrome import AskScreen, KeyBar, KeysScreen, PickScreen, PlanScreen, Rail, TopBar, slug
from core.ui.commands import Command, Line
from core.ui.runs_facts import Found, work_of
from core.ui.screens.command import CommandPage
from core.ui.screens.jobs import JobsPage
from core.ui.screens.library import LibraryPage
from core.ui.screens.sites import SitesPage
from core.ui.screens.run import RunPage
from core.ui.screens.runs import RunsPage
from core.ui.screens.watch import WatchPage
from core.ui.widgets.output import Output
from core.ui.widgets.picker import Choice
from core.watcher import find
from core.watcher.runs import RunEntry

#: The Runs are looked for again every so many refreshes: a scan of every work dir costs more than one Run's files.
SCAN_EVERY = 5
#: Commands that only read: a Run's button runs them at once.
READS = ("show", "log")
#: The commands that `heimdall -c <command>` runs once its form is open: they change nothing.
TELLS = (*READS, "rank", "diff", "check", "explain", "tools", "where")
#: What an ask that ends something does, said with the question.
ENDS = {"stop": "What runs now finishes, nothing new starts.", "kill": "What runs now ends at once, unfinished.",
        "cancel": "It ends at once, unfinished."}
#: Under so many columns the cards have less air in them.
NARROW = 110
#: What `core.execution.initiator.follow` says of a Run it launched.
LAUNCHED = re.compile(r"(\S+/\S+/\S+): attempt (\d+) launched\b")


class Anything(Provider):
    """ctrl+p: every command with its help, the pages, the live Runs."""
    def every(self) -> list[tuple[str, str, Callable]]:
        app = self.app
        out = [(f"{' '.join(c.words)}", c.help, partial(app.open_command, name)) for name, c in app.known.items()
               if name not in commands.LEFT_OUT]
        out += [(f"{page} (page)", "", partial(app.go, page)) for page in commands.RAIL]
        out += [(f"watch {e.aer}", "a live Run", partial(app.act, e, "watch")) for e in (app.found.live if app.found else [])]
        return out

    async def discover(self) -> Hits:
        for name, about, then in self.every():
            yield DiscoveryHit(name, then, help=about)

    async def search(self, query: str) -> Hits:
        matcher = self.matcher(query)
        for name, about, then in self.every():
            score = max(matcher.match(name), 0.6 * matcher.match(about) if about else 0)
            if score > 0:
                yield Hit(score, matcher.highlight(name), then, help=about)


class HeimdallApp(App):
    CSS_PATH = fmt.TCSS
    TITLE = "Heimdall"
    AUTO_FOCUS = ""
    COMMANDS = {Anything}
    BINDINGS = [
        Binding("escape,q", "back", "close"), Binding("ctrl+c", "leave", "copy, or close", priority=True, show=False),
        Binding("t", "theme", "theme"), Binding("question_mark", "keys", "keys"), Binding("W", "workdir", "work dir"),
        Binding("left_square_bracket", "page(-1)", show=False), Binding("right_square_bracket", "page(1)", show=False),
        Binding("plus,equals_sign", "density(1)", show=False), Binding("minus", "density(-1)", show=False),
    ]

    def __init__(self, known: dict[str, Command], *, page: str | None = None, record: Path | None = None, job: str | None = None,
                 command: list[str] | None = None, candidates: Callable = lambda *_: ([], "plain"), given: dict | None = None, live: bool = True,
                 lost_after: float = 60.0):
        super().__init__()
        for theme in fmt.load_themes():
            self.register_theme(theme)
        self.given = given or settings.defaults()
        self.theme = f"rajnoor-{self.given['theme']}"
        self.density = self.given["density"]
        self.known, self.candidates, self.live = known, candidates, live
        self.page = page or "run"
        self.first_record, self.first_job, self.lost_after = record, job, lost_after
        self.found: Found | None = None
        self.selected: RunEntry | None = None
        self.asked: set[Path] = set()                  # the Runs a stop was asked of, from here
        self.reader = find.Reader()                    # the live Runs' states, between two looks
        self.ticks = 0
        self.first_command = command                   # a command line to open its form with, `heimdall` left out
        self.go_to: Path | None = None                 # the work dir to begin again in, once left
        self.unread, self.unread_since = "", 0.0       # why the Runs cannot be read, and since when (time.time)
        self.working: list[Child] = []                # the commands at work, whichever page began them

    def compose(self) -> ComposeResult:
        yield TopBar()
        with Horizontal(id="body"):
            yield Rail()
            with ContentSwitcher(id="pages", initial=f"p-{slug(self.page)}"):
                yield RunPage(self.known["run"])
                yield RunsPage()
                yield WatchPage(self.first_record, lost_after=self.lost_after)
                yield JobsPage(self.first_job)
                for page in commands.PAGES:
                    yield {"sites": SitesPage, "library": LibraryPage}.get(page, CommandPage)(page, self.known)
        yield KeyBar()

    def on_mount(self) -> None:
        self.fit()
        self.look()
        self.run_worker(self.watch_page.tick(), group="tick")
        self.call_after_refresh(self.go, self.page)
        if self.first_command:
            self.call_after_refresh(self.open_line, *self.first_command)
        if self.live:
            self.set_interval(float(self.given["refresh"]), self.tick)

    # ── the frame ──

    @property
    def watch_page(self) -> WatchPage:
        return self.screen_stack[0].query_one(WatchPage)

    async def on_key(self, event: events.Key) -> None:
        """A page's keys also while nothing in it has the focus: right after a launch, or once what had it is gone."""
        if self.focused is not None or self.screen is not self.screen_stack[0]:
            return
        page = self.base(f"#p-{slug(self.page)}")
        for binding in Binding.make_bindings(page.BINDINGS):
            if binding.key == event.key:
                event.stop()
                await self.run_action(binding.action, page)
                return

    def base(self, kind):
        return self.screen_stack[0].query_one(kind)

    async def press_key(self, key: str) -> None:
        """A click on the key bar: what the key does on the page in front, whatever has the focus (a letter pressed for
        it would be typed into the field one is in)."""
        page = self.base(f"#p-{slug(self.page)}")
        for node in (page, self):
            for binding in Binding.make_bindings(node.BINDINGS):
                if binding.key == key:
                    await self.run_action(binding.action, node)
                    return
        if isinstance(self.focused, Input):
            page.home()
        self.simulate_key(key)

    def on_resize(self) -> None:
        self.fit()

    def fit(self) -> None:
        """The window's size as classes the style reads. A page is one column, its panels one over the other, and what it
        does not need of the width is left at the sides; a low window shows a page's panels one at a time."""
        first = self.screen_stack[0]
        first.set_class(self.size.width < NARROW, "narrow")
        first.styles.padding = (0, max(0, self.size.width - fmt.FRAME) // 2)
        first.set_class(self.size.height < 30, "short")
        first.set_class(self.size.height < 40, "low")
        self.draw_frame()
        if self.watch_page.now is not None:
            self.watch_page.draw_head()

    def draw_frame(self) -> None:
        live = self.found.live if self.found else []
        top, work = self.base(TopBar), paths.find_work()
        top.work = runs_facts.titles().get(work, work.name) if work else "none"
        top.live = len(live)
        errands = self.base(RunPage).names
        top.counts = f"{len({n.split('/')[0] for n, *_ in errands})} assignments · {len(errands)} errands" if errands else ""
        top.draw()
        self.base(Rail).draw(self.page, len(live), any(e.record == self.watch_page.record for e in live))
        page = self.base(f"#p-{slug(self.page)}")
        self.base(KeyBar).draw(page.KEYS, f"[$error]the Runs are not read since {fmt.clock(self.unread_since * 1000)}[/]" if self.unread else "")

    def go(self, page: str) -> None:
        self.page = page
        self.base(ContentSwitcher).current = f"p-{slug(page)}"
        self.draw_frame()
        front = self.base(f"#p-{slug(page)}")
        if page == "watch" and front.record is None and self.selected is not None and self.selected.live:
            self.run_worker(self._watch(self.selected.record), group="tick")
        elif page == "watch":
            self.run_worker(front.tick(), group="tick")
        front.enter()

    def action_page(self, by: int) -> None:
        self.go(commands.RAIL[(commands.RAIL.index(self.page) + by) % len(commands.RAIL)])

    def action_theme(self) -> None:
        self.theme = "rajnoor-dark" if self.theme == "rajnoor-light" else "rajnoor-light"

    def action_density(self, by: int) -> None:
        if self.page == "watch":
            at = settings.DENSITIES.index(self.density) + by
            self.density = settings.DENSITIES[max(0, min(len(settings.DENSITIES) - 1, at))]
            self.run_worker(self.watch_page.tick(), group="tick")

    def action_keys(self) -> None:
        page = self.base(f"#p-{slug(self.page)}")
        mine = (*page.KEYS, *((("k", "kill, once asked to stop"), ("f o g", "foremen, points, log")) if self.page == "watch" else ()))
        self.push_screen(KeysScreen([(self.page, mine), ("everywhere", (
            ("[ ]", "the page before, the next"), ("ctrl+p", "any command, by a part of its name"), ("tab", "the next part of the page"),
            ("esc", "close what is on top, one a press; at the end the console: no Run is stopped"), ("q", "as esc, but typed in a field"),
            ("ctrl+c", "copy what is selected; with nothing selected, close the console"), ("W", "another work dir"), ("t", "light or dark")))]))

    def pick(self, title: str, choices: list[Choice], then: Callable[[str], None], said: str = "") -> None:
        self.push_screen(PickScreen(title, choices, then, said))

    def confirm(self, question: str, yes: str, then: Callable[[], None], *, about: str = "", no: str = "No", danger: bool = True) -> None:
        self.push_screen(AskScreen(question, yes, then, about=about, no=no, danger=danger))

    def copy(self, text: str, what: str) -> None:
        if not text.strip():
            return self.notify("nothing to copy yet", severity="warning")
        self.copy_to_clipboard(text)
        self.notify(f"copied {what}")

    async def action_back(self) -> None:
        """`esc`: what is on top is closed, one a press: a screen over the page, then what is open in the page; at the end the console."""
        if self.screen is not self.screen_stack[0]:
            self.pop_screen()
        elif not self.base(f"#p-{slug(self.page)}").back():
            await self.action_quit()

    async def action_leave(self) -> None:
        """`ctrl+c`: what is selected is copied; with nothing selected, the console is closed, or its question answered yes."""
        field = self.focused if isinstance(self.focused, Input) else None
        if chosen := (field.selected_text if field is not None else "") or self.screen.get_selected_text():
            return self.copy(chosen, "what is selected")
        await self.action_quit()

    async def action_quit(self) -> None:
        """Leaves; the commands still at work are asked about first, since they would end with the app."""
        going = [child for child in self.working if child.going and not child.stays]
        if not going or isinstance(self.screen, AskScreen) and self.screen.then == self.leave_with:
            return self.leave_with()
        one = len(going) == 1
        self.confirm("Close the console?" if one else f"Close the console? {len(going)} commands are at work.", "End it and close" if one else "End them and close",
                     self.leave_with, no="Keep working",
                     about="\n".join([("This command is" if one else "These are") + " still at work, and would end with it:", *(f"  [bold]heimdall {fmt.esc(shlex.join(c.argv))}[/]" for c in going)]))

    def leave_with(self) -> None:
        for child in self.working:
            if not child.stays:
                child.end()
        self.exit()

    # ── the Runs ──

    def tick(self) -> None:
        self.ticks += 1
        if self.page == "watch" and self.watch_page.record is not None:
            self.run_worker(self.watch_page.tick(), group="tick", exclusive=True)
        if self.page == "jobs":
            self.base(JobsPage).tick()
        if self.page == "run" and self.ticks % 2 == 0:
            self.base(RunPage).look()
        if self.ticks % SCAN_EVERY == 0 or (self.page == "runs" and self.found and self.found.live):
            self.look()

    def look(self) -> None:
        """The Runs this machine knows, read beside the page."""
        self.run_worker(self._look, thread=True, group="look", exclusive=True, exit_on_error=False)

    def _look(self) -> None:
        try:
            found = runs_facts.look(self.reader, asked=self.asked, **self.base(RunsPage).asked_for())
        except (HeimdallError, OSError) as error:
            self.call_from_thread(self.not_looked, str(error))
            return
        self.call_from_thread(self.have_looked, found)

    def not_looked(self, why: str) -> None:
        """Said once, and then kept in the key bar: the Runs are read every few seconds."""
        if why != self.unread:
            self.notify(why, severity="error")
            self.unread, self.unread_since = why, self.unread_since if self.unread else time.time()
            self.draw_frame()

    async def have_looked(self, found: Found) -> None:
        first, self.found, self.unread = self.found is None, found, ""
        await self.base(RunsPage).show(found)
        self.draw_frame()
        if self.watch_page.record is None:
            await self.watch_page.tick()
        for page in self.screen_stack[0].query(CommandPage):
            if page.display and page.id == f"p-{slug(self.page)}":
                page.serve()
        if first and self.page in ("runs", "watch"):
            self.base(f"#p-{self.page}").enter()

    async def _watch(self, record: Path) -> None:
        await self.watch_page.watch_record(record)
        self.watch_page.enter()
        self.draw_frame()

    def act(self, entry: RunEntry, key: str) -> None:
        """A Run's button: watch it, ask it something, or a command about it."""
        self.selected, self.base(RunsPage).chosen = entry, entry.record
        if key == "watch":
            self.page = "watch"
            self.base(ContentSwitcher).current = "p-watch"
            self.run_worker(self._watch(entry.record), group="tick")
        elif key.startswith("ask:"):
            self.ask(entry.record, entry.aer, key.partition(":")[2])
        elif key == "run":
            if work_of(entry) not in (None, paths.find_work()):
                return self.notify(f"it is of another work dir: go there first (W), then run {entry.aer}", severity="warning")
            self.go("run")
            self.base(RunPage).give(Line(self.known["run"], [entry.aer]))
        else:
            name, *flags = key.split()
            self.open_command(name, [entry.aer, *flags], work_of(entry), run=name in READS)

    def open_line(self, name: str, *words: str) -> None:
        """`heimdall -c name words`: its page, its form filled in; one that only tells is run too."""
        if name == "run":
            self.go("run")
            return self.base(RunPage).give(commands.parse(self.known[name], shlex.join(["heimdall", name, *words])))
        self.open_command(name, list(words), run=name in TELLS)

    def open_command(self, name: str, words: list[str] | None = None, work: Path | None = None, run: bool = False) -> None:
        if name in ("run", "runs"):
            return self.go(name)
        page = next(p for p, names in commands.PAGES.items() if name in names)
        front = self.base(f"#p-{slug(page)}")
        if page == "library":
            self.go(page)
            return front.open(name, words)
        if words is None and not front.kept[name].text or words is not None or front.current != name:
            front.open(name, words, work, run)
        self.go(page)

    # ── asks ──

    def ask(self, record: Path, aer: str, verb: str, args: dict | None = None) -> None:
        """An ask of a live Run: what ends something is asked about first."""
        what = f"cancel {args['task']} of {aer}?" if args else f"{verb} {aer}?"
        if verb == "kill" and record not in self.asked and not self._stopping(record):
            return self.notify("stop it first (s): kill is for a Run that does not stop", severity="warning")
        if verb in ("stop", "kill", "cancel"):
            return self.confirm(f"{what[0].upper()}{what[1:]}", {"stop": "Stop it", "kill": "Kill it", "cancel": "Cancel the task"}[verb],
                                partial(self.send, record, aer, verb, args), about=ENDS[verb], no="Keep it running")
        self.send(record, aer, verb, args)

    def _stopping(self, record: Path) -> bool:
        return any(f.entry.record == record and f.state == "stopping" for f in (self.found.facts if self.found else []))

    def send(self, record: Path, aer: str, verb: str, args: dict | None = None) -> None:
        """The ask as a file where a staff reads it; else, and a kill, by the command, which also ends Slurm's jobs."""
        if verb == "stop":
            self.asked.add(record)
        if verb != "kill" and (record / "live" / "endpoint").exists() and find.awaited(record) is None:
            path = asks.write(record, verb, args)
            self.notify(f"asked {verb}: {path.name}")
            return self.look()
        flags = {"stop": ["-s"], "kill": ["-s", "--force"], "pause": ["-p"], "resume": ["-r"], "cancel": ["-c", (args or {}).get("task", "")]}[verb]
        self.run_worker(self._send(["runs", *flags, aer], record), group="asks", exit_on_error=False)

    async def _send(self, argv: list[str], record: Path) -> None:
        """`heimdall runs …` in the Run's own work dir, which alone it looks in: another may have a Run of that name."""
        child = Child(argv, record.parents[3])
        code = await child.run(lambda line: None, env={"HEIMDALL_WORKDIRS": os.devnull})
        self.notify(child.said()[-600:] or f"heimdall {' '.join(argv)}: exit {code}", severity="information" if code == 0 else "error")
        self.look()

    # ── the Run page's commands ──

    def say_plan(self, line: Line) -> None:
        says = [f for f in ("--plan", "--why", "--show-config") if line.has(f)]
        def start(output: Output, tab: str) -> None:
            bare = line.without("--plan", "--why", "--show-config")
            output.carry_out(bare.toggled(tab) if tab else line, paths.find_work())
        self.push_screen(PlanScreen(start, "" if line.has("--card") else says[0] if says else "--plan",
                                    launch=lambda: self.base(RunPage).ask_launch(line.without("--plan", "--why", "--show-config", "--card"))))

    def launch(self, line: Line) -> None:
        """`heimdall run … --detach`, its words shown; begun, it is watched."""
        bare = line if line.has("--wait") or line.has("--detach") else line.toggled("--detach")

        def start(output: Output, _: str) -> None:
            output.carry_out(bare, paths.find_work(), done=self.launched)
        self.push_screen(PlanScreen(start))

    def launched(self, child: Child) -> None:
        """The Run the command says it launched, by name and attempt; another begun meanwhile is not taken for it."""
        if child.code == 0:
            self.run_worker(partial(self._launched, child.lines), thread=True, group="launched", exit_on_error=False)

    def _launched(self, lines: list[str]) -> None:
        said = next((m.groups() for m in map(LAUNCHED.match, lines) if m), None)
        if said is None:
            return
        record = paths.records_root().resolve() / said[0]
        entry = next((e for e in runs_facts.look(self.reader, detailed=False).entries
                      if e.record == record and e.attempt == int(said[1])), None)
        if entry is not None:
            self.call_from_thread(self.watch_new, entry)

    def watch_new(self, entry: RunEntry) -> None:
        if isinstance(self.screen, PlanScreen):
            self.pop_screen()
        self.act(entry, "watch")
        self.look()

    def step_aside(self, line: Line, work: Path | None) -> None:
        """A command that talks has the terminal to itself; the app waits, then comes back."""
        try:
            with self.suspend():
                print(f"\n$ {commands.compose(line)}\n", flush=True)
                code = subprocess.run(heimdall(line.argv()), cwd=work or Path.cwd(),
                                      env={k: v for k, v in environment(work).items() if k not in ("COLUMNS", "NO_COLOR")}).returncode
                input(f"\nexit {code}: enter goes back to the app ")
        except SuspendNotSupported:
            self.notify(f"this terminal cannot be lent: run it yourself: {commands.compose(line)}", severity="warning")
        except (EOFError, KeyboardInterrupt):
            pass
        self.refresh(layout=True)

    # ── the work dir ──

    def action_workdir(self) -> None:
        here = paths.find_work()
        choices = [Choice(str(path), fmt.muted(str(path)) + ("  [$primary]here[/]" if path == here else ""), title)
                   for path, title in runs_facts.titles().items() if (path / paths.MARKER_FILE).is_file()]
        self.pick("Which work dir?", choices, self.change_work, "none is registered: heimdall recognise adds one")

    def change_work(self, path: str) -> None:
        if Path(path) != paths.find_work():
            self.go_to = Path(path)
            self.exit()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()


def open_app(page: str | None = None, record: Path | None = None, *, job: str | None = None,
             command: list[str] | None = None, known: dict[str, Command], candidates: Callable) -> int:
    """The app on `page`, until it is left. None: as `[ui] open` says. Another work dir chosen in it begins it again there."""
    from core.execution import settings as run_settings
    given = settings.ui()
    paths.find_work()                                  # a $HEIMDALL_WORK that is none is said before the screen is taken
    if command:
        page = command[0] if command[0] in ("run", "runs") else next(p for p, names in commands.PAGES.items() if command[0] in names)
    if page is None:
        page = given["open"] if given["open"] != "auto" else \
            "runs" if runs_facts.look(find.Reader(), detailed=False).live else "run"
    app = HeimdallApp(known, page=page, record=record, job=job, command=command, candidates=candidates, given=given,
                      lost_after=float(run_settings.runs()["lost_after"]))
    app.run()
    if app.go_to is not None:
        env = {k: v for k, v in os.environ.items() if k not in ROOTS} | {paths.WORK_VAR: str(app.go_to)}
        again = heimdall([])
        os.chdir(app.go_to)
        os.execve(again[0], again, env)
    return app.return_code or 0
