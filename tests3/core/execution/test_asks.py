"""Asks and the end (round 62 P6c; design 31 · 02 § Asks, 01 § The end), against the overseer of `test_overseer`'s
fake clients: an ask applied within `state_every` and filed away; another uid's, or one that does not parse,
refused; a stop that lets the running task end, starts none, and ends the run `stopped` with `live/` holding
`work.db` alone, which a later Recovery leaves as it was."""

from __future__ import annotations

import asyncio
import json

import zmq.asyncio

from core.execution import asks, wire, workdb
from core.logging import state
from graphs import point, task
from test_overseer import Staff, ran, staffed


def _poller(staff: Staff):
    poller = zmq.asyncio.Poller()
    poller.register(staff.ov.desk, zmq.POLLIN)
    return poller


def _tasks(conn) -> list[tuple]:
    return conn.execute("SELECT name, state, fence, tries FROM tasks ORDER BY name").fetchall()


def test_an_ask_of_another_uid_or_that_does_not_parse_is_refused(scratch):
    async def go(staff: Staff):
        staff.ov.uid = -7                                  # this Run's owner is not the asks' writer
        asks.write(scratch, "pause")
        (asks.folder(scratch) / "1-x.ask").write_text("not = [toml", encoding="utf-8")
        staff.ov.tend()
        assert not staff.ov.paused
        assert sorted(p.name for p in (asks.folder(scratch) / asks.REFUSED).iterdir())[0] == "1-x.ask"
        assert len(list((asks.folder(scratch) / asks.REFUSED).iterdir())) == 2
        written = state.read(scratch / "live" / "overseer.state", state.OverseerState)
        assert [a.result.split(":")[0] for a in written.asks] == ["refused", "refused"]
        assert [a.code for a in written.alerts] == ["ask.refused", "ask.refused"]
        assert staff.ov.conn.execute("SELECT verb FROM asks").fetchall() == [("pause",)]

    ran(go, staffed(scratch, [task("a")], [point("a")]))


def test_pause_parks_a_want_and_resume_serves_it_and_cancel_reaches_the_holder(scratch):
    async def go(staff: Staff):
        asks.write(scratch, "pause")
        staff.ov.tend()
        await staff.say("w_01_001", wire.Want(cores=1), reply=False)
        assert await staff.quiet("w_01_001")
        asks.write(scratch, "resume")
        staff.ov.tend()
        await staff.turn()
        assign = await staff.hear("w_01_001")
        assert isinstance(assign, wire.Assign) and assign.task == "a"
        asks.write(scratch, "cancel", {"task": "b"})
        asks.write(scratch, "cancel", {"task": "a"})
        staff.ov.tend()
        cancel = await staff.hear("w_01_001")
        assert isinstance(cancel, wire.Cancel) and (cancel.task, cancel.fence) == ("a", assign.fence)
        results = [r for (r,) in staff.ov.conn.execute("SELECT result FROM asks ORDER BY ask")]
        assert results[:2] == ["paused: no task starts until resume", "resumed"]
        assert results[2].startswith("refused: b is not running") and results[3] == "cancelling a"
        assert len(list((asks.folder(scratch) / asks.DONE).iterdir())) == 3

    ran(go, staffed(scratch, [task("a", cost=2), task("b")], [point("a"), point("b")]))


def test_a_stop_ends_the_running_task_starts_none_and_leaves_live_with_work_db_alone(scratch):
    async def go(staff: Staff):
        assign = await staff.say("w_01_001", wire.Want(cores=1))
        assert assign.task == "a"
        asks.write(scratch, "stop")
        staff.ov.tend()
        assert staff.ov.stopping == "stop" and not staff.ov.finished()
        await staff.say("w_01_002", wire.Want(cores=1), reply=False)
        assert await staff.quiet("w_01_002")                # nothing starts once stopping
        await staff.run_task("w_01_001", assign)
        assert staff.ov.finished()
        await staff.ov.end(_poller(staff))
        assert staff.ov.verdict == "stopped" and staff.ov.ended

    ran(go, staffed(scratch, [task("a", cost=2), task("b")], [point("a"), point("b")]))
    assert sorted(p.name for p in (scratch / "live").iterdir()) == ["work.db"]
    kept = scratch / "logs" / "001"
    assert (kept / "state" / "overseer.state").is_file() and (kept / "asks.1" / asks.DONE).is_dir()
    final = state.read(kept / "state" / "overseer.state", state.OverseerState)
    assert (final.phase, final.verdict, final.totals.tasks.done, final.totals.tasks.queued) == ("ended", "stopped",
                                                                                               1, 1)
    end = json.loads((scratch / "logs" / "attempts.jsonl").read_text().splitlines()[-1])
    assert (end["kind"], end["verdict"], end["by"]) == ("end", "stopped", "overseer")

    conn = workdb.read_only(scratch / "live" / "work.db")
    assert conn.execute("SELECT verdict FROM launches").fetchall() == [("stopped",)]
    before = _tasks(conn)
    assert before == [("a", "done", 1, 0), ("b", "ready", 0, 0)]
    conn.close()

    again = Staff(scratch)                                  # Recovery over the stopped run: nothing moves
    try:
        assert _tasks(again.ov.conn) == before
    finally:
        asyncio.run(_closed(again))


async def _closed(staff: Staff):
    staff.close()


def test_archive_adds_each_points_pack_before_the_end(scratch):
    async def go(staff: Staff):
        staff.ov.packaging = "archive"
        (scratch / "logs" / "001" / "points" / "p1").mkdir(parents=True)
        assign = await staff.say("w_01_001", wire.Want(cores=1))
        await staff.run_task("w_01_001", assign)
        assert not staff.ov.finished()                      # p1/pack enqueued, for f00
        row = staff.ov.conn.execute("SELECT stage, kind, place, state FROM tasks WHERE name = 'p1/pack'").fetchone()
        assert row == ("pack", "internal", "overseer", "ready")
        assert not staff.ov.finished()                      # added once

    ran(go, staffed(scratch, [task("p1")], [point("p1")]))

