"""The dashboards (rank 8, round 67.1; V754): what an information command says, as Rich panels in the terminal, and what is
live, redrawn in place until it ends or is left. Every number is one the plain lines or the console show too, read by the
same readers. The colours are the terminal's own sixteen, so a light one and a dark one both read them."""

from __future__ import annotations

import re
import time
from datetime import datetime
from pathlib import Path
from typing import Callable

from rich import box
from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from core.logging import catalogue
from core.logging.progress import Fraction
from core.offices import jobs
from core.primitives.paths import human_size
from core.ui import formatting as fmt
from core.ui import run_lines, runs_facts
from core.watcher import find, view

#: A state's colour (`formatting.STATES`' tones) in the terminal's own.
TONES = {"primary": "cyan", "warning": "yellow", "success": "green", "error": "red", "muted": "dim", "foreground": ""}
#: The widest a panel gets; a wider terminal leaves the rest empty.
WIDEST = 130
#: Seconds between two redraws of a live panel.
EVERY = 0.5


def console(**given) -> Console:
    return Console(highlight=False, **given)


def width_of(out: Console) -> int:
    return min(out.width, WIDEST)


def state(word: str) -> Text:
    said, tone = fmt.STATES.get(word.lower(), (word.upper(), "foreground"))
    return Text(said, style=f"bold {TONES.get(tone, '')}".strip())


def panel(body, title: str = "", foot: str = "", width: int | None = None) -> Panel:
    return Panel(body, title=Text(title, style="bold") if title else None, title_align="left",
                 subtitle=Text(foot, style="dim") if foot else None, subtitle_align="left",
                 border_style="dim", box=box.ROUNDED, padding=(0, 2), width=width)


def grid(*columns: dict) -> Table:
    """A table without rules: each column its `add_column` words."""
    out = Table.grid(padding=(0, 2), expand=False)
    for column in columns:
        out.add_column(**column)
    return out


def bar(value: float | None, width: int = 24, style: str = "cyan") -> Text:
    if value is None:
        return Text("·" * width, style="dim")
    full = fmt.bar(Fraction(value=max(0.0, min(1.0, value)), method=""), width)
    return Text(full.rstrip(), style=style) + Text("░" * (width - len(full.rstrip())), style="dim")


#: A tag of the app's markup with a colour of its themes in it, and that colour.
TAG, TONE = re.compile(r"(?<!\\)\[[^\[\]]*\$[^\[\]]*\]"), re.compile(r"\$(\w+)(?: \d+%)?")


def said(line: str) -> Text:
    """A line of the app's markup (`core.ui.formatting`), in the terminal's own colours. One too long is cut."""
    line = TAG.sub(lambda tag: TONE.sub(lambda tone: TONES.get(tone[1], "dim") or "default", tag[0]), line)
    text = Text.from_markup(line, emoji=False)
    text.no_wrap, text.overflow = True, "ellipsis"
    return text


def lines(rows: list[str]) -> Group:
    return Group(*map(said, rows))


# ── a command's own lines ──────────────────────────────────────────────────────────────────────────────────────

def printed(title: str, text: str, out: Console | None = None) -> None:
    """What a command printed, in a panel: as wide as its lines ask, up to the terminal; a longer one goes on below."""
    out = out or console()
    body = Text(text.rstrip("\n"), overflow="fold")
    widest = max((len(line) for line in text.splitlines()), default=0) + 6
    out.print(panel(body, title, width=min(out.width, max(widest, min(WIDEST, out.width)))))


# ── Runs ───────────────────────────────────────────────────────────────────────────────────────────────────────

def runs_panels(found: runs_facts.Found, going: list[jobs.Job], width: int) -> list[Panel]:
    """The Runs page, as a terminal scrolls (V767): what has ended, then what goes on, the newest last; each Run two lines."""
    def rows(facts: list[runs_facts.Facts]) -> list[str]:
        made = []
        for n, f in enumerate(facts):
            word = fmt.STATES.get(f.state, (f.state.upper(), ""))[0]
            made += [""] * bool(n)
            made += [fmt.row(f.margins[0], fmt.state(f.state) + " " * max(1, 9 - len(word)) + (fmt.muted(f.title + ": ") if f.title else "")
                             + f"[bold]{fmt.esc(f.entry.aer)}[/]"), fmt.row(f.margins[1], f.line)]
        return made
    current = rows([f for f in found.facts if f.going])
    for job in reversed(going):                        # `jobs.live` has the newest first
        current += [""] * bool(current) + [fmt.row(fmt.spoken(job.took), f"{fmt.state('running')}  [bold]{job.name}[/]"),
                                           fmt.row("job", fmt.muted(job.line))]
    past = rows([f for f in found.facts if not f.going])
    old = f"{found.old} Heimdall 2 Run{'s' if found.old > 1 else ''} not listed: heimdall -p runs says how to bring them over" if found.old else ""
    return [panel(lines(past or [fmt.muted("no Run has ended here yet")]), "Past", old, width),
            panel(lines(current or [fmt.muted("nothing is running")]), "Current", width=width)]


