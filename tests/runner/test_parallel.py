"""`parallelism = K` (V36): up to K points at once. It never changes a point (identity, seeds); the
scheduler keeps K running and stops starting on a stop; the views keep each point's part, so a
block is printed whole; the event bus (and so the journal) and the prepare caches are safe to share."""

from __future__ import annotations

import io
import json
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from runner import execute, identity, stopping, tools_point
from runner.errors import HeimdallError
from runner.events import Bus, Journal
from runner.execute import PointResult, Stopper
from runner.sweep import Point
from runner.tools_point import PointPlan
from runner.watch import PlainView

from helpers import parse, plan, raw


def test_parallelism_is_read_from_run_and_the_configuration(scratch):
    assert parse(raw(), scratch).pick(None).parallelism == 1
    assert parse(raw(errand__parallelism=4), scratch).pick(None).parallelism == 4
    assert parse(raw(errand__parallelism=4, errand__cfgs__one__parallelism=2), scratch).pick(None).parallelism == 2
    with pytest.raises(HeimdallError, match="at least 1"):
        parse(raw(errand__parallelism=0), scratch)


def test_parallelism_changes_neither_identity_nor_seeds(scratch):
    _, _, one = plan(raw(errand__threads=2), scratch)
    _, _, four = plan(raw(errand__threads=2, errand__parallelism=4), scratch)
    assert identity.identity(one) == identity.identity(four)
    assert identity.seed_basis(one) == identity.seed_basis(four)


def fake_plans(n: int):
    return [PointPlan(point=Point(index=i + 1, name=f"p{i + 1}"), values={}, out=Path(), res=Path(), prelim={}, groups=[],
                      rendered={}, interfaces={}, consumers={}) for i in range(n)]


def test_the_scheduler_keeps_k_points_running_in_order(monkeypatch):
    live, peak, started = [0], [0], []
    lock = threading.Lock()

    def run_point(plan, errand, configuration, *, bus, stopper, logs, wait=False, twins=False, rerun=False):
        with lock:
            live[0] += 1
            peak[0] = max(peak[0], live[0])
            started.append(plan.point.name)
        time.sleep(0.05)
        with lock:
            live[0] -= 1
        return PointResult(plan.point.name != "p4", cause="" if plan.point.name != "p4" else "x")

    monkeypatch.setattr(execute, "run_point", run_point)
    monkeypatch.setattr(execute, "stale", lambda plan, rerun: plan.point.name != "p2")
    done, failed, stopped = execute.run_points(fake_plans(8), None, SimpleNamespace(parallelism=3),
                                               stopper=Stopper(), rerun=False)
    assert (done, failed, stopped) == (6, 1, False)                  # p2 was complete, p4 failed
    assert peak[0] == 3
    assert started[:3] == ["p1", "p3", "p4"]                         # in order, the complete one skipped


def test_a_stop_starts_nothing_more(monkeypatch):
    stopper, started = Stopper(), []

    def run_point(plan, errand, configuration, *, bus, stopper, logs, wait=False, twins=False, rerun=False):
        started.append(plan.point.name)
        time.sleep(0.05)
        stopper.requested = True                                     # Ctrl-C while the first ones run
        return PointResult(False, stopped=True)

    monkeypatch.setattr(execute, "run_point", run_point)
    monkeypatch.setattr(execute, "stale", lambda plan, rerun: True)
    done, failed, stopped = execute.run_points(fake_plans(6), None, SimpleNamespace(parallelism=2),
                                               stopper=stopper, rerun=False)
    assert stopped and (done, failed) == (0, 0)
    assert started == ["p1", "p2"]


