"""Which ready task is handed out next (rank 5, round 62 P6a; design 31 · 01 § The overseer, G19 a, F2): `[runs] order`.

`finish_points` (the default): of the ready tasks that fit the cores offered and whose `not_before` has passed, a
merge first (priority), then the tasks of the point with the most shards done (it closes sooner), then by expected
cost, largest first (it shortens the tail); the task's number last, so the choice is the same every time.
`longest_first`: by cost alone. `file`: the sweep's order, the task's number."""

from __future__ import annotations

import apsw

ORDERS = {
    "finish_points": "t.priority DESC, coalesce(p.shards_done, 0) DESC, t.cost DESC, t.task",
    "longest_first": "t.cost DESC, t.task",
    "file": "t.task",
}


def pick(conn: apsw.Connection, cores: int, now: int, *, order: str = "finish_points",
         places: tuple[str, ...] = ("overseer", "foremen", "stage")) -> int | None:
    """The next task for a slot of `cores` cores, by `order`; None when none fits."""
    if order not in ORDERS:
        raise ValueError(f"[runs] order: no order {order!r} (one of {', '.join(ORDERS)})")
    marks = ", ".join("?" * len(places))
    row = conn.execute(f"""SELECT t.task FROM tasks t LEFT JOIN points p ON p.point = t.point
                           WHERE t.state = 'ready' AND t.cores <= ? AND (t.not_before IS NULL OR t.not_before <= ?)
                             AND t.place IN ({marks})
                           ORDER BY {ORDERS[order]} LIMIT 1""", (cores, now, *places)).fetchone()
    return row[0] if row else None


def next_wait(conn: apsw.Connection, now: int) -> int | None:
    """When the soonest `not_before` still ahead passes (epoch ms), for the waiting slots' wake; None when none."""
    row = conn.execute("SELECT min(not_before) FROM tasks WHERE state = 'ready' AND not_before > ?", (now,)).fetchone()
    return row[0]
