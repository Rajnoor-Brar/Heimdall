"""V36, the gate (slow: real runs): `parallelism = 4` gives every point the result it gets one at a
time; a failing point leaves the others to finish; Ctrl-C stops the running points (exit 6, no
.complete) and starts no more."""

from __future__ import annotations

import json
import signal
import stat
import time
from pathlib import Path

import pytest

from support import v3
from support import beside

from support import heimdall
from support import account
yoda = pytest.importorskip("yoda")

pytestmark = pytest.mark.slow

PHYSICS = """\
[errand]
name          = "par"
assignment    = "Demo"
configuration = "one"
event_count   = 2000
threads       = 2

[errand.cfgs.one]
sweeps = ["pdf", "replica"]
tools  = [["pythia", "rivet"]]

[prelim]
fifo = ["events.hepmc"]

[tools.pythia]
tool        = "pythia"
baseconfig  = "ep.cmnd"
output_file = "events.hepmc"

[tools.rivet]
tool        = "rivet"
input       = "events.hepmc"
analyses    = ["photo_eic"]
output_file = "jets.yoda"

[quantities.pdf]
values = ["LHAPDF6:MSTW2008lo68cl", "LHAPDF6:NNPDF23_nlo_as_0119_qed"]
tags   = ["MSTW08lo", "NNPDF23nlo"]

[quantities.replica]
target = "pythia/seed"
values = [1, 2]
tags   = ["s1", "s2"]
"""

CHECK = """#!/usr/bin/env python3
import sys, time, tomllib
config = tomllib.load(open(sys.argv[1], "rb"))
time.sleep(config.get("sleep", 0))
sys.exit(config.get("quantities", {}).get("fail", 0))       # consumed quantities go under [quantities]
"""


def run(config: Path, where: Path, *args: str, wait: bool = True):
    return heimdall(where, config, "--journal", *args, wait=wait)                # the tests read its events (V72)


def checker(scratch: Path, sweep: str, extra: str = "") -> Path:
    script = scratch / "check.py"
    script.write_text(CHECK, encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    config = beside(scratch) / "check.toml"
    config.write_text(v3(f"""\
[errand]
name          = "chk"
assignment    = "Demo"
configuration = "one"
event_count   = 1
parallelism   = 3
library       = false                # a, c and d differ in name only: each runs

[errand.cfgs.one]
sweeps = ["{sweep}"]
tools  = ["check"]

[tools.check]
tool       = "exec"
executable = "{script}"
consumes   = ["fail"]
{extra}
[quantities.fail]
values = [0, 1, 0, 0]
tags   = ["a", "b", "c", "d"]
"""), encoding="utf-8")
    return config


def test_four_at_once_give_every_point_its_one_at_a_time_result(scratch):
    config = beside(scratch) / "par.toml"
    config.write_text(v3(PHYSICS), encoding="utf-8")
    one = run(config, scratch / "one")
    four = run(config, scratch / "four", "-D", "errand.parallelism=4")
    assert one.returncode == 0 and four.returncode == 0, four.stdout[-2000:]
    assert "4 at once" in four.stdout and four.stdout.count(" ── ok after ") == 4
    for point in ("MSTW08lo_s1", "MSTW08lo_s2", "NNPDF23nlo_s1", "NNPDF23nlo_s2"):
        a, b = (yoda.read(str(where / "results" / "Demo" / "par" / "01_one" / "points" / point / "jets.yoda"))
                for where in (scratch / "one", scratch / "four"))
        assert a["/_XSEC"].val() == b["/_XSEC"].val(), point
        for path, histo in a.items():
            if path.startswith("/RAW/") and hasattr(histo, "sumW"):
                assert b[path].sumW() == pytest.approx(histo.sumW(), rel=1e-12), (point, path)


def test_a_failing_point_leaves_the_others_to_finish(scratch):
    done = run(checker(scratch, "fail"), scratch)
    assert done.returncode == 1, done.stdout[-2000:]
    assert "3 done, 1 failed" in done.stdout and "FAILED [check]" in done.stdout
    base = scratch / "records" / "Demo" / "chk" / "01_one"
    assert sorted(p.name for p in base.glob("points/*/.complete") for p in [p.parent]) == ["a", "c", "d"]


def test_ctrl_c_stops_the_running_points_and_starts_no_more(scratch):
    runner = run(checker(scratch, "fail", extra="[tools.check.config]\nsleep = 60\n"), scratch, wait=False)
    journal = scratch / "records" / "Demo" / "chk" / "01_one" / "status.jsonl"
    deadline = time.monotonic() + 60
    started: list[str] = []
    while time.monotonic() < deadline and len(started) < 3:
        if journal.exists():
            started = [m["point"] for m in map(json.loads, journal.read_text(encoding="utf-8").splitlines())
                       if m.get("k") == "point" and m.get("state") == "started"]
        time.sleep(0.2)
    assert len(started) == 3, started                         # parallelism 3 of 4 points
    time.sleep(1.0)
    runner.send_signal(signal.SIGINT)
    stopped = time.monotonic()
    text, _ = runner.communicate(timeout=60)
    assert runner.returncode == 6, text
    assert time.monotonic() - stopped < 20
    assert text.count(" ── stopped after ") == 3
    base = scratch / "records" / "Demo" / "chk" / "01_one"
    assert not list(base.glob("points/*/.complete"))
    assert "d" not in started                                 # the fourth never started


def test_heimdall_watch_follows_a_run_over_its_socket_and_nothing_runtime_is_on_disk(scratch):
    """V72: no --journal, no status.jsonl; `heimdall runs -w pid:N` attaches to the running process's socket,
    shows the run so far and what follows, and ends with the run. Each tool's digest is on disk (V201), the
    whole output is not."""
    config = checker(scratch, "fail", extra="[tools.check.config]\nsleep = 4\n")
    runner = heimdall(scratch, config, wait=False)                     # no --journal
    deadline = time.monotonic() + 30
    watcher = None
    while time.monotonic() < deadline:
        time.sleep(0.5)
        watcher = heimdall(scratch, "-w", f"pid:{runner.pid}", command="runs", wait=False)
        try:
            watcher.wait(timeout=1.0)                                # no job yet: it says so and exits
        except Exception:
            break                                                    # still running: it is attached
    text, _ = watcher.communicate(timeout=120)
    runner.communicate(timeout=120)
    assert watcher.returncode == 0, text
    assert "FAILED [check]" in text and "3 done, 1 failed" in text
    base = scratch / "records" / "Demo" / "chk" / "01_one"
    assert not (base / "status.jsonl").exists()
    failed, passed = ((base / "logs" / p / "check.log").read_text(encoding="utf-8") for p in ("b", "a"))
    assert " · exit 0 · " not in failed.splitlines()[0] and " · exit 0 · " in passed.splitlines()[0]   # a digest each (V201)
    assert not list((base / "logs").rglob("*.full.log"))                    # the whole output only with --logs
    told = account(base)                                                              # V202, its job's
    assert told[0]["k"] == "run" and told[0]["state"] == "started" and told[-1]["state"] == "finished"
    assert not [e for e in told if e["k"] == "line"]
    assert {e["point"] for e in told if e["k"] == "point" and e.get("state") == "failed"} == {"b"}
