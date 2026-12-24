"""The watcher's view model (rank 6, round 63 P9a; design 31 · 06 § The watcher): a Run's `.state` files as
`RunView`, `ForemanView`, `WorkerView`, `PointView` and `ToolView`, for the app and the plain lines alike.

Every number is the one written, with its `method` (a `Fraction`, `Rate` or `Eta` of 04) kept beside it: the
watcher sums, averages and estimates nothing (07 checks its source for arithmetic on a state's field). Its one
measurement is `find.Reader`'s: how long since it saw each file's `seq` move. A file unmoved past `lost_after` makes
its rows `unheard <age>`, shown beside the overseer's own judgement of a foreman (`health`).

A number the staff leaves unfilled (0 where nothing measured it: a worker's RSS until RSS is measured) is None here, never
shown as 0. A point with no task in this launch (`PointRow.in_launch`, left out by `--points`) is shown as not in
this launch, never as pending; the overseer leaves it out of every total."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from core.logging import state as statemod
from core.logging.progress import Fraction
from core.logging.rate import Eta, Rate
from core.watcher import find


@dataclass(frozen=True)
class ToolView:
    tag: str
    group: int
    phase: str
    state: str
    count: int | None
    total: int | None
    rate: Rate | None
    eta_s: float | None
    spinner: bool                                      # no total: a spinner, not a bar (06)
    line: str = ""                                     # the last it printed


@dataclass(frozen=True)
class WorkerView:
    worker: str
    state: str
    task: str | None
    point: str | None
    shard: str | None
    fence: int | None
    elapsed_s: float | None
    progress: Fraction | None
    rate: Rate | None
    eta: Eta | None
    rss_mb: float | None
    tools: tuple[ToolView, ...]
    unheard: str                                       # '' or 'unheard 74 s': its foreman's file


@dataclass(frozen=True)
class ForemanView:
    foreman: str
    job: str | None
    host: str | None
    size: int | None
    slots: int
    busy: int
    state: str
    health: str                                        # the overseer's word, by beats
    heard_age_s: float | None                          # the overseer's, as it wrote it
    seen_age_s: float | None                           # the watcher's: since its file's seq moved
    unheard: str                                       # the watcher's word, by the file
    walltime_left_s: float | None
    progress: Fraction | None
    rate: Rate | None
    totals: statemod.Count | None
    rss_mb: float | None
    workers: tuple[WorkerView, ...]
    pending: str | None = None                         # its job has not started: Slurm's reason ('' unknown)
    waited_s: float | None = None

    @property
    def said(self) -> str:
        """Its state in words: `pending 12 min (Priority)` while its job has no node."""
        if self.pending is None:
            return self.state
        return " ".join(["pending", *([waited(self.waited_s)] if self.waited_s is not None else []),
                         *([f"({self.pending})"] if self.pending else [])])


def waited(seconds: float) -> str:
    """40 s, 12 min, 1 h 5 min."""
    if seconds < 60:
        return f"{int(seconds)} s"
    minutes = int(seconds // 60)
    return f"{minutes} min" if minutes < 60 else f"{minutes // 60} h {minutes % 60} min"


@dataclass(frozen=True)
class PointView:
    point: str
    state: str                                         # 'not in this launch' for a point with no task in it
    in_launch: bool
    preparing: bool
    progress: Fraction
    events: statemod.Events
    shards: statemod.Shards
    rate: Rate | None
    eta_s: float | None
    cause: str | None
    holder: str | None


@dataclass(frozen=True)
class RunView:
    record: Path
    run: str
    aer: str
    attempt: int
    scheduler: str
    host: str
    job: str | None
    phase: str
    verdict: str | None
    ended: bool
    end: dict | None                                   # attempts.jsonl's end line, once ended
    elapsed_s: float
    progress: Fraction
    rate: Rate
    eta: Eta
    stages: tuple[statemod.StageRow, ...]
    totals: statemod.Totals
    slurm: statemod.SlurmRow | None
    foremen: tuple[ForemanView, ...]
    points: tuple[PointView, ...]
    alerts: tuple[statemod.LogRow, ...]
    asks: tuple[statemod.AskRow, ...]
    seen_age_s: float | None
    unheard: str
    seq: int = 0
    method: dict = field(default_factory=dict)


def unheard(age: float | None, lost_after: float) -> str:
    """'unheard <age>' for a file unmoved past `lost_after` by the watcher's clock, else ''."""
    if age is None or age <= lost_after:
        return ""
    return f"unheard {age:.0f} s"


