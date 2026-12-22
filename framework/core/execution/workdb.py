"""`work.db`: a Run's tasks and its launches (rank 5, design 31 · 02 § work.db).

Opened by the initiator (to create or extend) and by the overseer (its working copy) only, through APSW, which
bundles its own SQLite. `transition` is the only code that writes `tasks.state`: 02's state machine, held by a
property test (tests/core/execution/test_workdb_machine.py). A merge is ready at its point's quorum, every other task
when each of its needs is done. `publish` copies the working copy to `live/work.db`
whole (02 § Publishing, R2); a reader opens that with `immutable=1` (`read_only`).
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import time
import weakref
from pathlib import Path

import apsw

from core.primitives.errors import HeimdallError

SCHEMA = Path(__file__).with_name("schema.sql")
APPLICATION_ID = 0x48454D33                       # 'HEM3'
USER_VERSION = 2
PRAGMAS = ("journal_mode=WAL", "synchronous=NORMAL", "foreign_keys=ON", "busy_timeout=0")

#: A task holds a worker's lease in these states (02's CHECKs on `holder` and `lease_until`).
HELD = frozenset({"leased", "running", "committing", "suspect"})
#: The causes of a try ended by the task itself (its `tries`), and by the staff (its `requeues`); `busy` is neither.
OWN = frozenset({"failed", "stalled", "timeout", "count", "missing", "card", "changed", "oom", "upstream", "prelim",
                 "plan"})
STAFF = frozenset({"worker", "requeued", "lost"})
BUSY = "busy"
#: A new launch takes a task back from any state no worker holds (02: `cancelled → ready`, the next launch; a task
#: whose point must run again, `done` too).
LAUNCH = "launch"
#: Recovery's (02): a task done whose point has no `.complete` runs again; one whose `.complete` holds its identity is
#: done; a held task its foreman re-announced is kept.
UNMARKED, FOUND, KEPT = "unmarked", "found", "kept"
#: A Slurm run whose every foreman size is given up fails the foremen's work still waiting, at no try (round 64 P0b).
SLURM = "slurm"


class Stale(Exception):
    """A message with a fence other than the task's live one: it changes nothing (02 § Invariants)."""


def open_db(path: Path, *, create: bool = False) -> apsw.Connection:
    """A working copy, 02's pragmas set; `create`: a new file with 02's schema. A file of another application, or of
    a newer schema, is refused."""
    if not create and not Path(path).is_file():
        raise HeimdallError(f"no work.db at {path}", where=str(path))
    conn = apsw.Connection(str(path))
    for pragma in PRAGMAS:
        conn.execute(f"PRAGMA {pragma}")
    if create:
        with transaction(conn):
            conn.execute(SCHEMA.read_text(encoding="utf-8"))
    check(conn, path)
    if conn.execute("PRAGMA user_version").fetchone()[0] == 1:          # from before spares waited (tasks.spare)
        with transaction(conn):
            conn.execute("ALTER TABLE tasks ADD COLUMN spare INTEGER NOT NULL DEFAULT 0 CHECK (spare IN (0, 1))")
            conn.execute("CREATE INDEX tasks_spare ON tasks(point) WHERE spare = 1")
            conn.execute("PRAGMA user_version = 2")
    return conn


def read_only(path: Path) -> apsw.Connection:
    """A reader's connection to a published `live/work.db`: `immutable=1`, no -wal, no locks (safe on NFS)."""
    conn = apsw.Connection(f"file:{Path(path).resolve()}?immutable=1",
                           flags=apsw.SQLITE_OPEN_READONLY | apsw.SQLITE_OPEN_URI)
    check(conn, path)
    return conn


def check(conn: apsw.Connection, path) -> None:
    app = conn.execute("PRAGMA application_id").fetchone()[0]
    if app != APPLICATION_ID:
        raise HeimdallError(f"{path} is not a work.db (application_id {app:#x}, not {APPLICATION_ID:#x})",
                            where=str(path), hint="a Run's live/work.db is Heimdall's own; nothing else writes it")
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    if version > USER_VERSION:
        raise HeimdallError(f"{path} is of a newer Heimdall (schema {version}; this one reads up to {USER_VERSION})",
                            where=str(path), hint="run it with the Heimdall that launched it")


@contextlib.contextmanager
def transaction(conn: apsw.Connection):
    """One write transaction, `BEGIN IMMEDIATE`; inside another, a savepoint of it."""
    if conn.in_transaction:
        with conn:
            yield conn
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


