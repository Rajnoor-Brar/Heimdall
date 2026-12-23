"""Reading a Run, part 1 (round 64 P10a): `status`, `show`, `log`, `run --why` and `runs` of the new tree, as
subprocesses, on a Run the staff recorded (`Demo/jets single`, 2,000 events), against `main`'s same commands on
`main`'s run of the same study. Where the facts are the same, the lines are; what moves from run to run (a time, a
tool's seconds, a size, σ's last digits, the roots) is masked; what the new records hold more is said after."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import REPO, WORK
from support import LEGACY_HEIMDALL, LEGACY_REPO

pytestmark = pytest.mark.usefixtures("work_built")

EVENTS = ("-D", "errand.events=2000")
FAST = {"beat_min": 0.1, "beat_max": 0.5, "state_every": 0.5, "publish_every": 1.0, "lost_after": 5.0,
        "kill_grace": 2.0}
MASKS = [(re.compile(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d(:\d\d)?(\+00:00)?"), "<time>"),
         (re.compile(r"in \d+(\.\d+)? s"), "in <s> s"),
         (re.compile(r"σ = \S+ ± \S+"), "σ = <σ>"),
         (re.compile(r"\b\d+(\.\d+)? ?[kKMG]i?B\b"), "<size>")]


def _env(root: Path) -> dict:
    return dict(os.environ, PY3=sys.executable, HEIMDALL_RECORDS=str(root / "records"),
                HEIMDALL_RESULTS=str(root / "results"), HEIMDALL_CACHE=str(root / "cache"))


def ours(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(REPO / "framework" / "bin" / "heimdall"), *args], cwd=WORK, env=_env(root), capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=600)


def today(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(LEGACY_HEIMDALL), *args], cwd=WORK, env={**_env(root), "HEIMDALL": str(LEGACY_REPO)},
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)


def less_parallelism(lines: list[str]) -> list[str]:
    """Heimdall 2's lines without how many points ran at once: `parallelism` is retired, and a launch's workers are not
    the Run's, so ours name no number."""
    return [line.replace(" · parallelism 1", "").replace(" · 1 at once", "") for line in lines]


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """(our root, today's root): the same study run once by each, kept for the module's tests."""
    mine, theirs = tmp_path_factory.mktemp("ours"), tmp_path_factory.mktemp("today")
    done = ours(mine, "run", "Demo/jets", "single", *EVENTS, "--wait", "--runs", json.dumps(FAST))
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    done = today(theirs, "run", "Demo/jets", "single", *EVENTS, "--plain")
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    return mine, theirs


def aer(root: Path) -> str:
    """The Run's <A>/<E>/<R> under a root: its serial is the work dir's next, which each side numbers alike."""
    found = [p.relative_to(root / "records").as_posix() for p in (root / "records" / "Demo" / "jets").glob("*_single")]
    assert len(found) == 1, found
    return found[0]


def said(done: subprocess.CompletedProcess, root: Path) -> list[str]:
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    text = done.stdout.replace(str(root), "<root>").replace(aer(root), "<AER>")
    for pattern, mask in MASKS:
        text = pattern.sub(mask, text)
    return text.splitlines()


def test_show_a_run_says_todays_lines_then_its_tries(runs):
    mine, theirs = runs
    a, b = said(ours(mine, "show", aer(mine)), mine), less_parallelism(said(today(theirs, "show", aer(theirs)), theirs))
    assert a[:len(b)] == b
    assert a[len(b):] == ["  tries (requeues): point 1 (0)"]


def test_show_a_point_says_todays_lines_up_to_its_logs(runs):
    mine, theirs = runs
    a, b = said(ours(mine, "show", f"{aer(mine)}/point"), mine), said(today(theirs, "show", f"{aer(theirs)}/point"), theirs)
    head = lambda lines: lines[:lines.index("")] if "" in lines else lines          # noqa: E731  (the log tails differ)
    assert head(a) == head(b) and any(line.startswith("  σ = ") for line in head(a))



