"""A lost foreman, its replacement, and walltime (round 63 P7c; design 31 · 01 § Leases, § Failure modes, § The
foreman's walltime). The overseer is round 62's over a synthetic `work.db` whose launch is a Slurm one, with fake
foremen and workers as DEALERs on `inproc://`; `sacct`, `scancel` and `sbatch` are stubs first on `PATH`, `sacct`
answering what `<scratch>/sacct.state` holds. The walltime test runs a real foreman and a process worker.

- a suspect task whose holder's job Slurm says runs waits; once `sacct` says it ended, the task is `ready` again
  (fence + 1, no try), the foreman `lost` with Slurm's word, and a replacement submitted;
- a job Slurm says runs but unheard past `lost_after` is `scancel`led;
- `sacct` asked at most once a minute a job;
- past `[slurm] replace` losses of a size: a Failure `slurm.replace`, no replacement;
- every size given up and no foreman left: the foremen's tasks fail (cause `slurm`), a Failure `slurm.no_foremen`, and
  the run is finished (round 64 P0b);
- a task requeued past `[runs] requeues` fails, cause `requeues`;
- walltime, or Slurm's SIGTERM: a running task whose ETA is unknown is cancelled and requeued at no try; the foreman
  ends 0."""

from __future__ import annotations

import asyncio
import os
import time
from pathlib import Path

import pytest
import zmq

from core.execution import wire, workdb
from core.execution.foreman import Foreman
from core.execution.overseer import Overseer
from graphs import RUN, made, point, row, sh, task
from slurm_support import Staffed, logged, ran, slurm_run, stub, stub_sbatch

pytestmark = pytest.mark.usefixtures("fork_server")        # a foreman in this process, its workers forked

SETTINGS = {"lease": 30.0, "lost_after": 600.0}


def sacct_says(scratch, state: str) -> None:
    (scratch / "sacct.state").write_text(state + "\n", encoding="utf-8")


def plant(scratch, monkeypatch, tasks, *, merged=None, **settings) -> Staffed:
    """A Slurm launch whose foreman `f01` (job 5001, 4 CPUs) was submitted by the last overseer: adopted at start."""
    stub_sbatch(scratch, monkeypatch)
    stub(scratch, monkeypatch, "sacct", f'cat {scratch / "sacct.state"}')
    stub(scratch, monkeypatch, "scancel", "exit 0")
    sacct_says(scratch, "RUNNING|0:0|None")
    slurm_run(scratch, tasks, [point(t.point) for t in tasks if t.point], merged=merged or {"replace": 3},
              workers={4: 2})
    conn = workdb.open_db(scratch / "live" / "work.db")
    conn.execute("INSERT INTO staff(staff, launch, kind, size, state, submitted, job, slots) "
                 "VALUES ('f01', 1, 'foreman', 4, 'submitted', 0, '5001', 2)")
    conn.close()
    staff = Staffed(scratch, **{**SETTINGS, **settings})
    staff.logs = []
    real = staff.ov.log.log

    def log(crit, code, **args):
        staff.logs.append((code, args))
        return real(crit, code, **args)
    staff.ov.log.log = log
    return staff


class Peers:
    """Fake foremen and workers: DEALERs on the overseer's inproc desk."""

    def __init__(self, staff: Staffed):
        self.staff, self.socks = staff, {}

    async def say(self, who: str, body):
        ov = self.staff.ov
        if who not in self.socks:
            sock = self.staff.ctx.socket(zmq.DEALER)
            sock.setsockopt(zmq.IDENTITY, who.encode())
            sock.setsockopt(zmq.LINGER, 0)
            sock.connect("inproc://desk")
            self.socks[who] = sock
            ov.known.add(who.encode())
        sock = self.socks[who]
        await sock.send(wire.Sender(RUN, who).wrap(body))
        assert await ov.desk.poll(2000)
        ov.turn()
        ov.flush()
        assert await sock.poll(2000), f"{who} heard nothing"
        return wire.decode(await sock.recv()).body

    def close(self):
        for sock in self.socks.values():
            sock.close()


async def held(staff: Staffed, peers: Peers, name: str = "pa") -> wire.Assign:
    assert isinstance(await peers.say("f01", wire.Hello(who="f01", host="node7", pid=1, slots=2)), wire.Welcome)
    assign = await peers.say("w_01_001", wire.Want())
    assert assign.task == name
    await peers.say("w_01_001", wire.Started(task=name, fence=assign.fence))
    return assign


