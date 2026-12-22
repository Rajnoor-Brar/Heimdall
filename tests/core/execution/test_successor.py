"""The overseer's handover at its job's time limit (round 67 P0a1; design 31's G24 a), over a synthetic `work.db`
whose launch is a Slurm one. Slurm's commands are stubs, or `tests/fake_slurm.py`'s where a job must really wait.

- `[slurm.overseer]` takes a job's own keys and `stop_before`; its script asks for the warning; a `stop_before` not below
  its `time` is refused at planning;
- at `SIGUSR1`, or that near its job's end: nothing more is given, `f00`'s task is taken back at no try, the same script is
  submitted, the `submitted` line written, the state says who comes;
- a refused `sbatch` is tried again until the time is out, then a Failure;
- a stop, a pause and a finished Run hand over nothing;
- the successor keeps a running task, does not cancel a foreman unheard while there was no overseer, and counts one that
  ended meanwhile as no loss;
- `runs`, `runs <AER>`, `run --wait` say the Run waits for its overseer; `runs -s` ends it;
- a sweep's next Run waits for the successor, not for the job that handed over."""

from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path

import pytest
from rich.console import Console

import fake_slurm
from core.execution import asks, initiator, slurm, wire, workdb
from core.execution import overseer as overseermod
from core.execution.foreman import Foreman
from core.logging import state as statemod
from core.primitives import fileio
from core.primitives.errors import HeimdallError
from core.ui.printers import plain
from core.watcher import find, runs, view
from graphs import point, row, sh, task
from slurm_support import Staffed, calls, logged, ran, slurm_run, stub, stub_sbatch
from test_slurm_faults import Peers as Wired

pytestmark = pytest.mark.usefixtures("fork_server")        # a foreman in this process, its workers forked

SETTINGS = {"lease": 30.0, "lost_after": 600.0, "state_every": 0.05, "beat_max": 0.05, "kill_grace": 2.0,
            "beat_min": 0.02, "publish_every": 0.0}


def plant(scratch, monkeypatch, tasks, *, merged=None, foreman="submitted", **settings) -> Staffed:
    stub_sbatch(scratch, monkeypatch)
    for name, body in (("sacct", f'cat {scratch / "sacct.state"}'), ("scancel", "exit 0"), ("squeue", "exit 0")):
        stub(scratch, monkeypatch, name, body)
    (scratch / "sacct.state").write_text("RUNNING|0:0|None\n", encoding="utf-8")
    slurm_run(scratch, tasks, [point(t.point) for t in tasks if t.point], merged=merged or {"replace": 3},
              workers={4: 2})
    (scratch / "run" / "overseer.sbatch").write_text("#!/bin/bash\n", encoding="utf-8")
    (scratch / "logs").mkdir(exist_ok=True)
    fileio.append_line(scratch / "logs" / "attempts.jsonl", {"kind": "begin", "attempt": 1, "at": "2026-12-22T00:00:00Z"})
    fileio.append_line(scratch / "logs" / "attempts.jsonl",
                       {"kind": "submitted", "attempt": 1, "overseer": {"job": "77", "host": "h"}})
    if foreman:
        conn = workdb.open_db(scratch / "live" / "work.db")
        conn.execute("INSERT INTO staff(staff, launch, kind, size, state, submitted, job, slots, last_heard) "
                     "VALUES ('f01', 1, 'foreman', 4, ?, 0, '5001', 2, 0)", (foreman,))
        conn.close()
    monkeypatch.delenv("SLURM_JOB_END_TIME", raising=False)
    monkeypatch.setattr(overseermod, "HANDOVER_RETRY", 0.1)
    monkeypatch.setenv("SLURM_JOB_ID", "77")
    return again(scratch, **settings)


def again(scratch, **settings) -> Staffed:
    staff = Staffed(scratch, **{**SETTINGS, **settings})
    staff.logs = []
    real = staff.ov.log.log

    def log(crit, code, **args):
        staff.logs.append((crit, code, args))
        return real(crit, code, **args)
    staff.ov.log.log = log
    return staff


