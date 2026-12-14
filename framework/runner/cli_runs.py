"""A job acted on from the command line (rank 5): `heimdall runs` and its prompt (`VERBS`, `act_on`), `--resume`,
`--again` and a relaunch, `heimdall runs -s` and `heimdall runs -w`."""

from __future__ import annotations

import contextlib
import os
import shutil
import sys
import time
import tomllib
from pathlib import Path

from . import (house_clean, house_render, house_status, jobqueue, launch, launch_view, paths, record_snapshot, runs, session_jobs, session_queue, site,
               stopping)
from .cli_parse import parse
from .cluster_watch import progress_lines, submission_named
from .errors import HeimdallError
from .events import connect
from .paths import find_work
from .watch import follow_events, follow_file


def stop_named(job: str | None, hold: bool = False, wait: bool = True, force: bool = False) -> int:
    """`heimdall runs -s [JOB]` (once `heimdall stop`; V183): a running job of yours asked to stop, as s in its view does (its
    points end cleanly, partial outputs kept, a rerun resumes), then waited for (Ctrl-C leaves the waiting). Without
    a JOB: your only running job in this work dir."""
    if job and submission_named(job):                     # a Run: its latest submission asked, or scancelled
        from .cluster import stop
        return stop(submission_named(job)[0], force)
    if job:
        live = house_status.live_runs()
        entry = session_jobs.run_ref(job, live)[0]
        if entry.cluster:                                   # a submission: asked to stop, or scancelled (design 29 P5.2)
            from .cluster import stop
            if not entry.submission:
                raise HeimdallError(f"{entry.id} is a submission with no jobs yet: nothing to cancel")
            return stop(Path(entry.submission), force)
        return stop_job(*job_at(job, "stopped", live), hold, wait)
    work = find_work()
    if work is None:
        raise HeimdallError("stop which job? outside a work dir, name it", hint="heimdall runs -s JOB (heimdall runs lists them)")
    here = house_status.runs_here(work)
    found = [(n, h) for n, h in house_status.live_runs() if h in here]
    if not found:
        cluster = next((e for e in runs.entries() if e.cluster and runs.state_of(e).word == "submitted"), None)
        raise HeimdallError("no running job to stop in this work dir",
                            hint=(f"its cluster jobs: heimdall runs -s id:{cluster.id}"
                                  if cluster else "heimdall runs lists what runs"))
    if len(found) > 1:
        raise HeimdallError(f"{len(found)} jobs run in this work dir: " + "; ".join(
            f"pid:{h.get('pid')} {Path(h.get('config', '')).stem} · {', '.join(h.get('configurations', []))}" for _, h in found),
            hint="name one: heimdall runs -s pid:N")
    hello = found[0][1]
    return stop_job(runs.entry(hello["id"]) if hello.get("id") else None, found[0], hold, wait)


def stop_job(stopped: runs.RunEntry | None, found: tuple, hold: bool, wait: bool) -> int:
    """A resolved running job, its entry (None: a socket without one) and its watch socket (house_status.live_runs' (name,
    hello)), asked to stop (SIGINT); `hold`: the jobs queued after it held first; `wait`: waited for until it ends
    (Ctrl-C leaves the waiting). The watch sockets are not asked again."""
    _, hello = found
    session_jobs.refuse_unreachable(stopped, stopped.id if stopped is not None else f"pid {hello.get('pid')}", hello)
    if stopped is not None and runs.state_of(stopped).word in ("queued", "held"):
        raise HeimdallError(f"{stopped.id} is {runs.state_of(stopped).word}: a queued job is cancelled, not stopped",
                            hint=f"heimdall runs --cancel {stopped.id}")
    pid = hello["pid"]
    held = jobqueue.followers_of(stopped.id) if stopped is not None and hold else []
    with runs.queue_lock():                                 # asked before the signal: none takes its turn meanwhile
        jobqueue.refuse_pending(f.id for f in held)         # a refused hold stops nothing
        for follower in held:
            jobqueue.ask(follower.id, "hold", locked=True)
    launch.ring(pid, "stop")
    what = f"{Path(hello.get('config', '')).stem} · {', '.join(hello.get('configurations', []))}"
    print(f"stopping pid {pid}: {what} (a first stop lets its points end cleanly, a second kills its tools at once; "
          f"heimdall runs -w pid:{pid} shows it)")
    if held:
        print("held until heimdall runs --dispatch: " + ", ".join(f.id for f in held))
    if not wait:
        return 0
    try:
        while not runs.ended(pid):
            time.sleep(0.25)
    except KeyboardInterrupt:
        print("no longer waiting; it is still stopping (heimdall runs)")
        return 0
    entry = runs.entry(hello["id"]) if hello.get("id") else None
    print(f"stopped: {runs.state(entry)}" if entry else "it has ended")
    return 0


