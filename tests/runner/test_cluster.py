"""heimdall run --with slurm (V114): [slurm] in its layers, the Slurm scripts, the chain of submissions, --status and
--cancel, with stub sbatch, squeue, sacct and scancel on PATH; and heimdall run's --stages, which the jobs
are. Every test has a work dir of its own, with a custom tool that writes its config: no generator."""

from __future__ import annotations

import json
import multiprocessing
import os
import re
import subprocess
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest


from runner import cli, cli_parse, cluster, fileio, launch, paths, record, record_snapshot, session_plan, sweep, tools_point
from runner.request import RunRequest
from runner.errors import HeimdallError
from support import HEIMDALL

STUB = {
    "sbatch": '#!/bin/bash\nn=$(( $(cat "$STUBLOG.n" 2>/dev/null || echo 100) + 1 )); echo $n > "$STUBLOG.n"\n'
              'echo "sbatch $*" >> "$STUBLOG"; echo "$n"\n',
    "squeue": '#!/bin/bash\necho "squeue $*" >> "$STUBLOG"; cat "$STUBLOG.squeue" 2>/dev/null; exit 0\n',
    "sacct": '#!/bin/bash\necho "sacct $*" >> "$STUBLOG"; cat "$STUBLOG.sacct" 2>/dev/null; exit 0\n',
    "scancel": '#!/bin/bash\necho "scancel $*" >> "$STUBLOG"\n',
}
RUN = "01_three"                     # serial = 1: a points-only run writes no baseline to number by
TOOL = ('#!/usr/bin/env python3\nimport sys\nargs = [a for a in sys.argv[1:] if a]          # [config,] output\n'
        'open(args[-1], "w").write(open(args[0]).read() if len(args) > 1 else "pre\\n")\n')


def run_toml(tool: Path, *, cluster_lines: str = 'time = "00:10:00"', pre: bool = False, own: str = "") -> str:
    return f"""[errand]
name = "c"
assignment = "P"
configuration = "three"
events = 10
threads = 1

[cfgs.three]
serial = 1
points = "q"
chain = {'[{ before = ["prep"] }, "make"]' if pre else '["make"]'}
{own}

[tools.make]
uses        = "exec"
executable  = "{tool}"
arguments   = ["{{partial:output}}"]
consumes    = ["q"]
output      = "x.txt"
cores       = 3

[tools.prep]
uses        = "exec"
executable  = "{tool}"
arguments   = ["{{partial:output}}"]
output      = "y.txt"

[quantities.q]
points = [{{ tag = "a", value = 1 }}, {{ tag = "b", value = 2 }}, {{ tag = "c", value = 3 }}]

[slurm]
{cluster_lines}
"""


class Work:
    """A work dir in the test's scratch, its stubs first on PATH, and `heimdall` run in it."""

    def __init__(self, root: Path, **toml):
        self.root, self.log = root / "W", root / "stub.log"
        (self.root / "configs" / "P").mkdir(parents=True)
        (root / "bin").mkdir()
        for name, text in STUB.items():
            (root / "bin" / name).write_text(text, encoding="utf-8")
            (root / "bin" / name).chmod(0o755)
        self.tool = self.root / "make.py"
        self.tool.write_text(TOOL, encoding="utf-8")
        self.tool.chmod(0o755)
        self.heimdall_toml('[work]\nname = "t"\n')
        self.config(**toml)
        self.env = {**{k: v for k, v in os.environ.items() if k != "HEIMDALL_CONFIGS"}, "HEIMDALL_WORK": str(self.root),
                    "HEIMDALL_RECORDS": str(self.root / "records"), "HEIMDALL_CACHE": str(self.root / "cache"), "HEIMDALL_RESULTS": str(self.root / "results"),
                    "PATH": f"{root / 'bin'}{os.pathsep}{os.environ['PATH']}", "STUBLOG": str(self.log)}

    def heimdall_toml(self, text: str) -> None:
        (self.root / "heimdall.toml").write_text(text, encoding="utf-8")

    def config(self, **toml) -> None:
        (self.root / "configs" / "P" / "c.toml").write_text(run_toml(self.tool, **toml), encoding="utf-8")

    def heimdall(self, *args: str, **env) -> subprocess.CompletedProcess:
        return subprocess.run([str(HEIMDALL), *args], cwd=self.root, env={**self.env, **env}, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=300)

    def calls(self) -> list[str]:
        return self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []

    def stub(self, name: str, text: str) -> None:
        Path(f"{self.log}.{name}").write_text(text, encoding="utf-8")

    def submissions(self) -> list[Path]:
        return cluster.submissions_of(self.root / "records" / "P" / "c" / RUN)          # launches/<stamp>/ with a jobs.toml


def printed(out: str) -> dict[str, str]:
    """The scripts a dry run printed (it writes none), by their file's name: a header, then its lines indented 4."""
    found, name = {}, None
    for line in out.splitlines():
        head = re.fullmatch(r"── (\S+) \(not written\) ──", line)
        if head:
            name = head.group(1)
            found[name] = ""
        elif name is not None and line.startswith("    "):
            found[name] += line[4:] + "\n"
        else:
            name = None
    return found


@pytest.fixture
def work(scratch):
    return Work(scratch)


@pytest.fixture
def inside(work, monkeypatch):
    """The work dir as this process's, for the tests that call the runner directly."""
    for var, value in (("HEIMDALL_WORK", work.root), ("HEIMDALL_RECORDS", work.root / "records"), ("HEIMDALL_CACHE", work.root / "cache"), ("HEIMDALL_RESULTS", work.root / "results"),
                       ("HIMINBJORG", work.root.parent / "machine")):   # no machine.toml but the test's
        monkeypatch.setenv(var, str(value))
    paths.reset()
    yield work
    paths.reset()