def Peers(staff) -> Wired:
    """Closed with their staff, whatever a test raised: an open socket holds the context's end for ever."""
    peers, close = Wired(staff), staff.close

    def both():
        peers.close()
        close()
    staff.close = both
    return peers


def codes(staff) -> list[str]:
    return [code for _, code, _ in staff.logs]


def submitted(scratch) -> list[str]:
    return [l["overseer"]["job"] for l in find.attempts(scratch) if l.get("kind") == "submitted"]


async def served(staff, seconds: float = 10.0) -> None:
    await asyncio.wait_for(staff.ov.serve(), seconds)


# ── its script and its keys ────────────────────────────────────────────────────────────────────────────────

def test_the_overseers_table_takes_a_jobs_keys():
    from core.errand.config_check import check_cluster
    check_cluster({"overseer": {"cpus": 2, "time": "7-00:00:00", "partition": "long", "account": "a", "qos": "q",
                                "constraint": "c", "gres": "g", "memory": "2G", "sbatch": ["--exclusive"],
                                "stop_before": "10m"}}, "[slurm]")
    with pytest.raises(HeimdallError, match="max_jobs"):
        check_cluster({"overseer": {"max_jobs": 2}}, "[slurm]")


@pytest.mark.parametrize("merged, seconds", [
    ({"time": "02:00:00", "stop_before": "30m"}, 300),                       # a foreman's stop_before is not its
    ({"time": "02:00:00", "overseer": {"stop_before": "10m"}}, 600),
    ({"time": "00:01:00", "overseer": {"stop_before": "0"}}, 0)])
def test_its_script_asks_for_the_warning(scratch, merged, seconds):
    slurm.check_handover(merged)
    made = slurm.write_scripts(scratch, "A/E/R", "0f1e2d3c-4b5a", 1, merged, {4: 2}, overseer_cpus=2, stage_cpus={})
    signals = [l for l in made.overseer.read_text(encoding="utf-8").splitlines() if "--signal" in l]
    assert signals == ([f"#SBATCH --signal=B:USR1@{seconds}"] if seconds else [])


@pytest.mark.parametrize("merged", [{"time": "00:05:00"}, {"time": "00:06:00"}, {"time": "00:06:59"}, {"time": "02:00:00", "overseer": {"time": "10", "stop_before": "10m"}}])
def test_a_warning_not_below_its_time_is_refused(merged):
    with pytest.raises(HeimdallError, match="stop_before") as refused:
        slurm.check_handover(merged)
    assert "[slurm.overseer]" in refused.value.render()


# ── the handover ───────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("told", ["SIGUSR1", "the time left"])
def test_at_its_warning_it_hands_over(scratch, monkeypatch, told):
    staff = plant(scratch, monkeypatch, [task("pa"), task("pb")])
    peers = Peers(staff)

    async def go(s):
        await peers.say("f01", wire.Hello(who="f01", host="node7", pid=1, slots=2))
        held = await peers.say("w_01_001", wire.Want())
        if told == "SIGUSR1":
            s.ov.walltime()
        else:
            monkeypatch.setenv("SLURM_JOB_END_TIME", str(int(time.time()) + 200))       # under stop_before's 300
        await served(s)
        return held
    held = ran(go, staff)
    assert [c for c in calls(scratch) if "overseer.sbatch" in c] == [f"--parsable {scratch}/run/overseer.sbatch"]
    assert submitted(scratch) == ["77", "1000"]
    assert find.end_line(scratch, 1) is None and (scratch / "live" / "endpoint").exists()
    state = statemod.read(scratch / "live" / "overseer.state", statemod.OverseerState)
    assert (state.phase, state.successor, state.verdict) == ("handed over", "1000", None)
    conn = workdb.read_only(scratch / "live" / "work.db")
    assert {n: s for n, s in conn.execute("SELECT name, state FROM tasks")} == {held.task: "leased", "pb": "ready"}
    assert conn.execute("SELECT state FROM staff WHERE staff = 'overseer'").fetchone() == ("gone",)
    assert conn.execute("SELECT ended FROM launches").fetchone() == (None,)


