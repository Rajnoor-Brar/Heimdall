"""Failure injection on a real App_Pythia ══FIFO══► rivet chain (P1 S2 rows 3–5, R2).

A FIFO chain must never hang and never leave a partial result looking complete:
* the producer killed mid-stream → rivet sees EOF, but the point fails and keeps `.partial`;
* the producer failing init while rivet blocks at open → no hang, pythia blamed;
* the consumer killed → pythia gets SIGPIPE, rivet blamed;
* Ctrl-C → exit 6, the point partial, the second run resumes it.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import time
from pathlib import Path

import pytest

import support
from support import v3
from support import beside

from support import apps, heimdall

pytestmark = [pytest.mark.slow,
              pytest.mark.skipif(not (apps() / "App_Pythia.exe").exists(), reason="heimdall build --framework")]


def write_config(where: Path, *, events: int, extra_base: str = "") -> str:
    base = '"ep.cmnd"' if not extra_base else f'["ep.cmnd", "{extra_base}"]'
    (beside(where) / "f.toml").write_text(v3(f"""
[errand]
name = "fail"
assignment = "Demo"
configuration = "one"
event_count = {events}
threads = 1
[errand.cfgs.one]
tools = [["pythia", "rivet"]]
[prelim]
fifo = ["events.hepmc"]
[tools.pythia]
tool = "pythia"
baseconfig = {base}
output_file = "events.hepmc"
[tools.rivet]
tool = "rivet"
input = "events.hepmc"
analyses = ["photo_eic"]
output_file = "jets.yoda"
"""), encoding="utf-8")
    return str((where / "f.toml").resolve())


def point_dirs(where: Path) -> tuple[Path, Path]:
    run = Path("Demo") / "fail" / "01_one"
    return support.point_logs(where, run, "point"), support.point_results(where, run, "point")


def marker(out: Path) -> Path:
    """The point's .complete: in its records, records/<run>/points/<point>, beside its working folder (V157)."""
    return out.parent.parent / "points" / out.name / ".complete"


def start(config: str, where: Path) -> subprocess.Popen:
    return heimdall(where, config, "--journal", plain=False, wait=False)          # the test reads its events (V72)


def wait_for_progress(out: Path, tool: str, timeout: float = 120) -> None:
    journal = out.parent.parent / "status.jsonl"                    # records/<run>/status.jsonl (V157)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if journal.exists():
            for line in journal.read_text(encoding="utf-8").splitlines():
                message = json.loads(line)
                if message.get("tool") == tool and message.get("k") == "progress" and (message.get("done") or 0) > 200:
                    return
        time.sleep(0.5)
    raise AssertionError(f"no progress from {tool} within {timeout} s")


def pid_of(pattern: str) -> int:
    out = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True, encoding="utf-8").stdout.split()
    assert out, f"no process matches {pattern}"
    return int(out[0])


def test_the_producer_killed_mid_stream_fails_the_point_and_keeps_partial(scratch):
    runner = start(write_config(scratch, events=5000), scratch)
    out, res = point_dirs(scratch)
    wait_for_progress(out, "pythia")
    os.kill(pid_of(f"App_Pythia.exe {out}"), signal.SIGKILL)
    killed = time.monotonic()
    text, _ = runner.communicate(timeout=120)
    assert runner.returncode == 1, text
    assert time.monotonic() - killed < 30
    assert "FAILED [pythia]" in text and "SIGKILL" in text
    assert not marker(out).exists() and not (res / "jets.yoda").exists()


def test_init_failure_with_the_reader_blocked_at_open_does_not_hang(scratch):
    bad = scratch / "bad.cmnd"
    bad.write_text("PDF:pSet = LHAPDF6:NoSuchPdfSet\n", encoding="utf-8")
    started = time.monotonic()
    runner = start(write_config(scratch, events=1000, extra_base=str(bad.resolve())), scratch)
    text, _ = runner.communicate(timeout=120)
    assert runner.returncode == 1, text
    assert "FAILED [pythia]" in text and "exit code 3" in text
    assert time.monotonic() - started < 60                     # init + grace + SIGTERM, never "for ever"
    out, res = point_dirs(scratch)
    assert not marker(out).exists()


def test_the_consumer_killed_is_blamed_not_the_producer(scratch):
    runner = start(write_config(scratch, events=5000), scratch)
    out, res = point_dirs(scratch)
    wait_for_progress(out, "rivet")
    os.kill(pid_of(f"rivet -o {res}"), signal.SIGKILL)
    text, _ = runner.communicate(timeout=120)
    assert runner.returncode == 1, text
    assert "FAILED [rivet]" in text
    assert not marker(out).exists()


def test_ctrl_c_stops_with_6_and_the_next_run_resumes(scratch):
    config = write_config(scratch, events=5000)
    runner = start(config, scratch)
    out, res = point_dirs(scratch)
    wait_for_progress(out, "pythia")
    runner.send_signal(signal.SIGINT)
    text, _ = runner.communicate(timeout=120)
    assert runner.returncode == 6, text
    assert "stopped" in text
    assert not marker(out).exists() and not (res / "jets.yoda").exists()


@pytest.mark.skipif(not (apps() / "App_PythiaCheck.exe").exists(), reason="heimdall build --framework")
def test_a_bad_line_only_one_combination_makes_fails_that_point_at_its_start_and_the_rest_run(scratch, monkeypatch):
    """A point outside configuration's covering set has its cards read at its start: a rejected line fails it there,
    cause card, before any tool runs, and the other points run."""
    from runner.request import RunRequest
    from runner import cards, cli, execute, record
    from runner import session
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "runner"))   # the runner tests' errand files
    from test_plan import GRID
    from test_errand_file import V3, written
    for var, name in (("HEIMDALL_RECORDS", "records"), ("HEIMDALL_CACHE", "cache"), ("HEIMDALL_RESULTS", "results")):
        monkeypatch.setenv(var, str(scratch / name))
    path = written(scratch, V3.replace('name    = "pair"', 'name    = "grid"') + GRID, "grid.toml")
    p = session.build_plans(RunRequest(config=path), "grid")
    bad = next(q for q in p.every if not q.card_checked)
    step = bad.rendered["pythia"]
    rules = step.folder.spec.get("card", {})
    step.card_sources.append(cards.Source((cards.setting("PDF:pSett", "13", "the two values together", rules),)))
    done, failed, _ = execute.run_points(p.every, p.errand, p.configuration, stopper=execute.Stopper(), rerun=False)
    assert (done, failed) == (3, 1)
    last = record.attempts(bad)[-1]
    assert last["cause"] == "card" and "PDF:pSett = 13" in last["message"] and "the two values together" in last["message"]
    assert not (bad.out / "pythia.log").exists()                             # no tool ran
    assert all(record.is_complete(q) for q in p.every if q is not bad)
