"""`work.db`'s schema (round 61 P3a): design 02's DDL exactly, each CHECK refusing its bad row, and a file of another
application or a newer schema refused."""

from __future__ import annotations

import json
import re
from pathlib import Path
import apsw
import pytest

from support import REPO
from core.execution import workdb
from core.primitives.errors import HeimdallError

DESIGN = REPO / ".plans" / "design_plans" / "31_overhaul" / "02_Records.md"     # as the branch was made

#: A row each table accepts, as columns → values; each case below breaks one column of it.
GOOD = {
    "launches": {"launch": 1, "scheduler": "direct", "argv": "[]", "intensity": 2, "packaging": "normal", "began": 1},
    "points": {"point": "p1", "identity": "ab", "events": 10, "quorum": 1, "shards": 1, "shards_done": 0,
               "state": "open", "launch": 1},
    "tasks": {"task": 1, "name": "p1", "stage": "points", "kind": "chain", "point": "p1", "launch": 1, "cores": 1,
              "events": 10, "cost": 1.0, "place": "foremen", "state": "ready", "max_tries": 1, "max_requeues": 5,
              "spec": b"x"},
    "tries": {"task": 1, "fence": 1, "launch": 1, "holder": "w_00_001", "host": "h", "began": 1, "verdict": "done"},
    "staff": {"staff": "f00", "launch": 1, "kind": "foreman", "state": "up"},
    "asks": {"file": "1-stop.ask", "verb": "stop", "by_uid": 1, "at": 1},
    "deps": {"task": 1, "needs": 2},
}
#: (table, the change, what the CHECK says): one a CHECK of 02's DDL.
BAD = [
    ("launches", {"scheduler": "cron"}, "scheduler"),
    ("launches", {"intensity": 6}, "intensity"),
    ("launches", {"packaging": "zip"}, "packaging"),
    ("launches", {"verdict": "won", "ended": 2}, "verdict"),
    ("launches", {"ended": 2}, "ended and verdict together"),
    ("points", {"events": -1}, "events"),
    ("points", {"quorum": 0}, "quorum"),
    ("points", {"shards": 1, "quorum": 2}, "shards >= quorum"),
    ("points", {"shards_done": 2}, "shards_done"),
    ("points", {"state": "running"}, "state"),
    ("tasks", {"stage": "draw"}, "stage"),
    ("tasks", {"spare": 2}, "spare"),
    ("tasks", {"kind": "python"}, "kind"),
    ("tasks", {"cores": 0}, "cores"),
    ("tasks", {"events": -1}, "events"),
    ("tasks", {"cost": 0.0}, "cost"),
    ("tasks", {"place": "login"}, "place"),
    ("tasks", {"state": "paused"}, "state"),
    ("tasks", {"fence": -1}, "fence"),
    ("tasks", {"max_tries": 0}, "max_tries"),
    ("tasks", {"max_requeues": -1}, "max_requeues"),
    ("tasks", {"state": "leased", "lease_until": 5}, "a held task names its holder"),
    ("tasks", {"state": "leased", "holder": "w_00_001"}, "a held task has a lease"),
    ("tasks", {"holder": "w_00_001", "lease_until": 5}, "a ready task has no holder"),
    ("tasks", {"point": None, "shard": "s1"}, "a shard has its point"),
    ("tasks", {"stage": "plot", "kind": "chain"}, "plot is internal"),
    ("tasks", {"stage": "points", "kind": "internal"}, "points is a chain"),
    ("tasks", {"state": "blocked", "not_before": 5}, "not_before only on ready"),
    ("tries", {"verdict": "won"}, "verdict"),
    ("staff", {"kind": "boss"}, "kind"),
    ("staff", {"state": "asleep"}, "state"),
    ("asks", {"verb": "reboot"}, "verb"),
    ("deps", {"needs": 1}, "a task needs another"),
    ("deps", {"rule": "maybe"}, "rule"),
]


#: The schema as it was before a need had its rule: what an unfinished Run may still hold.
OLD = Path(__file__).parent / "fixtures" / "schema_2.sql"


@pytest.fixture
def db(scratch):
    conn = workdb.open_db(scratch / "work.db", create=True)
    conn.execute("PRAGMA foreign_keys=OFF")                   # each table on its own: only its CHECKs are under test
    return conn


def _insert(conn, table: str, row: dict) -> None:
    conn.execute(f"INSERT INTO {table}({', '.join(row)}) VALUES ({', '.join('?' * len(row))})", tuple(row.values()))


