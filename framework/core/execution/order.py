"""Which ready task is handed out next (rank 5; design 31 · 01 § The overseer; design 36, P3): `task_order` in `[local]`
or `[slurm]`.

A merge goes first under each (priority), so a point closes as soon as it can. Then:

- `sequential`: the tasks of the point with the most shards done, then the costliest: points complete one by one.
- `point_balanced`: the tasks of the point with the fewest shards done, then the fewest held: points go on together. A
  shard that failed is not done, one that runs only settles a tie.
- `prepare_balanced`, the default: the prepares more than one task waits for, then as `sequential`: as many points as can
  prepare at once do, and no shard waits.

The task's number comes last, so the choice is the same every time.

A spare that has not stepped in (`tasks.spare`; `quorum.step_in`) goes last under each, when no needed shard is ready
or still waits for its prepare; with `[runs] spares = "on_failure"`, never."""

from __future__ import annotations

import apsw

DEFAULT = "prepare_balanced"
_IN_TURN = "coalesce(p.shards_done, 0) DESC, t.cost DESC, t.task"
ORDERS = {
    "sequential": f"t.priority DESC, {_IN_TURN}",
    "point_balanced": """t.priority DESC, coalesce(p.shards_done, 0),
                         (SELECT count(*) FROM tasks h WHERE h.point = t.point AND h.holder IS NOT NULL), t.cost DESC, t.task""",
    "prepare_balanced": f"""t.priority DESC, (t.stage = 'prepare' AND (SELECT count(*) FROM deps WHERE needs = t.task) > 1) DESC,
                           {_IN_TURN}""",
}
#: `[runs] spares`: when a spare that has not stepped in is handed out.
SPARES = ("last", "on_failure")
#: A shard its point needs, held back: it goes before any spare, so a spare waits with it.
_HELD_BACK = "EXISTS (SELECT 1 FROM tasks WHERE state = 'blocked' AND stage = 'points' AND spare = 0)"


def pick(conn: apsw.Connection, now: int, *, order: str = DEFAULT,
         places: tuple[str, ...] = ("overseer", "foremen", "stage"), spares: str = "last") -> int | None:
    """The next task for a free worker, by `order` (P0d: a worker runs one task, whatever its cores); None when none
    is ready."""
    if order not in ORDERS:
        raise ValueError(f"task_order: no order {order!r} (one of {', '.join(ORDERS)})")
    marks = ", ".join("?" * len(places))
    row = conn.execute(f"""SELECT t.task, t.spare FROM tasks t LEFT JOIN points p ON p.point = t.point
                           WHERE t.state = 'ready' AND (t.not_before IS NULL OR t.not_before <= ?)
                             AND t.place IN ({marks}) AND (t.spare = 0 OR ?)
                           ORDER BY t.spare, {ORDERS[order]} LIMIT 1""", (now, *places, spares == "last")).fetchone()
    if row is None or row[1] and conn.execute(f"SELECT {_HELD_BACK}").fetchone()[0]:
        return None
    return row[0]


def next_wait(conn: apsw.Connection, now: int) -> int | None:
    """When the soonest `not_before` still ahead passes (epoch ms), for the waiting slots' wake; None when none."""
    row = conn.execute("SELECT min(not_before) FROM tasks WHERE state = 'ready' AND not_before > ?", (now,)).fetchone()
    return row[0]
