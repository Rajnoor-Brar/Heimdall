"""The long actions as jobs, on the command line (core.cli.jobs), and `-c`, which opens a command's own page."""

from __future__ import annotations

import json
import os
import sys

import pytest

from core.cli import app as cliapp
from core.cli import commands, parse, view
from core.cli import jobs as cli_jobs
from core.offices import jobs
from core.primitives import processes
from core.primitives.errors import HeimdallError


@pytest.fixture
def terminal(monkeypatch):
    monkeypatch.setattr(view, "on_terminal", lambda: True)
    view.ask(None)
    yield
    view.ask(None)


@pytest.fixture
def job(tmp_path, monkeypatch):
    """A job at work: this process, so that it is alive."""
    folder = tmp_path / "jobs" / "draw-3"
    folder.mkdir(parents=True)
    (folder / "job.json").write_text(json.dumps({"argv": ["draw", "Demo/jets"], "begun": 0.0, "host": os.uname().nodename,
                                                 "pid": os.getpid(), "started": processes.started(os.getpid())}), encoding="utf-8")
    monkeypatch.setattr(jobs, "root", lambda work=None: tmp_path / "jobs")
    monkeypatch.setattr(jobs.socket, "gethostname", lambda: os.uname().nodename)
    return jobs.read(folder)


def test_a_long_action_is_a_job_only_where_it_is_watched(terminal, monkeypatch):
    assert cli_jobs.wanted(["draw", "Demo/jets"]) and not cli_jobs.wanted(["draw", "--plan", "Demo/jets"])
    with view.asking("plain"):
        assert not cli_jobs.wanted(["draw", "Demo/jets"])
    with view.asking("dashboard"):
        assert cli_jobs.wanted(["draw", "Demo/jets"])
    monkeypatch.setattr(jobs, "MINE", "/a/job")                    # a job starts none of its own
    assert not cli_jobs.wanted(["draw", "Demo/jets"])
    monkeypatch.setattr(jobs, "MINE", None)
    monkeypatch.setattr(view, "on_terminal", lambda: False)
    assert not cli_jobs.wanted(["draw", "Demo/jets"])


def test_the_command_line_goes_to_the_job_as_it_was_typed(terminal, monkeypatch):
    began = []
    monkeypatch.setattr(cli_jobs, "launch", lambda argv: began.append(argv) or 0)
    assert commands._main(["-d", "draw", "-p", "-s", "Demo/jets"]) == 0
    assert began == [["draw", "-p", "-s", "Demo/jets"]]


def test_a_short_one_is_printed_as_the_command_would_and_gives_its_code(terminal, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(jobs, "root", lambda work=None: tmp_path / "jobs")
    start = jobs.start
    child = f"import sys; sys.path.insert(0, {str(commands.paths.heimdall_root() / 'framework')!r}); " \
            "from core.offices import jobs; jobs.begin(); print('config error'); jobs.finish(2)"
    monkeypatch.setattr(jobs, "start", lambda argv: start(argv, command=[sys.executable, "-c", child]))
    assert cli_jobs.launch(["draw", "Demo/none"]) == 2
    assert capsys.readouterr().out == "config error\n"


def test_ctrl_c_before_the_view_opens_leaves_the_job_and_says_so(job, terminal, monkeypatch, capsys):
    def interrupted(job, seconds):
        raise KeyboardInterrupt
    monkeypatch.setattr(jobs, "start", lambda argv: job)
    monkeypatch.setattr(cli_jobs, "ended_within", interrupted)
    assert cli_jobs.launch(["draw", "Demo/jets"]) == 0
    said = capsys.readouterr().out
    assert "draw-3: running, " in said and "heimdall stop draw-3" in said


def test_what_is_left_in_the_terminal_says_how_far_it_is_and_the_way_back(job):
    (job.folder / "steps.jsonl").write_text(json.dumps({"t": 1.0, "of": "Demo/jets/01_pdf", "stage": "drawing", "name": "draw", "state": "counted",
                                                        "done": 4, "total": 9, "unit": "page"}) + "\n", encoding="utf-8")
    said = cli_jobs.printout(job)
    assert said[0].startswith("draw-3: running, ") and "drawing · draw · Demo/jets/01_pdf  at work  4/9 pages" in said[1]
    assert said[2:] == ["  back to it: heimdall watch draw-3", "  stop it:    heimdall stop draw-3"]


def test_an_ended_one_says_its_last_lines(job):
    job.output.write_text("\n".join(f"line {n}" for n in range(30)), encoding="utf-8")
    (job.folder / "end.json").write_text(json.dumps({"code": 1, "verdict": "failed", "at": 60.0}), encoding="utf-8")
    said = cli_jobs.printout(job)
    assert said[0] == "draw-3: failed, 1 min 0 s · heimdall draw Demo/jets"
    assert said[-2:] == ["  line 29", "  all it said: heimdall log draw-3"] and len(said) == 2 + cli_jobs.LAST


@pytest.mark.parametrize("verb", ["pause", "resume", "cancel"])
def test_a_job_is_only_stopped(job, verb):
    with pytest.raises(HeimdallError, match="is a job, not a Run"):
        cli_jobs.ask(job, verb)


def test_runs_and_log_know_a_job_by_its_name(job, capsys):
    from core.cli import log, runs
    job.output.write_text("drawn\n", encoding="utf-8")
    assert runs.main(["draw-3"]) == 0 and "draw-3: running" in capsys.readouterr().out
    assert log.main(["draw-3"]) == 0 and capsys.readouterr().out == "drawn\n"


@pytest.mark.parametrize("line, form", [
    ("show Demo/jets", ["show", "Demo/jets"]), ("library verify Demo", ["verify", "Demo"]), ("library", ["list"]),
    ("plan Demo/jets", ["run", "Demo/jets", "--plan"]), ("run Demo/jets", None), ("runs --5", ["runs"]), ("runs Demo/jets/01_pdf", None),
    ("where", ["where"]), ("quit", None)])
def test_which_form_the_console_opens_for_a_command(line, form):
    assert cliapp.form_of(parse.parse(line.split())) == form
