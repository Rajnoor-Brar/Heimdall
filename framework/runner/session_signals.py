"""A run's signals (rank 5): SIGINT and SIGTERM caught, a pause, and the control channel a worker reads (`control_thread`)."""

from __future__ import annotations

import os
import signal
import threading

from . import runs, stopping


def catch_signals(stopper: stopping.Stopper) -> dict:
    """Ctrl-C (SIGINT), SIGTERM and SIGHUP ask the run to stop (V181): the first cleanly (each point ends, its
    partial outputs kept, a rerun resumes); the second hard (the tools killed at once, the stop still
    recorded); the third is the default behaviour, at once. SIGHUP, the terminal gone, also points the
    output at /dev/null; a SIGHUP ignored when the run began (nohup) stays ignored. After a pause the
    first is a stop, as ever, recorded so: after a force pause (already hard) it does not kill the run, the next
    does. Returns the handlers it replaced."""
    def on_signal(signum, frame):
        if signum == signal.SIGHUP:
            _quiet()
        if not stopper.bell("stop"):                     # the bell of a stop asked and heeded already
            return
        if stopper.hard and not stopper.paused:
            signal.signal(signum, signal.SIG_DFL)
            os.kill(os.getpid(), signum)
            return
        stopper.hard = stopper.requested
        stopper.requested = True
        stopper.paused = False

    previous = {}
    for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        if signum == signal.SIGHUP and signal.getsignal(signum) is signal.SIG_IGN:
            continue
        previous[signum] = signal.signal(signum, on_signal)
    return previous


def catch_pause(stopper: stopping.Stopper):
    """SIGUSR1, a `p` in a watch or in the run's own view: the first a pause (`pausing`: no point, stage
    or run is begun any more, the running points run to their end, then the run quits without its later stages,
    exit 6, recorded paused); the second a force pause (`requested` and `hard`, as a hard stop: the running
    points' tools killed at once, recorded stopped, their partial outputs kept; the run still paused). A stop
    stays a stop. Returns the handler it replaced."""
    def on_pause(signum, frame):
        if not stopper.bell("pause"):
            return
        if stopper.requested and not stopper.paused:
            return
        if stopper.pausing:
            stopper.requested = stopper.hard = True
        stopper.pausing = stopper.paused = True

    return signal.signal(signal.SIGUSR1, on_pause)


def catch_control(stopper: stopping.Stopper) -> None:
    """SIGUSR2, a `heimdall runs --jobs JOB M`: the control file is to be read. The handler only says so
    (`stopper.control`); `control_thread` does the rest, never inside a handler (the bus has locks)."""
    signal.signal(signal.SIGUSR2, lambda signum, frame: stopper.control.set())


def apply_control(stopper: stopping.Stopper, run_id: str, bus, recorder) -> None:
    """The request `runs/<id>.control.json` holds, applied: the cap changes (stopping.Stopper.set_parallelism; with
    `force`, the points over it are stopped and requeued, V484), the entry
    says it, `run.jsonl` and the views hear a `parallelism` event. A missing or bad file is ignored with a note in the
    log, and a cap above the ceiling is refused."""
    try:
        request = runs.read_control(run_id)
    except ValueError as error:
        bus.say(f"   note: a --jobs request was ignored: {error}")
        return
    count = request["parallelism"]
    if count > stopping.Stopper.CEILING:
        bus.say(f"   note: a --jobs request was ignored: {count} is more than the {stopping.Stopper.CEILING} at once it can take")
        return
    before = recorder.parallelism if recorder is not None else stopper.parallelism
    stopper.set_parallelism(count)
    if request.get("force") is True:                # run_points sheds the points over it at its next turn (V484)
        stopper.force = True
    if recorder is not None:
        recorder.set_parallelism(count)
    bus.emit("", "", {"k": "parallelism", "from": before, "to": count, **({"by": request["by"]} if request.get("by") else {}),
                      **({"forced": True} if request.get("force") is True else {})})


def control_thread(stopper: stopping.Stopper, run_id: str, bus, recorder) -> threading.Thread:
    """A daemon thread that applies a control request each time SIGUSR2 sets `stopper.control` (one that came before it
    started is waiting)."""
    def loop() -> None:
        while True:
            stopper.control.wait()
            stopper.control.clear()
            try:
                apply_control(stopper, run_id, bus, recorder)
            except Exception as error:                      # never the run's end
                bus.say(f"   note: a --jobs request failed: {error}")

    thread = threading.Thread(target=loop, name="heimdall-control", daemon=True)
    thread.start()
    return thread


def _quiet() -> None:
    """The terminal is gone (SIGHUP): what the run still prints goes nowhere, not to an error."""
    try:
        null = os.open(os.devnull, os.O_WRONLY)
        os.dup2(null, 1)
        os.dup2(null, 2)
        os.close(null)
    except OSError:
        pass
