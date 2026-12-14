"""Slurm workers (design 19 P2, round 46 P5): the mix by the cap (D4); a worker, a run of no point named that walks the
shards another does not hold (D19), its parallelism from $SLURM_CPUS_PER_TASK, ended by a pause (D18); one worker a node
(spread) from sinfo's gaps, ours left out. Every work dir is the test's own, in forge/scratch."""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import time
from pathlib import Path

import pytest

from runner import cluster, execute, launch, paths, session_plan, tools
from runner.request import RunRequest
from support import HEIMDALL

MAKE = '''#!/usr/bin/env python3
import os, sys, time
args = [a for a in sys.argv[1:] if a]
value = open(args[0]).read().split("q = ")[1].split()[0]
work = os.environ["HEIMDALL_WORK"]
with open(os.path.join(work, "made.log"), "a") as log:
    log.write(value + "\\n")
time.sleep(float(os.environ.get("MAKE_SLEEP", "0")))
open(args[-1], "w").write(value + "\\n")
'''
CAT = '''#!/usr/bin/env python3
import sys
args = sys.argv[1:]
out = args[args.index("-o") + 1]
open(out, "w").write("".join(open(p).read() for p in args if not p.startswith("-") and p != out))
'''
GEN = '''[tool]
category    = "custom"
config_file = true
status      = "none"

[card]
style = "none"

[command]
argv = ["{exe}", "{config}", "{arguments}"]

[shard]
handler = "cat"
append  = {}
'''
CAT_TOML = '''[tool]
category   = "merger"
executable = "{work}/tools/cat/cat.py"
status     = "none"

[card]
style = "none"

[command]
argv = ["{exe}", "-o", "{partial:output}", "{shards}"]
'''
ERRAND = '''[errand]
name = "s"
assignment = "P"
configuration = "one"
events = 9
threads = 1
library = false

[cfgs.one]
serial  = 1
points  = {{ q = "all", r = "all" }}
combine = ["r"]
chain   = ["make"]

[tools.make]
uses        = "gen"
executable  = "{script}"
arguments   = ["{{partial:output}}"]
consumes    = ["q", "r"]
output      = "x.txt"
cores       = {cores}

[quantities.q]
points = [{{ tag = "a", value = 1 }}, {{ tag = "b", value = 2 }}]

[quantities.r]
points = [{{ tag = "r1", value = 1 }}, {{ tag = "r2", value = 2 }}, {{ tag = "r3", value = 3 }}]
'''


