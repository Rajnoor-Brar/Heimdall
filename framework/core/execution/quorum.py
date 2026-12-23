"""A sharded point at its quorum (rank 5, round 62 P6a; design 31 · 01 § The overseer, Commit): the point `merging`,
its merge `ready`, its still-queued shards `spared`, and the running ones named for a `Cancel`. Run inside the
transaction that accepted the shard (02 § Invariants: a merge is ready at its point's quorum, P0a).

`step_in`: a point's spares wait (`tasks.spare = 1`) until a needed shard is lost for good."""

from __future__ import annotations

from dataclasses import dataclass, field

import apsw

from core.execution import workdb
from core.primitives.errors import HeimdallError


@dataclass
class AtQuorum:
    merge: int | None = None                       # the merge made ready
    spared: list[int] = field(default_factory=list)
    cancel: list[tuple[int, int, str]] = field(default_factory=list)    # (task, fence, holder) of running spares


def reached(conn: apsw.Connection, point: str) -> AtQuorum | None:
    """When `point` has reached its quorum and is still `open`: what it did; else None."""
    done, quorum = workdb.quorum_count(conn, point)
    state = conn.execute("SELECT state FROM points WHERE point = ?", (point,)).fetchone()
    if state is None or state[0] != "open" or done < quorum:
        return None
    out = AtQuorum()
    conn.execute("UPDATE points SET state = 'merging' WHERE point = ?", (point,))
    for task, fence, state, holder in conn.execute(
            "SELECT task, fence, state, holder FROM tasks WHERE point = ? AND stage = 'points' "
            "AND state IN ('blocked','ready','leased','running') ORDER BY task", (point,)).fetchall():
        if state in ("blocked", "ready"):
            workdb.transition(conn, task, "spared", fence)
            out.spared.append(task)
        else:
            out.cancel.append((task, fence, holder))
    merge = conn.execute("SELECT task, fence FROM tasks WHERE point = ? AND stage = 'combine' AND state = 'blocked'",
                         (point,)).fetchone()
    if merge is not None:
        try:
            workdb.transition(conn, merge[0], "ready", merge[1])
            out.merge = merge[0]
        except HeimdallError:                       # its other needs (a pre stage) not done: readied with them
            pass
    return out


def late(conn: apsw.Connection, point: str) -> list[str]:
    """The shards sent back (requeued, or for another try) once `point` had its quorum: spared, as those queued then
    were; their names."""
    found = conn.execute("""SELECT task, fence, name FROM tasks WHERE point = ? AND stage = 'points' AND state = 'ready'
                              AND (SELECT state FROM points WHERE points.point = tasks.point) IN ('merging','complete')
                            ORDER BY task""", (point,)).fetchall()
    for task, fence, _ in found:
        workdb.transition(conn, task, "spared", fence)
    return [name for _, _, name in found]


def step_in(conn: apsw.Connection, point: str) -> list[tuple[str, str]]:
    """While `point` is open: its needed shards done, going or to come, with its spares stepped in or already started,
    are kept at its quorum while a spare waits. Each spare that steps in is a needed shard from here on: (its name,
    the lost shard's it steps in for). Counted from the tasks alone, so a new overseer reaches the same state."""
    found = conn.execute("SELECT state FROM points WHERE point = ?", (point,)).fetchone()
    if found is None or found[0] != "open":
        return []
    done, quorum = workdb.quorum_count(conn, point)
    coming = conn.execute(
        """SELECT count(*) FROM tasks WHERE point = ? AND stage = 'points'
             AND (state IN ('leased','running','committing','suspect') OR (state IN ('blocked','ready') AND spare = 0))""",
        (point,)).fetchone()[0]
    if done + coming >= quorum:
        return []
    waiting = conn.execute("""SELECT task, name FROM tasks WHERE point = ? AND stage = 'points' AND spare = 1
                                AND state IN ('blocked','ready') ORDER BY task LIMIT ?""",
                           (point, quorum - done - coming)).fetchall()
    lost = [name for (name,) in conn.execute(
        """SELECT name FROM tasks t WHERE point = ? AND stage = 'points' AND state IN ('failed','cancelled')
           ORDER BY (SELECT max(ended) FROM tries WHERE tries.task = t.task) DESC, task DESC LIMIT ?""",
        (point, len(waiting)))][::-1]
    for task, _ in waiting:
        conn.execute("UPDATE tasks SET spare = 0 WHERE task = ?", (task,))
    return [(name, lost[min(i, len(lost) - 1)] if lost else point) for i, (_, name) in enumerate(waiting)]
