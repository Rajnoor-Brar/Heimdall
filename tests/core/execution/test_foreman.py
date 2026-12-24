"""The foreman (round 62 P6b; design 31 · 01 § The foreman, 04 § Beats), between a real overseer and real workers:
`ipc://` in the test's scratch, the foreman and the overseer in the test's loop unless a test says otherwise.

- ids padded to the widths the Run sets (3 and 4 digits);
- process and inline workers run the fixture point to today's products;
- a worker `kill -9`ed mid-task is respawned and its task requeued, costing no try;
- an overseer process killed mid-run and started again gets the foreman's `Hello` with its running task, keeps it,
  and receives its held outcome;
- beats throttled: 1,000 changes in a second give at most three beats, the last carrying the newest state.

Every wait is on an event the foreman relays, with a timeout that names it."""

from __future__ import annotations

import asyncio
import json
import os
import signal
import subprocess
import sys
import time

import pytest
import zmq

from conftest import REPO
from core.execution import foreman as foremanmod
from core.execution import wire, workdb
from core.execution.foreman import Foreman, Slot, Throttle
from core.execution.overseer import Overseer
from fake_foreman import launch, spec_of
from graphs import made, point, sh
from helpers import trees  # noqa: F401  (a fixture)
from staff import differing, products, read_root, read_yoda, today  # noqa: F401

pytestmark = pytest.mark.usefixtures("fork_server")        # a foreman in this process, its workers forked

FAST = {"beat_min": 0.05, "beat_max": 0.2, "lost_after": 1.0, "publish_every": 0.0, "kill_grace": 2.0,
        "orphan_after": 60.0, "busy_wait": 1.0, "lease": 30.0}


class Events:
    """What a foreman relays, as (direction, worker, body), awaited by a predicate."""

    def __init__(self, foreman: Foreman):
        self.seen: list[tuple[str, str, wire.Message]] = []
        self.waiting: list = []
        self.hooks: list = []
        foreman.watchers.append(self.saw)

    def saw(self, direction: str, who: str, body) -> None:
        self.seen.append((direction, who, body))
        for hook in list(self.hooks):
            if hook(direction, who, body):
                self.hooks.remove(hook)
        for want, n, future in list(self.waiting):
            if not future.done() and self.count(want) >= n:
                future.set_result(None)

    def count(self, want) -> int:
        return sum(1 for d, w, b in self.seen if want(d, w, b))

    async def wait(self, want, what: str, n: int = 1, timeout: float = 30.0) -> None:
        if self.count(want) >= n:
            return
        future = asyncio.get_running_loop().create_future()
        self.waiting.append((want, n, future))
        try:
            await asyncio.wait_for(future, timeout)
        except TimeoutError:
            raise AssertionError(f"waited {timeout} s for {what}; seen {[(d, w, type(b).__name__) for d, w, b in self.seen]}") from None


def up(kind):
    return lambda d, w, b: d == "up" and isinstance(b, kind)


def endpoints(folder) -> dict:
    return dict(desk=f"ipc://{folder}/o.desk", beats=f"ipc://{folder}/o.beats")


async def staffed(scratch, record, *, workers: str, cores: int, until, n: int = 1):
    """An overseer and a foreman over `record`'s work.db until `n` events match `until`; then `Quit`. The foreman's
    slots, its exit code and its events."""
    overseer = Overseer(record, 1, **endpoints(scratch), workdir=scratch / "work", settings=FAST,
                        complete=lambda spec: None)
    overseer.start()
    serving = asyncio.ensure_future(overseer.serve())
    foreman = Foreman(record, cores=cores, workers=workers, settings=FAST, rundir=scratch)
    events = Events(foreman)
    running = asyncio.ensure_future(foreman.serve())
    try:
        await events.wait(until, f"{n} of what the test waits for", n=n, timeout=600)
        foreman.quit()
        code = await asyncio.wait_for(running, 60)
    finally:
        running.cancel()
        overseer.stop()
        await asyncio.wait_for(serving, 30)
        overseer.close()
    return foreman, code, events


# ── names ──────────────────────────────────────────────────────────────────────────────────────────────────

