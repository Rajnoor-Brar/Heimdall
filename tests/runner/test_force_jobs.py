"""`heimdall runs --jobs JOB M --force` (V484): the running points over M with the least progress stop now, go back to
the front of the run's todo and run again from their start, so the run still completes every point. A point's own stop
(`stopping.PointStop`) stops it through the run's ladder; its progress is its tools' largest done/total."""

from __future__ import annotations

import threading
import time
from types import SimpleNamespace

from runner import execute, record, runs, session_signals, stopping, watch_reducer
from runner.events import Bus
from runner.execute import PointResult
from runner.stopping import Stopper
from runner.status import ToolState

from test_attempts import fake, run, trees  # noqa: F401  (trees: the fixture)
from test_parallel import fake_plans


def _progressing(monkeypatch, progress: dict[str, float], started: list, ended: list):
    """run_point faked: each point tracks a real ToolState at its progress and runs until its own stop or 0.6 s."""
    def run_point(plan, errand, configuration, *, bus, stopper, logs, wait=False, twins=False, rerun=False):
        name = plan.point.name
        state = ToolState(point=name, tag="gen")
        state.total, state.done = 100, int(100 * progress.get(name, 0.0))
        stopper.track(state)
        started.append(name)
        clock = time.monotonic()
        while time.monotonic() - clock < 0.6:
            if stopper.requested:
                ended.append((name, "stopped"))
                return PointResult(False, stopped=True, cause=stopping.cause_of(stopper, ""))
            time.sleep(0.02)
        progress[name] = 0.0                                     # a rerun starts from scratch
        ended.append((name, "done"))
        return PointResult(True)

    monkeypatch.setattr(execute, "run_point", run_point)
    monkeypatch.setattr(execute, "stale", lambda plan, rerun: True)


def test_force_sheds_the_least_advanced_points_and_they_run_again_after(monkeypatch):
    progress = {"p1": 0.9, "p2": 0.1, "p3": 0.8, "p4": 0.2}
    started, ended = [], []
    _progressing(monkeypatch, progress, started, ended)
    stopper = Stopper()

    def force():
        stopper.set_parallelism(2)
        stopper.force = True

    threading.Timer(0.15, force).start()
    done, failed, halted = execute.run_points(fake_plans(4), None, SimpleNamespace(parallelism=4), bus=Bus(),
                                              stopper=stopper, rerun=False)
    assert (done, failed, halted) == (4, 0, False)              # every point completed; the run was never halted
    assert sorted(n for n, how in ended if how == "stopped") == ["p2", "p4"]      # 10 % and 20 %
    assert started[:4] == ["p1", "p2", "p3", "p4"] and sorted(started[4:]) == ["p2", "p4"]
    assert not stopper.force


def test_a_force_with_no_point_over_the_cap_stops_none(monkeypatch):
    started, ended = [], []
    _progressing(monkeypatch, {}, started, ended)
    stopper = Stopper()
    threading.Timer(0.1, lambda: setattr(stopper, "force", True)).start()
    assert execute.run_points(fake_plans(2), None, SimpleNamespace(parallelism=2), bus=Bus(), stopper=stopper,
                              rerun=False) == (2, 0, False)
    assert [how for _, how in ended] == ["done", "done"]


def test_a_point_stop_is_the_run_s_fields_and_its_own_shed():
    run_stop = Stopper()
    own = stopping.PointStop(run_stop)
    assert not own.requested and not own.halted and own.cap(3) == 3 and own.progress() == 0.0
    own.track(ToolState(point="p", tag="prepare"))               # no total: 0, a prepare step
    counted = ToolState(point="p", tag="gen")
    counted.total, counted.done = 200, 50
    own.track(counted)
    assert own.progress() == 0.25
    own.shed = True
    assert own.requested and own.halted and own.requeued and not run_stop.requested
    run_stop.requested = True
    assert not own.requeued                                     # the run's own stop: a stop, not a requeue


def test_a_shed_point_s_real_tools_stop_through_the_ladder_and_its_attempt_says_requeued(trees):
    p, plan, tag = fake("sleep 30")
    own = stopping.PointStop(Stopper())
    threading.Timer(0.6, lambda: setattr(own, "shed", True)).start()
    clock = time.monotonic()
    result, events = run(p, plan, own)
    assert time.monotonic() - clock < 10                         # SIGINT, not the 30 s sleep
    assert result.stopped and result.cause == "requeued" and result.message == stopping.REQUEUED
    (attempt,) = record.attempts(plan)
    assert attempt["verdict"] == "stopped" and attempt["cause"] == "requeued"
    assert record.cause_text(attempt) == "stopped and requeued (--jobs --force)"
    (ended,) = [e for e in events if e["k"] == "point" and e.get("state") not in ("started",)]
    assert ended["state"] == "requeued"


def test_the_control_file_s_force_reaches_the_stopper_and_the_views(monkeypatch):
    run_id = runs.new_id()
    assert runs.write_control(run_id, 2, force=True)
    stopper, events = Stopper(), []
    bus = Bus()
    bus.subscribe(events.append)
    bus.say = lambda text: events.append({"k": "say", "msg": text})
    session_signals.apply_control(stopper, run_id, bus, None)
    assert stopper.force and stopper.parallelism == 2
    (said,) = [e for e in events if e["k"] == "parallelism"]
    assert said["forced"] is True
    state = watch_reducer.State()
    assert "least progress run again later" in state.apply(said)[0][1]
    runs.write_control(run_id, 3)
    stopper.force = False
    session_signals.apply_control(stopper, run_id, bus, None)
    assert not stopper.force


def test_the_watch_says_a_requeued_point_and_counts_it_neither_ended_nor_running():
    state = watch_reducer.State()
    state.apply({"k": "point", "point": "p2", "state": "started", "index": 2, "t": 1.0})
    said = state.apply({"k": "point", "point": "p2", "state": "requeued", "index": 2, "msg": stopping.REQUEUED, "t": 2.0})
    assert said and said[0][0] == "say" and "runs again from its start" in said[0][1]
    assert not state.points and not state.ended
