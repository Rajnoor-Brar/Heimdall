"""A foreman's fixed workers and `[local]` (round 63 P0d; V663, L1 a, L2 a): today's `cluster.slots` and
`execute.auto_parallelism` over a Pythia + Rivet point (1 thread, and Rivet's `core_weight` 0.5): P + ⌈P/2⌉ ≤ 8 gives
5 workers on 8 cores, on both paths. `[local] workers` sets f00's; `parallelism` is refused; Slurm workers follow job sizes."""

from __future__ import annotations

import pytest

from core.execution import initiator, sizing
from core.primitives.errors import HeimdallError
from core.tools import planning
from core.tools.request import RunRequest

LIGHT = ["errand.threads=1", "tools.rivet.copies=1"]


def _planned(sets=()):
    return planning.build_plans(RunRequest(config="Demo/jets", overrides=tuple([*LIGHT, *sets])), "single")


def test_eight_cores_give_five_workers_on_both_paths(work_built):
    planned = _planned()
    count, how, cpus = sizing.direct(planned.every, {"workers": "auto", "cores": 0}, usable=list(range(8)))
    assert (count, cpus) == (5, list(range(8)))
    assert how == '[local] workers = "auto": 5 + 3 = 8 ≤ 8 cores'
    assert sizing.slots(planned.every, 8) == 5
    staffing = initiator.workers_of(planned, {"sizes": [8, 2]})
    assert staffing["workers"] == {"8": 5, "2": 1} and staffing["most"] == 5


def test_a_size_below_one_points_need_is_said_so(work_built):
    planned = _planned(["errand.threads=4"])
    assert initiator.workers_of(planned, {"sizes": [8, 4]})["how"].endswith("4 CPUs: 1 (4 + 1 = 5 > 4)")


def test_local_workers_and_its_old_name(work_built):
    settings, notices = sizing.local(_planned(["local.workers=3"]).configuration)
    assert (settings["workers"], notices) == (3, [])
    assert sizing.direct(_planned().every, settings, usable=list(range(8)))[0] == 3
    with pytest.raises(HeimdallError, match="parallelism is now"):
        _planned(["errand.parallelism=3", "local.workers=2"])


def test_a_slurm_plan_reads_slots_not_parallelism(work_built):
    staffing = initiator.workers_of(_planned(["local.workers=4"]), {"sizes": [8]})
    assert staffing["workers"] == {"8": 5} and staffing["notices"] == [] and staffing["local"] == {}


@pytest.mark.parametrize("given, usable, want", [
    (0, [0, 1, 2, 3], [0, 1, 2, 3]),
    (2, [4, 5, 6, 7], [4, 5]),
    ("0-1", [0, 1, 2, 3], [0, 1]),
    ("0,2,4-5", [0, 1, 2, 3, 4, 5, 6], [0, 2, 4, 5]),
    ("2-9", [0, 1, 2, 3], [2, 3]),                       # narrows a taskset, never widens it
])
def test_local_cores(given, usable, want):
    assert sizing.cpus(given, usable) == want


@pytest.mark.parametrize("table, words", [
    ({"workers": 0}, "workers is a whole number"),
    ({"nice": 20}, "nice is a whole number 0–19"),
    ({"cores": "a-b"}, "not a CPU list"),
    ({"worker": 2}, "did you mean 'workers'"),
])
def test_a_wrong_local_key_is_refused(table, words):
    with pytest.raises(HeimdallError) as error:
        sizing.check(table, "[local]")
    assert words in error.value.render()


def test_no_usable_cpu_is_refused():
    with pytest.raises(HeimdallError, match="none of these CPUs is usable"):
        sizing.cpus("8-9", [0, 1])


@pytest.mark.parametrize("old", ["errand.parallelism=3", "cfgs.single.parallelism=auto", "parallelism=1"])
def test_planning_refuses_old_parallelism_at_every_owner(old):
    with pytest.raises(HeimdallError) as caught:
        _planned([old])
    said = str(caught.value)
    assert "[local] workers" in said and "[slurm] sizes" in said, said