def test_ids_are_padded_to_the_runs_widths(scratch):
    made(scratch, [sh("a", "exit 0"), sh("b", "exit 0")], [], widths={"foreman": 3, "worker": 4}).close()
    foreman, code, events = asyncio.run(staffed(scratch, scratch, workers="inline", cores=2,
                                                until=up(wire.Committed), n=2))
    assert code == 0 and foreman.who == "f001"
    assert [s.who for s in foreman.slots] == ["w_001_0001", "w_001_0002"]
    conn = workdb.read_only(scratch / "live" / "work.db")
    assert dict(conn.execute("SELECT name, state FROM tasks")) == {"a": "done", "b": "done"}
    assert {h for (h,) in conn.execute("SELECT holder FROM tries")} <= {"w_001_0001", "w_001_0002"}
    assert conn.execute("SELECT staff FROM staff WHERE kind = 'foreman'").fetchall() == [("f001",)]
    assert (scratch / "logs" / "001" / "staff" / "f001").is_dir()


# ── the fixture point ──────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.usefixtures("trees", "work_built")
@pytest.mark.parametrize("workers", ["process", "inline"])
def test_process_and_inline_workers_run_the_fixture_point_alike(scratch, today, workers):
    run = launch()
    name, _ = spec_of(run)
    conn = workdb.open_db(run.record / "live" / "work.db")
    for task, other, state, fence in conn.execute("SELECT task, name, state, fence FROM tasks ORDER BY task").fetchall():
        if other != name and state != "done":                 # the point alone: the rest are not this round's
            workdb.transition(conn, task, "done", fence, cause=workdb.FOUND)
    task, state, fence, cores = conn.execute("SELECT task, state, fence, cores FROM tasks WHERE name = ?",
                                             (name,)).fetchone()
    if state == "blocked":
        workdb.transition(conn, task, "ready", fence)
    conn.close()
    foreman, code, events = asyncio.run(staffed(scratch, run.record, workers=workers, cores=cores,
                                                until=up(wire.Committed)))
    assert code == 0
    assert all(b.outcome.verdict == "done" for d, w, b in events.seen if isinstance(b, wire.Commit))
    assert (foreman.snapshot().totals.done, foreman.snapshot().totals.failed) == (1, 0)
    ours, theirs = products(scratch / "results"), products(today / "results")
    assert ours.keys() == theirs.keys() and ours
    for product in ours:
        read = read_yoda if product.endswith(".yoda") else read_root
        assert not differing(read(ours[product]), read(theirs[product])), product


# ── a worker's death ───────────────────────────────────────────────────────────────────────────────────────

def test_a_worker_killed_mid_task_is_respawned_and_its_task_requeued_at_no_try(scratch):
    pidfile = scratch / "tool.pid"
    script = f'case "$*" in *"--fence 1") echo $$ > {pidfile}; exec sleep 30;; esac; exit 0'
    made(scratch, [sh("slow", script)], []).close()

    async def go():
        overseer = Overseer(scratch, 1, **endpoints(scratch), workdir=scratch / "work", settings=FAST,
                            complete=lambda spec: None)
        overseer.start()
        serving = asyncio.ensure_future(overseer.serve())
        foreman = Foreman(scratch, cores=1, workers="process", settings=FAST, rundir=scratch)
        events = Events(foreman)
        killed = []

        def kill(direction, who, body):
            if direction == "up" and isinstance(body, wire.Started):
                killed.append(foreman.slot_of(who).process.pid)
                os.kill(killed[0], signal.SIGKILL)
                return True
            return False

        events.hooks.append(kill)
        running = asyncio.ensure_future(foreman.serve())
        try:
            await events.wait(up(wire.Committed), "the requeued task committed by the respawned worker")
            slot = foreman.slots[0]
            assert (slot.part, slot.respawns) == (2, 1) and slot.process.pid != killed[0]
            foreman.quit()
            assert await asyncio.wait_for(running, 60) == 0
        finally:
            running.cancel()
            overseer.stop()
            await asyncio.wait_for(serving, 30)
            overseer.close()
            if pidfile.exists():
                with _gone():
                    os.kill(int(pidfile.read_text()), signal.SIGKILL)
        return events

    events = asyncio.run(go())
    conn = workdb.read_only(scratch / "live" / "work.db")
    assert conn.execute("SELECT state, tries, requeues, fence FROM tasks").fetchone() == ("done", 0, 1, 2)
    assert [r for r in conn.execute("SELECT fence, verdict, cause FROM tries ORDER BY fence")] == [
        (1, "requeued", "worker"), (2, "done", None)]
    assert [type(b).__name__ for d, w, b in events.seen if d == "up"].count("Started") == 2


