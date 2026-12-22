"""`heimdall stage` (round 64 P10s): the late stages' drawing lock (`core/cli/late.py`, today's `stages.drawing`,
its test copied with the holder named as the new tree names it). The stages themselves run end to end in
`test_entry.py`'s launch and the slow Demo."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from core.cli import late
from core.primitives.errors import HeimdallError

HOLD = """
import fcntl, json, sys, time
handle = open(sys.argv[1], "a+")
fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
handle.seek(0); handle.truncate()
handle.write(json.dumps({"pid": __import__("os").getpid(), "run": "A/E/01_r"}) + "\\n"); handle.flush()
print("held", flush=True)
time.sleep(60)
"""


def held_by_another_process(folder: Path) -> subprocess.Popen:
    """A child holding `folder`'s drawing lock with a real flock, as a drawing elsewhere would."""
    folder.mkdir(parents=True, exist_ok=True)
    child = subprocess.Popen([sys.executable, "-c", HOLD, str(folder / ".drawing.lock")], stdout=subprocess.PIPE,
                             text=True, encoding="utf-8")
    assert child.stdout.readline().strip() == "held"
    return child


def test_a_second_drawing_of_a_run_is_refused_naming_the_first_and_a_dead_holder_leaves_no_lock(tmp_path):
    run = tmp_path / "results" / "A" / "E" / "01_r"
    child = held_by_another_process(run)
    try:
        with pytest.raises(HeimdallError) as refused:
            with late.drawing(run / "plot.toml"):
                pass
        assert f"is being drawn by pid {child.pid} (Run A/E/01_r)" in refused.value.message
    finally:
        child.kill()
        child.wait()
    with late.drawing(run / "plot.toml"):                                       # the kernel let it go with its process
        held = json.loads((run / ".drawing.lock").read_text(encoding="utf-8"))
        assert held["pid"] == os.getpid() and "since" in held
        with late.drawing(run / "plot.toml"):                                   # within one drawing: the same one
            pass


def test_the_sync_job_has_its_own_resources(tmp_path):
    from core.execution import slurm
    scripts = slurm.write_scripts(tmp_path, "A/E/R", "run-uuid", 1,
                                  {"time": "01:00:00", "sync_job": {"cpus": 4, "time": "00:12:00"}}, {},
                                  overseer_cpus=2, stage_cpus={"sync": 1})
    script = scripts.stages["sync"].read_text(encoding="utf-8")
    assert "#SBATCH --cpus-per-task=4" in script
    assert "#SBATCH --time=00:12:00" in script
    assert "--stage sync" in script