def cmd_runs(args) -> int:
    """`heimdall runs [--5|--10|--20|--50|--week|--month]`: the current list (live, queued, held and paused jobs, indexed) or
    recent runs; else the one action its flag names on a JOB (`-w`, `-s`, `--cancel`, `--resume`, …, `-i`, `--jobs JOB M`)."""
    for given, needs, a, b in (("file", "watch", args.file, args.watch), ("hold", "stop", args.hold, args.stop),
                               ("no_wait", "stop", args.no_wait, args.stop)):
        if a and b is None:
            flag = "--" + given.replace("_", "-")
            raise HeimdallError(f"{flag} goes with -{needs[0]}", hint=f"heimdall runs -{needs[0]} {flag}"
                                + (" EVENTS.JSONL" if given == "file" else " JOB"))
    if args.queued_to is not None and args.resume is None and args.again is None:
        raise HeimdallError("--queued-to goes with --resume or --again", hint="heimdall runs --again JOB --queued-to JOB")
    if args.priority and args.queued_to is None:
        raise HeimdallError("--priority goes with --queued-to", hint="heimdall runs --again JOB --queued-to JOB --priority")
    if args.force and args.jobs is None and not args.stop:
        raise HeimdallError("--force goes with --jobs or -s", hint="heimdall runs --jobs JOB M --force")
    for name in ("older", "every", "keep_logs", "plan", "yes"):
        if getattr(args, name) not in (None, False) and not args.clean:
            flag = "--all" if name == "every" else "--" + name.replace("_", "-")
            raise HeimdallError(f"{flag} goes with --clean", hint=f"heimdall runs --clean {flag}")
    if args.older is not None and args.every:
        raise HeimdallError("--older and --all are two ages: give one", hint="heimdall runs --clean --all")
    if args.job is not None:                                 # `heimdall runs JOB` is `heimdall runs -i JOB`
        acting = [name for name in ("limit", "days", "watch", "stop", "resume", "pause", "forget", "cancel", "dispatch",
                                    "prioritise", "again", "resume_queue", "index", "jobs", "queue_slots", "merge", "sync")
                  if getattr(args, name) is not None] + (["clean"] if args.clean else [])
        if acting:
            raise HeimdallError(f"a JOB alone is heimdall runs -i JOB: not with --{acting[0].replace('_', '-')}",
                                hint=f"heimdall runs {args.job}, or heimdall runs --{acting[0].replace('_', '-')} … alone")
        args.index = args.job
    if args.watch is not None:
        return watch_named(None if args.watch is True else args.watch, args.file, args.plain, session_queue.live(args))
    if args.stop is not None:
        return stop_named(None if args.stop is True else args.stop, args.hold, not args.no_wait, args.force)
    if args.sync is not None:                               # round 47 P0: once heimdall run … --with slurm --sync
        return site.sync(session_jobs.submission_of(args.sync))
    if args.resume is not None:
        return resume_run(args.resume, args.queued_to, args.priority)
    if args.pause is not None:
        return pause_run(args.pause)
    if args.forget is not None:
        return session_jobs.forget_run(args.forget)
    if args.cancel is not None:
        return session_jobs.cancel_run(args.cancel)
    if args.dispatch is not None:
        return session_jobs.dispatch_run(args.dispatch)
    if args.prioritise is not None:
        return session_jobs.prioritise_run(args.prioritise)
    if args.again is not None:
        return again_run(args.again, args.queued_to, args.priority)
    if args.resume_queue is not None:
        return resume_queue(args.resume_queue)
    if args.clean:
        return clean_runs(args.older, args.every, args.state, args.keep_logs, args.plan, args.yes)
    if args.queue_slots is not None:
        return queue_slots(args.queue_slots)
    if args.merge is not None:
        return merge_queues(*args.merge)
    from . import workdirs
    try:
        titles = {entry["path"]: title for title, entry in workdirs.load().items()}
    except HeimdallError:
        titles = {}
    if args.jobs is not None:
        job, count = args.jobs
        if not count.strip().isdigit():
            raise HeimdallError(f"--jobs {job} {count}: M is a number of points at once", hint=f"heimdall runs --jobs {job} 4")
        return set_jobs(job, int(count), args.force)
    if args.index is not None:
        return act_on(args.index, titles, plain=args.plain)
    site.refresh(runs.entries())                         # a site's runs: one call a site (round 46 P11)
    states = house_status.check_states(args.state) if args.state else None
    color = house_status.wants_colour(sys.stdout, args.plain)
    width = shutil.get_terminal_size((80, 24)).columns if sys.stdout.isatty() else None
    if args.json:
        print(house_render.render(house_status.runs_rows(runs.entries(), house_status.live_runs(), titles, limit=args.limit, days=args.days,
                                           states=states, plots=args.plots), house_status.RUNS_COLUMNS, as_json=True))
        return 0
    for line in house_status.runs_listing(runs.entries(), house_status.live_runs(), titles, limit=args.limit, days=args.days,
                                   states=states, color=color, width=width, plots=args.plots,
                                   recent=house_status.RECENT_HOURS):
        print(line)
    return 0


def job_at(ref: str | int, verb: str, live: list | None = None) -> tuple[runs.RunEntry, tuple]:
    """A running job named by a JOB (run_ref), to be watched or stopped: its entry and its watch socket, (name, hello),
    from one answer of the watch sockets. A paused job, a cluster submission, a queued one and one no longer running
    are refused, each saying what to do. `live`: the watch sockets' answer, when the caller has it."""
    live = house_status.live_runs() if live is None else live
    entry, state, number = session_jobs.run_ref(ref, live)
    shown = f"[{number}] {entry.id}" if number else entry.id
    if verb == "stopped":
        session_jobs.refuse_newer(entry)
    if runs.paused(entry):
        raise HeimdallError(f"{shown} is paused: heimdall runs --resume {number or 'id:' + entry.id}",
                            hint=f"a paused job has nothing to be {verb} until it is resumed")
    session_jobs.refuse_unreachable(entry, shown, act=verb == "stopped", signal_it=verb == "stopped")
    if state.word in ("queued", "held"):
        if verb == "stopped":
            raise HeimdallError(f"{shown} is {state.word}: a queued job is cancelled, not stopped",
                                hint=f"heimdall runs --cancel {number or 'id:' + entry.id}")
        raise HeimdallError(f"{shown} is {state}: nothing is {verb} until its turn",
                            hint=f"its log: {entry.log or runs.log_of(entry.id)}; heimdall runs --dispatch {number or 'id:' + entry.id} starts it now")
    if state.word != "live" or number is None:
        raise HeimdallError(f"{shown} is {state}: it cannot be {verb} from here")
    found = next(((name, hello) for name, hello in live if hello.get("pid") == entry.pid), None)
    if found is None:
        raise HeimdallError(f"{shown} (pid {entry.pid}) has no watch socket: nothing to be {verb}",
                            hint="heimdall runs lists what runs")
    return entry, found


