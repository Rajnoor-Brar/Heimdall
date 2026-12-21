"""points.json names its paths relative to its Run's folder in their tree (format 3; doc:provenance): a Run copied
under other roots reads its own files; a format-2 manifest's absolute paths are read in place."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.errand import config
from plots import plot_data
from core.tools import record
from core.tools import tools_point

from helpers import plans


@pytest.fixture
def trees(scratch, monkeypatch):
    for var, name in (("HEIMDALL_RECORDS", "records"), ("HEIMDALL_CACHE", "cache"), ("HEIMDALL_RESULTS", "results")):
        monkeypatch.setenv(var, str(scratch / name))
    return scratch


def test_a_relative_path_joins_its_run_s_folder_and_an_absolute_one_is_kept():
    assert record.manifest_path(Path("/r/A/E/R"), "points/p/jets.yoda") == Path("/r/A/E/R/points/p/jets.yoda")
    assert record.manifest_path(Path("/r/A/E/R"), "/old/A/E/R/points/p/jets.yoda") == Path("/old/A/E/R/points/p/jets.yoda")


def manifest(products: dict[str, str]) -> tuple:
    """Demo/jets pdf's points.json, by hand, each point's YODA named by `products[name]`."""
    errand = config.load("Demo/jets")
    configuration = errand.pick("pdf")
    here = tools_point.run_folders(errand, configuration)
    points = [{"name": p.point.name, "products": {"jets.yoda": products[p.point.name]}} for p in plans("Demo/jets", "pdf")]
    here.record.mkdir(parents=True, exist_ok=True)
    here.manifest.write_text(json.dumps({"format": 2, "points": points}), encoding="utf-8")
    return errand, configuration, here


def test_the_plot_stage_reads_a_relative_product_from_its_results_run_folder(trees):
    names = [p.point.name for p in plans("Demo/jets", "pdf")]
    errand, configuration, here = manifest({n: f"points/{n}/jets.yoda" for n in names})
    assert [m.yoda for m in plot_data.recorded(errand, configuration)] == [here.results / "points" / n / "jets.yoda"
                                                                          for n in names]
    errand, configuration, here = manifest({n: f"/elsewhere/{n}.yoda" for n in names})       # format 2, in place
    assert [m.yoda for m in plot_data.recorded(errand, configuration)] == [Path(f"/elsewhere/{n}.yoda") for n in names]


def test_a_copied_run_draws_its_own_yodas(trees, monkeypatch):
    import shutil
    from helpers import plans_of
    errand, configuration, _, made = plans_of("Demo/jets", "pdf")
    here = tools_point.run_folders(errand, configuration)
    here.record.mkdir(parents=True, exist_ok=True)
    data = record.points_manifest(made, errand, configuration)
    assert data["format"] == 3 and data["roots"] == {"records": str(here.record), "results": str(here.results)}
    here.manifest.write_text(json.dumps(data), encoding="utf-8")
    for p in made:                                                     # its products, as a run leaves them
        (p.res).mkdir(parents=True, exist_ok=True)
        (p.res / "jets.yoda").write_text("", encoding="utf-8")
    tail = here.record.relative_to(trees / "records")
    for tree in ("records", "results"):                               # the Run copied, the original kept
        shutil.copytree(trees / tree / tail, trees / "copy" / tree / tail)
    monkeypatch.setenv("HEIMDALL_RECORDS", str(trees / "copy" / "records"))
    monkeypatch.setenv("HEIMDALL_RESULTS", str(trees / "copy" / "results"))
    yodas = [m.yoda for m in plot_data.recorded(errand, configuration)]
    assert yodas and all(y.is_relative_to(trees / "copy" / "results") and y.is_file() for y in yodas)


def test_a_newer_manifest_is_refused():
    from core.primitives.errors import HeimdallError
    with pytest.raises(HeimdallError, match="format 4"):
        record.check_format({"format": 4}, "points.json")
