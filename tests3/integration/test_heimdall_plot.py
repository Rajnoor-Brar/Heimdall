"""`heimdall u-res overlay FILE…` (V74; was `heimdall plot FILE…`): any YODA or ROOT files overlaid, the engine's numbers drawn
by matplotlib, with no run TOML (round 24); a ROOT file read with uproot, and the merged sweep file (App_yd2rt --merge)
read back as one curve per point."""

from __future__ import annotations

import json
import subprocess
import tomllib
from pathlib import Path

import pytest

from utilities.overlay import overlay
from core.primitives.errors import HeimdallError

from support import apps  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
LEGACY = REPO / "tests" / "reference" / "legacy_run"
YODAS = [LEGACY / "mini_27x920_ep_MSTW.yoda", LEGACY / "mini_27x920_ep_NNLO.yoda"]
YD2RT = (apps() / "App_yd2rt.exe").exists()                       # a merged sweep's file, to read back


def configs(cache: Path) -> list[dict]:
    """An overlay's page documents: .cache/overlay/<key>/ (V157)."""
    return [tomllib.loads(p.read_text(encoding="utf-8")) for p in sorted(cache.glob("overlay/*/photo_eic/*.toml"))]


def test_two_yoda_files_one_page_per_object(scratch, monkeypatch):
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    said = []
    assert overlay.files([str(p) for p in YODAS], scratch / "pages", labels=["MSTW", "NNLO"], formats=["png"],
                      say=said.append) == 0
    assert len(list((scratch / "pages" / "photo_eic").glob("*.png"))) == 17 and "2 curve(s)" in said[-1]
    first = configs(scratch / "cache")[0]
    assert [c["label"] for c in first["curve"]] == ["MSTW", "NNLO"]
    assert [c["yoda"] for c in first["curve"]] == [str(p) for p in YODAS]   # read as they are: no ROOT file made
    assert first["curve"][0]["raw"] == "/RAW" + first["curve"][0]["path"]   # min_entries can void
    assert first["page"]["x_label"]                                          # labels from the .plot
    assert not list((scratch / "cache").rglob("*.root"))


def test_a_yoda_and_a_table_are_overlaid(scratch, monkeypatch):
    """Round 51 P2.4: `heimdall u-res overlay a.yoda b.csv`: the table converted into the overlay's work folder, its
    object a curve on the page of the same path."""
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    table = scratch / "nnlo.csv"
    table.write_text("path,xlow,xhigh,y,err\n/photo_eic/d01-x01-y01,5,10,1.0,0.1\n", encoding="utf-8")
    said: list[str] = []
    assert overlay.files([str(YODAS[0]), str(table)], scratch / "pages", objects=["/photo_eic/d01-x01-y01"],
                         formats=["png"], say=said.append) == 0
    [document] = configs(scratch / "cache")
    assert [c["label"] for c in document["curve"]] == ["mini_27x920_ep_MSTW", "nnlo"]
    assert Path(document["curve"][1]["yoda"]).parent.name == "tables"


def test_a_root_files_histogram_is_read_with_uproot(scratch, monkeypatch):
    """A TH1 in a ROOT file no Heimdall program wrote: its bins, contents and errors, as a curve (Q3)."""
    import numpy as np
    uproot = pytest.importorskip("uproot")
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    made = scratch / "hist.root"
    with uproot.recreate(made) as file:
        file["spectrum"] = (np.array([4.0, 9.0, 16.0]), np.array([0.0, 1.0, 2.0, 4.0]))
    said: list[str] = []
    assert overlay.files([str(made)], scratch / "pages", labels=["mine"], formats=["png"], say=said.append) == 0
    assert (scratch / "pages" / "spectrum.png").stat().st_size > 1000 and "1 of 1 page(s), 1 curve(s)" in said[-1]
    [document] = [tomllib.loads(p.read_text(encoding="utf-8")) for p in (scratch / "cache").glob("overlay/*/spectrum.toml")]
    [curve] = document["curve"]
    assert curve["label"] == "mine" and curve["path"] == "/spectrum"
    import yoda
    [points] = [o for o in yoda.read(curve["yoda"]).values()]
    assert [(p.x() - p.xErrs()[0], p.x() + p.xErrs()[1], p.y(), p.yErrs()[1]) for p in points.points()] == \
        [(0.0, 1.0, 4.0, 2.0), (1.0, 2.0, 9.0, 3.0), (2.0, 4.0, 16.0, 4.0)]      # √(sum of weights²): unit weights


