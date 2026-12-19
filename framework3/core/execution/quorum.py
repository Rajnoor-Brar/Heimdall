"""A sharded point at its quorum (rank 5, round 62 P6a; design 31 · 01 § The overseer, Commit): the point `merging`,
its merge `ready`, its still-queued shards `spared`, and the running ones named for a `Cancel`. Run inside the
transaction that accepted the shard (02 § Invariants: a merge is ready at its point's quorum, P0a)."""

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
