"""`heimdall run` (round 62 P6e; design 31 · 01 § The initiator, A13): steps 1–8 from the entry, the overseer a real
process with `f00` in it. A launch of the fixture work with `--wait` prints its plain lines (round 63 P9c) to `done`, exits 0,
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
    assert "attempt 1 launched" in lines[0]
    assert " · attempt 1 · done · points " in lines[-1] and "ETA" in lines[-1]      # runs -w --plain's (P9c)
    assert any(": phase running" in line for line in lines)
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


def test_stage_refuses_sync_until_round_66(capsys):
    assert main(["stage", "sync", "A/E/R", "--attempt", "1"]) == 1
    assert "sync stage is a Slurm site's, and moves into the new tree in round 66" in capsys.readouterr().err


@pytest.mark.usefixtures("trees")
def test_run_makes_the_plot_checks_before_planning(monkeypatch, capsys):
    from core.primitives.errors import HeimdallError
    from core.tools import planning
    from plots import plot_checks
    planned = []

    def refused(errand):
        raise HeimdallError("[plot] figurez: no such key")

    monkeypatch.setattr(plot_checks, "validate", refused)
    monkeypatch.setattr(planning, "load_master", lambda *a: planned.append(a))
    paths.forget_work()
    assert main(["run", "Demo/jets", "single", "--plan"]) == 2                  # a refusal before anything ran: today's code (V699)
    assert "[plot] figurez: no such key" in capsys.readouterr().err
    assert planned == []                                   # refused before a point was planned (V54)


@pytest.mark.usefixtures("trees")
def test_run_makes_the_checks_on_the_planned_points(monkeypatch, capsys):
    from core.primitives.errors import HeimdallError
    from plots import plot_checks
    seen = []

    def texts(errand, plans):
        seen.append(len(plans))
        raise HeimdallError("{pdff}: no such placeholder")

    monkeypatch.setattr(plot_checks, "check_texts", texts)
    paths.forget_work()
    assert main(["run", "Demo/jets", "single", "--plan"]) == 2
    assert "{pdff}: no such placeholder" in capsys.readouterr().err
    assert seen and seen[0] > 0
