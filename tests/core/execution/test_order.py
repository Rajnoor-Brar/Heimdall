"""Which ready task goes next (round 62 P6a; design 31 · 01 § The overseer, G19; `task_order`, V765). A merge first,
a waiting spare last, under each: `sequential` by the point with the most shards done, then the largest cost, the
task's number last; `point_balanced` by the fewest done, then the fewest held; `prepare_balanced` the prepares more than
one task waits for, then as `sequential`. A task whose `not_before` is ahead, or of another place, is passed over; a worker takes a task whatever its cores."""

from __future__ import annotations

import pytest

from core.execution import order, workdb
from graphs import made, number, point, sharded, task


def _order(conn, kind: str, now: int = 0, places=("overseer", "foremen", "stage")) -> list[str]:
    """Every ready task, as `pick` hands them out (each leased as it is picked)."""
    out = []
    while (picked := order.pick(conn, now, order=kind, places=places)) is not None:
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
    ("sequential", ["pc/shards/s2", "pb", "pa", "pc/shards/s3"]),
    ("point_balanced", ["pb", "pa", "pc/shards/s2", "pc/shards/s3"]),
    ("prepare_balanced", ["pc/shards/s2", "pb", "pa", "pc/shards/s3"]),      # nothing to prepare: as sequential
])
def test_each_order(scratch, kind, want):
    assert _order(_graph(scratch), kind) == want


@pytest.mark.parametrize("kind", list(order.ORDERS))
def test_a_waiting_spare_goes_when_nothing_else_is_ready(scratch, kind):
    """Two points of two shards and two spares: B's needed shards go before A's spares, under each order."""
    (a, pa), (b, pb) = sharded("A", 4, 2), sharded("B", 4, 2)
    conn = made(scratch, [*a, *b], [pa, pb])
    needed = [f"{p}/shards/s{i}" for p in "AB" for i in (1, 2)]
    order_of = _order(conn, kind)
    assert sorted(order_of[:4]) == needed and sorted(order_of[4:]) == [f"{p}/shards/s{i}" for p in "AB" for i in (3, 4)]


def test_under_on_failure_a_waiting_spare_is_never_handed_out(scratch):
    a, pa = sharded("A", 4, 2)
    conn = made(scratch, a, [pa])
    picked = []
    while (task_ := order.pick(conn, 0, spares="on_failure")) is not None:
        name, fence = conn.execute("SELECT name, fence FROM tasks WHERE task = ?", (task_,)).fetchone()
        workdb.transition(conn, task_, "leased", fence, holder="w_01_001", lease_until=1)
        picked.append(name)
    assert picked == ["A/shards/s1", "A/shards/s2"]


def test_a_merge_goes_first(scratch):
    shards, pc = sharded("pc", 2, 1)
    conn = made(scratch, [task("pb", cost=50.0), *shards], [point("pb"), pc])
    workdb.transition(conn, number(conn, "pc/shards/s1"), "done", 0, cause=workdb.FOUND)
    workdb.transition(conn, number(conn, "pc/shards/s2"), "spared", 0)
    workdb.transition(conn, number(conn, "pc/merge"), "ready", 0)
    assert _order(conn, "sequential") == ["pc/merge", "pb"]


def test_what_is_passed_over(scratch):
    conn = made(scratch, [task("big", cores=4, cost=9.0), task("later", cost=8.0), task("f00", place="overseer"),
                          task("small")], [point(p) for p in ("big", "later", "f00", "small")])
    later = number(conn, "later")
    workdb.transition(conn, later, "leased", 0, holder="w_01_001", lease_until=1, now=0)
    workdb.transition(conn, later, "ready", 1, cause=workdb.BUSY, not_before=100)
    assert _order(conn, "sequential", now=50, places=("foremen",)) == ["big", "small"]
    assert order.next_wait(conn, 50) == 100
    assert _order(conn, "sequential", now=100, places=("foremen",)) == ["later"]


def test_an_unknown_order_is_refused(scratch):
    conn = made(scratch, [task("pa")], [point("pa")])
    with pytest.raises(ValueError, match="no order 'fastest'"):
        order.pick(conn, 0, order="fastest")


# ── point_balanced ───────────────────────────────────────────────────────────────────────────────────────────

def lease(conn, name: str, who: str = "w_01_001") -> int:
    task_, fence = conn.execute("SELECT task, fence FROM tasks WHERE name = ?", (name,)).fetchone()
    workdb.transition(conn, task_, "leased", fence, holder=who, lease_until=1, now=0)
    return task_


def name_of(conn, picked) -> str | None:
    return conn.execute("SELECT name FROM tasks WHERE task = ?", (picked,)).fetchone()[0] if picked else None