def plans(name: str = "P/c", sets=()):
    return session_plan.build_plans(RunRequest(config=name, overrides=tuple(sets)), None)


# ── [slurm] ───────────────────────────────────────────────────────────────────────────────────

def test_an_unknown_cluster_key_is_refused_with_its_nearest(work):
    work.config(cluster_lines='tme = "00:10:00"')
    done = work.heimdall("utils", "check", "P/c")
    said = done.stdout + done.stderr                                    # heimdall utils check reports on stdout
    assert done.returncode == 2 and "unknown key 'tme'" in said and "did you mean 'time'?" in said


def test_a_cluster_value_is_one_line_of_the_script():
    """V194: a newline in an #SBATCH value or a setup line would add a line of its own to the job script."""
    from runner.config_check import check_cluster
    from runner.errors import HeimdallError
    check_cluster({"account": "lab", "setup": ["module load gcc/13", "export X=1\t# a tab is fine"]}, "[slurm]")
    for values in ({"account": "lab\nrm -rf ~"}, {"setup": ["ok", "x\r"]}, {"sbatch": ["--x=\x00"]}):
        with pytest.raises(HeimdallError, match="a control character"):
            check_cluster(values, "[slurm]")


def test_pre_and_finish_take_only_a_jobs_resources(work):
    work.config(cluster_lines='time = "00:10:00"\n[slurm.finish]\nsetup = []')
    done = work.heimdall("utils", "check", "P/c")
    assert done.returncode == 2 and "unknown key 'setup'" in done.stdout + done.stderr


def test_the_layers_lowest_first(inside):
    inside.heimdall_toml('[work]\nname = "t"\n[slurm]\naccount = "lab"\npartition = "short"\ntime = "00:05:00"\n')
    inside.config(cluster_lines='time = "00:10:00"\ncpus = 4', own='slurm = { partition = "long" }')
    merged = cluster.settings(plans(sets=['slurm.memory="2G"']).configuration)
    assert merged == {"account": "lab", "partition": "long", "time": "00:10:00", "cpus": 4, "memory": "2G"}


def test_the_machines_defaults_lie_under_the_work_dirs(inside):
    """Audit 3, phase 3.1: machine.toml's [slurm] is every work dir's on this machine; heimdall.toml's wins."""
    machine = Path(os.environ["HIMINBJORG"])
    machine.mkdir()
    (machine / "machine.toml").write_text('[slurm]\naccount = "site"\npartition = "all"\nsetup = ["module load x"]\n',
                                          encoding="utf-8")
    inside.heimdall_toml('[work]\nname = "t"\n[slurm]\npartition = "short"\ntime = "00:05:00"\n')
    inside.config(cluster_lines="cpus = 2")
    merged = cluster.settings(plans().configuration)
    assert merged == {"account": "site", "partition": "short", "setup": ["module load x"], "time": "00:05:00", "cpus": 2}
    (machine / "machine.toml").write_text('[slurm]\nacount = "site"\n', encoding="utf-8")
    with pytest.raises(HeimdallError) as caught:
        cluster.settings(plans().configuration)
    assert "machine.toml" in str(caught.value.where)


def test_an_isolated_stacks_jobs_load_it_from_the_himinbjorg(inside, monkeypatch):
    monkeypatch.setenv("HEIMDALL_STACK", "kit")
    assert cluster.loader() == Path(os.environ["HIMINBJORG"]) / "stacks" / "kit" / "gjallarhorn.sh"
    monkeypatch.delenv("HEIMDALL_STACK")
    assert cluster.loader() == paths.heimdall_root() / "gjallarhorn.sh"


def test_a_time_limit_is_required_in_some_layer(inside):
    inside.config(cluster_lines='cpus = 2')
    with pytest.raises(HeimdallError, match="needs each job's time limit"):
        cluster.settings(plans().configuration)


def test_cluster_settings_are_in_no_identity(inside):
    first = [p.identity for p in plans().every]
    inside.config(cluster_lines='time = "09:00:00"\ncpus = 12\nmax_running = 1')
    assert [p.identity for p in plans().every] == first


# ── the scripts and the submission ──────────────────────────────────────────────────────────────

def test_a_jobs_partition_is_the_shortest_that_holds_its_time_and_a_given_one_wins(work):
    """[slurm] partitions (V586): a site's table, set once; each job with no partition goes to the shortest that holds
    its own time (hpc's day stops at 1 day); a partition given in any layer wins; a time none holds is refused."""
    table = 'partitions = { day = "1-00:00:00", week = "7-00:00:00", infinite = "30-00:00:00" }'
    work.heimdall_toml(f'[work]\nname = "t"\n[slurm]\n{table}\n')
    work.config(cluster_lines='time = "2-00:00:00"\n[slurm.finish]\ntime = "01:00:00"')
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 0, done.stderr
    scripts = printed(done.stdout)
    assert "#SBATCH --partition=week" in scripts["workers-3.sbatch"]
    assert "#SBATCH --partition=day" in scripts["finish.sbatch"]
    work.config(cluster_lines='time = "2-00:00:00"\npartition = "infinite"')
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 0 and "#SBATCH --partition=infinite" in printed(done.stdout)["workers-3.sbatch"]
    work.config(cluster_lines='time = "31-00:00:00"')
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode != 0 and "no partition holds time 31-00:00:00: the longest is infinite" in done.stdout + done.stderr