def test_a_suspect_task_waits_for_slurms_word_then_goes_back_and_its_foreman_is_replaced(scratch, monkeypatch):
    staff = plant(scratch, monkeypatch, [task("pa"), task("pb")])
    peers = Peers(staff)

    async def go(s):
        await held(s, peers)
        s.clock.t += 31_000                                            # its lease out: suspect
        await s.until(lambda: logged(scratch, "sacct"))
        await s.until(lambda: not s.ov.submitter.jobs["f01"].asking)
        assert row(s.ov.conn, "pa")["state"] == "suspect"              # Slurm says it runs: it waits
        assert logged(scratch, "scancel") == []
        assert logged(scratch, "sacct") == ["-n -P -X -j 5001 -o State,ExitCode,Reason"]
        s.ov.tend()
        assert len(logged(scratch, "sacct")) == 1                      # at most once a minute
        sacct_says(scratch, "NODE_FAIL|0:0|None")
        s.mono.t += 61
        await s.until(lambda: row(s.ov.conn, "pa")["state"] == "ready")
        pa = row(s.ov.conn, "pa")
        assert (pa["fence"], pa["tries"]) == (2, 0)
        assert s.ov.conn.execute("SELECT state, slurm FROM staff WHERE staff = 'f01'").fetchone() == ("lost",
                                                                                                     "NODE_FAIL")
        lost = [a for c, a in s.logs if c == "foreman.lost"]
        assert lost and lost[0]["host"] == "node7" and lost[0]["slurm"].startswith("NODE_FAIL")
        await s.until(lambda: any("--who f02" in line for line in logged(scratch, "sbatch")))
        peers.close()
    ran(go, staff)


def test_a_running_job_unheard_past_lost_after_is_cancelled_first(scratch, monkeypatch):
    staff = plant(scratch, monkeypatch, [task("pa")], lost_after=1.0)
    peers = Peers(staff)

    async def go(s):
        await held(s, peers)
        s.clock.t += 5_000                                             # unheard 5 s; its lease still good
        await s.until(lambda: logged(scratch, "scancel"))
        assert logged(scratch, "scancel") == ["5001"]
        assert row(s.ov.conn, "pa")["state"] == "running"              # its tasks wait for Slurm's word
        peers.close()
    ran(go, staff)


def test_past_replace_losses_of_a_size_is_a_failure_and_no_replacement(scratch, monkeypatch):
    staff = plant(scratch, monkeypatch, [task("pa"), task("pb")], merged={"replace": 0}, lost_after=1.0)
    peers = Peers(staff)

    async def go(s):
        await held(s, peers)
        sacct_says(scratch, "NODE_FAIL|0:0|None")
        s.clock.t += 5_000
        await s.until(lambda: any(c == "slurm.replace" for c, _ in s.logs))
        assert 4 in s.ov.submitter.given_up
        s.ov.tend()
        assert not any("--who f02" in line for line in logged(scratch, "sbatch"))
        peers.close()
    ran(go, staff)


def test_every_size_given_up_with_work_left_fails_that_work_and_the_run_ends(scratch, monkeypatch):
    """Round 63's review's probe: once the only size is given up, nothing more is submitted, f00 takes no
    foreman's task, and the run once waited for ever. Now its work fails, cause `slurm`, and the run is finished."""
    staff = plant(scratch, monkeypatch, [task("pa"), task("pb")], merged={"replace": 0}, lost_after=1.0)
    peers = Peers(staff)

    async def go(s):
        try:
            await held(s, peers)
            sacct_says(scratch, "NODE_FAIL|0:0|None")
            s.clock.t += 5_000
            await s.until(lambda: any(c == "slurm.no_foremen" for c, _ in s.logs))
            said = dict(s.logs)["slurm.no_foremen"]
            assert said["sizes"] == "4" and said["tasks"] == 2, said
            states = dict(s.ov.conn.execute("SELECT name, state FROM tasks").fetchall())
            assert states == {"pa": "failed", "pb": "failed"}, states
            tries = dict(s.ov.conn.execute("SELECT name, tries FROM tasks").fetchall())
            assert tries == {"pa": 0, "pb": 0}, tries
            assert s.ov.finished()
        finally:
            peers.close()                              # an open socket holds the context's term
    ran(go, staff)


