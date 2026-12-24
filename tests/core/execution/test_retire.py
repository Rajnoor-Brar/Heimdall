"""A foreman job that gets no node (round 66 P1h). The overseer runs over a synthetic `work.db` whose launch is a Slurm
one; `sbatch`, `squeue`, `sacct`, `scancel` and `sinfo` are stubs first on `PATH`, answering what a test wrote.

- one `squeue` for every pending job, at most once a minute; a pending job that ended before it started is lost and
  replaced;
- retired at once: more foremen than the work left wants, a job Slurm says can never start, a pinned job whose node is
  taken while another is idle;
- retired after `[slurm] retire_after`, only while another foreman is up, its size open again once none is;
- `scancel --state=PENDING`; `gone` only at Slurm's word; one that says Hello first is kept."""

from __future__ import annotations

import asyncio
import pytest

from core.execution import slurm, wire, workdb
from core.watcher import view
from graphs import sharded, task, point
from slurm_support import Staffed, logged, ran, slurm_run, stub, stub_sbatch
from test_slurm_faults import Peers

MINUTE = 60_000


class Said:
    """What the stubbed Slurm answers."""

    def __init__(self, scratch):
        self.scratch = scratch
        self.queue()

    def queue(self, **jobs) -> None:
        """`squeue`'s answer: job=(state, reason[, start])."""
        lines = [f"{job[1:]}|{s[0]}|{s[1]}|{s[2] if len(s) > 2 else 'N/A'}" for job, s in jobs.items()]
        (self.scratch / "squeue.out").write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")

    def ended(self, job: str, state: str = "CANCELLED by 1000") -> None:
        (self.scratch / f"sacct.{job}").write_text(f"{state}|0:0|None\n", encoding="utf-8")


def planted(scratch, monkeypatch, tasks, points, foremen, *, merged=None, workers=None, **settings):
    """The foremen a predecessor submitted: (who, size, job, state, minutes since)."""
    stub_sbatch(scratch, monkeypatch)
    stub(scratch, monkeypatch, "squeue", f"cat {scratch}/squeue.out")
    stub(scratch, monkeypatch, "sacct", f'while [ "$1" != -j ]; do shift; done; cat {scratch}/sacct.$2 2>/dev/null; exit 0')
    stub(scratch, monkeypatch, "scancel", "exit 0")
    slurm_run(scratch, tasks, points, merged={"replace": 3, **(merged or {})}, workers=workers or {4: 1},
              stages=("post",))
    from slurm_support import T0
    conn = workdb.open_db(scratch / "live" / "work.db")
    for who, size, job, state, ago in foremen:
        conn.execute("INSERT INTO staff(staff, launch, kind, size, state, submitted, job, slots, last_heard, host) "
                     "VALUES (?, 1, 'foreman', ?, ?, ?, ?, 1, ?, ?)",
                     (who, size, state, T0 - ago * MINUTE, job, T0 if state == "up" else None,
                      "n0" if state == "up" else None))
    conn.close()
    staff = Staffed(scratch, **{"lost_after": 1e6, "lease": 1e6, **settings})
    staff.logs = []
    real = staff.ov.log.log

    def log(crit, code, **args):
        staff.logs.append((code, args))
        return real(crit, code, **args)
    staff.ov.log.log = log
    return staff, Said(scratch)


def plain(n: int):
    return [task(f"p{i}") for i in range(n)], [point(f"p{i}") for i in range(n)]


def states(s) -> dict:
    return dict(s.ov.conn.execute("SELECT staff, state FROM staff WHERE kind != 'overseer'").fetchall())


def cancelled(scratch) -> list[str]:
    return logged(scratch, "scancel")


async def polled(s, scratch, more: int = 1) -> None:
    """`squeue` asked `more` times more and its answer read."""
    was = len(logged(scratch, "squeue"))
    s.mono.t += 61 if was else 0
    await s.until(lambda: len(logged(scratch, "squeue")) >= was + more and not s.ov.submitter.queueing)


