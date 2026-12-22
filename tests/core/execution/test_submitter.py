"""What a Slurm launch submits (round 63 P7a; design 31 · 01 § The initiator 7, § The overseer's stages and foremen,
§ Failure modes). The overseer is round 62's, over a synthetic `work.db` whose launch is a Slurm one, its clock a
test's; `sbatch` is a stub first on `PATH` that records its argv and prints a job id, or fails as a site's limit
would. A turn submits in a thread and never waits for it: a test runs turns until the answer is in, with a deadline.

- foremen once `pre` is done, `min(max_jobs, ⌈work ÷ a job's workers⌉)` of them, each a `staff` row `submitted`
  with its job; none once no work for foremen remains;
- a stage foreman for a run-level task that does not fit `f00`;
- a failed `sbatch` tried again at 1, 4 and 16 minutes, then a Failure `slurm.submit` of that size;
- the initiator's step 7: the overseer's script submitted and its `submitted` line, a failure closing the attempt."""

from __future__ import annotations

import json
import os

import pytest

from graphs import sharded, task, point
from slurm_support import Staffed, calls, ran, slurm_run, stub_sbatch


def test_foremen_are_submitted_once_pre_is_done_by_the_mix(scratch, monkeypatch):
    stub_sbatch(scratch, monkeypatch)
    tasks = [task("setup", stage="pre", place="overseer")] + [task(f"p{i}", needs=["setup"]) for i in range(5)]
    slurm_run(scratch, tasks, [point(f"p{i}") for i in range(5)], merged={"max_jobs": 2, "replace": 3},
              workers={4: 2})
    staff = Staffed(scratch)

    async def go(s):
        s.ov.tend()
        assert calls(scratch) == [] and s.rows() == []                 # pre is not done
        s.ov.conn.execute("UPDATE tasks SET state = 'done' WHERE stage = 'pre'")
        s.ov.conn.execute("UPDATE tasks SET state = 'ready' WHERE stage = 'points'")
        await s.until(lambda: all(r[4] for r in s.rows()) and len(s.rows()) == 2)
        assert [(r[0], r[1], r[2], r[3], r[5]) for r in s.rows()] == [("f01", "foreman", 4, "submitted", 2),
                                                                         ("f02", "foreman", 4, "submitted", 2)]
        assert sorted(r[4] for r in s.rows()) == ["1000", "1001"]
        made = sorted(calls(scratch))
        assert made == sorted(f"--parsable {scratch / 'run' / 'foreman.4.sbatch'} --who {w}" for w in ("f01", "f02"))
        s.ov.tend()
        assert len(calls(scratch)) == 2                                # max_jobs = 2: no third
    ran(go, staff)


def test_a_waiting_spare_asks_for_no_foreman(scratch, monkeypatch):
    """Two needed shards, their merge and two spares, a worker a job: three jobs, not five; a spare that steps in is
    work as the others."""
    stub_sbatch(scratch, monkeypatch)
    shards, pc = sharded("pc", 4, 2)
    slurm_run(scratch, shards, [pc], merged={"max_jobs": 9}, workers={1: 1})
    staff = Staffed(scratch)

    async def go(s):
        await s.until(lambda: len(s.rows()) == 3 and all(r[4] for r in s.rows()))
        s.ov.tend()
        assert len(s.rows()) == 3
        s.ov.conn.execute("UPDATE tasks SET spare = 0 WHERE name = 'pc/shards/s3'")
        await s.until(lambda: len(s.rows()) == 4)
    ran(go, staff)


def test_nothing_is_submitted_once_no_work_for_foremen_remains(scratch, monkeypatch):
    stub_sbatch(scratch, monkeypatch)
    slurm_run(scratch, [task("pa")], [point("pa")], merged={}, workers={4: 2})
    staff = Staffed(scratch)

    async def go(s):
        s.ov.conn.execute("UPDATE tasks SET state = 'done'")
        s.ov.tend()
        assert calls(scratch) == [] and s.rows() == []
    ran(go, staff)


def test_a_run_level_task_that_does_not_fit_f00_gets_its_stage_foreman(scratch, monkeypatch):
    stub_sbatch(scratch, monkeypatch)
    slurm_run(scratch, [task("post", stage="post", place="stage", cores=8)], [], merged={}, workers={4: 2},
              stages=("post",))
    staff = Staffed(scratch)

    async def go(s):
        await s.until(lambda: s.rows() and s.rows()[0][4])
        assert [(r[0], r[1], r[2], r[3]) for r in s.rows()] == [("f01", "stage", 8, "submitted")]
        assert calls(scratch) == [f"--parsable {scratch / 'run' / 'stage.post.sbatch'} --who f01"]
        s.ov.tend()
        assert len(calls(scratch)) == 1                                # one a stage
    ran(go, staff)