def _going(foreman_slot, exitcode):
    """A worker's process that has gone, as `_died` finds it: no sentinel in the loop, its code."""
    class Gone:
        sentinel, pid = os.open(os.devnull, os.O_RDONLY), 4242
        def join(self, timeout=None): pass
    Gone.exitcode = exitcode
    foreman_slot.process = Gone()
    return foreman_slot.process


@pytest.mark.parametrize("code, bye, died", [(0, 0.05, False), (0, None, True), (1, 0.05, True)])
def test_a_worker_that_said_bye_is_never_said_to_have_died(scratch, monkeypatch, code, bye, died):
    """Its process may be seen gone before its `Bye` is read: an exit 0 waits for it, `BYE_WAIT` at most."""
    monkeypatch.setattr(foremanmod, "BYE_WAIT", 0.3)

    class Log:
        said: list = []
        def log(self, crit, code, **fields): self.said.append((code, fields))

    async def go():
        foreman = Foreman(scratch, cores=1, workers="process", settings=FAST, rundir=scratch)
        foreman.who, foreman.log, foreman.ending = "f001", Log(), True
        slot = Slot(1, "w_001_0001")
        foreman.slots = [slot]
        Log.said = []
        process = _going(slot, code)
        foreman._died(slot, process)
        if bye is not None:
            await asyncio.sleep(bye)
            slot.ended = True                          # what `_from_workers` does at its Bye
        await asyncio.sleep(0.5)
        os.close(process.sentinel)
        return Log.said, slot

    said, slot = asyncio.run(go())
    assert [c for c, _ in said] == (["worker.died"] if died else [])
    assert slot.ended and slot.closed == died
    if died:
        assert said[0][1]["worker"] == "w_001_0001" and said[0][1]["how"] == f"exit {code}"


def test_a_tools_row_says_what_it_does():
    row = Foreman._tool_row(Slot(1, "w_001_0001"), 0, wire.ToolBeat(tag="rivet", phase="analysing", count=3))
    assert (row.tag, row.phase, row.state, row.count) == ("rivet", "analysing", "running", 3)


# ── leaving (round 67 P0a2) ─────────────────────────────────────────────────────────────────────────────────

async def _leaving(scratch, ends: str, monkeypatch) -> tuple[Foreman, Events]:
    """A foreman of two process workers, one running the only task, the other idle and stopped (`SIGSTOP`) as the
    foreman leaves, by Slurm's SIGTERM or by its walltime; it is let go on once the task was handed back."""
    monkeypatch.setenv("SLURM_JOB_END_TIME", str(int(time.time()) + 3600))
    overseer = Overseer(scratch, 1, **endpoints(scratch), workdir=scratch / "work", settings=FAST,
                        complete=lambda spec: None)
    overseer.start()
    serving = asyncio.ensure_future(overseer.serve())
    foreman = Foreman(scratch, cores=2, workers="process", settings=FAST, rundir=scratch, stop_before=60.0, slots=2)
    events = Events(foreman)
    running = asyncio.ensure_future(foreman.serve())
    try:
        await events.wait(up(wire.Started), "the task started", timeout=60)
        await events.wait(up(wire.Want), "both workers asked", n=2, timeout=60)
        idle = next(s for s in foreman.slots if s.task is None)
        await asyncio.sleep(0.3)                       # its Want is the overseer's by now
        os.kill(idle.process.pid, signal.SIGSTOP)
        try:
            if ends == "SIGTERM":
                foreman.leave()
            else:
                monkeypatch.setenv("SLURM_JOB_END_TIME", str(int(time.time()) + 30))
            await events.wait(up(wire.Cancelled), "the task cancelled")
            await asyncio.sleep(0.5)
        finally:
            os.kill(idle.process.pid, signal.SIGCONT)
        assert await asyncio.wait_for(running, 60) == 0
        await asyncio.sleep(0.3)
    finally:
        running.cancel()
        overseer.stop()
        await asyncio.wait_for(serving, 30)
        overseer.close()
    return foreman, events