def unparsed(command: list[str], named: str) -> None:
    """A job's recorded command line read by today's parser: one that no longer parses (an older Heimdall's flags) is
    refused, never translated."""
    import io
    said = io.StringIO()
    try:
        with contextlib.redirect_stderr(said):
            parse(command)
    except SystemExit as exiting:
        if exiting.code:
            why = next((line.split("error: ", 1)[1] for line in said.getvalue().splitlines() if "error: " in line),
                       said.getvalue().strip() or "argparse refused it")
            raise HeimdallError(f"job {named} was started by an older Heimdall: its command line no longer parses ({why})",
                                hint=f"run it anew: heimdall {' '.join(command[:2])}") from None


def relaunch_entry(entry: runs.RunEntry, ref: int | str, resuming: bool, after: str | None = None,
                   from_snapshot: bool = True, new: str | None = None, quiet: bool = False, priority: bool = False,
                   grand: float | None = None) -> int:
    """A run's own command again (runs.again: its argv without --worker, detached), by its checkout's bin/heimdall,
    from its work dir ($HEIMDALL_WORK and $HEIMDALL said so), with the latest attempted Run's recorded config snapshot
    in place of live `configs/`, so it continues from its records, its complete points skipped. Its new run's id is
    chosen here ($HEIMDALL_RUN_ID). `resuming` (a pause, by its [N] in the current list): the paused entry points at it
    (`resumed_by`), leaving the current list; else (a finished run, by its id) the entry is left as it is.
    A lost run of a queue is resumed the same way (`heimdall runs --resume-queue`). `after`: the run it is queued to (`--queued-to`;
    `priority`: in its queue's first place). `from_snapshot` False: a run that never began has no record, so it runs
    its own argv against today's `configs/`. `new`: the id it is given. `quiet`: the caller says what was done. `grand`:
    a lost grand queue member's place (V486), kept: it joins the grand queue again where it was."""
    label = f"[{ref}]" if isinstance(ref, int) else ref
    named = f"{label} {entry.id}" if isinstance(ref, int) else entry.id
    command = runs.again(entry)
    if not command or len(command) < 2:
        raise HeimdallError(f"{named} holds no heimdall run or plot command to run again",
                            hint="run it again by hand; heimdall runs --forget drops it from the list" if resuming
                            else "run it again by hand")
    unparsed(command, named)
    checkout = Path(entry.checkout or "")
    program = checkout / "framework" / "bin" / "heimdall"
    work = entry.work or ""
    if not entry.checkout or not program.is_file():
        raise HeimdallError(f"{named}'s Heimdall is not there: {program}",
                            hint=f"run it again by hand: heimdall {' '.join(command)}")
    if not work or not Path(work).is_dir():
        raise HeimdallError(f"{named}'s work dir is not there" + (f": {work}" if work else ""),
                            hint=f"run it again by hand from its work dir: heimdall {' '.join(command)}")
    new = new or runs.new_id()
    found = runs.entries()
    attempts = runs.chain_of(found, entry)
    env = {**os.environ, runs.ID_VAR: new, paths.WORK_VAR: work,       # its chain's next attempt (doc:runs-listing)
           runs.CHAIN_VAR: f"{runs.chain_id(found, entry)} {max(len(attempts), max((e.attempt or 0) for e in attempts)) + 1}"}
    if from_snapshot:
        config_root, config_name = resume_snapshot(entry, ref)
        command[1] = config_name
        env[paths.CONFIGS_VAR] = str(config_root)
    else:
        config_root = Path(work) / "configs"
        env.pop(paths.CONFIGS_VAR, None)
    if command[0] == "run" and _file_queues(command[1], config_root):             # a relaunch never waits for its file's queued-to; only
        command += ["-D", "heimdall.run.queued_to=false"]  # then, so an older checkout is never handed the key
    if after:
        command += ["--queued-to", after] + (["--priority"] if priority else [])
    elif grand is not None:
        command += ["--queue"]
        env[runs.GRAND_PLACE_VAR] = repr(float(grand))
    if paths.HEIMDALL_VAR in env:                            # the checkout it ran with, not this shell's
        env[paths.HEIMDALL_VAR] = str(checkout)
    if not quiet:
        print(f"{'resuming' if resuming else 'running again'} {named}: heimdall {' '.join(command)}\n  in {work}, by {program}")
    if "--rerun-since" in command:
        print("  note: its --rerun runs again what was complete before it began, not what it completed itself",
              file=sys.stderr)
    if resuming:
        env[runs.RESUMES_VAR] = entry.id  # its worker clears resumed_by again if it never runs (exit 2)
        runs.update(entry.id, resumed_by=new, resumed=round(time.time(), 3))
    code = runs.relaunch([str(program), *command], work, env).returncode
    if code:
        if resuming:
            runs.update(entry.id, resumed_by=None, resumed=None)
            print(f"not resumed: its command exited {code}; {label} stays {'paused' if runs.paused(entry) else 'lost'}",
                  file=sys.stderr)
        else:
            print(f"not run again: its command exited {code}", file=sys.stderr)
        return code
    if not quiet:
        print(f"{named} {'resumed' if resuming else 'run again'} as {new}: heimdall runs says whether it runs "
              "(a config error " + ("leaves it paused)" if resuming else "ends it at once)"))
    return 0


def _file_queues(name: str, configs: Path) -> bool:
    """Whether an errand file (`<A>/<E>` under `configs`, or a path) sets [heimdall] or [heimdall.run] queued_to
    itself; its imports are not read. False when it cannot be read: the relaunch then says nothing of it."""
    path = Path(name) if name.endswith(".toml") else configs / f"{name}.toml"
    try:
        table = tomllib.loads(path.read_text(encoding="utf-8")).get("heimdall", {})
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        return False
    tables = [table, table.get("run", {})] if isinstance(table, dict) else []
    return any(isinstance(t, dict) and "queued_to" in t for t in tables)


