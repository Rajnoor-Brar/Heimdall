"""A launch read from its state files alone (design 29 P3.1), over a launch folder written by hand: its jobs, one lost;
its running points, one stalled; its ended points by verdict, a failure's reason; the totals."""

from __future__ import annotations

import json
import os
import time

from runner import cluster_watch, job_state, launch, launch_read
from runner.fileio import iso

SETTINGS = {"live_every": 5, "heartbeat": 10, "lost_after": 180, "stalled_after": 6}
NOW = float(int(time.time()))                     # the readers' clock, given them; one reading the real one is told


def _state(folder, job: str, **fields) -> None:
    path = job_state.state_file(folder, job)
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"job": job, "host": "n1", "pid": 11, "state": "running", "heartbeat": iso(NOW - 5), "done": [], "failed": [],
              "stopped": [], "skipped": [], "running": [], **fields}
    path.write_text(json.dumps(record), encoding="utf-8")


def _launch(scratch):
    run = scratch / "R"
    folder = launch.begin(run, {"scheduler": "slurm", "points": ["a", "b", "c", "d", "e"], "complete": ["z"],
                                "units": {"a": 100, "b": 100, "c": 100, "d": 100, "e": 100, "z": 100}, "spares": []},
                          run / launch.FOLDER / "20261214-000000")
    for point in ("a", "z"):
        (run / "points" / point).mkdir(parents=True)
        (run / "points" / point / ".complete").write_text("x\n", encoding="utf-8")
    (run / "points" / "b").mkdir(parents=True)
    (run / "points" / "b" / "attempts.jsonl").write_text(
        json.dumps({"verdict": "failed", "blamed": "pythia", "cause": "failed", "message": "exit code 2"}) + "\n",
        encoding="utf-8")
    for point, age in (("c", 10), ("d", 60)):                      # d's live.json a minute old: 6 intervals of 5 s
        (run / "points" / point).mkdir(parents=True)
        (run / "points" / point / "live.json").write_text("{}", encoding="utf-8")
        os.utime(run / "points" / point / "live.json", (NOW - age, NOW - age))
    _state(folder, "w-1_1", done=["a"], failed=["b"], running=[
        {"point": "c", "since": iso(NOW - 100), "tool": "pythia", "phase": "generating", "done": 40, "total": 100,
         "rate": 2.0, "eta": 30.0},
        {"point": "d", "since": iso(NOW - 100), "tool": "pythia", "phase": "generating", "done": 10, "total": 100,
         "rate": 1.0, "eta": 90.0}])
    _state(folder, "w-1_2", heartbeat=iso(NOW - 600), running=[{"point": "e", "done": 50, "total": 100, "rate": 5.0}])
    return folder


def test_a_launch_read_from_its_state_alone(scratch):
    folder = _launch(scratch)
    asked = []
    reader = launch_read.Reader(folder, ask=lambda r: asked.append(r["job"]) or None, clock=lambda: NOW, settings=SETTINGS)
    seen = reader.read()
    assert [(j.id, j.state) for j in seen.jobs] == [("w-1_1", "running"), ("w-1_2", "lost")] and seen.lost == ["w-1_2"]
    assert asked == ["w-1_2"]                                       # a fresh heartbeat asks nothing
    assert [(r.point, r.job, r.done, r.stalled) for r in seen.running] == [("c", "w-1_1", 40, False), ("d", "w-1_1", 10, True)]
    assert seen.ended == {"done": ["a"], "failed": ["b"], "stopped": []} and seen.reasons == {"b": "pythia failed: exit code 2"}
    assert (seen.points, seen.points_total) == (2, 6)               # a and z of the five to run and the one complete
    assert (seen.events, seen.events_total, seen.rate) == (250, 600, 3.0) and seen.eta == 350 / 3.0
    reader.read()
    assert asked == ["w-1_2"]                                       # asked again a minute later at most


