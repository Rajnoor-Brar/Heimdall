"""Plain lines of a Run (rank 8, round 63 P9c; design 31 · 06 § What opens what): what changed, and the Run's line
once a minute, through Rich, worded by the catalogue. `heimdall runs -w … --plain`, a `runs -w` whose stdout is no
terminal, and `heimdall run … --wait` print these. Every number is the watcher's, as written."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Callable

from rich.console import Console

from core.logging import catalogue
from core.ui import formatting as fmt
from core.watcher import find, view

ENDED = ("done", "failed", "stopped", "killed", "lost")


def run_line(run: view.RunView) -> str:
    points, events = run.totals.points, run.totals.events
    state = (run.end or {}).get("verdict") if run.ended else run.verdict or run.phase
    return (f"{run.aer or run.run} · attempt {run.attempt} · {state} · points {points.done}/{points.total}"
            f" ({points.failed} failed) · events {fmt.count(events.done)}/{fmt.count(events.total)} · "
            f"{fmt.percent(run.progress)} · {fmt.rate(run.rate)} · ETA {fmt.eta(run.eta)}"
            + (f" · {run.unheard}" if run.unheard else ""))


def changes(before: view.RunView | None, now: view.RunView) -> list[str]:
    """What moved since `before`: the phase, a stage's state, a foreman's state or health, new alerts and asks."""
    out = []
    if before is None or before.phase != now.phase:
        out.append(f"phase {now.phase}")
    old = {s.stage: s.state for s in (before.stages if before else ())}
    out += [f"stage {s.stage} {s.state}" for s in now.stages if old.get(s.stage) != s.state]
    old = {f.foreman: (f.state, f.health, f.unheard, f.pending) for f in (before.foremen if before else ())}
    for f in now.foremen:
        if old.get(f.foreman) != (f.state, f.health, f.unheard, f.pending):       # a wait's reason, not its minutes
            out.append(f"{f.foreman} {f.said}" + (f" ({f.health})" if f.health and f.health != "ok" else "")
                       + (f" {f.unheard}" if f.unheard else ""))
    seen = {(a.ts_ms, a.code) for a in (before.alerts if before else ())}
    for a in now.alerts:
        if (a.ts_ms, a.code) not in seen:
            out.append(catalogue.render({"code": a.code, "args": a.args, "staff": a.staff, "task": a.task}))
    asked = {(a.verb, a.at_ms, a.result) for a in (before.asks if before else ())}
    out += [f"ask {a.verb}: {a.result or 'waiting'}" for a in now.asks if (a.verb, a.at_ms, a.result) not in asked]
    return out


def follow(record: Path, *, console: Console | None = None, every: float = 1.0, minute: float = 60.0,
           lost_after: float = 60.0, clock: Callable[[], float] = time.monotonic,
           sleep: Callable[[float], None] = time.sleep, once: bool = False,
           gone: Callable[[], bool] | None = None, gone_every: float = 10.0,
           attempt: int | None = None) -> str | None:
    """The Run's lines until it ends (or once, with `once`): its verdict, or None. `gone`: whether the launch's
    overseer is gone (its process, or its Slurm job), asked at most every `gone_every` seconds; gone with no end
    written, the launch was lost (`lost`). The followed attempt’s durable end wins even when a successor
    already has live state; `attempt` binds a launcher’s own attempt, otherwise the latest at entry."""
    console = console or Console(highlight=False, soft_wrap=True)
    reader = find.Reader(clock)
    attempt = find.last_attempt(record) if attempt is None else attempt
    before: view.RunView | None = None
    said_at = asked_at = waiting = None
    while True:
        if gone is not None and (asked_at is None or clock() - asked_at >= gone_every):
            asked_at = clock()
            if gone():
                run = view.watch(record, reader, lost_after=lost_after)    # its end may have come just before
                if run is not None and run.ended and (attempt is None or run.attempt == attempt):
                    console.print(run_line(run), markup=False)
                    return (run.end or {}).get("verdict") or run.verdict
                end = find.end_line(record, attempt) if attempt is not None else None
                if end is not None:
                    console.print(f"{record} · attempt {attempt} · {end['verdict']} · end recorded", markup=False)
                    return end["verdict"]
                console.print(f"{record}: its overseer is gone with no end written: lost", markup=False)
                return "lost"
        run = view.watch(record, reader, lost_after=lost_after)
        end = find.end_line(record, attempt) if attempt is not None else None
        if end is not None and (run is None or not run.ended or run.attempt != attempt):
            console.print(f"{record} · attempt {attempt} · {end['verdict']} · end recorded", markup=False)
            return end["verdict"]
        if run is not None:
            for line in changes(before, run):
                console.print(f"{run.aer or run.run}: {line}", markup=False)
            if said_at is None or clock() - said_at >= minute or once or run.ended:
                console.print(run_line(run), markup=False)
                said_at = clock()
            before = run
            if run.ended:
                return (run.end or {}).get("verdict") or run.verdict
        elif once:
            console.print(f"{record}: {find.unstarted(record, wait=True)}", markup=False)
        elif (now := find.unstarted(record)) != waiting:
            console.print(f"{record}: {now}", markup=False)
            waiting = now
        if once:
            return None
        sleep(every)
