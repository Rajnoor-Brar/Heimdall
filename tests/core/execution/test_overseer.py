"""The overseer's core (round 62 P6a; design 31 · 01 § The overseer, § Leases and fences; 02 § Recovery), against fake
clients: DEALERs and a PUSH on `inproc://`, a synthetic `work.db`, the overseer's clock a test's own. Each step is
one turn, as `serve` makes it: the messages waiting handled in one transaction, then the replies sent.

- a task through the two-step commit, a repeated request answered as the first time, a stale fence denied;
- the order of assignment; `NoWork` only when nothing is left;
- `Busy` waits `busy_wait` and costs no try; a staff requeue costs no try; a task's own failure does, its last one
  fails what needs it;
- a sharded point at its quorum: its merge ready, its queued spare spared, its running spare cancelled;
- a lease expired is suspect, a beat naming it keeps it; Recovery's four steps from a planted state;
- one overseer a Run: a second is refused."""

from __future__ import annotations

import asyncio
import json
import threading

import pytest
import zmq
import zmq.asyncio

from core.execution import wire, workdb
from core.execution.overseer import Overseer
from core.primitives.errors import HeimdallError
from core.primitives.spec import Outcome, ToolOutcome, decode_outcome
from graphs import RUN, made, number, point, row, sharded, task

T0 = 1_800_000_000_000


class Clock:
    def __init__(self):
        self.t = T0

    def __call__(self) -> int:
        return self.t


class Staff:
    """An overseer and its fake clients, one context; every call one turn."""

    def __init__(self, record, *, complete=None, level=2, **settings):
        self.record, self.clock = record, Clock()
        self.ctx = zmq.asyncio.Context()
        self.ov = Overseer(record, 1, desk="inproc://desk", beats="inproc://beats", context=self.ctx,
                           settings=settings, level=level, workdir=record / "work", complete=complete or (lambda spec: None),
                           clock=self.clock)
        self.ov.start()
        self.clients: dict[str, tuple] = {}
        self.push = self.ctx.socket(zmq.PUSH)
        self.push.connect("inproc://beats")

    def client(self, who: str, run: str = RUN):
        if who not in self.clients:
            sock = self.ctx.socket(zmq.DEALER)
            sock.setsockopt(zmq.IDENTITY, who.encode())
            sock.setsockopt(zmq.LINGER, 0)
            sock.connect("inproc://desk")
            self.clients[who] = (sock, wire.Sender(run, who))
            if run == RUN:                                 # as if it said Hello first, as its foreman's would
                self.ov.known.add(who.encode())
        return self.clients[who]

    async def turn(self):
        self.ov.turn()
        self.ov.flush()

    async def say(self, who: str, body, *, reply: bool = True, run: str = RUN):
        sock, sender = self.client(who, run)
        await sock.send(sender.wrap(body))
        assert await self.ov.desk.poll(2000)
        await self.turn()
        if reply:
            return await self.hear(who)

    async def hear(self, who: str):
        sock = self.clients[who][0]
        assert await sock.poll(2000), f"{who} heard nothing"
        return wire.decode(await sock.recv()).body

    async def quiet(self, who: str) -> bool:
        return not await self.clients[who][0].poll(0)

    async def beat(self, body):
        await self.push.send(wire.Sender(RUN, body.who).wrap(body))
        assert await self.ov.beats.poll(2000)
        await self.turn()

    async def run_task(self, who: str, assign: wire.Assign, outcome=None):
        assert isinstance(await self.say(who, wire.Started(task=assign.task, fence=assign.fence)), wire.Ack)
        outcome = outcome or Outcome(verdict="done", tools={"pythia": ToolOutcome(exit=0)})
        assert isinstance(await self.say(who, wire.Commit(task=assign.task, fence=assign.fence, outcome=outcome)),
                          wire.CommitOk)
        assert isinstance(await self.say(who, wire.Committed(task=assign.task, fence=assign.fence)), wire.Ack)

    def close(self):
        for sock, _ in self.clients.values():
            sock.close()
        self.push.close()
        self.ov.close()
        self.ctx.term()


def staffed(scratch, tasks, points, *, plant=None, **kw):
    conn = made(scratch, tasks, points)
    if plant:
        plant(conn)
    conn.close()
    return Staff(scratch, **kw)


def ran(coroutine_of, staff: Staff):
    async def go():
        try:
            return await coroutine_of(staff)
        finally:
            staff.close()
    return asyncio.run(go())


FAILED = Outcome(verdict="failed", cause="failed", blamed="pythia", tools={"pythia": ToolOutcome(exit=1)})


# ── a task's life ──────────────────────────────────────────────────────────────────────────────────────────

