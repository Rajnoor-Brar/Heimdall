"""Which ready task is handed out next (rank 5; design 31 · 01 § The overseer, G19): `[local]` or `[slurm]`
`task_order` (V763). Of the ready tasks whose `not_before` has passed, a merge goes first (priority) under each, then:

- `sequential`: the point with the most shards done (it closes sooner), then by expected cost, largest first (it
  shortens the tail); the task's number last, so the choice is the same every time;
- `point_balanced`: the point with the fewest shards done, and of those the one with the fewest held now;
- `prepare_balanced`: a shard whose prepare entry nobody has filled or is filling, so as many as can prepare at once;
  then as `sequential`.

Under the last two a task whose entry is being filled is held back (`prepares`), so no worker waits for another's.

A spare that has not stepped in (`tasks.spare`; `quorum.step_in`) goes last under each, when no other task is ready,
held back or not; with `[runs] spares = "on_failure"`, never."""

from __future__ import annotations

import apsw

from core.execution.prepares import Prepares

DEFAULT = "prepare_balanced"
_CLOSEST = "t.priority DESC, coalesce(p.shards_done, 0) DESC, t.cost DESC, t.task"
ORDERS = {
    "sequential": _CLOSEST,
    "point_balanced": "t.priority DESC, coalesce(p.shards_done, 0), coalesce(h.held, 0), t.cost DESC, t.task",
    "prepare_balanced": _CLOSEST,
}
#: `[runs] spares`: when a spare that has not stepped in is handed out.
SPARES = ("last", "on_failure")
_HELD = "LEFT JOIN (SELECT point, count(*) AS held FROM tasks WHERE holder IS NOT NULL GROUP BY point) h ON h.point = t.point"


def pick(conn: apsw.Connection, now: int, *, order: str = DEFAULT,
         places: tuple[str, ...] = ("overseer", "foremen", "stage"), spares: str = "last",
         prepares: Prepares | None = None) -> int | None:
    """The next task for a free worker, by `order` (P0d: a worker runs one task, whatever its cores); None when none
    is ready, or every one is held back. `prepares`: the Run's, None under `sequential` or with no entry to fill."""
    if order not in ORDERS:
        raise ValueError(f"task_order: no order {order!r} (one of {', '.join(ORDERS)})")
    if order == "sequential":
        prepares = None
    filling = prepares.filling(conn) if prepares else set()
    back = prepares.held_back(filling) if filling else "[]"
    ready = f"t.state = 'ready' AND (t.not_before IS NULL OR t.not_before <= ?) AND t.place IN ({', '.join('?' * len(places))})"
    row = conn.execute(f"""SELECT t.task, t.priority, t.spare FROM tasks t LEFT JOIN points p ON p.point = t.point
                           {_HELD if order == 'point_balanced' else ''}
                           WHERE {ready} AND (t.spare = 0 OR ?) AND t.task NOT IN (SELECT value FROM json_each(?))
                           ORDER BY t.spare, {ORDERS[order]} LIMIT 1""",
                       (now, *places, spares == "last", back)).fetchone()
    if row is None:
        return None
    task, priority, spare = row
    if spare:                                          # a needed shard held back is ready: the spare waits for it
        needed = conn.execute(f"""SELECT 1 FROM tasks t WHERE {ready} AND t.spare = 0
                                  AND t.task IN (SELECT value FROM json_each(?)) LIMIT 1""", (now, *places, back)).fetchone()
        return None if needed else task
    if order == "prepare_balanced" and prepares and not priority:
        for tasks in prepares.openers(filling):
            opener = conn.execute(f"""SELECT t.task FROM tasks t WHERE {ready} AND t.spare = 0
                                      AND t.task IN (SELECT value FROM json_each(?))
                                      AND t.task NOT IN (SELECT value FROM json_each(?))
                                      ORDER BY t.cost DESC, t.task LIMIT 1""", (now, *places, tasks, back)).fetchone()
            if opener:
                return opener[0]
    return task


def next_wait(conn: apsw.Connection, now: int) -> int | None:
    """When the soonest `not_before` still ahead passes (epoch ms), for the waiting slots' wake; None when none."""
    row = conn.execute("SELECT min(not_before) FROM tasks WHERE state = 'ready' AND not_before > ?", (now,)).fetchone()
    return row[0]
