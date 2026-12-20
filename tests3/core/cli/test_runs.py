"""`heimdall runs`' asks (round 63 P9d; design 31 · 02 § Asks): `-s`, `-p`, `-r`, `-c`, `--jobs` write an ask the
overseer applies within `state_every`; a second `-s` or `--force` is `kill`, which also `scancel`s every job the
published `work.db`'s `staff` and the attempt's `submitted` line name (a fake `scancel` on PATH)."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pytest

from core.cli.__main__ import main
from core.execution import workdb
from core.logging import state as statemod
from core.primitives import paths
from graphs import made, point, task
from helpers import trees  # noqa: F401  (a fixture)

FAST = {"beat_min": 0.05, "beat_max": 0.2, "lost_after": 5.0, "publish_every": 0.0, "state_every": 0.2,
        "kill_grace": 2.0}


def until(done, what: str, seconds: float = 60.0):
    """A condition on the Run's files, polled with a deadline that names it."""
    end = time.monotonic() + seconds
    while not (found := done()):
        assert time.monotonic() < end, f"waited {seconds} s for {what}"
        time.sleep(0.1)
    return found


def overseer_state(record: Path):
    path = record / "live" / "overseer.state"
    try:
        return statemod.read(path, statemod.OverseerState)
    except (OSError, ValueError):
        return None


def ask_result(record: Path, verb: str) -> str | None:
    state = overseer_state(record)
    return next((a.result for a in (state.asks if state else []) if a.verb == verb and a.applied_ms), None)


@pytest.mark.usefixtures("trees", "work_built")
def test_pause_resume_and_stop_take_effect(capsys):
    paths.forget_work()
    assert main(["run", "Demo/jets", "single", "-D", "errand.events=5000", "--detach",
                 "--runs", json.dumps(FAST)]) == 0
    record = until(lambda: next((p for p in paths.records_root().rglob("live") if (p / "endpoint").exists()), None),
                   "the detached run's endpoint").parent                  # --detach returns before its overseer is up
    aer = record.relative_to(paths.records_root()).as_posix()
    assert main(["runs", "-p", aer]) == 0
    assert until(lambda: ask_result(record, "pause"), "the pause applied").startswith("paused")
    assert main(["runs", "-r", aer]) == 0
    assert until(lambda: ask_result(record, "resume"), "the resume applied") == "resumed"
    assert main(["runs", "-s", aer]) == 0
    until(lambda: not (record / "live" / "endpoint").exists(), "the run's end", seconds=180)
    ends = [json.loads(l) for l in (record / "logs" / "attempts.jsonl").read_text(encoding="utf-8").splitlines()]
    assert ends[-1]["kind"] == "end" and ends[-1]["verdict"] in ("stopped", "done")
    capsys.readouterr()


def test_cancel_and_jobs_write_their_asks(scratch, monkeypatch):
    records = scratch / "records"
    record = records / "Demo" / "jets" / "single"
    made(record, [task("pa")], [point("pa")]).close()
    (record / "logs").mkdir(parents=True, exist_ok=True)
    (record / "logs" / "attempts.jsonl").write_text(json.dumps({"kind": "begin", "attempt": 1, "at": "x"}) + "\n",
                                                    encoding="utf-8")
    monkeypatch.setenv("HEIMDALL_RECORDS", str(records))
    assert main(["runs", "-c", "pa", "Demo/jets/single"]) == 0
    assert main(["runs", "--jobs", "3", "Demo/jets/single"]) == 0
    written = sorted((record / "live" / "asks").glob("*.ask"))
    texts = [p.read_text(encoding="utf-8") for p in written]
    assert any('verb = "cancel"' in t and 'task = "pa"' in t for t in texts)
    assert any('verb = "foremen"' in t and "jobs = 3" in t for t in texts)
    assert main(["runs", "-p", "-r", "Demo/jets/single"]) == 2               # one ask at a time: refused before anything (V699)


def test_kill_scancels_every_job_the_published_staff_names(scratch, monkeypatch, capsys):
    records = scratch / "records"
    record = records / "Demo" / "jets" / "single"
    conn = made(record, [task("pa")], [point("pa")])
    conn.execute("INSERT INTO staff(staff, launch, kind, size, state, job) VALUES "
                 "('f01', 1, 'foreman', 4, 'up', '5001'), ('f02', 1, 'foreman', 4, 'submitted', '5002+1'), "
                 "('f03', 1, 'foreman', 4, 'lost', '5003')")
    conn.close()
    (record / "logs").mkdir(parents=True, exist_ok=True)
    (record / "logs" / "attempts.jsonl").write_text(
        json.dumps({"kind": "begin", "attempt": 1, "at": "x"}) + "\n"
        + json.dumps({"kind": "submitted", "attempt": 1, "at": "x", "overseer": {"job": "5000"}}) + "\n",
        encoding="utf-8")
    bin_ = scratch / "bin"
    bin_.mkdir()
    (bin_ / "scancel").write_text(f'#!/bin/sh\necho "$*" >> {scratch / "scancel.log"}\n', encoding="utf-8")
    (bin_ / "scancel").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("HEIMDALL_RECORDS", str(records))
    assert main(["runs", "-s", "-s", "Demo/jets/single"]) == 0
    assert (scratch / "scancel.log").read_text(encoding="utf-8").split() == ["5000", "5001", "5002"]
    assert list((record / "live" / "asks").glob("*-kill.ask"))
    (scratch / "scancel.log").unlink()
    assert main(["runs", "-s", "--force", "Demo/jets/single"]) == 0
    assert (scratch / "scancel.log").read_text(encoding="utf-8").split() == ["5000", "5001", "5002"]