def test_what_f00_holds_is_taken_back_at_no_try(scratch, monkeypatch):
    slow = sh("prep", "exec sleep 60", place="overseer")
    staff = plant(scratch, monkeypatch, [slow, task("pa")], foreman="")

    async def go(s):
        f00 = Foreman(scratch, who="f00", cores=1, workers="process", settings=SETTINGS, context=s.ov.context,
                      rundir=scratch, up=s.ov.inner, slots=1)
        s.ov.on_handover = f00.leave
        working = asyncio.ensure_future(f00.serve(run=s.ov.run))
        serving = asyncio.ensure_future(s.ov.serve())
        end = time.monotonic() + 20
        while row(s.ov.conn, "prep")["state"] != "running":
            assert time.monotonic() < end, "prep never started"
            await asyncio.sleep(0.02)
        s.ov.walltime()
        await asyncio.wait_for(serving, 20)
        await asyncio.wait_for(working, 20)
    ran(go, staff)
    conn = workdb.read_only(scratch / "live" / "work.db")
    assert conn.execute("SELECT state, tries, requeues FROM tasks WHERE name = 'prep'").fetchone() == ("ready", 0, 1)
    assert len(submitted(scratch)) == 2 and len([c for c in calls(scratch) if "overseer" in c]) == 1


def test_a_refused_sbatch_is_tried_again(scratch, monkeypatch):
    staff = plant(scratch, monkeypatch, [task("pa")])
    (scratch / "sbatch.fail").write_text("2", encoding="utf-8")

    async def go(s):
        s.ov.submitter.retire_after = 0
        s.ov.walltime()
        await served(s)
    ran(go, staff)
    assert codes(staff).count("overseer.handover_retry") == 2 and submitted(scratch) == ["77", "1000"]


def test_refused_until_its_time_is_out_it_is_a_failure(scratch, monkeypatch):
    staff = plant(scratch, monkeypatch, [task("pa")], merged={"replace": 3, "overseer": {"stop_before": "2s"}})
    (scratch / "sbatch.fail").write_text("1000", encoding="utf-8")

    async def go(s):
        s.ov.walltime()
        await served(s)
    ran(go, staff)
    assert [(crit, code) for crit, code, _ in staff.logs if code == "overseer.no_successor"] == [(4, "overseer.no_successor")]
    assert submitted(scratch) == ["77"]


@pytest.mark.parametrize("why", ["stopped", "paused", "finished"])
def test_nothing_is_handed_over(scratch, monkeypatch, why):
    staff = plant(scratch, monkeypatch, [task("pa")])
    peers = Peers(staff)

    async def go(s):
        await peers.say("f01", wire.Hello(who="f01", host="node7", pid=1, slots=2))
        held = await peers.say("w_01_001", wire.Want())
        if why == "finished":
            conn = s.ov.conn
            for to in ("running", "committing", "done"):
                workdb.transition(conn, s.ov._task("pa")["task"], to, held.fence)
            await peers.socks["f01"].send(wire.Sender(s.ov.run, "f01").wrap(wire.Bye(reason="ended")))
        s.ov.stopping, s.ov.paused = "stop" if why == "stopped" else None, why == "paused"
        s.ov.walltime()
        serving = asyncio.ensure_future(s.ov.serve())
        await asyncio.sleep(0.5)
        if why != "finished":
            assert not serving.done() and s.ov.handover is None
            s.ov.stop()
        await asyncio.wait_for(serving, 10)
    ran(go, staff)
    assert submitted(scratch) == ["77"] and not [c for c in calls(scratch) if "overseer" in c]