def test_a_task_through_the_two_step_commit(scratch):
    staff = staffed(scratch, [task("pa"), task("post", stage="post", needs=["pa"])], [point("pa")])

    async def go(s):
        welcome = await s.say("f01", wire.Hello(who="f01", host="h", pid=1, slots=2))
        assert isinstance(welcome, wire.Welcome) and welcome.settings["id_widths"] == {"foreman": 2, "worker": 3}
        assign = await s.say("w_01_001", wire.Want())
        assert (assign.task, assign.fence, assign.attempt) == ("pa", 1, 1)
        assert row(s.ov.conn, "pa")["state"] == "leased"
        await s.say("w_01_001", wire.Started(task="pa", fence=1))
        assert row(s.ov.conn, "pa")["state"] == "running"
        commit = wire.Commit(task="pa", fence=1, outcome=Outcome(verdict="done"))
        assert await s.say("w_01_001", commit) == wire.CommitOk(task="pa", fence=1)
        assert row(s.ov.conn, "pa")["state"] == "committing"
        assert await s.say("w_01_001", commit) == wire.CommitOk(task="pa", fence=1)     # a repeat: the same answer
        assert row(s.ov.conn, "post")["state"] == "blocked"
        await s.say("w_01_001", wire.Committed(task="pa", fence=1))
        assert row(s.ov.conn, "pa")["state"] == "done" and row(s.ov.conn, "post")["state"] == "ready"
        assert s.ov.conn.execute("SELECT state FROM points WHERE point = 'pa'").fetchone()[0] == "complete"
        verdict, holder = s.ov.conn.execute("SELECT verdict, holder FROM tries WHERE fence = 1").fetchone()
        assert (verdict, holder) == ("done", "w_01_001")
        post = await s.say("w_01_001", wire.Want())
        await s.run_task("w_01_001", post)
        assert isinstance(await s.say("w_01_001", wire.Want()), wire.NoWork)       # nothing left
        s.ov.publish(force=True)

    ran(go, staff)
    published = workdb.read_only(scratch / "live" / "work.db")
    assert dict(published.execute("SELECT name, state FROM tasks")) == {"pa": "done", "post": "done"}
    endpoint = (scratch / "live" / "endpoint").read_text()
    assert f'run      = "{RUN}"' in endpoint and "seq      = 1" in endpoint


def test_a_stale_fence_is_denied_and_changes_nothing(scratch):
    staff = staffed(scratch, [task("pa")], [point("pa")])

    async def go(s):
        assign = await s.say("w_01_001", wire.Want())
        await s.say("w_01_001", wire.Started(task="pa", fence=assign.fence))
        before = row(s.ov.conn, "pa")
        denied = await s.say("w_01_002", wire.Commit(task="pa", fence=assign.fence + 1, outcome=Outcome(verdict="done")))
        assert isinstance(denied, wire.CommitDenied) and "not the live one" in denied.why
        assert isinstance(await s.say("w_01_002", wire.Commit(task="nope", fence=1, outcome=Outcome(verdict="done"))),
                          wire.CommitDenied)
        await s.say("w_01_002", wire.Committed(task="pa", fence=assign.fence + 1))
        await s.say("w_01_002", wire.Failed(task="pa", fence=0, outcome=FAILED))
        assert row(s.ov.conn, "pa") == before

    ran(go, staff)


def test_another_runs_staff_is_not_answered(scratch):
    staff = staffed(scratch, [task("pa")], [point("pa")])

    async def go(s):
        await s.say("w_01_001", wire.Want(), reply=False, run="another")
        assert await s.quiet("w_01_001") and not s.ov.parked
        assert row(s.ov.conn, "pa")["state"] == "ready"

    ran(go, staff)


def test_assignment_follows_the_order_and_waits_are_parked(scratch):
    staff = staffed(scratch, [task("pa", cost=1.0), task("pb", cost=5.0), task("pc", cost=3.0, cores=4),
                              task("post", stage="post", needs=["pa", "pb", "pc"])],
                    [point(p) for p in ("pa", "pb", "pc")])

    async def go(s):
        got = [(await s.say(f"w_01_00{i}", wire.Want())).task for i in (1, 2, 3)]
        assert got == ["pb", "pc", "pa"]                    # a worker takes a task whatever its cores (P0d)
        await s.say("w_01_004", wire.Want(), reply=False)
        assert await s.quiet("w_01_004") and [p.sender for p in s.ov.parked] == ["w_01_004"]

    ran(go, staff)


# ── what costs a try ───────────────────────────────────────────────────────────────────────────────────────

def test_busy_waits_and_costs_no_try(scratch):
    staff = staffed(scratch, [task("pa")], [point("pa")], busy_wait=60.0)

    async def go(s):
        assign = await s.say("w_01_001", wire.Want())
        await s.say("w_01_001", wire.Busy(task="pa", fence=assign.fence, key="k"))
        now = row(s.ov.conn, "pa")
        assert (now["state"], now["tries"], now["requeues"], now["not_before"]) == ("ready", 0, 0, T0 + 60_000)
        await s.say("w_01_001", wire.Want(), reply=False)
        assert await s.quiet("w_01_001")                               # parked till its wait passes
        assert s.ov._timeout_ms() <= 60_000 + 1
        s.clock.t = T0 + 60_000
        await s.turn()
        again = await s.hear("w_01_001")
        assert (again.task, again.fence) == ("pa", assign.fence + 1)
        verdicts = [v for (v,) in s.ov.conn.execute("SELECT verdict FROM tries ORDER BY fence")]
        assert verdicts == ["busy", None]

    ran(go, staff)