def runs(limit: int | None, days: int | None) -> None:
    out = console()
    for made in runs_panels(runs_facts.look(find.Reader(), limit=limit, days=days), jobs.live(), width_of(out)):
        out.print(made)


def run_panels(run: view.RunView, record: Path, width: int, height: int = 0) -> list[Panel]:
    """A Run: its head, its foremen with their workers' tasks, its last alerts. `height`: the rows there are; the tasks
    are a line each when they do not fit, and the last ones are counted."""
    aer = run.aer or run.run
    head = run_lines.head(run, record, 32 if width >= 110 else 14, kill=f"heimdall stop {aer} --force")
    out = [panel(lines(head), width=width)]
    alerts = [fmt.row(fmt.clock(a.ts_ms), fmt.esc(catalogue.render({"code": a.code, "args": a.args, "staff": a.staff, "task": a.task})))
              for a in run.alerts[-3:]]
    if not run.ended and run.foremen:
        room = height - len(head) - 5 if height else 10_000               # both panels' borders, and the line under them
        if room - len(alerts) - 2 < 4:
            alerts = []
        room = max(2, room - (len(alerts) + 2 if alerts else 0))
        made = foremen_lines(run, "normal", width)
        if len(made) > room:
            made = foremen_lines(run, "compact", width)
        if len(made) > room:
            made = [*made[:room - 1], fmt.muted(f"{len(made) - room + 1} more lines: heimdall -c watch {aer}")]
        out.append(panel(lines(made), "Foremen", width=width))
    if alerts:
        out.append(panel(lines(alerts), "Alerts", width=width))
    return out


def foremen_lines(run: view.RunView, density: str, width: int) -> list[str]:
    wide = width >= 86
    margin, inside, order = 23 if wide else 15, width - 6, {p.point: n for n, p in enumerate(run.points, 1)}
    of, out = len(run.foremen), []
    for at, f in enumerate(run.foremen, 1):
        state = f.said if f.pending is not None else "" if f.state in ("up", "working") else f.state
        done = "" if f.totals is None else f"running {f.totals.running} · finished {f.totals.done}"
        failed = f" [bold $error]failed {f.totals.failed}[/]" if f.totals is not None and f.totals.failed else ""
        out += [""] * bool(out)
        out.append(fmt.row(f"foreman {at}/{of}", f"[bold]{fmt.esc(f.host or 'not started')}[/]  "
                           + (f"[$warning]{fmt.esc(state)}[/]  " if state else "") + fmt.muted(f"{f.busy} of {f.slots} busy · {done}") + failed
                           + (f"  [bold $error]{f.unheard}[/]" if f.unheard else ""), True, margin))
        for w in f.workers:
            if w.task or w.state == "dead":
                out += [""] * (density != "compact")
                out += run_lines.task_lines(w, order, density, wide, margin, inside)
    return out


def follow_run(record: Path, *, lost_after: float, every: float = EVERY, once: bool = False, out: Console | None = None,
               sleep: Callable[[float], None] = time.sleep) -> str | None:
    """The Run's panels until it ends, its last ones left standing: its verdict. `once`: as it is now, None. Ctrl-C leaves
    it at work, and is raised."""
    out, reader = out or console(), find.Reader()
    def now() -> view.RunView | None:
        return view.watch(record, reader, lost_after=lost_after)
    run = now()
    if not once and not (run is not None and run.ended):
        with Live(console=out, auto_refresh=False, transient=True) as live:
            while run is None or not run.ended:
                shown = [panel(Text(find.unstarted(record), style="dim"), "/".join(record.parts[-3:]), width=width_of(out))] if run is None \
                    else run_panels(run, record, width_of(out), out.height)
                live.update(Group(*shown, Text("  ctrl-c leaves it at work", style="dim")), refresh=True)
                sleep(every)
                run = now()
    if run is None:
        out.print(find.unstarted(record, wait=True), style="dim", markup=False)
        return None
    for made in run_panels(run, record, width_of(out)):
        out.print(made)
    return (run.end or {}).get("verdict") or run.verdict if run.ended else None


# ── errands, the library ───────────────────────────────────────────────────────────────────────────────────────

def errands(rows: list[dict], reports: str = "") -> None:
    """`heimdall show`: an assignment a panel, an errand its configurations."""
    out, by = console(), {}
    for row in rows:
        by.setdefault(row.get("assignment") or row["config"].partition("/")[0], []).append(row)
    for assignment, mine in by.items():
        margin = min(max(len(row["config"].rpartition("/")[2]) for row in mine), 28)
        names = min(max(len(row.get("configuration") or "") for row in mine), 32)
        made, before = [], None
        for row in mine:
            errand, first = row["config"].rpartition("/")[2], row["config"] != before
            made += [""] * (first and before is not None)
            before = row["config"]
            if row.get("error"):
                made.append(fmt.row(errand, f"[$error]{fmt.esc(row['error'])}[/]", width=margin))
                continue
            name = fmt.esc(f"{row['configuration']:<{names}}")
            made.append(fmt.row(errand if first else "", (f"[$primary]▸[/] [bold]{name}[/]" if row["runs"] else f"  {name}")
                                + "  " + fmt.muted(row["about"]), width=margin))
        out.print(panel(lines(made), assignment, "▸ what `heimdall run` runs", width_of(out)))
    if reports:
        out.print(Text("  " + reports, style="dim"))


