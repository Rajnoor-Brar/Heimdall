"""`heimdall runs` (rank 9, round 63 P9c, P9d; design 31 · 06 § What opens what, 02 § Asks).

    runs                      the Runs found (A17's scan), plain
    runs <AER>                that Run's state once, plain
    runs -w [AER]             that Run, or the newest live one, until it ends: a panel that keeps up; the console with
                              heimdall -c, plain lines with heimdall -p or off a terminal
    runs -s|-p|-r <AER>       stop, pause, resume: an ask in live/asks/ (02 § Asks), applied within state_every
    runs -c <task> <AER>      cancel a running task
    runs -l <AER> <task>      a task's tools' logs, plain (`--crit`: that criticality and above; all by default)
    runs --5|--10|--20|--50   the latest N Runs; --week, --month: every Run of the last 7 or 28 days (today's)
    runs --jobs N <AER>       at most N foreman jobs from now (Slurm)
    runs -ss <AER>, -s --force  kill: the ask, and `scancel` of every job the published work.db's staff names, so a
                              dead overseer cannot block a kill"""

from __future__ import annotations

import argparse
import subprocess

from rich.console import Console

from core.cli import jobs as cli_jobs
from core.cli import view
from core.cli.strict import Parser
from core.execution import asks, settings, workdb
from core.logging import catalogue
from core.offices import jobs
from core.primitives.errors import HeimdallError
from core.primitives.paths import host_run
from core.tools import old_runs
from core.ui import formatting as fmt
from core.ui.printers import dash, plain
from core.watcher import find
from core.watcher import runs as found


def parser() -> argparse.ArgumentParser:
    out = Parser(prog="heimdall runs", description="the Runs, and one Run's state")   # --1 is no --10
    out.add_argument("aer", nargs="?", help="a Run: its AER (records/<assignment>/<errand>/<…>), or a unique tail")
    out.add_argument("-w", "--watch", action="store_true", help="watch it, live, until it ends")
    out.add_argument("-s", "--stop", action="count", default=0, help="stop; twice: kill")
    out.add_argument("--force", action="store_true", help="with -s: kill")
    out.add_argument("-p", "--pause", action="store_true", help="pause: no task starts until resume")
    out.add_argument("-r", "--resume", action="store_true", help="resume")
    out.add_argument("-c", "--cancel", metavar="TASK", help="cancel a running task")
    out.add_argument("--jobs", type=int, metavar="N", help="at most N foreman jobs from now (Slurm; 0: no limit)")
    out.add_argument("task", nargs="?", help="with -l: the task (its point, or a run-level stage)")
    out.add_argument("-l", "--logs", action="store_true", help="the task's tools' logs, plain")
    limits = out.add_mutually_exclusive_group()
    for limit in (5, 10, 20, 50):                    # today's (round 64 P10a)
        limits.add_argument(f"--{limit}", dest="limit", action="store_const", const=limit,
                            help=f"the latest {limit} Runs, ended ones too")
    limits.add_argument("--week", dest="days", action="store_const", const=7, help="every Run of the last 7 days")
    limits.add_argument("--month", dest="days", action="store_const", const=28, help="every Run of the last 28 days")
    out.add_argument("--json", action="store_true", help="the listed Runs as JSON: one object per Run, keyed by the columns")
    out.add_argument("--crit", default="info", choices=catalogue.CRITICALITY,
                     help="with -l: that criticality and above (default: all)")
    return out


#: The aliases (`heimdall stop AER` is `runs -s AER`): each its flag, whether it can do without a Run, and its Run's help.
ALIASES = {"stop": ("-s", False), "pause": ("-p", False), "resume": ("-r", False), "cancel": ("-c", False), "watch": ("-w", True)}


def alias_parser(name: str) -> argparse.ArgumentParser:
    out = Parser(prog=f"heimdall {name}")
    out.add_argument("aer", nargs="?" if ALIASES[name][1] else None,
                     help="a Run: its AER, <A>/<E>/<R>, or a unique tail of it" + (" (default: the newest live one)" if ALIASES[name][1] else ""))
    if name == "cancel":
        out.add_argument("task", help="the task: its point, or a stage of the Run")
    if name == "stop":
        out.add_argument("--force", action="store_true", help="end it at once, what runs with it")
    return out


