"""`[local] workers` (today's `parallelism = K`, V36): it never changes a point (identity, seeds); "auto" is the
most points whose weighted demand fits the usable cores; a prepare cache entry is filled by one point at a time,
across processes, and a cancel ends the wait (the worker's `prepare_lock`)."""

from __future__ import annotations

import asyncio
import subprocess
import sys
import threading
import time

import pytest

from core.execution import sizing
from core.execution import worker
from core.tools import identity
from core.tools import record
from core.tools import tools_point
from core.primitives.errors import HeimdallError
from core.ui.printers import house

from helpers import parse, plan, raw


def test_parallelism_is_read_from_run_and_the_configuration(scratch):
    assert parse(raw(), scratch).pick(None).local == {}
    assert parse(raw(local__workers=4), scratch).pick(None).local["workers"] == 4
    assert parse(raw(local__workers=4, errand__cfgs__one__local={"workers": 2}), scratch).pick(None).local["workers"] == 2
    with pytest.raises(HeimdallError, match="parallelism is now"):
        parse(raw(errand__parallelism=4), scratch)


def test_no_record_says_how_many_run_at_once(scratch):
    """The workers are a launch's, by machine.toml and the job: a Run's constants, which once said 1 whatever they
    were, name no number, and neither do the lines `heimdall status` and `show` print of them."""
    errand, configuration, p = plan(raw(local__workers=4), scratch)
    said = record.constants([p], errand, configuration, machine=False)
    assert "parallelism" not in said and said["events"] == configuration.events
    assert "at once" not in "\n".join(record.constants_lines(said))
    assert "parallelism" not in "\n".join(house.show_lines({"view": "run", "record": "A/e/01_x", "mark": "", "labels": {},
        "errand": "A/e", "configuration": "x", "config_file": "", "events": 5, "threads": 1, "seeds": "identity",
        "points": {}, "results": "", "records": ""}))


def test_parallelism_changes_neither_identity_nor_seeds(scratch):
    _, _, one = plan(raw(errand__threads=2), scratch)
    _, _, four = plan(raw(errand__threads=2, local__workers=4), scratch)
    assert identity.identity(one) == identity.identity(four)
    assert identity.seed_basis(one) == identity.seed_basis(four)


def held() -> worker.Running:
    return worker.Running(task="t", fence=1, spec=None, attempt=1)


def test_a_prepare_entry_is_filled_by_one_point_at_a_time(scratch):
    """Inline workers each open the lock file their own, so flock keeps them apart as it keeps processes apart."""
    entry, inside, peak = scratch / "cache" / "abc", [0], [0]

    async def fill():
        async with worker.prepare_lock(entry, held(), poll=0.01) as had:
            assert had
            inside[0] += 1
            peak[0] = max(peak[0], inside[0])
            await asyncio.sleep(0.05)
            inside[0] -= 1

    async def four():
        await asyncio.gather(*(fill() for _ in range(4)))

    asyncio.run(four())
    assert peak[0] == 1
    assert (scratch / "cache" / "abc.lock").exists() and not entry.exists()   # the lock sits beside the entry


def test_a_wait_for_a_prepare_entry_hears_a_cancel(scratch):
    """K2: a point waiting for an entry another process fills polls its lock, so a cancel ends the wait within two
    polls, the entry untouched; without one, it goes on once the other lets go."""
    entry = scratch / "cache" / "abc"
    entry.parent.mkdir(parents=True)
    code = ("import fcntl, sys, time; h = open(sys.argv[1], 'w'); fcntl.flock(h, fcntl.LOCK_EX); "
            "print('held', flush=True); time.sleep(float(sys.argv[2]))")
    for cancel in (True, False):
        child = subprocess.Popen([sys.executable, "-c", code, str(entry.with_name("abc.lock")), "30" if cancel else "0.5"],
                                 stdout=subprocess.PIPE, text=True)
        assert child.stdout.readline().strip() == "held"
        running = held()
        if cancel:
            threading.Timer(0.2, lambda: setattr(running, "cancelled", "stop")).start()

        async def wait():
            began = time.monotonic()
            async with worker.prepare_lock(entry, running, poll=0.05) as had:
                return had, time.monotonic() - began

        had, took = asyncio.run(wait())
        if cancel:
            assert had is False and 0.2 <= took < 0.2 + 3 * 0.05 + 0.1 and child.poll() is None
            child.kill()
        else:
            assert had is True and took >= 0.3
        child.wait()


def test_auto_parallelism_is_the_most_points_whose_need_fits(scratch, monkeypatch):
    """V75, K3: "auto" is the largest P whose weighted demand fits the usable cores, at least 1; with every weight 1,
    the usable cores // a point's cores, as before."""
    _, conf, p = plan(raw(errand__threads=6, local__workers="auto"), scratch)
    assert conf.local["workers"] == "auto" and sizing.auto_parallelism([p], 24) == 24 // tools_point.cores(p)
    assert sizing.auto_parallelism([p], 2) == 1
    with pytest.raises(HeimdallError, match="workers is a whole number"):
        sizing.check({"workers": "many"}, "[local]")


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
    assert sizing.auto_parallelism([p], 6) == 4                              # 4 + ⌈2⌉ = 6; 5 + ⌈2.5⌉ = 8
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
    from core.primitives import paths
    from core.ui.printers import plan as plan_printer
    monkeypatch.setattr(os, "cpu_count", lambda: 24)
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1})
    assert paths.usable_cores() == 2
    monkeypatch.setenv("SLURM_CPUS_PER_TASK", "3")
    assert paths.usable_cores() == 2                               # a taskset inside a Slurm job is heard
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: set(range(24)))
    assert paths.usable_cores() == 3                               # a site binding no affinity: the allocation
    monkeypatch.delenv("SLURM_CPUS_PER_TASK")
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1})
    _, conf, p = plan(raw(errand__threads=0, local__workers="auto"), scratch)
    assert conf.threads_auto and p.threads == 24
    assert sizing.auto_parallelism([p], paths.usable_cores()) == 1
    assert plan_printer.threads_note(conf) == "threads = 0 is this machine's 24 cores; this process may use 2 (taskset)"