def _queue_target(entry: runs.RunEntry, after: str | None) -> str | None:
    """`--queued-to JOB` on a relaunch: the id of the run it names, which the relaunch's own `heimdall run --queued-to`
    then checks as any queued run's (an ended one, a cluster submission). Refused: a run of the relaunched run's own chain,
    which it would wait for for ever."""
    if after is None:
        return None
    target, _, number = session_jobs.run_ref(after)
    found = runs.entries()
    if runs.chain_id(found, target) == runs.chain_id(found, entry):
        raise HeimdallError(f"--queued-to {after} names {target.id}, an attempt of the run relaunched: it would wait for itself",
                            hint="queue it to another run, or leave --queued-to out")
    return target.id


def resume_run(ref: str | int, after: str | None = None, priority: bool = False) -> int:
    """`heimdall runs --resume RUN [--queued-to JOB [--priority]]`: a paused job resumed (relaunch_entry), at once or in
    JOB's queue; a paused job is live, so any form names it."""
    entry, state, number = session_jobs.run_ref(ref)
    session_jobs.refuse_newer(entry)
    if entry.drawing:
        raise HeimdallError(session_queue.NOTHING_TO_RESUME.format(entry.id), hint="its pages are drawn again from the records, whole")
    if not runs.paused(entry) or number is None:
        shown = f"[{number}]" if number else entry.id
        raise HeimdallError(f"{shown} is {state}, not paused: only a paused job is resumed",
                            hint=f"heimdall runs -w {number} follows it" if state.word == "live" and number else
                            "heimdall runs shows the current list")
    return relaunch_entry(entry, number, True, after=_queue_target(entry, after), priority=priority)


def again_run(ref: str | int, after: str | None = None, priority: bool = False) -> int:
    """`heimdall runs --again ID|N [--queued-to JOB [--priority]]`: a failed, stopped or lost run's own command again
    (relaunch_entry), at once or in JOB's queue; refused, with its state, for a run that goes or is paused (heimdall runs
    --resume), and a cluster submission's."""
    entry, state, number = session_jobs.run_ref(ref)
    session_jobs.refuse_newer(entry)
    shown = f"[{number}]" if number else entry.id
    if entry.cluster:
        raise HeimdallError(f"{shown} is a cluster submission: heimdall run --with slurm submits it again",
                            hint=f"its state: heimdall runs id:{entry.id}")
    if runs.paused(entry):
        raise HeimdallError(f"{shown} is paused, not finished: heimdall runs --resume {number or ''}".rstrip(),
                            hint="a pause continues from its records; --again is for a run that ended")
    if house_status._going(entry, state) or entry.finished is None and state.word != "lost":
        raise HeimdallError(f"{shown} is {state}, not finished: only a run that ended is run again",
                            hint=f"heimdall runs -w {number} follows it" if number else "heimdall runs shows the current list")
    return relaunch_entry(entry, entry.id if not number else number, False, from_snapshot=not entry.drawing,
                          after=_queue_target(entry, after), priority=priority)


def pause_run(ref: str | int) -> int:
    """`heimdall runs --pause JOB` (`p` at `runs -i`): a running job paused as `p` in its view pauses it (SIGUSR1,
    session_signals.catch_pause): no point more starts, its running points end, and it ends paused, for
    `heimdall runs --resume`; a second one is a force pause, its running points stopped at once. Refused for what cannot
    be signalled from here (refuse_unreachable), a drawing (it has nothing to resume) and a job that is not running."""
    entry, state, number = session_jobs.run_ref(ref)
    shown = f"[{number}]" if number else entry.id
    session_jobs.refuse_unreachable(entry, shown)
    if entry.drawing:
        raise HeimdallError(f"{shown}: " + session_queue.NOTHING_TO_RESUME.format(entry.id),
                            hint=f"heimdall runs -s {number or 'id:' + entry.id} ends it")
    if state.word in ("queued", "held"):
        raise HeimdallError(f"{shown} is {state}: it has not begun, so there is nothing to pause",
                            hint=f"heimdall runs --cancel {number or entry.id} ends it unrun")
    if state.word != "live" or not entry.pid:
        raise HeimdallError(f"{shown} is {state}, not running: there is nothing to pause",
                            hint=f"heimdall runs --resume {number} continues a pause" if number and runs.paused(entry) else
                            "heimdall runs lists what runs")
    launch.ring(entry.pid, "pause")
    print(f"{shown} {entry.id}: pausing: no point more starts, its running points end first, then it is paused "
          f"(heimdall runs --resume {number or 'id:' + entry.id}); --pause again stops its running points at once")
    return 0