def test_a_dry_run_prints_the_scripts_and_writes_and_submits_nothing(work):
    work.heimdall_toml('[work]\nname = "t"\n[slurm]\naccount = "lab"\nsetup = ["echo node"]\n')
    work.config(cluster_lines='time = "00:10:00"\nmax_running = 2')
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 0, done.stderr
    assert "dry run: nothing written, nothing submitted" in done.stdout and work.calls() == []
    assert not (work.root / "records" / "P").exists()                   # no folder, no script, no Run (the 2026-11-29 decision)
    scripts = printed(done.stdout)
    assert set(scripts) == {"workers-3.sbatch", "finish.sbatch"}         # workers, no points array (design 19 P2)
    text = scripts["workers-3.sbatch"]                                  # max_running, read as max_jobs: two workers
    for line in ("#SBATCH --array=1-2", "#SBATCH --cpus-per-task=3", "#SBATCH --time=00:10:00",
                 "#SBATCH --account=lab", "echo node", f"source {paths.heimdall_root() / 'gjallarhorn.sh'}",
                 f"export HIMINBJORG={paths.himinbjorg()}",
                 f"export HEIMDALL_WORK={work.root}", f"export {cluster.WORKER_VAR}=workers-3", "--stages points --plain"):
        assert line in text, line
    assert "--points" not in text and text.index("echo node") < text.index("source ")   # the setup lines first
    assert f"export {cluster.WORKER_VAR}" not in scripts["finish.sbatch"]
    assert "--stages combine,post,stats,plot" in scripts["finish.sbatch"]
    assert "#SBATCH --cpus-per-task=1" in scripts["finish.sbatch"]
    assert any(line.startswith("  sbatch --parsable ") and line.endswith("finish.sbatch") for line in done.stdout.splitlines())


def test_the_cpus_a_job_asks_for_say_how_they_were_reached(work):
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 0, done.stderr
    assert "  points: 3 CPUs: the busiest point's busiest group, make ⌈1 × 1 × 3 (cores = 3) × 1⌉ = 3\n" in done.stdout
    assert "  finish: 1 CPU (the finish job's default)\n" in done.stdout
    work.config(cluster_lines='time = "00:10:00"\ncpus = 4\nfinish = { cpus = 2 }')
    done = work.heimdall("run", "--with", "slurm", "P/c")
    assert done.returncode == 0, done.stderr
    assert "  points: 4 CPUs ([slurm] cpus)\n" in done.stdout and "  finish: 2 CPUs ([slurm.finish] cpus)\n" in done.stdout


def test_a_pooling_configuration_says_the_librarys_lock_once_and_one_that_does_not_never(work):
    from runner import cli
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 0, done.stderr
    assert done.stdout.count(cli.CLUSTER_LIBRARY) == 1                 # the default pools
    work.config(own="library = false")
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 0, done.stderr
    assert "flock" not in done.stdout


def test_the_points_then_the_finish_after_any(work):
    done = work.heimdall("run", "--with", "slurm", "P/c")
    assert done.returncode == 0, done.stderr
    calls = [c for c in work.calls() if c.startswith("sbatch")]
    assert len(calls) == 2 and calls[0].startswith("sbatch --parsable ") and calls[0].endswith("workers-3.sbatch")
    assert "--dependency=afterany:101 --kill-on-invalid-dep=yes" in calls[1] and calls[1].endswith("finish.sbatch")
    saved = tomllib.loads((work.submissions()[-1] / cluster.RECORD).read_text(encoding="utf-8"))
    assert saved["jobs"] == {"workers-3": "101", "finish": "102"} and "points" not in saved        # Slurm's own alone
    made = launch.read(work.submissions()[-1])                                      # the launch's (design 29 P2.1)
    assert made["scheduler"] == "slurm" and made["points"] == ["a", "b", "c"] and made["complete"] == []
    assert made["phases"] == ["points", "finish"] and made["expected"] == {"points": {"workers-3": 3}, "finish": {"finish": 1}}
    assert work.submissions()[-1].parent.name == "launches"
    scripts = [(work.submissions()[-1] / n).read_text(encoding="utf-8") for n in ("workers-3.sbatch", "finish.sbatch")]
    assert all(f"export {launch.VAR}=" in text for text in scripts)                # each job's run joins the launch


def test_a_pre_job_comes_first_and_the_points_need_it_done(work):
    work.config(pre=True)
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    calls = [c for c in work.calls() if c.startswith("sbatch")]
    assert calls[0].endswith("pre.sbatch")
    assert "--dependency=afterok:101" in calls[1] and calls[1].endswith("workers-3.sbatch")
    assert "--dependency=afterany:102" in calls[2] and calls[2].endswith("finish.sbatch")


def test_complete_points_are_not_submitted(work):
    assert work.heimdall("run", "P/c", "--points", "a,b", "--stages", "points", "--plain").returncode == 0
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 0 and "1 point(s) to run of 3" in done.stdout
    text = printed(done.stdout)["workers-3.sbatch"]
    assert "--array" not in text and "1 × 3 CPUs (1 shard(s) at once each): stopped by the 1 shard(s)" in done.stdout


def test_nothing_to_run_submits_the_finish_job_alone(work):
    assert work.heimdall("run", "P/c", "--stages", "points", "--plain").returncode == 0
    done = work.heimdall("run", "--with", "slurm", "P/c")
    assert done.returncode == 0 and "only the finish job" in done.stdout
    [call] = [c for c in work.calls() if c.startswith("sbatch")]
    assert call.endswith("finish.sbatch") and "--dependency" not in call


