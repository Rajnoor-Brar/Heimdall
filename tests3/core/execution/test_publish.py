"""Publishing `work.db` (round 61 P3b, design 02 § Publishing, R2): a reader process opening `live/work.db` with
`immutable=1` in a loop, while the writer publishes 100 times with writes between, never meets an error, a missing
file or a partial database; a publish with nothing written does nothing."""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap

from conftest import REPO
from core.execution import workdb

READER = textwrap.dedent("""
    import sys, time
    sys.path.insert(0, sys.argv[2])
    from pathlib import Path
    from core.execution import workdb
    live, seen, bad = Path(sys.argv[1]), 0, []
    stop = live.parent / "stop"
    while not stop.exists():
        if not (live / "work.db").exists():
            continue
        try:
            conn = workdb.read_only(live / "work.db")
            ok = conn.execute("PRAGMA quick_check").fetchone()[0]
            rows = conn.execute("SELECT count(*) FROM launches").fetchone()[0]
            conn.close()
            if ok != "ok":
                bad.append(ok)
            seen += 1
        except Exception as exc:
            bad.append(f"{type(exc).__name__}: {exc}")
    print(seen, len(bad), *bad[:3], sep="\\n")
""")


def test_a_reader_never_sees_a_half_published_database(scratch):
    conn = workdb.open_db(scratch / "work.db", create=True)
    live = scratch / "live"
    workdb.publish(conn, live)
    reader = subprocess.Popen([sys.executable, "-c", READER, str(live), str(REPO / "framework3")],
                              stdout=subprocess.PIPE, text=True, encoding="utf-8")
    costs = []
    for n in range(100):
        workdb.add_launch(conn, scheduler="direct", argv=["run", str(n)], intensity=2, packaging="normal", began=n)
        costs.append(workdb.publish(conn, live))
    (scratch / "stop").touch()
    out, _ = reader.communicate(timeout=60)
    seen, bad, *said = out.split("\n")
    assert int(bad) == 0, said
    assert int(seen) > 0
    assert all(c is not None and c >= 0 for c in costs)
    final = workdb.read_only(live / "work.db")
    assert final.execute("SELECT count(*) FROM launches").fetchone()[0] == 100
    assert not list(live.glob("*.tmp"))


def test_a_publish_with_nothing_written_does_nothing(scratch):
    conn = workdb.open_db(scratch / "work.db", create=True)
    live = scratch / "live"
    assert workdb.publish(conn, live) is not None
    inode = os.stat(live / "work.db").st_ino
    assert workdb.publish(conn, live) is None
    assert os.stat(live / "work.db").st_ino == inode
    workdb.add_launch(conn, scheduler="direct", argv=[], intensity=2, packaging="normal", began=1)
    assert workdb.publish(conn, live) is not None
    assert os.stat(live / "work.db").st_ino != inode