def test_a_requeue_costs_no_try_and_a_failure_does(scratch):
    staff = staffed(scratch, [task("pa", max_tries=2), task("pb"), task("post", stage="post", needs=["pa", "pb"])],
                    [point("pa"), point("pb")])

    async def go(s):
        first = await s.say("w_01_001", wire.Want())
        assert first.task == "pa"
        await s.say("f01", wire.Requeue(task="pa", fence=first.fence))
        assert (row(s.ov.conn, "pa")["tries"], row(s.ov.conn, "pa")["requeues"]) == (0, 1)
        for tries, state in ((1, "ready"), (2, "failed")):
            assign = await s.say("w_01_001", wire.Want())
            assert assign.task == "pa"
            await s.say("w_01_001", wire.Started(task="pa", fence=assign.fence))
            await s.say("w_01_001", wire.Failed(task="pa", fence=assign.fence, outcome=FAILED))
            assert (row(s.ov.conn, "pa")["state"], row(s.ov.conn, "pa")["tries"]) == (state, tries)
        assert row(s.ov.conn, "post")["state"] == "failed"                      # upstream
        assert s.ov.conn.execute("SELECT state FROM points WHERE point = 'pa'").fetchone()[0] == "failed"
        cause, blamed, outcome = s.ov.conn.execute(
            "SELECT t.cause, t.blamed, t.outcome FROM tries t JOIN tasks USING(task) WHERE name = 'pa' "
            "ORDER BY t.fence DESC").fetchone()
        assert (cause, blamed, decode_outcome(outcome).tools["pythia"].exit) == ("failed", "pythia", 1)
        assert (await s.say("w_01_001", wire.Want())).task == "pb"

    ran(go, staff)


# ── quorum ─────────────────────────────────────────────────────────────────────────────────────────────────

def test_at_quorum_the_merge_is_ready_and_the_spares_spared(scratch):
    shards, pc = sharded("pc", 4, 2)
    staff = staffed(scratch, shards, [pc])

    async def go(s):
        held = {}
        for w in ("w_01_001", "w_01_002", "w_01_003"):
            held[w] = await s.say(w, wire.Want())
        assert [a.task for a in held.values()] == ["pc/shards/s1", "pc/shards/s2", "pc/shards/s3"]
        await s.say("w_01_003", wire.Started(task="pc/shards/s3", fence=held["w_01_003"].fence))
        await s.run_task("w_01_001", held["w_01_001"])
        assert row(s.ov.conn, "pc/merge")["state"] == "blocked"
        failed_shard = held["w_01_002"]
        await s.say("w_01_002", wire.Started(task=failed_shard.task, fence=failed_shard.fence))
        failed = Outcome(verdict="failed", cause="failed", blamed="pythia")
        assert isinstance(await s.say("w_01_002", wire.Failed(task=failed_shard.task, fence=failed_shard.fence,
                                                              outcome=failed)), wire.Ack)
        again = await s.say("w_01_002", wire.Want())
        assert again.task == "pc/shards/s2"                     # its point most done first, its number next
        await s.run_task("w_01_002", again)
        assert row(s.ov.conn, "pc/shards/s4")["state"] == "spared"
        assert row(s.ov.conn, "pc/merge")["state"] == "ready"
        assert s.ov.conn.execute("SELECT state, shards_done FROM points").fetchone() == ("merging", 2)
        cancel = await s.hear("w_01_003")
        assert cancel == wire.Cancel(task="pc/shards/s3", fence=held["w_01_003"].fence,
                                     why="its point's quorum is met")
        await s.say("w_01_003", wire.Cancelled(task="pc/shards/s3", fence=held["w_01_003"].fence))
        assert row(s.ov.conn, "pc/shards/s3")["state"] == "cancelled"
        merge = await s.say("w_01_001", wire.Want())
        assert merge.task == "pc/merge"
        await s.run_task("w_01_001", merge)
        assert s.ov.conn.execute("SELECT state FROM points").fetchone()[0] == "complete"

    ran(go, staff)


def test_a_shard_failed_for_good_fails_its_point_only_below_quorum(scratch):
    shards, pc = sharded("pc", 2, 1)
    staff = staffed(scratch, [*shards, task("post", stage="post", needs=["pc/merge"])], [pc],
                    retry_spread=0)                        # its clock stands still

    async def go(s):
        for name in ("pc/shards/s1", "pc/shards/s2"):
            for _ in range(2):
                assign = await s.say("w_01_001", wire.Want())
                assert assign.task == name
                await s.say("w_01_001", wire.Started(task=name, fence=assign.fence))
                await s.say("w_01_001", wire.Failed(task=name, fence=assign.fence, outcome=FAILED))
            state = s.ov.conn.execute("SELECT state FROM points").fetchone()[0]
            assert state == ("open" if name.endswith("s1") else "failed")
        assert row(s.ov.conn, "pc/merge")["state"] == "failed" and row(s.ov.conn, "post")["state"] == "failed"

    ran(go, staff)


# ── leases and Recovery ────────────────────────────────────────────────────────────────────────────────────

def notices(record, code: str) -> list[dict]:
    from core.logging import read
    (stream,) = (record / "logs" / "001" / "staff").glob("overseer.*.avro")
    return [r["args"] for r in read.records(stream) if r["code"] == code]


async def fails(s, who: str, assign, times: int = 1):
    await s.say(who, wire.Started(task=assign.task, fence=assign.fence))
    await s.say(who, wire.Failed(task=assign.task, fence=assign.fence, outcome=FAILED))