def test_points_running_at_once_each_print_one_whole_block():
    out = io.StringIO()
    view, bus = PlainView(stream=out), Bus()
    bus.subscribe(view)
    bus.emit("", "", {"k": "run", "state": "started", "points": 2})
    bus.emit("MSTW08lo", "", {"k": "point", "state": "started", "index": 1})
    bus.emit("NNPDF23lo", "", {"k": "point", "state": "started", "index": 2})
    bus.emit("NNPDF23lo", "", {"k": "note", "msg": "   sherpa:prepare: cached"})   # a note knows its point
    bus.emit("MSTW08lo", "rivet", {"k": "tool", "state": "started"})
    bus.emit("MSTW08lo", "rivet", {"k": "log", "level": "error", "msg": "boom"})
    bus.emit("MSTW08lo", "rivet", {"k": "exit", "code": 1, "seconds": 1.0})
    bus.emit("NNPDF23lo", "", {"k": "point", "state": "done", "res": "results/x/NNPDF23lo"})
    bus.emit("MSTW08lo", "", {"k": "point", "state": "failed", "cause": "rivet", "msg": "rivet exited 1"})
    view.flush()
    lines = out.getvalue().splitlines()
    assert lines[0].startswith("── point 2/2: NNPDF23lo ── ok")
    assert lines[1:5] == ["", "   sherpa:prepare: cached", "   done → results/x/NNPDF23lo", ""]
    assert lines[5].startswith("── point 1/2: MSTW08lo ── FAILED [rivet]")
    assert lines[6:] == ["", "   rivet: exit 1 after 1.0s  (boom)", "   rivet exited 1", ""]


