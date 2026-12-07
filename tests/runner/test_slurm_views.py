"""A Slurm submission in the usual views (design 19 P2, round 46 P6.5): its registry entry ended by the finish job with
a verdict and counts from the markers (audit C4); `heimdall runs` shows its counts and its logs folder while it is on
Slurm; `heimdall runs -s` scancels it; `heimdall log <Run>/cluster/…` shows a job's log; a login node's note for --here
(audit A5). The Run, its submission and its registry entry are written here, as configuration and submit write them;
scancel is a stub."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from runner import cluster, paths, runs
from support import HEIMDALL


@pytest.fixture
def run(scratch, monkeypatch) -> Path:
    """A Run of two points (configuration's point.toml), one complete, and a submission with a worker's and the finish
    job's logs."""
    root = scratch / "w"
    root.mkdir()
    (root / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    for var, value in (("HEIMDALL_WORK", root), ("HEIMDALL_RECORDS", root / "records"), ("HEIMDALL_CACHE", root / "cache"),
                       ("HEIMDALL_RESULTS", root / "results")):
        monkeypatch.setenv(var, str(value))
    paths.reset()
    folder = root / "records" / "P" / "s" / "01_one"
    for name in ("a", "b"):
        (folder / "config" / name).mkdir(parents=True)
        (folder / "config" / name / "point.toml").write_text(f'identity = "id-{name}"\n', encoding="utf-8")
    (folder / "points" / "a").mkdir(parents=True)
    (folder / "points" / "a" / ".complete").write_text("id-a\n", encoding="utf-8")
    logs = folder / "cluster" / "20261206-120000" / "logs"
    logs.mkdir(parents=True)
    (logs.parent / cluster.RECORD).write_text('stamp = "20261206-120000"\nconfiguration = "one"\npoints = ["a", "b"]\n'
                                              '[jobs]\n"workers-2" = "301"\nfinish = "302"\n', encoding="utf-8")
    (logs / "workers-2-301_1.log").write_text("a worker's log\n", encoding="utf-8")
    (logs / "finish-302.log").write_text("the finish job's log\n", encoding="utf-8")
    yield folder
    paths.reset()


def entry(run: Path) -> str:
    """The submission's registry entry, as submit leaves it."""
    run_id = runs.new_id()
    runs.begin(run_id, {"kind": "cluster", "config": str(run / "config"), "configuration": "one", "jobs": ["301", "302"],
                        "submission": str(run / "cluster" / "20261206-120000"), "points": 2, "work": str(run.parents[3])})
    return run_id


def test_verdict_the_finish_job_ends_its_submissions_entry(run, monkeypatch):
    run_id = entry(run)
    assert not cluster.ended(0)                                          # not a finish job: nothing written
    monkeypatch.setenv(cluster.SUBMISSION_VAR, str(run / "cluster" / "20261206-120000"))
    assert cluster.ended(0)
    ended = runs.entry(run_id)
    assert (ended.verdict, ended.points_completed, ended.points_total) == ("failed: 1 of 2 points complete", 1, 2)
    assert runs.state_of(ended).word == "failed" and ended.finished is not None
    (run / "points" / "b").mkdir()
    (run / "points" / "b" / ".complete").write_text("id-b\n", encoding="utf-8")
    assert cluster.ended(0) and runs.entry(run_id).verdict == "done"
    assert cluster.ended(1) and runs.entry(run_id).verdict.startswith("failed: 2 of 2")   # every point, but the job failed


def test_verdict_a_cancelled_submission_stays_cancelled(run, monkeypatch):
    run_id = entry(run)
    runs.update(run_id, verdict="cancelled")
    monkeypatch.setenv(cluster.SUBMISSION_VAR, str(run / "cluster" / "20261206-120000"))
    assert not cluster.ended(0) and runs.entry(run_id).verdict == "cancelled"


def test_the_finish_and_worker_scripts_name_their_submission_and_only_the_finish_job_ends_it(run, monkeypatch):
    """Round 47 P1: a worker knows its submission (where its own events go); ending the entry stays the finish job's."""
    finish = cluster.script([], {}, ["heimdall", "run"], title="t: finish", submission=Path("/r/cluster/1"))
    assert f"export {cluster.SUBMISSION_VAR}=/r/cluster/1" in finish and cluster.WORKER_VAR not in finish
    workers = cluster.script([], {}, ["heimdall", "run"], title="t: workers-8", worker="workers-8", submission=Path("/r/cluster/1"))
    assert f"export {cluster.WORKER_VAR}=workers-8" in workers and f"export {cluster.SUBMISSION_VAR}=/r/cluster/1" in workers
    run_id = entry(run)
    monkeypatch.setenv(cluster.SUBMISSION_VAR, str(run / "cluster" / "20261206-120000"))
    monkeypatch.setenv(cluster.WORKER_VAR, "workers-8")
    assert not cluster.ended(0) and runs.entry(run_id).finished is None            # a worker's end ends nothing


def heimdall(run: Path, *argv: str, path: str = "") -> subprocess.CompletedProcess:
    env = {**os.environ, "PATH": f"{path}{os.pathsep}{os.environ['PATH']}" if path else os.environ["PATH"]}
    return subprocess.run([str(HEIMDALL), *argv], cwd=run.parents[3], env=env, capture_output=True, text=True, encoding="utf-8",
                          timeout=120)


def test_runs_a_submission_on_slurm_shows_its_marker_counts_and_its_logs(run, scratch):
    entry(run)
    stubs = scratch / "bin"
    stubs.mkdir()
    (stubs / "squeue").write_text("#!/bin/bash\necho '301_1|RUNNING'\n", encoding="utf-8")
    (stubs / "squeue").chmod(0o755)
    listed = heimdall(run, "runs", path=str(stubs))
    assert listed.returncode == 0, listed.stderr
    shown = listed.stdout
    assert "on Slurm" in shown and "1/2" in shown and "NULL" not in shown, shown
    assert f"logs {run}/cluster/20261206-120000/logs" in shown and "heimdall runs -s id:" in shown


def test_stop_runs_s_scancels_a_submission(run, scratch):
    run_id = entry(run)
    stubs = scratch / "bin"
    stubs.mkdir()
    (stubs / "scancel").write_text(f'#!/bin/bash\necho "$@" > {scratch}/scancel.args\n', encoding="utf-8")
    (stubs / "scancel").chmod(0o755)
    done = heimdall(run, "runs", "-s", f"id:{run_id}", path=str(stubs))
    assert done.returncode == 0, done.stdout + done.stderr
    assert (scratch / "scancel.args").read_text(encoding="utf-8").split() == ["301", "302"]
    assert runs.entry(run_id).verdict == "cancelled"


def test_log_a_job_of_a_submission_and_its_logs_folder(run):
    one = heimdall(run, "log", "P/s/01_one/cluster/20261206-120000/workers-2-301_1")
    assert one.returncode == 0 and one.stdout == "a worker's log\n", one.stderr
    latest = heimdall(run, "log", "P/s/01_one/cluster/finish")                   # the latest submission's
    assert latest.stdout == "the finish job's log\n", latest.stderr
    listed = heimdall(run, "log", "P/s/01_one/cluster")
    assert listed.stdout.split() == [str(run / "cluster" / "20261206-120000" / "logs" / n)
                                     for n in ("finish-302.log", "workers-2-301_1.log")]
    none = heimdall(run, "log", "P/s/01_one/cluster/20261206-120000/pre")
    assert none.returncode != 0 and "'pre' names no log" in none.stderr


def test_login_here_runs_the_points_on_a_login_node_with_a_note(run):
    """Audit A5: a note, once, not a refusal; a run of a later stage alone has none."""
    env = {**os.environ, "HEIMDALL_ROLE": "login"}
    said = [subprocess.run([str(HEIMDALL), "run", "P/none", "--here", *more], cwd=run.parents[3], env=env, capture_output=True,
                           text=True, encoding="utf-8", timeout=120).stderr for more in ([], ["--stages", "plot"])]
    assert said[0].count("note: this is a Slurm login node: --here runs the points on it") == 1
    assert "login node" not in said[1]
