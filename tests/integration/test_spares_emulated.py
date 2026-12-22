"""Round 66 P1g: a split with spares on emulated Slurm. A shard that fails for good is covered by its point's spare,
with no foreman job more than the split without spares asks for."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import fake_slurm
from conftest import REPO
from support import HEIMDALL3

sys.path.append(str(REPO / "tests" / "core" / "tools"))
from test_slurm_emulated import slurm  # noqa: E402,F401
from test_spares import FAST, records_of, shard_state, split  # noqa: E402,F401

pytestmark = pytest.mark.slow

SLURM = ("--with", "slurm", "-D", 'slurm.time="00:10:00"', "-D", "slurm.sizes=[1]", "-D", 'slurm.advertise="127.0.0.1"')


@pytest.mark.parametrize("spares", ["last", "on_failure"])
def test_a_shard_failed_for_good_is_covered_by_its_spare(split, slurm, spares):  # noqa: F811
    env, state = slurm
    (split / "fail_shard1").write_text("", encoding="utf-8")
    done = subprocess.run([str(HEIMDALL3), "run", "P/s", "--stages", "points", "--wait", *SLURM, "--runs",
                           json.dumps({**FAST, "spares": spares})], cwd=split, capture_output=True, text=True,
                          encoding="utf-8", timeout=300,
                          env={**{k: v for k, v in os.environ.items() if k != "HEIMDALL_CONFIGS"}, **env,
                               "PY3": sys.executable})
    assert done.returncode == 0, done.stdout + done.stderr
    used = json.loads((records_of(split) / "merge.json").read_text(encoding="utf-8"))["used"]
    assert len(used) == 3 and "shard1" not in used
    if spares == "on_failure":
        assert used == ["shard2", "shard3", "shard4"] and shard_state(split, "shard5") == "spared"
    foremen = [j for j in fake_slurm.jobs(state) if Path(j["script"]).name.startswith("foreman.")]
    # what is left at the start, without spares: three shards and their merge
    assert len(foremen) <= 4, [j["script"] for j in foremen]
