"""`heimdall overlay FILE…` (V74; was `heimdall plot FILE…`): any YODA or ROOT files overlaid through Paint, with no run TOML; and the merged
sweep file (App_yd2rt --merge) read back as one curve per point."""

from __future__ import annotations

import json
import subprocess
import tomllib
from pathlib import Path

import pytest

from runner import overlay
from runner.errors import HeimdallError

from support import apps  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
LEGACY = REPO / "tests" / "reference" / "legacy_run"
YODAS = [LEGACY / "mini_27x920_ep_MSTW.yoda", LEGACY / "mini_27x920_ep_NNLO.yoda"]
BUILT = all((apps() / n).exists() for n in ("Paint.exe", "App_yd2rt.exe"))

pytestmark = pytest.mark.skipif(not BUILT, reason="heimdall build --framework")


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
    assert first["curve"][0]["raw"].startswith("f0/RAW/photo_eic/")        # min_entries can void
    assert first["page"]["x_label"]                                          # labels from the .plot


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
    assert [c["object"] for c in page["curve"]] == ["a/photo_eic/d01-x01-y01", "b/photo_eic/d01-x01-y01"]
    assert (scratch / "pages" / "photo_eic" / "d01-x01-y01.png").stat().st_size > 1000


def test_mistakes_are_named(scratch):
    with pytest.raises(HeimdallError, match="no such file"):
        overlay.files([str(scratch / "none.yoda")], scratch / "pages")
    with pytest.raises(HeimdallError, match="2 names for 1 files"):
        overlay.files([str(YODAS[0])], scratch / "pages", labels=["x", "y"])


def test_heimdall_overlay_draws_files(scratch):
    env = {"HEIMDALL_RECORDS": str(scratch / "records"), "HEIMDALL_CACHE": str(scratch / "cache"), "HEIMDALL_RESULTS": str(scratch / "results")}
    import os
    done = subprocess.run(["python3", str(REPO / "framework" / "bin" / "run"), "overlay", str(YODAS[0]), "--objects", "/photo_eic/d01*",
                           "--formats", "png"], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=dict(os.environ, **env))
    assert done.returncode == 0, done.stderr
    assert (scratch / "results" / "plots" / "mini_27x920_ep_MSTW" / "photo_eic" / "d01-x01-y01.png").exists()
