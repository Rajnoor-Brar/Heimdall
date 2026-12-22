"""Where the overseer's job is kept off with `[slurm] spread` (`slurm.apart`, round 67 P0a3), over stubs of Slurm's
commands: `squeue` missing, failing or hanging excludes nothing and is said; every node of the partition is never
excluded; the user's own exclusion, however written, stays."""

from __future__ import annotations

import subprocess

import pytest

from core.execution import initiator, slurm
from core.watcher import find
from slurm_support import Staffed, calls, slurm_run, stub, stub_sbatch
from graphs import point, task

SPREAD = {"spread": True}


@pytest.fixture
def site(scratch, monkeypatch):
    """n1 … n4 in the partition, our jobs on n2 and n3."""
    stub(scratch, monkeypatch, "squeue", "echo n2; echo n3")
    stub(scratch, monkeypatch, "sinfo", "for n in 1 2 3 4; do echo n$n idle day*; done")
    stub(scratch, monkeypatch, "scontrol", "echo n8; echo n9")                 # show hostnames n[8-9]
    return scratch


def test_the_nodes_of_our_jobs_are_excluded(site):
    assert slurm.apart(SPREAD) == (("--exclude=n2,n3",), [])
    assert slurm.apart({}) == ((), [])


@pytest.mark.parametrize("how, why", [("missing", "squeue"), ("fails", "Unable to contact"), ("hangs", "timed out")])
def test_no_answer_of_squeue_excludes_nothing_and_is_said(site, monkeypatch, how, why):
    real = slurm._run

    def run(argv, timeout=60):
        if argv[0] != "squeue":
            return real(argv, timeout)
        if how == "missing":
            raise FileNotFoundError(2, "No such file or directory", "squeue")
        if how == "hangs":
            raise subprocess.TimeoutExpired(argv, timeout)
        return subprocess.CompletedProcess(argv, 1, "", "slurm_load_jobs error: Unable to contact slurm controller")
    monkeypatch.setattr(slurm, "_run", run)
    options, said = slurm.apart(SPREAD)
    assert options == () and len(said) == 1 and why in said[0]


@pytest.mark.parametrize("given", [["--exclude=n7"], ["-x n7"], ["-xn7"], ["--exclude n7"], ["--mem=1G", "-x 'n7'"],
                                   ["--mem=1G --exclude=n7"]])
def test_the_users_own_exclusion_is_merged_however_written(site, given):
    assert slurm.apart({**SPREAD, "sbatch": given}) == (("--exclude=n2,n3,n7",), [])


def test_the_overseers_own_sbatch_lines_are_the_ones_read(site):
    merged = {**SPREAD, "sbatch": ["--exclude=n7"], "overseer": {"sbatch": ["-x n[8-9]"]}}
    assert slurm.apart(merged) == (("--exclude=n2,n3,n8,n9",), [])


def test_a_list_scontrol_does_not_expand_is_kept_as_written(site, monkeypatch):
    stub(site, monkeypatch, "scontrol", "exit 1")
    assert slurm.apart({**SPREAD, "sbatch": ["-x n[8-9]"]}) == (("--exclude=n2,n3,n[8-9]",), [])


def test_an_exclusion_read_from_a_file_is_left_alone(site):
    options, said = slurm.apart({**SPREAD, "sbatch": ["--exclude=./nodes.txt"]})
    assert options == () and "nodes.txt" in said[0]


@pytest.mark.parametrize("nodes, sbatch", [("n2 n3", []), ("n2 n3 n7", ["-x n7"])])
def test_every_node_of_the_partition_is_never_excluded(site, monkeypatch, nodes, sbatch):
    """The job could never start. The user's own exclusion is in the script, and stays."""
    stub(site, monkeypatch, "sinfo", f"printf '%s mix day*\\n' {nodes}")
    options, said = slurm.apart({**SPREAD, "partition": "day", "sbatch": sbatch})
    assert options == () and "every node" in said[0]
    assert (site / "sinfo.log").read_text(encoding="utf-8").split() == ["-N", "-h", "-o", "%N", "%t", "%P", "-p", "day"]


@pytest.mark.parametrize("line", ["n4 drain day*", "n4 down* day*", "n4 idle night"])
def test_a_node_it_cannot_get_is_no_node_left(site, monkeypatch, line):
    """Down or drained, or of another partition than the default one it goes to."""
    stub(site, monkeypatch, "sinfo", f"echo 'n2 mix day*'; echo 'n3 alloc day*'; echo '{line}'")
    options, said = slurm.apart(SPREAD)
    assert options == () and "every node" in said[0]


def test_sinfo_without_an_answer_keeps_the_exclusion(site, monkeypatch):
    stub(site, monkeypatch, "sinfo", "exit 1")
    assert slurm.apart(SPREAD) == (("--exclude=n2,n3",), [])


def test_what_was_said_reaches_the_launch_its_line_and_the_overseers_alerts(scratch, monkeypatch):
    stub(scratch, monkeypatch, "squeue", "echo down >&2; exit 1")
    stub_sbatch(scratch, monkeypatch)
    slurm_run(scratch, [task("pa")], [point("pa")], merged=SPREAD, workers={4: 1})
    made = initiator.Run(aer="A/E/R", record=scratch, uuid="0f1e2d3c-4b5a", attempt=1, scheduler="slurm",
                         slurm={**SPREAD, "time": "01:00:00"}, workers={4: 1}, overseer_cpus=2)
    job = initiator.submit(made)
    assert not any("--exclude" in line for line in calls(scratch))
    (line,) = [l for l in find.attempts(scratch) if l["kind"] == "submitted"]
    assert "down" in line["not_apart"] and any("down" in note for note in made.notes)
    monkeypatch.setenv("SLURM_JOB_ID", job)
    staff = Staffed(scratch)
    alerts = [(one.crit, one.code, "down" in one.args["why"]) for one in staff.ov.alerts]
    staff.close()
    assert alerts == [(2, "overseer.not_apart", True)]