def test_one_squeue_for_every_pending_job_once_a_minute(scratch, monkeypatch):
    staff, said = planted(scratch, monkeypatch, *plain(3), [("f01", 4, "5001", "submitted", 1),
                                                              ("f02", 4, "5002", "submitted", 1),
                                                              ("f03", 4, "5003", "submitted", 1)])
    said.queue(j5001=("PENDING", "Priority"), j5002=("PENDING", "Resources"), j5003=("RUNNING", "None"))

    async def go(s):
        await polled(s, scratch)
        for _ in range(5):
            s.ov.tend()
        assert len(logged(scratch, "squeue")) == 1 and "5001,5002,5003" in logged(scratch, "squeue")[0]
        rows = dict((w, (a, b)) for w, a, b in s.ov.conn.execute("SELECT staff, slurm, reason FROM staff WHERE kind = 'foreman'"))
        assert rows["f01"] == ("PENDING", "Priority") and rows["f03"][0] == "RUNNING"
        assert cancelled(scratch) == [] and logged(scratch, "sacct") == []
        s.clock.t += 11 * MINUTE
        first = s.ov.snapshot().foremen[0]
        assert view.foreman_view(first, None, None, 60.0, "f01").said == "pending 12 min (Priority)"
    ran(go, staff)


def test_a_job_cancelled_while_pending_is_lost_and_replaced(scratch, monkeypatch):
    staff, said = planted(scratch, monkeypatch, *plain(1), [("f01", 4, "5001", "submitted", 1)])
    said.ended("5001")

    async def go(s):
        await s.until(lambda: states(s).get("f02") == "submitted")
        assert states(s)["f01"] == "lost" and s.ov.submitter.lost == {4: 1}
    ran(go, staff)


# ── not needed ──────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("starts, goes", [(("2026-12-24T10:00:00", "2026-12-23T10:00:00"), "5002"),
                                          (("N/A", "N/A"), "5003"),
                                          (("2026-12-24T10:00:00", "N/A"), "5002")])
def test_more_foremen_than_the_work_wants_retires_the_longest_wait_else_the_newest(scratch, monkeypatch, starts, goes):
    staff, said = planted(scratch, monkeypatch, *plain(2), [("f01", 4, "5001", "up", 9), ("f02", 4, "5002", "submitted", 5),
                                                              ("f03", 4, "5003", "submitted", 4)])
    said.queue(j5002=("PENDING", "Priority", starts[0]), j5003=("PENDING", "Priority", starts[1]))
    who = {"5002": "f02", "5003": "f03"}[goes]

    async def go(s):
        await s.until(lambda: cancelled(scratch))
        s.ov.tend()
        assert cancelled(scratch) == [f"--state=PENDING {goes}"]                  # one, the other is wanted
        assert states(s)[who] == "submitted"                                      # until Slurm says it ended
        said.ended(goes)
        s.mono.t += 61
        await s.until(lambda: states(s)[who] == "gone")
        assert s.ov.conn.execute("SELECT reason FROM staff WHERE staff = ?", (who,)).fetchone()[0].startswith("retired: ")
        assert [a["why"] for c, a in s.logs if c == "foreman.retired"] and not s.ov.submitter.lost
        s.ov.tend()
        assert logged(scratch, "sbatch") == []
    ran(go, staff)


def test_with_spread_each_foreman_is_submitted_to_an_idle_node_of_its_own(scratch, monkeypatch):
    stub_sbatch(scratch, monkeypatch)
    stub(scratch, monkeypatch, "sinfo", 'printf "n1 0/8/0/8 idle\\nn2 4/4/0/8 mix\\nn3 0/16/0/16 idle\\n"')
    stub(scratch, monkeypatch, "squeue", "echo n3")                                 # the overseer's
    slurm_run(scratch, *plain(9), merged={"spread": True}, workers={8: 2, 4: 1})

    async def go(s):
        await s.until(lambda: len(logged(scratch, "sbatch")) == 2)
        assert sorted(line.split()[2:4] for line in logged(scratch, "sbatch")) == [
            ["--nodelist=n1", str(scratch / "run" / "foreman.8.sbatch")],
            ["--nodelist=n2", str(scratch / "run" / "foreman.4.sbatch")]]
    ran(go, Staffed(scratch))


