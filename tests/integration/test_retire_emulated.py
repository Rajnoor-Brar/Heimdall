"""Round 66 P1h on emulated Slurm: two foremen, the second held pending. The first does all the work, the pending one is
retired, and the Run ends `done` without it."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import fake_slurm
from conftest import REPO
from core.execution import workdb
from support import HEIMDALL3

sys.path.append(str(REPO / "tests" / "core" / "tools"))
from test_slurm_emulated import slurm  # noqa: E402,F401
from test_spares import FAST, records_of, split  # noqa: E402,F401

pytestmark = pytest.mark.slow

SLURM = ("--with", "slurm", "-D", 'slurm.time="00:10:00"', "-D", "slurm.sizes=[1]", "-D", 'slurm.advertise="127.0.0.1"',
         "-D", "slurm.max_jobs=2")


@pytest.mark.parametrize("more, why", [((), "hold the work left"), (("-D", 'slurm.retire_after="1s"'), "no node")])
def test_a_held_foreman_is_retired_and_the_other_does_the_work(split, slurm, more, why):  # noqa: F811
    env, state = slurm
    merge = split / "tools" / "cat" / "cat.py"               # the merge long enough to be seen as all that is left
    merge.write_text(merge.read_text(encoding="utf-8").replace("\n", "\nimport time; time.sleep(4)\n", 1), encoding="utf-8")
    if more:                                                 # shards long enough to outlast retire_after
        make = split / "make.py"
        make.write_text(make.read_text(encoding="utf-8").replace("args = ", "time.sleep(2)\nargs = ", 1), encoding="utf-8")
    fake_slurm.hold(state, "foreman.", after=1, reason="Priority")
    done = subprocess.run([str(HEIMDALL3), "run", "P/s", "--stages", "points", "--wait", *SLURM, *more, "--runs",
                           json.dumps(FAST)], cwd=split, capture_output=True, text=True, encoding="utf-8", timeout=300,
                          env={**{k: v for k, v in os.environ.items() if k != "HEIMDALL_CONFIGS"}, **env,
                               "PY3": sys.executable})
    assert done.returncode == 0, done.stdout + done.stderr
    conn = workdb.read_only(records_of(split).parents[1] / "live" / "work.db")
    rows = conn.execute("SELECT staff, state, reason, host FROM staff WHERE kind = 'foreman' AND staff != 'f00' "
                        "ORDER BY staff").fetchall()
    conn.close()
    assert [r[1] for r in rows] == ["gone", "gone"], rows
    held = next(r for r in rows if r[3] is None)
    assert held[2].startswith("retired: ") and why in held[2], rows
    jobs = [j for j in fake_slurm.jobs(state) if Path(j["script"]).name.startswith("foreman.")]
    assert sorted(j["ended"] for j in jobs) == ["CANCELLED", "COMPLETED"]