@pytest.mark.parametrize("ends", ["SIGTERM", "walltime"])
def test_a_task_handed_back_is_not_given_to_the_foreman_that_leaves(scratch, monkeypatch, ends):
    made(scratch, [sh("slow", 'case "$*" in *"--fence 1") exec sleep 30;; esac; exit 0')], []).close()
    foreman, events = asyncio.run(_leaving(scratch, ends, monkeypatch))
    conn = workdb.read_only(scratch / "live" / "work.db")
    assert conn.execute("SELECT state, tries, requeues, fence FROM tasks").fetchone() == ("ready", 0, 1, 1)
    assert conn.execute("SELECT count(*) FROM tries").fetchone() == (1,)
    assert conn.execute("SELECT state FROM staff WHERE staff = 'f01'").fetchone() == ("gone",)


def test_a_task_handed_back_while_there_is_no_overseer_is_requeued_by_the_next(scratch):
    """Round 67 P0a1's drill: the `Requeue` was lost with the overseer, and the `Cancelled` its worker says, which the
    next overseer does hear, left the shard cancelled and its merge waiting for ever: the worker still held the task,
    slow to let go, as the foreman said Hello."""
    made(scratch, [sh("slow", "trap '' TERM; for i in $(seq 300); do sleep 0.1; done")], []).close()

    def overseen():
        overseer = Overseer(scratch, 1, **endpoints(scratch), workdir=scratch / "work", settings=FAST,
                            complete=lambda spec: None)
        overseer.start()
        return overseer, asyncio.ensure_future(overseer.serve())

    async def go():
        overseer, serving = overseen()
        foreman = Foreman(scratch, cores=1, workers="process", settings=FAST, rundir=scratch, slots=1)
        events = Events(foreman)
        running = asyncio.ensure_future(foreman.serve())
        try:
            await events.wait(up(wire.Started), "the task started", timeout=60)
            await asyncio.sleep(0.3)
            overseer.stop()
            await asyncio.wait_for(serving, 30)
            overseer.close()
            foreman.leave()
            overseer, serving = overseen()
            await events.wait(up(wire.Cancelled), "the task cancelled")
            assert foreman.seq == 2 and foreman.welcome.keep == ["slow"]      # Hello came first
            assert await asyncio.wait_for(running, 60) == 0
            await asyncio.sleep(0.3)
        finally:
            running.cancel()
            overseer.stop()
            await asyncio.wait_for(serving, 30)
            overseer.close()

    asyncio.run(go())
    conn = workdb.read_only(scratch / "live" / "work.db")
    assert conn.execute("SELECT state, tries, requeues FROM tasks").fetchone() == ("ready", 0, 1)


def test_a_slot_that_is_committing_is_let_finish(scratch):
    """`leave` between a worker's `Commit` and its `Committed`: the point is done, not made again."""
    made(scratch, [sh("a", "exit 0")], []).close()

    async def go():
        overseer = Overseer(scratch, 1, **endpoints(scratch), workdir=scratch / "work", settings=FAST,
                            complete=lambda spec: None)
        overseer.start()
        serving = asyncio.ensure_future(overseer.serve())
        foreman = Foreman(scratch, cores=1, workers="inline", settings=FAST, rundir=scratch)
        events = Events(foreman)

        def committing(direction, who, body) -> bool:
            if direction == "up" and isinstance(body, wire.Commit):
                asyncio.get_running_loop().call_soon(foreman.leave)
                return True
            return False
        events.hooks.append(committing)
        running = asyncio.ensure_future(foreman.serve())
        try:
            assert await asyncio.wait_for(running, 60) == 0
            await asyncio.sleep(0.3)
        finally:
            running.cancel()
            overseer.stop()
            await asyncio.wait_for(serving, 30)
            overseer.close()
        assert not events.count(lambda d, w, b: d == "down" and isinstance(b, wire.Cancel))

    asyncio.run(go())
    conn = workdb.read_only(scratch / "live" / "work.db")
    assert conn.execute("SELECT state, requeues FROM tasks").fetchone() == ("done", 0)


class _gone:
    def __enter__(self):
        return self

    def __exit__(self, kind, *rest):
        return kind is ProcessLookupError


# ── the overseer's death ───────────────────────────────────────────────────────────────────────────────────