def test_a_second_submission_waits_for_the_first(work):
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    work.stub("squeue", "101_2|PENDING|0:00|(JobArrayTaskLimit)\n")
    done = work.heimdall("run", "--with", "slurm", "P/c")
    assert done.returncode == 2 and "still has jobs pending or running" in done.stderr and f"heimdall runs -s P/c/{RUN}" in done.stderr
    assert len(work.submissions()) == 1


def test_a_here_run_beside_a_live_submission_is_refused_unless_forced(work):
    """K7: on a login node, run --here makes the second submission's check before it writes anything; --force goes
    past it, and goes only with --here on a login node."""
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    work.stub("squeue", "101_2|RUNNING|0:10|node3\n")
    done = work.heimdall("run", "P/c", "--here", HEIMDALL_ROLE="login")
    assert done.returncode == 2 and "still has jobs pending or running" in done.stderr, done.stderr
    assert "--here would run the same points beside them" in done.stderr and "--force" in done.stderr
    assert not (work.root / "records" / "P" / "c" / RUN / "points").exists()
    assert work.heimdall("run", "P/c", "--here", "--plan", HEIMDALL_ROLE="login").returncode == 0   # a look: unchecked
    forced = work.heimdall("run", "P/c", "--here", "--force", HEIMDALL_ROLE="login")
    assert forced.returncode == 0, forced.stderr
    refused = work.heimdall("run", "P/c", "--force", HEIMDALL_ROLE="workstation")
    assert refused.returncode == 2 and "--force goes with --here on a login node" in refused.stderr
    work.stub("squeue", "")                                            # its jobs ended
    assert work.heimdall("run", "P/c", "--here", "--rerun", HEIMDALL_ROLE="login").returncode == 0


def _failing_squeue(work, said: str) -> None:
    (work.root.parent / "bin" / "squeue").write_text(f'#!/bin/bash\necho "{said}" >&2; exit 1\n', encoding="utf-8")


def test_the_guard_refuses_when_squeue_fails(work):
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    _failing_squeue(work, "slurm_load_jobs error: Socket timed out on send/recv operation")
    done = work.heimdall("run", "--with", "slurm", "P/c")
    assert done.returncode == 2 and "squeue failed: slurm_load_jobs error: Socket timed out" in done.stderr
    assert "--force" in done.stderr and len(work.submissions()) == 1


def test_the_guard_reads_an_unknown_id_as_ended(work):
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    _failing_squeue(work, "slurm_load_jobs error: Invalid job id specified")
    done = work.heimdall("run", "--with", "slurm", "P/c")
    assert done.returncode == 0, done.stderr
    assert len(work.submissions()) == 2


def test_the_guard_refuses_with_no_squeue_and_a_previous_submission(work):
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    (work.root.parent / "bin" / "squeue").unlink()
    done = work.heimdall("run", "--with", "slurm", "P/c", PATH=f"{work.root.parent / 'bin'}{os.pathsep}/usr/bin:/bin")
    assert done.returncode == 2 and "no squeue here" in done.stderr and "--force" in done.stderr, done.stderr


def test_force_submits_unchecked_and_says_so(work):
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    _failing_squeue(work, "slurm_load_jobs error: Socket timed out")
    done = work.heimdall("run", "--with", "slurm", "P/c", "--force")
    assert done.returncode == 0 and "--force: the previous submission's jobs were not checked" in done.stdout
    saved = tomllib.loads((work.submissions()[-1] / cluster.RECORD).read_text(encoding="utf-8"))
    assert saved["forced"] is True and saved["state"] == "submitted"
    first = tomllib.loads((work.submissions()[0] / cluster.RECORD).read_text(encoding="utf-8"))
    assert first["forced"] is False and first["state"] == "submitted"


def test_a_failed_sbatch_leaves_the_ids_so_far_and_state_failed(work):
    (work.root.parent / "bin" / "sbatch").write_text(
        '#!/bin/bash\nn=$(( $(cat "$STUBLOG.n" 2>/dev/null || echo 100) + 1 )); echo $n > "$STUBLOG.n"\n'
        'if [ $n -gt 101 ]; then echo "sbatch: error: Batch job submission failed" >&2; exit 1; fi\necho "$n"\n',
        encoding="utf-8")
    done = work.heimdall("run", "--with", "slurm", "P/c")
    assert done.returncode == 2 and "sbatch failed" in done.stderr
    saved = tomllib.loads((work.submissions()[-1] / cluster.RECORD).read_text(encoding="utf-8"))
    assert saved["state"] == "failed" and saved["jobs"] == {"workers-3": "101"}
    assert "scancel 101" in work.calls()


def test_no_sbatch_is_refused_unless_a_dry_run(work):
    done = work.heimdall("run", "--with", "slurm", "P/c", PATH=os.environ["PATH"])
    assert done.returncode == 2 and "no sbatch here" in done.stderr


