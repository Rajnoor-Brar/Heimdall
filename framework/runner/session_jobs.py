"""A registry entry acted on (rank 5): a job's or a Run's reference read (`run_ref`), refused when newer or unreachable, and
`cancel`, `forget`, `dispatch` and `prioritise`."""

from __future__ import annotations

import re
import time
from pathlib import Path

from . import cluster_watch, jobqueue, runs
from . import house_status
from .errors import HeimdallError
from .session_plan import job_form


#: The forms of a job's name, said once (doc:run-queue): every option naming a job takes them (job_ref), as JOB.
JOB_FORMS = "N, pid:N or id:<tail>"


RUN_FORMS = f"a job is {JOB_FORMS}"


def refuse_newer(entry: runs.RunEntry | None) -> None:
    """An entry a newer Heimdall wrote is listed and never acted on: its fields may mean something this one does not know."""
    if entry is not None and entry.newer:
        raise HeimdallError("this entry is from a newer Heimdall", hint="act on it from the checkout that started it")


#: Why a worker in a container's PID namespace is not signalled from here, said once.
OTHER_NAMESPACE = "is another PID namespace's (a container's): a signal from here could reach another process"


def other_namespace(pidns: str | None) -> bool:
    """Whether a worker's PID namespace (its entry's or its greeting's `pidns`) is not this process's."""
    from .events import namespace
    return bool(pidns) and bool(namespace("pid")) and pidns != namespace("pid")


def refuse_unreachable(entry: runs.RunEntry | None, shown: str, hello: dict | None = None, *, act: bool = True,
                       signal_it: bool = True) -> None:
    """A job this process cannot reach, refused, each in one text: a cluster submission (its jobs are on Slurm's nodes);
    with `act` (the job is changed), an entry of a newer Heimdall; with `signal_it` (its worker is signalled), a worker
    in a PID namespace not this process's, read from its entry or else its watch socket's greeting `hello`."""
    if act:
        refuse_newer(entry)
    if entry is not None and entry.cluster:
        raise HeimdallError(f"{shown} is a cluster submission: its jobs are on Slurm's nodes",
                            hint=f"its state: heimdall runs id:{entry.id}; heimdall runs -s id:{entry.id} cancels its jobs")
    pidns = (entry.pidns if entry is not None else None) or (hello or {}).get("pidns")
    if signal_it and other_namespace(pidns):
        pid = entry.pid if entry is not None and entry.pid else (hello or {}).get("pid")
        raise HeimdallError(f"{shown} (pid {pid}) {OTHER_NAMESPACE}", hint="act on it from where it runs")


def live_at(index: int, live: list | None = None) -> tuple[runs.RunEntry, runs.RunState]:
    """The job [index] of the current list, `heimdall runs` (house_status.live_entries: the same list, made again now, over
    `live`, the watch sockets' answer, asked here when not given), or refused, naming the list's runs."""
    listed = house_status.live_entries(runs.entries(), house_status.live_runs() if live is None else live)
    if not 1 <= index <= len(listed):
        there = "; ".join(house_status.live_line(n, e, s) for n, (e, s) in enumerate(listed, 1))
        raise HeimdallError(f"no run [{index}] in the current list: " + (f"it holds {len(listed)}" if listed else "it is empty"),
                            hint=f"the current list: {there}" if listed else "heimdall runs --5 lists the latest, of any state")
    return listed[index - 1]


def run_ref(ref: str | int, live: list | None = None) -> tuple[runs.RunEntry, runs.RunState, int | None]:
    """A job named by its form alone (job_form, doc:run-queue), never by its size or by what is live: digits are the
    live [N] of `heimdall runs`; `pid:N` or `p:N` the live run of that worker; `id:<t>`, or text holding a letter or a
    dash, the run whose id is <t> or ends in it (a chain's id: its latest attempt). Anything else is refused with the forms. `live`: the watch sockets'
    answer (house_status.live_runs), asked once here when not given. (entry, state, its live number or None)."""
    text = str(ref).strip()
    live = house_status.live_runs() if live is None else live
    if re.fullmatch(r"\d+", text):
        try:
            entry, state = live_at(int(text), live)
        except HeimdallError as e:
            tails = [x.id for x in runs.entries() if x.id.endswith(text)]
            named = f"id:{text} is the run {tails[0]}" if len(tails) == 1 else \
                f"id:{text} matches {len(tails)} runs; name more of it" if tails else None
            if named:                                       # beside the current list, never instead of it
                e.hint = f"{named}; {e.hint}" if e.hint else named
            raise
        return entry, state, int(text)
    pid = re.fullmatch(r"(?:pid|p):(\d+)", text)
    if pid:
        listed = house_status.live_entries(runs.entries(), live)
        found = [(n, e, s) for n, (e, s) in enumerate(listed, 1) if e.pid == int(pid[1])]
        if not found:
            raise HeimdallError(f"no run of pid {pid[1]} in the current list",
                                hint="heimdall runs shows the current list, each run with its pid")
        number, entry, state = found[0]
        if runs.paused(entry):
            raise HeimdallError(f"[{number}] {entry.id} is paused: a paused run has no worker",
                                hint=f"heimdall runs shows its [N]: {number}")
        return entry, state, number
    named = re.fullmatch(r"id:(.+)", text)
    if not job_form(text):
        raise HeimdallError(f"'{text}' names no job: {RUN_FORMS}",
                            hint="heimdall runs shows each live run's [N] and pid, and its id")
    tail = named[1] if named else text
    entries = runs.entries()
    found = [e for e in entries if e.id == tail] or [e for e in entries if e.id.endswith(tail)]
    if len(found) != 1:
        raise HeimdallError(f"no run '{tail}'" if not found else f"{len(found)} runs match '{tail}': "
                            + ", ".join(e.id for e in found[:5]),
                            hint="name more of it" if found else "its id as heimdall runs --week shows it, or its live [N]")
    entry = found[0]
    if runs.chain_id(entries, entry) == entry.id:            # a run's id names its latest attempt (doc:runs-listing)
        entry = runs.chain_of(entries, entry)[-1]
    by_pid = {hello.get("pid"): hello for _, hello in live}
    numbers = {id(e): n for n, (e, _) in enumerate(house_status.live_entries(entries, live), 1)}
    return entry, house_status.states_of([entry], by_pid)[0][1], numbers.get(id(entry))


