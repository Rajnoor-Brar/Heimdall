"""Which ready task goes next (round 62 P6a; design 31 · 01 § The overseer, G19): `finish_points` hands out a merge
first, then the point with the most shards done, then the largest cost, the task's number last; `longest_first` by
cost; `file` by number. A task that does not fit the cores offered, whose `not_before` is ahead, or of another place
is passed over."""

from __future__ import annotations

import pytest

from core.execution import order, workdb
from graphs import made, number, point, sharded, task


def _order(conn, kind: str, cores: int = 8, now: int = 0, places=("overseer", "foremen", "stage")) -> list[str]:
    """Every ready task, as `pick` hands them out (each leased as it is picked)."""
    out = []
    while (picked := order.pick(conn, cores, now, order=kind, places=places)) is not None:
        name, fence = conn.execute("SELECT name, fence FROM tasks WHERE task = ?", (picked,)).fetchone()
        workdb.transition(conn, picked, "leased", fence, holder="w_01_001", lease_until=now + 1, now=now)
        out.append(name)
    return out


def _graph(scratch):
    shards, pc = sharded("pc", 3, 2, cost=2.0)
    tasks = [task("pa", cost=1.0), task("pb", cost=5.0), *shards]
    conn = made(scratch, tasks, [point("pa"), point("pb"), pc])
    s1 = number(conn, "pc/shards/s1")                       # one of pc's shards done: pc closes sooner
    workdb.transition(conn, s1, "done", 0, cause=workdb.FOUND)
    return conn


@pytest.mark.parametrize("kind, want", [
    ("finish_points", ["pc/shards/s2", "pc/shards/s3", "pb", "pa"]),
    ("longest_first", ["pb", "pc/shards/s2", "pc/shards/s3", "pa"]),
    ("file", ["pa", "pb", "pc/shards/s2", "pc/shards/s3"]),
])
def test_each_order(scratch, kind, want):
    assert _order(_graph(scratch), kind) == want


def test_a_merge_goes_first(scratch):
    shards, pc = sharded("pc", 2, 1)
    conn = made(scratch, [task("pb", cost=50.0), *shards], [point("pb"), pc])
    workdb.transition(conn, number(conn, "pc/shards/s1"), "done", 0, cause=workdb.FOUND)
    workdb.transition(conn, number(conn, "pc/shards/s2"), "spared", 0)
    workdb.transition(conn, number(conn, "pc/merge"), "ready", 0)
    assert _order(conn, "finish_points") == ["pc/merge", "pb"]


def test_what_is_passed_over(scratch):
    conn = made(scratch, [task("big", cores=4, cost=9.0), task("later", cost=8.0), task("f00", place="overseer"),
                          task("small")], [point(p) for p in ("big", "later", "f00", "small")])
    later = number(conn, "later")
    workdb.transition(conn, later, "leased", 0, holder="w_01_001", lease_until=1, now=0)
    workdb.transition(conn, later, "ready", 1, cause=workdb.BUSY, not_before=100)
    assert _order(conn, "finish_points", cores=2, now=50, places=("foremen",)) == ["small"]
    assert order.next_wait(conn, 50) == 100
    assert _order(conn, "finish_points", cores=4, now=100, places=("foremen",)) == ["big", "later"]


def test_an_unknown_order_is_refused(scratch):
    conn = made(scratch, [task("pa")], [point("pa")])
    with pytest.raises(ValueError, match="no order 'fastest'"):
        order.pick(conn, 1, 0, order="fastest")
