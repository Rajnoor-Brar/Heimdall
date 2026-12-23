"""Which ready task goes next (round 62 P6a; design 31 · 01 § The overseer, G19; `task_order`, V763). A merge first,
a waiting spare last, under each: `sequential` by the point with the most shards done, then the largest cost, the
task's number last; `point_balanced` by the fewest done, then the fewest held; `prepare_balanced` a shard of each
unfilled prepare entry, then as `sequential`. Under the last two a task whose entry is being filled is held back. A
task whose `not_before` is ahead, or of another place, is passed over; a worker takes a task whatever its cores."""

from __future__ import annotations

import msgspec
import pytest

from core.execution import order, workdb
from core.execution.prepares import STAMP, Prepares
from core.primitives.spec import Prepare, encode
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
    workdb.transition(conn, task_, "failed", 1, cause="failed")
    assert name_of(conn, order.pick(conn, 0, order="point_balanced")) == "A/shards/s2"


# ── the prepare entries ──────────────────────────────────────────────────────────────────────────────────────

def prepared(scratch, points: dict[str, str], shards: int = 3, spares: int = 0):
    """Each point of `points` with the prepare entry named, `shards` needed and `spares` more: the work.db."""
    tasks, rows = [], []
    for name, entry in points.items():
        some, row_ = sharded(name, shards + spares, shards)
        for one in some:
            if one.shard:
                one.spec = msgspec.structs.replace(one.spec, prepare=[Prepare(tag="g", dir=str(scratch / entry), argv=["x"])])
        tasks += some
        rows.append(row_)
    return made(scratch, tasks, rows)


def give(conn, prepares, kind="prepare_balanced", n: int = 1, **more) -> list[str | None]:
    out = []
    for _ in range(n):
        out.append(name_of(conn, order.pick(conn, 0, order=kind, prepares=prepares, **more)))
        if out[-1]:
            lease(conn, out[-1])
    return out


def stamp(scratch, entry: str) -> None:
    (scratch / entry).mkdir(exist_ok=True)
    (scratch / entry / STAMP).write_text("{}", encoding="utf-8")


def test_prepare_balanced_prepares_every_point_at_once_then_finishes_them_in_turn(scratch):
    conn = prepared(scratch, {"A": "ea", "B": "eb", "C": "ec"})
    prepares = Prepares(conn, 0.0)
    assert give(conn, prepares, n=4) == ["A/shards/s1", "B/shards/s1", "C/shards/s1", None]     # the rest held back
    stamp(scratch, "eb")
    assert give(conn, prepares, n=3) == ["B/shards/s2", "B/shards/s3", None]
    stamp(scratch, "ea")
    assert give(conn, prepares) == ["A/shards/s2"]


def test_sequential_gives_every_shard_of_the_first_point(scratch):
    conn = prepared(scratch, {"A": "ea", "B": "eb"})
    assert give(conn, Prepares(conn, 0.0), "sequential", n=4) == [f"A/shards/s{i}" for i in (1, 2, 3)] + ["B/shards/s1"]


def test_point_balanced_holds_back_what_another_prepares(scratch):
    conn = prepared(scratch, {"A": "ea", "B": "eb"})
    prepares = Prepares(conn, 0.0)
    assert give(conn, prepares, "point_balanced", n=3) == ["A/shards/s1", "B/shards/s1", None]
    stamp(scratch, "ea")
    assert give(conn, prepares, "point_balanced") == ["A/shards/s2"]


def test_points_of_one_card_prepare_it_once(scratch):
    conn = prepared(scratch, {"A": "same", "B": "same", "C": "ec"})
    assert give(conn, Prepares(conn, 0.0), n=3) == ["A/shards/s1", "C/shards/s1", None]


def test_a_filled_entry_holds_nothing_back(scratch):
    stamp(scratch, "ea")
    conn = prepared(scratch, {"A": "ea", "B": "eb"})
    assert give(conn, Prepares(conn, 0.0), n=5) == ["B/shards/s1", "A/shards/s1", "A/shards/s2", "A/shards/s3", None]


@pytest.mark.parametrize("ended", ["ready", "failed"])
def test_when_the_one_preparing_ends_the_next_takes_it_over(scratch, ended):
    """Sent back by the staff, or failed for good: the entry unfilled, another shard is handed out for it."""
    conn = prepared(scratch, {"A": "ea"})
    prepares = Prepares(conn, 0.0)
    assert give(conn, prepares, n=2) == ["A/shards/s1", None]
    workdb.transition(conn, number(conn, "A/shards/s1"), ended, 1, cause="failed" if ended == "failed" else "lost")
    assert give(conn, prepares, n=2) == [{"ready": "A/shards/s1", "failed": "A/shards/s2"}[ended], None]


def test_a_spare_waits_for_the_shards_held_back(scratch):
    conn = prepared(scratch, {"A": "ea"}, shards=2, spares=1)
    other, pb = sharded("B", 2, 1)
    workdb.add_graph(conn, type("G", (), {"tasks": other, "points": [pb]}), 1, encode)
    prepares = Prepares(conn, 0.0)
    assert give(conn, prepares, n=3) == ["A/shards/s1", "B/shards/s1", None]        # B's spare: A's s2 goes before it
    stamp(scratch, "ea")
    assert give(conn, prepares, n=3) == ["A/shards/s2", "A/shards/s3", "B/shards/s2"]
