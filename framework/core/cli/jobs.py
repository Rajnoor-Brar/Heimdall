"""The long actions as jobs (rank 10, round 67.1 P4): which command line becomes one, its start, how its view opens, and
what is printed when that view is left. The job itself, its files and its end are `core.offices.jobs`'."""

from __future__ import annotations

import time

from core.cli import view
from core.offices import jobs
from core.primitives.errors import HeimdallError
from core.ui import formatting as fmt
from core.ui.printers import dash

#: A job that ends within so many seconds is printed as the command itself would have, no view opened.
SHORT = 3.0
#: The lines of a job's output its printout keeps.
LAST = 12


def wanted(argv: list[str]) -> bool:
    """Whether this command line runs as a job: a long action, watched. Plain, or off a terminal, it runs here."""
    return jobs.is_long(argv) and jobs.MINE is None and view.view("console", live=True) != "plain"


def launch(argv: list[str]) -> int:
    """`heimdall argv` begun as a job, and its view opened: the console, or the dashboard asked for by name. Ctrl-C before
    it opens leaves the view, as it does later: the job goes on, and what stands in the terminal says so."""
    job = jobs.start(argv)
    try:
        ended = ended_within(job, SHORT)
    except KeyboardInterrupt:
        for line in ["", *printout(job)]:
            print(line)
        return code_of(job) if not job.live else 0
    if ended:
        for line in job.said():
            print(line)
        return code_of(job)
    return watch(job)


def ended_within(job: jobs.Job, seconds: float, every: float = 0.05) -> bool:
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        if not job.live:
            return True
        time.sleep(every)
    return not job.live


def watch(job: jobs.Job, default: str = "console") -> int:
    """The job in the view asked for until it ends or is left, then what there is to know of it. A job that goes on is 0."""
    shown = view.view(default, live=True)
    if shown == "console":
        from core.cli.app import open_app
        open_app("jobs", job=job.name)
    elif shown == "dashboard":
        try:
            dash.follow_job(job)
        except KeyboardInterrupt:
            pass
    else:
        return follow(job)
    for line in printout(job):
        print(line)
    return code_of(job) if not job.live else 0


def follow(job: jobs.Job, every: float = 0.5) -> int:
    """The job's own lines, plain, until it ends."""
    tail = jobs.Tail(job.output)
    while True:
        going = job.live
        for line in tail.look(last=not going):
            print(line, flush=True)
        if not going:
            return code_of(job)
        time.sleep(every)


def code_of(job: jobs.Job) -> int:
    return job.code if job.code is not None else 1


def printout(job: jobs.Job) -> list[str]:
    """What stands in the terminal once a job's view is gone: how far it is and the way back, or how it ended."""
    state = job.state
    out = [f"{job.name}: {state}, {fmt.spoken(job.took)} · {job.line}"]
    if state != "running":
        said = [line for line in job.said() if line.strip()]
        out += [f"  {line}" for line in said[-LAST:]]
        return out + ([f"  all it said: heimdall log {job.name}"] if len(said) > LAST or state != "done" else [])
    out += [f"  {line}" for line in step_lines(job)]
    return out + [f"  back to it: heimdall watch {job.name}", f"  stop it:    heimdall stop {job.name}"]


def step_lines(job: jobs.Job) -> list[str]:
    rows = jobs.Steps(job.folder / "steps.jsonl").look()
    names = [f"{row.stage} · {row.name}" + (f" · {row.of}" if row.of else "") for row in rows]
    width = max(map(len, names), default=0)
    out = []
    for name, row in zip(names, rows):
        count = f"{row.done:,}/{row.total:,} {row.unit}{'s' if row.total != 1 else ''}" if row.total is not None else ""
        out.append(f"{name:<{width}}  {'done' if row.state == 'ended' else 'at work'}  {count}".rstrip())
    return out


def ask(job: jobs.Job, verb: str) -> str:
    """`stop` or `kill` of a job: what was done, said. A job takes no other ask."""
    if verb not in ("stop", "kill"):
        raise HeimdallError(f"{job.name} is a job, not a Run: it is stopped, never {verb}{'d' if verb[-1] == 'e' else 'ed'}",
                            hint=f"heimdall stop {job.name}")
    job.stop(kill=verb == "kill")
    if ended_within(job, 10.0):
        return f"{job.name}: {'killed' if verb == 'kill' else job.state}"
    return f"{job.name}: asked to stop; it finishes what it is writing (heimdall stop {job.name} --force ends it at once)"


def left_run(record, attempt: int | None = None) -> list[str]:
    """What stands in the terminal once a Run's view is left: its line, its stages, and the way back."""
    from core.execution import settings
    from core.ui.printers import plain
    from core.watcher import find
    from core.watcher import view as views
    run = views.watch(record, find.Reader(), lost_after=float(settings.runs()["lost_after"]))
    if run is None:
        return []
    aer = run.aer or run.run
    out = [plain.run_line(run)]
    if stages := [f"{s.stage} {s.state}" for s in run.stages]:
        out.append("  " + " · ".join(stages))
    if run.ended:
        return out + [f"  what it made: heimdall show {aer}"]
    return out + [f"  back to it: heimdall watch {aer}", f"  stop it:    heimdall stop {aer}"]
