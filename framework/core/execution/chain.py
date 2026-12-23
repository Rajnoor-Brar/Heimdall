"""Sequential direct launches and the detached chain's manifest (rank 5, round 66 P1b).

All configurations are checked before a chain is made. Its pending Runs already have an attempt, so `runs -s`
can leave a stop ask before their overseers start. A failed Run does not prevent the next Run from starting, unless that
one `needs` it done (`unmet`): it is then ended `stopped`, with the cause, and so is what needs it in turn.

A chain that stops early ends every Run it began and never started (`ending`): Ctrl-C, SIGTERM, a closed terminal, a
refused `sbatch`, any error. The Run that is going is left going, and so are the jobs already submitted. A chain
killed outright ends nothing: its pid and start time in each `begin` line let the readers see it is gone
(`watcher.find.queued`).
"""
from __future__ import annotations

import contextlib
import json
import os
import signal
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import asdict
from pathlib import Path

from core.execution import asks, initiator, workdb
from core.primitives import fileio, paths
from core.tools.request import RunRequest


def detach(requests: list[RunRequest], options: dict) -> int:
    folder = paths.cache_root() / "chains"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{uuid.uuid4().hex}.json"
    fileio.write_atomic(path, json.dumps({"requests": [asdict(r) for r in requests], "options": options}, default=lambda value: sorted(value) if isinstance(value, (set, frozenset)) else str(value)))
    tree = str(Path(__file__).resolve().parents[2])
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [tree, os.environ.get("PYTHONPATH")]))}
    with open(path.with_suffix(".std"), "ab") as out, open(os.devnull, "rb") as nothing:
        process = subprocess.Popen([sys.executable, "-P", "-m", "core.cli", "staff", "chain", requests[0].config,
                                    "--manifest", str(path)], env=env, stdin=nothing, stdout=out,
                                   stderr=subprocess.STDOUT, start_new_session=True)
    print(f"chain launched: pid {process.pid}; log {path.with_suffix('.std')}", flush=True)
    return 0


def load(path: Path) -> tuple[list[RunRequest], dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    requests = []
    for item in data["requests"]:
        for key in ("overrides", "argv", "keep"):
            item[key] = tuple(item.get(key, []))
        item["from_file"] = frozenset(item.get("from_file", []))
        for key in ("into", "record"):
            if item.get(key):
                item[key] = Path(item[key])
        requests.append(RunRequest(**item))
    return requests, data["options"]


def stopped(made: initiator.Run) -> bool:
    pending = [a for a in asks.waiting(made.record) if a.uid == os.getuid() and a.verb in ("stop", "kill")]
    if not pending:
        return False
    finish_pending(made.record, made.attempt)
    for ask in pending:
        asks.file_away(ask, asks.DONE)
    print(f"{made.aer}: skipped: stopped before its turn", flush=True)
    return True


def unmet(record: Path, attempt: int) -> str:
    """Why a chain's launch may not start: the first launch its `begin` line needs `done` that did not end so; "" when it
    may. One needed `ended` has had its turn by now, as every need goes earlier in the chain."""
    lines = initiator.attempts(record / "logs" / initiator.ATTEMPTS)
    begin = next((line for line in lines if line.get("kind") == "begin" and line.get("attempt") == attempt), {})
    for need in begin.get("needs", []):
        its = initiator.attempts(paths.records_root() / need["aer"] / "logs" / initiator.ATTEMPTS)
        end = next((line for line in reversed(its) if line.get("kind") == "end" and line.get("attempt") == need["attempt"]), {})
        if need["rule"] == "done" and end.get("verdict") != "done":
            return f"needs {need['aer']} done, which " + (f"ended {end['verdict']}" if end else "was lost")
    return ""


def not_started(made_record: Path, attempt: int, aer: str, by: str = "chain") -> bool:
    """End a launch whose need is not met, before anything of it starts; False when it may start."""
    why = unmet(made_record, attempt)
    if why:
        finish_pending(made_record, attempt, why, by)
        print(f"{aer}: not started: {why}", flush=True)
    return bool(why)


class Ended(SystemExit):
    """A signal that ends the chain, raised where the chain is."""

    def __init__(self, sent: int):
        super().__init__(128 + sent)
        self.sent = signal.Signals(sent).name


@contextlib.contextmanager
def ending(made: list[initiator.Run]):
    """While a chain begins its Runs and starts them in turn (`made` grows as they begin): should it stop before the
    last, each Run it never started is ended `stopped`, by the chain, with the cause."""
    before = {}

    def raised(sent, frame):
        raise Ended(sent)

    if threading.current_thread() is threading.main_thread():
        for sent in (signal.SIGTERM, signal.SIGHUP):
            if signal.getsignal(sent) is signal.SIG_DFL:   # a nohup's ignored SIGHUP stays ignored
                before[sent] = signal.signal(sent, raised)
    try:
        yield
    except BaseException as error:
        cause = ("interrupted" if isinstance(error, KeyboardInterrupt) else error.sent if isinstance(error, Ended)
                 else str(error).splitlines()[0] if str(error) else type(error).__name__)
        with _undisturbed():
            stop_unstarted(made, cause)
        raise
    finally:
        for sent, handler in before.items():
            signal.signal(sent, handler)


@contextlib.contextmanager
def _undisturbed():
    """A second Ctrl-C does not leave half the Runs without an end."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    kept = {sent: signal.signal(sent, signal.SIG_IGN) for sent in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}
    try:
        yield
    finally:
        for sent, handler in kept.items():
            signal.signal(sent, handler)


def stop_unstarted(made: list[initiator.Run], cause: str) -> None:
    left = [run for run in made if not any(
        line.get("attempt") == run.attempt and line.get("kind") in ("submitted", "end")
        for line in initiator.attempts(run.record / "logs" / initiator.ATTEMPTS))]
    for run in left:
        finish_pending(run.record, run.attempt, cause)
    if left:
        print(f"chain: stopped ({cause}); not started: {', '.join(run.aer for run in left)}", file=sys.stderr, flush=True)


def finish_pending(record: Path, attempt: int, cause: str = "", by: str = "chain") -> None:
    """Close a launch that has no overseer: its queued turn or job cancelled, or its chain stopped."""
    conn = workdb.open_db(record / "live" / "work.db")
    try:
        conn.execute("UPDATE launches SET ended = ?, verdict = 'stopped' WHERE launch = ?",
                     (int(time.time() * 1000), attempt))
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        conn.execute("PRAGMA journal_mode=DELETE")
    finally:
        conn.close()
    fileio.append_line(record / "logs" / initiator.ATTEMPTS,
                       {"format": 1, "kind": "end", "attempt": attempt, "at": fileio.iso(),
                        "verdict": "stopped", "by": by, **({"cause": cause} if cause else {})}, lock=True)


def execute(made: list[initiator.Run], *, runs: dict, workers: str | None) -> int:
    verdicts = []
    for run in made:
        if stopped(run) or not_started(run.record, run.attempt, run.aer):
            verdicts.append((run.aer, "stopped"))
            continue
        process = initiator.start(run, runs=runs, workers=workers)
        verdict = initiator.follow(run, process, wait=True, every=.1)
        if not isinstance(process, str):
            process.wait(float(runs.get("lost_after", 60)) + 60)
        verdicts.append((run.aer, verdict))
    print("chain: " + "; ".join(f"{aer} {verdict}" for aer, verdict in verdicts), flush=True)
    return 0 if all(verdict == "done" for _, verdict in verdicts) else 1