def aliased(name: str, args) -> list[str]:
    """An alias's words as `runs` takes them."""
    flag = ALIASES[name][0]
    return ["runs", flag, *([args.task] if name == "cancel" else []), *([args.aer] if args.aer else []),
            *(["--force"] if getattr(args, "force", False) else [])]


def asked(given) -> tuple[str, dict] | None:
    """The ask the flags name, or None; more than one is refused."""
    chosen = [(verb, args) for verb, args, on in (
        ("kill", {}, given.stop >= 2 or (given.stop and given.force)), ("stop", {}, given.stop == 1 and not given.force),
        ("pause", {}, given.pause), ("resume", {}, given.resume),
        ("cancel", {"task": given.cancel}, given.cancel is not None),
        ("foremen", {"jobs": given.jobs}, given.jobs is not None)) if on]
    if len(chosen) > 1:
        raise HeimdallError("one ask at a time: " + ", ".join(v for v, _ in chosen), where="heimdall runs")
    return chosen[0] if chosen else None


def jobs_of(record) -> list[str]:
    """Every Slurm job the published `live/work.db`'s `staff` names, its overseer's too (02 § Asks); an overseer that
    handed over and has ended is left out, since `scancel` fails on a job Slurm has forgotten."""
    from core.execution import slurm
    jobs = []
    last = find.last_attempt(record)
    for line in find.attempts(record):                 # the overseer's job: its submitted line
        if line.get("kind") == "submitted" and line.get("attempt") == last and (line.get("overseer") or {}).get("job"):
            jobs.append(str(line["overseer"]["job"]))
    jobs = [job for job in jobs[:-1] if slurm.sacct(job)[0] not in slurm.ENDED] + jobs[-1:]
    path = record / "live" / "work.db"
    if path.is_file():
        conn = workdb.read_only(path)
        try:
            jobs += [str(j).split("+")[0] for (j,) in conn.execute(
                "SELECT job FROM staff WHERE job IS NOT NULL AND state IN ('submitted','up','draining')")]
        finally:
            conn.close()
    return list(dict.fromkeys(jobs))


def unrecorded(record) -> list[str]:
    """The Run's jobs Slurm has by their names, its overseers' first: one whose `sbatch` never answered is in no file."""
    from core.execution import slurm
    path = record / "live" / "work.db"
    if not path.is_file():
        return []
    conn = workdb.read_only(path)
    try:
        meta = workdb.meta(conn)
        slurmed = conn.execute("SELECT 1 FROM launches WHERE scheduler = 'slurm'").fetchone()
    finally:
        conn.close()
    if not slurmed or not meta.get("run"):
        return []
    return [*slurm.overseers(meta["run"]), *(slurm.staffed(meta["run"], record) or ())]


def scancel(jobs: list[str]) -> list[str]:
    """`scancel` of each job; what it said when it failed."""
    said = []
    for job in jobs:
        try:
            done = host_run(["scancel", job], timeout=60)
        except (OSError, subprocess.TimeoutExpired) as error:
            said.append(f"scancel {job}: {error}")
            continue
        if done.returncode != 0:
            said.append(f"scancel {job}: {(done.stderr or done.stdout).strip()[-200:]}")
    return said


def end_waiting(entry, job: str, asked_at, console: Console, seconds: float = 30.0) -> int | None:
    """`runs -s` and `-ss` of a Run that waits for its next overseer: that job cancelled while it is pending, then the
    foremen's, and the Run ended here. None: it has started, and reads the ask itself."""
    import time

    from core.execution import chain, slurm
    from core.execution.overseer import keep_states
    slurm.scancel(job, pending=True)
    until = time.monotonic() + seconds
    while (state := slurm.sacct(job)[0]) not in slurm.ENDED:
        if state and state != "PENDING":
            console.print(f"{entry.aer}: its overseer, job {job}, has started: it reads the ask", markup=False)
            return None
        if time.monotonic() > until:
            console.print(f"{entry.aer}: Slurm still has job {job} pending: the ask waits for it", markup=False)
            return 1
        time.sleep(0.5)
    if find.awaited(entry.record) != job:              # it started, and was cancelled then
        return None
    overseers = {str(line["overseer"].get("job")) for line in find.attempts(entry.record) if line.get("overseer")}
    failed = scancel([other for other in jobs_of(entry.record) if other not in overseers])
    (entry.record / "live" / "endpoint").unlink(missing_ok=True)       # no foreman writes its state after this
    keep_states(entry.record, entry.attempt)
    chain.finish_pending(entry.record, entry.attempt, by="runs")
    _filed(entry.record, asked_at)
    for line in failed:
        console.print(line, markup=False)
    console.print(f"{entry.aer}: stopped before its next overseer, job {job}, started", markup=False)
    return 1 if failed else 0