def test_show_a_tool_says_todays_lines_up_to_its_log(runs):
    """Today's `test_show::test_show_a_tool_gives_its_provenance_and_the_end_of_its_log` (P10d5): a tool's
    provenance as today's. Its argv runs in `points/<p>/` (G14 a), today's in `logs/<p>/`; a tool that succeeded keeps
    no tail at the default intensity (design 31 · 03 § Capture: the tail on a failure, every line from verbose), where
    today's kept a digest (V201)."""
    mine, theirs = runs
    a = said(ours(mine, "show", f"{aer(mine)}/point/pythia"), mine)
    b = said(today(theirs, "show", f"{aer(theirs)}/point/pythia"), theirs)
    provenance = lambda lines: lines[:next(i for i, line in enumerate(lines) if line.startswith("  argv: "))]  # noqa: E731
    assert provenance(a) == provenance(b) and "  tool = pythia" in a, (a, b)
    assert a[-1] == "  no log kept" and a[-2].startswith("  argv: {apps}/App_Pythia.exe <root>/records/<AER>/points/point/events.s1.hepmc+")


def test_show_each_says_todays_status_lines(runs):
    mine, theirs = runs
    a, b = (said(ours(mine, "show", "Demo/jets", "single", "--each", *EVENTS), mine),
            less_parallelism(said(today(theirs, "status", "Demo/jets", "single", *EVENTS), theirs)))
    assert a == b and any(" complete " in line for line in a)


def test_log_of_a_point_says_its_attempts_as_today(runs):
    mine, theirs = runs
    a, b = said(ours(mine, "log", f"{aer(mine)}/point"), mine), said(today(theirs, "log", f"{aer(theirs)}/point"), theirs)
    assert a[:2] == b[:2] and a[0] == "point: 1 attempt(s) recorded"


def test_log_of_a_run_is_each_launchs_account(runs):
    mine, _ = runs
    a = said(ours(mine, "log", aer(mine)), mine)
    assert a[0] == "── launch 1 ──" and any(" begin " in line for line in a) and any(" end " in line and "verdict=done" in line for line in a)


def test_run_why_says_todays_lines(runs):
    mine, theirs = runs
    a = said(ours(mine, "run", "Demo/jets", "single", *EVENTS, "--why"), mine)
    b = said(today(theirs, "run", "Demo/jets", "single", *EVENTS, "--why"), theirs)
    assert a == b and a[0].endswith(": 0 of 1 to run")


def test_runs_lists_the_latest_and_the_weeks(runs):
    mine, _ = runs
    for flag in ("--5", "--week"):
        lines = said(ours(mine, "runs", flag), mine)
        assert any(line.startswith("<AER>") and " done " in line for line in lines), lines


SHARDED = (*EVENTS, "-D", "cfgs.single.shards=2")


@pytest.fixture(scope="module")
def sharded(tmp_path_factory):
    """(our root, today's root): `single` as a point of two shards, run once by each."""
    mine, theirs = tmp_path_factory.mktemp("ours_sharded"), tmp_path_factory.mktemp("today_sharded")
    done = ours(mine, "run", "Demo/jets", "single", *SHARDED, "--wait", "--runs", json.dumps(FAST))
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    done = today(theirs, "run", "Demo/jets", "single", *SHARDED, "--plain")
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    return mine, theirs


def test_a_sharded_point_has_todays_attempts_its_shards_tries_after(sharded):
    """A sharded point's attempts are its merge's, as today's; its shards' tries are what the new records hold more
    (`show` said `3 attempt(s)` for a clean point of two shards)."""
    mine, theirs = sharded
    a, b = said(ours(mine, "show", aer(mine)), mine), less_parallelism(said(today(theirs, "show", aer(theirs)), theirs))
    assert a[:len(b)] == b and a[len(b):] == ["  tries (requeues): point 3 (0)"]
    head = lambda lines: lines[:lines.index("")] if "" in lines else lines          # noqa: E731  (the log tails differ)
    a = said(ours(mine, "show", f"{aer(mine)}/point"), mine)
    b = said(today(theirs, "show", f"{aer(theirs)}/point"), theirs)
    assert head(a) == head(b)
    a, b = said(ours(mine, "log", f"{aer(mine)}/point"), mine), said(today(theirs, "log", f"{aer(theirs)}/point"), theirs)
    assert a[:2] == b[:2] and a[0] == "point: 1 attempt(s) recorded"