def test_status_reads_the_markers_then_sacct_and_squeue(work):
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    assert work.heimdall("run", "P/c", "--points", "a", "--stages", "points", "--plain").returncode == 0
    work.stub("sacct", "101_2|FAILED|1:0|00:00:40\n")
    work.stub("squeue", "101_3|RUNNING|1:02|node12\n102|PENDING|0:00|(Dependency)\n")
    done = work.heimdall("runs", f"P/c/{RUN}")
    lines = _status(done)
    assert done.returncode == 0 and lines[0].endswith("(workers-3 101, finish 102)")
    assert [line.split() for line in lines[1:4]] == [["a", "complete"], ["b", "to", "run"], ["c", "to", "run"]]
    assert lines[4].split()[:4] == ["workers-3_2", "FAILED", "exit", "1:0"]
    assert lines[4].endswith("logs/workers-3-101_2.log")                   # a worker's task, not a point's
    assert lines[5].split() == ["workers-3_3", "RUNNING", "1:02", "node12"]
    assert lines[6].split() == ["finish", "PENDING", "(Dependency)"]
    assert "1 of 3 point(s) complete" in lines[7]
    assert lines[8] == "progress: 1/3 points · 10/30 events"                      # round 47 P2: each unit's events
    units = launch.recorded(work.submissions()[-1])["units"]
    assert units == {"a": 10, "b": 10, "c": 10}


def _status(done) -> list[str]:
    """A submission's status in `heimdall runs <Run>|JOB`: from its `submission` line on (a JOB's block comes first)."""
    lines = done.stdout.splitlines()
    return lines[next(n for n, line in enumerate(lines) if ": submission " in line):]


def _entry() -> dict:
    (entry,) = [json.loads(p.read_text(encoding="utf-8")) for p in Path(os.environ["HEIMDALL_RUNS"]).glob("*.json")]
    return entry


def test_run_keeps_to_running_its_slurm_side_commands_are_gone(work):
    """Round 47 P0: heimdall run starts or carries out a run; a submission is looked at, cancelled and synced by
    heimdall runs, a site probed by heimdall sites; each old flag refused naming its successor (round 50 P2.1)."""
    for flag, successor in (("--status", "heimdall runs JOB"), ("--cancel", "heimdall runs -s"), ("--sync", "heimdall runs --sync"),
                            ("--probe", "heimdall utils sites --probe")):
        done = work.heimdall("run", "--with", "slurm", "P/c", flag)
        assert done.returncode == 2 and f"run {flag} is gone (round 47): {successor}" in done.stderr, done.stderr


def test_runs_shows_a_submission_by_its_job_or_its_run(work):
    done = work.heimdall("run", "--with", "slurm", "P/c")
    assert done.returncode == 0 and f"heimdall runs P/c/{RUN}: where they are" in done.stdout, done.stdout
    work.stub("squeue", "101_3|RUNNING|1:02|node12\n")
    by_job = work.heimdall("runs", f"id:{_entry()['id']}")
    assert by_job.returncode == 0 and "on Slurm" in by_job.stdout, by_job.stdout + by_job.stderr
    assert _status(by_job)[0].endswith("(workers-3 101, finish 102)")
    by_run = work.heimdall("runs", f"P/c/{RUN}")
    assert by_run.returncode == 0 and by_run.stdout == by_job.stdout, by_run.stdout + by_run.stderr


def test_cancel_cancels_the_latest_submission(work):
    """design 29 P5.2: a first stop asks the launch (its jobs end their points cleanly), naming what it stops; a second
    scancels; --force scancels at once."""
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    asked = work.heimdall("runs", "-s", f"P/c/{RUN}")
    assert asked.returncode == 0 and "asked the submission" in asked.stdout and "again, or with --force" in asked.stdout
    assert not any(c.startswith("scancel") for c in work.calls()) and "verdict" not in _entry()
    assert launch.read(work.submissions()[-1])["asks"]["stop"]["count"] == 1
    done = work.heimdall("runs", "-s", f"P/c/{RUN}")
    assert done.returncode == 0 and work.calls()[-1] == "scancel 101 102"
    entry = _entry()
    assert entry["verdict"] == "cancelled" and entry.get("finished")              # V184
    assert work.heimdall("run", "--with", "slurm", "P/c", "--force").returncode == 0
    forced = work.heimdall("runs", "-s", f"P/c/{RUN}", "--force")
    assert forced.returncode == 0 and work.calls()[-1].startswith("scancel ") and "asked" not in forced.stdout


def _auto_serial(work) -> Path:
    """The errand with no serial: its Run is chosen by its baseline, so an edit makes a new one."""
    path = work.root / "configs" / "P" / "c.toml"
    path.write_text(path.read_text(encoding="utf-8").replace("serial = 1\n", ""), encoding="utf-8")
    return path


def _edit(config: Path) -> None:
    config.write_text(config.read_text(encoding="utf-8").replace("events = 10", "events = 20"), encoding="utf-8")


def test_dry_runs_make_no_run_so_the_next_real_run_takes_the_first_number(work):
    """Round 47 P5: a dry run of a configuration with no Run yet made one, and the real run after it took the next
    number (a real study's work dir got two such Runs); a dry run now writes nothing at all (the 2026-11-29 decision)."""
    _auto_serial(work)
    for _ in range(2):
        dry = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
        assert dry.returncode == 0 and "no recorded baseline" not in dry.stdout + dry.stderr, dry.stdout + dry.stderr
    assert not (work.root / "records" / "P").exists()
    done = work.heimdall("run", "--with", "slurm", "P/c")
    assert done.returncode == 0 and "no recorded baseline" not in done.stdout + done.stderr, done.stdout + done.stderr
    assert sorted(p.name for p in (work.root / "records" / "P" / "c").iterdir()) == [RUN]
    run = work.root / "records" / "P" / "c" / RUN
    assert not (run / tools_point.DRY).exists() and (run / "config").is_dir() and len(work.submissions()) == 1