def print_logs(entry, task: str, min_crit: int, console: Console) -> int:
    """A task's tools' logs in the Run's last attempt, as the app's log screen shows them; 1 when it has none."""
    from core.watcher import logs
    found_lines, said = logs.task_logs(entry.record, entry.attempt, logs.point_of(task), min_crit=min_crit)
    for line in found_lines:
        console.print(logs.render(line), markup=False)
    for line in said:
        console.print(line, markup=False)
    if not found_lines and not said:
        console.print(f"no logs of {task} in attempt {entry.attempt} of {entry.aer}", markup=False)
        return 1
    return 0


def main(argv: list[str]) -> int:
    given = parser().parse_args(argv)
    console = Console(highlight=False, soft_wrap=True)
    lost_after = float(settings.runs()["lost_after"])
    ask = asked(given)
    if (job := jobs.named(given.aer)) is not None:
        return of_job(job, ask, given, console)
    if ask is not None:
        if not given.aer:
            raise HeimdallError(f"heimdall runs: {ask[0]} needs the Run's AER", where="heimdall runs")
        entry = found.resolve(given.aer)
        verb, args = ask
        path = asks.write(entry.record, verb, args)
        console.print(f"{entry.aer}: asked {verb}" + (f" {args}" if args else "") + f" ({path.name})", markup=False)
        from core.execution import chain
        waiting = find.queued(entry.record) if verb in ("stop", "kill") else None
        if waiting:
            console.print(f"{entry.aer}: queued chain will skip it", markup=False)
        elif waiting is False:                         # its chain is gone: nothing reads an ask, so it is ended here
            chain.finish_pending(entry.record, entry.attempt, find.CHAIN_GONE)
            _filed(entry.record, path)
            console.print(f"{entry.aer}: its chain is gone; ended, never started", markup=False)
            return 0
        if verb in ("stop", "kill") and (job := find.awaited(entry.record)):
            if (code := end_waiting(entry, job, path, console)) is not None:
                return code
        if verb == "stop":
            from core.execution import slurm
            queued = [job for job in jobs_of(entry.record) if slurm.sacct(job)[0] == "PENDING"]
            if queued and not (entry.record / "live" / "endpoint").exists():
                failed = scancel(queued)
                for line in failed:
                    console.print(line, markup=False)
                if not failed:
                    chain.finish_pending(entry.record, entry.attempt)
                    _filed(entry.record, path)
                    console.print(f"{entry.aer}: cancelled queued Slurm job; skipped before its turn", markup=False)
                return 1 if failed else 0
        if verb == "kill":
            ended = jobs_of(entry.record)
            failed = scancel(ended)
            if more := [job for job in unrecorded(entry.record) if job not in ended]:
                ended, failed = [*ended, *more], [*failed, *scancel(more)]
            if ended:
                console.print(f"{entry.aer}: scancel {' '.join(ended)}", markup=False)
            for line in failed:
                console.print(line, markup=False)
            return 1 if failed else 0
        return 0
    if given.logs:
        if not (given.aer and given.task):
            raise HeimdallError("heimdall runs -l needs the Run's AER and a task", where="heimdall runs")
        return print_logs(found.resolve(given.aer), given.task, catalogue.CRITICALITY.index(given.crit), console)
    if given.watch:
        if not given.aer and (job := newest_job(found.scan())) is not None:
            return cli_jobs.watch(job, "dashboard")
        entry = found.resolve(given.aer)
        shown = view.view("dashboard", live=True)
        if shown == "plain":
            verdict = plain.follow(entry.record, console=console, lost_after=lost_after)
            return 0 if verdict in (None, "done") else 1
        if shown == "dashboard":
            try:
                return 0 if dash.follow_run(entry.record, lost_after=lost_after) in (None, "done") else 1
            except KeyboardInterrupt:
                pass
        else:
            from core.cli.app import open_app
            open_app("watch", entry.record)
        for line in cli_jobs.left_run(entry.record):
            print(line)
        return 0
    if given.aer:
        entry = found.resolve(given.aer)
        if view.view() == "dashboard":
            dash.follow_run(entry.record, lost_after=lost_after, once=True)
            return 0
        plain.follow(entry.record, console=console, lost_after=lost_after, once=True)
        return 0
    entries = listed(found.scan(), given.limit, given.days)
    if given.json:
        import json
        print(json.dumps([{"run": e.aer, "attempt": e.attempt, "state": e.state, "at": e.at, **({"cause": e.cause} if e.cause else {}),
                           **({"mark": mark_of(e)} if mark_of(e) else {})} for e in entries], indent=1))
        return 0
    if view.view() == "dashboard":
        dash.runs(given.limit, given.days)
        return 0
    if not entries:
        console.print("no Run found in the registered work dirs", markup=False)
    named = [e.aer + (f" [{mark_of(e)}]" if mark_of(e) else "") for e in entries]
    width = max((len(n) for n in named), default=3)
    for e, name in zip(entries, named):
        console.print(f"{name:<{width}}  attempt {e.attempt:>3}  {e.state:<8}  {e.at}" + (f"  ({e.cause})" if e.cause else ""),
                      markup=False)
    for job in jobs.live():
        console.print(f"{job.name:<{width}}  job          running   {fmt.spoken(job.took)}  {job.line}", markup=False)
    for records in found.records_folders():
        if old := old_runs.found(records):
            console.print(f"{len(old)} Heimdall 2 Run{'s' if len(old) > 1 else ''} not listed: {old_runs.command(records)}", markup=False)
    return 0


