"""`heimdall runs` and `runs -w --plain` as a subprocess (round 63 P9c): plain lines through Rich, over P9a's
fixtures in a records/ folder named by `$HEIMDALL_RECORDS`."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "watcher"))
from recorded import FIXTURES  # noqa: E402

FRAMEWORK3 = Path(__file__).resolve().parents[3] / "framework3"


@pytest.fixture
def records(scratch):
    folder = scratch / "records"
    shutil.copytree(FIXTURES / "finished", folder / "Demo" / "seed_sweep" / "default")
    return folder


def heimdall(records: Path, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONPATH": str(FRAMEWORK3), "HEIMDALL_RECORDS": str(records),
           "HEIMDALL_WORKDIRS": str(records.parent / "none.toml")}
    return subprocess.run([sys.executable, "-m", "core.cli", "runs", *args], capture_output=True, text=True,
                          encoding="utf-8", env=env, cwd=records.parent, stdin=subprocess.DEVNULL, timeout=120)


def test_runs_lists_the_runs(records):
    done = heimdall(records)
    assert done.returncode == 0, done.stderr
    assert "Demo/seed_sweep/default" in done.stdout and "done" in done.stdout


def test_watch_plain_prints_to_the_end(records):
    done = heimdall(records, "-w", "Demo/seed_sweep/default", "--plain")
    assert done.returncode == 0, done.stderr
    assert " · attempt 1 · done · " in done.stdout.splitlines()[-1]


def test_a_watch_whose_stdout_is_no_terminal_is_plain(records):
    done = heimdall(records, "-w", "default")
    assert done.returncode == 0, done.stderr
    assert " · done · " in done.stdout


def test_runs_l_prints_a_tasks_logs(records):
    """Round 64 P0c: `runs -l <AER> <task>` prints the task's tools' logs, plain, as the app's log screen shows them."""
    from recorded import plant_task_logs
    plant_task_logs(records / "Demo" / "seed_sweep" / "default")
    done = heimdall(records, "-l", "default", "pa")
    assert done.returncode == 0, done.stderr
    assert " Event 1000 of 2000" in done.stdout and "pythia warned (3x): PDF out of range" in done.stdout
    assert "Rivet.AnalysisHandler: Using analysis ZEUS_2010_I875006" in done.stdout
    done = heimdall(records, "-l", "default", "pa", "--crit", "warning")
    assert "Event 1000" not in done.stdout and "PDF out of range" in done.stdout


def test_runs_l_of_a_task_with_no_logs_says_so(records):
    done = heimdall(records, "-l", "default", "pq")
    assert done.returncode == 1
    assert "no logs of pq" in done.stdout