def test_a_root_files_graph_is_read_with_its_errors(scratch, monkeypatch):
    """A TGraphAsymmErrors (made with PyROOT, as uproot writes none): each point's x and y, and its four errors."""
    import numpy as np
    ROOT = pytest.importorskip("ROOT")
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    made = scratch / "graph.root"
    file = ROOT.TFile(str(made), "RECREATE")
    graph = ROOT.TGraphAsymmErrors(2, np.array([1.0, 3.0]), np.array([5.0, 7.0]), np.array([0.5, 1.0]), np.array([0.5, 1.0]),
                                   np.array([0.1, 0.2]), np.array([0.3, 0.4]))
    graph.Write("curve")
    file.Close()
    assert overlay.files([str(made)], scratch / "pages", formats=["png"], say=lambda _: None) == 0
    assert (scratch / "pages" / "curve.png").is_file()
    [document] = [tomllib.loads(p.read_text(encoding="utf-8")) for p in (scratch / "cache").glob("overlay/*/curve.toml")]
    import yoda
    [points] = list(yoda.read(document["curve"][0]["yoda"]).values())
    assert [(p.x(), *p.xErrs(), p.y(), *p.yErrs()) for p in points.points()] == \
        [(1.0, 0.5, 0.5, 5.0, 0.1, 0.3), (3.0, 1.0, 1.0, 7.0, 0.2, 0.4)]


