"""Design 36 on emulated Slurm: a prepare is a task a foreman's worker takes, its shards wait in the queue and not in a
job, and a prepare that fails, or whose worker is killed under it, leaves no shard waiting for ever."""
import sys

import pytest

from conftest import REPO

sys.path.append(str(REPO / "tests" / "core" / "tools"))
from test_prepare_tasks import gens, go, said, tasks  # noqa: E402,F401
from test_slurm_emulated import slurm  # noqa: E402,F401

pytestmark = pytest.mark.slow

SLURM = ("--with", "slurm", "-D", 'slurm.time="00:10:00"', "-D", "slurm.sizes=[3]", "-D", 'slurm.advertise="127.0.0.1"')


@pytest.mark.parametrize("what, order", [("well", "prepare_balanced"), ("well", "point_balanced"),
                                         ("fail", "prepare_balanced"), ("kill", "prepare_balanced")])
def test_a_run_whose_shards_wait_for_their_prepares_ends(gens, slurm, what, order):  # noqa: F811
    env, _ = slurm
    if what != "well":
        (gens / f"{what}_2").write_text("", encoding="utf-8")
    done = go(gens, *SLURM, "-D", f'slurm.task_order="{order}"', env=env)
    found, times = tasks(gens), said(gens)
    assert found["a/merge"][0] == found["c/merge"][0] == "done", done.stdout + done.stderr
    if what == "fail":
        assert done.returncode != 0 and found["b/prepare/make"] == ("failed", 1)
        assert {found[f"b/{n}"] for n in ("shards/shard1", "shards/shard2", "shards/shard3", "merge")} == {("failed", 0)}
        return
    assert done.returncode == 0, done.stdout + done.stderr
    assert found["b/merge"][0] == "done"
    assert len(times[("prepare", "2", "began")]) == (2 if what == "kill" else 1)
    assert len(times[("prepare", "2", "ended")]) == 1