def test_point_balanced_goes_round_the_points_by_the_shards_completed(scratch):
    """At the start, none done, the points take turns; then the one with the fewest done goes first, though more of
    its shards run: what runs is only the tie's."""
    (a, pa), (b, pb) = sharded("A", 5, 5), sharded("B", 5, 5)
    conn = made(scratch, [*a, *b], [pa, pb])
    taken = []
    for _ in range(4):
        taken.append(name_of(conn, order.pick(conn, 0, order="point_balanced")))
        lease(conn, taken[-1])
    assert taken == ["A/shards/s1", "B/shards/s1", "A/shards/s2", "B/shards/s2"]
    workdb.transition(conn, number(conn, "A/shards/s1"), "running", 1)
    workdb.transition(conn, number(conn, "A/shards/s1"), "committing", 1)
    workdb.transition(conn, number(conn, "A/shards/s1"), "done", 1)
    for want in ("B/shards/s3", "B/shards/s4", "B/shards/s5", "A/shards/s3"):    # A: 1 done; B: none, 2 and more held
        assert name_of(conn, order.pick(conn, 0, order="point_balanced")) == want
        lease(conn, want)


def test_a_failed_shard_is_not_counted_as_completed(scratch):
    (a, pa), (b, pb) = sharded("A", 3, 3), sharded("B", 3, 3)
    conn = made(scratch, [*a, *b], [pa, pb])
    task_ = lease(conn, "A/shards/s1")
    workdb.transition(conn, task_, "running", 1)
    workdb.transition(conn, task_, "failed", 1, cause="failed")
    assert name_of(conn, order.pick(conn, 0, order="point_balanced")) == "A/shards/s2"


# ── the prepares ─────────────────────────────────────────────────────────────────────────────────────────────

def prepared(scratch, points: dict[str, int], spares: int = 0):
    """Each point of `points` with that many needed shards and `spares` more, all behind its prepare: the work.db."""
    tasks, rows = [], []
    for name, shards in points.items():
        some, row_ = sharded(name, shards + spares, shards)
        for one in some:
            if one.shard:
                one.needs = [f"{name}/prepare/g"]
        tasks += [task(f"{name}/prepare/g", stage="prepare", point=name), *some]
        rows.append(row_)
    return made(scratch, tasks, rows)


def give(conn, kind: str, n: int = 1, **more) -> list[str | None]:
    out = []
    for _ in range(n):
        out.append(name_of(conn, order.pick(conn, 0, order=kind, **more)))
        if out[-1]:
            lease(conn, out[-1])
    return out


def finish(conn, name: str) -> None:
    """A leased task done, and what it held back ready, as the overseer does it."""
    task_, fence = conn.execute("SELECT task, fence FROM tasks WHERE name = ?", (name,)).fetchone()
    for to in ("running", "committing", "done"):
        workdb.transition(conn, task_, to, fence)
    for one, its in workdb.openable(conn, behind=task_):
        try:
            workdb.transition(conn, one, "ready", its)
        except workdb.HeimdallError:                    # a merge short of its quorum
            pass


def test_no_shard_is_given_before_its_prepare_is_done(scratch):
    for kind in order.ORDERS:
        conn = prepared(scratch / kind, {"A": 3, "B": 3, "C": 3})
        assert give(conn, kind, n=4) == ["A/prepare/g", "B/prepare/g", "C/prepare/g", None], kind
        finish(conn, "B/prepare/g")
        assert give(conn, kind, n=4) == ["B/shards/s1", "B/shards/s2", "B/shards/s3", None], kind


@pytest.mark.parametrize("kind, want", [
    ("prepare_balanced", ["B/prepare/g", "C/prepare/g", "A/shards/s1", "A/shards/s2"]),
    ("sequential", ["A/shards/s1", "A/shards/s2", "A/shards/s3", "B/prepare/g"]),
    ("point_balanced", ["A/shards/s1", "B/prepare/g", "C/prepare/g", "A/shards/s2"]),
])
def test_what_goes_first_once_one_point_is_prepared(scratch, kind, want):
    conn = prepared(scratch, {"A": 3, "B": 3, "C": 3})
    give(conn, kind)
    finish(conn, "A/prepare/g")
    assert give(conn, kind, n=4) == want


def test_a_prepare_one_task_alone_waits_for_takes_its_points_turn(scratch):
    """Nothing is gained by it going first: a plain point's, beside a point whose shards are ready."""
    (a, pa) = sharded("A", 2, 2)
    conn = made(scratch, [*a, task("B/prepare/g", stage="prepare", point="B"), task("B", needs=["B/prepare/g"])],
                [pa, point("B")])
    assert give(conn, "prepare_balanced", n=3) == ["A/shards/s1", "A/shards/s2", "B/prepare/g"]


def test_a_spare_waits_for_the_shards_still_held_back(scratch):
    conn = prepared(scratch, {"A": 2, "B": 1}, spares=1)
    assert give(conn, "prepare_balanced", n=2) == ["A/prepare/g", "B/prepare/g"]
    finish(conn, "B/prepare/g")
    assert give(conn, "prepare_balanced", n=2) == ["B/shards/s1", None]          # B's spare: A's shards go before it
    finish(conn, "A/prepare/g")
    assert give(conn, "prepare_balanced", n=4) == ["A/shards/s1", "A/shards/s2", "A/shards/s3", "B/shards/s2"]
