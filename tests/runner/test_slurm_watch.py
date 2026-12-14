"""A Slurm submission watched from its login node (round 47, design 24): its progress read from its markers and its
workers' own event files (P2). Every work dir is the test's own, in forge/scratch."""

from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from pathlib import Path

import pytest
import tomli_w

from runner import cluster, cluster_watch, paths, runs
from support import HEIMDALL


@pytest.fixture
def submission(scratch, monkeypatch):
    """A Run of two points a and b, three shards each, 300 events a shard; a submission of it, its jobs on Slurm."""
    root = scratch / "w"
    run = root / "records" / "P" / "s" / "01_one"
    folder = run / "cluster" / "20261207-120000"
    (folder / "logs").mkdir(parents=True)
    (root / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")       # a work dir of its own
    for var, value in (("HEIMDALL_WORK", root), ("HEIMDALL_RECORDS", root / "records"), ("HEIMDALL_RESULTS", root / "results")):
        monkeypatch.setenv(var, str(value))
    paths.reset()
    for name in ("a", "b"):
        (run / "config" / name).mkdir(parents=True)
        (run / "config" / name / "point.toml").write_text(f'identity = "id-{name}"\n', encoding="utf-8")
    units = {f"{p}/shards/r{i}": 300 for p in ("a", "b") for i in (1, 2, 3)}
    (folder / cluster.RECORD).write_text(tomli_w.dumps({
        "stamp": folder.name, "configuration": "one", "points": ["a", "b"], "state": "submitted",
        "jobs": {"workers-2": "301", "finish": "302"}, "units": units}), encoding="utf-8")
    yield run, folder
    paths.reset()


def done(run: Path, *units: str) -> None:
    for unit in units:
        (run / "points" / unit).mkdir(parents=True, exist_ok=True)
        (run / "points" / unit / ".complete").write_text("x\n", encoding="utf-8")


def events(folder: Path, name: str, *lines: dict) -> None:
    (folder / cluster_watch.EVENTS).mkdir(exist_ok=True)
    with open(folder / cluster_watch.EVENTS / name, "a", encoding="utf-8") as handle:
        for line in lines:
            handle.write(json.dumps({"v": 1, "tool": "", "t": 1000.0, **line}) + "\n")


def started(point: str) -> dict:
    return {"point": point, "k": "point", "state": "started"}


def test_progress_counts_points_shards_and_events_from_markers_and_the_workers_files(submission):
    run, folder = submission
    done(run, "a/shards/r1", "a/shards/r2")
    events(folder, "workers-2-301_1.jsonl", {"point": "", "k": "run", "state": "started"},
           started("a/shards/r3"), {"point": "a/shards/r3", "tool": "gen", "k": "progress", "done": 100, "total": 300, "rate": 2.0},
           {"point": "a/shards/r3", "tool": "gen", "k": "progress", "done": 150, "total": 300, "rate": 2.5})
    events(folder, "workers-2-301_2.jsonl", started("b/shards/r1"), {"point": "b/shards/r1", "tool": "gen", "k": "phase",
                                                                       "phase": "integrating"})
    seen = cluster_watch.progress(folder)
    assert (seen.points, seen.points_total, seen.shards, seen.shards_total) == (0, 2, 2, 6)
    assert (seen.events, seen.events_total, seen.rate) == (750, 1800, 2.5)            # two shards' 600, a running 150
    assert seen.eta == pytest.approx((1800 - 750) / 2.5)
    assert [(r.unit, r.worker, r.done, r.phase) for r in seen.running] == [
        ("a/shards/r3", "workers-2-301_1", 150, ""), ("b/shards/r1", "workers-2-301_2", None, "integrating")]
    assert seen.said() == "0/2 points · 2/6 shards · 750/1800 events · 2.5/s · ETA 07:00 · 1 integrating"


def test_a_unit_that_ended_is_not_running_and_its_events_count_by_its_marker(submission):
    run, folder = submission
    events(folder, "workers-2-301_1.jsonl", started("a/shards/r1"),
           {"point": "a/shards/r1", "tool": "gen", "k": "progress", "done": 300, "total": 300, "rate": 3.0},
           {"point": "a/shards/r1", "k": "point", "state": "done"})
    done(run, "a/shards/r1")
    seen = cluster_watch.progress(folder)
    assert seen.running == [] and (seen.shards, seen.events, seen.rate, seen.eta) == (1, 300, 0.0, None)
    assert seen.said() == "0/2 points · 1/6 shards · 300/1800 events"


def test_an_older_submission_without_units_counts_points_alone(submission):
    run, folder = submission
    record = folder / cluster.RECORD
    record.write_text(record.read_text(encoding="utf-8").split("[units]")[0], encoding="utf-8")
    done(run, "a")
    (run / "points" / "a" / ".complete").write_text("id-a\n", encoding="utf-8")
    assert cluster_watch.progress(folder).said() == "1/2 points"


def heimdall(run: Path, *argv: str, path: str = "") -> subprocess.CompletedProcess:
    env = {**os.environ, "PATH": f"{path}{os.pathsep}{os.environ['PATH']}" if path else os.environ["PATH"]}
    return subprocess.run([str(HEIMDALL), *argv], cwd=run.parents[3], env=env, capture_output=True, text=True,
                          encoding="utf-8", timeout=120)


def test_runs_lists_a_submissions_shards_and_shows_its_progress_by_its_run(submission, scratch):
    run, folder = submission
    (run.parents[3] / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    runs.begin(runs.new_id(), {"kind": "cluster", "config": str(run / "config"), "configuration": "one",
                               "jobs": ["301", "302"], "submission": str(folder), "points": 2, "work": str(run.parents[3])})
    done(run, "a/shards/r1")
    events(folder, "workers-2-301_1.jsonl", started("a/shards/r2"),
           {"point": "a/shards/r2", "tool": "gen", "k": "progress", "done": 120, "total": 300, "rate": 4.0})
    stubs = scratch / "bin"
    stubs.mkdir()
    (stubs / "squeue").write_text("#!/bin/bash\necho '301_1|RUNNING|1:00|n12'\n", encoding="utf-8")
    (stubs / "squeue").chmod(0o755)
    listed = heimdall(run, "runs", path=str(stubs))
    assert listed.returncode == 0 and "on Slurm · 0/2 (1/6 shards)" in listed.stdout, listed.stdout + listed.stderr
    shown = heimdall(run, "runs", "P/s/01_one", path=str(stubs))
    assert shown.returncode == 0, shown.stderr
    lines = shown.stdout.splitlines()
    at = lines.index("progress: 0/2 points · 1/6 shards · 420/1800 events · 4/s · ETA 05:45")
    assert lines[at + 1].split() == ["workers-2-301_1", "a/shards/r2", "120/300", "4/s"]


# ── heimdall runs -w on a submission (P3) ───────────────────────────────────────────────────────────────────

def test_watch_follows_every_workers_file_a_new_one_too_and_leaves_when_the_finish_job_ended_it(submission, capsys):
    """Its workers' files read into one view, each worker's run kept apart (its file's name), a file begun while
    following read too; a header with the totals; it leaves once the finish job has ended the entry."""
    run, folder = submission
    run_id = runs.new_id()
    runs.begin(run_id, {"kind": "cluster", "config": str(run / "config"), "configuration": "one", "jobs": ["301", "302"],
                        "submission": str(folder), "points": 2, "work": str(run.parents[3])})
    begun = {"point": "", "k": "run", "state": "started", "points": 2, "title": "s · 01 · one"}
    events(folder, "workers-2-301_1.jsonl", begun, started("a/shards/r1"))

    def later() -> None:
        time.sleep(1.0)
        events(folder, "workers-2-301_2.jsonl", begun, started("b/shards/r1"),
               {"point": "b/shards/r1", "k": "point", "state": "done", "res": str(run / "points" / "b" / "shards" / "r1")})
        events(folder, "workers-2-301_1.jsonl", {"point": "a/shards/r1", "k": "point", "state": "done"})
        done(run, "a/shards/r1", "b/shards/r1")
        time.sleep(1.0)
        runs.update(run_id, verdict="failed: 0 of 2 points complete", finished=time.time(), code=1)

    writer = threading.Thread(target=later)
    writer.start()
    assert cluster_watch.follow_submission(folder, run_id, plain=True, poll=0.1, every=0.5) == 0
    writer.join()
    shown = capsys.readouterr().out
    assert shown.count("s · 01 · one") == 1                                         # one title for its workers
    assert "point" in shown and "b/shards/r1" in shown and "a/shards/r1" in shown, shown
    assert "progress: 0/2 points · 0/6 shards" in shown                              # the first header
    assert shown.rstrip().splitlines()[-1].startswith("ended: failed: 0 of 2 points complete · progress: 0/2 points · 2/6 shards")


def test_watch_names_a_submission_by_its_run_or_its_job(submission, monkeypatch):
    run, folder = submission
    run_id = runs.new_id()
    runs.begin(run_id, {"kind": "cluster", "config": str(run / "config"), "configuration": "one", "jobs": ["301", "302"],
                        "submission": str(folder), "points": 2, "work": str(run.parents[3])})
    followed = []
    monkeypatch.setattr(cluster_watch, "follow_submission", lambda f, e, plain=False, **_: followed.append((f, e)) or 0)
    from runner import cli_runs
    assert cli_runs.watch_named("P/s/01_one") == 0 and cli_runs.watch_named(f"id:{run_id}") == 0
    assert followed == [(folder, run_id), (folder, run_id)]


# ── heimdall log of a Run with a submission (P4) ──────────────────────────────────────────────────────────────

def test_log_of_a_run_prints_its_latest_submissions_workers_then_its_own_run_log(submission, capsys):
    """Its workers' files, each under its name, then run.jsonl (the finish job's); before the finish job, the workers'."""
    from runner import cli_house, cli_parse
    run, folder = submission
    events(folder, "workers-2-301_1.jsonl", {"point": "", "k": "run", "state": "started", "points": 2},
           started("a/shards/r1"), {"point": "a/shards/r1", "k": "point", "state": "done"})
    assert cli_house.cmd_log(cli_parse.parse(["log", "P/s/01_one"])) == 0               # no run.jsonl yet: no refusal
    before = capsys.readouterr().out
    assert "── workers-2-301_1 ──" in before and "a, shard r1" in before, before
    (run / "run.jsonl").write_text(json.dumps({"v": 1, "point": "", "tool": "", "t": 2000.0, "k": "say",
                                               "msg": "the finish job's own"}) + "\n", encoding="utf-8")
    assert cli_house.cmd_log(cli_parse.parse(["log", "P/s/01_one"])) == 0
    after = capsys.readouterr().out
    assert after.index("── workers-2-301_1 ──") < after.index("── run.jsonl ──") < after.index("the finish job's own")
