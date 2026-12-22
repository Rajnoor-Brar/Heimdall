"""The Watch page (round 68; design 34 · 01 § Watch; the prototype's job cards): one Run, from `core.watcher`, every
`[ui] refresh`: its header, and one of three views, its foremen as cards, its points, its staff's log.

Asks are files, written to `live/asks/` by `core.execution.asks` as the CLI writes them (`App.ask`). The page opens no
staff socket and works out no number: a bar is drawn from what a tool counted, and a share is the staff's own."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Callable

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, VerticalScroll
from textual.content import Content
from textual.widgets import ContentSwitcher

from core.logging import catalogue
from core.ui import formatting as fmt
from core.ui import runs_facts
from core.ui.widgets.chips import Chip, Chips
from core.ui.widgets.picker import Choice, Picker
from core.ui.widgets.rows import RULE, Rows
from core.ui.widgets.text import Text
from core.watcher import find, logs, view
from core.watcher.view import ForemanView, RunView, ToolView, WorkerView

VIEWS = ("foremen", "points", "log")
CRITS = catalogue.CRITICALITY[:4]
#: The seconds a worker between two tasks keeps its place on its card.
HOLD = 10.0
TONES = {"done": "success", "failed": "error", "queued": "muted", "running": "primary"}


def word_of(t: ToolView) -> str:
    return (t.phase or t.state if t.state == "running" else t.state).upper()


def times(elapsed: float | None, eta: float | None, wide: bool) -> str:
    """The margin of a task or a tool: how long it has run, how long it still needs."""
    said = [] if elapsed is None else [fmt.duration(elapsed)]
    if eta is not None and (wide or not said):
        said.append(f"ETA {fmt.duration(eta)}")
    return " / ".join(said)


def tool_rows(tools: tuple[ToolView, ...], wide: bool, full: bool, margin: int, width: int = 0) -> list[str]:
    """ETA 01:16:51 │ rivet   ANALYSING     800.0 ev/s    6.3M ━━━━━━━━  10.0M

    The numbers have a width of their own; the names and the states have the widest of this task's tools, and the
    bar what is left of `width`."""
    names = min(max((len(t.tag) for t in tools), default=0), 16 if wide else 9)
    states = max((len(word_of(t)) for t in tools), default=0)
    units = max((len(t.rate.unit or "/s") for t in tools if t.rate is not None and t.rate.value is not None), default=4)
    left = width - margin - 3 - names - states - units - 27             # the numbers, and what stands between
    size = max(6, min(20, left)) if width and wide else 20 if wide else 6
    out = []
    for t in tools:
        tone = TONES.get(t.state, "primary")
        name = t.tag if len(t.tag) <= names else t.tag[:names - 1] + "…"
        body = f"{fmt.esc(f'{name:<{names}}')}  [bold ${tone}]{fmt.esc(f'{word_of(t):<{states}}')}[/]"
        if t.count is None:
            body += "  " + fmt.muted("nothing counted yet" if t.state == "running" else "")
        else:
            body += "  " + fmt.muted(fmt.rate_fixed(t.rate, units))
            drawn = fmt.strip(t.count / t.total, size, tone) if t.total else ""
            if wide:
                body += f"  {fmt.fixed(t.count, whole=True)} "
                body += f"{drawn} {fmt.muted(fmt.fixed(t.total, whole=True))}" if drawn else fmt.muted("no total" if t.state == "running" else "")
            else:
                body += " " + (drawn or fmt.fixed(t.count, whole=True))
        if full and t.rate is not None and t.rate.method:
            body += "   " + fmt.muted(t.rate.method)
        out.append(fmt.row(times(None, t.eta_s if t.state == "running" else None, wide), body, width=margin))
    return out


class ForemanCard(Rows):
    """A foreman: two lines, and open its workers' tasks. `enter` or a click on its head folds it."""
    HEAD = "head"

    def __init__(self, name: str):
        super().__init__(classes="card foreman")
        self.foreman, self.is_open = name, False
        self.now: ForemanView | None = None
        self.drawn_as: tuple = ()
        self.held: dict[str, tuple[list[str], float]] = {}         # a worker's last lines, and when they were true
        self.held_as: tuple = ()

    @property
    def wide(self) -> bool:
        return self.content_size.width >= 80 or not self.content_size.width

    @property
    def margin(self) -> int:
        """Room for `01:00:42 / ETA 01:10:00`; on a narrow card for one of them."""
        return 23 if self.wide else 15

    def row(self, margin: str, body: str, bold: bool = False) -> str:
        return fmt.row(margin, body, bold, self.margin)

    def lit(self, owner) -> bool:
        """The card's border says that it is chosen; a worker in it is lit."""
        return owner != self.HEAD and super().lit(owner)

    def on_resize(self) -> None:
        if self.drawn_as:
            self.draw(*self.drawn_as)

    def draw(self, f: ForemanView, at: int, of: int, order: dict[str, int], density: str, ended: bool = False) -> None:
        self.now, self.drawn_as = f, (f, at, of, order, density, ended)
        wide = self.wide
        mark = ("▾ " if self.is_open else "▸ ") if f.workers and not ended else "  "
        digits = max(2, len(str(of)))
        said = "" if ended or f.state in ("up", "working") and f.pending is None else f"   {fmt.state('pending')}" if f.pending is not None \
            else f"   {fmt.state(f.state)}"
        said += f"   [bold $error]{f.unheard}[/]" if f.unheard else ""
        where = f.host or "not started"
        head = [self.row(f"{mark}foreman {at:0{digits}}/{of:0{digits}}", f"[bold]{fmt.esc(where)}[/]{said}", True)]
        if f.pending is not None:
            line = fmt.muted(f"waiting {view.waited(f.waited_s) if f.waited_s is not None else ''} for a node"
                             + (f" ({f.pending})" if f.pending else ""))
        else:
            t = f.totals
            parts = [] if t is None else [f"finished {t.done}"] if ended or not wide else [f"running {t.running}", f"finished {t.done}"]
            parts = [fmt.muted(p) for p in parts]
            if t is not None:                          # tries: the staff may make one again
                parts.append(f"[bold $error]failed {t.failed}[/]" if t.failed else fmt.muted("failed 0"))
            line = fmt.muted(" · ").join(parts if ended else [*parts, fmt.muted(fmt.rate_fixed(f.rate).rstrip())])
            line += fmt.muted(f" · job {f.job}" if f.job and self.content_size.width >= 100 else "")
        lines = head + [self.row("" if f.pending is not None else f"{f.slots} worker{'s' if f.slots != 1 else ''}" if ended else f"{f.busy} of {f.slots} busy", line)]
        owners: list = [self.HEAD, self.HEAD]
        if self.is_open and not ended:
            busy = []
            for w in f.workers:
                if made := self.hold(w, order, density, wide):
                    busy.append(w)
                else:
                    continue
                n = len(busy) - 1
                gap = [] if density == "compact" and n else [RULE] if self.app.size.height < 30 else ["", RULE, ""]
                lines += gap + made
                owners += [None] * len(gap) + [w.worker] * len(made)
            if idle := [w.worker for w in f.workers if w not in busy]:
                lines += ["", RULE, "", self.row("idle", fmt.muted(f"{len(idle)} worker{'s' if len(idle) > 1 else ''}: {', '.join(idle[:6])}{' …' if len(idle) > 6 else ''}"))]
                owners += [None] * 4
        self.show(lines, owners)

    def hold(self, w: WorkerView, order: dict[str, int], density: str, wide: bool) -> list[str]:
        """A worker's lines, as many as it had before; between two tasks its last ones for HOLD seconds, said to wait.
        So a card keeps its shape while its workers go from task to task. [] for one that is idle."""
        now = time.monotonic()
        if self.held_as != (density, wide):
            self.held, self.held_as = {}, (density, wide)
        before, at = self.held.get(w.worker, ([], 0.0))
        if w.task or w.state == "dead":
            made = self.worker(w, order, density, wide)
            made += [self.row("", "")] * (len(before) - len(made))
            self.held[w.worker] = made, now
            return made
        if before and now - at < HOLD:
            return [self.row("next task …", fmt.muted(Content.from_markup(before[0]).plain.partition("│ ")[2].strip())), *before[1:]]
        self.held.pop(w.worker, None)
        return []

    def worker(self, w: WorkerView, order: dict[str, int], density: str, wide: bool) -> list[str]:
        """A worker's task: its time, its place and its name, then a line a tool; one line in all when compact."""
        if w.state == "dead" and not w.task:
            return [self.row(w.worker, f"{fmt.state('lost')} its process is gone")]
        name, _, part = (w.point or w.task or "").partition("/shards/")
        digits = max(2, len(str(len(order))))
        what = f"point {order[name]:0{digits}}/{len(order):0{digits}}" if name in order else "stage"
        took = times(w.elapsed_s, w.eta.seconds if w.eta is not None else None, wide)
        shard = fmt.muted(f"  shard {w.shard or part}") if w.shard or part else ""
        if density == "compact":
            size = 26 if wide else 10
            shown = name if len(name) <= size else "…" + name[1 - size:]
            drawn = f"{fmt.strip(w.progress.value, 20 if wide else 8)} {fmt.percent(w.progress):>4}" if w.progress else fmt.muted(w.state)
            return [self.row(took, f"{fmt.muted(what)}  {fmt.esc(f'{shown:<{size}}')} {drawn}" + (f"  {fmt.muted(fmt.rate_fixed(w.rate))}" if wide else ""))]
        full = density == "full"
        more = fmt.muted(f"   {w.worker} · {w.state}" + (f" · {w.rss_mb:,.0f} MB" if w.rss_mb is not None else "")
                         + (f" · {fmt.percent(w.progress)}" if w.progress else "")) if full else ""
        out = [self.row(took, f"[bold]{what}[/]  [bold]{fmt.esc(name)}[/]{shard}{more}", True)]
        out += tool_rows(w.tools, wide, full, self.margin, self.content_size.width) or [self.row("", fmt.muted(f"{w.state} · no tool started yet"))]
        if full and w.progress and w.progress.method:
            out.append(self.row("", fmt.muted(f"progress: {w.progress.method}")))
        return out

    def leave(self, by: int) -> None:
        them = list(self.screen.query(ForemanCard))
        at = them.index(self) + by
        if 0 <= at < len(them):
            them[at].go(them[at].items[0 if by > 0 else -1] if them[at].items else None)
            them[at].focus(scroll_visible=False)

    def clicked(self) -> None:
        if self.cursor == self.HEAD:
            self.action_choose()

    def action_choose(self) -> None:
        if self.cursor == self.HEAD:
            self.is_open = not self.is_open
            self.draw(*self.drawn_as)
        else:
            self.screen.query_one(WatchPage).open_logs()

    def chosen_worker(self) -> WorkerView | None:
        return next((w for w in (self.now.workers if self.now else ()) if w.worker == self.cursor), None)