def test_with_spread_a_sinfo_that_does_not_answer_is_asked_again(scratch, monkeypatch):
    stub_sbatch(scratch, monkeypatch)
    slurm_run(scratch, *plain(1), merged={"spread": True}, workers={4: 1})          # no sinfo on this PATH at all
    monkeypatch.setenv("PATH", f"{scratch / 'bin'}:/usr/bin:/bin")

    async def go(s):
        await s.until(lambda: s.ov.submitter.placed == [])
        stub(scratch, monkeypatch, "sinfo", 'echo "n1 0/8/0/8 idle"')
        stub(scratch, monkeypatch, "squeue", "true")
        s.mono.t += 61
        await s.until(lambda: logged(scratch, "sbatch"))
        assert "--nodelist=n1" in logged(scratch, "sbatch")[0]
    ran(go, Staffed(scratch))


def test_a_second_answer_about_a_retired_foreman_leaves_why_it_went(scratch, monkeypatch):
    """`sacct` asked twice (by the scancel's thread and by the next look at the queue) answers twice."""
    staff, said = planted(scratch, monkeypatch, *plain(2), [("f01", 4, "5001", "up", 9), ("f02", 4, "5002", "submitted", 5)])

    async def go(s):
        job = s.ov.submitter.jobs["f02"]
        job.retiring = "the other foremen hold the work left"
        for _ in range(2):
            s.ov.slurm_said(job, "CANCELLED", "0:0|None")
        assert s.ov.conn.execute("SELECT state, reason FROM staff WHERE staff = 'f02'").fetchone() == (
            "gone", "retired: the other foremen hold the work left")
    ran(go, staff)


def test_waiting_spares_keep_no_foreman(scratch, monkeypatch):
    shards, pc = sharded("pc", 3, 1)                       # one needed shard and the merge: two workers
    staff, said = planted(scratch, monkeypatch, shards, [pc], [(f"f0{i}", 4, f"500{i}", "submitted", 1) for i in (1, 2, 3)])
    said.queue(**{f"j500{i}": ("PENDING", "Priority") for i in (1, 2, 3)})

    async def go(s):
        await s.until(lambda: cancelled(scratch))
        s.ov.tend()
        assert cancelled(scratch) == ["--state=PENDING 5003"]
    ran(go, staff)


def test_a_lowered_limit_retires_what_is_past_it(scratch, monkeypatch):
    staff, said = planted(scratch, monkeypatch, *plain(9), [("f01", 4, "5001", "submitted", 1),
                                                              ("f02", 4, "5002", "submitted", 1)], merged={"max_jobs": 2})
    said.queue(j5001=("PENDING", "Priority"), j5002=("PENDING", "Priority"))

    async def go(s):
        await polled(s, scratch)
        assert cancelled(scratch) == []
        s.ov.submitter.merged["max_jobs"] = 1
        await s.until(lambda: cancelled(scratch))
        s.ov.tend()
        assert cancelled(scratch) == ["--state=PENDING 5002"]
    ran(go, staff)


def test_workers_enough_of_another_size_ask_for_no_more(scratch, monkeypatch):
    """Two foremen of 4 CPUs up hold the work the mix would give one of 8: nothing submitted, so nothing retired in turn."""
    staff, said = planted(scratch, monkeypatch, *plain(2), [("f01", 4, "5001", "up", 1), ("f02", 4, "5002", "up", 1)],
                          workers={8: 2, 4: 1})

    async def go(s):
        for _ in range(4):
            s.ov.tend()
        assert logged(scratch, "sbatch") == [] and cancelled(scratch) == []
    ran(go, staff)


# ── cannot start ────────────────────────────────────────────────────────────────────────────────────────────

def test_a_job_that_can_never_start_gives_its_size_up_for_a_smaller_one(scratch, monkeypatch):
    staff, said = planted(scratch, monkeypatch, *plain(1), [("f01", 8, "5001", "submitted", 1)], workers={8: 2, 4: 1})
    said.queue(j5001=("PENDING", "PartitionTimeLimit"))
    said.ended("5001")

    async def go(s):
        await s.until(lambda: logged(scratch, "sbatch"))
        assert "foreman.4.sbatch" in logged(scratch, "sbatch")[0]
        assert states(s)["f01"] == "gone" and s.ov.submitter.given_up == {8}
        (told,) = [a for c, a in s.logs if c == "slurm.cannot_start"]
        assert (told["size"], told["reason"]) == (8, "PartitionTimeLimit")
    ran(go, staff)