def test_finding_a_submission_after_its_errand_changed(work):
    config = _auto_serial(work)
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    [folder] = [p.parent for p in (work.root / "records" / "P" / "c").glob(f"*/launches/*/{cluster.RECORD}")]
    _edit(config)
    done = work.heimdall("runs", str(folder.parent.parent.relative_to(work.root / "records")))
    assert done.returncode == 0, done.stderr
    assert f"submission {folder.name} (workers-3 101, finish 102)" in done.stdout and "0 of 3 point(s) complete" in done.stdout


def test_finding_a_submission_by_its_run(work):
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    done = work.heimdall("runs", f"P/c/{RUN}")
    assert done.returncode == 0 and f"P/c/{RUN} · three: submission" in done.stdout, done.stdout + done.stderr
    done = work.heimdall("runs", str(work.root / "records" / "P" / "c" / RUN / "points"))
    assert done.returncode == 0 and "(workers-3 101, finish 102)" in done.stdout, done.stdout + done.stderr


def test_finding_none_says_no_submission(work):
    done = work.heimdall("runs", f"P/c/{RUN}")
    assert done.returncode == 2 and f"no Run P/c/{RUN}" in done.stderr, done.stdout + done.stderr
    assert work.heimdall("run", "P/c", "--points", "a", "--stages", "points", "--plain").returncode == 0
    done = work.heimdall("runs", f"P/c/{RUN}")
    assert done.returncode == 2 and f"P/c/{RUN} has no Slurm submission" in done.stderr, done.stdout + done.stderr


def test_status_counts_a_marker_of_another_identity_as_not_complete(work):
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    assert work.heimdall("run", "P/c", "--points", "a,b", "--stages", "points", "--plain").returncode == 0
    (work.root / "records" / "P" / "c" / RUN / "points" / "b" / ".complete").write_text("another\n", encoding="utf-8")
    lines = _status(work.heimdall("runs", f"P/c/{RUN}"))
    assert lines[1].split() == ["a", "complete"] and lines[2].split()[0] == "b" and "complete" not in lines[2]
    assert "1 of 3 point(s) complete" in lines[-2]
    assert lines[-1] == "progress: 1/3 points · 10/30 events"                     # b's events are not counted done


def test_cancel_finds_the_submission_after_its_errand_changed(work):
    config = _auto_serial(work)
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    _edit(config)
    done = work.heimdall("runs", "-s", f"id:{_entry()['id']}", "--force")
    assert done.returncode == 0 and work.calls()[-1] == "scancel 101 102", done.stdout + done.stderr


def test_a_submission_is_one_registry_entry_and_its_jobs_none(work):
    """V184: heimdall run --with slurm records its submission (its jobs, folder, config); each job's own heimdall run, under
    HEIMDALL_CLUSTER_JOB (exported by its script), records nothing; heimdall runs shows the submission."""
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    entries = [json.loads(p.read_text(encoding="utf-8")) for p in Path(os.environ["HEIMDALL_RUNS"]).glob("*.json")]
    assert [(e["kind"], e["jobs"], e["configuration"]) for e in entries] == [("cluster", ["101", "102"], "three")]
    assert Path(entries[0]["submission"], "jobs.toml").is_file()
    folder = Path(entries[0]["submission"])
    assert all(f"export HEIMDALL_CLUSTER_JOB=" in (folder / s).read_text(encoding="utf-8")
               for s in ("workers-3.sbatch", "finish.sbatch"))
    work.stub("squeue", "101_3|RUNNING|1:02|node12\n")
    listed = work.heimdall("runs")
    assert listed.stdout.startswith("current") and "on Slurm" in listed.stdout and f"heimdall runs P/c/{RUN}" in listed.stdout


@pytest.mark.parametrize("given,expected", [("102_3", ("102", [3])), ("102_[3-5,7%2]", ("102", [3, 4, 5, 7])),
                                            ("101", ("101", None)), ("102_[2]", ("102", [2]))])
def test_array_task_ids(given, expected):
    assert cluster.tasks_of(given) == expected


# ── heimdall run --stages: what a job is ─────────────────────────────────────────────────────────────

def test_a_points_stage_runs_its_points_alone(work):
    done = work.heimdall("run", "P/c", "--points", "b", "--stages", "points", "--plain")
    assert done.returncode == 0, done.stdout + done.stderr
    base = work.root / "records" / "P" / "c" / RUN
    assert (work.root / "results" / "P" / "c" / RUN / "points" / "b" / "x.txt").exists()
    assert not (base / "points.json").exists()                          # the finish job writes it
    done = work.heimdall("run", "P/c", "--stages", "combine,post,plot", "--plain")
    assert done.returncode == 0 and "\nplot done\n" in done.stdout                 # what ran: no combine group, no post tools
    assert (base / "points.json").exists() and not (base / "points" / "a").exists()  # no point ran


def test_the_points_need_their_pre_stage(work):
    work.config(pre=True)
    done = work.heimdall("run", "P/c", "--stages", "points", "--plain")
    assert done.returncode == 2 and "the pre stage is not complete" in done.stderr
    assert work.heimdall("run", "P/c", "--stages", "pre,points", "--plain").returncode == 0


@pytest.mark.parametrize("args,message", [(("--stages", "points,plots"), "'plots' is not a stage"),
                                          (("--stages", "post", "--restat"), "this job's stages have no stats"),
                                          (("--stages", "post", "--redraw"), "this job's stages have no stats")])
def test_stages_are_named_and_alone(work, args, message):
    done = work.heimdall("run", "P/c", *args, "--plain")
    assert done.returncode == 2 and message in done.stderr


