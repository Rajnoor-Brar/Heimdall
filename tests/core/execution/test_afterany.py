"""Round 66 P1b: the emulator really waits for a failed predecessor, preserving singleton."""
import json
from pathlib import Path
import subprocess
import time

import fake_slurm


def test_afterany_waits_for_a_failed_predecessor(scratch):
    env = fake_slurm.install(scratch / "slurm")
    first = scratch / "first.sh"
    first.write_text(f"#!/bin/sh\n#SBATCH --job-name=first\n#SBATCH --output={scratch / 'first.out'}\nsleep 0.5\nexit 1\n", encoding="utf-8")
    marker = scratch / "second-started"
    second = scratch / "second.sh"
    second.write_text(f"#!/bin/sh\n#SBATCH --job-name=second\n#SBATCH --output={scratch / 'second.out'}\nprintf done > '{marker}'\n", encoding="utf-8")
    state = Path(env["FAKE_SLURM"])
    try:
        prior = subprocess.run(["sbatch", "--parsable", str(first)], env=env, capture_output=True, text=True,
                               encoding="utf-8", check=True).stdout.strip()
        submitted = subprocess.run(["sbatch", "--parsable", f"--dependency=singleton,afterany:{prior}", str(second)],
                                   env=env, capture_output=True, text=True, encoding="utf-8")
        assert submitted.returncode == 0, submitted.stderr
        job = submitted.stdout.strip()
        assert not marker.exists()
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not marker.exists():
            time.sleep(.05)
        assert marker.read_text(encoding="utf-8") == "done"
        before = json.loads((state / "jobs" / f"{prior}.json").read_text(encoding="utf-8"))
        after = json.loads((state / "jobs" / f"{job}.json").read_text(encoding="utf-8"))
        assert before["ended"] == "FAILED"
        assert after["directives"]["dependency"] == f"singleton,afterany:{prior}"
    finally:
        fake_slurm.stop_all(state)
