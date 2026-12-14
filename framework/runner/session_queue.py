"""A run in the queue or apart (rank 5): whether a run is watched live (`live`), queued behind another (`queue_run`,
`queue_sweep`), run as a worker of its own (`background`) and followed (`follow_worker`), with what it says when it
ends."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import time
import tomllib
from dataclasses import replace
from pathlib import Path

from . import config_imports, jobqueue, launch, paths, record_snapshot, runs, serials
from . import configure as configuremod
from .errors import HeimdallError
from .paths import records_root
from .request import RunRequest
from .session_jobs import run_ref
from .session_plan import writes_snapshot


def from_configured(request: RunRequest) -> RunRequest:
    """A worker's execution from its Run's config/ (doc:run-flow), never from today's configs/: the Run its command's
    entry names (`records`), read as `heimdall run <A>/<E>/<R>` reads one (configs/ at its config/, its config, its
    -D overrides), into that Run (`request.into`: build_plans keeps its serial and compares each point with its
    point.toml). The request unchanged, and today's configs, for an entry that names no Run with a snapshot (a command
    from before)."""
    got = runs.entry(request.configured)
    named = [r for r in (got.records or []) if isinstance(r, str)] if got else []
    folder = Path(named[-1]) if named else None
    if folder is None or not (folder / "config" / record_snapshot.SNAPSHOT).is_file():
        return request
    if request.serial_seen and serials.seen(serials.held(folder)) != request.serial_seen:
        raise HeimdallError(f"serial: {folder.name} changed since it was configured: heimdall run {got.config} asks again",
                            hint="another command changed the Run between its question and this run's start")
    snap = record_snapshot.read_snapshot(folder)
    os.environ[paths.CONFIGS_VAR] = str(folder / "config")
    request = replace(request, configured_config=got.config, config=snap["config"],
                      overrides=tuple(snap.get("sets", [])), into=folder,
                      configuration=request.configuration if request.sweep_member else snap["configuration"])
    if os.environ.get("HEIMDALL_PHASE"):                    # a phase's child: its manager said it
        return request
    print(f"executing what was configured: {folder.relative_to(records_root()) if folder.is_relative_to(records_root()) else folder}"
          f" ({folder / 'config'})", flush=True)
    return request


def live(args, stdin=None, stdout=None, environ=None) -> bool:
    """Whether this `heimdall run` is a live one (V183): a terminal in and out, in its foreground (not `… &`),
    not --plain, not a worker, not in a Slurm job, and HEIMDALL_DETACH not "never". Then the run is a worker of its
    own, followed here, and `d` leaves it running."""
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    environ = os.environ if environ is None else environ
    if getattr(args, "plain", False) or getattr(args, "worker", None) or environ.get("HEIMDALL_DETACH") == "never":
        return False
    if environ.get("SLURM_JOB_ID") or environ.get(runs.CLUSTER_VAR):
        return False
    try:
        import termios  # noqa: F401
        return stdin.isatty() and stdout.isatty() and os.tcgetpgrp(stdin.fileno()) == os.getpgrp()
    except (ImportError, OSError, ValueError, AttributeError):
        return False


def worker_signals() -> None:
    """A worker until its run's own handler is in (V183): SIGINT, SIGTERM and SIGHUP are a KeyboardInterrupt
    (exit 6), whatever it inherited."""
    def interrupt(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGINT, signal.default_int_handler)
    signal.signal(signal.SIGTERM, interrupt)
    signal.signal(signal.SIGHUP, interrupt)


#: Options of `heimdall run` that take no value: _with_option removes them alone.
SWITCHES = ("--detach", "--overwrite", "--new-serial", "--priority", "--queue")


def _with_option(argv: list[str], flag: str, value: str | None) -> list[str]:
    """`argv` with `flag`'s value replaced by `value` (`--flag X` or `--flag=X`), or the flag removed when None (a switch,
    SWITCHES, alone), or added when it is not there."""
    out, skip, found = [], False, False
    for arg in argv:
        if skip:
            skip = False
            continue
        if arg == flag or arg.startswith(flag + "="):
            skip, found = arg == flag and flag not in SWITCHES, True
            if value is not None:
                out += [flag, value]
            continue
        out.append(arg)
    return out if found or value is None else [*out, flag, value]


def queue_run(request, errand, configured: list) -> int:
    """`heimdall run CONFIG [cfg] --queued-to ID|N`: the run configured now (a config error refuses it), accepted (its
    config/, its entry queued), then started detached as a worker that waits for that run to end (wait_turn). Refused
    after a run that ended (it would start at once: run it so) and after a cluster submission."""
    try:
        target, state, number = run_ref(request.queued_to)
    except HeimdallError as e:
        if "queued_to" not in request.from_file:
            raise
        raise HeimdallError(f"[heimdall.run] queued_to = {request.queued_to} names no live run: {e.message}",
                            hint="-D heimdall.run.queued_to=false runs it now") from None
    shown = f"[{number}] {target.id}" if number else target.id
    if target.cluster:
        raise HeimdallError(f"{shown} is a cluster submission: a job here is not queued behind Slurm's jobs")
    if target.finished is not None and not runs.paused(target) or state.word == "lost":
        raise HeimdallError(f"{shown} has ended ({state}): a job behind it would start at once",
                            hint="run it now: leave --queued-to out")
    if len(configured) > 1:                                 # a sweep: its chain, its head queued to that run
        return queue_sweep(request, errand, configured, target.id, attach=False)
    keys = [each.key for each in configured]
    run_id = runs.given_id()                                # heimdall runs --resume-queue's new run
    log = runs.log_file(run_id)
    configured[0].id = run_id
    first = request.priority
    with runs.queue_lock():                                 # its place: read and written under one lock
        if first:
            last, behind = jobqueue.first_of(target.id)
            if last is None:
                raise HeimdallError(f"{shown}'s queue has no live head: it would start at once", hint="run it now: leave --queued-to out")
        else:
            last, behind = jobqueue.last_of(target.id), []
        jobqueue.refuse_pending(behind)                     # before the commit: a refusal leaves nothing configured
        argv = _with_option(_with_option(_with_option(list(request.argv), "--queued-to", last), "--detach", None),
                            "--priority", None)
        configuremod.commit(configured, [{**configuremod.entry_fields(request, errand, keys, detached=True, log=str(log),
                                                                         configured=configured),
                                          "argv": argv, **jobqueue.queued_fields(last)}], write=writes_snapshot(request))
        for waiter in behind:                               # after the new entry: the run that was next waits for this one
            jobqueue.ask(waiter, "behind", locked=True, to=run_id)
    if first:
        shown = f"{last}, first in {shown}'s queue" + (f" (before {', '.join(behind)})" if behind else "")
    elif last != target.id:
        shown = f"{last}, last in {shown}'s queue"
    proc = runs.spawn(_answered(_with_option(argv, "--configured", run_id), configured[0]), run_id, log)
    failed = begun(proc, run_id, log, lambda e: e is not None and e.pid == proc.pid and e.queued, queued=True)
    if failed is not None:
        return failed
    print(f"{configuremod.configured_line(configured[0])} queued behind {shown}")
    print(f"queued: {config_imports.shown_name(errand)} · {', '.join(keys)} ({run_id}, pid {proc.pid}), behind {shown}\n"
          f"  heimdall runs lists the queue · heimdall runs --dispatch {run_id} starts it now\n  log {log}")
    return 0


def grand_run(request, errand, configured: list) -> int:
    """`heimdall run CONFIG [cfg] --queue` (V486): the run configured now, accepted (its config/, its entry waiting in the
    grand queue), then started detached as a worker that waits for one of the grand queue's slots (wait_slot). A sweep
    joins as one chain: its head a member of the grand queue, each next run behind the one before it."""
    if len(configured) > 1:
        return queue_sweep(request, errand, configured, runs.GRAND, attach=False)
    keys = [each.key for each in configured]
    run_id = runs.given_id()
    log = runs.log_file(run_id)
    configured[0].id = run_id
    argv = _with_option(_with_option(_with_option(list(request.argv), "--detach", None), "--queued-to", None),
                        "--priority", None)
    argv = argv if "--queue" in argv else [*argv, "--queue"]
    with runs.queue_lock():
        configuremod.commit(configured, [{**configuremod.entry_fields(request, errand, keys, detached=True, log=str(log),
                                                                         configured=configured),
                                          "argv": argv, "queue": runs.GRAND, "queued": True}], write=writes_snapshot(request))
    proc = runs.spawn(_answered(_with_option(argv, "--configured", run_id), configured[0]), run_id, log)
    failed = begun(proc, run_id, log, lambda e: e is not None and e.pid == proc.pid and e.queued, queued=True)
    if failed is not None:
        return failed
    running, waiting = jobqueue.grand(runs.entries())
    print(f"{configuremod.configured_line(configured[0])} in the grand queue")
    print(f"queued: {config_imports.shown_name(errand)} · {', '.join(keys)} ({run_id}, pid {proc.pid}), in the grand queue: "
          f"{len(running)} running of {jobqueue.grand_slots()} slot(s), {len(waiting)} waiting\n"
          f"  heimdall runs lists the queue · heimdall runs --dispatch {run_id} starts it now\n  log {log}")
    return 0


def _answered(argv: list[str], each) -> list[str]:
    """A worker's argv with configuration's answer to its Run's question (`--overwrite`, `--new-serial`) and the points
    that Run holds as configured (`--serial-seen`), so the worker asks nothing and refuses a Run changed since."""
    if not each.answer:
        return argv
    flag = "--overwrite" if each.answer == "o" else "--new-serial"
    argv = argv if flag in argv else [*argv, flag]
    return _with_option(argv, "--serial-seen", serials.seen(p.point.name for p in each.planned.every))


def never_began(run_id: str, proc, code: int | None) -> None:
    """An entry configuration began whose worker ended before taking it over: finished, never left to look lost."""
    got = runs.entry(run_id)
    if got is not None and got.finished is None and got.pid != proc.pid:
        runs.finish(run_id, code or 1, "its worker never began", queued=False)


def _cancel_own(run_id: str) -> None:
    """A run this command queued and that must not run, asked to cancel; an ask already pending (a user's, within the
    poll) is left to apply, and the worker is then ended by its caller as any that does not leave."""
    try:
        jobqueue.ask(run_id, "cancel")
    except HeimdallError as e:
        print(e.message, file=sys.stderr)


def begun(proc, run_id: str, log: Path, ready, *, queued: bool) -> int | None:
    """None once a spawned worker has taken its entry over (`ready(entry)`: its pid there); else, once it has ended by itself or
    runs.BEGIN_WAIT seconds have gone by, its log's tail said and an exit code. A worker still there is ended, never left
    to begin later as a run no one waits for: a queued one asked to cancel its run (it leaves unrun, its entry its own),
    then stopped (SIGTERM) if it has not ended within two of its looks."""
    until = time.monotonic() + runs.BEGIN_WAIT
    while time.monotonic() < until and proc.poll() is None and not ready(runs.entry(run_id)):
        time.sleep(0.05)
    if ready(runs.entry(run_id)):
        return None
    code = proc.poll()
    if code is None:
        if queued:
            _cancel_own(run_id)
            try:
                proc.wait(2 * runs.QUEUE_POLL + 1)
            except subprocess.TimeoutExpired:
                pass
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        print(f"{run_id} had not begun after {runs.BEGIN_WAIT:g} s: it was ended", file=sys.stderr)
    never_began(run_id, proc, proc.poll())
    from .watch import tail
    print("\n".join(tail(log)), file=sys.stderr)
    return code if code else 1


def queue_sweep(request, errand, configured: list, after: str | None, *, attach: bool) -> int:
    """A sweep of runs ([errand].sweep_runs) as a queue: every configuration configured first (a config error anywhere
    refuses it, nothing started), each accepted (its config/, its entry: the first live, or queued `after` a run, each
    next queued to the one before), then a worker for each (`--sweep-member KEY`), in turn (wait_turn): its own run,
    entry, [N] and log. `attach`: this terminal follows each in turn; `d` leaves them all going, and a run stopped holds
    the rest."""
    base = _with_option(_with_option(_with_option(_with_option(list(request.argv), "--detach", None), "--queued-to", None),
                                     "--priority", None), "--queue", None)
    with runs.queue_lock():                                 # its head's place in `after`'s queue: read and written under one lock
        behind: list[str] = []
        if after == runs.GRAND:             # its head a member of the grand queue (V486), the rest behind it
            pass
        elif after and request.priority:    # first: behind the head, the run that was next behind its last
            after, behind = jobqueue.first_of(after)
            if after is None:
                raise HeimdallError("the queue has no live head: the sweep would start at once", hint="run it now: leave --queued-to out")
        elif after:
            after = jobqueue.last_of(after)
        jobqueue.refuse_pending(behind)                     # before the commit: a refusal leaves nothing configured
        fields, argvs, logs, before, queue = [], [], [], after, None
        for each in configured:
            each.id = runs.new_id()
            log = runs.log_file(each.id)
            argv = _with_option(base, "--sweep-member", each.key)
            argv = [*argv, "--queue"] if before == runs.GRAND else _with_option(argv, "--queued-to", before) if before else argv
            given = {**configuremod.entry_fields(request, errand, [each.key], detached=True, log=str(log), configured=[each]),
                     "argv": argv}
            if before == runs.GRAND:
                queue = runs.GRAND
                given.update(queue=queue, queued=True)
            elif before:
                queue = queue or jobqueue.queued_fields(before)["queue"]
                given.update(queue=queue, queued_to=before, queued=True)
            else:
                queue = each.id                                # the head: the runs after it are in its queue
            fields.append(given)
            argvs.append(argv)
            logs.append(log)
            before = each.id
        configuremod.commit(configured, fields, write=writes_snapshot(request))
        for waiter in behind:
            jobqueue.ask(waiter, "behind", locked=True, to=before)
    chain: list[tuple[str, object, Path, str]] = []
    for n, each in enumerate(configured):
        queued = after is not None or n > 0
        proc = runs.spawn(_answered(_with_option(argvs[n], "--configured", each.id), each), each.id, logs[n])
        failed = begun(proc, each.id, logs[n], lambda e, pid=proc.pid, q=queued: e is not None and e.pid == pid
                        and (e.queued or not q), queued=queued)
        if failed is not None:                          # it never began: the ones queued so far are cancelled
            for queued_id, *_ in chain[1:] if after is None else chain:
                _cancel_own(queued_id)
            for rest in configured[n + 1:]:             # and those not started: never begun
                runs.finish(rest.id, 2, "not run: a run before it in the sweep never began", queued=False)
            if chain and after is None:
                print(f"the sweep's first run, {chain[0][3]} ({chain[0][0]}, pid {chain[0][1].pid}), runs on: "
                      f"heimdall runs -s pid:{chain[0][1].pid} stops it", file=sys.stderr)
            return failed
        chain.append((each.id, proc, logs[n], each.key))
    print(f"configured: {len(configured)} run(s): {', '.join(configuremod.shown(each.id) for each in configured)}")
    head = chain[0][0]
    print(f"a sweep of {len(chain)} runs, queued one after another (queue {head if after is None else runs.entry(head).queue_id}):")
    for n, (run_id, proc, log, key) in enumerate(chain, 1):
        print(f"  {n}. {key}: {run_id} (pid {proc.pid})" + ("" if n > 1 or after else " running") + f"   log {log}")
    print("  heimdall runs lists them · heimdall runs --dispatch ID starts one before its turn")
    if not attach:
        return 0
    code = 0
    for run_id, proc, log, key in chain:
        while proc.poll() is None and (got := runs.entry(run_id)) is not None and got.queued:
            if got.held:
                print(f"queue held: {key} ({run_id}) is held until a dispatch\n"
                      f"  heimdall runs --dispatch {run_id} starts it · heimdall runs --cancel {run_id} cancels it")
                return code or 6
            time.sleep(0.5)
        outcome, code = follow_worker(proc, run_id, log, f"{config_imports.run_name(errand, errand.configurations[key])} · {key}", request.plain)
        if outcome != "ended":
            print("  the jobs behind it start in turn: heimdall runs lists them")
            return 0
    return code


def background(request, errand, configured: list, *, attach: bool) -> int:
    """The run, configured and accepted here (its config/, its entry), as a worker of its own (V183): this command
    again with --worker <id> --configured <id>, in a session of its own, its output in the registry's <id>.log, which
    takes the entry over. `attach`: followed here as heimdall runs -w does (`d` leaves it running; `p` pauses it, twice
    discards its running points; `s` stops it, once cleanly, twice hard; Ctrl-C leaves it running, as `d` does); else
    (--detach) left once it has taken its
    entry over. Its id is $HEIMDALL_RUN_ID when that is a free one (`heimdall runs --resume` gives it), taken out of the
    environment its worker inherits."""
    run_id = runs.given_id()                                # heimdall runs --resume's new run
    log = runs.log_file(run_id)
    keys = [each.key for each in configured]
    configured[0].id = run_id
    configuremod.commit(configured, [configuremod.entry_fields(request, errand, keys, detached=True, log=str(log),
                                                               configured=configured)],
                        write=writes_snapshot(request))
    proc = runs.spawn(_answered(_with_option(list(request.argv), "--configured", run_id), configured[0]),
                      run_id, log)
    what = f"{config_imports.shown_name(errand)} · {', '.join(keys)}"
    if not attach:
        failed = begun(proc, run_id, log, lambda e: e is not None and e.pid == proc.pid, queued=False)
        if failed is not None:
            return failed
        print(configuremod.configured_line(configured[0]))
        print(f"running in the background: {what} (pid {proc.pid}, {run_id})")
        say_left(proc, log, what)
        return 0
    print(configuremod.configured_line(configured[0]), flush=True)
    outcome, code = follow_worker(proc, run_id, log, what, request.plain)
    if outcome == "ended":
        never_began(run_id, proc, code)
    return code


def say_left(proc, log: Path, what: str) -> None:
    print(f"left running: {what} (pid {proc.pid})\n  heimdall runs -w pid:{proc.pid}   follow it again\n"
          f"  heimdall runs -s pid:{proc.pid}    stop it\n  log {log}")


def _ended(proc, run_id: str) -> int:
    code = proc.wait()
    if code < 0:                                         # killed: the worker could not say so itself
        runs.finish(run_id, 128 - code, f"killed by signal {-code}")
        code = 128 - code
    return code


#: What a `p` (or `heimdall runs --resume`) says to a plot job: it has no points to finish and continue from.
NOTHING_TO_RESUME = "a drawing has nothing to resume: heimdall runs --again {} draws it again"


def follow_worker(proc, run_id: str, log: Path, what: str, plain: bool, drawing_only: bool = False) -> tuple[str, int]:
    """A worker followed here as heimdall runs -w does (`d` or Ctrl-C leaves it running; `p` pauses it, twice discards its
    running points; `s` stops it, once cleanly, twice hard, a third time killed): (how it was left: "detached",
    "dropped" or "ended", its code). `drawing_only`: a plot job's, which `p` does not pause (NOTHING_TO_RESUME)."""
    from .watch import follow, tail
    from .watch_reducer import socket_of

    asked, pausing = [], []
    rest = "d or Ctrl-C: leave it running · s: stop it"

    def on_key(key: str, shown) -> str | None:
        if key in "dD":
            return "detached"
        if key in "sS":
            stop(shown)
        elif key in "pP":
            if drawing_only:
                shown.say(NOTHING_TO_RESUME.format(run_id))
            elif asked:
                shown.say("already stopping: a stop is not made a pause")
            else:
                pause_key(proc.pid, shown, pausing, rest)
        return None

    def stop(shown) -> None:                                # s: once cleanly, twice hard, then killed
        asked.append(True)
        launch.ring(proc.pid, "stop")
        shown.keys({1: "stopping: each point ends cleanly (s again: a hard stop)",
                    2: "stopping hard: the tools are killed (s again: at once)"}.get(len(asked), "killing it"))

    from .watch import Keys
    with Keys(sys.stdin) as keys_in:
        outcome = follow(socket_of(proc.pid), plain=plain, keys=keys_in.fd, on_key=on_key,
                         on_interrupt=lambda shown: "detached", proc=proc,      # Ctrl-C leaves it, as d does
                         hint="d or Ctrl-C: leave it drawing · s: stop it" if drawing_only
                         else "d or Ctrl-C: leave it running · p: pause it · s: stop it")
    if outcome == "detached":
        say_left(proc, log, what)
        return "detached", 0
    if outcome == "dropped":
        print(f"this terminal fell behind the run: heimdall runs -w pid:{proc.pid} follows it again", file=sys.stderr)
        say_left(proc, log, what)
        return "dropped", 0
    if outcome == "gone":
        print("\n".join(tail(log)), file=sys.stderr)
    return "ended", _ended(proc, run_id)