@pytest.mark.parametrize("words", ["QOSMaxCpuPerUserLimit",           # at the submission: this job alone is over it
                                   "Requested node configuration is not available",
                                   "Requested time limit is invalid (missing or exceeds some limit)"])
def test_a_size_sbatch_itself_refuses_for_good_gives_way_at_once(scratch, monkeypatch, words):
    """Slurm may refuse at the submission what it would else hold pending (EnforcePartLimits): no try after 1, 4 and 16
    minutes, in which the smaller size would wait."""
    stub_sbatch(scratch, monkeypatch)
    (scratch / "sbatch.refuse").write_text(f"foreman.8.sbatch|{words}\n", encoding="utf-8")
    slurm_run(scratch, *plain(1), merged={"max_jobs": 2}, workers={8: 2, 4: 1})

    async def go(s):
        await s.until(lambda: logged(scratch, "sbatch"))              # the clock is not moved on
        assert "foreman.4.sbatch" in logged(scratch, "sbatch")[0]
        assert states(s)["f01"] == "failed" and s.ov.submitter.given_up == {8}
        assert words in s.ov.conn.execute("SELECT reason FROM staff WHERE staff = 'f01'").fetchone()[0]
    ran(go, Staffed(scratch))


def test_no_size_that_can_start_ends_the_run_saying_why(scratch, monkeypatch):
    staff, said = planted(scratch, monkeypatch, *plain(1), [("f01", 4, "5001", "submitted", 1)])
    said.queue(j5001=("PENDING", "BadConstraints"))
    said.ended("5001")

    async def go(s):
        await s.until(lambda: any(c == "slurm.no_foremen" for c, _ in s.logs))
        assert "BadConstraints" in dict(s.logs)["slurm.no_foremen"]["why"]
        assert s.ov.finished()
    ran(go, staff)


@pytest.mark.parametrize("reason", ["Priority", "Resources", "QOSMaxJobsPerUserLimit", "AssocGrpCpuLimit", "None",
                                    "Constraints", "JobHeldUser", "ReqNodeNotAvail, UnavailableNodes:n1"])
def test_a_reason_that_waiting_may_clear_is_waited_for(scratch, monkeypatch, reason):
    staff, said = planted(scratch, monkeypatch, *plain(1), [("f01", 4, "5001", "submitted", 600)])
    said.queue(j5001=("PENDING", reason))

    async def go(s):
        await polled(s, scratch)
        await polled(s, scratch)
        assert cancelled(scratch) == [] and states(s) == {"f01": "submitted"}
    ran(go, staff)


# ── the timeout ─────────────────────────────────────────────────────────────────────────────────────────────

def test_a_job_past_retire_after_goes_while_another_foreman_is_up(scratch, monkeypatch):
    staff, said = planted(scratch, monkeypatch, *plain(4), [("f01", 4, "5001", "up", 40), ("f02", 4, "5002", "submitted", 29)],
                          merged={"max_jobs": 2})
    said.queue(j5002=("PENDING", "Priority"))

    async def go(s):
        await polled(s, scratch)
        assert cancelled(scratch) == []                                           # 29 minutes
        s.clock.t += 2 * MINUTE
        await s.until(lambda: cancelled(scratch))
        assert cancelled(scratch) == ["--state=PENDING 5002"]
        said.queue()
        said.ended("5002")
        s.mono.t += 61
        await s.until(lambda: states(s)["f02"] == "gone")
        for _ in range(3):
            s.ov.tend()
        assert logged(scratch, "sbatch") == []                                    # its size waits while f01 is up
        s.ov.conn.execute("UPDATE staff SET state = 'gone' WHERE staff = 'f01'")  # its walltime
        await s.until(lambda: len(logged(scratch, "sbatch")) == 2)                # open again
    ran(go, staff)


