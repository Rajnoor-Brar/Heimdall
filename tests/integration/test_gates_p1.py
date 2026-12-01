"""P1's physics gates, kept runnable (the decision notes, S1 rows 2–4).

* The reference gate: the legacy pipeline's cards → App_Pythia → FIFO → rivet reproduce the legacy
  reference YODAs within their errors: the same objects and bins, each bin's pull (difference over
  the two samples' combined error) with χ²/ndf at most 1.3, none past 4, a mean pull under 0.5, and σ
  within 3 combined errors. Not byte for byte: the conda base's stack draws another sample of the
  same physics. It uses photo_eic as it was when the reference was captured (18db967), because the
  analysis' ETMIN/ETMIN2 defaults changed since.
* The σ gate: at 4 threads the σ Rivet normalised to equals App_Pythia's combined σ (L1, L2),
  and Rivet's event count equals the sidecar's written count (L7).
"""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
from pathlib import Path

import pytest

from support import BUILD, WORK, apps  # noqa: E402

APP = apps() / "App_Pythia.exe"
REPO = Path(__file__).resolve().parents[2]
REF = REPO / "tests" / "reference" / "legacy_run"

pytestmark = [pytest.mark.slow,
              pytest.mark.skipif(not APP.exists(), reason="App_Pythia.exe not built (heimdall utils build --framework)")]


def chain(workdir: Path, cards: list[Path], plugin_dir: Path, name: str) -> tuple[Path, dict]:
    """App_Pythia → FIFO → rivet, by hand. Returns the YODA path and the sidecar."""
    fifo = workdir / f"{name}.hepmc"
    if fifo.exists():
        fifo.unlink()
    os.mkfifo(fifo)
    env = dict(os.environ, RIVET_ANALYSIS_PATH=str(plugin_dir))
    env.pop("HEIMDALL_STATUS_FD", None)
    yoda = workdir / f"{name}.yoda"
    rivet = subprocess.Popen(["rivet", "--analysis=photo_eic", "-o", str(yoda), str(fifo)], cwd=workdir, env=env,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pythia = subprocess.run([str(APP), str(fifo), *map(str, cards)], cwd=workdir, env=env,
                            capture_output=True, text=True, encoding="utf-8", timeout=1800)
    assert rivet.wait(timeout=1800) == 0
    assert pythia.returncode == 0, pythia.stderr
    fifo.unlink()
    return yoda, json.loads(Path(f"{fifo}.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def capture_plugin(tmp_path_factory) -> Path:
    where = tmp_path_factory.mktemp("capture_photo_eic")
    for ext in ("cc", "info", "plot"):                     # as High-Energy had them at 18db967 (frozen: REF/plugin)
        (where / f"photo_eic.{ext}").write_bytes((REF / "plugin" / f"photo_eic.{ext}").read_bytes())
    subprocess.run(["rivet-build", "Rivet_photo_eic.so", "photo_eic.cc"], cwd=where, check=True,
                   capture_output=True)
    return where


def values(ao) -> list[tuple[float, float]]:
    """An estimate's bins as (value, error). The legacy references hold only estimates (Estimate0D, Estimate1D,
    BinnedEstimate): any other type is refused, never read by a branch no reference reaches."""
    kind = ao.type()
    if kind == "Estimate0D":
        return [(ao.val(), ao.totalErrAvg())]
    if kind.startswith(("Estimate", "BinnedEstimate")):
        return [(b.val(), b.totalErrAvg()) for b in ao.bins()]
    raise TypeError(f"{ao.path()}: a {kind}, no estimate: the legacy gate compares estimates alone")


def pulls(reference: dict, sample: dict) -> list[float]:
    """Each bin's difference over the two samples' combined error; bins with no error on either side are skipped."""
    out = []
    for path, ao in reference.items():
        left, right = values(ao), values(sample[path])
        assert len(left) == len(right), path
        out += [(a - b) / math.hypot(ea, eb) for (a, ea), (b, eb) in zip(left, right) if math.hypot(ea, eb) > 0]
    return out


@pytest.mark.parametrize("point", ["MSTW", "NNLO"])
def test_the_legacy_reference_is_reproduced_within_its_errors(scratch, capture_plugin, point):
    yoda = pytest.importorskip("yoda")
    made, side = chain(scratch, [REF / "ep.cmnd", REF / "cmnd" / f"mini_27x920_ep_{point}.cmnd"],
                       capture_plugin, point)
    reference = {k: v for k, v in yoda.read(str(REF / f"mini_27x920_ep_{point}.yoda")).items() if not k.startswith("/RAW")}
    sample = {k: v for k, v in yoda.read(str(made)).items() if not k.startswith("/RAW")}
    assert sorted(sample) == sorted(reference)
    assert side["written"] == {"MSTW": 5000, "NNLO": 4999}[point]
    p = pulls(reference, sample)
    assert len(p) > 300
    chi2 = sum(x * x for x in p) / len(p)
    assert chi2 <= 1.3, f"χ²/ndf {chi2:.3f} over {len(p)} bins"
    assert max(map(abs, p)) <= 4, f"a bin {max(map(abs, p)):.2f} combined errors away"
    assert abs(sum(p) / len(p)) < 0.5, f"mean pull {sum(p) / len(p):+.3f}"
    (sigma, e), = values(reference["/_XSEC"])
    (made_sigma, made_e), = values(sample["/_XSEC"])
    assert abs(sigma - made_sigma) <= 3 * math.hypot(e, made_e), f"σ {made_sigma:.1f} against {sigma:.1f} ± {e:.1f}"


def test_sigma_at_four_threads_is_the_combination(scratch):
    point = scratch / "point.cmnd"
    point.write_text("Main:numberOfEvents = 5000\nParallelism:numThreads = 4\n"
                     "Parallelism:seeds = {1001,1002,1003,1004}\nBeams:eA = 920\nBeams:eB = 27.5\n"
                     "Beams:idB = -11\n", encoding="utf-8")
    yoda, side = chain(scratch, [WORK / "configs" / "Demo" / "ep.cmnd", point],
                       BUILD / "Rivet", "t4")
    text = yoda.read_text(encoding="utf-8")
    xsec = float(re.search(r"/_XSEC\n.*?# value[^\n]*\n(\S+)", text, re.S).group(1))
    assert abs(xsec - side["sigma_pb"]) / side["sigma_pb"] < 1e-6
    entries = re.search(r"/RAW/_EVTCOUNT\n.*?# sumW[^\n]*\n\S+\s+\S+\s+(\S+)", text, re.S).group(1)
    assert round(float(entries)) == side["written"]