@pytest.mark.parametrize("spares", ["last", "on_failure"])
def test_a_spare_steps_in_for_a_shard_failed_for_good(scratch, spares):
    """Two needed shards and two spares, beside another point: a retry steps none in, a failure for good one, which
    then goes in the order's place of a needed shard; the other waits."""
    shards, pc = sharded("pc", 4, 2, cost=5.0)
    staff = staffed(scratch, [*shards, task("pz")], [pc, point("pz")], spares=spares, level=4)

    async def go(s):
        spare = lambda n: s.ov.conn.execute("SELECT spare FROM tasks WHERE name = ?", (f"pc/shards/s{n}",)).fetchone()[0]
        first, second = await s.say("w_01_001", wire.Want()), await s.say("w_01_002", wire.Want())
        assert (first.task, second.task) == ("pc/shards/s1", "pc/shards/s2")
        await fails(s, "w_01_001", first)                                 # a retry is no failure
        assert (spare(3), spare(4)) == (1, 1)
        again = await s.say("w_01_001", wire.Want())
        assert again.task == "pc/shards/s1"
        await fails(s, "w_01_001", again)                                 # its tries spent
        assert (spare(3), spare(4)) == (0, 1)
        third = await s.say("w_01_001", wire.Want())
        assert third.task == "pc/shards/s3"                               # before pz, which costs less
        assert (await s.say("w_01_003", wire.Want())).task == "pz"
        await s.say("w_01_004", wire.Want(), reply=False)
        if spares == "last":
            assert (await s.hear("w_01_004")).task == "pc/shards/s4"
        else:
            assert await s.quiet("w_01_004")
        await s.run_task("w_01_002", second)
        await s.run_task("w_01_001", third)
        assert row(s.ov.conn, "pc/merge")["state"] in ("ready", "leased")
        if spares == "on_failure":
            assert row(s.ov.conn, "pc/shards/s4")["state"] == "spared"
    ran(go, staff)
    (said,) = notices(scratch, "shard.stepped_in")
    assert said["failed"] == "pc/shards/s1"


async def until_ready(s, name: str):
    """Turns until `name` is no longer blocked: the manifest is written in a thread first."""
    for _ in range(200):
        await s.turn()
        if row(s.ov.conn, name)["state"] != "blocked":
            return
        await asyncio.sleep(0.01)
    raise AssertionError(f"{name} is still blocked")


def merged_then_plots(scratch, monkeypatch, **settings):
    """A point of two needed shards and one spare, then the plots as the graph writes them: needing its merge. The
    Run has its configs/, so the plots wait for its manifest."""
    Slow(scratch, monkeypatch).go.set()
    shards, pc = sharded("pc", 3, 2)
    return staffed(scratch, [*shards, task("stats", stage="stats", needs=["pc/merge"], place="overseer")], [pc], **settings)


@pytest.mark.parametrize("ends", ["cancelled", "requeued", "failed"])
@pytest.mark.parametrize("spares", ["last", "on_failure"])
def test_the_plots_start_when_a_spare_is_the_last_to_end(scratch, monkeypatch, ends, spares):
    """The merge was done, then the spare it no longer needed ended: nothing looked again, and the Run waited for ever
    (a real study's three Runs, 2026-12-23). One sent back, by its worker or for another try, is spared, not run."""
    staff = merged_then_plots(scratch, monkeypatch, spares="last")

    async def go(s):
        held = [await s.say(f"w_01_00{i}", wire.Want()) for i in (1, 2, 3)]
        late = held[2]
        assert late.task == "pc/shards/s3"
        s.ov.settings["spares"] = spares
        await s.say("w_01_003", wire.Started(task=late.task, fence=late.fence))
        await s.run_task("w_01_001", held[0])
        await s.run_task("w_01_002", held[1])
        assert isinstance(await s.hear("w_01_003"), wire.Cancel)
        merge = await s.say("w_01_001", wire.Want())
        assert merge.task == "pc/merge"
        await s.run_task("w_01_001", merge)
        assert row(s.ov.conn, "stats")["state"] == "blocked"              # the spare still runs
        said = {"cancelled": wire.Cancelled(task=late.task, fence=late.fence),
                "requeued": wire.Requeue(task=late.task, fence=late.fence, cause="worker"),
                "failed": wire.Failed(task=late.task, fence=late.fence, outcome=FAILED)}[ends]
        await s.say("w_01_003", said)
        assert row(s.ov.conn, late.task)["state"] == ("cancelled" if ends == "cancelled" else "spared")
        await until_ready(s, "stats")
    ran(go, staff)


def test_a_spare_already_started_counts_and_steps_in_when_it_is_sent_back(scratch):
    shards, pc = sharded("pc", 4, 2)
    staff = staffed(scratch, shards, [pc])

    async def go(s):
        spare = lambda: [n for (n,) in s.ov.conn.execute("SELECT shard FROM tasks WHERE spare = 1 ORDER BY task")]
        held = [await s.say(f"w_01_00{i}", wire.Want()) for i in (1, 2, 3)]
        assert held[2].task == "pc/shards/s3"                             # a spare, by a worker with nothing else to do
        await fails(s, "w_01_001", held[0])
        await fails(s, "w_01_001", await s.say("w_01_001", wire.Want()))
        assert spare() == ["s3", "s4"]                                    # s2 and s3 going: the quorum may still come
        await s.say("w_01_003", wire.Requeue(task=held[2].task, fence=held[2].fence, cause="worker"))
        assert spare() == ["s4"]                                          # s3 is needed now
    ran(go, staff)


