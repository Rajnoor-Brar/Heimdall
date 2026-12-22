"""Sequential direct launches and the detached chain's manifest (rank 5, round 66 P1b).

All configurations are checked before a chain is made. Its pending Runs already have an attempt, so `runs -s`
can leave a stop ask before their overseers start. A failed Run does not prevent the next Run from starting.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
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


def finish_pending(record: Path, attempt: int) -> None:
    """Close a launch whose overseer never started, after its queued turn/job is cancelled."""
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
                        "verdict": "stopped", "by": "chain"}, lock=True)


def execute(made: list[initiator.Run], *, runs: dict, workers: str | None) -> int:
    verdicts = []
    for run in made:
        if stopped(run):
            verdicts.append((run.aer, "stopped"))
            continue
        process = initiator.start(run, runs=runs, workers=workers)
        verdict = initiator.follow(run, process, wait=True, every=.1)
        if not isinstance(process, str):
            process.wait(float(runs.get("lost_after", 60)) + 60)
        verdicts.append((run.aer, verdict))
    print("chain: " + "; ".join(f"{aer} {verdict}" for aer, verdict in verdicts), flush=True)
    return 0 if all(verdict == "done" for _, verdict in verdicts) else 1


def pending(record: Path) -> bool:
    """A direct chain's queued Run: begun by its chain, with no submitted overseer or end yet."""
    lines = initiator.attempts(record / "logs" / initiator.ATTEMPTS)
    begins = [line for line in lines if line.get("kind") == "begin"]
    if not begins or not begins[-1].get("chain_pid"):
        return False
    begin = begins[-1]
    return begin.get("host") == socket.gethostname() and not any(
        line.get("attempt") == begin["attempt"] and line.get("kind") in ("submitted", "end") for line in lines)