def test_a_stop_asked_as_it_submits_takes_the_successor_back(scratch, monkeypatch):
    staff = plant(scratch, monkeypatch, [task("pa")], foreman="")
    (scratch / "bin" / "sbatch").write_text(f'#!/bin/bash\necho "$*" >> {scratch}/sbatch.log\nsleep 0.5\n'
                                            'case "$*" in *overseer*) echo 1000;; *) echo 2000;; esac\n', encoding="utf-8")

    async def go(s):
        s.ov.walltime()
        serving = asyncio.ensure_future(s.ov.serve())
        while not [c for c in calls(scratch) if "overseer" in c]:
            await asyncio.sleep(0.02)
        s.ov.stopping = "stop"
        await asyncio.wait_for(serving, 20)
    ran(go, staff)
    assert "1000" in logged(scratch, "scancel") and submitted(scratch) == ["77"]
    assert find.end_line(scratch, 1)["verdict"] == "stopped"


# ── the successor ──────────────────────────────────────────────────────────────────────────────────────────

def test_the_successor_keeps_the_running_task_and_leaves_its_foreman_be(scratch, monkeypatch):
    """The foreman's last word is as old as the successor's wait in the queue: it is heard again before it is judged."""
    staff = plant(scratch, monkeypatch, [task("pa")])
    peers = Peers(staff)

    async def go(s):
        await peers.say("f01", wire.Hello(who="f01", host="node7", pid=1, slots=2))
        held = await peers.say("w_01_001", wire.Want())
        s.ov.walltime()
        await served(s)
        return held
    held = ran(go, staff)
    second = again(scratch)
    second.clock.t += 3_600_000
    peers = Peers(second)

    async def joined(s):
        assert s.ov.seq == 2 and row(s.ov.conn, "pa")["state"] == "suspect"
        s.clock.t += 1_000
        await s.until(lambda: logged(scratch, "sacct"))
        await s.until(lambda: not s.ov.submitter.jobs["f01"].asking)
        assert logged(scratch, "scancel") == []
        welcome = await peers.say("f01", wire.Hello(who="f01", host="node7", pid=1, slots=2,
                                                    running=[("pa", held.fence)]))
        assert welcome.keep == ["pa"] and row(s.ov.conn, "pa")["state"] == "running"
        assert s.ov.conn.execute("SELECT requeues, tries FROM tasks").fetchone() == (0, 0)
    second.ov.conn.execute("UPDATE staff SET last_heard = ? WHERE staff = 'f01'", (second.clock.t,))
    ran(joined, second)


def test_at_its_start_every_foreman_was_heard_now(scratch, monkeypatch):
    staff = plant(scratch, monkeypatch, [task("pa")], foreman="up")            # last_heard 0
    assert staff.ov.conn.execute("SELECT last_heard FROM staff WHERE staff = 'f01'").fetchone() == (staff.clock.t,)
    staff.close()


def test_a_foreman_that_ended_while_there_was_no_overseer_is_no_loss(scratch, monkeypatch):
    staff = plant(scratch, monkeypatch, [task("pa")], foreman="up", merged={"replace": 0})
    (scratch / "sacct.state").write_text("TIMEOUT|0:0|None\n", encoding="utf-8")

    async def go(s):
        s.clock.t += 700_000                                                  # past lost_after, never heard here
        await s.until(lambda: any("foreman.4" in c for c in calls(scratch)))    # another in its place, `replace` 0
        assert s.ov.submitter.lost == {} and not s.ov.submitter.given_up
        assert s.ov.conn.execute("SELECT state FROM staff WHERE staff = 'f01'").fetchone() == ("gone",)
    ran(go, staff)
    assert "foreman.ended_away" in codes(staff) and "foreman.lost" not in codes(staff)