def filled(value: float | None) -> float | None:
    """A measure the staff leaves 0 when nothing measured it: None, never shown as 0."""
    return value if value else None


def tool_view(row: statemod.ToolRow) -> ToolView:
    return ToolView(tag=row.tag, group=row.group, phase=row.phase, state=row.state, count=row.count, total=row.total,
                    rate=row.rate, eta_s=row.eta_s, spinner=row.total is None, line=row.line)


def worker_view(row: statemod.WorkerRow, word: str) -> WorkerView:
    return WorkerView(worker=row.worker, state=row.state, task=row.task, point=row.point, shard=row.shard,
                      fence=row.fence, elapsed_s=row.elapsed_s, progress=row.progress, rate=row.rate, eta=row.eta,
                      rss_mb=filled(row.rss_mb), tools=tuple(tool_view(t) for t in row.tools), unheard=word)


def foreman_view(row: statemod.ForemanRow | None, state: statemod.ForemanState | None, age: float | None,
                 lost_after: float, name: str) -> ForemanView:
    """A foreman from the overseer's row and its own file, either of which may be missing."""
    word = unheard(age, lost_after) if state is not None else ""
    return ForemanView(
        foreman=name, job=(row.job if row else None) or (state.job if state else None),
        host=(row.host if row else None) or (state.host if state else None), size=row.size if row else None,
        slots=row.slots if row else (state.slots if state else 0), busy=row.busy if row else 0,
        state=row.state if row else (state.state if state else "?"), health=row.health if row else "",
        heard_age_s=row.heard_age_s if row else None, seen_age_s=age if state is not None else None, unheard=word,
        walltime_left_s=state.walltime_left_s if state else None,
        progress=state.progress if state else (row.progress if row else None),
        rate=state.rate if state else (row.rate if row else None), totals=state.totals if state else None,
        rss_mb=filled(row.worker_rss_mb) if row else None,
        workers=tuple(worker_view(w, word) for w in state.workers) if state else (),
        pending=row.pending if row else None, waited_s=row.waited_s if row else None)


def point_view(row: statemod.PointRow) -> PointView:
    return PointView(point=row.point, state=row.state if row.in_launch else "not in this launch",
                     in_launch=row.in_launch, preparing=row.preparing, progress=row.progress, events=row.events, shards=row.shards,
                     rate=row.rate, eta_s=row.eta_s, cause=row.cause, holder=row.holder)


def watch(record: Path, reader: find.Reader, *, lost_after: float = 60.0) -> RunView | None:
    """The Run at `record` as it is now; None before any launch wrote its state."""
    found = find.staff(record)
    if found.overseer is None:
        return None
    overseer, age = reader.read(found.overseer, statemod.OverseerState)
    if overseer is None:
        return None
    awaited = overseer.successor if overseer.phase == "handed over" and not found.ended else None
    gone = find.awaited_ended(awaited, wait=False) if awaited else ""
    files = {path.stem: path for path in found.foremen}
    states = {name: reader.read(path, statemod.ForemanState) for name, path in files.items()}
    reader.forget({found.overseer, *files.values()})
    rows = {row.foreman: row for row in overseer.foremen}
    names = list(rows) + [n for n in sorted(states) if n not in rows]
    foremen = tuple(foreman_view(rows.get(n), states.get(n, (None, None))[0], states.get(n, (None, None))[1],
                                 lost_after, n) for n in names)
    return RunView(
        record=Path(record), run=overseer.run, aer=overseer.aer, attempt=overseer.attempt,
        scheduler=overseer.scheduler, host=overseer.host, job=overseer.job,
        phase=f"its next overseer (job {awaited}) ended {gone}: run it again" if gone else
              f"waits for its overseer (job {awaited})" if awaited else overseer.phase,
        verdict=overseer.verdict, ended=found.ended,
        end=find.end_line(record, overseer.attempt) if found.ended else None, elapsed_s=overseer.elapsed_s,
        progress=overseer.progress, rate=overseer.rate, eta=overseer.eta, stages=tuple(overseer.stages),
        totals=overseer.totals, slurm=overseer.slurm, foremen=foremen,
        points=tuple(point_view(p) for p in overseer.points), alerts=tuple(overseer.alerts), asks=tuple(overseer.asks),
        seen_age_s=age, unheard="" if found.ended or awaited and not gone else unheard(age, lost_after), seq=overseer.seq,
        method={"progress": overseer.progress.method, "rate": overseer.rate.method, "eta": overseer.eta.method})
