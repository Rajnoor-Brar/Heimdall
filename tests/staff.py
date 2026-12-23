"""What the staff's tests share (round 62): today's `heimdall run` of the fixture point (once a session), a worker
process for the fake foreman (`fake_foreman`), and how two runs' products and provenance are compared."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import REPO, WORK
from support import LEGACY_HEIMDALL, LEGACY_REPO
from core.execution import initiator
from fake_foreman import CONFIG, KEY, SETS, Foreman
from products import NEAR, differing, page_differs, pages, products, read_root, read_yoda  # noqa: F401

@pytest.fixture(scope="session")
def today(tmp_path_factory, work_built) -> Path:
    """Today's `heimdall run` of the point, once a session: the old tree as a subprocess, into its own scratch."""
    where = tmp_path_factory.mktemp("today")
    env = dict(os.environ, HEIMDALL=str(LEGACY_REPO), HEIMDALL_RECORDS=str(where / "records"), HEIMDALL_CACHE=str(where / "cache"),
               HEIMDALL_RESULTS=str(where / "results"))
    argv = [str(LEGACY_HEIMDALL), "run", CONFIG, KEY, *(a for s in SETS for a in ("-D", s)),
            "--plain"]
    done = subprocess.run(argv, cwd=WORK, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=1800)
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    return where


# ── a fake foreman ─────────────────────────────────────────────────────────────────────────────────────────

def provenance_of(folder: Path, roots: list[Path], configs: Path) -> dict:
    """A point's provenance.json less its times, its Run's own paths, and what the deal group's timing decides: each
    copy's count (its note) and its first warning's line number. Today's `logs/<p>/` is the new tree's `points/<p>/`
    (P5d, as the golden maps it); its config is read from `configs` (Q1 a: the Run's own, today the work dir's)."""
    text = folder.joinpath("provenance.json").read_text(encoding="utf-8")
    text = text.replace(str(configs), "{configs}").replace("{work}/configs", "{configs}")
    for root in roots:
        text = text.replace(str(root), "{root}")
    text = text.replace("/logs/point/", "/points/point/")
    data = json.loads(text)
    times = {"started", "finished", "seconds", "since", "at", "host", "pid"}
    for tool in data.get("tools", []):
        tool.get("result", {}).pop("notices", None)    # new (tool.notice): the frozen checkout drops a tool's notices
        if tool["tag"].startswith("rivet.") and tool["tag"][6:].isdigit():
            result = tool.get("result", {})
            result.pop("note", None)
            for kept in result.get("warnings", {}).values():
                kept[1] = None

    def strip(value):
        if isinstance(value, dict):
            return {k: strip(v) for k, v in value.items() if k not in times}
        if isinstance(value, list):
            return [strip(v) for v in value]
        return value
    return strip(data)


def worker_process(foreman: Foreman, run: initiator.Run, level: int = 5) -> subprocess.Popen:
    """The worker as a process for `foreman` (at TRACES by default: every line a record)."""
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [str(REPO / "framework"),
                                                                     os.environ.get("PYTHONPATH")])))
    return subprocess.Popen([sys.executable, "-m", "core.execution.worker", "w_01_001", "--desk", foreman.desk_at,
                             "--beats", foreman.beats_at, "--run", run.uuid, "--record", str(run.record),
                             "--cores", "2", "--level", str(level)], env=env)