def test_a_foreman_that_was_leaving_is_asked_about_at_once(scratch, monkeypatch):
    """It said it leaves and its `Bye` met no overseer: waiting `lost_after` for it to be heard would be waiting for nothing."""
    staff = plant(scratch, monkeypatch, [task("pa")], foreman="draining", merged={"replace": 0})
    (scratch / "sacct.state").write_text("COMPLETED|0:0|None\n", encoding="utf-8")

    async def go(s):
        s.clock.t += 2_000                                                    # far from lost_after
        await s.until(lambda: any("foreman.4" in c for c in calls(scratch)))
        assert s.ov.conn.execute("SELECT state FROM staff WHERE staff = 'f01'").fetchone() == ("gone",)
    ran(go, staff)
    assert "foreman.ended_away" in codes(staff) and "foreman.lost" not in codes(staff)


def test_a_foreman_never_submitted_is_not_waited_for(scratch, monkeypatch):
    """An `sbatch` its predecessor was still trying: its row has no job, and nobody would ever try it again."""
    staff = plant(scratch, monkeypatch, [task("pa")], foreman="")
    staff.ov.conn.execute("INSERT INTO staff(staff, launch, kind, size, state, submitted) "
                          "VALUES ('f01', 1, 'foreman', 4, 'submitted', 0)")
    staff.ov.publish(force=True)
    staff.close()
    second = again(scratch)

    async def go(s):
        await s.until(lambda: any("foreman.4" in c for c in calls(scratch)))
        assert s.ov.conn.execute("SELECT staff, state FROM staff WHERE kind = 'foreman' ORDER BY staff"
                                 ).fetchall() == [("f01", "gone"), ("f02", "submitted")]
    ran(go, second)


@pytest.mark.parametrize("cores, more", [(8, []), (12, ["4"])])
def test_with_spread_the_foremen_that_go_on_count_against_cores(scratch, monkeypatch, cores, more):
    """Else each handover would add a whole batch of foremen."""
    staff = plant(scratch, monkeypatch, [task(f"p{i}") for i in range(20)], foreman="up",
                  merged={"replace": 3, "spread": True, "cores": cores})
    staff.ov.conn.execute("INSERT INTO staff(staff, launch, kind, size, state, submitted, job, slots, last_heard) "
                          "VALUES ('f02', 1, 'foreman', 4, 'up', 0, '5002', 2, 0)")
    staff.ov.publish(force=True)
    staff.close()
    stub(scratch, monkeypatch, "sinfo", 'printf "n1 0/8/0/8 idle\\nn2 0/8/0/8 idle\\nn3 0/8/0/8 idle\\n"')
    second = again(scratch)

    async def go(s):
        await s.until(lambda: s.ov.submitter.placed is not None)
        for _ in range(5):
            s.ov.tend()
            await asyncio.sleep(0.05)
        rows = s.ov.conn.execute("SELECT size FROM staff WHERE kind = 'foreman' AND state = 'submitted'").fetchall()
        assert [str(size) for (size,) in rows] == more
    ran(go, second)


def test_the_most_foremen_asked_for_holds_in_the_next_overseer(scratch, monkeypatch):
    staff = plant(scratch, monkeypatch, [task("pa")], foreman="up")
    staff.ov._apply(asks.Ask(path=scratch / "x", verb="foremen", args={"jobs": 1}, uid=0, at_ms=0))
    staff.ov.publish(force=True)
    staff.close()
    second = again(scratch)
    assert second.ov.submitter.merged["max_jobs"] == 1
    second.close()


def test_an_overseer_of_a_run_that_has_ended_starts_nothing(scratch, monkeypatch):
    """A successor nobody knew of (its sbatch timed out, yet Slurm took it), after `runs -s` ended the Run."""
    from core.cli import staff as staffcli
    plant(scratch, monkeypatch, [task("pa")], foreman="up").close()
    fileio.append_line(scratch / "logs" / "attempts.jsonl", {"kind": "end", "attempt": 1, "verdict": "stopped"})
    before = len(find.attempts(scratch))
    assert (scratch / "live" / "endpoint").exists()
    monkeypatch.setattr(staffcli, "Overseer", None)                # none is made
    assert staffcli.overseer(scratch, 1, settings=SETTINGS, workers="inline", cores=1) == 0
    assert len(find.attempts(scratch)) == before and not calls(scratch)
    assert not (scratch / "live" / "endpoint").exists()