def _overseer_process(scratch, workdir: str):
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [str(REPO / "framework"),
                                                                        os.environ.get("PYTHONPATH")]))}
    return subprocess.Popen([sys.executable, "-m", "core.execution.overseer", str(scratch), "--attempt", "1",
                             "--desk", endpoints(scratch)["desk"], "--beats", endpoints(scratch)["beats"],
                             "--workdir", str(scratch / workdir), "--settings", json.dumps(FAST)],
                            env=env, stdin=subprocess.DEVNULL)


def test_an_overseer_killed_and_started_again_keeps_the_running_task_and_takes_its_held_outcome(scratch):
    go_file = scratch / "go"
    made(scratch, [sh("held", f"while [ ! -e {go_file} ]; do sleep 0.05; done")], []).close()
    processes = []

    async def go():
        processes.append(_overseer_process(scratch, "w1"))
        foreman = Foreman(scratch, cores=1, workers="inline", settings=FAST, rundir=scratch)
        events = Events(foreman)

        def at_started(direction, who, body):
            if direction == "up" and isinstance(body, wire.Started):
                go_file.touch()                                    # the task may end now
                return True
            return False

        def at_commit(direction, who, body):
            if direction == "up" and isinstance(body, wire.Commit):
                processes[0].kill()                                # mid-run, by SIGKILL, before it hears the Commit
                processes[0].wait()
                processes.append(_overseer_process(scratch, "w2"))  # the outcome held: a successor starts
                return True
            return False

        events.hooks += [at_started, at_commit]
        running = asyncio.ensure_future(foreman.serve())
        try:
            await events.wait(lambda d, w, b: d == "down" and isinstance(b, wire.CommitOk), "the held Commit's CommitOk")
            await events.wait(up(wire.Committed), "Committed")
            assert foreman.seq == 2 and foreman.welcome.keep == ["held"] and foreman.welcome.abandon == []
            foreman.quit()
            assert await asyncio.wait_for(running, 60) == 0
        finally:
            running.cancel()

    try:
        asyncio.run(go())
    finally:
        for process in processes:
            try:                                           # the successor ends on its own once the Run is done: a
                process.wait(60)                           # signal while it publishes work.db leaves its .tmp (loaded)
            except subprocess.TimeoutExpired:
                process.send_signal(signal.SIGTERM)
                process.wait(30)
    conn = workdb.read_only(scratch / "live" / "work.db")
    assert conn.execute("SELECT state, tries, requeues, fence FROM tasks").fetchone() == ("done", 0, 0, 1)
    assert conn.execute("SELECT fence, verdict, holder FROM tries").fetchall() == [(1, "done", "w_01_001")]
    assert conn.execute("SELECT seq FROM staff WHERE kind = 'overseer'").fetchall() == [(2,)]
    assert conn.execute("SELECT ended IS NOT NULL, verdict FROM launches").fetchall() == [(1, "done")]
    assert sorted(p.name for p in (scratch / "live").iterdir()) == ["work.db"]       # the end: work.db alone (P6c)
    kept = scratch / "logs" / "001" / "state"                                       # laid out as in live/ (06)
    assert sorted(p.name for p in kept.iterdir()) == ["foremen", "overseer.state"]
    assert [p.name for p in (kept / "foremen").iterdir()] == ["f01.state"]
    ends = [json.loads(line) for line in (scratch / "logs" / "attempts.jsonl").read_text().splitlines()]
    assert [(e["kind"], e["verdict"], e["by"]) for e in ends] == [("end", "done", "overseer")]


# ── a message that lands just before a send ────────────────────────────────────────────────────────────────

