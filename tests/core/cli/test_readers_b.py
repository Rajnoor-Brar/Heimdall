"""Reading a Run, part 2 (round 64 P10b): `u-rec` (mark, diff, reproduce, clean), the `results` API, `u-lib` (list,
verify, archive, reinstate) and a fetched Run (read in place, unified), as subprocesses, on Runs the staff recorded
(`Demo/jets single`, 2,000 and 1,000 events, two serials), against `main`'s same commands on `main`'s runs of the same
study. Where the facts are the same, the lines are; what moves from run to run is masked (as part 1's)."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import REPO, WORK
from support import LEGACY_HEIMDALL, LEGACY_REPO

pytestmark = pytest.mark.usefixtures("work_built")

FIRST = ("-D", "errand.events=2000")
SECOND = ("-D", "errand.events=1000", "-D", "cfgs.single.serial=4")
FAST = {"beat_min": 0.1, "beat_max": 0.5, "state_every": 0.5, "publish_every": 1.0, "lost_after": 5.0,
        "kill_grace": 2.0}
MASKS = [(re.compile(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d(:\d\d)?(\+00:00)?"), "<time>"),
         (re.compile(r"in \d+(\.\d+)? s"), "in <s> s"),
         (re.compile(r"\b\d+(\.\d+)? ?[kKMG]i?B\b"), "<size>")]
SITE = "t64b"                                          # a fetched snapshot's site, in the scratch work's sites/


def _env(root: Path) -> dict:
    return dict(os.environ, PY3=sys.executable, HEIMDALL_RECORDS=str(root / "records"),
                HEIMDALL_RESULTS=str(root / "results"), HEIMDALL_CACHE=str(root / "cache"),
                HEIMDALL_REPORTS=str(root / "reports"))


def ours(root: Path, *args: str, cwd: Path = WORK) -> subprocess.CompletedProcess:
    return subprocess.run([str(REPO / "framework" / "bin" / "heimdall"), *args], cwd=cwd, env=_env(root), capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=900)


def today(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(LEGACY_HEIMDALL), *args], cwd=WORK, env={**_env(root), "HEIMDALL": str(LEGACY_REPO)},
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)


def _ok(done: subprocess.CompletedProcess) -> subprocess.CompletedProcess:
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    return done


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """(our root, today's root): two Runs of `single` by each (serials 03 and 04), kept for the module's tests."""
    mine, theirs = tmp_path_factory.mktemp("ours"), tmp_path_factory.mktemp("today")
    for given in (FIRST, SECOND):
        _ok(ours(mine, "run", "Demo/jets", "single", *given, "--wait", "--runs", json.dumps(FAST)))
        _ok(today(theirs, "run", "Demo/jets", "single", *given, "--plain"))
    return mine, theirs


def said(done: subprocess.CompletedProcess, root: Path) -> list[str]:
    text = _ok(done).stdout.replace(str(root), "<root>")
    for pattern, mask in MASKS:
        text = pattern.sub(mask, text)
    return text.splitlines()


def test_mark_sets_and_shows_as_today(runs):
    mine, theirs = runs
    for words in (["blue", "beam=ep"], []):
        a = said(ours(mine, "u-rec", "mark", "Demo/jets/03_single", *words), mine)
        b = said(today(theirs, "u-rec", "mark", "Demo/jets/03_single", *words), theirs)
        assert a == b and a
    assert said(ours(mine, "u-rec", "mark", "Demo/jets/03_single"), mine) == ["Demo/jets/03_single: blue, beam=ep"]


def test_diff_of_two_runs_says_todays_lines(runs):
    mine, theirs = runs
    a = said(ours(mine, "u-rec", "diff", "Demo/jets/03_single", "04_single"), mine)
    b = said(today(theirs, "u-rec", "diff", "Demo/jets/03_single", "04_single"), theirs)
    assert a == b and "Demo/jets/03_single  →  Demo/jets/04_single" in a and any("events" in line for line in a)


def test_results_reads_a_run_as_today(runs):
    """`from runner import results` (L2 a) in our tree and in today's, on each side's Runs."""
    mine, theirs = runs
    lines = []
    for root, checkout, paths_module in ((mine, REPO, "core.primitives.paths"), (theirs, LEGACY_REPO, "runner.paths")):
        script = (f"from runner import results\nfrom {paths_module} import results_root\n"
                  "for p in results.load('Demo/jets', 'single'):\n"
                  "    print(p.name, p.complete, p.identity[:12], p.seed, p.yoda().relative_to(results_root()))\n")
        env = dict(_env(root), HEIMDALL=str(checkout), PYTHONPATH=str(checkout / "framework"))
        lines.append(_ok(subprocess.run([sys.executable, "-c", script], cwd=WORK, env=env, capture_output=True,
                                        text=True, encoding="utf-8")).stdout.splitlines())
    assert lines[0] == lines[1] and lines[0][0].startswith("point True ")


def test_clean_plan_says_todays_lines(runs):
    mine, theirs = runs
    a = said(ours(mine, "u-rec", "clean", "Demo/jets", "--plan", *SECOND), mine)
    b = said(today(theirs, "u-rec", "clean", "Demo/jets", "--plan", *SECOND), theirs)
    assert a == b, (a, b)


def test_library_list_and_verify_say_todays_lines(runs):
    mine, theirs = runs
    for action in ("list", "verify"):
        assert said(ours(mine, "u-lib", action, "Demo"), mine) == said(today(theirs, "u-lib", action, "Demo"), theirs)


def test_reproduce_runs_the_point_again_and_compares_the_products_today_compares(runs):
    """The same products compared, each with a verdict; the verdicts themselves vary from run to run on `main` too
    (the Demo's point deals its events to ten Rivets: a finding), so they are not compared."""
    mine, theirs = runs
    where = "Demo/jets/03_single/points/point/provenance.json"
    a = ours(mine, "u-rec", "reproduce", str(mine / "records" / where))
    b = today(theirs, "u-rec", "reproduce", str(theirs / "records" / where), "--plain")
    verdicts = ("identical", "the same values", "differs", "missing in the original")
    products = lambda done: {line.split(":")[0].strip(): line.split(": ", 1)[1] for line in done.stdout.splitlines()  # noqa: E731
                             if line.startswith("  ") and line.rstrip().endswith(verdicts)}
    assert products(a).keys() == products(b).keys() and products(a), (a.stdout, b.stdout)
    for done in (a, b):
        same = all(v in ("identical", "the same values") for v in products(done).values())
        assert done.returncode == (0 if same else 1), done.stdout[-2000:]

def test_a_fetched_run_is_read_in_place_and_unified(runs):
    mine, _ = runs
    snapshot = WORK / "sites" / SITE
    shutil.rmtree(snapshot, ignore_errors=True)
    try:
        for kind in ("records", "results"):
            shutil.copytree(mine / kind / "Demo/jets/03_single", snapshot / kind / "Demo/jets/03_single")   # links as files, as retrieve
        here = said(ours(mine, "show", "Demo/jets/03_single"), mine)
        there = said(ours(mine, "show", f"{SITE}:Demo/jets/03_single"), mine)
        assert [line.replace(str(snapshot), "<root>") for line in there] == here
        _ok(ours(mine, "unify", SITE, "Demo/jets/03_single", "--as", "Demo/jets/09_single"))
        shown = said(ours(mine, "show", "Demo/jets/09_single"), mine)
        assert shown[0].startswith("Demo/jets/09_single") and len(shown) == len(here)
    finally:
        shutil.rmtree(snapshot, ignore_errors=True)
        if not any((WORK / "sites").iterdir()):
            (WORK / "sites").rmdir()


def test_an_archive_reinstated_in_another_work_dir_reads_as_before(runs, tmp_path):
    """Last: the archive clears the Demo of our root. Its logstreams stay out, its account in, so `runs` and `show`
    read the reinstated Run as before."""
    mine, _ = runs
    before = said(ours(mine, "show", "Demo/jets/04_single"), mine)
    other = tmp_path / "other"
    other.mkdir()
    (other / "heimdall.toml").write_text('[work]\nname = "other"\n', encoding="utf-8")
    archives = WORK / "archives"
    kept = set(archives.glob("*")) if archives.is_dir() else set()
    try:
        _ok(ours(mine, "u-lib", "archive", "Demo", "--yes"))
        made = [p for p in archives.glob("Demo-*.tar.gz") if p not in kept]
        assert len(made) == 1 and not (mine / "records" / "Demo").exists()
        _ok(ours(mine, "u-lib", "reinstate", str(made[0]), "--into", str(other), "--yes"))
    finally:
        for path in set(archives.glob("*")) - kept if archives.is_dir() else ():
            shutil.rmtree(path) if path.is_dir() else path.unlink()
        if archives.is_dir() and not any(archives.iterdir()):
            archives.rmdir()
    env_root = other
    after = said(ours(env_root, "show", "Demo/jets/04_single", cwd=other), env_root)
    assert after == before
    listed = said(ours(env_root, "runs", cwd=other), env_root)
    assert any(line.startswith("Demo/jets/04_single") and " done " in line for line in listed), listed
