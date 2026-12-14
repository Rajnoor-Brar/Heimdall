"""A run's phases as processes (design 29 P4.2; rank 5): the run manager, and what a phase's child needs.

A worker of one configuration (`heimdall run … --worker ID`, the queue's unit) is the run's **manager**: it plans and
refuses as before, begins the launch, then starts each phase of the run as a child of its own, in order, and waits on
it: pre (the next only when it succeeded), points, finish (whatever the points did). A child is the worker's own
command again with `--stages` its phase's and `HEIMDALL_PHASE` (`spec`), in a session of its own, writing the
worker's log; its job is `<phase>-<ID>` in the launch, its account, `state.json` and locks its own.

* **The relay:** a child writes every event of its bus to a pipe (`HEIMDALL_RELAY`, `Relay`); the manager hands each
  to its own bus as it was (`Bus.forward`), so the registry's recorder, the watch socket, the view and the journal
  hear the run as one: the first child's `run started` and the last's `run finished` alone.
* **The carry:** a child ends by writing `jobs/<id>/carry.json` (its verdict, the points done, failed and lost, the
  failures); the next begins from it (`seed`), and each knows the run's whole stages, so the verdict, a pause's
  "not run: …" and the exit code are what one process gives. The child that ends the chain (`ends`) says the
  verdict; the others say nothing at their end. A child that exits non-zero with no carry (an error, a crash) ends
  the chain with its code, as the error would end one process.
* **A resume** (`heimdall runs --resume` of a run whose manager died, `resumable`): a new manager joins the same
  launch and starts the phases not yet ended; a phase whose job still runs (the dead manager's child, in a session of
  its own) is waited for, and the next begins from its carry; one that died is run again.
* **Signals:** the manager passes SIGINT, SIGTERM, SIGHUP, SIGUSR1 and SIGUSR2 to the running child, whose handlers
  are a run's own (the stop ladder, the pause, `--jobs`); a stop or a pause between two phases is an ask in the
  launch, which the next child heeds as it starts (job_state), saying what it leaves.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
from pathlib import Path

from . import job_state, launch, launch_read

PHASE_VAR = "HEIMDALL_PHASE"
RELAY_VAR = "HEIMDALL_RELAY"
CARRY = "carry.json"
#: The signals a manager passes on to its running child.
PASSED = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGUSR1, signal.SIGUSR2)


def spec() -> dict | None:
    """This process's phase, when a run manager started it: {phase, job, names, last, carry}."""
    given = os.environ.get(PHASE_VAR)
    if not given:
        return None
    try:
        return json.loads(given)
    except ValueError:
        return None


def ends(phase: dict | None, code: int) -> bool:
    """Whether a child that exited `code` ends its run's chain: the last phase, a halt or a death, a failed pre."""
    return phase is None or bool(phase.get("last")) or code == 6 or code < 0 or code > 6 or \
        (phase.get("phase") == "pre" and code != 0)


class Relay:
    """A child's bus to its manager, a JSON line an event (behind an events.Writer); a manager gone is passed over."""

    def __init__(self, fd: int):
        self._out = os.fdopen(fd, "w", encoding="utf-8", buffering=1)
        self._broken = False

    def event(self, event: dict) -> None:
        if self._broken:
            return
        try:
            self._out.write(json.dumps(event, default=str) + "\n")
        except (OSError, ValueError):
            self._broken = True

    def close(self) -> None:
        try:
            self._out.close()
        except OSError:
            pass


def relay() -> Relay | None:
    given = os.environ.get(RELAY_VAR)
    return Relay(int(given)) if given and given.isdigit() else None


class Quiet:
    """A child's view: it prints nothing, as its manager's view prints what it relays."""

    def event(self, event: dict) -> None:
        pass

    def end(self) -> None:
        pass


def seed(ctx, phase: dict) -> None:
    """A child's run begun where the phase before it left: its verdict (when this phase runs no points), the points
    done, failed and lost, the failures, and the run's whole stages (`ctx.whole`)."""
    ctx.whole = frozenset(phase.get("names") or ctx.names)
    try:
        carried = json.loads(Path(phase["carry"]).read_text(encoding="utf-8")) if phase.get("carry") else {}
    except (OSError, ValueError):
        carried = {}
    ctx.carried = str(carried.get("verdict") or "")
    ctx.done, ctx.lost, ctx.failed = (int(carried.get(k) or 0) for k in ("done", "lost", "failed"))
    ctx.tally._run(ctx.run)["failed"].extend(tuple(row) for row in carried.get("failures") or [])


def write_carry(ctx, phase: dict) -> None:
    rows = ctx.tally._run(ctx.run)["failed"]
    path = Path(ctx.launch) / job_state.JOBS / phase["job"] / CARRY
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"verdict": ctx.verdict, "done": ctx.done, "lost": ctx.lost, "failed": ctx.failed,
                                    "failures": [list(row) for row in rows]}) + "\n", encoding="utf-8")
    except OSError:
        pass


def _begun(folder: Path) -> dict[str, launch_read.JobSeen]:
    """A launch's phases begun: each phase's latest job (`<phase>-<id>`), as the reader sees it."""
    out: dict[str, launch_read.JobSeen] = {}
    for job in launch_read.Reader(folder).read().jobs:
        phase = job.id.split("-", 1)[0]
        if phase in launch.PHASES and (phase not in out or job.record.get("started", "") >= out[phase].record.get("started", "")):
            out[phase] = job
    return out