def test_a_silent_job_alive_is_not_lost_and_a_changed_state_is_read_again(scratch):
    folder = _launch(scratch)
    clock = [NOW]
    reader = launch_read.Reader(folder, ask=lambda r: True, clock=lambda: clock[0], settings=SETTINGS)
    assert reader.read().lost == []
    _state(folder, "w-1_1", state="ended", done=["a", "c", "d"], failed=["b"], verdict="3 done, 1 failed")
    seen = reader.read()
    assert [j.state for j in seen.jobs] == ["ended", "running"] and [r.point for r in seen.running] == ["e"]
    assert seen.ended["done"] == ["a", "c", "d"]


def test_an_older_submission_reads_with_no_jobs(scratch):
    old = scratch / "R" / launch.OLD_FOLDER / "20261206-120000"
    old.mkdir(parents=True)
    (old / launch.SLURM).write_text('points = ["a", "b"]\n[units]\na = 10\nb = 10\n', encoding="utf-8")
    seen = launch_read.Reader(old, settings=SETTINGS).read()
    assert seen.jobs == [] and seen.running == [] and (seen.points, seen.points_total, seen.events_total) == (0, 2, 20)


def test_alive_is_known_on_its_own_host_alone():
    import socket
    assert launch_read.alive({"host": socket.gethostname(), "pid": os.getpid()}) is True
    assert launch_read.alive({"host": "elsewhere", "pid": os.getpid()}) is None


def test_a_submission_s_progress_reads_its_jobs_state(scratch):
    """`heimdall runs <Run>`'s progress lines: a launch's running units from its jobs' state files, not event files."""
    folder = _launch(scratch)
    fresh = json.loads(job_state.state_file(folder, "w-1_1").read_text(encoding="utf-8"))
    _state(folder, "w-1_1", **{k: v for k, v in fresh.items() if k not in ("job", "heartbeat")}, heartbeat=iso())   # heard now
    _state(folder, "w-1_2", heartbeat=iso(time.time() - 600), running=[{"point": "e", "done": 50, "total": 100, "rate": 5.0}])
    seen = cluster_watch.progress(folder)
    assert [(r.unit, r.worker, r.done) for r in seen.running] == [("c", "w-1_1", 40), ("d", "w-1_1", 10)]   # e's job lost
    assert seen.events_total == 600 and seen.rate == 3.0


def test_a_job_in_trouble_is_named_with_its_host_and_its_log_s_last_line(scratch):
    """Lost (silent, not known alive), failed (ended with no verdict: its runner failed) and unheard (a log of the
    launch's jobs, quiet, with no state file): each named, its log's last line said; a quiet log of no job of the
    launch's, and a fresh one, are not."""
    folder = _launch(scratch)
    launch.write(folder, {**launch.read(folder), "expected": {"points": {"w": 3}, "finish": {"finish": 1}}})
    _state(folder, "w-1_1", heartbeat=iso(NOW - 600), host="n118")
    _state(folder, "w-1_2", state="ended", verdict=None, host="n119")
    logs = folder / "logs"
    logs.mkdir()
    for name, last in (("w-1_1", "slurmstepd: error: *** JOB 1 CANCELLED DUE TO TIME LIMIT ***"),
                       ("w-1_2", "RuntimeError: the disk is full"), ("w-1_3", "apptainer: not found"),
                       ("finish-2", "still planning"), ("sync-3", "rsync: failed")):
        (logs / f"{name}.log").write_text(f"heimdall slurm: {name}\n{last}\n\n", encoding="utf-8")
        os.utime(logs / f"{name}.log", (NOW - 600, NOW - 600) if name != "finish-2" else (NOW, NOW))
    seen = launch_read.Reader(folder, ask=lambda record: None, clock=lambda: NOW, settings=SETTINGS).read()
    assert [(j.id, j.state) for j in seen.jobs] == [("w-1_1", "lost"), ("w-1_2", "failed"), ("w-1_3", "unheard")]
    assert seen.troubles == ["w-1_1 lost on n118: slurmstepd: error: *** JOB 1 CANCELLED DUE TO TIME LIMIT ***",
                             "w-1_2 failed on n119: RuntimeError: the disk is full", "w-1_3 unheard: apptainer: not found"]