def test_a_new_overseer_counts_the_failed_shards_and_steps_spares_in(scratch):
    shards, pc = sharded("pc", 4, 2)
    staff = staffed(scratch, shards, [pc], plant=lambda conn: conn.execute(
        "UPDATE tasks SET state = 'failed' WHERE name IN ('pc/shards/s1', 'pc/shards/s2')"))
    try:
        assert staff.ov.conn.execute("SELECT count(*) FROM tasks WHERE spare = 1").fetchone()[0] == 0
    finally:
        staff.close()


def test_the_state_counts_the_spares_that_wait(scratch):
    shards, pc = sharded("pc", 4, 2)
    staff = staffed(scratch, shards, [pc])
    try:
        assert staff.ov.snapshot().points[0].shards.waiting == 2
    finally:
        staff.close()


def test_an_expired_lease_is_suspect_and_a_beat_keeps_it(scratch):
    staff = staffed(scratch, [task("pa")], [point("pa")], lease=120.0)

    async def go(s):
        assign = await s.say("w_01_001", wire.Want())
        await s.say("w_01_001", wire.Started(task="pa", fence=assign.fence))
        s.clock.t = T0 + 60_000
        await s.beat(wire.WorkerBeat(who="w_01_001", task="pa", fence=assign.fence, phase="compute"))
        assert s.ov.conn.execute("SELECT lease_until FROM tasks").fetchone()[0] == T0 + 180_000
        s.clock.t = T0 + 180_001
        await s.turn()
        assert row(s.ov.conn, "pa")["state"] == "suspect"
        await s.beat(wire.WorkerBeat(who="w_01_001", task="pa", fence=assign.fence, phase="compute"))
        assert row(s.ov.conn, "pa")["state"] == "running"

    ran(go, staff)


def test_a_suspect_tasks_live_holder_may_commit(scratch):
    """Round 62's review, R1: a lease expired, then its holder's `Commit` before any beat. The live fence is
    proof the holder lives (01 § Leases): the task runs again and commits. A stale fence is still denied."""
    staff = staffed(scratch, [task("pa")], [point("pa")], lease=120.0)

    async def go(s):
        assign = await s.say("w_01_001", wire.Want())
        await s.say("w_01_001", wire.Started(task="pa", fence=assign.fence))
        s.clock.t = T0 + 120_001
        await s.turn()
        assert row(s.ov.conn, "pa")["state"] == "suspect"
        stale = await s.say("w_01_002", wire.Commit(task="pa", fence=assign.fence + 1, outcome=Outcome(verdict="done")))
        assert isinstance(stale, wire.CommitDenied) and row(s.ov.conn, "pa")["state"] == "suspect"
        commit = wire.Commit(task="pa", fence=assign.fence, outcome=Outcome(verdict="done"))
        assert await s.say("w_01_001", commit) == wire.CommitOk(task="pa", fence=assign.fence)
        assert row(s.ov.conn, "pa")["state"] == "committing"
        await s.say("w_01_001", wire.Committed(task="pa", fence=assign.fence))
        assert row(s.ov.conn, "pa")["state"] == "done"

    ran(go, staff)


@pytest.mark.parametrize("message", ["failed", "cancelled", "requeue", "busy"])
def test_a_suspect_tasks_live_holder_may_end_it(scratch, message):
    """`Failed` costs its try and readies the task; `Cancelled` cancels it; `Requeue` and `Busy` ready it, costing no
    try."""
    staff = staffed(scratch, [task("pa", max_tries=3)], [point("pa")], lease=120.0)

    async def go(s):
        assign = await s.say("w_01_001", wire.Want())
        await s.say("w_01_001", wire.Started(task="pa", fence=assign.fence))
        s.clock.t = T0 + 120_001
        await s.turn()
        assert row(s.ov.conn, "pa")["state"] == "suspect"
        body = {"failed": wire.Failed(task="pa", fence=assign.fence, outcome=FAILED),
                "cancelled": wire.Cancelled(task="pa", fence=assign.fence),
                "requeue": wire.Requeue(task="pa", fence=assign.fence),
                "busy": wire.Busy(task="pa", fence=assign.fence, key="k")}[message]
        assert isinstance(await s.say("w_01_001", body), wire.Ack)
        now = row(s.ov.conn, "pa")
        assert (now["state"], now["tries"], now["requeues"]) == {
            "failed": ("ready", 1, 0), "cancelled": ("cancelled", 0, 0), "requeue": ("ready", 0, 1),
            "busy": ("ready", 0, 0)}[message]

    ran(go, staff)


