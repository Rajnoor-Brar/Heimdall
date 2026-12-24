"""What the Runs page says of a Run (round 68; design 34 · 01 § Runs), read in a thread and drawn elsewhere: its two
lines, what opens under them, and what can be done with it by its state. A live Run's numbers are its overseer's."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from core.execution import settings
from core.offices import workdirs
from core.primitives import paths
from core.primitives.errors import HeimdallError
from core.tools import old_runs
from core.ui import formatting as fmt
from core.watcher import find, runs, view
from core.watcher.runs import RunEntry

#: The states of a Run that has not ended.
GOING = ("live", "waiting", "pending", "starting", "queued")
#: An act: (its key, its word), by the group it is in.
LOOK = ("look", [("show", "Record"), ("log", "Logs"), ("show --each", "Points")])
RESULTS = ("results", [("draw", "Draw"), ("draw -s", "Stats"), ("rank", "Rank"), ("report", "Report")])
DO = ("do", [("run", "Run again"), ("mark", "Mark"), ("diff", "Compare with …")])
WATCH, PAUSE, RESUME, STOP, KILL = (("watch", "Watch"), ("ask:pause", "Pause"), ("ask:resume", "Resume"), ("ask:stop", "Stop"),
                                    ("ask:kill", "Kill"))


@dataclass
class Facts:
    entry: RunEntry
    state: str                                         # its state's word (`formatting.STATES`)
    margins: tuple[str, str]
    line: str                                          # markup
    more: list[tuple[str, str]] = field(default_factory=list)   # (margin, markup) a row, once it is open
    acts: list[tuple[str, list[tuple[str, str]]]] = field(default_factory=list)
    title: str = ""                                    # its work dir's, when it is not the one in front

    @property
    def going(self) -> bool:
        return self.entry.state in GOING

    @property
    def name(self) -> str:
        return (f"{self.title}: " if self.title else "") + self.entry.aer


def paused(run: view.RunView) -> bool:
    """Whether the last of its pauses and resumes was a pause."""
    said = [a.verb for a in run.asks if a.verb in ("pause", "resume") and a.applied_ms]
    return bool(said) and said[-1] == "pause"


def stopping(run: view.RunView) -> bool:
    return any(a.verb in ("stop", "kill") for a in run.asks)


def state_of(entry: RunEntry, run: view.RunView | None) -> str:
    """A Run's state in one word: its entry's, or what its overseer's own numbers say of a live one."""
    if entry.state != "live" or run is None or run.ended:
        return entry.state
    if stopping(run):
        return "stopping"
    if paused(run):
        return "paused"
    if run.foremen and all(f.pending is not None for f in run.foremen):
        return "pending"
    return run.phase if run.phase in fmt.STATES else "running"


def counted(run: view.RunView) -> str:
    """points 1/24 · 1 failed · 9 at work · 12,652 /s"""
    points = run.totals.points
    out = [f"points {points.done}/{points.total}"]
    out += [f"[bold $error]{points.failed} failed[/]"] if points.failed else []
    out += [f"{points.running} at work"] if points.running else []
    out += [fmt.rate(run.rate)] if run.rate.value else []
    return " · ".join(out)


def of(entry: RunEntry, reader: find.Reader | None, *, lost_after: float = 60.0, title: str = "", asked: bool = False) -> Facts:
    """A Run's facts; `reader`: the live Runs', kept between two looks. `asked`: a stop was asked from here."""
    lines = find.attempts(entry.record)
    begins = {l["attempt"]: l for l in lines if l.get("kind") == "begin"}
    ends = {l["attempt"]: l for l in lines if l.get("kind") == "end"}
    begin, end = begins.get(entry.attempt, {}), ends.get(entry.attempt, {})
    run = view.watch(entry.record, reader or find.Reader(), lost_after=lost_after)
    if run is not None and run.attempt != entry.attempt:
        run = None
    state = state_of(entry, run)
    cause = entry.cause or str(end.get("cause", ""))
    if entry.state in GOING:
        margins = fmt.when(str(begin.get("at", entry.at))), fmt.spoken(run.elapsed_s) if run else ""
        line = counted(run) if run else fmt.muted(cause or "not started")
        if state == "pending" and run is not None:
            line += " · " + fmt.esc(next(f.said for f in run.foremen))
        elif state == "paused":
            line += " · no task starts until it is resumed"
        elif state == "waiting" and cause:
            line += " · " + fmt.esc(cause)
        if run is not None and run.unheard:
            line += f" · [$error]{run.unheard}[/]"
    else:
        margins = fmt.when(entry.at), fmt.spoken(end["elapsed_s"]) if "elapsed_s" in end else ""
        given = end.get("points") or {}
        total = run.totals.points.total if run else None
        line = f"points {given['complete']}{f'/{total}' if total else ''}" if "complete" in given else \
            counted(run) if run else "no points counted"
        line += f" · [bold $error]{given['failed']} failed[/]" if given.get("failed") else ""
        line += " · " + fmt.esc(cause) if cause else ""
    return Facts(entry, state, margins, line, more_of(entry, run, begin, begins, ends), acts_of(state, entry, asked), title)