@pytest.mark.skipif(not YD2RT, reason="heimdall utils build --framework: App_yd2rt makes the merged file")
def test_a_merged_sweep_is_one_curve_per_point(scratch, monkeypatch):
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    points = scratch / "points.json"
    points.write_text(json.dumps({"points": [
        {"name": "a", "values": {"pdf": {"label": "MSTW 2008 LO", "swept": True}}},
        {"name": "b", "values": {"pdf": {"label": "NNPDF 2.3 LO", "swept": True}}}]}), encoding="utf-8")
    sweep = scratch / "sweep.root"
    done = subprocess.run([str(apps() / "App_yd2rt.exe"), "--merge", str(sweep), f"a={YODAS[0]}", f"b={YODAS[1]}",
                           "--keep-raw", "--points", str(points)], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    pytest.importorskip("uproot")
    assert overlay.files([str(sweep)], scratch / "pages", objects=["/photo_eic/d01*"], formats=["png"], say=lambda _: None) == 0
    [page] = configs(scratch / "cache")
    assert [c["label"] for c in page["curve"]] == ["MSTW 2008 LO", "NNPDF 2.3 LO"]
    assert [Path(c["yoda"]).name for c in page["curve"]] == ["f0-a.yoda", "f0-b.yoda"]      # a point's objects, read with uproot
    assert {c["path"] for c in page["curve"]} == {"/photo_eic/d01-x01-y01"}
    assert (scratch / "pages" / "photo_eic" / "d01-x01-y01.png").stat().st_size > 1000


def test_a_style_file_lies_over_the_base(scratch, monkeypatch):
    """--style FILE: its keys over framework/plot/style/base.toml, the rest the base's; the PNG at its dpi."""
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    style = scratch / "small.toml"
    style.write_text("[output]\ndpi = 50\n", encoding="utf-8")
    assert overlay.files([str(YODAS[0])], scratch / "pages", objects=["/photo_eic/d01*"], formats=["png"],
                         style=str(style), say=lambda _: None) == 0
    [document] = configs(scratch / "cache")
    assert document["style"]["output"] == {"dpi": 50}                       # what the layer sets, as for a run
    from PIL import Image
    from plots.plot_style import base_style
    width, _ = base_style()["output"]["size"]
    with Image.open(scratch / "pages" / "photo_eic" / "d01-x01-y01.png") as image:
        assert abs(image.width - width * 50) < 0.05 * width * 50             # 50 dpi, not the base's 300 (the analysis's
                                                                             # top-left title saves it tight: a few pixels)


def test_mistakes_are_named(scratch):
    with pytest.raises(HeimdallError, match="no such file"):
        overlay.files([str(scratch / "none.yoda")], scratch / "pages")
    with pytest.raises(HeimdallError, match="2 names for 1 files"):
        overlay.files([str(YODAS[0])], scratch / "pages", labels=["x", "y"])


def test_heimdall_overlay_draws_files(scratch):
    env = {"HEIMDALL_RECORDS": str(scratch / "records"), "HEIMDALL_CACHE": str(scratch / "cache"), "HEIMDALL_RESULTS": str(scratch / "results")}
    import os
    done = subprocess.run(["python3", str(REPO / "framework" / "bin" / "run"), "u-res", "overlay", str(YODAS[0]), "--objects", "/photo_eic/d01*",
                           "--formats", "png"], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=dict(os.environ, **env))
    assert done.returncode == 0, done.stderr
    assert (scratch / "results" / "plots" / "mini_27x920_ep_MSTW" / "photo_eic" / "d01-x01-y01.png").exists()


def _reference_file(where: Path) -> Path:
    """A fixture analysis's reference file, photo_eic.yoda: /REF/photo_eic/d01-x01-y01 and d02, the MC's own bins."""
    yoda = pytest.importorskip("yoda")
    mc = yoda.read(str(YODAS[0]))
    made = []
    for short in ("d01-x01-y01", "d02-x01-y01"):
        obj = mc[f"/photo_eic/{short}"].mkEstimate() if hasattr(mc[f"/photo_eic/{short}"], "mkEstimate") else mc[f"/photo_eic/{short}"]
        obj.setPath(f"/REF/photo_eic/{short}")
        made.append(obj)
    target = where / "photo_eic.yoda"
    yoda.write(made, str(target))
    return target


@pytest.mark.parametrize("ref, with_data", [("photo_eic", {"d01-x01-y01", "d02-x01-y01"}),
                                            ("photo_eic:d02*", {"d02-x01-y01"})])
def test_overlay_ref_draws_rivets_reference_data_as_data(scratch, monkeypatch, ref, with_data):
    """Round 29 P5c.1 (item 3): `overlay --ref ANALYSIS[:GLOB]` finds the analysis's reference file as Rivet does
    (RIVET_DATA_PATH first) and draws each /REF object matching a page's object as its data, the ratio against it; the
    document records the file, the analysis and Rivet's version."""
    reference = _reference_file(scratch)
    monkeypatch.setenv("RIVET_DATA_PATH", f"{scratch}:{__import__('os').environ.get('RIVET_DATA_PATH', '')}")
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    assert overlay.files([str(YODAS[0])], scratch / "pages", formats=["png"], ref=ref, ratio=True, say=lambda _: None) == 0
    documents = {Path(d["page"]["name"]).name: d for d in configs(scratch / "cache")}
    assert {name for name, d in documents.items() if "data" in d} == with_data
    data = documents["d02-x01-y01"]["data"]
    assert data["yoda"] == str(reference) and data["path"] == "/REF/photo_eic/d02-x01-y01"
    assert data["analysis"] == "photo_eic" and data["version"]
    assert documents["d02-x01-y01"]["page"]["ratio_label"] == "MC/Data"


def test_overlay_data_takes_any_yoda_and_an_unknown_analysis_is_said(scratch, monkeypatch):
    reference = _reference_file(scratch)
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    assert overlay.files([str(YODAS[0])], scratch / "pages", formats=["png"], objects=["/photo_eic/d01*"],
                         data=str(reference), say=lambda _: None) == 0
    [document] = configs(scratch / "cache")
    assert document["data"]["path"] == "/REF/photo_eic/d01-x01-y01"
    with pytest.raises(HeimdallError, match="Rivet has no reference data for NOPE_2000_I1") as said:
        overlay.files([str(YODAS[0])], scratch / "pages", ref="NOPE_2000_I1", say=lambda _: None)
    assert "looked for NOPE_2000_I1 as .yoda, .yoda.gz, .yoda.h5 in" in said.value.hint