def pause_key(pid: int, shown, pausing: list, rest: str) -> None:
    """`p` in a watch or in the run's own view: the run's process sent SIGUSR1. The first press a pause
    (its running points end first, none more is started), the second a force pause (they are stopped at once);
    a third sends nothing. Each says what it did, then the keys left (`rest`)."""
    if len(pausing) >= 2:
        shown.say("already pausing: its running points are being stopped")
        return
    running = len(shown.state.running())
    pausing.append(True)
    launch.ring(pid, "pause")
    if len(pausing) == 1:
        shown.keys(f"pausing: {running} running point{'' if running == 1 else 's'} end first, no more start; "
                   f"p again discards them · {rest}")
    else:
        shown.keys(f"pausing now: the running points are discarded (stopped, partial outputs kept; a rerun runs them "
                   f"again) · {rest}")


def notify(errand, code: int, paused: bool = False) -> bool:
    """[errand] notify = "desktop" (V76): a notify-send when the command ends, for runs of hours. Never
    fails the run: no notify-send, or no desktop, and it says nothing."""
    if errand.raw.get("errand", {}).get("notify", "none") != "desktop" or not shutil.which("notify-send"):
        return False
    verdict = "paused" if paused else {0: "done", 1: "a point failed", 2: "a config error", 6: "stopped"}.get(code, f"exit {code}")
    try:
        subprocess.Popen(["notify-send", "--app-name=heimdall", f"heimdall run {config_imports.shown_name(errand)}", f"{errand.path.name}: {verdict}"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        return False
    return True


def file_queues(name: str, configs: Path) -> bool:
    """Whether an errand file (`<A>/<E>` under `configs`, or a path) sets [heimdall] or [heimdall.run] queued_to
    itself; its imports are not read. False when it cannot be read: the relaunch then says nothing of it."""
    path = Path(name) if name.endswith(".toml") else configs / f"{name}.toml"
    try:
        table = tomllib.loads(path.read_text(encoding="utf-8")).get("heimdall", {})
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        return False
    tables = [table, table.get("run", {})] if isinstance(table, dict) else []
    return any(isinstance(t, dict) and "queued_to" in t for t in tables)
