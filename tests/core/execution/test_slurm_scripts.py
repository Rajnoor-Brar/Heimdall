"""The job scripts of a Slurm launch (round 63 P7a; design 31 · 01 § The initiator 6–7): `slurm.write_scripts` for
three settings, each script equal to its fixture in `fixtures/slurm/<setting>/`, with this machine's paths written
as `<HEIMDALL>`, `<HIMINBJORG>`, `<WORK>`, `<RECORD>` and `<SCRATCH>`. The copied sizing rules (`mix`, `max_jobs`,
`seconds`, `spread`) and the planning refusal of a task larger than every size (Q2 a).

`HEIMDALL_WRITE_FIXTURES=1` writes the fixtures from the code; they are then read, by a person, before they are
committed."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from core.execution import slurm
from core.primitives import paths
from core.primitives.errors import HeimdallError
from graphs import task
from slurm_support import stub

FIXTURES = Path(__file__).parent / "fixtures" / "slurm"
RUN_ID = "0f1e2d3c-4b5a-4968-8776-655443322110"
AER = "Demo/jets/single"

SETTINGS = {
    "sizes-unset": dict(merged={"time": "02:00:00", "partition": "day"}, workers={2: 1}, overseer_cpus=1,
                        stage_cpus={}),
    "two-sizes": dict(merged={"time": "04:00:00", "partition": "day", "account": "gen", "sizes": [4, 8],
                              "max_jobs": {"8": 2, "4": 3}, "stop_before": "30m", "setup": ["module load gcc"],
                              "overseer": {"cpus": 2, "time": "1-00:00:00", "stop_before": "10m"}, "pre": {"cpus": 4},
                              "finish": {"time": "01:00:00"}},
                      workers={4: 3, 8: 6}, overseer_cpus=2, stage_cpus={"pre": 4, "post": 2}),
    "spread": dict(merged={"time": "02:00:00", "sizes": [8], "spread": True, "cores": 32}, workers={8: 5},
                   overseer_cpus=1, stage_cpus={}),
}


def normalised(text: str, record: Path, scratch: Path) -> str:
    pairs = [(slurm.real(record), "<RECORD>"), (str(record), "<RECORD>"),
             (slurm.real(paths.heimdall_root()), "<HEIMDALL>"), (slurm.real(paths.himinbjorg()), "<HIMINBJORG>"),
             (str(paths.work_root()), "<WORK>"), (slurm.real(scratch), "<SCRATCH>"), (str(scratch), "<SCRATCH>")]
    for real, name in sorted(pairs, key=lambda p: -len(p[0])):
        text = text.replace(real, name)
    return text


@pytest.mark.parametrize("setting", sorted(SETTINGS))
def test_each_script_equals_its_fixture(setting, scratch, monkeypatch):
    for var in slurm.ROOTS:                            # the tests' own roots: a user's shell sets none of them
        monkeypatch.delenv(var, raising=False)
    record = scratch / "record"
    given = SETTINGS[setting]
    made = slurm.write_scripts(record, AER, RUN_ID, 1, given["merged"], given["workers"],
                               overseer_cpus=given["overseer_cpus"], stage_cpus=given["stage_cpus"],
                               runs={"lease": 60})
    written = sorted(p for p in (record / "run").iterdir() if p.suffix == ".sbatch")
    assert [p.name for p in written] == sorted(
        ["overseer.sbatch", *(f"foreman.{s}.sbatch" for s in given["workers"]),
         *(f"stage.{s}.sbatch" for s in given["stage_cpus"])])
    assert made.overseer == record / "run" / "overseer.sbatch"
    folder = FIXTURES / setting
    if os.environ.get("HEIMDALL_WRITE_FIXTURES") == "1":
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        for path in written:
            (folder / path.name).write_text(normalised(path.read_text(encoding="utf-8"), record, scratch),
                                            encoding="utf-8")
    assert sorted(p.name for p in folder.iterdir()) == [p.name for p in written]
    for path in written:
        actual = normalised(path.read_text(encoding="utf-8"), record, scratch)
        assert "<HEIMDALL>/framework/bin/heimdall staff " in actual
        assert actual == (folder / path.name).read_text(encoding="utf-8"), path.name


def test_the_overseer_is_a_singleton_that_slurm_requeues(scratch):
    given = SETTINGS["two-sizes"]
    made = slurm.write_scripts(scratch, AER, RUN_ID, 3, given["merged"], given["workers"], overseer_cpus=2,
                               stage_cpus={})
    text = made.overseer.read_text(encoding="utf-8")
    for line in ("#SBATCH --job-name=heimdall-0f1e2d3c", "#SBATCH --dependency=singleton", "#SBATCH --requeue",
                 "#SBATCH --cpus-per-task=2", "#SBATCH --time=1-00:00:00"):
        assert line in text.splitlines(), line
    assert " staff overseer Demo/jets/single --attempt 3 " in text
    assert "#SBATCH --signal=B:USR1@600" in text                       # its own stop_before, not the foremen's 30m


def test_a_foreman_has_its_size_its_workers_and_the_walltime_signal(scratch):
    given = SETTINGS["two-sizes"]
    made = slurm.write_scripts(scratch, AER, RUN_ID, 1, given["merged"], given["workers"], overseer_cpus=2,
                               stage_cpus={})
    text = made.foremen[8].read_text(encoding="utf-8")
    lines = text.splitlines()
    assert "#SBATCH --cpus-per-task=8" in lines and "#SBATCH --signal=B:USR1@1800" in lines
    assert "#SBATCH --dependency=singleton" not in lines
    last = lines[-1]
    assert last.startswith("exec ") and '--job "$SLURM_JOB_ID" --cores 8 --slots 6 ' in last
    assert last.endswith('--stop-before 1800 "$@"')
    assert "module load gcc" in lines


def test_mix_fills_the_largest_size_first_to_its_cap():
    merged = {"max_jobs": {"8": 2, "4": 3}}
    chosen, lines = slurm.mix(merged, {4: 3, 8: 6}, 100)
    assert chosen == [8, 8, 4, 4, 4]
    assert lines[0].startswith("2 × 8 CPUs (6 worker(s) each): stopped by max_jobs { 8 = 2 }")
    chosen, _ = slurm.mix({"max_jobs": 2}, {4: 3, 8: 6}, 100)
    assert chosen == [8, 8]
    chosen, _ = slurm.mix({}, {4: 3, 8: 6}, 7)                         # never more workers than tasks to run
    assert chosen == [8, 8]
    chosen, _ = slurm.mix({"cores": 20}, {4: 3, 8: 6}, 100)
    assert chosen == [8, 8, 4]


def test_max_running_is_read_as_max_jobs():
    assert slurm.max_jobs({"max_running": 4}) == (4, {})
    assert slurm.max_jobs({"max_jobs": {"8": 1}}) == (0, {8: 1})


@pytest.mark.parametrize("text, seconds", [("30m", 1800), ("1h", 3600), ("90s", 90), ("600", 600)])
def test_stop_before_in_seconds(text, seconds):
    assert slurm.seconds(text) == seconds


def test_stop_before_that_is_no_duration_is_refused():
    with pytest.raises(HeimdallError, match="no duration"):
        slurm.seconds("soon")


@pytest.mark.parametrize("merged, options", [
    ({"spread": True}, ("--exclude=n2,n4,n5",)),
    ({"spread": True, "sbatch": ["--exclude=n7,n2", "--mem=1G"]}, ("--exclude=n2,n4,n5,n7",)),   # one --exclude counts
    ({}, ())])
def test_with_spread_the_overseer_too_keeps_off_the_nodes_of_our_jobs(scratch, monkeypatch, merged, options):
    """A site that cleans a user's jobs on a node together, as one ends, would end the Run with it."""
    stub(scratch, monkeypatch, "squeue", "echo n2; echo 'n[4-5]'; echo")
    stub(scratch, monkeypatch, "scontrol", "echo n4; echo n5")                   # show hostnames n[4-5]
    stub(scratch, monkeypatch, "sinfo", "for n in 1 2 4 5 7; do echo n$n idle day*; done")
    assert slurm.apart(merged) == (options, [])


