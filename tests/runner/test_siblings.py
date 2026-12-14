"""Two jobs of one launch over one Run (design 29 P2.3), two real processes: a point a sibling holds is passed over
saying nothing, and at the end of its pass a job runs each it passed that is free and not complete by then, so a
point of a job killed mid-point is run in the same launch."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import time

from runner import job_state, launch

from test_cluster import HEIMDALL, RUN, work  # noqa: F401  (work: the fixture)

SLOW = ('#!/usr/bin/env python3\nimport os, sys, time\nargs = [a for a in sys.argv[1:] if a]\n'
        'time.sleep(float(os.environ.get("SLOW", "0")))\n'
        'open(args[-1], "w").write(open(args[0]).read() if len(args) > 1 else "pre\\n")\n')


def _held_by(records, pid: int) -> dict:
    """The holder file a process wrote, wherever its point's lock is (a pooled point's: its library entry's)."""
    for path in records.rglob(".lock.holder"):
        try:
            who = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if who.get("pid") == pid:
            return who
    return {}


def _until(condition, seconds: float = 60.0) -> None:
    end = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < end, "timed out"
        time.sleep(0.05)


def test_a_sibling_s_point_is_passed_silently_and_a_dead_one_s_run_by_the_other(work):  # noqa: F811
    work.config(own="parallelism = 1")
    work.tool.write_text(SLOW, encoding="utf-8")
    run = work.root / "records" / "P" / "c" / RUN
    folder = launch.begin(run, {"scheduler": "test"}, run / launch.FOLDER / "20261214-000000")
    env = {**work.env, launch.VAR: str(folder), "SLOW": "2"}
    argv = [str(HEIMDALL), "run", "P/c", "--stages", "points", "--plain"]

    def start(job: str) -> subprocess.Popen:
        return subprocess.Popen(argv, cwd=work.root, env={**env, "SLURM_JOB_ID": job},
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                errors="replace", start_new_session=True)

    first = start("1")
    try:
        _until(lambda: _held_by(work.root / "records", first.pid))      # the first job holds a
        assert _held_by(work.root / "records", first.pid)["launch"] == str(folder)
        second = start("2")
        _until(lambda: _held_by(work.root / "records", second.pid))     # the second passed a over, and runs b
        os.killpg(first.pid, signal.SIGKILL)                             # the first dies mid-point
        first.wait(10)
        out, _ = second.communicate(timeout=120)
    finally:
        for p in (first, *(() if "second" not in locals() else (second,))):
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
    assert second.returncode == 0, out
    assert "another session" not in out and "3 done, 0 failed, 0 skipped" in out, out   # a sibling's lock: no event
    state = json.loads(job_state.state_file(folder, "points-2").read_text(encoding="utf-8"))
    assert state["done"] == ["b", "c", "a"] and state["skipped"] == [] and state["state"] == "ended"   # a: second pass
    assert all((run / "points" / p / ".complete").is_file() for p in "abc")


def test_a_finish_waits_for_the_launch_s_points_jobs(work):  # noqa: F811
    """design 29 P4.1: a points job holds the launch's points.lock shared; a finish started meanwhile takes it
    exclusive, waiting and saying so, and runs only once the points job has ended."""
    work.config(own="parallelism = 1")
    work.tool.write_text(SLOW, encoding="utf-8")
    run = work.root / "records" / "P" / "c" / RUN
    folder = launch.begin(run, {"scheduler": "test"}, run / launch.FOLDER / "20261214-000000")
    env = {**work.env, launch.VAR: str(folder), "SLOW": "1"}

    def start(stages: str, job: str) -> subprocess.Popen:
        return subprocess.Popen([str(HEIMDALL), "run", "P/c", "--stages", stages, "--plain"], cwd=work.root,
                                env={**env, "SLURM_JOB_ID": job}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace", start_new_session=True)

    points = start("points", "1")
    try:
        _until(lambda: _held_by(work.root / "records", points.pid))
        finish = start("stats", "2")
        out, _ = finish.communicate(timeout=120)
        ended = time.monotonic()
        points.wait(60)
    finally:
        for p in (points, *(() if "finish" not in locals() else (finish,))):
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
    assert finish.returncode == 0 and points.returncode == 0, out
    assert out.count("finish: waiting for this launch's points jobs to end") == 1, out
    assert all((run / "points" / p / ".complete").is_file() for p in "abc")     # the finish ended after every point
    state = json.loads(job_state.state_file(folder, "finish-2").read_text(encoding="utf-8"))
    assert state["state"] == "ended" and ended > 0


def test_two_jobs_of_a_launch_stop_cleanly_on_an_ask(work):  # noqa: F811
    """design 29 P5.1: a run's stop asked in launch.json, no signal sent: each job hears it at its heartbeat, its
    running point ends cleanly (stopped, not failed), and nothing more starts."""
    work.config(own="parallelism = 1")
    work.tool.write_text(SLOW, encoding="utf-8")
    run = work.root / "records" / "P" / "c" / RUN
    folder = launch.begin(run, {"scheduler": "test"}, run / launch.FOLDER / "20261214-000000")
    env = {**work.env, launch.VAR: str(folder), "SLOW": "60"}
    jobs = [subprocess.Popen([str(HEIMDALL), "run", "P/c", "--stages", "points", "--plain"], cwd=work.root,
                             env={**env, "SLURM_JOB_ID": str(n)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace", start_new_session=True) for n in (1, 2)]
    try:
        for job in jobs:
            _until(lambda job=job: _held_by(work.root / "records", job.pid))
        asked = time.monotonic()
        launch.ask(folder, "stop", by="test")
        outs = [job.communicate(timeout=60)[0] for job in jobs]
        took = time.monotonic() - asked
    finally:
        for job in jobs:
            if job.poll() is None:
                os.killpg(job.pid, signal.SIGKILL)
    assert took < 45, took                                              # a heartbeat (10 s) and a clean stop, not the tool's 60 s
    for n, out in zip((1, 2), outs):
        assert "asked: stop 1 (heimdall runs)" in out, out
        state = json.loads(job_state.state_file(folder, f"points-{n}").read_text(encoding="utf-8"))
        assert state["state"] == "ended" and len(state["stopped"]) == 1 and state["failed"] == [] and state["done"] == []
    assert not any((run / "points" / p / ".complete").is_file() for p in "abc")