@pytest.fixture
def work(scratch, monkeypatch):
    """A work dir of the test's own: a producer whose [shard] names a merger of the work dir's own."""
    root = scratch / "w"
    (root / "configs" / "P").mkdir(parents=True)
    (root / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    for name, text, script in (("gen", GEN, None), ("cat", CAT_TOML, CAT)):
        (root / "tools" / name).mkdir(parents=True)
        (root / "tools" / name / "tool.toml").write_text(text, encoding="utf-8")
        if script:
            (root / "tools" / name / "cat.py").write_text(script, encoding="utf-8")
            (root / "tools" / name / "cat.py").chmod(0o755)
    (root / "make.py").write_text(MAKE, encoding="utf-8")
    (root / "make.py").chmod(0o755)
    for var, value in (("HEIMDALL_WORK", root), ("HEIMDALL_RECORDS", root / "records"), ("HEIMDALL_CACHE", root / "cache"),
                       ("HEIMDALL_RESULTS", root / "results")):
        monkeypatch.setenv(var, str(value))
    monkeypatch.delenv("HEIMDALL_CONFIGS", raising=False)
    errand(root)
    paths.reset()
    yield root
    paths.reset()


def errand(work: Path, cores: int = 1) -> None:
    (work / "configs" / "P" / "s.toml").write_text(ERRAND.format(script=work / "make.py", cores=cores), encoding="utf-8")


def worker(work: Path, cpus: int = 1, sleep: float = 0.0, task: int | None = None,
           submission: Path | None = None) -> subprocess.Popen:
    """A worker as its script runs it: no point named, HEIMDALL_SLURM_WORKER (its label) and the CPUs Slurm gave it;
    with `task`, array task `task` of job 301 of the submission `submission`."""
    env = {**os.environ, cluster.WORKER_VAR: "workers-1", "SLURM_CPUS_PER_TASK": str(cpus), "MAKE_SLEEP": str(sleep),
           "HEIMDALL_CLUSTER_JOB": "s · one: workers-1"}
    if task is not None:
        env.update({"SLURM_JOB_ID": str(300 + task), "SLURM_ARRAY_JOB_ID": "301", "SLURM_ARRAY_TASK_ID": str(task),
                    cluster.SUBMISSION_VAR: str(submission), launch.VAR: str(submission)})     # as its script exports
    return subprocess.Popen([str(HEIMDALL), "run", "P/s", "--stages", "points", "--plain"], cwd=work, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            start_new_session=True)


def made(work: Path) -> list[str]:
    log = work / "made.log"
    return log.read_text(encoding="utf-8").split() if log.exists() else []


def plans():
    return session_plan.build_plans(RunRequest(config="P/s"), None).plans


# ── the mix (P5.1) ──────────────────────────────────────────────────────────────────────────────

HPC = {"sizes": [8, 2], "max_jobs": {"8": 4, "2": 16}}   # hpc's measured limits (19 P2 § Checks): 4 of 8, 16 of 2


def test_mix_by_the_cap_hpcs_table(work):
    every = tools.shards_of(plans())
    sizes, said = cluster.mix({**HPC, "cores": 64}, every, 100, 1)
    assert sizes == [8] * 4 + [2] * 16 and said[0].startswith("4 × 8 CPUs (8 shard(s) at once each): stopped by max_jobs")
    sizes, said = cluster.mix({**HPC, "cores": 40}, every, 100, 1)    # cores caps the CPUs asked (D4), so 4 of 2
    assert sizes == [8] * 4 + [2] * 4 and said[1].endswith("stopped by cores = 40")


def test_mix_never_more_slots_than_shards_to_run(work):
    every = tools.shards_of(plans())
    sizes, said = cluster.mix({**HPC, "cores": 64}, every, 6, 1)      # one worker of 8 holds the six
    assert sizes == [8] and said[0].endswith("stopped by the 6 shard(s) to run have their slots")
    assert said[1] == "0 × 2 CPUs (2 shard(s) at once each): stopped by the 6 shard(s) to run have their slots"


def test_mix_of_one_size_is_the_array_of_before_and_max_running_its_most(work):
    every = tools.shards_of(plans())
    assert cluster.mix({}, every, 6, 3)[0] == [3, 3]                    # 3 CPUs, a shard of 1 core: three at once each
    assert cluster.mix({"max_running": 1}, every, 6, 1)[0] == [1]      # max_running, read as max_jobs


def test_mix_warns_of_a_size_below_a_shards_cores(work):
    errand(work, cores=4)
    every = tools.shards_of(plans())
    sizes, said = cluster.mix({"sizes": [8, 2]}, every, 6, 1)
    assert sizes == [8, 8, 8]                                           # two shards of 4 a worker of 8
    assert any(line.startswith("warning: a worker of 2 CPUs is below a shard's 4 cores") for line in said)


def test_mix_said_by_plan(work):
    (work / "heimdall.toml").write_text('[work]\nname = "t"\n[slurm]\nsizes = [4, 2]\nmax_jobs = { 4 = 1 }\n'
                                        'stop_before = "10m"\ntime = "01:00:00"\n', encoding="utf-8")
    done = subprocess.run([str(HEIMDALL), "run", "--with", "slurm", "P/s", "--plan"], cwd=work, capture_output=True,
                          text=True, encoding="utf-8", env={**os.environ, "PATH": f"{work}:{os.environ['PATH']}"})
    assert done.returncode == 0, done.stdout + done.stderr
    assert "2 point(s) to run of 2, 6 shard(s)" in done.stdout
    assert "  workers: 1 × 4 CPUs (4 shard(s) at once each): stopped by max_jobs { 4 = 1 }" in done.stdout
    assert "  workers: 1 × 2 CPUs (2 shard(s) at once each): stopped by the 6 shard(s) to run have their slots" in done.stdout
    from test_cluster import printed
    assert not (work / "records" / "P").exists()                                  # a dry run writes nothing
    folder = re.search(r" → (\S+) \(not made\)", done.stdout).group(1)            # the folder a submission would make
    four = printed(done.stdout)["workers-4.sbatch"]
    assert "#SBATCH --cpus-per-task=4" in four and "#SBATCH --signal=B:USR1@600" in four and "--array" not in four
    assert f"export {cluster.WORKER_VAR}=workers-4" in four and f"export {cluster.SUBMISSION_VAR}={folder}" in four
    assert "exec " in four
    lines = [line for line in done.stdout.splitlines() if line.startswith("  sbatch")]
    assert [line.split()[-1].rsplit("/", 1)[-1] for line in lines] == ["workers-4.sbatch", "workers-2.sbatch", "finish.sbatch"]
    assert "--dependency=afterany:<workers-4>:<workers-2>" in lines[2]


@pytest.mark.parametrize("given, expected", [("30m", 1800), ("1h", 3600), ("90s", 90), ("600", 600)])
def test_stop_before_in_seconds(given, expected):
    assert cluster.seconds(given) == expected


# ── a worker (P5.2) ─────────────────────────────────────────────────────────────────────────────

def test_worker_two_share_six_shards_none_twice_each_point_merged_once(work):
    first, second = worker(work, sleep=0.5), worker(work, sleep=0.5)
    said = [p.communicate(timeout=300)[0] for p in (first, second)]
    assert (first.returncode, second.returncode) == (0, 0), said
    assert sorted(made(work)) == ["1", "1", "1", "2", "2", "2"]                    # each shard run once, by one
    assert any("running in another session" in text for text in said), said        # a held shard skipped (D19)
    for name, value in (("a", "1"), ("b", "2")):
        (record,) = (work / "records" / "P" / "s").glob(f"*/points/{name}")
        assert (record / ".complete").is_file()
        assert len((record / "attempts.jsonl").read_text(encoding="utf-8").splitlines()) == 1   # merged once
        (result,) = (work / "results" / "P" / "s").glob(f"*/points/{name}")
        assert sorted((result / "x.txt").read_text(encoding="utf-8").split()) == [value] * 3


def test_worker_each_keeps_its_own_account_in_its_launch_and_no_run_log_is_written(work):
    """Round 47 P1, design 29: a worker's account is its launch's jobs/<label>-<job>_<task>/events.jsonl, never moved or
    cut (two workers started together once moved each other's run.jsonl away); no run.jsonl is written."""
    folder = work / "records" / "P" / "s" / "01_one" / launch.FOLDER / "20261207-000000"
    (folder / "logs").mkdir(parents=True)
    first, second = worker(work, sleep=0.5, task=1, submission=folder), worker(work, sleep=0.5, task=2, submission=folder)
    said = [p.communicate(timeout=300)[0] for p in (first, second)]
    assert (first.returncode, second.returncode) == (0, 0), said
    files = launch.events_of(folder)
    assert sorted(f.parent.name for f in files) == ["workers-1-301_1", "workers-1-301_2"]
    assert all(f.name == launch.EVENTS for f in files) and not (folder / launch.OLD_EVENTS).exists()
    ended = []
    for file in files:
        events = [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines()]
        assert [e["state"] for e in events if e["k"] == "run"] == ["started", "finished"], file
        ended += [e["point"] for e in events if e["k"] == "point" and e["state"] == "done"]
    assert len([p for p in ended if "/" in p]) == 6                                  # each shard's end, in one file
    run = work / "records" / "P" / "s" / "01_one"
    assert not (run / "run.jsonl").exists() and not (run / "log").exists()


def test_worker_a_pause_ends_it_once_its_running_shards_end(work):
    running = worker(work, sleep=2.0)
    deadline = time.time() + 60
    while not made(work) and time.time() < deadline:
        time.sleep(0.1)
    running.send_signal(signal.SIGUSR1)                                             # D18: Slurm's USR1
    out = running.communicate(timeout=120)[0]
    assert running.returncode == 6, out                                             # a pause, recorded paused
    assert 1 <= len(made(work)) < 6, out
    (shard,) = [p for p in (work / "records" / "P" / "s").glob("*/points/a/shards/r1")]
    assert (shard / ".complete").is_file()                                          # the running shard ended


def test_worker_parallelism_from_slurm_cpus_not_affinity(work, monkeypatch):
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(64)), raising=False)
    monkeypatch.delenv("SLURM_CPUS_PER_TASK", raising=False)
    assert paths.usable_cores() == 64
    monkeypatch.setenv("SLURM_CPUS_PER_TASK", "8")
    assert paths.usable_cores() == 8
    assert execute.auto_parallelism(tools.shards_of(plans())) == 8
    monkeypatch.setenv(cluster.WORKER_VAR, "1")
    assert session_plan.build_plans(RunRequest(config="P/s"), None).configuration.parallelism == 8