def test_the_schema_is_designs_ddl_exactly():
    if not DESIGN.is_file():
        pytest.skip("design 31 has closed")
    ddl = re.search(r"```sql\n(.*?)```", DESIGN.read_text(encoding="utf-8"), re.S).group(1)
    assert workdb.SCHEMA.read_text(encoding="utf-8") == ddl


@pytest.mark.parametrize("table", sorted(GOOD))
def test_a_good_row_is_taken(db, table):
    _insert(db, table, GOOD[table])


@pytest.mark.parametrize("table, change, what", BAD, ids=[f"{t}-{w}" for t, _, w in BAD])
def test_each_check_refuses_its_bad_row(db, table, change, what):
    with pytest.raises(apsw.ConstraintError):
        _insert(db, table, {**GOOD[table], **change})


def test_every_check_of_the_ddl_has_its_case():
    checks = workdb.SCHEMA.read_text(encoding="utf-8").count("CHECK")
    assert len(BAD) >= checks, (len(BAD), checks)


def test_pragmas_and_header(scratch):
    conn = workdb.open_db(scratch / "work.db", create=True)
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert conn.execute("PRAGMA application_id").fetchone()[0] == 0x48454D33
    assert conn.execute("PRAGMA user_version").fetchone()[0] == workdb.USER_VERSION == 3


def test_a_work_db_from_before_spares_waited_is_taken_up(scratch):
    """Schema 1 had no `tasks.spare`: opened to be written, it gains the column, every task a needed one."""
    conn = apsw.Connection(str(scratch / "work.db"))
    conn.execute(OLD.read_text(encoding="utf-8"))
    conn.execute("DROP INDEX tasks_spare")
    conn.execute("ALTER TABLE tasks DROP COLUMN spare")
    conn.execute("PRAGMA user_version = 1")
    conn.close()
    workdb.read_only(scratch / "work.db").close()                       # a reader takes it as it is
    conn = workdb.open_db(scratch / "work.db")
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 3
    assert "spare" in [r[1] for r in conn.execute("PRAGMA table_info(tasks)")]


def test_a_work_db_from_before_needs_had_rules_is_taken_up_and_finished(scratch):
    """Schema 2, a sharded point half done and a sync after it: its history kept, a merge's shards its quorum's, a
    sync's needs only to end, a prepare a stage it can hold; its indexes and checks those of a new file."""
    path = scratch / "work.db"
    old = apsw.Connection(str(path))
    old.execute(OLD.read_text(encoding="utf-8"))
    workdb.add_launch(old, scheduler="direct", argv=[], intensity=2, packaging="normal", began=1)
    _insert(old, "points", {**GOOD["points"], "shards": 3, "quorum": 2, "shards_done": 1})
    for n in (1, 2, 3):
        _insert(old, "tasks", {**GOOD["tasks"], "task": n, "name": f"p1/shards/s{n}", "shard": f"s{n}",
                               "state": "done" if n == 1 else "ready"})
    _insert(old, "tasks", {**GOOD["tasks"], "task": 4, "name": "p1/merge", "stage": "combine", "state": "blocked"})
    _insert(old, "tasks", {**GOOD["tasks"], "task": 5, "name": "sync", "stage": "sync", "kind": "internal",
                           "point": None, "state": "blocked"})
    old.execute("INSERT INTO deps(task, needs) VALUES (4,1),(4,2),(4,3),(5,4)")
    _insert(old, "tries", GOOD["tries"] | {"ended": 2})
    old.close()
    workdb.read_only(path).close()                                      # a reader takes it as it is
    conn = workdb.open_db(path)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 3
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert conn.execute("SELECT task, needs, rule FROM deps").fetchall() == [
        (4, 1, "quorum"), (4, 2, "quorum"), (4, 3, "quorum"), (5, 4, "ended")]
    assert conn.execute("SELECT count(*) FROM tries").fetchone()[0] == 1
    new = workdb.open_db(scratch / "new.db", create=True)
    shape = "SELECT name FROM sqlite_schema WHERE type = ? AND sql IS NOT NULL ORDER BY name"
    for kind in ("table", "index"):
        assert conn.execute(shape, (kind,)).fetchall() == new.execute(shape, (kind,)).fetchall()
    assert conn.execute("PRAGMA table_info(tasks)").fetchall() == new.execute("PRAGMA table_info(tasks)").fetchall()
    _done(conn, 2)
    assert workdb.transition(conn, 4, "ready", 0) == "ready"
    _insert(conn, "tasks", {**GOOD["tasks"], "task": 9, "name": "p1/prepare/sherpa", "stage": "prepare"})
    with pytest.raises(apsw.ConstraintError):
        _insert(conn, "tasks", {**GOOD["tasks"], "task": 10, "name": "x", "stage": "draw"})


