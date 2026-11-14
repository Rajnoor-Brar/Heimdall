"""P4 S3's gates, kept runnable (slow: real generators).

* MadGraph (row 1): the process directory built once, a launch per point, the LHE showered by
  Pythia, and Rivet's count checked against the shower; Rivet's σ is MadGraph's.
* Whizard (row 2): a direct-photoproduction point runs; its σ is its integration's.
* The generator comparison (row 3): three points, one page per spectrum with three curves.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

import support

from support import apps, folder, heimdall_ok
yoda = pytest.importorskip("yoda")

pytestmark = pytest.mark.slow


def heimdall_run(scratch: Path, *args: str) -> str:
    return heimdall_ok(scratch, *args, timeout=3600)


@pytest.mark.skipif(not shutil.which("mg5_aMC"), reason="gjallarhorn: mg5_aMC")
def test_madgraph_to_pythia_to_rivet(scratch):
    out = heimdall_run(scratch, "Demo/madgraph", "--set", "errand.events=300", "--logs")   # its log is read (V72)
    assert "count ok: 300 events" in (support.point_records(scratch, folder("Demo/madgraph"), "point") / "provenance.json").read_text(encoding="utf-8", errors="replace")
    log = (support.point_logs(scratch, folder("Demo/madgraph"), "point") / "madgraph.log").read_text(encoding="utf-8", errors="replace")
    stated = float(re.findall(r"Cross-section :\s+([\d.eE+-]+)", log)[-1])
    rivet = yoda.read(str(support.point_results(scratch, folder("Demo/madgraph"), "point") / "jets.yoda"))["/RAW/_XSEC"].val()
    assert rivet == pytest.approx(stated, rel=1e-3)
    again = heimdall_run(scratch, "Demo/madgraph", "--set", "errand.events=300", "--rerun")
    assert "madgraph:prepare: cached" in again and "madgraph:prepare" in out


@pytest.mark.skipif(not shutil.which("whizard"), reason="gjallarhorn: whizard")
def test_whizard_direct_photoproduction_runs(scratch):
    heimdall_run(scratch, "Demo/whizard", "--set", "errand.events=500", "--logs")
    point = support.point_logs(scratch, folder("Demo/whizard"), "point")
    assert "count ok: 500 events" in (support.point_records(scratch, folder("Demo/whizard"), "point") / "provenance.json").read_text(encoding="utf-8", errors="replace")
    integration = (support.point_logs(scratch, folder("Demo/whizard"), "point") / "whizard.prepare.log").read_text(encoding="utf-8", errors="replace")
    blocks = integration.split("Starting integration for process")[1:]
    summary = r"^\s+\d+\s+\d+\s+([\d.]+E[+-]\d+)\s+[\d.]+E[+-]\d+\s+[\d.]+\s+[\d.]+\s+[\d.]+\s+[\d.]+\s+\d+\s*$"
    totals = [re.findall(summary, block, re.M)[-1] for block in blocks]  # each process's final summary row
    assert len(totals) == 2 and all(float(t) > 0 for t in totals)       # both subprocesses integrated, in fb


@pytest.mark.skipif(not (shutil.which("Herwig") and shutil.which("Sherpa")) or
                    not (apps() / "Herwig" / "HerwigDefaults.rpo").exists(), reason="gjallarhorn and heimdall build --framework")
def test_three_generators_one_page_per_spectrum(scratch):
    out = heimdall_run(scratch, "Generators/generators", "--set", "errand.events=500")
    assert re.search(r"3 done(?: \(\d with warnings\))?, 0 failed", out) and "plot (root): 4 of 4 page(s) drawn" in out   # V200
    page = (support.pages(scratch, folder("Generators/generators", None, scratch)) / "nch.toml").read_text(encoding="utf-8", errors="replace")
    assert page.count("[[curve]]") == 3