def test_recovery_from_a_planted_state(scratch):
    """1. done, no `.complete` → ready; 2. ready, `.complete` → done; 3. held → suspect, then kept by its foreman's
    `Hello` or requeued without it; 4. a merge whose quorum is done → ready."""
    shards, pc = sharded("pc", 3, 2)
    tasks = [task("unmarked"), task("found"), task("kept"), task("lost"), *shards]

    def plant(conn):
        for name in ("unmarked", "pc/shards/s1", "pc/shards/s2"):
            workdb.transition(conn, number(conn, name), "done", 0, cause=workdb.FOUND)
        workdb.transition(conn, number(conn, "pc/shards/s3"), "spared", 0)
        for i, name in enumerate(("kept", "lost"), start=1):
            workdb.transition(conn, number(conn, name), "leased", 0, holder=f"w_01_00{i}", lease_until=T0, now=0)
            workdb.transition(conn, number(conn, name), "running", 1)

    staff = staffed(scratch, tasks, [point(p) for p in ("unmarked", "found", "kept", "lost")] + [pc], plant=plant,
                    complete=lambda spec: {"unmarked": False, "found": True}.get(spec.name))

    async def go(s):
        c = s.ov.conn
        assert (row(c, "unmarked")["state"], row(c, "unmarked")["fence"]) == ("ready", 1)
        assert row(c, "found")["state"] == "done"
        assert row(c, "kept")["state"] == row(c, "lost")["state"] == "suspect"
        assert row(c, "pc/merge")["state"] == "ready"
        assert c.execute("SELECT state FROM points WHERE point = 'pc'").fetchone()[0] == "merging"
        welcome = await s.say("f01", wire.Hello(who="f01", host="h", pid=1, slots=2, running=[("kept", 1),
                                                                                               ("gone", 4)]))
        assert (welcome.keep, welcome.abandon) == (["kept"], ["gone"])
        assert row(c, "kept")["state"] == "running"
        lost = row(c, "lost")
        assert (lost["state"], lost["requeues"], lost["tries"], lost["fence"]) == ("ready", 1, 0, 2)

    ran(go, staff)


def test_one_overseer_a_run(scratch):
    staff = staffed(scratch, [task("pa")], [point("pa")])
    try:
        pending = [scratch / "live" / name for name in ("work.db.123.tmp", "overseer.state.123.tmp")]
        for publishing in pending:
            publishing.write_bytes(b"the active overseer's pending publish")
        second = Overseer(scratch, 1, desk="inproc://other", beats="inproc://other-beats", workdir=scratch / "w2")
        with pytest.raises(HeimdallError, match="another overseer holds"):
            second.start()
        assert all(p.read_bytes() == b"the active overseer's pending publish" for p in pending)
    finally:
        staff.close()
    assert json.loads(workdb.meta(workdb.read_only(scratch / "live" / "work.db"))["id_widths"]) == {
        "foreman": 2, "worker": 3}


def test_a_connection_that_never_said_hello_is_not_answered(scratch):
    """A request queued for a predecessor and delivered to its successor by ZeroMQ's reconnect waits for its
    foreman's `Hello` (P6b): this overseer answers only the connections that greeted it."""
    staff = staffed(scratch, [task("pa")], [point("pa")])

    async def go(s):
        s.client("f01")
        s.ov.known.discard(b"f01")
        await s.say("f01", wire.Want(), reply=False)
        assert await s.quiet("f01") and not s.ov.parked
        assert isinstance(await s.say("f01", wire.Hello(who="f01", host="h", pid=1, slots=1)), wire.Welcome)
        assert (await s.say("f01", wire.Want())).task == "pa"

    ran(go, staff)


def test_a_successor_discards_only_interrupted_database_publishes(scratch):
    """A killed writer cannot clean its VACUUM's files; its successor owns them only after taking the lock."""
    made(scratch, [task("pa")], [point("pa")]).close()
    live = scratch / "live"
    stale = [live / name for name in ("work.db.123.tmp", "work.db.123.tmp-journal", "work.db.456.tmp-journal")]
    kept = [live / name for name in ("work.db.notes.tmp", "work.db.123.tmp.saved")]
    for path in stale + kept:
        path.write_bytes(b"unpublished")
    staff = Staff(scratch, level=5)
    try:
        assert not [p.name for p in stale if p.exists()]
        assert all(p.read_bytes() == b"unpublished" for p in kept)
        assert workdb.meta(workdb.read_only(live / "work.db"))["run"] == RUN
    finally:
        staff.close()
    from core.logging import read
    rows = [row for file in (scratch / "logs").rglob("*.avro") for row in read.records(file)
            if row["code"] == "run.leftover_removed"]
    assert {row["args"]["path"] for row in rows} == {str(p) for p in stale}
    assert all(row["crit"] == 0 for row in rows)


def test_a_successor_discards_only_interrupted_overseer_snapshots(scratch):
    """A SIGKILL between snapshot fsync and rename leaves a PID temp for the lock-owning successor."""
    made(scratch, [task("pa")], [point("pa")]).close()
    live = scratch / "live"
    stale = live / "overseer.state.123.tmp"
    kept = [live / "overseer.state.notes.tmp", live / "overseer.state.123.tmp.saved"]
    for path in [stale, *kept]:
        path.write_bytes(b"unfinished snapshot")
    staff = Staff(scratch)
    try:
        assert not stale.exists()
        assert all(p.read_bytes() == b"unfinished snapshot" for p in kept)
    finally:
        staff.close()