def test_a_need_that_names_nothing_or_a_loop_is_refused_before_anything_is_written(scratch):
    from graphs import made, point, task
    with pytest.raises(HeimdallError, match="post needs pz, which this launch has not"):
        made(scratch / "a", [task("post", stage="post", needs=["pz"])], [])
    with pytest.raises(HeimdallError, match="tasks wait for each other: pa → pb → pa|pb → pa → pb"):
        made(scratch / "b", [task("pa", needs=["pb"]), task("pb", needs=["pa"])], [point("pa"), point("pb")])


def test_a_newer_schema_is_refused(scratch):
    workdb.open_db(scratch / "work.db", create=True).execute("PRAGMA user_version = 4")
    with pytest.raises(HeimdallError, match="newer Heimdall"):
        workdb.open_db(scratch / "work.db")


def test_another_applications_file_is_refused(scratch):
    apsw.Connection(str(scratch / "other.db")).execute("PRAGMA application_id = 7; CREATE TABLE t(x)")
    with pytest.raises(HeimdallError, match="not a work.db"):
        workdb.open_db(scratch / "other.db")


def test_a_missing_file_is_refused_unless_created(scratch):
    with pytest.raises(HeimdallError, match="no work.db"):
        workdb.open_db(scratch / "none.db")


def test_meta_and_launches(scratch):
    conn = workdb.open_db(scratch / "work.db", create=True)
    workdb.set_meta(conn, aer="A/E/R", id_widths={"foreman": 2, "worker": 3})
    assert json.loads(workdb.meta(conn)["id_widths"]) == {"foreman": 2, "worker": 3}
    assert workdb.add_launch(conn, scheduler="direct", argv=["run"], intensity=2, packaging="normal", began=1) == 1
    assert workdb.add_launch(conn, scheduler="slurm", argv=["run"], intensity=2, packaging="archive", began=2) == 2


def test_a_fence_not_live_changes_nothing(scratch):
    conn = workdb.open_db(scratch / "work.db", create=True)
    workdb.add_launch(conn, scheduler="direct", argv=[], intensity=2, packaging="normal", began=1)
    _insert(conn, "tasks", {**GOOD["tasks"], "point": None})
    workdb.transition(conn, 1, "leased", 0, holder="w_00_001", lease_until=10)
    with pytest.raises(workdb.Stale):
        workdb.transition(conn, 1, "running", 0)
    assert conn.execute("SELECT state, fence FROM tasks").fetchone() == ("leased", 1)


def _sharded(conn, *, shards: int, quorum: int) -> int:
    """A point of `shards` shard tasks and its merge (needing them all), as the graph writes them; the merge's number."""
    workdb.add_launch(conn, scheduler="direct", argv=[], intensity=2, packaging="normal", began=1)
    with workdb.transaction(conn):
        conn.execute("INSERT INTO points(point, identity, events, quorum, shards, state, launch) "
                     "VALUES ('p1', 'x', 10, ?, ?, 'open', 1)", (quorum, shards))
        for n in range(1, shards + 1):
            _insert(conn, "tasks", {**GOOD["tasks"], "task": n, "name": f"p1/shards/s{n}", "shard": f"s{n}"})
        merge = shards + 1
        _insert(conn, "tasks", {**GOOD["tasks"], "task": merge, "name": "p1/merge", "stage": "combine",
                                "state": "blocked"})
        for n in range(1, shards + 1):
            conn.execute("INSERT INTO deps(task, needs, rule) VALUES (?, ?, 'quorum')", (merge, n))
    return merge


def _done(conn, task: int) -> None:
    for to in ("leased", "running", "committing", "done"):
        fence = conn.execute("SELECT fence FROM tasks WHERE task = ?", (task,)).fetchone()[0]
        workdb.transition(conn, task, to, fence, holder="w_00_001", lease_until=10)