@pytest.mark.parametrize("how", ["accepted, though it failed", "there already, for a requeued overseer"])
def test_a_successor_slurm_has_already_is_taken_not_a_second_submitted(scratch, monkeypatch, how):
    staff = plant(scratch, monkeypatch, [task("pa")])
    if how.startswith("there"):
        stub(scratch, monkeypatch, "squeue", 'case "$*" in *--name*) echo 77; echo 900;; esac')
    else:
        stub(scratch, monkeypatch, "sbatch", f"echo 900 > {scratch / 'taken'}; echo 'Socket timed out' >&2; exit 1")
        stub(scratch, monkeypatch, "squeue", f'case "$*" in *--name*) cat {scratch / "taken"} 2>/dev/null;; esac; true')
    staff.ov.walltime()
    asyncio.run(served(staff))
    staff.close()
    assert submitted(scratch) == ["77", "900"]
    assert len(logged(scratch, "sbatch")) == (0 if how.startswith("there") else 1)


def test_a_refusal_is_tried_again_without_the_exclusion(scratch, monkeypatch):
    staff = plant(scratch, monkeypatch, [task("pa")], merged={"replace": 3, "spread": True})
    stub(scratch, monkeypatch, "squeue", 'case "$*" in *%N*) echo n1;; esac')
    stub(scratch, monkeypatch, "sinfo", "printf 'n1 mix day*\\nn2 idle day*\\n'")
    stub(scratch, monkeypatch, "sbatch", 'case "$*" in *--exclude*) echo "not available" >&2; exit 1;; esac; echo 900')
    staff.ov.walltime()
    asyncio.run(served(staff))
    staff.close()
    assert submitted(scratch) == ["77", "900"]
    assert ["--exclude=n1" in line for line in logged(scratch, "sbatch")] == [True, False]
    assert "not available" in find.attempts(scratch)[-1]["not_apart"]


def test_a_time_left_already_past_still_submits(scratch, monkeypatch):
    """The job's limit was raised after it started: SLURM_JOB_END_TIME is still the first."""
    staff = plant(scratch, monkeypatch, [task("pa")])
    monkeypatch.setenv("SLURM_JOB_END_TIME", str(int(time.time()) - 60))
    asyncio.run(served(staff))
    staff.close()
    assert len(submitted(scratch)) == 2


def test_what_was_moved_to_a_successor_taken_back_waits_for_this_one_again(scratch, monkeypatch):
    staff = plant(scratch, monkeypatch, [task("pa")], foreman=None)
    moved = []
    monkeypatch.setattr(slurm, "follow_on", lambda job, successor: moved.append((job, successor)) or [])

    async def go(s):
        s.ov.walltime()
        await s.until(lambda: s.ov.hand_over() or s.ov.handover.job and not s.ov.handover.busy)
        s.ov.stopping = True
        await s.ov._keep(_Idle(s))
    ran(go, staff)
    job = moved[0][1]
    assert moved == [("77", job), (job, "77")]


class _Idle:
    def __init__(self, staff):
        self.staff = staff

    async def poll(self, timeout=0):
        await asyncio.sleep(0.01)