def resume_queue(ref: str | int) -> int:
    """`heimdall runs --resume-queue ID|N`: the lost runs of the queue a run belongs to, each relaunched detached, in the
    queue's order, each from its Run's recorded config/ (as --again does), what was configured, whether it had begun to
    execute or not; only one accepted before config/ was recorded at acceptance (none named, or no snapshot there) from
    its own argv against today's `configs/`. Each is queued to the nearest earlier run that is live after this (a relaunched one, or an original
    still running, queued or held), or starts at once. Done, failed, stopped, paused and forgotten runs are left alone."""
    entry, _, _ = session_jobs.run_ref(ref)
    session_jobs.refuse_newer(entry)
    queue = entry.queue_id or entry.id
    members = runs.queue_of(runs.entries(), queue)
    by_pid = {hello.get("pid"): hello for _, hello in house_status.live_runs()}
    states = house_status.states_of(members, by_pid)
    lost = [e for e, state in states if state.word == "lost" and not state.resumed]
    if not lost:
        raise HeimdallError("nothing in this queue was lost", hint="heimdall runs --state lost lists what a reboot left")
    for e in lost:
        session_jobs.refuse_newer(e)
        if e.cluster:
            raise HeimdallError(f"{e.id} is a cluster submission: heimdall run --with slurm submits it again",
                                hint=f"its state: heimdall runs id:{e.id}")
    left = [f"…{e.id[-4:]} {state}" for e, state in states if e not in lost and state.word not in ("live", "queued", "held")]
    if left:
        print("left alone: " + ", ".join(left))
    if queue == runs.GRAND:                                  # V486: each again in the grand queue, at its own place
        for e in lost:
            new = runs.new_id()
            code = relaunch_entry(e, e.id, True, from_snapshot=_snapshotted(e), new=new, quiet=True,
                                  grand=e.queue.joined or e.started or time.time())
            if code:
                return code
            print(f"requeued …{e.id[-4:]} → {new}, in the grand queue at its place")
        return 0
    tail = None
    for e, state in states:
        if state.word in ("live", "queued", "held"):
            tail = e.id
        elif state.word == "lost" and state.resumed:           # an earlier call relaunched it: the run waits for that
            again = runs.entry(e.resumed_by)
            if again is not None and house_status.states_of([again], by_pid)[0][1].word in ("live", "queued", "held"):
                tail = again.id
        elif e in lost:
            recorded = _snapshotted(e)
            new = runs.new_id()
            code = relaunch_entry(e, e.id, True, after=tail, from_snapshot=recorded, new=new, quiet=True)
            if code:
                return code
            print(f"requeued …{e.id[-4:]} → {new}, after {tail or 'at once'}"
                  + ("" if recorded else " (no config/ recorded: from its own argv, against today's configs/)"))
            tail = new
    return 0


def _snapshotted(entry: runs.RunEntry) -> bool:
    """Whether a run's latest Run has its config/ recorded (snapshot.toml): what `--resume-queue` relaunches from."""
    named = [r for r in (entry.records or []) if isinstance(r, str)]
    return bool(named) and (Path(named[-1]).expanduser() / "config" / record_snapshot.SNAPSHOT).is_file()


def _found(entry: runs.RunEntry, number: int | None, verb: str) -> tuple[runs.RunEntry, tuple]:
    """The live job the prompt's run names (job_at), for its watch and stop."""
    return job_at(number or "id:" + entry.id, verb)


def _jobs_typed(entry: runs.RunEntry, number: int | None, plain: bool, line_reader) -> int:
    text = (line_reader or input)("points at once now (M! stops the points over it now): ").strip()
    force = text.endswith("!")
    if not text.removesuffix("!").isdigit():
        print(f"cancelled: '{text}' is no number of points")
        return 0
    return set_jobs(number or entry.id, int(text.removesuffix("!")), force)


#: What `heimdall runs -i` does to a run, by its state (`prompt_state`): each key, its verb, the word typed to confirm it
#: (None: none asked) and its handler, called as handler(entry, number, plain, line_reader). The keys offered, their
#: words and what each does are this table's alone.
VERBS = {
    "running": (("w", "watch", None, lambda e, n, plain, _: watch_job(_found(e, n, "watched")[1], plain, not plain and session_queue.live(None))),
                ("s", "stop", "stop", lambda e, n, plain, _: stop_job(*_found(e, n, "stopped"), False, True)),
                ("j", "set jobs", None, _jobs_typed),
                ("p", "pause", "pause", lambda e, n, plain, _: pause_run(n or e.id))),
    "drawing": (("w", "watch", None, lambda e, n, plain, _: watch_job(_found(e, n, "watched")[1], plain, not plain and session_queue.live(None))),
                ("s", "stop", "stop", lambda e, n, plain, _: stop_job(*_found(e, n, "stopped"), False, True))),
    "queued": (("c", "cancel", "cancel", lambda e, n, plain, _: session_jobs.cancel_run(n or e.id)),
               ("d", "dispatch", "dispatch", lambda e, n, plain, _: session_jobs.dispatch_run(e.id)),
               ("p", "prioritise", "prioritise", lambda e, n, plain, _: session_jobs.prioritise_run(e.id))),
    "paused": (("r", "resume", "resume", lambda e, n, plain, _: resume_run(n or e.id)),
               ("f", "forget", "forget", lambda e, n, plain, _: session_jobs.forget_run(n or e.id))),
    "ended": (("a", "run again", "again", lambda e, n, plain, _: again_run(e.id)),),
    "none": (),
}


#: The key that leaves the prompt, offered with every state's.
LEAVE = ("q", "leave")


def prompt_state(entry: runs.RunEntry, state: runs.RunState, number: int | None) -> str:
    """The row of VERBS a run is in: a running live one (a drawing has no points to set), a queued or held one, a pause
    in the current list, a failed, stopped or lost one (run again), and the rest (nothing but leave)."""
    if entry.cluster:
        return "none"
    if number and state.word == "live":
        return "drawing" if entry.drawing else "running"
    if state.word in ("queued", "held"):
        return "queued"
    if number and runs.paused(entry):
        return "paused"
    if not house_status._going(entry, state) and (entry.finished is not None or state.word == "lost") \
            and state.word in ("failed", "stopped", "lost"):
        return "ended"
    return "none"


def offered(entry: runs.RunEntry, state: runs.RunState, number: int | None) -> list[str]:
    """The keys that fit a run, VERBS' row for it (prompt_state), then q."""
    return [key for key, *_ in VERBS[prompt_state(entry, state, number)]] + [LEAVE[0]]


def read_key() -> str:
    """One key from the terminal, unechoed (watch.Keys); "" for the end of input."""
    from .watch import Keys
    with Keys(sys.stdin):
        return os.read(sys.stdin.fileno(), 1).decode("utf-8", "replace")


