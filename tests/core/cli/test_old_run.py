"""A Heimdall 2 Run met by a command that reads Runs: refused by name, with the script that rewrites its work dir; and
what the rewrite kept of its account, read as text."""

from __future__ import annotations

import json

import pytest

from core.cli import log, rec, show, status
from core.cli import runs as runs_command
from core.primitives import paths
from core.primitives.errors import HeimdallError
from core.tools import planning, results
from core.tools.request import RunRequest

AER = "Demo/jets/03_single"


@pytest.fixture
def old(scratch, monkeypatch):
    monkeypatch.setenv(paths.RECORDS_VAR, str(scratch / "records"))
    paths.reset()
    record = scratch / "records" / AER
    (record / "config").mkdir(parents=True)
    (record / "config" / "snapshot.toml").write_text('[snapshot]\nconfig = "Demo/jets"\nconfiguration = "single"\n', encoding="utf-8")
    (record / "points" / "p1").mkdir(parents=True)
    (record / "points.json").write_text(json.dumps({"format": 3, "points": []}), encoding="utf-8")
    yield record
    paths.reset()


@pytest.mark.parametrize("command", [
    lambda: runs_command.main([AER]), lambda: runs_command.main([AER, "--stop"]), lambda: show.main([AER]),
    lambda: show.main([f"{AER}/p1"]), lambda: status.main([AER]), lambda: log.main([AER]), lambda: log.main([f"{AER}/p1"]),
    lambda: rec.main(["mark", AER]), lambda: rec.main(["diff", AER, AER]), lambda: results.load("Demo/jets", "single"),
], ids=["runs", "runs --stop", "show", "show point", "status", "log", "log point", "u-rec mark", "u-rec diff", "results"])
def test_a_reader_refuses_it_and_says_what_rewrites_it(old, command):
    with pytest.raises(HeimdallError) as refused:
        command()
    said = refused.value.render()
    assert "is a Heimdall 2 Run" in said and AER in said
    assert "records_v3.py" in said and "--dry-run" in said


def test_runs_lists_none_of_them_and_says_how_many(old, capsys):
    assert runs_command.main([]) == 0
    said = " ".join(capsys.readouterr().out.split())
    assert "1 Heimdall 2 Run" in said and "records_v3.py" in said


def test_nothing_is_launched_into_it(old):
    """A serial the errand file sets names the old Run's own folder."""
    request = RunRequest(config="Demo/jets")
    planned = planning.build_plans(request, "single")
    with pytest.raises(HeimdallError, match="is a Heimdall 2 Run"):
        planning.refusals(request, planned)


def test_a_run_of_this_heimdall_is_no_old_one(old):
    (old / "config").rename(old / "configs")
    assert show.main([AER]) == 0


def test_log_old_reads_what_the_rewrite_kept(old, capsys):
    (old / "config").rename(old / "configs")
    kept = old / "logs" / "000-imported"
    (kept / "work" / "p1").mkdir(parents=True)
    (kept / "run.jsonl").write_text('{"k": "run", "state": "started"}\n', encoding="utf-8")
    (kept / "work" / "p1" / "pythia.log").write_text("what pythia said\n", encoding="utf-8")
    (old / "points" / "p1" / "rivet.log").write_text("what rivet said\n", encoding="utf-8")
    assert log.main(["--old", AER]) == 0
    said = capsys.readouterr().out
    assert "run.jsonl" in said and '"state": "started"' in said and "work/p1/pythia.log" in said
    assert log.main(["--old", f"{AER}/p1/pythia"]) == 0
    assert capsys.readouterr().out == "what pythia said\n"
    assert log.main(["--old", f"{AER}/p1"]) == 0
    said = capsys.readouterr().out
    assert "what pythia said" in said and "what rivet said" in said


def test_log_old_of_a_run_never_rewritten_says_so(old):
    (old / "config").rename(old / "configs")
    with pytest.raises(HeimdallError, match="000-imported"):
        log.main(["--old", AER])