# ── the rows the initiator adds ─────────────────────────────────────────────────────────────────────────────

def set_meta(conn: apsw.Connection, **values) -> None:
    with transaction(conn):
        for key, value in values.items():
            conn.execute("INSERT INTO meta(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                         (key, value if isinstance(value, str) else json.dumps(value, sort_keys=True)))


def meta(conn: apsw.Connection) -> dict[str, str]:
    return dict(conn.execute("SELECT key, value FROM meta"))


def add_launch(conn: apsw.Connection, *, scheduler: str, argv: list[str], intensity: int, packaging: str,
               began: int) -> int:
    """A new launch, numbered one past the last: its attempt number."""
    with transaction(conn):
        launch = conn.execute("SELECT coalesce(max(launch), 0) + 1 FROM launches").fetchone()[0]
        conn.execute("INSERT INTO launches(launch, scheduler, argv, intensity, packaging, began) VALUES (?,?,?,?,?,?)",
                     (launch, scheduler, json.dumps(list(argv)), intensity, packaging, began))
    return launch


def add_graph(conn: apsw.Connection, graph, launch: int, encode) -> dict[str, int]:
    """The graph's points and tasks added to `work.db` in one transaction, for `launch`. A point or task already there
    (an earlier launch's) is updated in place and its history kept: a task no worker holds is taken back by
    `transition(…, cause=LAUNCH)`, one a worker holds refuses the launch. Returns each task's number by name."""
    with transaction(conn):
        for row in graph.points:
            conn.execute("""INSERT INTO points(point, identity, events, quorum, shards, library, state, launch)
                            VALUES (?,?,?,?,?,?,?,?)
                            ON CONFLICT(point) DO UPDATE SET identity = excluded.identity, events = excluded.events,
                              quorum = excluded.quorum, shards = excluded.shards, library = excluded.library,
                              shards_done = min(shards_done, excluded.shards), state = excluded.state,
                              launch = excluded.launch""",
                         (row.point, row.identity, row.events, row.quorum, row.shards, row.library, row.state, launch))
        numbers: dict[str, int] = {}
        for task in graph.tasks:
            found = conn.execute("SELECT task, state FROM tasks WHERE name = ?", (task.name,)).fetchone()
            values = (task.stage, task.kind, task.point, task.shard, launch, task.cores, task.events, task.cost,
                      task.place, task.priority, task.max_tries, task.max_requeues, encode(task.spec), int(task.spare))
            if found is None:
                numbers[task.name] = conn.execute(
                    """INSERT INTO tasks(stage, kind, point, shard, launch, cores, events, cost, place, priority,
                                         max_tries, max_requeues, spec, spare, name, state)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'blocked') RETURNING task""",
                    (*values, task.name)).fetchone()[0]
                continue
            number, state = found
            if state in HELD:
                raise HeimdallError(f"task {task.name} is held by a worker ({state}): a launch of this Run is still live",
                                    hint="heimdall runs -s <AER>")
            conn.execute("""UPDATE tasks SET stage=?, kind=?, point=?, shard=?, launch=?, cores=?, events=?, cost=?,
                            place=?, priority=?, max_tries=?, max_requeues=?, spec=?, spare=? WHERE task=?""",
                         (*values, number))
            numbers[task.name] = number
        for task in graph.tasks:
            conn.execute("DELETE FROM deps WHERE task = ?", (numbers[task.name],))
            for need in task.needs:
                conn.execute("INSERT INTO deps(task, needs) VALUES (?, ?)", (numbers[task.name], numbers[need]))
        for task in graph.tasks:
            state = conn.execute("SELECT state, fence FROM tasks WHERE task = ?", (numbers[task.name],)).fetchone()
            if state[0] != "blocked":
                transition(conn, numbers[task.name], "blocked", state[1], cause=LAUNCH)
            if not task.needs:
                transition(conn, numbers[task.name], "ready", state[1] if state[0] == "blocked" else state[1] + 1)
    return numbers


# ── the one writer of tasks.state ───────────────────────────────────────────────────────────────────────────

def _row(conn, task: int) -> dict:
    row = conn.execute("""SELECT state, fence, tries, max_tries, requeues, max_requeues, not_before, stage, point
                          FROM tasks WHERE task = ?""", (task,)).fetchone()
    if row is None:
        raise HeimdallError(f"no task {task} in work.db")
    keys = ("state", "fence", "tries", "max_tries", "requeues", "max_requeues", "not_before", "stage", "point")
    return dict(zip(keys, row))


def transition(conn: apsw.Connection, task: int, to: str, fence: int, *, cause: str | None = None,
               holder: str | None = None, lease_until: int | None = None, not_before: int | None = None,
               now: int = 0) -> str:
    """Move `task` to `to`, as 02's state machine allows, and return the state it reached (a retry or a requeue past
    its limit reaches `failed`). `fence` must be the task's live one, else `Stale` and nothing changes. Refused, with
    nothing changed, when the machine has no such edge."""
    with transaction(conn):
        row = _row(conn, task)
        frm = row["state"]
        if fence != row["fence"]:
            raise Stale(f"task {task}: fence {fence}, live {row['fence']}")
        sets: dict = {}

        def refuse(why: str = ""):
            raise HeimdallError(f"task {task}: no transition {frm} → {to}" + (f" ({why})" if why else "")
                                + (f", cause {cause}" if cause else ""))

        if cause == LAUNCH:                                   # a new launch takes it back
            if frm in HELD or to != "blocked":
                refuse("a launch takes back a task no worker holds, to blocked")
            sets.update(state="blocked", holder=None, lease_until=None, not_before=None, tries=0, requeues=0,
                        fence=row["fence"] + (1 if frm != "blocked" else 0))
        elif (frm, to) == ("blocked", "ready"):
            merge = row["stage"] == "combine" and row["point"] is not None
            waiting = conn.execute("""SELECT count(*) FROM deps JOIN tasks t ON t.task = deps.needs
                                      WHERE deps.task = ? AND t.state != 'done'
                                        AND NOT (? AND t.stage = 'points' AND t.point IS ?)
                                        AND NOT (? AND t.state IN ('failed','cancelled','spared'))""",
                                   (task, merge, row["point"], row["stage"] == "sync")).fetchone()[0]
            if waiting:
                refuse(f"{waiting} of its needs not done")
            if merge:
                done, quorum = quorum_count(conn, row["point"])
                if done < quorum:
                    refuse(f"its point's quorum not reached: {done} of {quorum} shards done")
            sets.update(state="ready")
        elif (frm, to) == ("ready", "leased"):
            if holder is None or lease_until is None:
                refuse("a lease names its holder and its end")
            if row["not_before"] is not None and now < row["not_before"]:
                refuse("not before its wait has passed")
            sets.update(state="leased", fence=row["fence"] + 1, holder=holder, lease_until=lease_until, not_before=None)
        elif (frm, to) in (("leased", "running"), ("running", "committing")):
            sets.update(state=to)
        elif (frm, to) == ("committing", "done"):
            sets.update(state="done", holder=None, lease_until=None)
        elif frm in ("leased", "running", "committing") and to == "suspect":
            sets.update(state="suspect")
        elif frm == "suspect" and to == "ready":                     # its holder proven gone
            sets.update(_requeued(row), fence=row["fence"] + 1)
        elif frm in ("leased", "running") and to == "ready" and cause == BUSY:
            if not_before is None:
                refuse("Busy waits: not_before")
            sets.update(state="ready", holder=None, lease_until=None, not_before=not_before)
        elif frm in ("leased", "running", "committing") and to == "ready" and cause in STAFF:
            sets.update(_requeued(row))
        elif frm in ("running", "committing") and to in ("ready", "failed") and cause in OWN:
            tries = row["tries"] + 1
            last = to == "failed" or tries >= row["max_tries"]
            sets.update(state="failed" if last else "ready", tries=tries, holder=None, lease_until=None)
        elif frm in ("blocked", "ready") and to == "spared":
            sets.update(state="spared", not_before=None)
        elif frm in ("leased", "running") and to == "cancelled":
            sets.update(state="cancelled", holder=None, lease_until=None)
        elif (frm, to) == ("cancelled", "ready"):
            sets.update(state="ready")
        elif frm in ("blocked", "ready") and to == "failed" and cause in ("upstream", SLURM):
            sets.update(state="failed", not_before=None)
        elif (frm, to) == ("suspect", "running") and cause == KEPT:
            sets.update(state="running")
        elif (frm, to) == ("done", "ready") and cause == UNMARKED:
            sets.update(state="ready", fence=row["fence"] + 1)
        elif to == "done" and cause == FOUND and frm != "done":
            sets.update(state="done", holder=None, lease_until=None, not_before=None)
        else:
            refuse()
        columns = ", ".join(f"{k} = ?" for k in sets)
        conn.execute(f"UPDATE tasks SET {columns} WHERE task = ?", (*sets.values(), task))
        if row["point"] is not None and row["stage"] == "points" and "done" in (frm, sets["state"]):
            conn.execute("""UPDATE points SET shards_done = (SELECT count(*) FROM tasks
                              WHERE tasks.point = points.point AND stage = 'points' AND state = 'done')
                            WHERE point = ?""", (row["point"],))
        return sets["state"]


def quorum_count(conn: apsw.Connection, point: str) -> tuple[int, int]:
    """A point's shards done and its quorum. Done counts `shards_done` and the shards that never had a task (complete
    before their launch, so the graph skipped them): a merge is ready at its point's quorum, not at its last shard
    (02 § Invariants, round 61's review R1)."""
    quorum, shards, done, rows = conn.execute(
        """SELECT quorum, shards, shards_done,
                  (SELECT count(*) FROM tasks WHERE tasks.point = points.point AND stage = 'points')
           FROM points WHERE point = ?""", (point,)).fetchone()
    return done + max(shards - rows, 0), quorum


def _requeued(row: dict) -> dict:
    """A try ended by the staff: `requeues + 1`, costing no try; past `max_requeues` the task fails (R4)."""
    requeues = row["requeues"] + 1
    return dict(state="failed" if requeues > row["max_requeues"] else "ready", requeues=requeues, holder=None,
                lease_until=None)


# ── publishing (02 § Publishing, R2) ────────────────────────────────────────────────────────────────────────

def discard_unpublished(live: Path) -> list[Path]:
    """An interrupted VACUUM's files, never the published database. Called only with the overseer lock held."""
    removed = []
    for path in live.glob("work.db.*.tmp*"):
        if re.fullmatch(r"work\.db\.\d+\.tmp(?:-journal)?", path.name):
            path.unlink(missing_ok=True)
            removed.append(path)
    return removed


class Publisher:
    """Publishes a working copy to `<live>/work.db` when its changes moved since the last publish."""

    def __init__(self, conn: apsw.Connection, live: Path):
        self.conn, self.live = conn, Path(live)
        self.seen: int | None = None

    def publish(self) -> float | None:
        """`VACUUM INTO` a `<pid>.tmp`, fsync, rename over `work.db`, fsync the folder; its cost in ms, or None when
        nothing was written since the last publish."""
        changes = self.conn.total_changes()
        if changes == self.seen:
            return None
        began = time.perf_counter()
        self.live.mkdir(parents=True, exist_ok=True)
        tmp = self.live / f"work.db.{os.getpid()}.tmp"
        tmp.unlink(missing_ok=True)
        self.conn.execute("VACUUM INTO ?", (str(tmp),))
        with open(tmp, "rb") as handle:
            os.fsync(handle.fileno())
        os.replace(tmp, self.live / "work.db")
        folder = os.open(self.live, os.O_RDONLY)
        try:
            os.fsync(folder)
        finally:
            os.close(folder)
        self.seen = changes
        return (time.perf_counter() - began) * 1000


def verdict(conn: apsw.Connection) -> str:
    """What the Run's tasks come to: `failed` when one failed for good, but a sync (a client away), and a shard whose
    point its spares covered (V596); else `done`."""
    failed = conn.execute(
        """SELECT count(*) FROM tasks WHERE state = 'failed' AND stage != 'sync' AND NOT (shard IS NOT NULL AND stage = 'points'
           AND (SELECT state FROM points WHERE points.point = tasks.point) = 'complete')""").fetchone()[0]
    return "failed" if failed else "done"


def counted(conn: apsw.Connection) -> dict[str, int]:
    """An `end` line's `points`."""
    points = dict(conn.execute("SELECT state, count(*) FROM points GROUP BY state").fetchall())
    return {"complete": points.get("complete", 0), "failed": points.get("failed", 0)}


def publish(conn: apsw.Connection, live: Path) -> float | None:
    """What 02 calls `workdb.publish(conn, live_dir)`: a Publisher kept a connection and folder, so "changed since the
    last publish" is the connection's own."""
    kept = _PUBLISHERS.setdefault(conn, {})
    if str(live) not in kept:
        kept[str(live)] = Publisher(conn, live)
    return kept[str(live)].publish()


_PUBLISHERS: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def renew(conn: apsw.Connection, task: int, fence: int, until: int) -> bool:
    """A held task's lease renewed to `until` (a beat listing it, 01 § Leases); False when its fence is not the live
    one or no one holds it."""
    conn.execute("UPDATE tasks SET lease_until = ? WHERE task = ? AND fence = ? AND state IN "
                 "('leased','running','committing')", (until, task, fence))
    return conn.changes() > 0