def test_a_failed_sbatch_is_tried_again_at_1_4_16_minutes_then_fails_its_size(scratch, monkeypatch):
    scratch = scratch / ("long-record-" + "x" * 100)
    scratch.mkdir()
    stub_sbatch(scratch, monkeypatch)
    (scratch / "sbatch.fail").write_text("9\n", encoding="utf-8")
    slurm_run(scratch, [task("pa")], [point("pa")], merged={"max_jobs": 1}, workers={4: 2})
    staff = Staffed(scratch)

    async def go(s):
        sub = s.ov.submitter
        job = None
        for tries, wait in ((1, 60.0), (2, 240.0), (3, 960.0)):
            await s.until(lambda: sub.jobs and not next(iter(sub.jobs.values())).busy
                          and next(iter(sub.jobs.values())).tries == tries)
            job = next(iter(sub.jobs.values()))
            assert job.next_at == s.mono.t + wait
            s.ov.tend()
            assert job.tries == tries                                  # not before its wait
            s.mono.t += wait
        await s.until(lambda: job.tries == 4 and not job.busy)
        assert 4 in sub.given_up
        assert s.rows()[0][3] == "failed" and "QOSMaxSubmitJobPerUserLimit" in s.ov.conn.execute(
            "SELECT reason FROM staff WHERE staff = 'f01'").fetchone()[0]
        s.mono.t += 10_000
        s.ov.tend()
        assert len(sub.jobs) == 1                                      # no new foreman of a size given up
    ran(go, staff)
    (scratch / "sbatch.fail").unlink()


# ── the initiator's step 7 ──────────────────────────────────────────────────────────────────────────────────

from core.execution import initiator  # noqa: E402
from core.primitives import paths  # noqa: E402
from core.primitives.errors import HeimdallError  # noqa: E402
from core.tools.request import RunRequest  # noqa: E402
from helpers import trees  # noqa: E402,F401  (a fixture)


SIZE = max(4, os.cpu_count() or 1)                    # threads = 0: a shard takes every core (Q2 a)


def _launch(monkeypatch, scratch):
    bin_ = scratch / "bin"
    bin_.mkdir(exist_ok=True)
    (bin_ / "squeue").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (bin_ / "squeue").chmod(0o755)
    paths.forget_work()
    return initiator.initiate(RunRequest(config="Demo/seed_sweep", configuration="default"), "default",
                              argv=["run", "Demo/seed_sweep", "default", "--with", "slurm"], scheduler="slurm",
                              slurm={"time": "02:00:00", "sizes": [SIZE]}, sleep=lambda s: None)


def _lines(run) -> list[dict]:
    return [json.loads(line) for line in
            (run.record / "logs" / "attempts.jsonl").read_text(encoding="utf-8").splitlines()]


@pytest.mark.usefixtures("trees")
def test_step_7_submits_the_overseer_and_says_so(work_built, monkeypatch, scratch):
    stub_sbatch(scratch, monkeypatch)
    run = _launch(monkeypatch, scratch)
    job = initiator.start(run)
    assert job == "1000"
    assert calls(scratch) == [f"--parsable {run.record / 'run' / 'overseer.sbatch'}"]
    run.slurm = {**run.slurm, "spread": True}
    (scratch / "bin" / "squeue").write_text("#!/bin/sh\necho n7\n", encoding="utf-8")
    initiator.start(run)
    assert calls(scratch)[1] == f"--parsable --exclude=n7 {run.record / 'run' / 'overseer.sbatch'}"
    last = _lines(run)[-1]
    assert last["kind"] == "submitted" and last["overseer"]["job"] == "1001"
    assert (run.record / "run" / f"foreman.{SIZE}.sbatch").is_file()


@pytest.mark.usefixtures("trees")
def test_a_failed_sbatch_of_the_overseer_closes_the_attempt_failed(work_built, monkeypatch, scratch):
    stub_sbatch(scratch, monkeypatch)
    (scratch / "sbatch.fail").write_text("1\n", encoding="utf-8")
    run = _launch(monkeypatch, scratch)
    with pytest.raises(HeimdallError, match="QOSMaxSubmitJobPerUserLimit"):
        initiator.start(run)
    last = _lines(run)[-1]
    assert (last["kind"], last["verdict"], last["failure"]["code"]) == ("end", "failed", "slurm.submit")
    assert "QOSMaxSubmitJobPerUserLimit" in last["failure"]["stderr"]
