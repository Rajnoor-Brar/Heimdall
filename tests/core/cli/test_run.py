"""Round 66 P1a: launch options survive the staff's process boundary."""
import json

import pytest

from core.cli import parse, stage
from core.execution import initiator, workdb
from core.primitives import paths
from core.tools.request import RunRequest
from helpers import trees  # noqa: F401


@pytest.mark.usefixtures("trees", "work_built")
def test_late_flags_and_keep_are_written_to_the_launch_database():
    given = parse.parse(["run", "Demo/jets", "single", "--keep", "work,cache", "--restat", "--redraw"])
    request = RunRequest.of(given)
    made = initiator.initiate(request, "single", argv=given.argv)
    conn = workdb.read_only(made.record / "live" / "work.db")
    try:
        options = json.loads(workdb.meta(conn)["run_options"])
    finally:
        conn.close()
    assert options == {"keep": ["cache", "work"], "restat": True, "redraw": True, "rerun_since": 0}    # no --rerun


@pytest.mark.usefixtures("trees", "work_built")
def test_the_stats_stage_reads_the_options_from_the_database(monkeypatch):
    from core.cli import late
    request = RunRequest(config="Demo/jets", configuration="single", restat=True, redraw=True)
    made = initiator.initiate(request, "single", argv=["run", "Demo/jets", "single", "--restat", "--redraw"])
    seen = []
    monkeypatch.setattr(late, "on_document", lambda *args, **kwargs: seen.append(kwargs) or 0)
    assert stage.main(["stats", made.aer, "--attempt", str(made.attempt)]) == 0
    assert seen and seen[0]["force"] is True and seen[0]["redraw"] is True


def test_keep_is_again_a_run_preference():
    assert "run" in parse.KEEPS
    assert parse.KEEPS["run"] == tuple(paths.KEEP_WORDS)
    given = parse.parse(["run", "Demo/jets", "single", "--keep", "work", "--keep", "cache"])
    assert RunRequest.of(given).keep == ("work", "cache")