class WatchPage(Vertical):
    KEYS = (("↑↓", "move"), ("enter", "fold, logs"), ("s", "stop"), ("p", "pause"), ("r", "resume"), ("c", "cancel task"),
            ("l", "logs"), ("m", "methods"), ("+ −", "density"))
    BINDINGS = [Binding("s", "ask('stop')", "stop"), Binding("p", "ask('pause')", "pause"), Binding("r", "ask('resume')", "resume"),
                Binding("k", "ask('kill')", "kill"), Binding("c", "cancel", "cancel task"), Binding("l", "logs", "logs"),
                Binding("m", "methods", "methods"), Binding("f", "view('foremen')", show=False),
                Binding("o", "view('points')", show=False), Binding("g", "view('log')", show=False)]

    def __init__(self, record: Path | None = None, *, lost_after: float = 60.0, clock: Callable[[], float] = time.monotonic):
        super().__init__(id="p-watch", classes="page")
        self.record = Path(record) if record else None
        self.lost_after = lost_after
        self.reader = find.Reader(clock)
        self.now: RunView | None = None
        self.min_crit = logs.WARNING
        self.lines: list[logs.Line] = []
        self.unread: list[str] = []
        self.current = "foremen"
        self.methods = False

    def compose(self) -> ComposeResult:
        yield Text(classes="card pad facts", id="head")
        yield Chips(id="views", classes="chips")
        yield Chips(id="crits", classes="chips")
        with ContentSwitcher(id="view", initial="v-foremen"):
            yield VerticalScroll(id="v-foremen", can_focus=False)
            with VerticalScroll(id="v-points", can_focus=False):
                yield Rows(id="points", classes="card pad")
            with VerticalScroll(id="v-log", can_focus=False):
                yield Rows(id="log", classes="card pad")
        yield Picker(id="pick-run")

    # ── which Run ──

    async def watch_record(self, record: Path | None) -> None:
        if record is not None and Path(record) == self.record:
            return await self.tick()
        self.record, self.reader, self.now = Path(record) if record else None, find.Reader(self.reader.clock), None
        self.lines, self.unread = [], []
        await self.query_one("#v-foremen").remove_children()
        await self.tick()

    def offer(self) -> None:
        """No Run chosen: those that go, and the last ones, to pick from."""
        found = self.app.found
        entries = [e for e in (found.entries if found else [])][:30]
        entries.sort(key=lambda e: not e.live)
        self.query_one(Picker).show("Watch which Run?", [Choice(str(e.record), fmt.state_note(e.state, e.at), e.aer) for e in entries],
                                    said="no Run yet: start one on the run page")

    @on(Picker.Chosen, "#pick-run")
    async def _picked(self, event: Picker.Chosen) -> None:
        event.stop()
        self.app.act(next(e for e in self.app.found.entries if str(e.record) == event.value), "watch")

    # ── drawing ──

    async def tick(self) -> None:
        """Read the Run's files, and draw what is in view of them."""
        chosen = self.record is not None
        self.query_one(Picker).display = not chosen
        for part in ("#head", "#views", "#view"):
            self.query_one(part).display = chosen
        self.query_one("#crits").display = chosen and self.current == "log"
        if not chosen:
            return self.offer()
        now = view.watch(self.record, self.reader, lost_after=self.lost_after)
        if now is None and self.now is not None:
            return                                     # its files change places as a launch ends or begins: what was read stays
        self.now = now
        if now is None:
            self.query_one("#head", Text).update(f"[bold]{fmt.esc('/'.join(self.record.parts[-3:]))}[/]\n\n" + fmt.muted("no state written yet: its overseer is starting, or it never started"))
            return
        since = self.lines[-1].ts_us + 1 if self.lines else None
        found, self.unread = logs.staff_logs(self.record, now.attempt, min_crit=self.min_crit, since=since)
        self.lines += found
        self.draw_head()
        self.draw_views()
        await getattr(self, f"draw_{self.current}")()

    def action_of(self) -> str:
        run = self.now
        if run.ended:
            return run.verdict or "ended"
        if runs_facts.stopping(run):
            return "stopping"
        if runs_facts.paused(run):
            return "paused"
        if run.foremen and all(f.pending is not None for f in run.foremen):
            return "pending"
        return run.phase if run.phase in fmt.STATES else "running"

    def draw_head(self) -> None:
        run, width, short = self.now, self.app.size.width, self.app.size.height < 30
        points, events = run.totals.points, run.totals.events
        name = f"[bold]{fmt.esc(run.aer or '/'.join(self.record.parts[-3:]))}[/]  " + fmt.muted(f"{run.scheduler} · {run.host} · attempt {run.attempt}")
        state = [fmt.state(self.action_of()), f"points {points.done}/{points.total}"]
        state += [f"[bold $error]FAILED {points.failed}[/]"] if points.failed else []
        state += [f"[bold $error]{run.unheard}[/]"] if run.unheard else []
        state += [fmt.muted("what runs now finishes; k ends it")] if self.action_of() == "stopping" else []
        phrase = run.phase if run.phase not in fmt.STATES and run.phase != "ended" else ""
        state += [f"[$warning]{fmt.esc(phrase)}[/]"] if phrase else []
        line = "  ·  ".join(state)
        eta = "" if run.ended else f"ETA {fmt.eta(run.eta)}"
        if short:
            self.query_one("#head", Text).update("\n".join([name, line, f"{fmt.strip(run.progress.value, 18)} {fmt.percent(run.progress):>4}  "
                                                              + fmt.muted(f"{fmt.rate_fixed(run.rate)} · {eta or 'ended'}")]))
            return
        ended = fmt.when(str(run.end.get("at", ""))) if run.end else ""
        times = "  ·  ".join(w for w in (f"ended {ended}" if ended else "", f"elapsed {fmt.duration(run.elapsed_s)}", eta) if w)
        out = [name, "", line, fmt.muted(times), "",
               f"events {fmt.fixed(events.done, whole=True)} / {fmt.fixed(events.total, whole=True).strip()}  {fmt.strip(run.progress.value, 32 if width >= 110 else 14)} "
               f"{fmt.percent(run.progress):>4}  {fmt.rate_fixed(run.rate)}".rstrip()]
        if run.stages:
            out.append(fmt.muted("stages") + "   " + "   ".join(runs_facts.stage(s) for s in run.stages))
        if self.methods:
            out += ["", *(fmt.muted(f"{name}: {how or 'not given'}") for name, how in run.method.items())]
        self.query_one("#head", Text).update("\n".join(out))

    def draw_views(self) -> None:
        run = self.now
        worst = max((line.crit for line in self.lines), default=0)
        counts = {"foremen": len(run.foremen), "points": len(run.points), "log": len(self.lines)}
        self.query_one("#views", Chips).show(("", [
            Chip(v, f"{v} · {counts[v]}", on=v == self.current,
                 tone="danger" if v == "log" and worst >= catalogue.CRITICALITY.index("error") else "") for v in VIEWS]))
        self.query_one("#crits", Chips).show(("", [Chip(c, f"{c} and above", on=self.min_crit == catalogue.CRITICALITY.index(c), tone="quiet")
                                                   for c in CRITS]))

    async def draw_foremen(self) -> None:
        run, box = self.now, self.query_one("#v-foremen")
        cards = {c.foreman: c for c in box.query(ForemanCard)}
        order = {p.point: n for n, p in enumerate(run.points, 1)}
        names = [f.foreman for f in run.foremen]
        if list(cards) != names:
            with self.app.batch_update():
                for child in list(box.children):
                    if not isinstance(child, ForemanCard) or child.foreman not in names:
                        await child.remove()
                new = [ForemanCard(n) for n in names if n not in cards]
                cards = {n: c for n, c in cards.items() if n in names} | {c.foreman: c for c in new}
                await box.mount_all(new if cards else [Text(fmt.muted("no foreman yet"), classes="card pad")])
                for at, name in enumerate(names):
                    if box.children[at] is not cards[name]:
                        box.move_child(cards[name], before=at)
            if len(names) == 1:
                for card in new:
                    card.is_open = True
        for n, f in enumerate(run.foremen, 1):
            cards[f.foreman].draw(f, n, len(names), order, self.app.density, run.ended)
        if self.app.page == "watch" and self.app.focused is None and self.screen is self.app.screen:
            self.enter()                               # the cards came after the page did: its arrows and keys need one

    async def draw_points(self) -> None:
        groups: dict[str, list] = {"failed": [], "running": [], "waiting": [], "done": [], "not in this launch": []}
        for p in self.now.points:
            word = "done" if p.state == "complete" else p.state
            if p.state in ("open", "merging"):
                word = "running" if p.state == "merging" or p.holder or p.shards.running else "waiting"
            groups.setdefault(word if p.in_launch else "not in this launch", []).append(p)
        lines, owners = [], []
        for word, points in groups.items():
            if not points:
                continue
            if lines:
                lines.append(fmt.row("", ""))
                owners.append(None)
            for n, p in enumerate(points):
                lines.append(fmt.row(f"{word} · {len(points)}" if n == 0 else "", self.point(p, word)))
                owners.append(p.point)
        self.query_one("#points", Rows).show(lines or [fmt.muted("no points yet")], owners or None)

    def point(self, p: view.PointView, word: str) -> str:
        name = f"{p.point if len(p.point) <= 34 else '…' + p.point[-33:]:<34}" if self.app.size.width >= 110 else \
            f"{p.point if len(p.point) <= 20 else '…' + p.point[-19:]:<20}"
        said = fmt.esc(name) + " "
        if word == "running" and p.progress.value:
            said += f"{fmt.strip(p.progress.value, 14)} {fmt.percent(p.progress):>4}  " + fmt.muted(fmt.rate_fixed(p.rate) if p.rate else "")
        elif p.in_launch and p.events.total:
            said += fmt.muted(f"{fmt.fixed(p.events.done, whole=True)} / {fmt.fixed(p.events.total, whole=True).strip()} events")
        if p.shards.total > 1:
            said += fmt.muted(f"  shards {p.shards.done}/{p.shards.quorum}")
        if p.shards.waiting and word == "waiting":
            said += fmt.muted(f"  {fmt.spares(p.shards.waiting)}, waiting")
        return said + (f"  [$error]{fmt.esc(p.cause)}[/]" if p.cause else "")

    async def draw_log(self) -> None:
        tones = {n: "error" if n >= catalogue.CRITICALITY.index("error") else "warning" if n == logs.WARNING else "foreground"
                 for n in range(len(catalogue.CRITICALITY))}
        lines = [fmt.row(f"{fmt.clock(line.ts_us / 1000)} · {line.staff or '—'}", f"[${tones[line.crit]}]{fmt.esc(line.text)}[/]")
                 for line in reversed(self.lines)]
        lines += [fmt.row("not read", fmt.muted(said)) for said in self.unread]
        level = catalogue.CRITICALITY[self.min_crit]
        rows = self.query_one("#log", Rows)
        rows.show(lines or [fmt.row("", fmt.muted(f"nothing at {level} or above"))])

    # ── what its keys do ──

    @on(Chips.Pressed, "#views")
    async def _view(self, event: Chips.Pressed) -> None:
        event.stop()
        await self.action_view(event.key)

    async def action_view(self, name: str) -> None:
        self.current = name
        self.query_one("#view", ContentSwitcher).current = f"v-{name}"
        await self.tick()
        self.enter()

    @on(Chips.Pressed, "#crits")
    async def _crit(self, event: Chips.Pressed) -> None:
        event.stop()
        self.min_crit, self.lines = catalogue.CRITICALITY.index(event.key), []
        await self.tick()

    def enter(self) -> None:
        """The page comes to the front: the focus on what is first to move in."""
        if self.record is None:
            self.query_one(Picker).rows.focus()
        elif self.current == "foremen":
            for card in list(self.query(ForemanCard))[:1]:
                card.focus(scroll_visible=False)
        else:
            self.query_one(f"#{self.current}", Rows).focus(scroll_visible=False)

    def entry(self):
        """The Run watched, as the Runs page has it."""
        found = self.app.found
        return next((e for e in (found.entries if found else []) if e.record == self.record), None)

    def action_ask(self, verb: str) -> None:
        if self.record is not None:
            self.app.ask(self.record, self.now.aer if self.now else "/".join(self.record.parts[-3:]), verb)

    def selected_task(self) -> str | None:
        """The task of the worker under the cursor, or the point's under it."""
        if self.current == "points":
            return self.query_one("#points", Rows).cursor
        card = self.app.focused
        worker = card.chosen_worker() if isinstance(card, ForemanCard) else None
        return worker.task if worker else None

    def action_cancel(self) -> None:
        task = self.selected_task() if self.current == "foremen" else None
        if task is None:
            self.app.notify("choose a worker's task first: enter opens a foreman, the arrows move in it", severity="warning")
            return
        self.app.ask(self.record, self.now.aer, "cancel", {"task": task})

    def action_logs(self) -> None:
        self.open_logs()

    def open_logs(self) -> None:
        """The logs of the task or the point under the cursor; with none, the staff's log."""
        task = self.selected_task()
        if task is None or self.now is None:
            self.run_worker(self.action_view("log"))
            return
        from core.ui.screens.logs import TaskLogScreen
        self.app.push_screen(TaskLogScreen(self.record, self.now.attempt, task))

    def on_rows_chosen(self, event: Rows.Chosen) -> None:
        event.stop()
        if event.rows.id == "points":
            self.open_logs()

    async def action_methods(self) -> None:
        self.methods = not self.methods
        if self.now is not None:
            self.draw_head()