def _through(folder: Path, job: launch_read.JobSeen) -> bool:
    """A phase's job that saw it through: ended with its carry written (an error or a crash writes none), not halted
    (a pause, a stop) and not a failed pre."""
    verdict = str(job.record.get("verdict") or "")
    return job.state == "ended" and (folder / job_state.JOBS / job.id / CARRY).is_file() and \
        not verdict.startswith(("paused", "stopped", "pre failed"))


def resumable(entry) -> Path | None:
    """The launch a run's manager began, when a phase of it has not ended: what `heimdall runs --resume` continues."""
    folder = launch.of_entry(entry)
    if folder is None or launch.read(folder).get("entry") != entry.id:
        return None
    begun = _begun(folder)
    phases = launch.read(folder).get("phases") or []
    return folder if any(phase not in begun or not _through(folder, begun[phase]) for phase in phases) else None


def _waited(folder: Path, job: str, stopper, say, poll: float = 2.0) -> str:
    """A phase's job still running, waited for until it is not (said once); its state then ("ended", "lost", …)."""
    import time
    said = False
    while True:
        seen = _begun(folder)
        found = next((j for j in seen.values() if j.id == job), None)
        if found is None or found.state != "running" or stopper.halted:
            return found.state if found is not None else "?"
        if not said:
            said = True
            say(f"resume: waiting for {job} (pid {found.record.get('pid')} on {found.record.get('host')}) to end")
        time.sleep(poll)


def _stages(argv: list[str], stages: list[str]) -> list[str]:
    """The worker's command with its `--stages` the phase's."""
    out, skip = [], False
    for arg in argv:
        if skip:
            skip = False
        elif arg == "--stages":
            skip = True
        elif not arg.startswith("--stages="):
            out.append(arg)
    return [*out, "--stages", ",".join(stages)]


def manage(request, entry: str, folder: Path, names, bus, stopper, recorder=None, *, resume: bool = False) -> int:
    """The run's phases, each a child, in order (the module's docstring); the last child's exit. `resume`: the phases
    the launch has not ended, a running one waited for."""
    from .stages import STAGES
    order = [s for s in STAGES if s in names]
    phases = [(p, [s for s in order if s in launch.PHASES[p]]) for p in launch.phases_of(names)]
    script = Path(__file__).resolve().parents[1] / "bin" / "run"
    running: dict = {}

    def passed(signum, frame) -> None:
        child = running.get("proc")
        if signum == signal.SIGUSR1:
            if not (stopper.requested and not stopper.paused):
                stopper.pausing = stopper.paused = True
        elif signum != signal.SIGUSR2:
            stopper.requested, stopper.paused = True, False
        if child is not None and child.poll() is None:
            try:
                os.kill(child.pid, signum)
            except ProcessLookupError:
                pass

    before = {signum: signal.signal(signum, passed) for signum in PASSED}
    code, first, held, carry = 0, True, None, None
    begun = _begun(folder) if resume else {}
    try:
        for n, (phase, stages) in enumerate(phases):
            if phase in begun:                           # a resume: this phase's job ended, or still runs
                old = begun[phase]
                if old.state == "running":
                    _waited(folder, old.id, stopper, bus.say)
                    old = _begun(folder).get(phase, old)
                if _through(folder, old):
                    carry = folder / job_state.JOBS / old.id / CARRY
                    continue
            asked = launch.read(folder).get("asks") or {}
            if stopper.halted:                           # a stop or a pause heard between two phases: the next heeds it
                kind = "pause" if stopper.paused else "stop"
                if not asked.get(kind):
                    launch.ask(folder, kind, by="run manager")
            job = f"{phase}-{entry}"
            told = {"phase": phase, "job": job, "names": order, "last": n == len(phases) - 1,
                    "carry": str(carry) if carry else None}
            read, write = os.pipe()
            env = {**os.environ, launch.VAR: str(folder), PHASE_VAR: json.dumps(told), RELAY_VAR: str(write)}
            child = subprocess.Popen([sys.executable, "-X", "utf8", "-u", str(script), *_stages(list(request.argv), stages)],
                                     env=env, pass_fds=(write,), stdin=subprocess.DEVNULL, start_new_session=True)
            running["proc"] = child
            os.close(write)
            launch.note(folder, phase=phase)
            with os.fdopen(read, encoding="utf-8", errors="replace") as pipe:
                for line in pipe:
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    if event.get("k") == "run" and event.get("state") == "started":
                        if not first:
                            continue
                        first = False
                    elif event.get("k") == "run" and event.get("state") == "finished":
                        held = event
                        continue
                    elif event.get("k") == "parallelism" and recorder is not None and isinstance(event.get("to"), int):
                        if event.get("from") is None:    # the child has no recorder: what it was, the manager's
                            event["from"] = recorder.parallelism
                        recorder.set_parallelism(event["to"])
                    bus.forward(event)
            exit_code = child.wait()
            running.pop("proc", None)
            code = 128 - exit_code if exit_code < 0 else exit_code
            carry = folder / job_state.JOBS / job / CARRY
            if ends(told, exit_code) or (exit_code and not carry.is_file()):    # an error or a crash: no carry, no next
                break
    finally:
        for signum, handler in before.items():
            signal.signal(signum, handler)
    if held is not None:
        if code == 6:
            stopper.paused = str(held.get("verdict") or "").startswith("paused")
        bus.forward(held)
    return code
