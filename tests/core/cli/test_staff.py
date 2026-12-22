"""`heimdall staff overseer`: what its workers start from; the entry point's word on a missing package (round 66's review)."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import os
import subprocess
import sys

from conftest import REPO
from graphs import made, sh

LAUNCH = """
import os, sys
from pathlib import Path
from core.cli import staff
from core.execution import settings
from core.execution.overseer import Overseer

start = Overseer.start
def planning(self):                       # the manifest's thread, holding the variable while f00 starts its workers
    start(self)
    os.environ["HEIMDALL_CONFIGS"] = "/the/runs/own/configs"
Overseer.start = planning
raise SystemExit(staff.overseer(Path(sys.argv[1]), 1, settings=settings.runs({"workers": "process"}), workers=None, cores=1))
"""


def test_the_workers_have_the_launchs_environment_while_the_overseer_plans(scratch):
    """The Run is planned with `HEIMDALL_CONFIGS` at its own `configs/`, in a thread of the process that starts them."""
    made(scratch, [sh("a", f'echo "$HEIMDALL_CONFIGS" > {scratch}/seen')], []).close()
    done = subprocess.run([sys.executable, "-c", LAUNCH, str(scratch)], capture_output=True, encoding="utf-8", timeout=60,
                          env={**os.environ, "PYTHONPATH": str(REPO / "framework"), "HEIMDALL_CONFIGS": "/the/work/configs"})
    assert done.returncode == 0, done.stderr[-2000:]
    assert (scratch / "seen").read_text(encoding="utf-8").strip() == "/the/work/configs"


def test_a_missing_package_may_be_the_stacks_or_the_bases():
    """`yoda` comes with the loaded stack, `msgspec` with the base: which is missing is not known, so both are said."""
    entry = importlib.machinery.SourceFileLoader("entry", str(REPO / "framework" / "bin" / "run"))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("entry", entry))
    entry.exec_module(module)
    said = module.without("yoda")
    assert "no yoda" in said and f"source {REPO}/gjallarhorn.sh" in said and "build_stack.py --base" in said
