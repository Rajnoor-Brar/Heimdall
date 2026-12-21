"""P4 S2's gates, kept runnable: Delphes, Sherpa and Herwig through the runner (slow).

* Delphes (row 1): pythia → a file → delphes → a custom analysis; the Delphes tree holds the
  sidecar's written events.
* Sherpa (rows 3, 6): 18x275 LO, MPI off, σ consistent with v1's 9,636 ± 782 pb (L24); a rerun
  hits the integration cache.
* Herwig (rows 5–7): the count check passes, Rivet's σ (the last event's) is Herwig's own, the run
  file is read once and shared with a custom tool that asks for it.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

import support
from support import apps, folder, heimdall_ok
yoda = pytest.importorskip("yoda")
uproot = pytest.importorskip("uproot")

pytestmark = pytest.mark.slow


def heimdall_run(scratch: Path, *args: str) -> str:
    return heimdall_ok(scratch, *args, timeout=3600)


def xsec(path: Path) -> tuple[float, float]:
    ao = yoda.read(str(path))["/RAW/_XSEC"]
    return ao.val(), ao.errAvg()


@pytest.mark.skipif(not shutil.which("DelphesHepMC3"), reason="gjallarhorn: DelphesHepMC3")
def test_delphes_file_chain_counts_every_event(scratch):
    heimdall_run(scratch, "Demo/jets", "delphes", "-D", "errand.events=1000", "-D", "errand.threads=2", "--keep", "work")
    run = folder("Demo/jets", "delphes")
    work, products = support.point_logs(scratch, run, "point"), support.point_results(scratch, run, "point")
    written = json.loads((work / "showered.hepmc.json").read_text(encoding="utf-8", errors="replace"))["written"]
    assert uproot.open(products / "delphes.root")["Delphes"].num_entries == written
    assert json.loads((products / "jets_reco.json").read_text(encoding="utf-8", errors="replace"))["events"] == written


@pytest.mark.skipif(not shutil.which("DelphesHepMC3") or not shutil.which("hadd"), reason="gjallarhorn: DelphesHepMC3, hadd")
def test_delphes_copies_merged_by_hadd_count_every_event(scratch):
    """Design 22 P6: two Delphes copies on Pythia's dealt events, hadd'ed; the merged tree's entries are the producer's."""
    out = heimdall_run(scratch, "Demo/jets", "delphes", "-D", "errand.events=600", "-D", "errand.threads=2",
                       "-D", "tools.delphes.copies=2", "--keep", "work")
    run = folder("Demo/jets", "delphes")
    work, products = support.point_logs(scratch, run, "point"), support.point_results(scratch, run, "point")
    written = json.loads((work / "showered.s1.hepmc.json").read_text(encoding="utf-8", errors="replace"))["written"]
    shares = [uproot.open(p)["Delphes"].num_entries for p in sorted((work / "shards").glob("delphes.s*.root"))]
    assert len(shares) == 2 and all(shares) and sum(shares) == written, out
    assert uproot.open(products / "delphes.root")["Delphes"].num_entries == written      # and the merge's count check passed


@pytest.mark.skipif(not shutil.which("DelphesHepMC3") or not shutil.which("hadd"), reason="gjallarhorn: DelphesHepMC3, hadd")
def test_delphes_shards_merged_by_hadd_entries_summed(scratch):
    """Design 22 P6: a point split in two shards, each through Delphes, the trees hadd'ed and counted (merge.json)."""
    heimdall_run(scratch, "Demo/jets", "delphes", "-D", "errand.events=600", "-D", "errand.threads=2",
                 "-D", "errand.shards=2")
    run = folder("Demo/jets", "delphes")
    products = support.point_results(scratch, run, "point")
    shards = [uproot.open(products / "shards" / tag / "delphes.root")["Delphes"].num_entries for tag in ("shard1", "shard2")]
    merged = json.loads((support.point_records(scratch, run, "point") / "merge.json").read_text(encoding="utf-8"))
    assert all(shards) and merged["count"] == sum(shards) == uproot.open(products / "delphes.root")["Delphes"].num_entries
    assert [m["handler"] if "handler" in m else m["argv"][0].rsplit("/", 1)[-1] for m in merged["merges"]] == ["hadd"]


@pytest.mark.skipif(not shutil.which("Sherpa"), reason="gjallarhorn: Sherpa")
def test_sherpa_sigma_matches_v1_and_the_integration_is_cached(scratch):
    heimdall_run(scratch, "Demo/sherpa", "--logs")                       # every tool's log: the prepare's too
    assert support.prepared(scratch, folder("Demo/sherpa"), "point", "sherpa", 1)
    value, error = xsec(support.point_results(scratch, folder("Demo/sherpa"), "point") / "jets.yoda")
    assert abs(value - 9636) < 3 * (error ** 2 + 782 ** 2) ** 0.5        # L24: v1's measurement
    heimdall_run(scratch, "Demo/sherpa", "--rerun", "--logs")
    assert not support.prepared(scratch, folder("Demo/sherpa"), "point", "sherpa", 2)            # cached


@pytest.mark.skipif(not shutil.which("Herwig") or not (apps() / "Herwig" / "HerwigDefaults.rpo").exists(),
                    reason="gjallarhorn and heimdall utils build --framework: Herwig and its repository")
def test_herwig_sigma_is_its_own_and_the_run_file_is_shared(scratch):
    heimdall_run(scratch, "Demo/herwig", "-D", "errand.events=500", "--keep", "work")     # Herwig's .out is read (V149)
    point = support.point_logs(scratch, folder("Demo/herwig"), "point")
    report = next(point.glob("point-S*.out")).read_text(encoding="utf-8", errors="replace")
    stated = re.search(r"Total \(from generated events\):\s+(\d+)\s+\d+\s+([\d.]+)\((\d+)\)e([+-]\d+)", report)
    assert int(stated[1]) == 500
    nb = float(stated[2]) * 10 ** int(stated[4])
    value, _ = xsec(support.point_results(scratch, folder("Demo/herwig"), "point") / "jets.yoda")
    digits = len(stated[2].split(".")[1]) if "." in stated[2] else 0
    assert abs(value / 1000 - nb) <= 0.5 * 10 ** (int(stated[4]) - digits) * 1.0001   # to the digits Herwig prints
    heimdall_run(scratch, "Demo/herwig", "export", "--logs")    # the probe's log is read (V72)
    assert not support.prepared(scratch, folder("Demo/herwig", "export"), "point", "herwig", 1)   # the same card: cached
    probe = support.tool_log(scratch, folder("Demo/herwig", "export"), "point", "probe")
    assert "point.run" in probe


def test_a_point_is_reproduced_from_its_provenance(scratch):
    """V77: heimdall u-rec reproduce runs a finished point again (its --set overrides too) beside it, and its
    products hold the same values (a sharded Rivet's bytes differ: merge order)."""
    heimdall_run(scratch, "Demo/jets", "single", "-D", "errand.events=400", "-D", "errand.threads=2")
    provenance = support.point_records(scratch, folder("Demo/jets", "single"), "point") / "provenance.json"
    assert json.loads(provenance.read_text(encoding="utf-8"))["sets"] == ["errand.events=400", "errand.threads=2"]
    done = support.heimdall(scratch, "reproduce", provenance, command="u-rec")
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    assert "jets.yoda: the same values" in done.stdout or "jets.yoda: identical" in done.stdout
    assert (scratch / "cache" / "Demo" / "reproduce").is_dir()                 # beside it, in .cache/ (V157)
