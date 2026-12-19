"""`heimdall run` (round 62 P6e; design 31 · 01 § The initiator, A13): steps 1–8 from the entry, the overseer a real
process with `f00` in it. A launch of the fixture work with `--wait` follows the overseer's state to `done`, exits 0,
and leaves `live/` with `work.db` alone, the overseer gone and no rundir."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from core.cli.__main__ import main
from core.execution import initiator, workdb
from core.primitives import paths
from helpers import trees  # noqa: F401  (a fixture)

FAST = {"beat_min": 0.05, "beat_max": 0.2, "lost_after": 1.0, "publish_every": 0.0, "state_every": 0.2,
        "kill_grace": 2.0}


@pytest.mark.usefixtures("trees", "work_built")
def test_a_launch_with_wait_runs_the_fixture_work_to_done(capsys):
    paths.forget_work()
    code = main(["run", "Demo/jets", "single", "-D", "errand.events=2000", "--wait", "--runs", json.dumps(FAST)])
    said = capsys.readouterr()
    assert code == 0, said.out + said.err
    lines = said.out.splitlines()
    assert "attempt 1 launched" in lines[0] and lines[-1].endswith("attempt 1 ended done")
    states = [line for line in lines if line.startswith("  running ·") or line.startswith("  ended ·")]
    assert states and "events-weighted" in states[-1] and "ETA" in states[-1]
    record = next(p for p in (paths.records_root()).rglob("live") if (p / "work.db").is_file()).parent
    assert sorted(p.name for p in (record / "live").iterdir()) == ["work.db"]
    conn = workdb.read_only(record / "live" / "work.db")
    run = workdb.meta(conn)["run"]
    assert conn.execute("SELECT verdict FROM launches").fetchall() == [("done",)]
    assert conn.execute("SELECT count(*) FROM tasks WHERE state != 'done'").fetchone()[0] == 0
    conn.close()
    kinds = [line["kind"] for line in initiator.attempts(record / "logs" / initiator.ATTEMPTS)]
    assert kinds == ["begin", "submitted", "end"]
    pid = initiator.attempts(record / "logs" / initiator.ATTEMPTS)[1]["overseer"]["pid"]
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)
    base = os.environ.get("XDG_RUNTIME_DIR") or os.environ.get("TMPDIR") or "/tmp"
    assert not (Path(base) / f"heimdall-{run}").exists()                 # its rundir gone with it


def test_run_refuses_the_stages_of_round_64(capsys):
    assert main(["run", "Demo/jets", "single", "--stages", "points,plot"]) == 1
    assert "plot move into the new tree in round 64" in capsys.readouterr().err