def of_job(job, ask: tuple | None, given, console: Console) -> int:
    """`runs`' flags given a job's name (core.offices.jobs) in place of a Run's."""
    if ask is not None:
        console.print(cli_jobs.ask(job, ask[0]), markup=False)
        return 0
    if given.logs:
        raise HeimdallError(f"{job.name} is a job: it has no task", hint=f"heimdall log {job.name}")
    if given.watch:
        return cli_jobs.watch(job, "dashboard")
    for line in cli_jobs.printout(job):
        console.print(line, markup=False)
    return 0


def newest_job(entries: list):
    """The live job begun after the newest live Run last moved, or with no Run live: what `watch` alone follows."""
    from core.primitives import fileio
    runs = [_when(e.at, fileio) for e in entries if e.live]
    return next((job for job in jobs.live() if not runs or job.begun > max(runs)), None)


def _filed(record, path) -> None:
    """The ask just written, done here and not by an overseer."""
    for ask in asks.waiting(record):
        if ask.path == path:
            asks.file_away(ask, asks.DONE)


def mark_of(entry) -> str | None:
    """The Run's mark (V223), as today's listing said it beside its configuration; none for a mark file not read."""
    from core.tools.record_snapshot import run_mark
    try:
        return run_mark(entry.record) or None
    except HeimdallError:
        return None


def listed(entries: list, limit: int | None, days: int | None, now: float | None = None) -> list:
    """The Runs `runs` lists, the newest first: `limit`, the latest N; `days`, those whose last line is that young;
    else every one found (the current list of today's, its queued and held Runs, waits for the registry: round 65)."""
    import time
    from core.primitives import fileio
    if limit is not None:
        return entries[:limit]
    if days is not None:
        since = (now if now is not None else time.time()) - days * 86400
        return [e for e in entries if _when(e.at, fileio) >= since]
    return entries


def _when(stamp: str, fileio) -> float:
    try:
        return fileio.epoch(stamp)
    except (TypeError, ValueError):
        return 0.0