def test_a_task_requeued_past_its_requeues_fails(scratch, monkeypatch):
    staff = plant(scratch, monkeypatch, [task("pa", max_requeues=0)], lost_after=1.0)
    peers = Peers(staff)

    async def go(s):
        await held(s, peers)
        sacct_says(scratch, "TIMEOUT|0:0|None")
        s.clock.t += 5_000
        await s.until(lambda: row(s.ov.conn, "pa")["state"] == "failed")
        assert s.ov.conn.execute("SELECT cause FROM tries WHERE task = (SELECT task FROM tasks WHERE name = 'pa') "
                                 "ORDER BY fence DESC").fetchone()[0] == "requeues"
        peers.close()
    ran(go, staff)


# ── walltime ───────────────────────────────────────────────────────────────────────────────────────────────

FAST = {"beat_min": 0.05, "beat_max": 0.2, "lost_after": 1.0, "publish_every": 0.0, "kill_grace": 2.0,
        "orphan_after": 60.0, "busy_wait": 1.0, "lease": 30.0}


@pytest.mark.parametrize("ends", ["its time", "scancel"])
def test_a_foreman_whose_job_ends_requeues_its_task_at_no_try(scratch, monkeypatch, ends):
    """Its walltime, or Slurm's SIGTERM (a `scancel`, a preemption, the time limit): the task is another foreman's."""
    script = 'case "$*" in *"--fence 1") exec sleep 30;; esac; exit 0'
    made(scratch, [sh("slow", script)], []).close()
    monkeypatch.setenv("SLURM_JOB_END_TIME", str(int(time.time()) + 3600))

    async def go():
        overseer = Overseer(scratch, 1, desk=f"ipc://{scratch}/o.desk", beats=f"ipc://{scratch}/o.beats",
                            workdir=scratch / "work", settings=FAST, complete=lambda spec: None)
        overseer.start()
        serving = asyncio.ensure_future(overseer.serve())
        foreman = Foreman(scratch, cores=1, workers="process", settings=FAST, rundir=scratch, stop_before=60.0)
        started = asyncio.get_running_loop().create_future()

        def saw(direction, who, body):
            if direction == "up" and isinstance(body, wire.Started) and not started.done():
                started.set_result(None)
        foreman.watchers.append(saw)
        running = asyncio.ensure_future(foreman.serve())
        try:
            await asyncio.wait_for(started, 60)
            if ends == "scancel":
                foreman.leave()
            else:
                os.environ["SLURM_JOB_END_TIME"] = str(int(time.time()) + 30)       # 30 s left, below stop_before
            return await asyncio.wait_for(running, 60)
        finally:
            running.cancel()
            overseer.stop()
            await asyncio.wait_for(serving, 30)
            overseer.close()

    assert asyncio.run(go()) == 0
    conn = workdb.read_only(scratch / "live" / "work.db")
    # its live holder requeued it: the fence moves at the next lease, not here (only a suspect's does, 01 § Leases)
    assert conn.execute("SELECT state, tries, requeues, fence FROM tasks").fetchone() == ("ready", 0, 1, 1)
    assert conn.execute("SELECT verdict, cause FROM tries WHERE fence = 1").fetchone() == ("requeued", "requeued")


# ── the login node's environment, on a compute node ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("gone", [("XDG_RUNTIME_DIR",), ("XDG_RUNTIME_DIR", "TMPDIR")])
def test_the_sockets_folder_is_one_this_node_has(scratch, monkeypatch, gone):
    """Slurm hands a job the environment of the shell that submitted it: /run/user/<uid>, and perhaps $TMPDIR, are the
    login node's, and no user may make them on a compute node."""
    from core.execution import overseer
    monkeypatch.setenv("TMPDIR", str(scratch))
    locked = scratch / "locked"
    locked.mkdir(mode=0o500)
    for var in gone:
        monkeypatch.setenv(var, str(locked / "2044"))
    folder = overseer.rundir("0123")
    try:
        assert folder == (scratch if "TMPDIR" not in gone else Path("/tmp")) / "heimdall-0123"
        assert folder.stat().st_mode & 0o777 == 0o700
    finally:
        folder.rmdir()
        locked.chmod(0o700)
