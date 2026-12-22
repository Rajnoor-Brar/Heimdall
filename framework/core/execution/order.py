"""Which ready task is handed out next (rank 5, round 62 P6a; design 31 · 01 § The overseer, G19 a, F2): `[runs] order`.

`finish_points` (the default): of the ready tasks whose `not_before` has passed, a
merge first (priority), then the tasks of the point with the most shards done (it closes sooner), then by expected
cost, largest first (it shortens the tail); the task's number last, so the choice is the same every time.
`longest_first`: by cost alone. `file`: the sweep's order, the task's number.

A spare that has not stepped in (`tasks.spare`; `quorum.step_in`) goes last under each, when no other task is ready;
with `[runs] spares = "on_failure"`, never."""

from __future__ import annotations

import apsw

ORDERS = {
    "finish_points": "t.priority DESC, coalesce(p.shards_done, 0) DESC, t.cost DESC, t.task",
    "longest_first": "t.cost DESC, t.task",
    "file": "t.task",
}
#: `[runs] spares`: when a spare that has not stepped in is handed out.
SPARES = ("last", "on_failure")


def pick(conn: apsw.Connection, now: int, *, order: str = "finish_points",
         places: tuple[str, ...] = ("overseer", "foremen", "stage"), spares: str = "last") -> int | None:
    """The next task for a free worker, by `order` (P0d: a worker runs one task, whatever its cores); None when none
    is ready."""
    if order not in ORDERS:
        raise ValueError(f"[runs] order: no order {order!r} (one of {', '.join(ORDERS)})")
    marks = ", ".join("?" * len(places))
    row = conn.execute(f"""SELECT t.task FROM tasks t LEFT JOIN points p ON p.point = t.point
                           WHERE t.state = 'ready' AND (t.not_before IS NULL OR t.not_before <= ?)
                             AND t.place IN ({marks}) AND (t.spare = 0 OR ?)
                           ORDER BY t.spare, {ORDERS[order]} LIMIT 1""", (now, *places, spares == "last")).fetchone()
    return row[0] if row else None


def next_wait(conn: apsw.Connection, now: int) -> int | None:
    """When the soonest `not_before` still ahead passes (epoch ms), for the waiting slots' wake; None when none."""
    row = conn.execute("SELECT min(not_before) FROM tasks WHERE state = 'ready' AND not_before > ?", (now,)).fetchone()
    return row[0]