def act_on(ref: str, titles: dict, plain: bool = False, key_reader=None, line_reader=None) -> int:
    """`heimdall runs -i N|ID`: the run's block; on a terminal (or with readers given) the keys that fit it (VERBS), one
    read; one that changes something asks for its word typed, and anything else cancels. A Slurm submission's block is
    followed by its state (cluster.status); a Run, `<A>/<E>/<R>`, names its latest submission (round 47 P0)."""
    from .cluster import status
    named = submission_named(ref)
    if named and named[1] is None:                          # a submission this machine's registry does not hold
        code = status(named[0])
        progress_lines(named[0])
        return code
    entry, state, number = session_jobs.run_ref(f"id:{named[1].id}" if named else ref)
    tty = sys.stdin.isatty() and sys.stdout.isatty()
    color = house_status.wants_colour(sys.stdout, plain)
    width = shutil.get_terminal_size((80, 24)).columns if sys.stdout.isatty() else None
    for line in house_status.runs_listing(runs.entries(), house_status.live_runs(), titles, color=color, width=width, only=entry):
        print(line)
    if entry.cluster and entry.submission and Path(entry.submission, "jobs.toml").is_file():
        print()
        status(Path(entry.submission))
        progress_lines(Path(entry.submission))
    session_jobs.refuse_newer(entry)
    row = {key: (verb, word, handler) for key, verb, word, handler in VERBS[prompt_state(entry, state, number)]}
    if key_reader is None and not tty:
        return 0
    if not row:
        print(f"nothing to do with a run that is {state}")
        return 0
    print("  " + " · ".join(f"{k} {verb}" for k, (verb, *_) in row.items()) + f" · {LEAVE[0]} {LEAVE[1]}")
    key = (key_reader or read_key)().lower()
    if key not in row:
        print("left it" if key in (LEAVE[0], "", "\x03", "\x1b", "\n")
              else f"'{key}' is not one of: {' '.join([*row, LEAVE[0]])}")
        return 0
    verb, word, handler = row[key]
    if word is not None:
        typed = (line_reader or input)(f"type {word} to {verb} it (anything else cancels): ").strip()
        if typed != word:
            print(f"cancelled: {verb} not done")
            return 0
    return handler(entry, number, plain, line_reader)


def queue_slots(count: int) -> int:
    """`heimdall runs --queue-slots K` (V486): how many of the grand queue's jobs run at once. Raising it starts the next
    waiters within a poll; lowering it stops none."""
    if count < 1 or count > stopping.Stopper.CEILING:
        raise HeimdallError(f"--queue-slots {count}: a number from 1 to {stopping.Stopper.CEILING}", hint="heimdall runs --queue-slots 2")
    try:
        was = jobqueue.set_grand_slots(count)
    except OSError as error:
        raise HeimdallError(str(error), hint="is Himinbjorg writable?") from None
    running, waiting = jobqueue.grand(runs.entries())
    print(f"the grand queue: {was} → {count} slot(s); {len(running)} running, {len(waiting)} waiting"
          + (" (none is stopped: the next starts when fewer than it run)" if count < len(running) else ""))
    return 0


def _queue_named(ref: str) -> tuple[str, list[runs.RunEntry]]:
    """A queue `--merge` names: (its id, its live runs in order): `grand`, or the queue of the job named."""
    if ref == runs.GRAND:
        running, waiting = jobqueue.grand(runs.entries())
        return runs.GRAND, [*running, *waiting]
    entry, _, _ = session_jobs.run_ref(ref)
    queue = entry.queue_id or entry.id
    return queue, [e for e in runs.queue_of(runs.entries(), queue) if e.finished is None or runs.paused(e)]


def merge_queues(source: str, target: str) -> int:
    """`heimdall runs --merge Q1 Q2` (V486): queue Q1's waiting runs, in their order, after queue Q2's last (its running
    head stays). Into a run's queue: the first behind Q2's last live run and each next behind the one before it, by
    `behind` asks; into the grand queue: each a `join` ask, at places after its last waiter. Under the queue lock;
    refused for one queue twice, for nothing waiting, and while an ask of either queue is not yet applied."""
    with runs.queue_lock():
        q1, ones = _queue_named(source)
        q2, twos = _queue_named(target)
        if q1 == q2:
            raise HeimdallError(f"{source} and {target} are one queue ({q1})", hint="heimdall runs lists the queues")
        waiting = [e for e in ones if e.queued and runs.state_of(e).word in ("queued", "held")]
        if not waiting:
            raise HeimdallError(f"queue {q1} has no waiting run to move", hint="heimdall runs lists the queues")
        jobqueue.refuse_pending([e.id for e in ones + twos])
        if q2 == runs.GRAND:
            place = jobqueue.last_place(runs.entries())
            for n, e in enumerate(waiting):
                jobqueue.ask(e.id, "join", locked=True, place=round(place + n * 0.001, 3))
        else:
            if not twos:
                raise HeimdallError(f"queue {q2} has no live run to go behind", hint="heimdall runs lists the queues")
            before = twos[-1].id
            for e in waiting:
                if e.queued_to != before or q1 == runs.GRAND:
                    jobqueue.ask(e.id, "behind", locked=True, to=before)
                before = e.id
    print(f"merged: {len(waiting)} waiting run(s) of queue {q1} go after queue {q2}'s last, in order "
          f"(within {runs.QUEUE_POLL:g} s): {', '.join(e.id for e in waiting)}")
    return 0


#: The states whose run `heimdall runs --again` relaunches: a clean that removes one ends that command.
AGAIN_STATES = ("failed", "stopped", "lost", "not run", "cancelled", "exit")