async def _heard_after_a_send(scratch, *, down: bool) -> list:
    """A foreman's own reading loop on bare peers. A message lands while the loop runs another callback, then the
    foreman sends on that socket: what its reading loop then hears within a second."""
    foreman = Foreman(scratch, who="f01", workers="inline", settings=FAST, up=(f"ipc://{scratch}/o.desk",
                                                                                f"ipc://{scratch}/o.beats"))
    foreman.run, foreman.attempt = "r", 1
    context, heard = foreman.context, []
    overseer = wire.socket(context, zmq.ROUTER)
    overseer.bind(f"ipc://{scratch}/o.desk")
    foreman._connect()
    foreman._welcomed(wire.Welcome(who="f01", settings={}, keep=[], abandon=[]))
    foreman._bind()
    foreman.slots = [Slot(1, "w_01_001", task=("a", 1))]
    worker = wire.socket(context, zmq.DEALER, identity="w_01_001")
    worker.connect(foreman.desk_at)
    foreman.watchers.append(lambda direction, who, body: heard.append(type(body).__name__))
    said = wire.Sender("r", "w_01_001")
    reading = asyncio.ensure_future(foreman._from_workers() if down else foreman._from_up())
    try:
        foreman._up_now.send(foreman.sender.wrap(wire.Bye(reason="known")))      # the ROUTER learns its peer
        ident, _ = await asyncio.wait_for(overseer.recv_multipart(), 5)
        await worker.send(said.wrap(wire.Started(task="a", fence=1)))            # and the desk its worker
        if down:
            async with asyncio.timeout(5):
                while not heard:
                    await asyncio.sleep(0.01)
        await asyncio.sleep(0.1)                                                 # the loop idle, both waiting
        heard.clear()
        if down:
            zmq.Socket.shadow(worker.underlying).send(said.wrap(wire.Cancelled(task="a", fence=1)))
        else:
            zmq.Socket.shadow(overseer.underlying).send_multipart(
                [ident, wire.Sender("r", "o").wrap(wire.Cancel(task="a", fence=1), to="w_01_001")])
        time.sleep(0.02)                                                         # it lands; the loop has not turned
        if down:
            foreman._down(foreman.slots[0], wire.Pause())
        else:
            foreman._send_up(wire.Requeue(task="b", fence=1, cause="worker"))
        await asyncio.sleep(1.0)
        return heard
    finally:
        reading.cancel()
        await asyncio.gather(reading, return_exceptions=True)
        for sock in (overseer, worker, foreman.up, foreman.up_beats, foreman.desk, foreman.beats):
            sock.close()


def test_a_message_that_lands_just_before_a_send_up_is_heard(scratch):
    assert asyncio.run(_heard_after_a_send(scratch, down=False)) == ["Cancel"]


def test_a_message_that_lands_just_before_a_send_down_is_heard(scratch):
    assert asyncio.run(_heard_after_a_send(scratch, down=True)) == ["Pause", "Cancelled"]


# ── beats ──────────────────────────────────────────────────────────────────────────────────────────────────

class Loop:
    """A fake clock and its `call_later`."""

    def __init__(self):
        self.now, self.due = 0.0, []

    def later(self, delay, fn):
        handle = _Handle(self.now + delay, fn)
        self.due.append(handle)
        return handle

    def advance(self, to: float) -> None:
        for handle in sorted(self.due, key=lambda h: h.at):
            if handle.at <= to and not handle.cancelled:
                self.now = handle.at
                handle.cancelled = True
                handle.fn()
        self.now = to


class _Handle:
    def __init__(self, at, fn):
        self.at, self.fn, self.cancelled = at, fn, False

    def cancel(self):
        self.cancelled = True


def test_a_thousand_changes_in_a_second_give_at_most_three_beats_the_last_the_newest():
    loop, state, sent = Loop(), {"n": 0}, []
    throttle = Throttle(0.5, 5.0, lambda: sent.append((loop.now, state["n"])), clock=lambda: loop.now,
                        later=loop.later)
    for n in range(1, 1001):
        loop.advance(n / 1000)
        state["n"] = n
        throttle.changed()
    loop.advance(2.0)
    assert len(sent) <= 3 and sent[-1][1] == 1000, sent
    assert all(b - a >= 0.5 - 1e-9 for (a, _), (b, _) in zip(sent, sent[1:]))
    throttle.tick()
    assert len(sent) <= 3                                           # beat_max has not passed
    loop.advance(sent[-1][0] + 5.0)
    throttle.tick()
    assert sent[-1] == (loop.now, 1000)                             # liveness: a beat at beat_max


def test_a_stopped_throttle_sends_nothing_more():
    """A foreman told to go closes its sockets within `beat_min` of its last change: the trailing beat goes with them."""
    async def go() -> int:
        sent = []
        throttle = Throttle(0.05, 5.0, lambda: sent.append(1))
        throttle.changed()                                     # at once
        throttle.changed()                                     # the trailing one, scheduled
        throttle.stop()
        throttle.changed()
        throttle.tick()
        await asyncio.sleep(0.15)
        return len(sent)
    assert asyncio.run(go()) == 1


