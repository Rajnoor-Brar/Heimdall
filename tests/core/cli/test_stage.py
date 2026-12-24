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


def test_a_stages_steps_reach_its_worker_as_its_progress(monkeypatch, tmp_path):
    """What a drawing counts, through the status pipe: `done` of `total` for its pages, a phase for the rest."""
    from core.cli import stage
    from core.logging.capture import Capture
    from plots import progress
    ends, wrote = os.pipe()
    monkeypatch.setenv("HEIMDALL_STATUS_FD", str(wrote))
    bus = stage.Bus(every=0.0)
    say = progress.Reporter(bus=bus, of="A/E/01_r")
    seen = []

    class Stream:
        def log(self, *a, **k):
            pass
    capture = Capture("stats", 1, stream=Stream(), rules=[], folder=tmp_path, task="stats", level=2, packaging="normal")

    def read():
        capture.feed_status(os.read(ends, 65536))
        seen.append((capture.progress.phase, capture.progress.count, capture.progress.total))
    say.step("stats", 3, "set")
    read()
    say.count("stats", 0, phase="by_pdf: landscape")
    read()
    say.step("draw", 200, "page")
    say.count("draw", 40, note="views 1/7")
    read()
    say.count("draw", 200, note="views 7/7")
    say.end("draw")
    read()
    os.close(ends), os.close(wrote)
    assert seen[0] == ("stats 0/3 sets", None, None) and seen[1] == ("stats 0/3 sets: by_pdf: landscape", None, None)
    assert seen[2] == ("draw: views 1/7", 40, 200) and seen[3][1:] == (200, 200)
    assert bus.counted