# ── one worker a node: spread (P5.3) ────────────────────────────────────────────────────────────

SINFO = "\n".join(f"{node} {64 - free}/{free}/0/64 {state}" for node, free, state in (
    ("n1", 24, "mix"), ("n2", 23, "mix"), ("n3", 17, "mix"), ("n4", 15, "mix"), ("n5", 9, "mix"), ("n6", 9, "idle"),
    ("n7", 1, "mix"), ("n8", 30, "drain"), ("n9", 40, "mix")))           # param's gaps; n8 drained, n9 ours


def stubs(folder: Path) -> dict:
    for name, text in (("sinfo", f'#!/bin/bash\ncat <<"EOF"\n{SINFO}\nEOF\n'), ("squeue", '#!/bin/bash\necho n9\n')):
        (folder / name).write_text(text, encoding="utf-8")
        (folder / name).chmod(0o755)
    return {"PATH": f"{folder}{os.pathsep}{os.environ['PATH']}"}


def test_spread_one_worker_a_node_from_the_gaps_ours_left_out(work, scratch, monkeypatch):
    (scratch / "bin").mkdir()
    for var, value in stubs(scratch / "bin").items():
        monkeypatch.setenv(var, value)
    every = tools.shards_of(plans())
    chosen, said = cluster.spread({"sizes": [24, 8]}, 100, every)
    assert chosen == [("n1", 24), ("n2", 23), ("n3", 17), ("n4", 15), ("n5", 9), ("n6", 9)]
    assert said[0].startswith("6 worker(s), one a node, 97 CPUs") and "a snapshot" in said[1]
    assert cluster.spread({"sizes": [16, 8]}, 100, every)[0][0] == ("n1", 16)     # a gap capped at the largest size
    assert [n for n, _ in cluster.spread({"sizes": [24, 8], "cores": 50}, 100, every)[0]] == ["n1", "n2"]   # until cores


def test_spread_by_plan_a_job_a_node(work, scratch):
    (scratch / "bin").mkdir()
    env = {**os.environ, **stubs(scratch / "bin")}
    (work / "heimdall.toml").write_text('[work]\nname = "t"\n[slurm]\nspread = true\nsizes = [24, 8]\n'
                                        'time = "01:00:00"\n', encoding="utf-8")
    done = subprocess.run([str(HEIMDALL), "run", "--with", "slurm", "P/s", "--plan"], cwd=work, capture_output=True,
                          text=True, encoding="utf-8", env=env)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "workers: 1 worker(s), one a node, 24 CPUs: n1 24" in done.stdout     # six shards fit n1's 24
    from test_cluster import printed
    text = printed(done.stdout)["worker-n1.sbatch"]
    assert "#SBATCH --nodelist=n1" in text and "#SBATCH --cpus-per-task=24" in text
