"""`work.db`'s schema (round 61 P3a): design 02's DDL exactly, each CHECK refusing its bad row, and a file of another
application or a newer schema refused."""

from __future__ import annotations

import json
import re
import apsw
import pytest

from conftest import REPO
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
]


@pytest.fixture
def db(scratch):
    conn = workdb.open_db(scratch / "work.db", create=True)
    conn.execute("PRAGMA foreign_keys=OFF")                   # each table on its own: only its CHECKs are under test
    return conn


def _insert(conn, table: str, row: dict) -> None:
    conn.execute(f"INSERT INTO {table}({', '.join(row)}) VALUES ({', '.join('?' * len(row))})", tuple(row.values()))


def test_the_schema_is_designs_ddl_exactly():
    if not DESIGN.is_file():
        pytest.skip("design 31 is no longer in .plans/")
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
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 1


def test_a_newer_schema_is_refused(scratch):
    workdb.open_db(scratch / "work.db", create=True).execute("PRAGMA user_version = 2")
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
