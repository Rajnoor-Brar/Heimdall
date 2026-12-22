"""What one point writes to records/ by default (slow: a real Pythia → Rivet point): within a factor of two of the
costs `--plan` states (`record.RECORD_BYTES`, `RECORD_FILES`; doc:provenance)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import support
from support import beside, heimdall, v3

pytestmark = pytest.mark.slow

PHYSICS = """\
[errand]
name          = "volume"
assignment    = "Demo"
configuration = "one"
event_count   = 2000
threads       = 2

[errand.cfgs.one]
tools = [["pythia", "rivet"]]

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
"""


def measured(folder: Path) -> tuple[int, int]:
    files = [p for p in folder.rglob("*") if p.is_file()]
    return sum(p.stat().st_size for p in files), len(files)


def test_a_point_writes_about_what_plan_states(scratch):
    from core.tools import record
    toml = beside(scratch) / "volume.toml"
    toml.write_text(v3(PHYSICS), encoding="utf-8")
    done = heimdall(scratch, toml)
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    run = Path("Demo") / "volume" / "01_one"
    manifest = support.records(scratch) / run / "points.json"
    points = json.loads(manifest.read_text(encoding="utf-8"))["points"]
    assert len(points) == 1
    folder = support.point_records(scratch, run, "point").resolve()        # G14 a: its one folder (a library entry too)
    logs = [measured(p) for p in (support.records(scratch) / run / "logs").glob("*/points/point")]
    kept = [measured(folder), measured(support.records(scratch) / run / "configs" / "point"), *logs,
            (manifest.stat().st_size, 1)]
    size, files = sum(k[0] for k in kept), sum(k[1] for k in kept)
    assert record.RECORD_BYTES / 2 <= size <= record.RECORD_BYTES * 2, size
    assert record.RECORD_FILES / 2 <= files <= record.RECORD_FILES * 2, files