@pytest.mark.parametrize("leave", ["one by one", "together, as sinfo is asked", "lost"])
def test_with_spread_the_foremen_stay_as_many_after_a_handover(scratch, monkeypatch, leave):
    """Three adopted, then each that ends is followed by another, its own successors too."""
    staff = plant(scratch, monkeypatch, [task(f"p{i}") for i in range(60)], foreman="up",
                  merged={"replace": 99, "spread": True, "cores": 12})
    for who, job in (("f02", "5002"), ("f03", "5003")):
        staff.ov.conn.execute("INSERT INTO staff(staff, launch, kind, size, state, submitted, job, slots, last_heard) "
                              "VALUES (?, 1, 'foreman', 4, 'up', 0, ?, 2, 0)", (who, job))
    staff.ov.publish(force=True)
    staff.close()
    stub(scratch, monkeypatch, "sinfo", "sleep 0.1; " + "; ".join(f'echo "n{i} 0/8/0/8 idle"' for i in range(1, 9)))
    second = again(scratch)

    def alive(s):
        return [who for (who,) in s.ov.conn.execute("SELECT staff FROM staff WHERE kind = 'foreman' AND staff != 'f00' "
                                                    "AND state IN ('submitted','up') ORDER BY CAST(substr(staff, 2) AS INT)")]

    def passes(s):                                     # sinfo is asked once a minute at most
        s.mono.t += 5
        return True

    def goes(s, who):
        size = s.ov.submitter.jobs[who].size
        s.ov.conn.execute("UPDATE staff SET state = 'gone' WHERE staff = ?", (who,))
        if leave == "lost":
            s.ov.submitter.lost_one(s.ov, size)

    async def go(s):
        await s.until(lambda: s.ov.submitter.placed is not None)
        for _ in range(7):
            who = alive(s)[0]
            goes(s, who)
            if leave.startswith("together"):
                s.ov.tend()
                goes(s, alive(s)[0])
            await s.until(lambda: passes(s) and len(alive(s)) == 3 and not s.ov.submitter.placing)
            for _ in range(3):
                s.ov.tend()
            assert len(alive(s)) == 3
    ran(go, second)


def test_a_foreman_without_a_size_counts_none(scratch, monkeypatch):
    """One that joined a requeued overseer whose work.db had not its row."""
    staff = plant(scratch, monkeypatch, [task("pa")], foreman="up", merged={"replace": 3, "spread": True, "cores": 4})
    stub(scratch, monkeypatch, "sinfo", 'echo "n1 0/8/0/8 idle"')
    staff.ov.conn.execute("UPDATE staff SET size = NULL WHERE staff = 'f01'")

    async def go(s):
        await s.until(lambda: s.ov.submitter.placed is not None)
    ran(go, staff)


# ── the readers, until it starts ───────────────────────────────────────────────────────────────────────────

@pytest.fixture
def between(scratch, monkeypatch):
    """A Run that has handed over, its successor's job pending; its record under a records/."""
    record = scratch / "records" / "A" / "E" / "R"
    record.mkdir(parents=True)
    staff = plant(record, monkeypatch, [task("pa")], foreman="up")

    async def go(s):
        s.ov.walltime()
        await served(s)
    ran(go, staff)
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_WORKDIRS", str(scratch / "none.toml"))
    (record / "sacct.state").write_text("PENDING|0:0|Priority\n", encoding="utf-8")
    return record


def said(capture) -> Console:
    return Console(file=capture, width=400, highlight=False, soft_wrap=True)


def test_the_readers_say_it_waits(between, scratch):
    import io
    entry = runs.entry(between, scratch / "records")
    assert entry.live and entry.state == "waiting" and "1000" in entry.cause
    seen = view.watch(between, find.Reader(), lost_after=0.0)
    assert "waits for its overseer" in seen.phase and "1000" in seen.phase and seen.unheard == ""
    out = io.StringIO()
    plain.follow(between, console=said(out), once=True)
    assert "waits for its overseer (job 1000)" in out.getvalue() and "lost" not in out.getvalue()


def test_wait_follows_the_successor(between):
    """The job `run --wait` was given has ended: the last submitted one is asked about."""
    (between / "bin" / "sacct").write_text(
        '#!/bin/bash\ncase "$*" in *"-j 77"*) echo "COMPLETED|0:0|None";; *) echo "PENDING|0:0|Priority";; esac\n',
        encoding="utf-8")
    made = initiator.Run(aer="A/E/R", record=between, uuid="u", attempt=1)
    assert initiator.overseer_gone("77") is True
    assert initiator.overseer_gone("77", made) is False