def test_sync_is_readied_after_a_failed_need_instead_of_failed_upstream(scratch):
    staff = staffed(scratch, [task("pa"), task("sync", stage="sync", needs=["pa"], place="stage")], [point("pa")])
    try:
        before = staff.ov._task("pa")
        workdb.transition(staff.ov.conn, before["task"], "failed", before["fence"], cause="upstream")
        staff.ov._failed(staff.ov._task("pa"), "upstream")
        staff.ov._ready_all()
        assert row(staff.ov.conn, "sync")["state"] == "ready"
    finally:
        staff.close()


def test_sync_is_readied_when_the_last_point_fails(scratch):
    """By messages alone: the failure was the last thing to end, and nothing looked after it."""
    staff = staffed(scratch, [task("pa", max_tries=1), task("sync", stage="sync", needs=["pa"], place="stage")], [point("pa")])

    async def go(s):
        await fails(s, "w_01_001", await s.say("w_01_001", wire.Want()))
        assert row(s.ov.conn, "pa")["state"] == "failed" and row(s.ov.conn, "sync")["state"] == "ready"
    ran(go, staff)


def test_the_working_copy_is_published_before_a_sync_is_handed_out(scratch):
    staff = staffed(scratch, [task("pa"), task("sync", stage="sync", needs=["pa"], place="stage")], [point("pa")])
    try:
        ov = staff.ov
        ov.publish(force=True)
        done = ov._task("pa")
        workdb.transition(ov.conn, done["task"], "done", done["fence"], cause=workdb.FOUND)
        sync = ov._task("sync")
        workdb.transition(ov.conn, sync["task"], "ready", sync["fence"])
        ov._lease(sync["task"], "w_01_001")
        ov.flush()
        conn = workdb.read_only(scratch / "live" / "work.db")
        assert dict(conn.execute("SELECT name, state FROM tasks")) == {"pa": "done", "sync": "leased"}
        conn.close()
    finally:
        staff.close()


def test_a_failed_sync_does_not_change_the_runs_verdict(scratch):
    staff = staffed(scratch, [task("sync", stage="sync", place="stage")], [])
    sync = staff.ov._task("sync")
    workdb.transition(staff.ov.conn, sync["task"], "failed", sync["fence"], cause="upstream")
    async def finish(s):
        await s.ov.end(zmq.asyncio.Poller())
        assert s.ov.verdict == "done"
    ran(finish, staff)


# ── the manifest: the Run planned again, beside the turns ──────────────────────────────────────────────────

class Slow:
    """`worker.planned_run` of a large Run: it ends when told, or after 3 s unheard."""

    def __init__(self, record, monkeypatch):
        from core.execution import worker
        from core.tools.planning import Planned
        (record / "configs").mkdir()
        self.go, self.told, self.none = threading.Event(), [], Planned(None, None, [], [], None, None, [])
        monkeypatch.setattr(worker, "planned_run", self)

    def __call__(self, record):
        self.told.append(self.go.wait(3))
        return self.none


def test_a_beat_is_heard_while_the_manifest_is_planned_and_post_waits_for_it(scratch, monkeypatch):
    slow = Slow(scratch, monkeypatch)
    staff = staffed(scratch, [task("pa"), task("post", stage="post", needs=["pa"])], [point("pa")])

    async def go(s):
        s.ov.submitter = Quiet()
        await s.run_task("w_01_001", await s.say("w_01_001", wire.Want()))
        assert not slow.told                               # the turn that ended the last point has been answered
        await s.say("w_01_001", wire.Want(), reply=False)
        await s.beat(wire.ForemanBeat(who="f01", slots=2))
        assert "f01" in s.ov.heard and row(s.ov.conn, "post")["state"] == "blocked"
        s.ov.tend()
        assert not s.ov.submitter.tended                   # no job sent with the planning's environment
        slow.go.set()
        for _ in range(200):
            await asyncio.sleep(0.01)
            await s.turn()
            if row(s.ov.conn, "post")["state"] != "blocked":
                break
        assert (await s.hear("w_01_001")).task == "post" and slow.told == [True]
        s.ov.tend()
        assert s.ov.submitter.tended

    ran(go, staff)


class Quiet:
    """A Submitter that sends nothing and says whether it was asked to."""
    tended = False

    def tend(self, ov) -> None:
        self.tended = True

    def ask(self, who) -> bool:
        return False


def test_the_end_hears_and_publishes_while_it_plans(scratch, monkeypatch):
    slow = Slow(scratch, monkeypatch)
    staff = staffed(scratch, [task("pa")], [point("pa")], state_every=0.01)

    async def go(s):
        await s.run_task("w_01_001", await s.say("w_01_001", wire.Want()))
        served = asyncio.create_task(s.ov.serve())
        before = s.ov.state_at
        for _ in range(100):
            await asyncio.sleep(0.01)
            if s.ov.phase == "draining" and s.ov.state_at > before:
                break
        assert s.ov.phase == "draining" and s.ov.state_at > before and not served.done()
        slow.go.set()
        await asyncio.wait_for(served, 5)
        assert slow.told == [True, True] and s.ov.verdict == "done" and s.ov.ended

    ran(go, staff)