@pytest.mark.parametrize("merged, foremen", [
    ({}, [("f01", 4, "5001", "submitted", 600), ("f02", 4, "5002", "submitted", 600)]),
    ({"retire_after": 0}, [("f01", 4, "5001", "up", 600), ("f02", 4, "5002", "submitted", 600)]),
])
def test_no_timeout_with_no_other_foreman_up_nor_with_zero(scratch, monkeypatch, merged, foremen):
    staff, said = planted(scratch, monkeypatch, *plain(4), foremen, merged={"max_jobs": 2, **merged})
    said.queue(**{f"j{job}": ("PENDING", "Priority") for _, _, job, state, _ in foremen if state == "submitted"})

    async def go(s):
        await polled(s, scratch)
        await polled(s, scratch)
        assert cancelled(scratch) == []
    ran(go, staff)


def test_a_smaller_size_takes_the_place_of_one_retired(scratch, monkeypatch):
    staff, said = planted(scratch, monkeypatch, *plain(4), [("f01", 8, "5001", "up", 40), ("f02", 8, "5002", "submitted", 31)],
                          merged={"max_jobs": 2}, workers={8: 2, 4: 1})
    said.queue(j5002=("PENDING", "Priority"))
    said.ended("5002")

    async def go(s):
        s.ov.submitter.merged["max_jobs"] = 3
        await s.until(lambda: logged(scratch, "sbatch"))
        assert all("foreman.4.sbatch" in line for line in logged(scratch, "sbatch"))
    ran(go, staff)


def test_a_wrong_retire_after_is_refused():
    with pytest.raises(slurm.HeimdallError, match="retire_after"):
        slurm.retire_after({"retire_after": "soon"})
    assert [slurm.retire_after(m) for m in ({}, {"retire_after": 0}, {"retire_after": "0"}, {"retire_after": "1h"})] == [
        1800, 0, 0, 3600]


# ── the way out ─────────────────────────────────────────────────────────────────────────────────────────────

def test_one_that_started_before_the_scancel_is_kept(scratch, monkeypatch):
    staff, said = planted(scratch, monkeypatch, *plain(1), [("f01", 4, "5001", "up", 9), ("f02", 4, "5002", "submitted", 5)])
    said.queue(j5002=("PENDING", "Priority"))
    said.ended("5002", "RUNNING")
    peers = Peers(staff)

    async def go(s):
        try:
            await s.until(lambda: cancelled(scratch))
            await peers.say("f02", wire.Hello(who="f02", host="n2", pid=1, slots=1))
            said.queue()
            s.mono.t += 61
            for _ in range(4):
                s.ov.tend()
            assert states(s)["f02"] == "up" and not s.ov.submitter.jobs["f02"].retiring
            assert not [a for c, a in s.logs if c == "foreman.retired"]
        finally:
            peers.close()
    ran(go, staff)


# ── [slurm] spread: a pinned job ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("idle, moves", [("n2 0/8/0/8 idle", True), ("n1 8/0/0/8 alloc", False)])
def test_a_pinned_job_whose_node_is_taken_goes_to_an_idle_one_if_any(scratch, monkeypatch, idle, moves):
    staff, said = planted(scratch, monkeypatch, *plain(1), [("f01", 4, "5001", "submitted", 1)], merged={"spread": True})
    stub(scratch, monkeypatch, "sinfo", f"echo '{idle}'")
    said.queue(j5001=("PENDING", "Resources"))
    said.ended("5001")

    async def go(s):
        sub = s.ov.submitter
        sub.jobs["f01"].node, sub.placed = "n1", [("n1", 4)]
        if not moves:
            await s.until(lambda: logged(scratch, "sinfo"))
            await polled(s, scratch)
            assert cancelled(scratch) == [] and states(s) == {"f01": "submitted"}
            return
        await s.until(lambda: logged(scratch, "sbatch"))
        assert "--nodelist=n2" in logged(scratch, "sbatch")[0]
        await s.until(lambda: states(s)["f01"] == "gone")
        assert cancelled(scratch) == ["--state=PENDING 5001"]
    ran(go, staff)


# ── a stage's own job ───────────────────────────────────────────────────────────────────────────────────────

