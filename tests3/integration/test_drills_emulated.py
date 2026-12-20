"""The drills (round 64 P7d1; `tests3/drills/drills.py`) on the emulated Slurm, each its own test, so the script is
proven here before it touches a cluster (round 66's last phase). Each drill's line goes to the test's own report."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

import fake_slurm
from conftest import REPO, WORK
from core.primitives import paths
from helpers import trees  # noqa: F401  (a fixture)

sys.path.insert(0, str(REPO / "tests3" / "drills"))
import drills  # noqa: E402

pytestmark = [pytest.mark.slow, pytest.mark.usefixtures("trees", "work_built")]


@pytest.fixture
def slurm(scratch, monkeypatch):
    env = fake_slurm.install(scratch / "slurm")
    state = Path(env["FAKE_SLURM"])
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    monkeypatch.chdir(WORK)
    paths.reset()
    yield state
    end = time.monotonic() + 10
    while (left := fake_slurm.held_in(scratch)) and time.monotonic() < end:
        time.sleep(0.2)
    fake_slurm.stop_all(state)
    paths.reset()
    assert not left, f"processes left in the test's scratch after it ended (I-283): {left}"


@pytest.mark.parametrize("name", list(drills.DRILLS))
def test_the_drill_passes_on_the_emulated_slurm(name, slurm, scratch):
    report = scratch / "report.md"
    (seen,) = drills.run("emulated", [name], report, advertise="127.0.0.1")
    assert seen.passed, seen.line()
    assert seen.line() in report.read_text(encoding="utf-8")
