"""V36, the gate (slow: real runs): `parallelism = 4` (read as `[local] workers`) gives every point the result it
gets one at a time; a failing point leaves the others to finish."""

from __future__ import annotations

import stat
from pathlib import Path

import pytest

from support import v3
from support import beside

from support import heimdall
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
    return heimdall(where, config, *args, wait=wait)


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
    base = scratch / "records" / "Demo" / "chk" / "01_one"
    from core.watcher import record
    assert record.attempts(base, "b")[-1]["blamed"] == "check"
    assert sorted(p.name for p in base.glob("points/*/.complete") for p in [p.parent]) == ["a", "c", "d"]