def test_a_stages_job_lost_before_it_starts_is_replaced_then_its_task_fails(scratch, monkeypatch):
    staff, said = planted(scratch, monkeypatch, [task("post", stage="post", place="stage", cores=8)], [], [],
                          merged={"replace": 1})

    async def go(s):
        for n, job in ((1, "1000"), (2, "1001")):
            await s.until(lambda: len(logged(scratch, "sbatch")) == n and s.ov.submitter.jobs[f"f0{n}"].job == job)
            said.ended(job)
            s.mono.t += 61
        await s.until(lambda: any(c == "slurm.no_stage" for c, _ in s.logs))
        assert len(logged(scratch, "sbatch")) == 2 and s.ov.finished()
        assert s.ov.conn.execute("SELECT state FROM tasks").fetchone()[0] == "failed"
        assert not s.ov.submitter.given_up                                        # no foreman size is blamed
    ran(go, staff)


# ── the Run's end ───────────────────────────────────────────────────────────────────────────────────────────

def test_a_job_whose_sbatch_is_under_way_at_the_runs_end_is_cancelled(scratch, monkeypatch):
    """Its number is not known yet: cancelled once sbatch says it, before the overseer leaves."""
    import zmq.asyncio
    staff, said = planted(scratch, monkeypatch, *plain(1), [])
    stub(scratch, monkeypatch, "sbatch", "sleep 0.5; echo 7001")
    staff.ov.settings["lost_after"] = 10.0

    async def go(s):
        s.ov.tend()
        assert s.ov.submitter.jobs["f01"].busy
        await s.ov.end(zmq.asyncio.Poller())
        assert cancelled(scratch) == ["7001"]
    ran(go, staff)


# ── up, with nothing to do ──────────────────────────────────────────────────────────────────────────────────

def heard(s) -> list[tuple[str, str]]:
    """What the overseer sends its foremen from now on: (who, the message's name)."""
    sent, real = [], s.ov.flush

    def flush():
        sent.extend((who, type(body).__name__) for _, body, who in s.ov.outbox)
        return real()
    s.ov.flush = flush
    for who in states(s):
        s.ov.idents[who] = who.encode()
    return sent


def running(s, name: str, holder: str) -> None:
    s.ov.conn.execute("UPDATE tasks SET state = 'running', holder = ?, fence = 1, lease_until = ? WHERE name = ?",
                      (holder, 10**15, name))


def test_a_foreman_up_leaves_once_the_others_hold_the_work_left(scratch, monkeypatch):
    """Two running tasks and a stage's of the overseer's own: the idle one of three leaves, then each as its task ends."""
    tasks, points = plain(2)
    tasks.append(task("stats", stage="stats", place="overseer", needs=["p0", "p1"]))
    staff, _ = planted(scratch, monkeypatch, tasks, points, [(f"f0{i}", 4, f"500{i}", "up", 9) for i in (1, 2, 3)])

    async def go(s):
        sent = heard(s)
        running(s, "p0", "w_01_001")
        running(s, "p1", "w_03_001")
        s.ov.tend()
        assert states(s) == {"f01": "up", "f02": "draining", "f03": "up"} and sent == [("f02", "Drain")]
        s.ov.tend()
        assert len(sent) == 1                                                      # told once
        s.ov.conn.execute("UPDATE tasks SET state = 'done', holder = NULL, lease_until = NULL WHERE name = 'p0'")
        s.ov.tend()
        assert states(s)["f01"] == "draining" and states(s)["f03"] == "up"
        s.ov.conn.execute("UPDATE tasks SET state = 'done', holder = NULL, lease_until = NULL WHERE name = 'p1'")
        s.ov.tend()
        assert states(s)["f03"] == "draining" and [a["why"] for c, a in s.logs if c == "foreman.dismissed"]
        assert logged(scratch, "sbatch") == [] and cancelled(scratch) == []        # none in their place, none killed
    ran(go, staff)


def test_a_foreman_up_stays_while_work_waits_for_it(scratch, monkeypatch):
    """Four tasks left, a worker a job: three foremen, idle or not, are all wanted."""
    staff, _ = planted(scratch, monkeypatch, *plain(4), [(f"f0{i}", 4, f"500{i}", "up", 9) for i in (1, 2, 3)],
                       merged={"max_jobs": 3})

    async def go(s):
        sent = heard(s)
        s.ov.tend()
        assert set(states(s).values()) == {"up"} and sent == []
    ran(go, staff)


