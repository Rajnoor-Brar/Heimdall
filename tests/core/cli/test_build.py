"""`heimdall build` in a work dir of its own: a job of it says how it ended (round 67.2), and `--plan` writes nothing."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time

import pytest

from conftest import REPO
from core.offices import jobs
from core.primitives import paths

pytestmark = pytest.mark.skipif(not os.environ.get("HEIMDALL_INSTALL") or not shutil.which("make"),
                                reason="the stack is not loaded (source Heimdall's gjallarhorn.sh)")
RUN = [sys.executable, "-X", "utf8", str(REPO / "framework" / "bin" / "run")]


@pytest.fixture
def work(scratch):
    root = scratch / "w"
    (root / "modules" / "P").mkdir(parents=True)
    (root / "modules" / "P" / "T.cc").write_text("// requires: none\nint main() { return 0; }\n", encoding="utf-8")
    (root / "Makefile").write_text(f"include {REPO}/framework/make/work.mk\n\nwait:\n\t@echo up; sleep 30\n", encoding="utf-8")
    (root / "heimdall.toml").write_text('[work]\nname = "w"\n', encoding="utf-8")
    return root


def around(work) -> dict:
    left = {paths.RECORDS_VAR, paths.RESULTS_VAR, paths.CACHE_VAR, paths.CONFIGS_VAR, paths.REPORTS_VAR}
    return {k: v for k, v in os.environ.items() if k not in left} | {paths.WORK_VAR: str(work), "MAKEFLAGS": "-j1"}


def ended(job: jobs.Job, seconds: float = 60.0) -> jobs.Job:
    end = time.monotonic() + seconds
    while job.live:
        assert time.monotonic() < end, "waited in vain"
        time.sleep(0.05)
    return job


def tree(root) -> dict:
    return {str(p.relative_to(root)): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else b"") for p in sorted(root.rglob("*"))}


@pytest.mark.parametrize("goal, state, code", [("counts", "done", 0), ("P/none.exe", "failed", 1)])
def test_a_build_begun_as_a_job_says_how_it_ended(work, goal, state, code):
    job = ended(jobs.start(["build", goal], work=work, env=around(work), cwd=work))
    assert (job.state, job.code) == (state, code), job.said()


def test_a_build_that_is_stopped_ends_as_stopped(work):
    job = jobs.start(["build", "wait"], work=work, env=around(work), cwd=work)
    end = time.monotonic() + 30
    while "up" not in job.said():
        assert job.live and time.monotonic() < end, job.said()
        time.sleep(0.05)
    job.stop()
    assert ended(job).state == "stopped"


@pytest.mark.parametrize("built", [False, True])
@pytest.mark.parametrize("flags", [[], ["--clean"], ["--configure"], ["--clean", "--configure"]])
def test_a_builds_plan_leaves_the_work_dir_as_it_was(work, built, flags):
    if built:
        subprocess.run([*RUN, "--plain", "build", "-j", "1"], cwd=work, env=around(work), check=True, capture_output=True)
        assert (work / "build" / "P" / "T.exe").is_file()
    before = tree(work)
    said = subprocess.run([*RUN, "build", *flags, "--plan"], cwd=work, env=around(work), capture_output=True, text=True, encoding="utf-8")
    assert said.returncode == 0, said.stderr
    assert tree(work) == before
    assert ("T.cc -o build/P/T.exe" in said.stdout) == (not built or bool(flags)), said.stdout
    assert ("rm -rf build" in said.stdout) == ("--clean" in flags) and "heimdall-plan-" not in said.stdout
