"""points.json names its paths relative to its Run's folder in their tree (format 3; doc:live-records): a Run copied
under other roots reads its own files; a format-2 manifest's absolute paths are read in place."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from runner import config, plot_data, record, tools_point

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