def test_a_foreman_let_go_from_its_node_is_not_made_up_for(scratch, monkeypatch):
    stub(scratch, monkeypatch, "sinfo", 'echo "n9 0/8/0/8 idle"')
    staff, _ = planted(scratch, monkeypatch, *plain(2), [("f01", 4, "5001", "up", 9), ("f02", 4, "5002", "up", 9)],
                       merged={"spread": True})

    async def go(s):
        heard(s)
        running(s, "p0", "w_01_001")
        s.ov.conn.execute("UPDATE tasks SET state = 'done' WHERE name = 'p1'")
        for _ in range(6):
            s.ov.tend()
            s.mono.t += 61
        assert states(s) == {"f01": "up", "f02": "draining"} and logged(scratch, "sbatch") == []
    ran(go, staff)


def test_a_squeue_asked_before_a_job_was_let_go_does_not_cancel_it_again(scratch, monkeypatch):
    """Its answer, `PENDING`, is older than the scancel; the next one, a minute later, says whether that reached it."""
    staff, said = planted(scratch, monkeypatch, *plain(3), [("f01", 4, "5001", "up", 9), ("f02", 4, "5002", "submitted", 5)])
    said.queue(j5002=("PENDING", "Priority"))
    stub(scratch, monkeypatch, "squeue", f"sleep 0.5; cat {scratch}/squeue.out")

    async def go(s):
        running(s, "p0", "w_01_001")
        s.ov.stopping = "stop"
        await s.until(lambda: len(logged(scratch, "squeue")) == 1 and not s.ov.submitter.queueing)
        await s.until(lambda: cancelled(scratch))
        for _ in range(10):
            s.ov.tend()
            await asyncio.sleep(0.03)
        assert cancelled(scratch) == ["--state=PENDING 5002"]
        await polled(s, scratch)
        await s.until(lambda: len(cancelled(scratch)) == 2)                     # still there: asked again
    ran(go, staff)


def test_a_stop_withdraws_the_pending_and_drains_one_that_joins_late(scratch, monkeypatch):
    """A stop waits for the tasks that run, for hours at times: no job of ours waits in the queue meanwhile."""
    staff, said = planted(scratch, monkeypatch, *plain(3), [("f01", 4, "5001", "up", 9), ("f02", 4, "5002", "submitted", 5),
                                                              ("f03", 4, "5003", "submitted", 5)])
    said.queue(j5002=("PENDING", "Priority"), j5003=("PENDING", "Priority"))

    async def go(s):
        running(s, "p0", "w_01_001")
        s.ov.stopping = "stop"
        await s.until(lambda: len(cancelled(scratch)) == 2)
        assert sorted(cancelled(scratch)) == ["--state=PENDING 5002", "--state=PENDING 5003"]
        said.ended("5002")
        s.mono.t += 61
        await s.until(lambda: states(s)["f02"] == "gone")
        s.ov.conn.execute("UPDATE staff SET state = 'up' WHERE staff = 'f03'")     # it started before its scancel
        sent = heard(s)
        for _ in range(3):
            s.ov.tend()
        assert sent.count(("f03", "Drain")) == 1 and states(s)["f01"] == "up"
        assert logged(scratch, "sbatch") == []
    ran(go, staff)


def test_a_stop_asks_slurm_once_of_a_job_that_started_and_has_not_joined(scratch, monkeypatch):
    """It loads its stack, for minutes on a busy disk: no `scancel` and `sacct` of it each turn. Queued again by Slurm,
    it is let go."""
    staff, said = planted(scratch, monkeypatch, *plain(3), [("f01", 4, "5001", "up", 9), ("f02", 4, "5002", "submitted", 5)])
    said.queue(j5002=("RUNNING", "None"))
    said.ended("5002", "RUNNING")

    async def go(s):
        running(s, "p0", "w_01_001")
        s.ov.stopping = "stop"
        for _ in range(20):
            s.ov.tend()
            await asyncio.sleep(0.05)
        assert len(cancelled(scratch)) <= 1 and len(logged(scratch, "sacct")) <= 1
        assert states(s)["f02"] == "submitted"
        before = len(cancelled(scratch))
        said.queue(j5002=("PENDING", "BeginTime"))
        await polled(s, scratch)
        await s.until(lambda: len(cancelled(scratch)) == before + 1)
        said.ended("5002")
        s.mono.t += 61
        await s.until(lambda: states(s)["f02"] == "gone")
    ran(go, staff)
