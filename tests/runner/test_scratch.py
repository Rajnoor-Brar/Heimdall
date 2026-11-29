"""The test session's own roots (doc:testing): under xdist each worker has a scratch root of its own, so no two tests in
flight share a registry, a record or the work dir; with no xdist the paths are the scratch's own, as ever."""

from __future__ import annotations

import os
from pathlib import Path

import support
from conftest import SCRATCH

ROOTS = ("HEIMDALL_WORK", "HEIMDALL_RESULTS", "HEIMDALL_RECORDS", "HEIMDALL_CACHE", "HEIMDALL_REPORTS",
         "HEIMDALL_WORKDIRS", "HEIMDALL_RUNS", "HEIMDALL_MACHINE")


def test_every_root_is_this_workers_own_scratch():
    worker = os.environ.get("PYTEST_XDIST_WORKER")
    forge = Path(os.environ["HEIMDALL_FORGE"])
    assert SCRATCH == forge / "scratch" / (f"xdist-{worker}" if worker else "")
    for name in ROOTS:
        assert Path(os.environ[name]).parent == SCRATCH, name
    assert support.WORK == SCRATCH / "work"