def test_a_whole_point_name_picks_that_point_alone():
    points = [SimpleNamespace(name="a", index=1), SimpleNamespace(name="a_x", index=2), SimpleNamespace(name="b_a", index=3)]
    assert [p.index for p in sweep.select_points(None, None, points, "a")] == [1]
    assert [p.index for p in sweep.select_points(None, None, points, "x")] == [2]      # a tag as before


def _write_many(target: str, text: str) -> None:
    for _ in range(200):
        fileio.write_atomic(Path(target), text)


def test_writers_on_one_file_never_rename_each_others(scratch):
    target = scratch / "points.json"
    texts = [f"{n}" * 4000 for n in range(4)]
    workers = [multiprocessing.Process(target=_write_many, args=(str(target), t)) for t in texts]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    assert all(w.exitcode == 0 for w in workers)
    assert target.read_text(encoding="utf-8") in texts and not list(scratch.glob("*.tmp"))


def test_an_image_is_refused_until_planning_runs_inside_it(work):
    sif = work.root / "stack.sif"
    sif.write_text("an image", encoding="utf-8")
    work.heimdall_toml(f'[work]\nname = "t"\n[slurm]\nsetup = ["module load apptainer"]\nimage = "{sif}"\n')
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 2 and "[slurm] image" in done.stderr and "gjallarhorn --image" in done.stderr, done.stderr
    assert work.submissions() == [] and work.calls() == []


def test_the_image_script_is_kept_for_when_planning_runs_inside_it(inside):
    sif = inside.root / "stack.sif"
    sif.write_text("an image", encoding="utf-8")
    text = cluster.script(["--time=1"], {"setup": ["module load apptainer"], "image": str(sif)},
                          ["heimdall", "run", "R", "--points", '"$point"'], title="t")
    assert "module load apptainer" in text and "source " not in text             # the image's own environment
    assert f'exec "$runtime" exec --cleanenv --bind {inside.root}' in text and f"{sif} /opt/heimdall/launch.sh heimdall run " in text


def _threads(work, value: str, quantity: tuple = ()) -> None:
    work.config()
    path = work.root / "configs" / "P" / "c.toml"
    text = path.read_text(encoding="utf-8").replace("threads = 1", f"threads = {value}")
    if quantity:
        text = text.replace('points = "q"', 'points = ["q", "threads"]') + "\n[quantities.threads]\npoints = [" + \
            ", ".join(f'{{ tag = "t{v}", value = {v} }}' for v in quantity) + "]\n"
    path.write_text(text, encoding="utf-8")


@pytest.mark.parametrize("plan", [True, False])
def test_threads_zero_is_refused_at_plan_and_at_a_submission(work, plan):
    _threads(work, "0")
    done = work.heimdall("run", "--with", "slurm", "P/c", *(["--plan"] if plan else []))
    assert done.returncode == 2 and "threads = 0 means every core" in done.stderr and "[slurm] cpus" in done.stderr
    assert work.submissions() == [] and work.calls() == []
    assert work.heimdall("run", "P/c", "--plan").returncode == 0                  # heimdall run is unchanged


def test_threads_quantity_holding_zero_is_refused(work):
    _threads(work, "1", quantity=(0, 2))
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 2 and "threads = 0" in done.stderr, done.stdout + done.stderr


def test_threads_two_is_submitted(work):
    _threads(work, "2", quantity=(1, 2))
    done = work.heimdall("run", "--with", "slurm", "P/c")
    assert done.returncode == 0, done.stdout + done.stderr


# ── a look: --stages plot, or [errand] stages = ["plot"], alike ──────────────────────────────────────────────

@pytest.mark.parametrize("how", ["flag", "key"])
def test_the_plot_stage_alone_is_a_look_by_the_flag_or_the_key(work, how):
    assert work.heimdall("run", "P/c", "--stages", "points", "--plain").returncode == 0
    config = work.root / "configs" / "P" / "c.toml"
    if how == "key":
        config.write_text(config.read_text(encoding="utf-8").replace("threads = 1\n", 'threads = 1\nstages = ["plot"]\n', 1),
                          encoding="utf-8")
    flag = ["--stages", "plot"] if how == "flag" else []
    snapshot = work.root / "records" / "P" / "c" / RUN / "config" / record_snapshot.SNAPSHOT
    before, known = snapshot.stat().st_mtime_ns, len(registry())
    done = work.heimdall("run", "P/c", *flag, "--detach")
    assert done.returncode == 2 and "the plot stage alone run nothing" in done.stderr, done.stderr
    done = work.heimdall("run", "P/c", *flag, "--queued-to", "1")
    assert done.returncode == 2 and "the plot stage alone run nothing" in done.stderr, done.stderr
    done = work.heimdall("run", "P/c", *flag, "--plain")
    assert done.returncode in (0, 1), done.stdout + done.stderr
    assert len(registry()) == known and snapshot.stat().st_mtime_ns == before          # no job, no snapshot rewritten


# ── a submission configured, then accepted: its jobs execute the Run as configured ──────────────────────

def registry() -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in Path(os.environ["HEIMDALL_RUNS"]).glob("*.json")
            if not p.name.endswith(".control.json")]


def test_a_dry_run_configures_and_writes_no_config_and_no_entry(work):
    known = len(registry())
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 0 and "configuring P/c · three: 3 point(s)" in done.stdout, done.stdout + done.stderr
    assert not (work.root / "records" / "P" / "c" / RUN / "config").exists() and len(registry()) == known