def more_of(entry: RunEntry, run: view.RunView | None, begin: dict, begins: dict, ends: dict) -> list[tuple[str, str]]:
    out = []
    if entry.state in GOING and run is not None:
        out.append(("", f"{fmt.strip(run.progress.value, 14)}  {fmt.percent(run.progress)}  "
                        + fmt.muted(f"ETA {fmt.spoken(run.eta.seconds)}")))
    how = " · ".join(str(w) for w in (begin.get("scheduler"), begin.get("host"), begin.get("intensity") and f"intensity {begin['intensity']}") if w)
    if len(begins) > 1:
        said = [f"{n} {ends.get(n, {}).get('verdict', 'not ended')} {fmt.when(str(ends.get(n, b).get('at', '')))}"
                for n, b in sorted(begins.items())]
        out.append(("attempts", fmt.esc(" · ".join(said[-4:]))))
        out.append(("", fmt.muted(how)))
    else:
        out.append((f"attempt {entry.attempt}", fmt.muted(how)))
    if run is not None and run.stages:
        out.append(("stages", "   ".join(stage(s) for s in run.stages)))
    if mark := mark_of(entry.record):
        out.append(("mark", fmt.esc(mark)))
    return out


def stage(row) -> str:
    """A stage as a word: ✓ once done, its share while it runs, ✗ failed."""
    if row.state == "done":
        return f"{fmt.esc(row.stage)} [$success]✓[/]"
    if row.state == "failed":
        return f"[bold $error]{fmt.esc(row.stage)} ✗[/]"
    if row.state == "running":
        return f"[bold $primary]{fmt.esc(row.stage)} {fmt.percent(row.progress)}[/]"
    return fmt.muted(row.stage + (" –" if row.state == "skipped" else ""))


def mark_of(record: Path) -> str:
    from core.tools.record_snapshot import run_mark
    try:
        return run_mark(record) or ""
    except HeimdallError:
        return ""


def acts_of(state: str, entry: RunEntry, asked: bool = False) -> list[tuple[str, list[tuple[str, str]]]]:
    """What can be done with a Run in `state`, by group. Kill comes once a stop was asked."""
    if entry.state in GOING:
        stop = [STOP] if not (asked or state == "stopping") else [KILL]
        if entry.state != "live":
            return [("do", [WATCH, *stop])]
        middle = [RESUME] if state == "paused" else [PAUSE] if state != "stopping" else []
        return [("look", [WATCH, LOOK[1][0]]), ("do", [*middle, *stop])]
    if state == "lost?":
        return [("look", LOOK[1]), ("do", [DO[1][0]])]
    return [("look", [*LOOK[1], WATCH]), RESULTS, DO]  # Watch: its points and why each failed, its staff's log


def titles() -> dict[Path, str]:
    """Each registered work dir's path → its title."""
    try:
        return {Path(e["path"]).expanduser().resolve(): t for t, e in workdirs.load().items()}
    except HeimdallError:
        return {}


def work_of(entry: RunEntry) -> Path | None:
    """The work dir a Run is of: that of its records/, or None when `$HEIMDALL_RECORDS` put it elsewhere."""
    work = entry.records.parent
    return work if (work / paths.MARKER_FILE).is_file() else None


@dataclass
class Found:
    """One look at every Run this machine knows."""
    facts: list[Facts]
    entries: list[RunEntry]
    old: int                                           # Heimdall 2 Runs, not listed

    @property
    def live(self) -> list[RunEntry]:
        return [e for e in self.entries if e.live]


def look(reader: find.Reader, *, limit: int | None = 10, days: int | None = None, state: str = "", asked: set[Path] = frozenset(),
         detailed: bool = True) -> Found:
    """The Runs found, as a terminal scrolls (V767): the past ones the filters keep, then every one not ended, each the
    newest last. `entries` stay as `scan` gives them, the newest first."""
    import time

    from core.primitives import fileio
    entries = runs.scan()
    if not detailed:
        return Found([], entries, 0)
    here, named = paths.find_work(), titles()
    lost_after = float(settings.runs()["lost_after"])
    past = [e for e in entries if e.state not in GOING and (not state or e.state == state)]
    if days is not None:
        past = [e for e in past if _epoch(e.at, fileio) >= time.time() - days * 86400]
    past = past[:limit] if limit is not None else past
    shown = past[::-1] + [e for e in entries if e.state in GOING][::-1]
    facts = []
    for entry in shown:
        work = entry.records.parent.resolve()
        title = "" if work == here else named.get(work, work.name)
        try:
            facts.append(of(entry, reader, lost_after=lost_after, title=title, asked=entry.record in asked))
        except (OSError, HeimdallError, KeyError, TypeError, ValueError) as error:
            facts.append(Facts(entry, entry.state, (fmt.when(entry.at), ""), f"[$error]{fmt.esc(str(error))}[/]", title=title))
    return Found(facts, entries, sum(len(old_runs.found(r)) for r in runs.records_folders()))


def _epoch(stamp: str, fileio) -> float:
    try:
        return fileio.epoch(stamp)
    except (TypeError, ValueError):
        return 0.0