def clean_runs(older: float | None, every: bool, state: str | None, keep_logs: bool, plan: bool, yes: bool,
               line_reader=None) -> int:
    """`heimdall runs --clean` (V485): ended chains of attempts out of the registry, whole: each attempt's entry, log
    (unless --keep-logs) and asks; never records/. Older than a day, or --older DAYS, or --all; --state filters by
    the latest attempt. It lists them (and the chains kept, with why), then asks for the word `clean` unless --yes;
    --plan lists only."""
    states = house_status.check_states(state) if state else None
    remove, kept = house_clean.clean_selection(older_days=None if every else (1.0 if older is None else older), states=states)
    age = "of any age" if every else f"ended more than {older if older is not None else 1:g} day(s) ago"
    if not remove and not kept:
        print(f"nothing to clean: no ended run {age}" + (f" in {state}" if state else ""))
        return 0
    for chain in remove:
        _, latest, word = chain.latest
        ends = f" · ends heimdall runs --again {chain.id}" if word.word in AGAIN_STATES else ""
        tries = f" · {len(chain.attempts)} attempts" if len(chain.attempts) > 1 else ""
        print(f"{chain.id} · {word} · ended {time.strftime('%m-%d %H:%M', time.localtime(chain.last))}{tries}{ends}")
    for chain in kept:
        print(f"kept {chain.id} · {chain.kept}")
    if plan or not remove:
        return 0
    if not os.access(runs.folder(), os.W_OK):
        raise HeimdallError(f"the registry {runs.folder()} is read-only here (an image?): nothing removed")
    count = sum(len(c.attempts) for c in remove)
    if not yes:
        if line_reader is None and not sys.stdin.isatty():
            raise HeimdallError(f"{count} entries to remove: not removed", hint="--yes to remove, --plan to only list")
        if (line_reader or input)(f"type clean to remove {len(remove)} runs ({count} entries): ").strip() != "clean":
            print("cancelled: nothing removed")
            return 0
    for chain in remove:
        for path, _, _ in chain.attempts:
            runs.remove_entry(path, logs=not keep_logs)
    print(f"removed {len(remove)} runs ({count} entries)" + (", their logs kept" if keep_logs else ""))
    return 0


def set_jobs(ref: str | int, count: int, force: bool = False) -> int:
    """`heimdall runs --jobs JOB M`: the running job's points at once changed while it runs (the request written to
    `runs/<id>.control.json`, then SIGUSR2): raising starts more points, lowering starts none until fewer than M run and
    stops none; the identity is untouched. Refused for a cluster submission, a run that is not running here (a container's PID namespace, a
    pause, an ended run; the registry lists this user's runs alone, so another uid's is none) and a count below 1; a note when M of its costliest points want more cores than
    the machine has. `force` (V484): the running points over M with the least progress stop now, go back to the run's todo
    and run again from their start."""
    entry, state, number = session_jobs.run_ref(ref)
    shown = f"[{number}]" if number else entry.id
    session_jobs.refuse_unreachable(entry, shown)
    if count < 1 or count > stopping.Stopper.CEILING:
        raise HeimdallError(f"--jobs {count}: points at once is a number from 1 to {stopping.Stopper.CEILING}", hint=f"heimdall runs --jobs {ref} 4")
    if entry.drawing:
        raise HeimdallError(f"{shown} is a drawing: a drawing has no points", hint="its pages are drawn by matplotlib, in a pool of workers")
    if state.word != "live":
        raise HeimdallError(f"{shown} is {state}, not running: there is nothing to change",
                            hint=f"heimdall runs --resume {number} continues a pause" if number and runs.paused(entry) else
                            "heimdall runs lists what runs")
    if not entry.pid:
        raise HeimdallError(f"{shown} records no pid to tell", hint="heimdall runs lists what runs")
    if not runs.write_control(entry.id, count, force=force):
        raise HeimdallError(f"the request could not be written to {runs.control_file(entry.id)}", hint="is Himinbjorg writable?")
    launch.ring(entry.pid, "jobs", count=count, force=force)
    was = entry.parallelism
    print(f"{shown} {entry.id}: points at once " + (f"{was} → {count}" if was else f"→ {count}")
          + (": the running points over it with the least progress stop now and run again later from their start"
             if force else "") + " (it reads the request now; heimdall runs -i shows it, and a watch says it when it does)")
    each, usable = entry.point_cores or 1, paths.usable_cores()
    if count * each > usable:
        print(f"  note: {count} at once × ~{each} core(s) a point is more than the {usable} usable here: it will be "
              "oversubscribed", file=sys.stderr)
    return 0


def resume_snapshot(entry: runs.RunEntry, index: int | str) -> tuple[Path, str]:
    """The latest attempted Run's config snapshot for `heimdall runs --resume` and `--again`, never today's configs/."""
    named = f"[{index}] {entry.id}" if isinstance(index, int) else entry.id
    records = entry.records
    if not isinstance(records, list) or not records or not isinstance(records[-1], str):
        raise HeimdallError(f"{named} has no recorded config snapshot to resume",
                            hint="the paused job's record must contain config/snapshot.toml; run it again by hand")
    folder = Path(records[-1]).expanduser().resolve()
    try:
        snapshot = record_snapshot.read_snapshot(folder)
    except (OSError, ValueError, TypeError, AttributeError) as error:
        raise HeimdallError(f"{named}'s latest record has no readable config snapshot: {error}",
                            where=str(folder / "config" / record_snapshot.SNAPSHOT),
                            hint="resume needs the config snapshot written by the paused Run") from None
    snapshot_name = snapshot["config"]
    if not isinstance(snapshot_name, str) or not snapshot_name:
        raise HeimdallError(f"{named}'s snapshot has no valid config name",
                            where=str(folder / "config" / record_snapshot.SNAPSHOT))
    name = Path(snapshot_name)
    if name.is_absolute() or ".." in name.parts:
        raise HeimdallError(f"{named}'s snapshot has an invalid config name: {snapshot_name!r}",
                            where=str(folder / "config" / record_snapshot.SNAPSHOT))
    config_root = folder / "config"
    filename = name if name.suffix == ".toml" else Path(f"{name}.toml")
    config_file = (config_root / filename).resolve()
    if not config_file.is_relative_to(config_root.resolve()) or not config_file.is_file():
        raise HeimdallError(f"{named}'s latest record has no errand file for {snapshot_name!r}",
                            where=str(config_file), hint="resume needs the errand file in the record's config/ snapshot")
    return config_root, str(config_file.relative_to(config_root.resolve()).with_suffix(""))