@pytest.mark.parametrize("first, gone", [("RUNNING", False), ("COMPLETED", True)])
def test_the_overseer_is_gone_once_each_of_the_attempts_has_ended(between, monkeypatch, first, gone):
    """The successor was taken back, and the first ends the Run itself."""
    made = initiator.Run(aer="A/E/R", record=between, uuid="u", attempt=1, scheduler="slurm")
    monkeypatch.setattr(slurm, "sacct", lambda job: (first if job == "77" else "CANCELLED", ""))
    assert initiator.overseer_gone("77", made) is gone


def test_the_readers_say_the_next_overseer_ended(between, scratch, capsys, monkeypatch):
    """It was cancelled by hand, or failed before it began: nothing is to be waited for."""
    monkeypatch.setattr(slurm, "sacct", lambda job: ("CANCELLED", ""))
    find.forget_ended()
    entry = runs.entry(between, between.parents[2])
    assert entry.state == "lost?" and "ended CANCELLED" in entry.cause
    until = time.monotonic() + 5
    reader = find.Reader()
    while "ended" not in (seen := view.watch(between, reader)).phase and time.monotonic() < until:
        time.sleep(0.05)
    assert "ended CANCELLED" in seen.phase


def test_runs_s_ends_it(between, capsys):
    from core.cli.runs import main
    (between / "bin" / "scancel").write_text(
        f'#!/bin/bash\necho "$*" >> {between}/scancel.log\necho "CANCELLED|0:0|None" > {between}/sacct.state\n', encoding="utf-8")
    assert main(["A/E/R", "-s"]) == 0
    assert logged(between, "scancel") == ["--state=PENDING 1000", "5001"]
    end = find.end_line(between, 1)
    assert end["verdict"] == "stopped" and end["by"] == "runs"
    assert not (between / "live" / "endpoint").exists() and not (between / "live" / "overseer.state").exists()
    entry = runs.entry(between, between.parents[2])
    assert entry.state == "stopped" and not entry.live
    assert view.watch(between, find.Reader()).ended


def test_runs_s_leaves_the_ask_to_a_successor_that_has_started(between):
    from core.cli.runs import main
    (between / "sacct.state").write_text("RUNNING|0:0|None\n", encoding="utf-8")
    assert main(["A/E/R", "-s"]) == 0
    assert find.end_line(between, 1) is None and logged(between, "scancel") == ["--state=PENDING 1000"]
    assert [p.name.split("-")[1] for p in (between / "live" / "asks").glob("*.ask")] == ["stop.ask"]


# ── a sweep's next Run ─────────────────────────────────────────────────────────────────────────────────────

def test_a_job_that_waits_for_this_one_waits_for_its_successor(scratch, monkeypatch):
    env = fake_slurm.install(scratch / "slurm")
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    state = Path(env["FAKE_SLURM"])

    def script(name: str, body: str) -> Path:
        path = scratch / f"{name}.sbatch"
        path.write_text(f"#!/bin/bash\n#SBATCH --job-name={name}\n#SBATCH --output={scratch}/{name}.out\n{body}\n",
                        encoding="utf-8")
        return path
    try:
        first = slurm.sbatch(script("one", "sleep 1"))
        following = slurm.sbatch(script("two", "true"), options=(f"--dependency=singleton,afterany:{first}",))
        successor = slurm.sbatch(script("three", "sleep 30"))
        assert slurm.follow_on(first, successor) == []
        end = time.monotonic() + 10
        while fake_slurm.state_of(first)[0] != "COMPLETED":
            assert time.monotonic() < end
            time.sleep(0.05)
        time.sleep(0.5)
        assert fake_slurm.state_of(following)[0] == "PENDING"
    finally:
        fake_slurm.stop_all(state)
