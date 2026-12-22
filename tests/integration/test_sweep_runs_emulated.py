"""Round 66 P1b: two Demo configurations submitted as an afterany chain on emulated Slurm."""
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

import fake_slurm
from conftest import REPO, WORK
from core.execution import initiator
from core.primitives import paths
from helpers import trees  # noqa: F401
from test_slurm_emulated import RUNS, SLURM, slurm  # noqa: F401

pytestmark = [pytest.mark.slow, pytest.mark.usefixtures("trees")]


def test_two_demo_configurations_wait_for_their_predecessor(slurm):
    env, state = slurm
    done = subprocess.run([str(REPO / "framework/bin/heimdall"), "run", "Demo/jets", "--with", "slurm", "--wait",
                           "--stages", "points", "-D", 'errand.sweep_runs=["single","inproc"]',
                           "-D", "errand.events=2000", "-D", "errand.threads=1", *SLURM,
                           "--runs", json.dumps(RUNS)], cwd=WORK, env={**os.environ, **env, "PY3": sys.executable},
                          capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert done.returncode == 0, done.stdout + done.stderr
    jobs = [j for j in fake_slurm.jobs(state) if Path(j["script"]).name == "overseer.sbatch"]
    assert len(jobs) == 2
    first, second = jobs
    assert second["directives"]["dependency"] == f"singleton,afterany:{first['job']}"
    records = sorted(paths.records_root().glob("Demo/jets/*"))
    assert len(records) == 2
    by_job = {}
    for record in records:
        lines = initiator.attempts(record / "logs" / initiator.ATTEMPTS)
        assert lines[-1]["kind"] == "end" and lines[-1]["verdict"] == "done"
        job = next(line["overseer"]["job"] for line in lines if line["kind"] == "submitted")
        by_job[job] = lines[-1]
    assert second["started"] >= datetime.fromisoformat(by_job[first["job"]]["at"]).timestamp()
    assert "chain:" in done.stdout