def test_a_refused_submission_writes_no_config_and_no_entry(work):
    known = len(registry())
    done = work.heimdall("run", "--with", "slurm", "P/c", PATH=os.environ["PATH"])                   # no sbatch: refused first
    assert done.returncode == 2 and "no sbatch here" in done.stderr
    assert not (work.root / "records" / "P" / "c" / RUN / "config").exists() and len(registry()) == known


def test_a_submission_is_accepted_and_its_jobs_run_the_run_as_configured(work):
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    run = work.root / "records" / "P" / "c" / RUN
    (entry,) = [e for e in registry() if e.get("submission", "").startswith(str(run))]
    assert entry["kind"] == "cluster" and entry["records"] == [str(run)] and entry["jobs"] == ["101", "102"]
    assert (run / "config" / record_snapshot.SNAPSHOT).is_file()                                 # written at acceptance
    [folder] = work.submissions()
    assert f"run {run} --as-configured --stages points --plain" in (folder / "workers-3.sbatch").read_text(encoding="utf-8")
    config = work.root / "configs" / "P" / "c.toml"
    config.write_text(config.read_text(encoding="utf-8").replace("values = [1, 2, 3]", "values = [1, 222, 3]"),
                      encoding="utf-8")                                               # edited after the submission
    done = work.heimdall("run", str(run), "--as-configured", "--points", "b", "--stages", "points", "--plain")
    assert done.returncode == 0, done.stdout + done.stderr
    made = (work.root / "results" / "P" / "c" / RUN / "points" / "b" / "x.txt").read_text(encoding="utf-8")
    assert "222" not in made and "2" in made, made                                    # the value submitted
    with pytest.raises(HeimdallError, match="name the Run"):
        cli.opened(cli_parse.parse(["run", "P/c"]), as_configured=True)


# ── run --with slurm, [run] with, and the old names (round 46 P1.2, design 19 D10, D11) ───────────────────────────

def test_heimdall_cluster_is_refused_naming_run_with_slurm(work):
    done = work.heimdall("cluster", "P/c", "--plan")
    assert done.returncode == 2 and "heimdall cluster is heimdall run … --with slurm now" in done.stderr
    assert work.calls() == []


def test_the_old_cluster_table_is_refused_naming_slurm(work):
    work.heimdall_toml('[work]\nname = "t"\n[cluster]\naccount = "lab"\n')
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 2 and "[cluster] is now [slurm]" in done.stderr
    work.heimdall_toml('[work]\nname = "t"\n[slurm]\naccount = "lab"\n')
    (work.root / "configs" / "P" / "c.toml").write_text(run_toml(work.tool).replace("[slurm]", "[cluster]"), encoding="utf-8")
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 2 and "[cluster] is now [slurm]" in done.stderr and work.calls() == []


@pytest.mark.parametrize("where", ["errand", "heimdall.toml"])
def test_scheduler_is_refused_naming_the_slurm_table(work, where):
    if where == "errand":
        work.config(cluster_lines='time = "00:10:00"\nscheduler = "slurm"')
    else:
        work.heimdall_toml('[work]\nname = "t"\n[slurm]\nscheduler = "slurm"\n')
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 2 and "[slurm] scheduler is gone" in done.stderr


def test_run_with_in_heimdall_toml_sends_a_run_to_slurm_and_here_keeps_it(work):
    work.heimdall_toml('[work]\nname = "t"\n[run]\nwith = "slurm"\n')
    done = work.heimdall("run", "P/c")
    assert done.returncode == 0, done.stderr
    assert "[run] with is slurm" in done.stderr and any(c.startswith("sbatch") for c in work.calls())
    assert work.heimdall("run", "P/c", "--plan").returncode == 0                   # a look stays here
    assert len(work.submissions()) == 1
    work.heimdall_toml('[work]\nname = "t"\n[run]\nwith = "sometimes"\n')
    assert "one of direct, slurm" in work.heimdall("run", "P/c").stderr


@pytest.mark.parametrize("argv, message", [
    (["P/c", "--force"], "--force goes with --here on a login node, or with slurm"),
    (["P/c", "--with", "slurm", "--here"], "say opposite things"),
    (["P/c", "--with", "slurm", "--detach"], "takes no --detach"),
    (["--with", "slurm"], "needs an errand file"),
    ([], "heimdall run needs an errand file"),
])
def test_what_run_with_slurm_refuses(work, argv, message):
    done = work.heimdall("run", *argv)
    assert done.returncode == 2 and message in done.stderr, done.stderr


def test_a_scripts_paths_are_real_so_a_node_without_the_login_nodes_links_finds_them(tmp_path, monkeypatch):
    """A node may mount only the real path (no /home/<user> link to it): Himinbjorg, the loader and each root
    variable are written resolved, as the work dir is."""
    real, link = tmp_path / "real", tmp_path / "link"
    (real / "machine" / "stacks" / "kit").mkdir(parents=True)
    (real / "records").mkdir()
    link.symlink_to(real)
    monkeypatch.setenv("HIMINBJORG", str(link / "machine"))
    monkeypatch.setenv("HEIMDALL_RECORDS", str(link / "records"))
    monkeypatch.setenv(cluster.STACK_VAR, "kit")
    monkeypatch.setattr(cluster, "work_root", lambda: real)
    text = cluster.script([], {}, ["heimdall", "run", "x"], title="t")
    assert f"export HIMINBJORG={real / 'machine'}\n" in text
    assert f"source {real / 'machine' / 'stacks' / 'kit' / 'gjallarhorn.sh'}\n" in text
    assert f"export HEIMDALL_RECORDS={real / 'records'}\n" in text and str(link) not in text