def test_spread_places_one_foreman_a_node_by_its_gap(scratch, monkeypatch):
    bin_ = scratch / "bin"
    bin_.mkdir()
    for name, text in (("sinfo", 'printf "n1 0/12/0/12 idle\\nn2 4/4/0/8 mix\\nn3 0/16/0/16 idle\\n'
                                 'n4 8/0/0/8 alloc\\nn5 0/3/0/3 idle\\n"\n'),
                       ("squeue", 'echo "n3"\n')):
        (bin_ / name).write_text("#!/bin/bash\n" + text, encoding="utf-8")
        (bin_ / name).chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}{os.environ['PATH']}")
    placed, lines = slurm.spread({"sizes": [4, 8]}, 100, {4: 3, 8: 6})
    assert placed == [("n1", 8), ("n2", 4)]                           # n3 holds ours, n4 is full, n5's gap too small
    assert lines[0].startswith("2 foreman job(s), one a node, 12 CPUs")
    placed, _ = slurm.spread({"sizes": [4, 8]}, 5, {4: 3, 8: 6})       # n1's 6 workers hold the 5 tasks
    assert placed == [("n1", 8)]


def test_a_task_larger_than_every_size_is_refused_at_planning():
    with pytest.raises(HeimdallError) as caught:
        slurm.refuse_too_large([task("pa", cores=1), task("big", cores=16)], [4, 8])
    assert "big needs 16 cores" in str(caught.value) and "[4, 8]" in str(caught.value)
    slurm.refuse_too_large([task("post", stage="post", cores=16, place="stage")], [4, 8])   # a stage's own job


def test_a_root_set_where_the_run_is_launched_is_carried_into_its_jobs(scratch, monkeypatch):
    for var in slurm.ROOTS:
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "elsewhere"))
    given = SETTINGS["sizes-unset"]
    made = slurm.write_scripts(scratch, AER, RUN_ID, 1, given["merged"], given["workers"], overseer_cpus=1,
                               stage_cpus={})
    lines = made.overseer.read_text(encoding="utf-8").splitlines()
    assert f"export HEIMDALL_RECORDS={slurm.real(scratch / 'elsewhere')}" in lines
    assert not any(line.startswith("export HEIMDALL_CACHE") for line in lines)