def test_a_foreman_that_closes_stops_its_throttle(scratch):
    foreman = Foreman(scratch, cores=1, workers="inline", settings=FAST, rundir=scratch)
    sent = []
    foreman.throttle = Throttle(0.05, 5.0, lambda: sent.append(1))
    sock = zmq.Context.instance().socket(zmq.PUSH)
    foreman.desk = foreman.beats = foreman.up = foreman.up_beats = sock
    foreman._close()
    foreman.throttle.changed()
    assert sent == []


def test_a_foreman_starts_its_workers_one_after_another(scratch, monkeypatch):
    """`start_every` apart, and none after it was told to end: it leaves without them."""
    began: list[tuple[int, float]] = []

    async def go(end_after: int | None) -> Foreman:
        foreman = Foreman(scratch, cores=4, workers="inline", settings={**FAST, "start_every": 0.05}, slots=4)
        foreman.settings.setdefault("start_every", 0.05)
        foreman.slots = [Slot(n, f"w_01_00{n}") for n in range(1, 5)]
        foreman._done = asyncio.Event()

        def spawn(slot):
            began.append((slot.number, time.monotonic()))
            foreman.ending = foreman.ending or slot.number == end_after
        monkeypatch.setattr(foreman, "_spawn", spawn)
        await foreman._start_all()
        return foreman
    asyncio.run(go(None))
    assert [n for n, _ in began] == [1, 2, 3, 4]
    assert all(b - a >= 0.045 for (_, a), (_, b) in zip(began, began[1:]))
    began.clear()
    foreman = asyncio.run(go(2))
    assert [n for n, _ in began] == [1, 2] and [s.ended for s in foreman.slots] == [False, False, True, True]


def test_a_foreman_that_cannot_start_a_worker_ends_with_the_error(scratch, monkeypatch):
    made(scratch, [sh("a", "exit 0")], []).close()

    def spawn(self, slot):
        raise BlockingIOError("no more processes")
    monkeypatch.setattr(Foreman, "_spawn", spawn)

    async def go():
        overseer = Overseer(scratch, 1, **endpoints(scratch), workdir=scratch / "work", settings=FAST,
                            complete=lambda spec: None)
        overseer.start()
        serving = asyncio.ensure_future(overseer.serve())
        try:
            await asyncio.wait_for(Foreman(scratch, cores=2, workers="inline", settings=FAST, rundir=scratch).serve(), 20)
        finally:
            overseer.stop()
            await asyncio.wait_for(serving, 30)
            overseer.close()
    with pytest.raises(BlockingIOError, match="no more processes"):
        asyncio.run(go())


def test_a_worker_that_joins_as_its_foreman_ends_is_told_to_leave(scratch, monkeypatch):
    """A `Quit` sent before the worker had its socket reaches nobody: its first `Want` is answered by a `Drain`."""
    import zmq
    import zmq.asyncio
    made(scratch, [sh("a", "exit 0")], []).close()
    monkeypatch.setattr(Foreman, "_spawn", lambda self, slot: None)

    async def go():
        overseer = Overseer(scratch, 1, **endpoints(scratch), workdir=scratch / "work", settings=FAST,
                            complete=lambda spec: None)
        overseer.start()
        serving = asyncio.ensure_future(overseer.serve())
        foreman = Foreman(scratch, cores=1, workers="process", settings=FAST, rundir=scratch, slots=1)
        running = asyncio.ensure_future(foreman.serve())
        late = zmq.asyncio.Context.instance().socket(zmq.DEALER)
        try:
            while not getattr(foreman, "_loops", None):
                await asyncio.sleep(0.01)
            foreman.quit()
            (slot,) = foreman.slots
            late.setsockopt(zmq.IDENTITY, slot.who.encode())
            late.connect(foreman.desk_at)
            says = wire.Sender(foreman.run, slot.who)
            await late.send(says.wrap(wire.Want()))
            assert isinstance(wire.decode(await asyncio.wait_for(late.recv(), 10)).body, wire.Drain)
            await late.send(says.wrap(wire.Bye(reason="drained")))
            assert await asyncio.wait_for(running, 10) == 0
        finally:
            running.cancel()
            late.close(linger=0)
            overseer.stop()
            await asyncio.wait_for(serving, 30)
            overseer.close()
    asyncio.run(go())
