"""Failure injection on a real App_Pythia ══FIFO══► rivet chain (P1 S2 rows 3–5, R2).

A FIFO chain must never hang and never leave a partial result looking complete:
* the producer killed mid-stream → rivet sees EOF, but the point fails and keeps `.partial`;
* the producer failing init while rivet blocks at open → no hang, pythia blamed;
* the consumer killed → pythia gets SIGPIPE, rivet blamed;
* a stop (`runs -s`, today's Ctrl-C) → the Run stopped, the point not complete.
Each Run launched by `heimdall run --wait` (the new tree's) and read from its records (core/watcher/record.py).
"""

from __future__ import annotations

import os
import signal
import subprocess
import time
from pathlib import Path

import pytest

import support
from support import beside, v3

from support import apps, heimdall

pytestmark = [pytest.mark.slow,
              pytest.mark.skipif(not (apps() / "App_Pythia.exe").exists(), reason="heimdall utils build --framework")]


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


RUN = Path("Demo") / "fail" / "01_one"


def point_dirs(where: Path) -> tuple[Path, Path]:
    """The point's one folder (G14 a), records/<run>/points/<point>, and its products."""
    return where / "records" / RUN / "points" / "point", support.point_results(where, RUN, "point")


def marker(out: Path) -> Path:
    return out / ".complete"


def start(config: str, where: Path) -> subprocess.Popen:
    return heimdall(where, config, wait=False)                    # `run --wait`: followed to its verdict


def last_try(where: Path) -> dict:
    from core.watcher import record
    return record.attempts(where / "records" / RUN, "point")[-1]


def pid_of(pattern: str) -> int | None:
    out = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True, encoding="utf-8").stdout.split()
    return int(out[0]) if out else None


def running(pattern: str, timeout: float = 120, settle: float = 3.0) -> int:
    """A tool's process once it runs, and `settle` seconds into it (events on their way through the FIFO)."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if (pid := pid_of(pattern)) is not None:
            time.sleep(settle)
            return pid
        time.sleep(0.2)
    raise AssertionError(f"no process matches {pattern} within {timeout} s")


def test_the_producer_killed_mid_stream_fails_the_point_and_keeps_partial(scratch):
    runner = start(write_config(scratch, events=5000), scratch)
    out, res = point_dirs(scratch)
    os.kill(running(f"App_Pythia.exe {out}"), signal.SIGKILL)
    killed = time.monotonic()
    text, _ = runner.communicate(timeout=180)
    assert runner.returncode == 1, text
    assert time.monotonic() - killed < 60
    tried = last_try(scratch)
    assert (tried["verdict"], tried["blamed"]) == ("failed", "pythia") and "SIGKILL" in tried["message"], tried
    assert not marker(out).exists() and not (res / "jets.yoda").exists()


def test_init_failure_with_the_reader_blocked_at_open_does_not_hang(scratch):
    bad = scratch / "bad.cmnd"
    bad.write_text("PDF:pSet = LHAPDF6:NoSuchPdfSet\n", encoding="utf-8")
    started = time.monotonic()
    runner = start(write_config(scratch, events=1000, extra_base=str(bad.resolve())), scratch)
    text, _ = runner.communicate(timeout=180)
    assert runner.returncode == 1, text
    tried = last_try(scratch)
    assert tried["blamed"] == "pythia" and "exit code 3" in tried["message"], tried
    assert time.monotonic() - started < 120                    # init + grace + SIGTERM, never "for ever"
    out, _ = point_dirs(scratch)
    assert not marker(out).exists()


def test_the_consumer_killed_is_blamed_not_the_producer(scratch):
    runner = start(write_config(scratch, events=5000), scratch)
    out, res = point_dirs(scratch)
    os.kill(running(f"rivet -o {res}"), signal.SIGKILL)
    text, _ = runner.communicate(timeout=180)
    assert runner.returncode == 1, text
    assert last_try(scratch)["blamed"] == "rivet"
    assert not marker(out).exists()


def test_a_stop_ends_the_run_stopped_and_the_point_not_complete(scratch):
    config = write_config(scratch, events=5000)
    runner = start(config, scratch)
    out, res = point_dirs(scratch)
    running(f"App_Pythia.exe {out}")
    asked = heimdall(scratch, "-s", "-s", RUN.as_posix(), command="runs")    # a kill: a stop (-s) lets a running point end
    assert asked.returncode == 0, asked.stdout + asked.stderr
    text, _ = runner.communicate(timeout=180)
    assert runner.returncode == 1, text
    ends = (scratch / "records" / RUN / "logs" / "attempts.jsonl").read_text(encoding="utf-8").splitlines()
    assert '"verdict": "stopped"' in ends[-1]
    assert not marker(out).exists() and not (res / "jets.yoda").exists()


def test_a_bad_line_only_one_combination_makes_fails_that_point_at_its_start(scratch, monkeypatch):
    """A point outside configuration's covering set has its cards read at its start: a rejected line fails it there,
    cause card, before any tool runs (the worker's `point.checked`); the other points are untouched by it."""
    from core.tools.request import RunRequest
    from core.tools import cards
    from core.execution import point as pointmod
    from core.tools import planning as session_plan
    for folder in ("tools", "errand"):                       # test_point_plan's grid, test_errand_file's errand files
        monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "core" / folder))
    from test_point_plan import GRID
    from test_errand_file import V3, written
    for var, name in (("HEIMDALL_RECORDS", "records"), ("HEIMDALL_CACHE", "cache"), ("HEIMDALL_RESULTS", "results")):
        monkeypatch.setenv(var, str(scratch / name))
    path = written(scratch, V3.replace('name    = "pair"', 'name    = "grid"') + GRID, "grid.toml")
    p = session_plan.build_plans(RunRequest(config=path), "grid")
    bad = next(q for q in p.every if not q.card_checked)
    step = bad.rendered["pythia"]
    rules = step.folder.spec.get("card", {})
    step.card_sources.append(cards.Source((cards.setting("PDF:pSett", "13", "the two values together", rules),)))
    failure = pointmod.checked(bad)
    assert failure is not None and failure.cause == "card"
    assert "PDF:pSett = 13" in failure.message and "the two values together" in failure.message
    assert all(pointmod.checked(q) is None for q in p.every if q is not bad)