def test_a_merge_is_ready_at_its_points_quorum(scratch):
    """Round 61's review, R1: three shards, quorum two, two done and one spared; the merge is ready."""
    conn = workdb.open_db(scratch / "work.db", create=True)
    merge = _sharded(conn, shards=3, quorum=2)
    _done(conn, 1)
    with pytest.raises(HeimdallError, match="quorum"):
        workdb.transition(conn, merge, "ready", 0)
    _done(conn, 2)
    workdb.transition(conn, 3, "spared", 0)
    assert workdb.transition(conn, merge, "ready", 0) == "ready"


def test_a_running_spare_does_not_hold_the_merge_back(scratch):
    conn = workdb.open_db(scratch / "work.db", create=True)
    merge = _sharded(conn, shards=3, quorum=2)
    _done(conn, 1)
    _done(conn, 2)
    workdb.transition(conn, 3, "leased", 0, holder="w_00_002", lease_until=10)
    workdb.transition(conn, 3, "running", 1)
    assert workdb.transition(conn, merge, "ready", 0) == "ready"


def test_shards_complete_before_the_launch_count_toward_the_quorum(scratch):
    """A shard complete before the launch has no task (the graph skips it): it counts as done."""
    conn = workdb.open_db(scratch / "work.db", create=True)
    merge = _sharded(conn, shards=2, quorum=2)
    conn.execute("UPDATE points SET shards = 3, quorum = 3")          # a third shard, complete, never enqueued
    _done(conn, 1)
    with pytest.raises(HeimdallError, match="quorum"):
        workdb.transition(conn, merge, "ready", 0)
    _done(conn, 2)
    assert workdb.transition(conn, merge, "ready", 0) == "ready"


def test_any_other_task_waits_for_every_need(scratch):
    conn = workdb.open_db(scratch / "work.db", create=True)
    _sharded(conn, shards=2, quorum=1)
    _insert(conn, "tasks", {**GOOD["tasks"], "task": 9, "name": "post", "stage": "post", "point": None,
                            "state": "blocked"})
    conn.execute("INSERT INTO deps(task, needs) VALUES (9, 1), (9, 2)")
    _done(conn, 1)
    with pytest.raises(HeimdallError, match="1 of its needs not done"):
        workdb.transition(conn, 9, "ready", 0)


def test_a_need_that_only_has_to_end_takes_a_failure(scratch):
    """The rule `ended`: a sync runs whatever became of what is before it."""
    conn = workdb.open_db(scratch / "work.db", create=True)
    _sharded(conn, shards=2, quorum=1)
    _insert(conn, "tasks", {**GOOD["tasks"], "task": 9, "name": "sync", "stage": "sync", "kind": "internal",
                            "point": None, "state": "blocked"})
    conn.execute("INSERT INTO deps(task, needs, rule) VALUES (9, 1, 'ended')")
    with pytest.raises(HeimdallError, match="1 of its needs not done"):
        workdb.transition(conn, 9, "ready", 0)
    assert workdb.openable(conn, behind=1) == [(3, 0)]          # the merge, its quorum asked when it is readied
    workdb.transition(conn, 1, "failed", 0, cause="upstream")
    assert (9, 0) in workdb.openable(conn, behind=1)
    assert workdb.fail_behind(conn, 1) == []                    # a shard more may make the quorum, a sync mirrors on
    assert workdb.transition(conn, 9, "ready", 0) == "ready"


def test_what_a_failed_task_takes_with_it(scratch):
    """A prepare two points share: its shards, their merge once the quorum is out of reach, and what needs those."""
    from graphs import made, point, row, sharded, task
    shards, pc = sharded("pc", 3, 2)
    for shard in shards[:-1]:
        shard.needs = ["pc/prepare/gen"]
    conn = made(scratch, [task("pc/prepare/gen", stage="prepare", point="pc"), *shards,
                          task("pd", needs=["pc/prepare/gen"]), task("pe"),
                          task("post", stage="post", needs=["pc/merge", "pd", "pe"])],
                [pc, point("pd"), point("pe")])
    assert sorted(workdb.fail_behind(conn, 1)) == ["pc", "pd"]
    assert {n: row(conn, n)["state"] for n in ("pc/shards/s1", "pc/shards/s3", "pc/merge", "pd", "pe", "post")} == {
        "pc/shards/s1": "failed", "pc/shards/s3": "failed", "pc/merge": "failed", "pd": "failed", "pe": "ready",
        "post": "failed"}
    assert dict(conn.execute("SELECT point, state FROM points")) == {"pc": "failed", "pd": "failed", "pe": "open"}
