"""A Run's lines as the Watch page and the dashboard draw them (round 67.1): its head, and a worker's task with a line a
tool. Markup from the watcher's view alone: a bar is drawn from what a tool counted, and a share is the staff's own."""

from __future__ import annotations

from functools import partial
from pathlib import Path

from core.ui import formatting as fmt
from core.ui import runs_facts
from core.watcher.view import RunView, ToolView, WorkerView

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
            room = max(20, width - margin - 3 - names - states - 4) if width else 60
            said = t.line if len(t.line) <= room else t.line[:room - 1] + "…"
            body += "  " + fmt.muted((said or "nothing counted yet") if t.state == "running" else "")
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


def _row(margin: int, said: str, body: str, bold: bool = False) -> str:
    return fmt.row(said, body, bold, margin)


def task_lines(w: WorkerView, order: dict[str, int], density: str, wide: bool, margin: int, width: int = 0) -> list[str]:
    """A worker's task: its time, its place and its name, then a line a tool; one line in all when compact."""
    row = partial(_row, margin)
    if w.state == "dead" and not w.task:
        return [row(w.worker, f"{fmt.state('lost')} its process is gone")]
    name, _, part = (w.point or w.task or "").partition("/shards/")
    digits = max(2, len(str(len(order))))
    what = f"point {order[name]:0{digits}}/{len(order):0{digits}}" if name in order else "stage"
    took = times(w.elapsed_s, w.eta.seconds if w.eta is not None else None, wide)
    shard = fmt.muted(f"  shard {w.shard or part}") if w.shard or part else fmt.muted("  prepare") if "/prepare/" in (w.task or "") else ""
    if density == "compact":
        size = 26 if wide else 10
        shown = name if len(name) <= size else "…" + name[1 - size:]
        drawn = f"{fmt.strip(w.progress.value, 20 if wide else 8)} {fmt.percent(w.progress):>4}" if w.progress else fmt.muted(w.state)
        return [row(took, f"{fmt.muted(what)}  {fmt.esc(f'{shown:<{size}}')} {drawn}" + (f"  {fmt.muted(fmt.rate_fixed(w.rate))}" if wide else ""))]
    full = density == "full"
    more = fmt.muted(f"   {w.worker} · {w.state}" + (f" · {w.rss_mb:,.0f} MB" if w.rss_mb is not None else "")
                     + (f" · {fmt.percent(w.progress)}" if w.progress else "")) if full else ""
    out = [row(took, f"[bold]{what}[/]  [bold]{fmt.esc(name)}[/]{shard}{more}", True)]
    out += tool_rows(w.tools, wide, full, margin, width) or [row("", fmt.muted(f"{w.state} · no tool started yet"))]
    if full and w.progress and w.progress.method:
        out.append(row("", fmt.muted(f"progress: {w.progress.method}")))
    return out


def state_of(run: RunView) -> str:
    """A Run's state in one word, by its overseer's own numbers."""
    if run.ended:
        return run.verdict or "ended"
    if runs_facts.stopping(run):
        return "stopping"
    if runs_facts.paused(run):
        return "paused"
    if run.foremen and all(f.pending is not None for f in run.foremen):
        return "pending"
    return run.phase if run.phase in fmt.STATES else "running"


def head(run: RunView, record: Path, bar: int = 32, short: bool = False, kill: str = "k") -> list[str]:
    """Its name, its state, its times, its events against a bar of `bar` cells, its stages; `short`: three lines. `kill`: what ends
    at once a Run asked to stop."""
    points, events, state = run.totals.points, run.totals.events, state_of(run)
    name = f"[bold]{fmt.esc(run.aer or '/'.join(record.parts[-3:]))}[/]  " + fmt.muted(f"{run.scheduler} · {run.host} · attempt {run.attempt}")
    said = [fmt.state(state), f"points {points.done}/{points.total}"]
    said += [f"[bold $error]FAILED {points.failed}[/]"] if points.failed else []
    said += [f"[bold $error]{run.unheard}[/]"] if run.unheard else []
    said += [fmt.muted(f"what runs now finishes; {kill} ends it")] if state == "stopping" else []
    phrase = run.phase if run.phase not in fmt.STATES and run.phase != "ended" else ""
    said += [f"[$warning]{fmt.esc(phrase)}[/]"] if phrase else []
    line, eta = "  ·  ".join(said), "" if run.ended else f"ETA {fmt.eta(run.eta)}"
    if short:
        return [name, line, f"{fmt.strip(run.progress.value, 18)} {fmt.percent(run.progress):>4}  "
                            + fmt.muted(f"{fmt.rate_fixed(run.rate)} · {eta or 'ended'}")]
    ended = fmt.when(str(run.end.get("at", ""))) if run.end else ""
    times_ = "  ·  ".join(w for w in (f"ended {ended}" if ended else "", f"elapsed {fmt.duration(run.elapsed_s)}", eta) if w)
    out = [name, "", line, fmt.muted(times_), "",
           f"events {fmt.fixed(events.done, whole=True)} / {fmt.fixed(events.total, whole=True).strip()}  {fmt.strip(run.progress.value, bar)} "
           f"{fmt.percent(run.progress):>4}  {fmt.rate_fixed(run.rate)}".rstrip()]
    if run.stages:
        out.append(fmt.muted("stages") + "   " + "   ".join(runs_facts.stage(s) for s in run.stages))
    return out
