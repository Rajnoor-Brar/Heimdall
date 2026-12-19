"""`[local] cores` and `nice` at the overseer's start (round 63 P0d): `staff.settle` sets this process's affinity and
niceness, and a process it starts (a worker's tool) inherits both. Run in a child Python, so the test's own process
keeps its affinity and niceness."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

FRAMEWORK3 = Path(__file__).resolve().parents[3] / "framework3"
PROBE = """
import os, subprocess, sys
from core.cli.staff import settle
print(settle({"cpus": [int(c) for c in sys.argv[1].split(",")], "nice": int(sys.argv[2])}))
child = subprocess.run(["sh", "-c", "cat /proc/$$/stat; grep Cpus_allowed_list /proc/$$/status"],
                       capture_output=True, text=True, encoding="utf-8", check=True)
print(child.stdout)
"""


@pytest.mark.skipif(len(os.sched_getaffinity(0)) < 2, reason="needs two usable CPUs")
def test_a_tool_process_inherits_local_cores_and_nice():
    two = sorted(os.sched_getaffinity(0))[:2]
    done = subprocess.run([sys.executable, "-c", PROBE, ",".join(map(str, two)), "12"], capture_output=True,
                          text=True, encoding="utf-8", env={**os.environ, "PYTHONPATH": str(FRAMEWORK3)},
                          timeout=60, check=True)
    cores, stat, allowed = done.stdout.splitlines()[:3]
    assert cores == "2"
    assert int(stat.rsplit(")", 1)[1].split()[16]) == 12              # /proc/<pid>/stat's 19th field: nice
    listed = allowed.split(":")[1].strip()
    assert listed in (f"{two[0]}-{two[1]}", f"{two[0]},{two[1]}")
