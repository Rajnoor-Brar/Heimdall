"""A sum of points terms through a real run and its plot stage (doc:sweeps): two terms, each leaving out a quantity the
other names, filled from fixed; a point named by every quantity named; a page per PDF, a curve per point on it.

The test makes a small work dir of its own under its scratch folder, with Rivet's MC_JETS (no plugin of the
fixture's), so no fixture config is added.
"""

from __future__ import annotations

import subprocess
import tomllib
from pathlib import Path

import pytest

import support
from support import HEIMDALL3 as HEIMDALL, REPO, apps, env

pytestmark = [pytest.mark.slow,
              pytest.mark.skipif(not (apps() / "App_Pythia.exe").exists(), reason="heimdall utils build --framework")]

SUMMED = """[errand]
assignment = "T"
name    = "summed"
configuration = "summed"
events  = 200
threads = 1
chain   = [["pythia", "rivet"]]

[tools.pythia]
card   = "ep.cmnd"
output = "events.hepmc"

[tools.rivet]
input    = "pythia"
analyses = ["MC_JETS"]
output   = "jets.yoda"

[quantities.pdf]
points = [
  { tag = "MSTW08lo",  value = "MSTW2008lo68cl",                 label = "MSTW 2008 LO" },
  { tag = "NNPDF23lo", value = "LHAPDF6:NNPDF23_lo_as_0130_qed", label = "NNPDF 2.3 LO" },
]

[quantities.pt0ref]
to     = { pythia = "MultipartonInteractions:pT0Ref" }
points = [{ tag = "p30", value = 3.0, label = "pT0 3.0" }, { tag = "p34", value = 3.4, label = "pT0 3.4" }]
fixed  = "p30"

[quantities.pthat]
to     = { pythia = "PhaseSpace:pTHatMin" }
points = [{ tag = "h4", value = 4.0, label = "pThat 4" }, { tag = "h5", value = 5.0, label = "pThat 5" }]
fixed  = "h4"

[cfgs.summed]
points      = [{ pdf = "MSTW08lo", pt0ref = "all" }, { pdf = "NNPDF23lo", pthat = "all" }]
plot_points = ["pdf"]

[plot.output]
formats = ["png"]
"""


def test_a_sum_of_terms_runs_fills_from_fixed_and_draws_a_page_per_pdf(scratch):
    work = scratch / "Summed"
    (work / "configs" / "T").mkdir(parents=True)
    (work / "heimdall.toml").write_text('[work]\nname = "Summed"\n', encoding="utf-8")
    (work / "configs" / "T" / "summed.toml").write_text(SUMMED, encoding="utf-8")
    (work / "configs" / "T" / "ep.cmnd").write_bytes((REPO / "tests" / "fixtures" / "work" / "configs" / "Demo" / "ep.cmnd").read_bytes())
    done = subprocess.run([str(HEIMDALL), "run", "T/summed", "--wait"], cwd=work, env={**env(scratch), "HEIMDALL_WORK": str(work)},
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    records = scratch / "records" / "T" / "summed" / "01_summed"
    assert sorted(p.name for p in (records / "points").iterdir() if p.is_dir()) == [
        "MSTW08lo_p30_h4", "MSTW08lo_p34_h4", "NNPDF23lo_p30_h4", "NNPDF23lo_p30_h5"]
    card = (records / "points" / "NNPDF23lo_p30_h5" / "cards" / "pythia.cmnd").read_text(encoding="utf-8").splitlines()
    assert "MultipartonInteractions:pT0Ref = 3.0" in card and "PhaseSpace:pTHatMin = 5.0" in card    # filled, then its own
    pages = support.pages(scratch, Path("T") / "summed" / "01_summed")
    one = next((pages / "MSTW08lo").rglob("*.toml"))
    other = pages / "NNPDF23lo" / one.relative_to(pages / "MSTW08lo")
    curves = lambda page: [c["label"] for c in tomllib.loads(page.read_text(encoding="utf-8"))["curve"]]
    assert len(curves(one)) == 2 and len(curves(other)) == 2
    assert any("pT0 3.4" in label for label in curves(one)) and any("pThat 5" in label for label in curves(other))
    pngs = scratch / "results" / "T" / "summed" / "01_summed" / "plots" / "totality"
    assert {p.parent.name for p in pngs.rglob("*.png")} >= {"MSTW08lo", "NNPDF23lo"}