def submission_of(ref: str) -> Path:
    """The submission folder a JOB or a Run names: refused for a job that is no Slurm submission, or one with no jobs yet."""
    named = cluster_watch.submission_named(ref)
    if named:
        return named[0]
    entry = run_ref(ref)[0]
    if not entry.cluster:
        raise HeimdallError(f"{entry.id} is no Slurm submission", hint="heimdall runs lists them: on Slurm")
    if not entry.submission or not Path(entry.submission).is_dir():
        raise HeimdallError(f"{entry.id} is a submission with no jobs yet")
    return Path(entry.submission)


def cancel_run(ref: str | int) -> int:
    """`heimdall runs --cancel N|ID`: a queued or held job out of its queue, unrun (its waiting worker ends it
    `cancelled`: wait_turn), the run after it then waiting for the one before it."""
    entry, state, number = run_ref(ref)
    refuse_newer(entry)
    index = number or entry.id
    if state.word not in ("queued", "held"):
        raise HeimdallError(f"[{index}] is {state}, not queued: only a queued or held job is cancelled",
                            hint=f"heimdall runs -s pid:{entry.pid} stops a running one" if state.word == "live"
                            else "heimdall runs shows the current list")
    jobqueue.ask(entry.id, "cancel")
    print(f"cancelling: [{index}] {entry.id} leaves its queue unrun"
          + (f"; the job behind it is now behind {entry.queued_to}" if entry.queued_to else ""))
    return 0


def forget_run(ref: str | int) -> int:
    """`heimdall runs --forget N|ID`: a paused job out of the current list, its entry kept. A queued or held one is
    cancelled, not forgotten (cancel_run)."""
    entry, state, number = run_ref(ref)
    refuse_newer(entry)
    index = number or entry.id
    if state.word in ("queued", "held"):
        raise HeimdallError(f"[{index}] is {state.word}: a queued job is cancelled, not forgotten",
                            hint=f"heimdall runs --cancel {entry.id}")
    if not runs.paused(entry):
        raise HeimdallError(f"[{index}] is {state}, not paused: only a paused job is forgotten",
                            hint="heimdall runs shows the current list")
    runs.update(entry.id, forgotten=round(time.time(), 3))
    print(f"forgotten: [{index}] {entry.id} (its entry kept: heimdall runs --week lists it)")
    return 0


def dispatch_run(ref: str | int) -> int:
    """`heimdall runs --dispatch ID|N`: a queued or held run started now (its waiting worker asked: wait_turn), heading
    a queue of its own with the runs after it."""
    entry, state, number = run_ref(ref)
    shown = f"[{number}] {entry.id}" if number else entry.id
    refuse_unreachable(entry, shown, signal_it=False)                 # an ask file, read by the worker: no signal
    if state.word not in ("queued", "held"):
        raise HeimdallError(f"{shown} is {state}, not queued: only a queued or held run is dispatched",
                            hint="heimdall runs lists the queues")
    jobqueue.ask(entry.id, "dispatch")
    print(f"dispatched: {shown} starts now (within {runs.QUEUE_POLL:g} s), heading a queue of its own; "
          f"heimdall runs -w pid:{entry.pid} follows it")
    return 0


def prioritise_run(ref: str | int) -> int:
    """`heimdall runs --prioritise ID|N`: a queued or held run moved next after its queue's head (jobqueue.prioritise:
    the waiting workers asked), and the queue's order once they apply it."""
    entry, state, number = run_ref(ref)
    refuse_newer(entry)
    shown = f"[{number}] {entry.id}" if number else entry.id
    if state.word not in ("queued", "held"):
        raise HeimdallError(f"{shown} is {state}, not queued: only a queued or held run is moved in its queue",
                            hint="heimdall runs lists the queues")
    if entry.queue_id == runs.GRAND and entry.queued_to is None:      # a grand member: first of its waiters (V486)
        jobqueue.ask(entry.id, "first")
        print(f"prioritised: {shown} is the grand queue's first waiter (within {runs.QUEUE_POLL:g} s): it takes the next free slot")
        return 0
    order = jobqueue.prioritise(entry)
    print(f"prioritised: {shown} is first, behind the head (within {runs.QUEUE_POLL:g} s); the queue: {' → '.join(order)}")
    return 0