def test_the_journal_takes_lines_from_many_threads(scratch):
    journal, bus = Journal(scratch / "status.jsonl"), Bus()
    bus.subscribe(journal)

    def write(n: int):
        for i in range(500):
            bus.emit(f"p{n}", "pythia", {"k": "progress", "done": i, "pad": "x" * 200})

    threads = [threading.Thread(target=write, args=(n,)) for n in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    journal.close()
    lines = (scratch / "status.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 4000 and all(json.loads(line)["k"] == "progress" for line in lines)


def test_a_prepare_entry_is_filled_by_one_point_at_a_time(scratch):
    entry, inside, peak = scratch / "cache" / "abc", [0], [0]
    lock = threading.Lock()

    def fill():
        with stopping.prepare_lock(entry, Stopper()) as had:
            assert had
            with lock:
                inside[0] += 1
                peak[0] = max(peak[0], inside[0])
            time.sleep(0.05)
            with lock:
                inside[0] -= 1

    threads = [threading.Thread(target=fill) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert peak[0] == 1
    assert (scratch / "cache" / "abc.lock").exists() and not entry.exists()   # the lock sits beside the entry


def test_a_wait_for_a_prepare_entry_hears_a_stop(scratch, monkeypatch):
    """K2: a point waiting for an entry another process fills polls its lock, so a stop ends the wait within two
    polls, the entry untouched; without one, it goes on once the other lets go."""
    import subprocess
    import sys
    monkeypatch.setattr(stopping, "PREPARE_POLL", 0.05)
    entry = scratch / "cache" / "abc"
    entry.parent.mkdir(parents=True)
    code = ("import fcntl, sys, time; h = open(sys.argv[1], 'w'); fcntl.flock(h, fcntl.LOCK_EX); "
            "print('held', flush=True); time.sleep(float(sys.argv[2]))")
    for stop in (True, False):
        child = subprocess.Popen([sys.executable, "-c", code, str(entry.with_name("abc.lock")), "30" if stop else "0.5"],
                                 stdout=subprocess.PIPE, text=True)
        assert child.stdout.readline().strip() == "held"
        stopper = Stopper()
        if stop:
            threading.Timer(0.2, lambda: setattr(stopper, "requested", True)).start()
        began = time.monotonic()
        with stopping.prepare_lock(entry, stopper) as had:
            took = time.monotonic() - began
        if stop:
            assert had is False and 0.2 <= took < 0.2 + 3 * 0.05 + 0.1 and child.poll() is None
            child.kill()
        else:
            assert had is True and took >= 0.3
        child.wait()


def test_auto_parallelism_is_the_most_points_whose_need_fits(scratch, monkeypatch):
    """V75, K3: "auto" is the largest P whose weighted demand fits the usable cores, at least 1; with every weight 1,
    the usable cores // a point's cores, as before."""
    monkeypatch.setattr(execute, "usable_cores", lambda: 24)
    _, conf, p = plan(raw(errand__threads=6, errand__parallelism="auto"), scratch)
    assert conf.parallelism_auto and execute.auto_parallelism([p]) == 24 // tools_point.cores(p)
    monkeypatch.setattr(execute, "usable_cores", lambda: 2)
    assert execute.auto_parallelism([p]) == 1
    with pytest.raises(HeimdallError, match="one of auto"):
        parse(raw(errand__parallelism="many"), scratch)


def test_overlapping_runs_keep_their_points_apart():
    """Two runs on one bus (a watcher of two runs) have points of the same name at once; each heading names its run."""
    out = io.StringIO()
    view, bus = PlainView(stream=out), Bus()
    bus.subscribe(view)
    for run in ("a", "b"):
        bus.emit("", "", {"k": "run", "state": "started", "points": 2, "run": run})
        bus.emit("MSTW08lo", "", {"k": "point", "state": "started", "index": 1, "run": run})
    bus.emit("MSTW08lo", "", {"k": "point", "state": "done", "res": "results/b/MSTW08lo", "run": "b"})
    bus.emit("MSTW08lo", "", {"k": "point", "state": "done", "res": "results/a/MSTW08lo", "run": "a"})
    view.end()
    lines = out.getvalue().splitlines()
    assert lines[0].startswith("── point 1/2 (b): MSTW08lo ── ok") and lines[2] == "   done → results/b/MSTW08lo"
    assert lines[4].startswith("── point 1/2 (a): MSTW08lo ── ok") and lines[6] == "   done → results/a/MSTW08lo"


def _watched_points(monkeypatch, seconds: float = 0.25):
    """run_point faked: each point holds for `seconds`; `live`, `peak` and the order they began in are kept."""
    state = {"live": 0, "peak": 0, "log": []}
    lock = threading.Lock()

    def run_point(plan, errand, configuration, *, bus, stopper, logs, wait=False, twins=False, rerun=False):
        with lock:
            state["live"] += 1
            state["peak"] = max(state["peak"], state["live"])
            state["log"].append((plan.point.name, state["live"]))
        time.sleep(seconds)
        with lock:
            state["live"] -= 1
        return PointResult(True)

    monkeypatch.setattr(execute, "run_point", run_point)
    monkeypatch.setattr(execute, "stale", lambda plan, rerun: True)
    return state


def test_a_live_cap_raised_mid_run_starts_more_points_at_once(monkeypatch):
    """Parallelism 1; after the first point starts the cap is raised to 3: three run at once, in order."""
    state = _watched_points(monkeypatch)
    stopper = Stopper()
    threading.Timer(0.1, stopper.set_parallelism, args=(3,)).start()
    done, failed, halted = execute.run_points(fake_plans(6), None, SimpleNamespace(parallelism=1), bus=Bus(), stopper=stopper, rerun=False)
    assert (done, failed, halted) == (6, 0, False)
    assert state["peak"] == 3 and [name for name, _ in state["log"]] == [f"p{i}" for i in range(1, 7)]
    assert state["log"][0] == ("p1", 1)                      # it began alone


def test_a_live_cap_lowered_starts_none_until_fewer_run_and_stops_no_running_point(monkeypatch):
    state = _watched_points(monkeypatch)
    stopper = Stopper()
    threading.Timer(0.1, stopper.set_parallelism, args=(1,)).start()
    done, failed, halted = execute.run_points(fake_plans(6), None, SimpleNamespace(parallelism=3), bus=Bus(), stopper=stopper, rerun=False)
    assert (done, failed, halted) == (6, 0, False)           # the three running at the change ended: none stopped
    assert [live for _, live in state["log"]] == [1, 2, 3, 1, 1, 1]       # a fourth began alone, after all three ended


def test_the_live_cap_is_the_stoppers_over_every_configuration_and_ceilinged(monkeypatch):
    stopper = Stopper()
    assert stopper.cap(4) == 4 and stopper.cap(0) == 1
    assert stopper.set_parallelism(2) is None and stopper.cap(4) == 2 and stopper.cap(1) == 2
    assert stopper.set_parallelism(10 ** 6) == 2 and stopper.parallelism == Stopper.CEILING
    assert stopper.set_parallelism(0) == Stopper.CEILING and stopper.parallelism == 1


def test_a_tool_of_cores_zero_counts_no_core(scratch):
    """A group of a generator (threads 4) and a table: 4 + 1 with no `cores`, 4 with `cores = 0`."""
    _, _, p = plan(raw(errand__threads=4), scratch)
    assert tools_point.cores(p) == 5
    assert [(t.table, t.instances, t.count, t.why, t.weight) for t in tools_point.cores_parts(p)] == [
        ("pythia", 1, 4, "threads", 1.0), ("rivet", 1, 1, "one", 0.5)]
    _, _, p = plan(raw(errand__threads=4, tools__rivet__cores=0), scratch)
    assert tools_point.cores(p) == 4 and (tools_point.cores_parts(p)[1].count, tools_point.cores_parts(p)[1].why) == (0, "cores = 0")


def test_cores_are_the_ceiling_of_each_tables_weighted_demand(scratch, monkeypatch):
    """The developer's rule (round 45 P3.3): a table's cores are ⌈points at once × instances × cores × weight⌉, summed
    over the busiest group's tables. Pythia (threads 1) + Rivet (one, its folder's 0.5)."""
    _, _, p = plan(raw(errand__threads=1), scratch)
    assert (tools_point.demand(p, 1), tools_point.demand(p, 2)) == (2, 3)          # 1 + ⌈0.5⌉; 2 + ⌈1⌉, not 4
    monkeypatch.setattr(execute, "usable_cores", lambda: 6)
    assert execute.auto_parallelism([p]) == 4                              # 4 + ⌈2⌉ = 6; 5 + ⌈2.5⌉ = 8
    [_, rivet] = tools_point.cores_parts(p)
    assert rivet.said(4) == "rivet ⌈4 × 1 × 1 (one) × 0.5⌉ = 2"
    _, _, sharded = plan(raw(errand__threads=1, tools__rivet__copies=4), scratch)
    [_, rivet] = tools_point.cores_parts(sharded)
    assert (rivet.table, rivet.instances, tools_point.demand(sharded, 1)) == ("rivet", 4, 3)   # 1 + ⌈4 × 0.5⌉
    _, _, own = plan(raw(errand__threads=1, tools__rivet__core_weight=1), scratch)
    assert tools_point.demand(own, 2) == 4                                     # a table's weight wins over its folder's


def test_a_negative_core_weight_is_refused_naming_the_table(scratch):
    with pytest.raises(HeimdallError) as raised:
        parse(raw(tools__rivet__core_weight=-0.5), scratch)
    assert "rivet" in raised.value.render() and "core_weight" in raised.value.render()


def test_the_usable_cores_are_this_processs_and_threads_0_stays_the_machines(scratch, monkeypatch):
    """K3, G2: what counts cores to use reads the affinity; threads = 0 stays os.cpu_count(), and --plan says so."""
    import os
    from runner import paths, session_plan
    monkeypatch.setattr(os, "cpu_count", lambda: 24)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1})
    assert paths.usable_cores() == 2
    monkeypatch.setenv("SLURM_CPUS_PER_TASK", "3")
    assert paths.usable_cores() == 2                               # a taskset inside a Slurm job is heard
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(24)))
    assert paths.usable_cores() == 3                               # a site binding no affinity: the allocation
    monkeypatch.delenv("SLURM_CPUS_PER_TASK")
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1})
    _, conf, p = plan(raw(errand__threads=0, errand__parallelism="auto"), scratch)
    assert conf.threads_auto and p.threads == 24
    assert execute.auto_parallelism([p]) == 1
    assert session_plan.threads_note(conf) == "threads = 0 is this machine's 24 cores; this process may use 2 (taskset)"