#: A point's state (`printers.house.STATES`) → its colour.
POINT = {"complete": "success", "failed": "error", "running": "primary", "stopped": "warning", "stale": "warning"}


def errand(name: str, rows: list[dict], points: str, foot: str = "") -> None:
    """`heimdall show <A>/<E>`: a line a configuration, then what the planned ones say (`points`, plain lines)."""
    out = console()
    margin = min(max((len(row["configuration"]) for row in rows), default=0), 34)
    made = []
    for row in rows:
        states = " · ".join(f"[${POINT.get(state, 'foreground')}]{n:,} {state}[/]" for state, n in (row["states"] or {}).items())
        made.append(fmt.row(row["configuration"], f"{row['points']:>7,} point{'s' if row['points'] != 1 else ' '}  "
                            + "  ".join(w for w in (fmt.state("running") if row["running"] else "", states, fmt.muted(row["about"])) if w), width=margin))
    out.print(panel(lines(made), name, foot, width_of(out)))
    if points:
        printed("Points", points, out)


def library(shelves: list) -> None:
    out = console()
    table = grid({"style": "bold"}, {"justify": "right"}, {"justify": "right"}, {"justify": "right"}, {})
    table.add_row(*(Text(word, style="dim") for word in ("assignment", "points", "size", "unused", "last verified")))
    for shelf in shelves:
        table.add_row(shelf.assignment, f"{shelf.points:,}" + (f" ({shelf.points - shelf.complete:,} incomplete)" if shelf.points != shelf.complete else ""),
                      "" if shelf.size is None else human_size(shelf.size), f"{shelf.unused:,}" if shelf.unused else Text("none", style="dim"), verified(shelf))
    out.print(panel(table if shelves else Text("no points library yet", style="dim"), "Library",
                    "heimdall library list <A>: its points", width_of(out)))


def verified(shelf) -> Text:
    if shelf.verified is None:
        return Text("never here", style="dim")
    when = fmt.when(datetime.fromtimestamp(shelf.verified).astimezone().isoformat())
    return Text(when) if not shelf.problems else Text(f"{when} · {shelf.problems} problem{'s' if shelf.problems != 1 else ''}", style="red")


# ── a job (core.offices.jobs) ──────────────────────────────────────────────────────────────────────────────────

def step_rows(rows: list[jobs.Step], now: float, wide: bool = True) -> Table:
    """A job's steps: where, how far, how long."""
    out = grid({}, {"no_wrap": True}, {"justify": "right", "no_wrap": True}, {"justify": "right", "style": "dim", "no_wrap": True},
               {"style": "dim", "overflow": "ellipsis", "no_wrap": True})
    several = len({row.of for row in rows}) > 1
    for row in rows:
        ended = row.state == "ended"
        value = 1.0 if ended else row.done / row.total if row.total else None
        name = Text("✓ " if ended else "  ", style="green") + Text(row.name) + (Text(f"  {row.of}", style="dim") if several else Text(""))
        count = f"{row.done:,}/{row.total:,}" if row.total is not None else f"{row.done:,}" if row.done else ""
        out.add_row(name, bar(value, 24 if wide else 12, "green" if ended else "cyan"),
                    f"{count} {row.unit}{'s' if row.unit and row.total != 1 else ''}".strip(), fmt.duration((row.until or now) - row.since), row.note)
    return out


def job_panel(job: jobs.Job, rows: list[jobs.Step], said: list[str], width: int, lines: int = 8, foot: str = "") -> Panel:
    now, end = time.time(), job.end
    head = Text.assemble(state(job.state), ("   " + fmt.spoken(job.took), "dim"), ("   exit " + str(end["code"]), "dim") if end else "")
    parts: list = [head]
    if rows:
        parts += [Text(""), step_rows(rows, now, width >= 90)]
    if tail := [line for line in said if line.strip()][-lines:]:
        parts += [Text(""), *(Text(line, style="dim", overflow="ellipsis", no_wrap=True) for line in tail)]
    return panel(Group(*parts), f"{job.name} · {job.line}", foot, width)


def follow_job(job: jobs.Job, out: Console | None = None, every: float = EVERY, sleep: Callable[[float], None] = time.sleep) -> None:
    """The job's panel, kept up until it ends; Ctrl-C leaves it at work, and is raised."""
    out = out or console()
    steps, tail, said = jobs.Steps(job.folder / "steps.jsonl"), jobs.Tail(job.output), []
    with Live(console=out, auto_refresh=False, transient=True) as live:
        while True:
            going = job.live
            said = [*said, *tail.look(last=not going)][-50:]
            if not going:
                return
            live.update(job_panel(job, steps.look(), said, width_of(out), foot="ctrl-c leaves it at work"), refresh=True)
            sleep(every)
