"""A long action's job (core.offices.jobs): it goes on without whoever began it, its end is known, its steps are read."""

from __future__ import annotations

import json
import os
import sys
import time

import pytest

from core.offices import jobs
from core.primitives.errors import HeimdallError

#: A job in the command's place: `begin`, what it is given to do, `finish`.
CHILD = """
import sys, time
sys.path.insert(0, {framework!r})
from core.offices import jobs
bus = jobs.begin()
code = 1
try:
    {body}
    code = 0
except KeyboardInterrupt:
    code = 6
finally:
    jobs.finish(code)
sys.exit(code)
"""


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs, "root", lambda work=None: tmp_path / "jobs")
    return tmp_path / "jobs"


def begun(body: str, argv=("draw", "Demo/jets")) -> jobs.Job:
    from core.primitives import paths
    code = CHILD.format(framework=str(paths.heimdall_root() / "framework"), body=body)
    return jobs.start(list(argv), command=[sys.executable, "-c", code])


def until(what, seconds: float = 15.0) -> None:
    end = time.monotonic() + seconds
    while not what():
        assert time.monotonic() < end, "waited in vain"
        time.sleep(0.02)


def test_a_job_has_a_session_of_its_own_and_says_how_it_ended(home):
    job = begun("print('drawn', flush=True)")
    assert job.name == "draw-1" and job.line == "heimdall draw Demo/jets"
    until(lambda: not job.live)
    assert (job.state, job.code, job.said()) == ("done", 0, ["drawn"])
    failed = begun("raise ValueError('no')")
    assert failed.name == "draw-2"
    until(lambda: not failed.live)
    assert (failed.state, failed.code) == ("failed", 1) and "ValueError: no" in failed.said()[-1]
    assert [j.name for j in jobs.every()] == ["draw-2", "draw-1"] and jobs.live() == []


def test_a_stopped_job_ends_itself_and_only_a_running_one_is_stopped(home):
    job = begun("print('up', flush=True); time.sleep(60)")
    until(lambda: job.said() == ["up"])
    assert os.getsid(job.asked["pid"]) == job.asked["pid"] != os.getsid(0)
    assert jobs.live() == [job]
    job.stop()
    until(lambda: not job.live)
    assert (job.state, job.code) == ("stopped", 6)
    with pytest.raises(HeimdallError, match="not running: stopped"):
        job.stop()


def test_a_killed_job_is_lost_and_another_processs_pid_is_not_taken_for_it(home):
    job = begun("print('up', flush=True); time.sleep(60)")
    until(lambda: job.said() == ["up"])
    job.stop(kill=True)
    until(lambda: not job.live)
    assert job.state == "lost" and job.code is None
    asked = {**job.asked, "pid": os.getpid()}                    # the pid again, another process'
    (job.folder / "job.json").write_text(json.dumps(asked), encoding="utf-8")
    assert jobs.read(job.folder).state == "lost"


def test_the_steps_are_read_as_they_come(home):
    job = begun("bus.emit('A/e/01_r', 'draw', {'of': 'A/e/01_r', 'name': 'draw', 'stage': 'drawing', 'state': 'started', 'total': 3, 'unit': 'page'});"
                " bus.emit('A/e/01_r', 'draw', {'of': 'A/e/01_r', 'name': 'draw', 'stage': 'drawing', 'state': 'ended', 'done': 3, 'total': 3, 'line': '3 pages'})")
    until(lambda: not job.live)
    steps = jobs.Steps(job.folder / "steps.jsonl")
    (row,) = steps.look()
    assert (row.stage, row.name, row.of, row.done, row.total, row.unit, row.state) == ("drawing", "draw", "A/e/01_r", 3, 3, "page", "ended")
    assert job.said() == ["3 pages"]                             # an ended step's line, said once


def test_a_half_written_line_waits(tmp_path):
    path = tmp_path / "steps.jsonl"
    steps, whole = jobs.Steps(path), json.dumps({"t": 1.0, "of": "", "stage": "s", "name": "n", "state": "started"}) + "\n"
    path.write_text(whole[:20], encoding="utf-8")
    assert steps.look() == []
    path.write_text(whole, encoding="utf-8")
    assert [row.name for row in steps.look()] == ["n"]


def test_the_oldest_ended_jobs_go_and_a_live_one_never(home, monkeypatch):
    monkeypatch.setattr(jobs, "KEPT", 2)
    going = begun("time.sleep(60)")
    try:
        for _ in range(3):
            job = begun("pass")
            until(lambda: not job.live)
        assert [j.name for j in jobs.every()] == ["draw-4", "draw-3", "draw-1"]
    finally:
        going.stop(kill=True)


@pytest.mark.parametrize("line, long", [
    ("draw -p -s Demo/jets", True), ("report Demo/jets", True), ("report --init", False), ("draw --plan Demo/jets", False),
    ("library verify", True), ("library adopt x", False), ("library adopt x --yes", True), ("library archive Demo --yes", True),
    ("library archive Demo", False), ("library", False), ("runs", False), ("run Demo/jets", False), ("build", True)])
def test_which_line_is_a_long_action(line, long):
    assert jobs.is_long(line.split()) is long


def test_a_runs_address_is_no_job(home):
    begun("pass")
    assert jobs.named("draw-1").name == "draw-1"
    assert jobs.named("Demo/draw-1") is None and jobs.named("draw-9") is None and jobs.named(None) is None


def test_a_job_of_another_machine_is_running_until_it_is_silent_for_a_day(home):
    job = begun("pass")
    until(lambda: not job.live)
    (job.folder / "end.json").unlink()
    (job.folder / "job.json").write_text(json.dumps({**job.asked, "host": "elsewhere"}), encoding="utf-8")
    there = jobs.read(job.folder)
    assert there.state == "running"
    for path in job.folder.iterdir():
        os.utime(path, (0, 0))
    assert there.state == "lost"