def compact_line(event: dict) -> str:
    """A point's line in a compacted run log: its name, its verdict, how long it took, each tool's exit code."""
    from .watch_reducer import duration
    took = (f" after {duration(event['t'] - event['started'])}"
            if isinstance(event.get("t"), (int, float)) and isinstance(event.get("started"), (int, float)) else "")
    tools_ = " · ".join(f"{t.get('tool')} {t.get('code')}" for t in event.get("tools") or [])
    verdict = "complete, skipped" if event.get("state") == "skipped" else event.get("state", "?")
    return f"   {event.get('point', '')}: {verdict}{took}" + (f" ({tools_})" if tools_ else "")


def watch_named(job: str | None, file: str | None = None, plain: bool = False, keyed: bool = False) -> int:
    """`heimdall runs -w [JOB]` (once `heimdall watch`; V72): a running job followed from another terminal, the latest
    one without a JOB, refused for a paused one; with `file`, a job's events.jsonl (an older Run's run.jsonl) or a --journal job's status.jsonl instead."""
    if file:
        if job:
            raise HeimdallError("--file follows a file, not a job: no JOB with it", hint=f"heimdall runs -w --file {file}")
        path = Path(file)
        if not path.exists():
            raise HeimdallError("no such status file", where=str(path), hint="a run writes one with heimdall run … --journal")
        return follow_file(path, plain=plain)
    if job:
        if (point := launch_view.point_named(job)) is not None:     # one point: its live.json, its logs (design 29 P3.2)
            return launch_view.follow_point(*point)
        named = submission_named(job)                   # a Slurm submission: its workers' files (round 47 P3)
        entry = named[1] if named else session_jobs.run_ref(job)[0]
        if named or entry.cluster:
            from . import cluster_watch
            folder = named[0] if named else session_jobs.submission_of(job)
            if launch_view.is_launch(folder):           # a launch: its state files alone (design 29 P3.2)
                return launch_view.follow(folder, entry.id if entry else None, plain=plain)
            return cluster_watch.follow_submission(folder, entry.id if entry else None, plain=plain)
        return watch_job(job_at(job, "watched")[1], plain, keyed)
    found = house_status.live_runs()
    if not found:
        last = next((e for e in runs.entries() if e.kind == "run" and e.finished is not None), None)
        ended = (f"; the last ({last.id}) ended {runs.state(last)}" + (f", its log {last.log}" if last.log else "")
                 if last else "")
        raise HeimdallError("no running job to watch",
                            hint=f"heimdall runs lists them{ended}; a finished run's events: heimdall run … --journal, then "
                                 "heimdall runs -w --file records/<A>/<E>/<R>/status.jsonl")
    return watch_job(found[0], plain, keyed)


def watch_job(found: tuple, plain: bool, keyed: bool) -> int:
    """A found job (house_status.live_runs' (name, hello)) followed: its events, or (`keyed`, a live terminal) its view with
    its keys (d or Ctrl-C detaches, p pauses, s or q stops)."""
    name, hello = found
    where = hello.get("address") or name
    if not keyed:
        return follow_events(connect(where), plain=plain)
    from .events import open_stream
    from .watch import Keys, follow
    hint = "d or Ctrl-C: detach · p: pause the run · s: stop the run"
    stopping, pausing = [], []

    def on_key(key: str, shown) -> str | None:              # d leaves; s (or q) stops the run, once (V183); p pauses it
        if key in "dD":
            return "detached"
        if key not in "sSqQpP":
            return None
        pause = key in "pP"
        if session_jobs.other_namespace(hello.get("pidns")):
            shown.say(f"not {'paused' if pause else 'stopped'}: pid {hello['pid']} {session_jobs.OTHER_NAMESPACE}; "
                      f"{'pause' if pause else 'stop'} it from where it runs")
        elif pause and hello.get("kind") in runs.DRAWINGS:
            shown.say(session_queue.NOTHING_TO_RESUME.format(hello.get("id") or f"pid:{hello['pid']}"))
        elif pause:                                         # once a pause, twice a force pause
            if stopping:
                shown.say("already stopping: a stop is not made a pause")
            else:
                session_queue.pause_key(hello["pid"], shown, pausing, "s: stop the run · d or Ctrl-C: detach")
        elif stopping:                                      # a second s is no hard stop: that is asked for by name
            shown.say(f"already stopping; heimdall runs -s pid:{hello['pid']} asks again: a hard stop, its tools killed at once")
        else:
            stopping.append(True)
            launch.ring(hello["pid"], "stop")
            shown.keys("stopping: each point ends cleanly · d or Ctrl-C: detach")
        return None

    with Keys(sys.stdin) as keys_in:
        outcome = follow(open_stream(where), plain=plain, keys=keys_in.fd, on_key=on_key,
                         on_interrupt=lambda shown: "detached", hint=hint)
    if outcome == "dropped":
        print(f"this terminal fell behind the run: heimdall runs -w pid:{hello.get('pid')} follows it again", file=sys.stderr)
    return 0


def cmd_stop(args) -> int:
    return stop_named(args.job, args.hold, not args.no_wait, getattr(args, "force", False))


def cmd_watch(args) -> int:
    return watch_named(args.job, args.file, args.plain, session_queue.live(args))