def test_a_manifest_that_cannot_be_planned_is_said_and_stops_nothing(scratch, monkeypatch):
    from core.execution import worker
    (scratch / "configs").mkdir()

    def refuses(record):
        raise HeimdallError("no such card")
    monkeypatch.setattr(worker, "planned_run", refuses)
    staff = staffed(scratch, [task("pa"), task("post", stage="post", needs=["pa"])], [point("pa")])

    async def go(s):
        await s.run_task("w_01_001", await s.say("w_01_001", wire.Want()))
        post = await s.say("w_01_001", wire.Want(), reply=False)
        for _ in range(200):
            await asyncio.sleep(0.01)
            await s.turn()
            if row(s.ov.conn, "post")["state"] != "blocked":
                break
        assert (await s.hear("w_01_001")).task == "post" and post is None

    ran(go, staff)
    (said,) = notices(scratch, "run.manifest_unwritten")
    assert said["why"] == "no such card"


# ── a foreman that leaves (round 67 P0a2) ────────────────────────────────────────────────────────────────────

def test_a_foreman_that_is_leaving_is_given_nothing(scratch):
    """Its idle worker's `Want` waits when it says it leaves: the task it hands back is another foreman's, or waits."""
    async def go(s):
        await s.say("f01", wire.Hello(who="f01", slots=2))
        await s.say("f02", wire.Hello(who="f02", slots=1))
        held = await s.say("w_01_001", wire.Want())
        await s.say("w_01_002", wire.Want(), reply=False)              # idle: parked
        await s.say("f01", wire.Leaving(why="walltime"), reply=False)
        assert s.ov.conn.execute("SELECT state FROM staff WHERE staff = 'f01'").fetchone() == ("draining",)
        await s.say("f01", wire.Requeue(task="a", fence=held.fence, cause="requeued"))
        assert await s.quiet("w_01_002")
        await s.say("w_01_002", wire.Want(), reply=False)              # one that was on its way
        assert await s.quiet("w_01_002")
        assert row(s.ov.conn, "a")["state"] == "ready"
        again = await s.say("w_02_001", wire.Want())
        assert (again.task, again.fence) == ("a", 2)
        assert s.ov.conn.execute("SELECT requeues, tries FROM tasks").fetchone() == (1, 0)
    ran(go, staffed(scratch, [task("a")], [point("a")]))


@pytest.mark.parametrize("who", ["w_01_001", "f01"])
def test_a_bye_requeues_what_its_slots_still_hold(scratch, who):
    async def go(s):
        await s.say("f01", wire.Hello(who="f01", slots=1))
        await s.say("w_01_001", wire.Want())
        await s.say(who, wire.Bye(reason="drained"), reply=False)
        assert row(s.ov.conn, "a")["state"] == "ready"
        assert s.ov.conn.execute("SELECT requeues, tries FROM tasks").fetchone() == (1, 0)
        assert s.ov.conn.execute("SELECT verdict, cause FROM tries").fetchone() == ("requeued", "requeued")
    ran(go, staffed(scratch, [task("a")], [point("a")]))


# ── what a cancelled task leaves (design 36, P1) ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("cut", ["pa", "pc/shards/s1"])
def test_a_task_cancelled_by_an_ask_fails_what_needs_it_and_the_run_ends(scratch, cut):
    """`runs -c`: nothing behind the cancelled task is left waiting for ever, and the Run ends."""
    shards, pc = sharded("pc", 1, 1)
    chosen, points = ([task("pa")], [point("pa")]) if cut == "pa" else (shards, [pc])
    last = "pa" if cut == "pa" else "pc/merge"
    staff = staffed(scratch, [*chosen, task("post", stage="post", needs=[last])], points)

    async def go(s):
        held = await s.say("w_01_001", wire.Want())
        await s.say("w_01_001", wire.Started(task=cut, fence=held.fence))
        await s.say("w_01_001", wire.Cancelled(task=cut, fence=held.fence))
        assert row(s.ov.conn, cut)["state"] == "cancelled"
        assert row(s.ov.conn, "post")["state"] == "failed"
        assert s.ov.conn.execute("SELECT state FROM points").fetchone()[0] == "failed"
        assert s.ov.finished()

    ran(go, staff)


def test_tries_that_fail_together_do_not_start_together(scratch):
    """The first to fail in a minute goes back at once; each after it waits a random time, longer the more there are."""
    staff = staffed(scratch, [task(f"p{i}", max_tries=5) for i in range(6)], [point(f"p{i}") for i in range(6)],
                    retry_spread=10.0)

    async def go(s):
        held = [(f"w_01_00{i}", await s.say(f"w_01_00{i}", wire.Want())) for i in range(1, 7)]
        for who, assign in held:
            await s.say(who, wire.Started(task=assign.task, fence=assign.fence))
            await s.say(who, wire.Failed(task=assign.task, fence=assign.fence, outcome=FAILED))
        waits = [at and at - s.clock.t for (at,) in s.ov.conn.execute("SELECT not_before FROM tasks ORDER BY task").fetchall()]
        assert waits[0] is None and all(0 <= (w or 0) <= 10_000 * k for k, w in enumerate(waits)) and any(waits[1:])
        s.clock.t += 61_000
        again = await s.say("w_01_001", wire.Want())
        await s.say("w_01_001", wire.Started(task=again.task, fence=again.fence))
        await s.say("w_01_001", wire.Failed(task=again.task, fence=again.fence, outcome=FAILED))
        assert row(s.ov.conn, again.task)["not_before"] is None                    # alone in its minute
    ran(go, staff)
