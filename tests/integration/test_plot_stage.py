"""The plot stage end to end on fake complete points (P3 S2 rows 1 and 4).

Four points (lepton × pdf) whose products are the two legacy mini YODAs; plot_points = lepton, so
two pages per object with two curves each. Reference data are mapped for d01 only.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import time
import tomllib
from dataclasses import replace
from pathlib import Path

import pytest

from runner import (
    cli_parse, cli_plot, identity, labels, look, measure, plot, plot_checks, plot_data, plot_pages, plot_style, quantities, record, statstable,
    sweep, tools)

from support import BUILD, apps  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tests" / "runner"))
from helpers import beside, file_text, parse, raw  # noqa: E402
LEGACY = REPO / "tests" / "reference" / "legacy_run"
BUILT = (apps() / "App_yd2rt.exe").exists()                # the merged sweep's ROOT file; matplotlib draws (round 24)

pytestmark = pytest.mark.skipif(not BUILT, reason="heimdall utils build --framework")

def painted(errand, configuration, plans, say, stats=True, others=None, force=False) -> int:
    """The pages drawn (the plot stage) with the compare figures, then measured (the stats stage) unless `stats` is false."""
    return plot.draw(errand, configuration, plans, say) + plot.draw_compares(errand, configuration, plans, say, set(), others) \
        + (measure.measure(errand, configuration, plans, say, force=force) if stats else 0)


def staged(errand, configuration, members, say, names=("plot", "stats"), narrowed=None) -> int:
    """A Run's plot document written, then its stages of `names` run on it (the plot stage draws, the stats stage
    measures), as a run's plot and stats stages do."""
    from runner import stages
    found = stages.run_document(errand, configuration, members, say)
    return stages.on_document(*found, say, set(names), narrowed=narrowed) if found else 0



@pytest.fixture
def stage(scratch, request):
    backend = getattr(request, "param", "mpl")                      # the errand's name only: mpl draws every page
    data = raw(errand__name=f"plotstage_{backend}", errand__cfgs__one__sweeps=["lepton", "pdf"], errand__cfgs__one__plot_points=["lepton"],
               quantities__lepton={"key": {"pythia": "Beams:idB"}, "values": [11, -11], "tags": ["em", "ep"]},
               quantities__pdf__labels=["MSTW 2008 LO", "NNPDF 2.3 LO"],
               plot={"output": {"formats": ["png"], "dpi": 100}, "ratio": {"show": True},
                     "curves": {"min_entries": 10}, "axes": {"range_pad": 1},
                     "data": {"file": str(LEGACY / "ydmrg" / "photo_eic_data.yoda"), "legend": "legacy",
                              "map": {"d01-x01-y01": "/REF/photo_eic/d01-x01-y01"}},
                     "figures": {"d04": {"objects": ["d04-*"], "titles": {"top_center": "override"},
                                         "axes": {"y": {"gutter": 3.0, "scale": "log"}}, "legend": {"position": "top-left"}}}})
    errand = parse(data, scratch)
    configuration = errand.pick(None)
    return errand, configuration, completed(errand, configuration)



def _unreported(rows, folder, formats, heading="", ranking=None, work=None, say=print, best_n=5, views=(),
                labels=None, *, look, group="stats", stamped=None, recipe=None) -> tuple:
    """summary.jobs listing no drawing: the report (a summary typeset and split into pages) is ~10 s of every
    drawing here, and only the tests marked `report` read it."""
    return [], lambda outcome: 0


@pytest.fixture(autouse=True)
def no_report(request, monkeypatch):
    """The report left out, unless the test is marked `report`: the numbers are measured and written all the same. Its
    sets are stamped apart (the code's hash), so a reported test never keeps a set drawn without its report."""
    if request.node.get_closest_marker("report") is None:
        monkeypatch.setattr(statstable.summary(), "jobs", _unreported)      # the one module, loaded once a process
        monkeypatch.setattr(statstable, "code_hash", lambda patterns=None: "unreported")


@pytest.fixture(autouse=True)
def keeps_the_working_files():
    """These tests read the plot stage's working files (derived and merged YODAs, mkhtml's), and its skip
    markers: they ask to keep them, as heimdall run --keep cache does (V149)."""
    from runner import paths
    paths.ask_keep(["cache"])

def completed(errand, configuration) -> list:
    """The configuration's points planned, each with a legacy mini YODA as its product, complete."""
    master = quantities.load_master(errand.assignment, errand.master_toml)
    plans = []
    for point in sweep.points(errand, configuration):
        plan = tools.plan_point(errand, configuration, point, master)
        plan.identity = identity.identity(plan)
        plans.append(plan)
    for plan in plans:
        shutil.rmtree(plan.res, ignore_errors=True)
        shutil.rmtree(plan.out, ignore_errors=True)
        shutil.rmtree(record.record_dir(plan), ignore_errors=True)
        source = LEGACY / ("mini_27x920_ep_MSTW.yoda" if "MSTW" in plan.point.name else "mini_27x920_ep_NNLO.yoda")
        product = plot_data.yoda_of(plan)
        product.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source, product)
        record.complete_marker(plan).parent.mkdir(parents=True, exist_ok=True)
        record.complete_marker(plan).write_text(plan.identity + "\n", encoding="utf-8")
    for folder in (plans[0].folders.plots, plans[0].folders.statistics, plans[0].folders.pages):
        shutil.rmtree(folder, ignore_errors=True)
    (plans[0].folders.results / "plot.toml").unlink(missing_ok=True)      # V165: what an earlier session left
    (plans[0].folders.results / "report.toml").unlink(missing_ok=True)    # V209: and its report's recipe
    return plans


def test_pages_are_plot_points_by_objects(stage):
    errand, configuration, plans = stage
    pages = plot_pages.pages(errand, configuration, plans)
    assert len(pages) == 2 * 17
    assert {p.batch for p in pages} == {"em", "ep"} and {p.set for p in pages} == {"totality"}      # V164
    first = tomllib.loads(pages[0].config.read_text(encoding="utf-8"))
    assert [c["label"] for c in first["curve"]] == ["MSTW 2008 LO", "NNPDF 2.3 LO"]
    assert first["page"]["min_entries"] == 10 and first["page"]["range_pad"] == 1


def test_data_only_where_the_map_says(stage):
    errand, configuration, plans = stage
    with_data = {p.rel for p in plot_pages.pages(errand, configuration, plans) if "data" in tomllib.loads(p.config.read_text(encoding="utf-8"))}
    assert with_data == {"em/d01-x01-y01", "ep/d01-x01-y01"}


def test_object_overrides_and_rivet_labels(stage):
    errand, configuration, plans = stage
    pages = {p.rel: tomllib.loads(p.config.read_text(encoding="utf-8"))["page"] for p in plot_pages.pages(errand, configuration, plans)}
    assert pages["em/d04-x01-y01"]["logy"] is True and pages["em/d04-x01-y01"]["y_gutter"] == 3.0
    titles = pages["em/d04-x01-y01"]["titles"]
    assert {slot: text for slot, text in titles.items() if slot != "top_left"} == {"top_center": "override"}
    assert set(titles) <= {"top_center", "top_left"}          # top_left: the .plot's own title, when it has one (round 25)
    assert pages["em/d02-x01-y01"]["y_gutter"] == 0.5 and pages["em/d02-x01-y01"]["x_gutter"] == "default"
    if (BUILD / "Rivet" / "photo_eic.plot").exists():
        assert pages["em/d01-x01-y01"]["x_label"] == "$E_T^{jet}$ [GeV]"        # LaTeX, as the .plot writes it
        # with no figure of its own, log y is what the analysis's .plot says (the built copy, which
        # follows modules/: the user may be editing it)
        assert pages["em/d02-x01-y01"]["logy"] is (labels.labels_of("/photo_eic/d02-x01-y01").get("LogY") == "1")


def test_a_page_carries_only_the_style_it_changes(stage):
    errand, configuration, plans = stage
    by = {p.rel: p for p in plot_pages.pages(errand, configuration, plans)}
    assert tomllib.loads(by["em/d04-x01-y01"].config.read_text(encoding="utf-8"))["style"] == {
        "output": {"dpi": 100}, "legend": {"position": "top-left"}, "axes": {"y": {"scale": "log"}}}
    assert tomllib.loads(by["em/d02-x01-y01"].config.read_text(encoding="utf-8"))["style"] == {"output": {"dpi": 100}}
    assert by["em/d02-x01-y01"].style["legend"]["position"] == plot_style.base_style()["legend"]["position"]   # base.toml's
    assert by["em/d02-x01-y01"].style["output"]["size"] == [4.67, "auto"]



def test_each_pages_style_is_its_documents_merged_once(stage):
    """Round 08 P1.1: one style merge. Each page's Page.style, which mpl draws from, is plot_style.style_of of its
    document's [style] (Paint's --dump-style checked the same until round 24)."""
    errand, configuration, plans = stage
    pages = plot_pages.pages(errand, configuration, plans)
    assert any(tomllib.loads(p.config.read_text(encoding="utf-8")).get("style", {}).get("legend") for p in pages)
    for page in pages:
        document = tomllib.loads(page.config.read_text(encoding="utf-8"))
        assert plot_style.style_of(document.get("style", {})) == page.style, page.rel


@pytest.mark.parametrize("stage", ["mpl"], indirect=True)
def test_the_plot_stage_computes_each_pages_numbers_and_paint_draws_only(stage, monkeypatch):
    """Round 23 P2.3: the engine computes every page in the plot stage, its ranges.json and stats.json beside the
    document, Page.ranges from it, and mpl draws them."""
    from runner import plot_figures
    errand, configuration, plans = stage
    drawn = []
    mpl = plot_figures.mpl()
    real_jobs = mpl.jobs                                         # round 41: the stage lists its pages as mpl's jobs
    monkeypatch.setattr(mpl, "jobs", lambda cells, s, group="plot": drawn.extend(p for c in cells.values() for p in c)
                        or real_jobs(cells, s, group))
    monkeypatch.setattr(plot, "mpl", lambda: mpl)
    said = []
    assert painted(errand, configuration, plans, said.append, stats=False) == 0, said
    assert drawn and all(p.computed is not None and p.ranges == p.computed.to_ranges() for p in drawn)
    for page in drawn[:3]:
        assert page.config.with_name(page.config.name + ".ranges.json").read_text(encoding="utf-8") == \
            page.computed.to_ranges_json() + "\n"
        assert page.config.with_name(page.config.name + ".stats.json").read_text(encoding="utf-8") == \
            page.computed.to_stats_json() + "\n"


@pytest.mark.parametrize("stage", ["mpl"], indirect=True)
def test_a_drawing_merges_and_converts_nothing(stage, monkeypatch):
    """Round 23 P2.6, round 24: nothing reads a .root, so no point is merged nor any data converted; the documents
    name YODA alone, and the pages are drawn and measured."""
    errand, configuration, plans = stage
    assert not any(hasattr(plot_data, name) for name in ("merge", "convert", "root_name"))     # round 24: gone
    said = []
    assert painted(errand, configuration, plans, said.append) == 0, said
    pages = plot_pages.pages(errand, configuration, plans)
    assert pages and all(not {"file", "object", "root_raw"} & set(c) for p in pages for c in p.document["curve"])
    assert all("file" not in p.document["data"] for p in pages if "data" in p.document)
    assert not list(plans[0].folders.pages.rglob("*.root"))
    assert (plans[0].folders.plots / "totality" / "em" / "d01-x01-y01.png").is_file()


def test_incomplete_points_are_not_drawn(stage):
    errand, configuration, plans = stage
    record.complete_marker(plans[0]).unlink()
    first = tomllib.loads(plot_pages.pages(errand, configuration, plans)[0].config.read_text(encoding="utf-8"))
    assert len(first["curve"]) == 1


def test_draw_writes_every_page(stage):
    """Round 24 P3.3: a set's pages are plots/<set>/<batch>/<object>, its index.html beside them, with no backend's
    folder; an older drawing's root/ and mpl/ there are left as they are."""
    errand, configuration, plans = stage
    totality = plans[0].folders.plots / "totality"
    for old in ("root", "mpl"):
        (totality / old / "em").mkdir(parents=True)
        (totality / old / "em" / "d01-x01-y01.png").write_bytes(b"an older drawing's")
    said = []
    assert painted(errand, configuration, plans, said.append) == 0
    drawn = sorted(p for p in totality.rglob("*.png") if p.relative_to(totality).parts[0] not in ("root", "mpl"))
    assert len(drawn) == 34 and (totality / "em" / "d01-x01-y01.png").is_file(), said
    assert (totality / "index.html").is_file() and 'href="totality/index.html"' in (totality.parent / "index.html").read_text(encoding="utf-8")
    assert all((totality / old / "em" / "d01-x01-y01.png").read_bytes() == b"an older drawing's" for old in ("root", "mpl"))
    assert any("34 of 34" in line for line in said)


def test_figures_are_recipes_for_pages(stage):
    """V80: a defined figure takes over its objects' pages (also those [plot].objects leaves out) with its
    own page keys, and leaves the other pages as they were; one recipe per page."""
    errand, configuration, plans = stage
    cuts = {"class": "overlay", "objects": ["d02-x01-y01", "d03-x01-y01"], "labels": ["$E_T > 5$", "$E_T > 10$"], "ratio": {"show": False}}
    errand.plot.update({"objects": ["/photo_eic/d01*"]})
    errand.plot["figures"] = {"cuts": cuts}
    before = {p.rel: p.config.read_text(encoding="utf-8") for p in plot_pages.pages(errand, configuration, plans)}
    errand.plot["figures"]["tails"] = {"objects": ["d05-*"], "curves": {"min_entries": 0}, "axes": {"auto_range": False},
                                       "output": {"dpi": 50}}
    after = {p.rel: p for p in plot_pages.pages(errand, configuration, plans)}
    assert set(after) == set(before) | {"em/d05-x01-y01", "ep/d05-x01-y01"} and "em/d04-x01-y01" not in after
    assert all(after[name].config.read_text(encoding="utf-8") == text for name, text in before.items())   # the same page TOMLs
    d05 = tomllib.loads(after["em/d05-x01-y01"].config.read_text(encoding="utf-8"))
    assert (d05["page"]["min_entries"], d05["page"]["auto_range"], d05["style"]["output"]["dpi"]) == (0, False, 50)
    errand.plot["figures"]["more"] = {"objects": ["d0[5-6]-*"]}
    with pytest.raises(plot.HeimdallError, match="'tails' and 'more' both make the pages of /photo_eic/d05-x01-y01"):
        plot_pages.pages(errand, configuration, plans)
    errand.plot["figures"] = {"none": {"objects": ["d99-*"]}}
    with pytest.raises(plot.HeimdallError, match="match no object"):
        plot_pages.pages(errand, configuration, plans)


def test_an_overlay_figure_folds_a_band(stage):
    """V80: a figure's band, here an overlay's: one curve per object, the band axis's other values its members."""
    errand, configuration, plans = stage
    errand.plot["figures"] = {"cuts": {"class": "overlay", "objects": ["d02-x01-y01", "d03-x01-y01"], "curves": {"band": ["pdf"]}}}
    page = next(p for p in plot_pages.pages(errand, configuration, plans) if p.rel == "em/cuts")
    curves = tomllib.loads(page.config.read_text(encoding="utf-8"))["curve"]
    assert [c["label"] for c in curves] == ["d02-x01-y01 (pdf envelope)", "d03-x01-y01 (pdf envelope)"]
    assert [len(c["band"]) for c in curves] == [1, 1] and [len(b) for b in page.bands] == [1, 1]
    assert painted(errand, configuration, plans, lambda line: None) == 0


def test_a_derived_figure_is_an_object_of_every_point(stage):
    """V84: /FIGURES/<name> per point, the ratio of two objects, appended to a copy of each point's YODA
    (made again only when the product changes); drawn as an object, its labels its first object's, and
    another figure may overlay it."""
    errand, configuration, plans = stage
    errand.plot["figures"].update({"r15": {"class": "derived", "op": "ratio", "objects": ["d01-x01-y01", "d05-x01-y01"],
                                           "axes": {"y": {"label": "d01 / d05"}}, "ratio": {"show": False}},
                                   "both": {"class": "overlay", "objects": ["r15", "d01-x01-y01"]}})
    by = {p.rel: p for p in plot_pages.pages(errand, configuration, plans)}
    page = tomllib.loads(by["em/r15"].config.read_text(encoding="utf-8"))
    assert page["page"]["y_label"] == "d01 / d05" and page["page"]["x_label"] == tomllib.loads(
        by["em/d01-x01-y01"].config.read_text(encoding="utf-8"))["page"]["x_label"]
    assert [c["path"] for c in page["curve"]][0].endswith("/FIGURES/r15")
    assert by["em/both"].variants == ["/FIGURES/r15", "/photo_eic/d01-x01-y01"] * 2
    copy = plans[0].folders.pages / "derived" / f"{plans[0].point.name}.yoda"
    assert "BEGIN YODA_ESTIMATE1D_V3 /FIGURES/r15" in copy.read_text(encoding="utf-8")
    when = copy.stat().st_mtime_ns
    assert painted(errand, configuration, plans, lambda line: None) == 0
    assert copy.stat().st_mtime_ns == when
    errand.plot["figures"]["bad"] = {"class": "derived", "op": "ratio", "objects": ["d01-x01-y01", "d02-x01-y01"]}
    with pytest.raises(plot.HeimdallError, match="figure 'bad' at .*: ratio of /photo_eic/d01-x01-y01 and /photo_eic/d02-x01-y01"):
        plot_pages.pages(errand, configuration, plans)


def test_a_scan_figure_draws_one_number_per_point(scratch):
    """V85: x a numeric curve axis, y the cross section of each point, a Scatter2D per page cell (here
    per PDF), its points at the x values with ranges halfway to their neighbours; refused for a quantity
    of names, or a page axis."""
    data = raw(errand__name="plotscan", errand__cfgs__one__sweeps=["lepton", "pdf"], errand__cfgs__one__plot_points=["pdf"],
               quantities__lepton={"key": {"pythia": "Beams:idB"}, "values": [11, -11, 22], "tags": ["em", "ep", "g"]},
               plot={"output": {"formats": ["png"]}, "figures": {"xs": {"class": "scan", "x": "lepton", "y": "sigma", "axes": {"y": {"scale": "linear"}}},
                                                     "b2": {"class": "scan", "x": "lepton", "y": "bin:2",
                                                            "objects": ["d01-x01-y01"], "axes": {"y": {"label": "second bin"}}}}})
    errand = parse(data, scratch)
    configuration = errand.pick(None)
    plans = completed(errand, configuration)
    by = {p.rel: p for p in plot_pages.pages(errand, configuration, plans)}
    page = by[[n for n in by if n.endswith("/xs")][0]].document
    assert (page["page"]["x_label"], page["page"]["y_label"]) == ("lepton", r"$\sigma$ [pb]") and len(page["curve"]) == 1
    scans = sorted((plans[0].folders.pages / "scan" / "xs").glob("*.yoda"))
    assert len(scans) == 2                                                          # a curve per page cell (PDF)
    import yoda
    points = [(p.x(), p.xErrs(), p.y()) for p in yoda.read(str(scans[0]))["/FIGURES/xs"].points()]
    assert [(x, tuple(e)) for x, e, _ in points] == [(-11.0, (11.0, 11.0)), (11.0, (5.5, 5.5)), (22.0, (5.5, 5.5))]
    assert page["page"]["markers"] is True                                           # a scan is markers (V86)
    assert by[[n for n in by if n.endswith("/b2")][0]].document["page"]["y_label"] == "second bin"
    assert painted(errand, configuration, plans, lambda line: None) == 0
    errand.plot["figures"]["xs"]["x"] = "pdf"
    with pytest.raises(plot.HeimdallError, match="not a curve axis"):
        plot_checks.check_figures(errand, configuration)


def test_a_scatter2d_figure_is_drawn_as_markers(stage):
    """V86: type = "Scatter2D" marks the page; Paint draws its curves as markers, the other pages as before."""
    errand, configuration, plans = stage
    errand.plot["figures"]["pts"] = {"objects": ["d05-*"], "type": "Scatter2D"}
    by = {p.rel: p for p in plot_pages.pages(errand, configuration, plans)}
    assert by["em/d05-x01-y01"].document["page"]["markers"] is True
    assert "markers" not in by["em/d01-x01-y01"].document["page"]
    assert painted(errand, configuration, plans, lambda line: None) == 0


def test_a_2d_object_is_a_heat_map_per_point(stage):
    """V87: a 2D object's pages are heat maps, one per point of the cell, drawn by mpl; a
    derived figure projects it; a HeatMap type on a 1D object, or a 2D object in an overlay, is refused."""
    yoda = pytest.importorskip("yoda")
    errand, configuration, plans = stage
    h = yoda.Histo2D(4, 0, 4, 3, 0, 3, "/photo_eic/d90-x01-y01")
    for i in range(60):
        h.fill(i % 4 + 0.5, i % 3 + 0.5, 1.0 + i % 5)
    extra = plans[0].folders.record / "h2.yoda"
    yoda.write([h], str(extra))
    for plan in plans:                                           # each point's YODA gains the 2D object
        product = plot_data.yoda_of(plan)
        product.write_text(product.read_text(encoding="utf-8") + "\n" + extra.read_text(encoding="utf-8"), encoding="utf-8")
    errand.plot["figures"]["px"] = {"class": "derived", "op": "projection-x", "objects": ["d90-x01-y01"], "ratio": {"show": False}}
    errand.plot["axes"] = {**errand.plot["axes"], "y": {"range": ["default", 1e9]}}   # the 1D pages', not a heat map's
    by = {p.rel: p for p in plot_pages.pages(errand, configuration, plans)}
    maps = sorted(n for n in by if "/d90-x01-y01/" in n)
    assert len(maps) == len(plans) and all(by[n].document["page"]["heatmap"] for n in maps)
    assert all(by[n].document["page"]["y_range"] == ["default", "default"] for n in maps)
    assert by["em/d01-x01-y01"].document["page"]["y_range"] == ["default", 1e9]
    assert by["em/px"].document["page"]["x_label"] is not None
    said = []
    assert painted(errand, configuration, plans, said.append) == 0, said
    assert (plans[0].folders.plots / "totality" / maps[0]).with_suffix(".png").is_file()
    errand.plot["figures"]["bad"] = {"objects": ["d01-*"], "type": "HeatMap"}
    with pytest.raises(plot.HeimdallError, match="is a HeatMap, and /photo_eic/d01-x01-y01 is a 1D object"):
        plot_pages.pages(errand, configuration, plans)
    errand.plot["figures"]["bad"] = {"class": "overlay", "objects": ["d90-x01-y01", "d01-x01-y01"]}
    with pytest.raises(plot.HeimdallError, match="is a 2D object, which a heat map draws alone"):
        plot_pages.pages(errand, configuration, plans)


@pytest.mark.skipif(not shutil.which("pdflatex"), reason="pdflatex tiles a sheet's PDF")

def test_a_heat_map_in_a_configs_own_colour_map_keeps_it_in_its_document(stage, scratch):
    """Design plan 21: [plot.colormaps] names a map that [plot.heat] map takes; the page document's style holds the map,
    so a folder copied away draws it the same; a name no layer defines is refused by the config's style."""
    from runner import plot_style, plotdoc
    yoda = pytest.importorskip("yoda")
    errand, configuration, plans = stage
    h = yoda.Histo2D(4, 0, 4, 3, 0, 3, "/photo_eic/d90-x01-y01")
    for i in range(60):
        h.fill(i % 4 + 0.5, i % 3 + 0.5, 1.0 + i % 5)
    extra = plans[0].folders.record / "h2.yoda"
    yoda.write([h], str(extra))
    for plan in plans:
        product = plot_data.yoda_of(plan)
        product.write_text(product.read_text(encoding="utf-8") + "\n" + extra.read_text(encoding="utf-8"), encoding="utf-8")
    ember = ["#ffffff", {"0.3": "#fdd49e"}, "#7f0000"]
    errand.plot["colormaps"], errand.plot["heat"] = {"ember": ember}, {"map": "ember_r"}
    assert staged(errand, configuration, plans, lambda line: None) == 0
    by = {p.rel: p for p in plot_pages.pages(errand, configuration, plans)}
    (name,) = [n for n in by if "/d90-x01-y01/" in n][:1]
    assert by[name].document["style"]["colormaps"] == {"ember": ember} and by[name].document["style"]["heat"]["map"] == "ember_r"
    away = scratch / "away" / "01"
    shutil.copytree(plans[0].folders.results, away)
    shutil.rmtree(away / "plots")
    doc, kept, members = plotdoc.load(away / "plot.toml")
    assert painted(doc, kept, members, lambda line: None) == 0
    assert (away / "plots" / "totality" / name).with_suffix(".png").is_file()
    errand.plot["heat"] = {"map": "nope"}                     # the config's own check, as a new run's
    with pytest.raises(plot.HeimdallError, match="is not a colour map"):
        plot_style.errand_style(errand)


def test_a_right_titles_slot_is_refused_on_a_heat_map(stage):
    """A heat map's colour scale is on its right edge: a right slot there is refused, naming it; its top slots are drawn."""
    yoda = pytest.importorskip("yoda")
    errand, configuration, plans = stage
    h = yoda.Histo2D(4, 0, 4, 3, 0, 3, "/photo_eic/d90-x01-y01")
    h.fill(0.5, 0.5, 1.0)
    extra = plans[0].folders.record / "h2.yoda"
    yoda.write([h], str(extra))
    for plan in plans:
        product = plot_data.yoda_of(plan)
        product.write_text(product.read_text(encoding="utf-8") + "\n" + extra.read_text(encoding="utf-8"), encoding="utf-8")
    errand.plot["titles"] = {"top_left": "corner", "right_bottom": "every page's"}
    with pytest.raises(plot.HeimdallError, match="a heat map has no right_bottom: its colour scale is on the right"):
        plot_pages.pages(errand, configuration, plans)
    errand.plot["figures"]["map"] = {"objects": ["d90-*"], "titles": {"right_bottom": ""}}
    by = {p.rel: p for p in plot_pages.pages(errand, configuration, plans)}
    maps = [n for n in by if "/d90-x01-y01/" in n]
    assert maps and all(by[n].document["page"]["titles"] == {"top_left": "corner"} for n in maps)

def test_a_sheet_tiles_drawn_pages(stage):
    """V89: the pages its globs name, in order, tiled as drawn: a PDF by pdflatex, and (V102) its PNG
    rendered from that PDF, at the pages' own PNG size, each cell the largest page's."""
    from PIL import Image
    errand, configuration, plans = stage
    errand.plot["output"] = {**errand.plot["output"], "formats": ["pdf", "png"]}
    errand.plot["figures"]["grid"] = {"class": "sheet", "pages": ["*/d01-x01-y01", "em/d04-x01-y01"], "columns": 2}
    said = []
    assert painted(errand, configuration, plans, said.append) == 0, said
    assert "plot: sheet grid (totality), 3 page(s) in 2 column(s) (pdf, png)" in said
    sheets = plans[0].folders.plots / "totality" / "sheets"
    sizes = [Image.open(plans[0].folders.plots / "totality" / rel).size
             for rel in ("em/d01-x01-y01.png", "ep/d01-x01-y01.png", "em/d04-x01-y01.png")]
    assert Image.open(sheets / "grid.png").size == (2 * max(w for w, _ in sizes), 2 * max(h for _, h in sizes))   # the largest's cells
    assert (sheets / "grid.pdf").read_bytes().startswith(b"%PDF")
    errand.plot["figures"]["grid"]["pages"] = ["nowhere/*"]
    said.clear()
    assert painted(errand, configuration, plans, said.append) == 1
    assert "plot: sheet grid: 'nowhere/*' names no page drawn here" in said


def test_a_compare_figure_draws_configurations_together(stage):
    """V83: the objects' pages across configurations, curves labelled by the configuration first, drawn
    once a job, by whichever configuration completes it, into <run>/compare/<name>/."""
    errand, configuration, plans = stage
    two = replace(configuration, key="two", folder="Second")
    errand.configurations["two"] = two
    errand.plot["figures"]["stats"] = {"class": "compare", "objects": ["d01-*"], "configurations": ["one", "two"],
                                       "labels": ["1M", "10M"]}
    said = []
    assert painted(errand, configuration, plans, said.append, others=lambda key: []) == 0
    assert "plot: compare stats waits for two: no complete point yet" in said
    others = completed(errand, two)
    said.clear()
    assert painted(errand, two, others, said.append, others=lambda key: plans) == 0, said
    compare = plans[0].folders.compare("stats")[1]
    assert (compare / "em" / "d01-x01-y01.png").is_file() and (compare / "index.html").is_file()
    page = tomllib.loads((plans[0].folders.compare("stats")[0] / "em" / "d01-x01-y01.toml").read_text(encoding="utf-8"))
    assert [c["label"] for c in page["curve"]] == ["1M, MSTW 2008 LO", "1M, NNPDF 2.3 LO", "10M, MSTW 2008 LO", "10M, NNPDF 2.3 LO"]
    assert "data" in page
    errand.plot["figures"]["stats"]["configurations"] = ["one", "nope"]
    with pytest.raises(plot.HeimdallError, match="names 'nope', which is not a configuration"):
        plot_checks.check_figures(errand, configuration)


def test_a_compare_figure_reaches_another_run_toml(stage, scratch):
    """V88: "<config>:<cfg>" names a configuration of another run TOML; its points are curves beside this
    run's, labelled by that run, drawn into this run's compare/; its page axes must have this run's tags."""
    from runner import config
    errand, configuration, plans = stage
    other = raw(errand__name="plotstage_other", errand__cfgs__one__sweeps=["lepton", "pdf"], errand__cfgs__one__plot_points=["lepton"],
                quantities__lepton={"key": {"pythia": "Beams:idB"}, "values": [11, -11], "tags": ["em", "ep"]},
                quantities__pdf__labels=["MSTW", "NNPDF"])
    path = beside(scratch) / "other.toml"
    path.write_text(file_text(other), encoding="utf-8")
    theirs = config.load(str(path))
    their_plans = completed(theirs, theirs.pick(None))
    errand.plot["figures"]["chains"] = {"class": "compare", "objects": ["d01-*"], "configurations": ["one", f"{path}:one"]}
    plot_checks.check_figures(errand, configuration)
    asked = []
    said = []
    assert painted(errand, configuration, plans, said.append, others=lambda ref: asked.append(ref) or their_plans) == 0, said
    assert asked == [f"{path}:one"]
    page = tomllib.loads((plans[0].folders.compare("chains")[0] / "em" / "d01-x01-y01.toml").read_text(encoding="utf-8"))
    assert [c["label"] for c in page["curve"]] == ["one, MSTW 2008 LO", "one, NNPDF 2.3 LO",
                                                   "plotstage_other one, MSTW", "plotstage_other one, NNPDF"]
    other["quantities"]["lepton"]["tags"] = ["e-", "e+"]
    path.write_text(file_text(other), encoding="utf-8")
    with pytest.raises(plot.HeimdallError, match="has other values of lepton, a page axis"):
        plot_checks.check_figures(errand, configuration)
    errand.plot["figures"]["chains"]["configurations"] = [f"{path}:one", f"{path}:one2"]
    with pytest.raises(plot.HeimdallError, match="names '.*:one2', which is not a configuration"):
        plot_checks.check_figures(errand, configuration)


@pytest.mark.skipif(not shutil.which("rivet-merge"), reason="gjallarhorn: rivet-merge")
def test_a_merged_figure_merges_the_points_for_itself(stage):
    """V82: per plot_points cell, the pdf points merged (rivet-merge -e) into one curve, on the objects'
    pages under the figure's folder; the other pages keep the points apart; a second draw merges nothing."""
    errand, configuration, plans = stage
    errand.plot["figures"]["avg"] = {"class": "merged", "objects": ["d01-*", "d05-*"], "over": ["pdf"], "titles": {"top_center": "both PDFs"}}
    by = {p.rel: p for p in plot_pages.pages(errand, configuration, plans)}
    assert {n for n in by if "/avg/" in n} == {"em/avg/d01-x01-y01", "em/avg/d05-x01-y01", "ep/avg/d01-x01-y01", "ep/avg/d05-x01-y01"}
    page = tomllib.loads(by["em/avg/d01-x01-y01"].config.read_text(encoding="utf-8"))
    assert [c["point"] for c in page["curve"]] == ["em"] and page["page"]["titles"]["top_center"] == "both PDFs"
    assert "data" in page and len(tomllib.loads(by["em/d01-x01-y01"].config.read_text(encoding="utf-8"))["curve"]) == 2
    merged = plans[0].folders.pages / "merged" / "avg" / "em.yoda"
    stamp = merged.stat().st_mtime_ns
    assert painted(errand, configuration, plans, lambda line: None) == 0
    assert merged.stat().st_mtime_ns == stamp                                        # nothing changed: not merged again
    assert (plans[0].folders.plots / "totality" / "em" / "avg" / "d01-x01-y01.png").is_file()


def test_a_pages_output_is_its_sets_folder_and_name(stage):
    """V164, round 24 P3.3: a page is drawn to plots/<set>/<batch>/<object>, its document's output the same."""
    errand, configuration, plans = stage
    page = plot_pages.pages(errand, configuration, plans)[0]
    plots = plans[0].folders.plots / "totality"
    assert page.output == plots / page.rel and page.name == f"totality/{page.rel}" and page.root == plots
    assert tomllib.loads(page.config.read_text(encoding="utf-8"))["page"]["output"] == str(page.output)


@pytest.mark.parametrize("stage", ["mpl"], indirect=True)
def test_mpl_draws_the_page_its_style_gives(stage):
    """Round 08 P1.2: mpl's page is output.size × output.dpi."""
    errand, configuration, plans = stage
    errand.plot["output"] = {**errand.plot["output"], "size": [3.0, 2.0], "aspect": "auto", "dpi": 100}
    errand.plot["titles"] = {"file_native": "none"}                 # no text outside the frame: the page does not grow for it
    errand.plot["figures"] = {}
    said = []
    assert painted(errand, configuration, plans, said.append) == 0, said
    Image = pytest.importorskip("PIL.Image")
    page = plans[0].folders.plots / "totality" / "em" / "d02-x01-y01.png"
    assert Image.open(page).size == (300, 200)

def test_a_swept_analysis_option_is_a_curve_not_a_page(scratch):
    """Each point's YODA holds its own variant (/photo_eic:R=0.4/…): one page per object, one curve
    per point, each read from its own path (found by the Lambda masswindow run)."""
    data = raw(errand__name="plotvariants", errand__cfgs__one__sweeps=["radius"],
               quantities__radius={"target": "rivet/photo_eic", "key": "R", "values": [0.4, 0.7], "tags": ["r04", "r07"]},
               plot={"output": {"formats": ["png"]}, "curves": {"min_entries": 10}})
    errand = parse(data, scratch)
    configuration = errand.pick(None)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    plans = []
    for point in sweep.points(errand, configuration):
        plan = tools.plan_point(errand, configuration, point, master)
        plan.identity = identity.identity(plan)
        plans.append(plan)
    for plan, r in zip(plans, ("0.4", "0.7")):
        shutil.rmtree(plan.res, ignore_errors=True)
        shutil.rmtree(plan.out, ignore_errors=True)
        shutil.rmtree(record.record_dir(plan), ignore_errors=True)
        text = (LEGACY / "mini_27x920_ep_MSTW.yoda").read_text(encoding="utf-8")
        text = text.replace("/photo_eic/", f"/photo_eic:R={r}/")
        product = plot_data.yoda_of(plan)
        product.parent.mkdir(parents=True, exist_ok=True)
        product.write_text(text, encoding="utf-8")
        record.complete_marker(plan).parent.mkdir(parents=True, exist_ok=True)
        record.complete_marker(plan).write_text(plan.identity + "\n", encoding="utf-8")
    pages = plot_pages.pages(errand, configuration, plans)
    assert len(pages) == 17 and {p.rel for p in pages} == {f"d{n:02d}-x01-y01" for n in range(1, 18)}
    first = tomllib.loads(pages[0].config.read_text(encoding="utf-8"))
    assert [c["point"] for c in first["curve"]] == ["r04", "r07"]
    held = pages[0].document["curve"]                  # round 24: YODA's names alone, as held and as written
    assert [(c["yoda"], c["path"], c["raw"]) for c in held] == [
        (str(plot_data.yoda_of(plan)), f"/photo_eic:R={r}/{pages[0].rel}", f"/RAW/photo_eic:R={r}/{pages[0].rel}")
        for plan, r in zip(plans, ("0.4", "0.7"))]
    assert [(c["yoda"], c["path"], c["raw"]) for c in first["curve"]] == [(c["yoda"], c["path"], c["raw"]) for c in held]
    said = []
    assert painted(errand, configuration, plans, said.append) == 0, said


def test_data_use_false_draws_no_data_and_divides_by_the_first_curve(stage):
    """V44: the [plot.data] table stays but is not drawn; the ratio's reference is each page's first
    curve (the first value of its curve axis)."""
    errand, configuration, plans = stage
    errand.plot["data"] = {**errand.plot["data"], "use": False}
    pages = plot_pages.pages(errand, configuration, plans)
    documents = {p.rel: tomllib.loads(p.config.read_text(encoding="utf-8")) for p in pages}
    assert not any("data" in d for d in documents.values())
    d01 = documents["em/d01-x01-y01"]
    assert d01["page"]["ratio"] is True and d01["page"]["ratio_label"] == "Ratio"
    assert d01["curve"][0]["label"] == "MSTW 2008 LO"
    assert painted(errand, configuration, plans, lambda line: None) == 0


def test_a_best_legend_is_drawn(stage):
    """V49: Paint takes the corner with the fewest drawn points under the legend."""
    errand, configuration, plans = stage
    errand.plot["legend"] = {"position": "best"}
    assert painted(errand, configuration, plans, lambda line: None) == 0


def test_titles_and_overlays(stage):
    """V51: [plot] titles for every page, a child's override; an overlay is several objects of each
    point on one page, labelled by the overlay (and the point, when a page has several)."""
    errand, configuration, plans = stage
    errand.plot.update({"titles": {"top_center": "All pages", "top_right": "Pythia 8"}, "legend": {"header": "header for all"},
                        "figures": {**errand.plot["figures"], "cuts": {"class": "overlay", "objects": ["d02-x01-y01", "d03-x01-y01"], "labels": ["E_{T} > 5", "E_{T} > 10"],
                                          "titles": {"top_center": "#eta by cut", "top_left": "k_{T}"}}}})
    errand.plot["figures"]["d04"]["legend"]["header"] = "d04's own"
    by = {p.rel: p for p in plot_pages.pages(errand, configuration, plans)}
    d01, d04, cuts = (tomllib.loads(by[n].config.read_text(encoding="utf-8"))["page"] for n in ("em/d01-x01-y01", "em/d04-x01-y01", "em/cuts"))
    assert (d01["titles"], d01["legend_header"]) == ({"top_center": "All pages", "top_right": "Pythia 8",   # its one
                                                      "top_left": r"$-3.5 < \eta < 3.5, k_T$ alg"},      # file text at
                                                     "header for all")                                  # the first place
    assert d04["legend_header"] == "d04's own" and d04["titles"]["top_center"] == "override"        # the child's own title
    assert cuts["titles"] == {"top_center": r"$\eta$ by cut", "top_left": r"$\mathrm{k}_{\mathrm{T}}$", "top_right": "Pythia 8"}   # V65
    labels = [c["label"] for c in tomllib.loads(by["em/cuts"].config.read_text(encoding="utf-8"))["curve"]]
    et = r"$\mathrm{E}_{\mathrm{T}}$"                                          # V65: TLatex read as LaTeX
    assert labels == [f"{et} > 5, MSTW 2008 LO", f"{et} > 10, MSTW 2008 LO", f"{et} > 5, NNPDF 2.3 LO", f"{et} > 10, NNPDF 2.3 LO"]
    assert painted(errand, configuration, plans, lambda line: None) == 0
    plots = plans[0].folders.plots / "totality"
    assert (plots / "em" / "cuts.png").exists() and (plots / "em" / "d01-x01-y01.png").exists()


# ── V159: pages of chosen points ──────────────────────────────────────────────────────────────

def test_sets_page_chosen_points_whatever_the_plot_axes(stage):
    """A set is a folder of the points it names, in the order named (indices, names, tags, quantity=tag,
    globs, all); its curves are labelled by what differs on it."""
    errand, configuration, plans = stage
    sets = [[3, 1], "MSTW08lo", "all", {"name": "lo", "points": ["pdf=MSTW08lo"]}, "ep_*"]
    made = plot_pages.pages(replace(errand, plot={**errand.plot, "sets": sets}), configuration, plans)
    assert {p.set for p in made} == {"set1", "MSTW08lo", "all", "lo", "ep_"} and {p.batch for p in made} == {""}
    first = next(p for p in made if p.name == "set1/d01-x01-y01")
    assert [c["point"] for c in first.document["curve"]] == ["ep_MSTW08lo", "em_MSTW08lo"]
    assert [c["label"] for c in first.document["curve"]] == ["ep", "em"]               # the lepton differs, not the PDF
    every = next(p for p in made if p.name == "all/d01-x01-y01")
    assert len(every.document["curve"]) == 4 and every.document["curve"][0]["label"] == "em, MSTW 2008 LO"
    assert {p.name.split("/")[0] for p in made if p.object.endswith("d04-x01-y01")} == {"set1", "MSTW08lo", "all", "lo", "ep_"}


def test_split_cuts_each_cell_into_pages(stage):
    errand, configuration, plans = stage
    made = plot_pages.pages(replace(errand, plot={**errand.plot, "split": 1}), configuration, plans)
    assert {p.batch for p in made} == {"em-1", "em-2", "ep-1", "ep-2"}
    assert all(len(p.document["curve"]) == 1 for p in made if p.object.endswith("d01-x01-y01"))
    whole = plot_pages.pages(replace(errand, plot={**errand.plot, "split": 3, "sets": ["all"]}), configuration, plans)
    assert {(p.set, p.batch) for p in whole} == {("all", "part1"), ("all", "part2")}


def test_a_set_that_names_no_point_is_refused_at_plan_time(stage):
    from runner.errors import HeimdallError
    errand, configuration, _ = stage
    with pytest.raises(HeimdallError, match="a set names 'NNPDF40', which matches no point"):
        plot_checks.check_figures(replace(errand, plot={**errand.plot, "sets": [[1, "NNPDF40"]]}), configuration)
    with pytest.raises(HeimdallError, match="two sets share the folder"):
        plot_checks.check_figures(replace(errand, plot={**errand.plot, "sets": ["all", "all"]}), configuration)


def test_a_merged_figure_takes_no_sets(scratch):
    from runner.errors import HeimdallError
    data = raw(errand__cfgs__one__sweeps=["pdf"],
               plot={"figures": {"avg": {"class": "merged", "objects": ["d01-*"], "over": ["pdf"], "sets": ["all"]}}})
    with pytest.raises(HeimdallError, match="a merged figure pages by plot_points"):
        parse(data, scratch)



# ── V163: sets of page axes and curve groups ───────────────────────────────────────────────────

BY_PDF = {"name": "by_pdf", "pages": {"pdf": "all"}, "curves": {"lepton": ["ep", "em"]}, "objects": ["d01-*", "d04-*"],
          "ratio": {"show": False}, "titles": {"top_center": "set's"}, "look": {"line": "lepton"}}


def test_a_set_table_pages_by_its_axes_with_its_own_keys(stage):
    """A set table's pages are <set>/<batch>/<object>, a batch per value of its page axes, its curves in the
    order written; its objects alone, its page keys over [plot]'s, a figure's over the set's; its look."""
    errand, configuration, plans = stage
    made = plot_pages.pages(replace(errand, plot={**errand.plot, "sets": [BY_PDF]}), configuration, plans)
    assert {(p.set, p.batch) for p in made} == {("by_pdf", "MSTW08lo"), ("by_pdf", "NNPDF23lo")}
    assert all(p.object.rsplit("/", 1)[-1].startswith(("d01-", "d04-")) for p in made)
    d01 = next(p for p in made if p.name == "by_pdf/NNPDF23lo/d01-x01-y01")
    assert [c["point"] for c in d01.document["curve"]] == ["ep_NNPDF23lo", "em_NNPDF23lo"]
    assert [c["label"] for c in d01.document["curve"]] == ["ep", "em"]
    assert [c["style"] for c in d01.document["curve"]] == [{"line": "solid"}, {"line": "dashed"}]
    assert d01.document["page"]["ratio"] is False and d01.document["page"]["titles"]["top_center"] == "set's"
    assert "data" in d01.document                                     # [plot].data still maps d01
    d04 = next(p for p in made if p.name.startswith("by_pdf/NNPDF23lo/d04-"))
    assert d04.document["page"]["titles"]["top_center"] == "override" and d04.document["page"]["logy"] is True


def test_a_set_table_is_drawn_and_planned(stage, capsys):
    """Drawn into plots/<set>/<batch>/ (V164), its statistics `all`'s, no plot set's (V549); `heimdall plot …
    --plan` says each cell's curves, drawing nothing."""
    import csv
    errand, configuration, plans = stage
    sets = [BY_PDF, {"name": "em_only", "curves": {"lepton": "em", "pdf": "all"}, "objects": ["d01-*"]},
            {"name": "unnamed", "curves": {"lepton": "em"}, "objects": ["d01-*"]}]
    shown = replace(errand, plot={**errand.plot, "sets": sets})
    lines = plot.plan_lines(shown, configuration, plans)
    assert lines[0].endswith("4 of 4 point(s) complete")
    assert "set by_pdf ([plot]): 2 batch(es), 4 curve(s), objects d01-*, d04-*; line by lepton" in lines
    assert "  by_pdf/MSTW08lo: 2 curve(s): ep; em" in lines
    assert "set em_only ([plot]): 1 batch(es), 2 curve(s), objects d01-*" in lines
    assert "  em_only: 2 curve(s): MSTW 2008 LO; NNPDF 2.3 LO" in lines
    assert "  note: set unnamed: pdf is named by neither pages nor curves and takes several values: a page each" in lines
    assert "  unnamed/NNPDF23lo: 1 curve(s): em" in lines
    said = []
    assert painted(shown, configuration, plans, said.append) == 0
    assert "plot: set unnamed: pdf is named by neither pages nor curves and takes several values: a page each" in said
    plots = plans[0].folders.plots
    assert (plots / "by_pdf" / "MSTW08lo" / "d01-x01-y01.png").is_file()
    assert (plots / "em_only" / "d01-x01-y01.png").is_file() and (plots / "index.html").is_file()
    assert not (plots / "totality").exists()                          # a drawing of sets draws them alone
    statistics = plans[0].folders.statistics                          # V549: no plot set is measured; `all` is
    names = {p.name for p in statistics.iterdir()}                     # round 53: all's flat while it is the only set
    assert "all" not in names and {"numbers", "table"} <= names
    rows = list(csv.DictReader(open(statistics / "numbers" / "statistics.csv", encoding="utf-8")))
    assert {r["page"] for r in rows} == {"photo_eic/d01-x01-y01"} and len(rows) == 4


def test_a_set_table_naming_what_no_point_has_is_refused_at_plan_time(stage):
    from runner.errors import HeimdallError
    errand, configuration, _ = stage
    with pytest.raises(HeimdallError, match="lepton = 'mu', which is no value of it"):
        plot_checks.check_figures(replace(errand, plot={**errand.plot, "sets": [{"curves": {"lepton": "mu"}}]}), configuration)
    with pytest.raises(HeimdallError, match="'pfd', which is not a quantity"):
        plot_checks.check_figures(replace(errand, plot={**errand.plot, "sets": [{"pages": {"pfd": "all"}}]}), configuration)

# ── V160: page statistics ─────────────────────────────────────────────────────────────────────

@pytest.mark.report
def test_statistics_are_a_table_and_a_legend_may_show_them(stage):
    """Paint's numbers as it draws each page: statistics.csv, a row per curve; the d01 pages against the
    mapped data, the others against their first curve; legend.metric in each entry but the reference's."""
    import csv
    errand, configuration, plans = stage
    said = []
    shown = replace(errand, plot={**errand.plot, "legend": {"metric": "chi2_ndf"}})
    assert painted(shown, configuration, plans, said.append) == 0
    table = plans[0].folders.statistics / "numbers" / "statistics.csv"            # V549: the implicit set `all`
    assert any(line.startswith("stats: statistics of") and str(table.parent) in line for line in said)
    stamp = table.parent / statstable.STAMP                                   # what the numbers were made from, written last
    assert statstable.stamp_form(stamp.read_text(encoding="utf-8").strip())             # 3:<sha256> (round 42 P3.3)
    assert max(table.parent.rglob("*"), key=lambda f: f.stat().st_mtime_ns) == stamp
    rows = list(csv.DictReader(open(table, encoding="utf-8")))
    d01 = [r for r in rows if r["page"] == "photo_eic/d01-x01-y01"]           # a row per (point, observable), no cell
    assert [r["point"] for r in d01] == ["em_MSTW08lo", "em_NNPDF23lo", "ep_MSTW08lo", "ep_NNPDF23lo"]
    assert all(r["reference"].startswith("data:") and r["reference"].endswith("#/REF/photo_eic/d01-x01-y01") for r in d01)
    assert all(int(r["ndf"]) > 0 and float(r["chi2"]) > 0 and float(r["ref_area"]) > 0 for r in d01)
    assert all(abs(float(r["yield_weighted_abs_dev"]) - float(r["abs_area"]) / float(r["ref_area"])) < 1e-9 for r in d01)
    assert all(abs(float(r["yield_ratio"]) - float(r["cmp_area"]) / float(r["ref_area"])) < 1e-9 for r in d01)   # V175
    assert all(0 < float(r["mean_abs_ratio_dev"]) < 10 and abs(float(r["mean_bin_ratio"]) - 1) <= float(r["mean_abs_ratio_dev"]) + 1e-12
               for r in d01)
    assert {r["page"] for r in rows} == {"photo_eic/d01-x01-y01"}            # no data elsewhere: the ensemble's (K6)
    described = json.loads((table.parent / statstable.SET_JSON).read_text(encoding="utf-8"))
    assert described["references"]["photo_eic/d02-x01-y01"] == "ensemble" and "photo_eic/d02-x01-y01" in described["ensemble"]
    assert d01[0]["point"] == "em_MSTW08lo" and d01[0]["curve"] == "MSTW 2008 LO, em"   # its point, by its label (round 50)
    assert all(float(r["yield_sign"]) == 0 and float(r["peak_bin_ratio"]) < 3 for r in d01)   # the gates, on a cross-section page
    folder = table.parent.parent                                                  # round 53: the summary beside numbers/
    assert not (table.parent / "bars").exists() and not (folder / "bars").exists()                                        # round 50: no per-page bar graphs
    assert not list(folder.glob("summary*.png"))                                 # the summary's PNGs: in summary/
    shown = sorted(p.name for p in (folder / "summary").iterdir())               # a page each, numbered in order (V196)
    assert shown == [f"summary_{n:02d}.png" for n in range(1, len(shown) + 1)] and len(shown) >= 1 + 6   # a section a page at least: the front, the standings, five categories
    assert any(", 1 set(s), 1 summary(ies) → " in line for line in said)          # the summary
    page = tomllib.loads((plans[0].folders.pages / "totality" / "em" / "d01-x01-y01.toml").read_text(encoding="utf-8"))
    assert all("$\\chi^{2}$/ndf " in c["label"] for c in page["curve"])
    other = tomllib.loads((plans[0].folders.pages / "totality" / "em" / "d02-x01-y01.toml").read_text(encoding="utf-8"))
    assert "ndf" not in other["curve"][0]["label"] and "$\\chi^{2}$/ndf " in other["curve"][1]["label"]
    painted(errand, configuration, plans, said.append, stats=False)       # the plot stage alone measures nothing
    table.unlink()
    painted(errand, configuration, plans, said.append, stats=False)
    assert not table.exists()


def test_a_view_figure_is_its_stat_sets_view_copied(stage):
    """Round 50 P1.3 (I4): class = "view": the view folder of the stat set its plot set reads, copied byte for byte into
    the plot set's folder under the figure's name, never drawn again; a view the set has not drawn fails, said."""
    errand, configuration, plans = stage
    figures = {**errand.plot["figures"], "board": {"class": "view", "view": "leaderboard"}}
    viewed = replace(errand, plot={**errand.plot, "figures": figures})
    said = []
    assert measure.measure(errand, configuration, plans, said.append) == 0
    assert plot.draw(viewed, configuration, plans, said.append) == 0, said
    source = plans[0].folders.statistics / "views" / "leaderboard"
    copied = plans[0].folders.plots / "totality" / "board"
    assert sorted(p.name for p in copied.iterdir()) == sorted(p.name for p in source.iterdir()) and any(copied.iterdir())
    assert all((copied / p.name).read_bytes() == p.read_bytes() for p in source.iterdir() if p.is_file())
    assert "plot: view board (totality): all's leaderboard" in said
    missing = replace(errand, plot={**errand.plot, "figures": {**errand.plot["figures"],
                                                                "none": {"class": "view", "view": "nothing"}}})
    said.clear()
    assert plot.draw(missing, configuration, plans, said.append) == 1
    assert any(line.startswith("plot: view none (totality): stat set all has no view nothing") for line in said)


def test_a_stat_sets_tables_name_each_point_by_its_label(stage):
    """Round 50 P1.4: a stat set's rows and tables keep each point's name in `point` and name it by its label
    beside it, the labels of the quantities that vary over the set (pdf and lepton here, in their order); a row's `curve` is it."""
    import csv
    errand, configuration, plans = stage
    assert measure.measure(errand, configuration, plans, [].append) == 0
    folder = plans[0].folders.statistics / "numbers"
    with open(folder / "leaderboard.csv", encoding="utf-8", newline="") as handle:
        board = list(csv.DictReader(l for l in handle if not l.startswith("#")))
    assert list(board[0])[list(board[0]).index("point") + 1] == "label"
    labels = {r["point"]: r["label"] for r in board}
    assert labels["em_MSTW08lo"].startswith("MSTW 2008 LO") and labels["em_MSTW08lo"] != labels["ep_MSTW08lo"]
    rows = [r for r in statstable.read(folder / "statistics.csv")]
    assert {r["curve"] for r in rows if r["point"] == "em_MSTW08lo"} == {labels["em_MSTW08lo"]}


# ── V165: the plot document ─────────────────────────────────────────────────────────────────────

def test_a_run_draws_from_its_plot_document(stage):
    """The plot stage writes results/<run>/plot.toml, what the run knows and its [plot], and draws from it alone:
    the same pages as from the plans; and report.toml beside it, the default report for its sets (V209)."""
    from runner import plotdoc
    errand, configuration, plans = stage
    said = []
    assert staged(errand, configuration, plans, said.append) == 0, said
    target = plans[0].folders.results / "plot.toml"
    data = tomllib.loads(target.read_text(encoding="utf-8"))
    assert set(data) == {"source", "axes", "quantities", "members", "plot"}
    assert sorted(data["members"]) == sorted(p.point.name for p in plans) and all(m["complete"] for m in data["members"].values())
    assert data["members"]["em_MSTW08lo"]["yoda"].startswith("points/em_MSTW08lo/")
    assert data["axes"]["plot_points"] == ["lepton"] and data["quantities"]["pdf"]["points"] == [   # V172: as a run TOML's
        {"tag": "MSTW08lo", "value": "LHAPDF6:MSTW2008lo68cl", "label": "MSTW 2008 LO"},
        {"tag": "NNPDF23lo", "value": "LHAPDF6:NNPDF23_lo_as_0130_qed", "label": "NNPDF 2.3 LO"}]
    assert data["plot"]["data"]["file"] == errand.plot["data"]["file"] and data["source"]["configuration"] == configuration.key
    assert len(list((plans[0].folders.plots / "totality").rglob("*.png"))) == 34
    doc, kept, members = plotdoc.load(target)
    assert [m.point.name for m in members] == [p.point.name for p in plans] and kept.plot_points == ["lepton"]
    assert [p.document for p in plot_pages.pages(doc, kept, members)] == [p.document for p in plot_pages.pages(errand, configuration, plans)]
    recipe = tomllib.loads(target.with_name("report.toml").read_text(encoding="utf-8"))
    given, standings, marginals, pages = recipe["report"]["section"]                         # V218: what was run first
    assert [s["title"] for s in (given, standings, marginals, pages)] == ["Tools", "Leaderboard", "Marginals", "Pages: totality"]
    assert standings["set"] == "all" and pages["set"] == "totality" and given["tools"] == ["*"]   # V210; the leaderboard a stat set's (V549)
    assert marginals["stats"] == ["marginals"] and marginals["set"] == "all"                    # round 50 P2.2
    assert all(s["optional"] for s in (standings, marginals, pages, given))


def test_the_document_keeps_its_plot_and_says_when_the_config_differs(stage):
    """What the user chose is written once and kept: a hand edit is drawn, and a run with another [plot] says so."""
    from runner import plotdoc
    errand, configuration, plans = stage
    staged(errand, configuration, plans, lambda line: None)
    target = plans[0].folders.results / "plot.toml"
    plotdoc.write_chosen(target, {**plotdoc.load(target)[0].plot, "titles": {"top_center": "mine"}}, {})
    said = []
    assert staged(errand, configuration, plans, said.append) == 0
    assert any("differs from" in line and "--keep style" in line for line in said), said
    page = tomllib.loads((plans[0].folders.pages / "totality" / "em" / "d02-x01-y01.toml").read_text(encoding="utf-8"))
    assert page["page"]["titles"]["top_center"] == "mine" and tomllib.loads(target.read_text(encoding="utf-8"))["plot"]["titles"] == {"top_center": "mine"}


def test_a_folder_copied_away_draws_from_its_document(stage, scratch):
    """<run>/ alone redraws: its plot.toml and points/, no records/ beside it (complete as the document says)."""
    from runner import plotdoc
    errand, configuration, plans = stage
    staged(errand, configuration, plans, lambda line: None)
    away = scratch / "away" / "01"
    shutil.copytree(plans[0].folders.results, away)
    shutil.rmtree(away / "plots")
    doc, kept, members = plotdoc.load(away / "plot.toml")
    assert plot_data.drawable(members)[0] == members and not members[0].folders.record.exists()
    assert painted(doc, kept, members, lambda line: None) == 0
    assert (away / "plots" / "totality" / "em" / "d01-x01-y01.png").is_file()
    assert (away / "statistics" / "numbers" / "statistics.csv").is_file()


def test_a_document_holds_totality_and_draws_the_sets_it_picks(stage):
    """V167: a run's document holds the totality set (here plot_points' pages, the pdf curves) before the config's
    sets; [plot].draw (from [errand].draw) or --sets picks which are drawn."""
    from runner import plotdoc
    errand, configuration, plans = stage
    shown = replace(errand, plot={**errand.plot, "sets": [BY_PDF]})
    assert staged(shown, replace(configuration, draw=["by_pdf"]), plans, lambda line: None) == 0
    target = plans[0].folders.results / "plot.toml"
    data = tomllib.loads(target.read_text(encoding="utf-8"))
    assert list(data["plot"]["sets"]) == ["totality", "by_pdf"] and data["plot"]["draw"] == ["by_pdf"]
    assert data["plot"]["sets"]["totality"] == {"pages": {"lepton": "all"}, "curves": {"pdf": "all"}}
    plots = plans[0].folders.plots
    assert (plots / "by_pdf").is_dir() and not (plots / "totality").exists()
    doc, kept, members = plotdoc.load(target)
    doc.plot = {**doc.plot, "draw": ["totality"]}
    assert painted(doc, kept, members, lambda line: None) == 0
    assert len(list((plots / "totality").rglob("*.png"))) == 34 and (plots / "by_pdf").is_dir()   # left as it was
    doc.plot = {**doc.plot, "draw": ["nope"]}
    with pytest.raises(plot.HeimdallError, match="names 'nope', which is no set"):
        plot_checks.check_figures(doc, kept)


# ── V168: statistics, linked to a drawing or alone ───────────────────────────────────────────────

@pytest.mark.report
def test_statistics_alone_draw_no_page(stage):
    """The stats stage alone: the store measured, `all` into statistics/all/; no page drawn, no page document
    written (round 42 P3.3: the stats stage reads no page)."""
    import csv
    errand, configuration, plans = stage
    said = []
    assert staged(errand, configuration, plans, said.append, names=("stats",)) == 0, said
    numbers = plans[0].folders.statistics / "numbers"
    rows = list(csv.DictReader(open(numbers / "statistics.csv", encoding="utf-8")))
    assert len(rows) == 4 and any(line.startswith("stats: statistics of 4 row(s)") for line in said)
    assert not plans[0].folders.plots.exists()
    assert not (plans[0].folders.pages / "stats" / "totality").exists() and not (plans[0].folders.pages / "totality").exists()
    assert (plans[0].folders.cache / "measures" / "stamps.json").is_file()


def test_the_stats_stage_measures_with_the_engine(stage):
    """Round 23 P2.5, round 42 P3.3: each row is the store's entry, and the entry is the engine's measure of the point's
    curve against its data through the lens (plot.engine.measure)."""
    from plot.engine import load
    from plot.engine.measure import measure as measured_by
    from runner import measures
    from stats.lens import Lens
    errand, configuration, plans = stage
    said = []
    assert staged(errand, configuration, plans, said.append, names=("stats",)) == 0, said
    rows = statstable.read(plans[0].folders.statistics / "numbers" / "statistics.csv")
    lens = Lens.of(errand.stats, errand.plot)
    run = measures.Run({}, plans[0].folders.cache)
    reader = load.Reader()
    data = load.series(reader, LEGACY / "ydmrg" / "photo_eic_data.yoda", "/REF/photo_eic/d01-x01-y01", data=True)
    for row in rows:
        entry = measures.read(run, lens, row["point"])["photo_eic/d01-x01-y01"]
        assert (row["chi2"], row["area"], row["bins"]) == (entry["chi2"], entry["area"], entry["bins"])
        yoda = next(p for p in plans if p.point.name == row["point"])
        curve = load.series(reader, plot_data.yoda_of(yoda), "/photo_eic/d01-x01-y01", raw="/RAW/photo_eic/d01-x01-y01")
        assert measured_by(curve, data, lens).chi2 == entry["chi2"]


def test_a_stats_table_measures_otherwise_than_the_pages_draw(stage):
    """[stats] normalise = "area" and reference = "curves": the drawn pages as [plot] says; the numbers of shapes,
    each observable against the set's first point (a page's first curve before, V168), from the store."""
    import csv
    errand, configuration, plans = stage
    shown = replace(errand, stats={"normalise": "area", "reference": "curves", "objects": ["d01-*", "d02-*"]})
    said = []
    assert staged(shown, configuration, plans, said.append) == 0, said
    page = tomllib.loads((plans[0].folders.pages / "totality" / "em" / "d01-x01-y01.toml").read_text(encoding="utf-8"))
    assert page["page"]["normalise"] is False and "data" in page                 # the drawn page: [plot]'s
    rows = list(csv.DictReader(open(plans[0].folders.statistics / "numbers" / "statistics.csv", encoding="utf-8")))
    assert {r["page"].rsplit("/", 1)[-1] for r in rows} == {"d01-x01-y01", "d02-x01-y01"}
    first = rows[0]["reference"]
    assert first not in ("", "ensemble") and all(r["reference"] == first for r in rows)   # one point, each observable
    assert all(abs(float(r["area"]) - 1) < 1e-6 for r in rows if r["area"])
    assert rows and all(r["yield_sign"] in ("", "nan") for r in rows)          # normalised: a yield is not a cross-section
    assert len(list((plans[0].folders.plots / "totality").rglob("*.png"))) == 34


def test_the_plot_stage_measures_nothing_and_the_stats_stage_touches_no_page(stage):
    """The plot stage draws and writes no statistics/; the stats stage then measures and leaves every page as drawn."""
    import hashlib
    errand, configuration, plans = stage
    assert staged(errand, configuration, plans, lambda line: None, names=("plot",)) == 0
    assert not plans[0].folders.statistics.exists()
    plots = plans[0].folders.plots

    def sums():
        return {str(f.relative_to(plots)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(plots.rglob("*"))
                if f.is_file()}
    before = sums()
    assert staged(errand, configuration, plans, lambda line: None, names=("stats",)) == 0
    assert (plans[0].folders.statistics / "numbers" / "statistics.csv").is_file() and sums() == before


def test_heimdall_stats_measures_a_runs_document(stage, capsys):
    """`heimdall u-res stats RUN`: the stats stage of its document, no page drawn; --plan says each set, kept or measured."""
    from runner import cli_parse, cli_plot
    errand, configuration, plans = stage
    staged(errand, configuration, plans, lambda line: None, names=())
    assert not plans[0].folders.statistics.exists()
    folder = str(plans[0].folders.results)
    assert cli_plot.cmd_stats(cli_parse.parse(["stats", folder, "--plan"])) == 0
    assert "set all: 4 point(s), lens drawn (0 of 4 point(s) measured): measured (never measured)" in capsys.readouterr().out
    assert cli_plot.cmd_stats(cli_parse.parse(["stats", folder])) == 0
    assert "stats: statistics of 4 row(s), 1 set(s)" in capsys.readouterr().out    # 4 points × d01, the one with data (K6)
    assert (plans[0].folders.statistics / "numbers" / "statistics.csv").is_file() and not plans[0].folders.plots.exists()
    assert cli_plot.cmd_stats(cli_parse.parse(["stats", folder, "--plan"])) == 0
    assert "set all: 4 point(s), lens drawn (4 of 4 point(s) measured): kept (measured " in capsys.readouterr().out
    assert cli_plot.cmd_stats(cli_parse.parse(["stats", folder, "--plan", "--redraw"])) == 0
    assert ": drawn again (--redraw)" in capsys.readouterr().out                            # round 41 P5.3
    assert cli_plot.cmd_stats(cli_parse.parse(["stats", folder])) == 0
    assert "unchanged since" in capsys.readouterr().out


@pytest.mark.report
def test_a_set_whose_inputs_are_unchanged_is_kept_and_restat_measures_it(stage, capsys):
    """A drawing again after a title alone changed: Paint's numbers are the same, so the set's statistics/ is kept
    byte for byte, and one line says since when; a member's YODA changed measures it again, and so does --restat
    (with the stats stage alone too), whatever its stamp says."""
    import hashlib
    from runner import plotdoc
    errand, configuration, plans = stage
    assert staged(errand, configuration, plans, lambda line: None) == 0
    numbers, target = plans[0].folders.statistics, plans[0].folders.results / "plot.toml"

    def sums():
        return {str(f.relative_to(numbers)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(numbers.rglob("*"))
                if f.is_file()}

    def heimdall_plot(**flags) -> str:
        capsys.readouterr()
        given = {"stages": "plot,stats", "restat": False, **flags}
        args = cli_parse.parse(["plot", str(plans[0].folders.results), "--stages", given["stages"],
                          *(["--restat"] if given["restat"] else [])])
        assert cli_plot.cmd_plot(args) == 0
        return capsys.readouterr().out

    before = sums()
    assert {"numbers/statistics.csv", f"numbers/{statstable.STAMP}", "summary.html"} <= set(before)
    plotdoc.write_chosen(target, {**plotdoc.load(target)[0].plot, "titles": {"top_center": "a title alone"}}, {})
    out = heimdall_plot()
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime((numbers / "numbers" / statstable.STAMP).stat().st_mtime))
    assert f"stats: all: unchanged since {when}: kept" in out and "stats: statistics of" not in out
    assert sums() == before                                                   # kept byte for byte
    page = tomllib.loads((plans[0].folders.pages / "totality" / "em" / "d01-x01-y01.toml").read_text(encoding="utf-8"))
    assert page["page"]["titles"]["top_center"] == "a title alone"                            # the pages drawn as asked
    for forced in ({"restat": True}, {"stages": "stats", "restat": True}):
        out = heimdall_plot(**forced)
        assert "stats: statistics of" in out and "unchanged since" not in out, forced
    other = "mini_27x920_ep_NNLO.yoda" if "MSTW" in plans[0].point.name else "mini_27x920_ep_MSTW.yoda"
    shutil.copy(LEGACY / other, plot_data.yoda_of(plans[0]))                      # a member's numbers changed
    stamp = (numbers / "numbers" / statstable.STAMP).read_text(encoding="utf-8")
    out = heimdall_plot()
    assert "stats: statistics of" in out and "unchanged since" not in out
    assert (numbers / "numbers" / statstable.STAMP).read_text(encoding="utf-8") != stamp


@pytest.mark.report
def test_a_sets_bars_of_before_round_50_are_removed_and_said(stage, capsys):
    """Round 50 P2.1: the per-page bar graphs are gone; a set's bars/ of before is removed by its next measuring,
    said once, its numbers kept (the strata view draws a set's spread over its strata)."""
    from runner import cli_parse, cli_plot
    errand, configuration, plans = stage
    staged(errand, configuration, plans, lambda line: None, names=())
    folder, numbers = str(plans[0].folders.results), plans[0].folders.statistics / "numbers"
    assert cli_plot.cmd_stats(cli_parse.parse(["stats", folder])) == 0
    assert not (numbers / "bars").exists()
    (numbers / "bars").mkdir()
    (numbers / "bars" / "old.png").write_bytes(b"old")
    table = (numbers / "statistics.csv").stat().st_mtime_ns
    capsys.readouterr()
    assert cli_plot.cmd_stats(cli_parse.parse(["stats", folder])) == 0
    out = capsys.readouterr().out
    assert "stats: all: bars/ removed: a set's spread over its strata is the strata view" in out
    assert not (numbers / "bars").exists() and (numbers / "statistics.csv").stat().st_mtime_ns == table


@pytest.mark.report
def test_a_torn_statistics_pair_is_measured_again(stage, capsys, monkeypatch, scratch):
    """V444: a measuring stopped between a set's files (here its csv's writer raises once the sidecar is written)
    leaves no stamp, so the next drawing measures the set again, never "unchanged: kept" over a torn pair. The set's
    folder is a link, which plot._clear leaves in place (V164: it removes only a real folder under results/), so the
    stamp is taken out by measure itself, not by the clearing."""
    from stats import table
    errand, configuration, plans = stage
    assert staged(errand, configuration, plans, lambda line: None) == 0
    numbers = plans[0].folders.statistics
    elsewhere = scratch / "linked-totality"
    shutil.move(numbers / "numbers", elsewhere)                       # round 53: all's numbers/ the linked folder
    (numbers / "numbers").symlink_to(elsewhere)
    real = table.write_statistics

    def torn(todo, target, *args, **kwargs):
        real(todo, target, *args, **kwargs)
        raise OSError(28, "No space left on device", str(target))      # a kill between the pair's files

    monkeypatch.setattr(statstable, "write_statistics", torn)
    args = cli_parse.parse(["plot", str(plans[0].folders.results), "--stages", "plot,stats", "--restat"])
    with pytest.raises(OSError):
        cli_plot.cmd_plot(args)
    assert not (elsewhere / statstable.STAMP).exists()                  # out before the set's files were written
    monkeypatch.setattr(statstable, "write_statistics", real)
    capsys.readouterr()
    assert cli_plot.cmd_plot(cli_parse.parse(["plot", str(plans[0].folders.results), "--stages", "plot,stats"])) == 0
    out = capsys.readouterr().out
    assert "stats: statistics of" in out and "unchanged since" not in out
    assert (elsewhere / statstable.STAMP).is_file()                     # in last


def test_plot_alone_draws_every_page_and_leaves_statistics_byte_for_byte(stage, capsys):
    """`heimdall plot RUN` (the plot stage alone) after a drawing that measured: every page drawn again, statistics/ as it was, a
    legend.metric page still holding its number (Paint's ranges pass), and a line saying how old the numbers are."""
    import hashlib
    from runner import cli, cli_parse, cli_plot
    errand, configuration, plans = stage
    shown = replace(errand, plot={**errand.plot, "legend": {"metric": "chi2_ndf"}})
    assert staged(shown, configuration, plans, lambda line: None) == 0
    numbers = plans[0].folders.statistics

    def sums():
        return {str(f.relative_to(numbers)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(numbers.rglob("*"))
                if f.is_file()}
    before = sums()
    assert any(k.endswith("statistics.csv") for k in before)
    pages = sorted((plans[0].folders.plots / "totality").rglob("*.png"))
    for png in pages:
        png.unlink()
    capsys.readouterr()
    args = cli_parse.parse(["plot", str(plans[0].folders.results)])
    assert cli_plot.cmd_plot(args) == 0
    out = capsys.readouterr().out
    assert sums() == before                                                   # nothing measured, nothing cleared
    assert sorted((plans[0].folders.plots / "totality").rglob("*.png")) == pages   # every page drawn
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime((numbers / "numbers" / "statistics.csv").stat().st_mtime))
    assert f"stats: kept as measured {when} (heimdall u-res stats measures again)" in out and "stats: statistics of" not in out
    page = tomllib.loads((plans[0].folders.pages / "totality" / "em" / "d01-x01-y01.toml").read_text(encoding="utf-8"))
    assert all("$\\chi^{2}$/ndf " in c["label"] for c in page["curve"])        # the legend's number, as before
    args.restat = True
    with pytest.raises(cli.HeimdallError, match="this job's stages have no stats"):
        cli_plot.cmd_plot(args)


def test_presets_false_and_no_stats_measures_nothing_and_leaves_statistics_byte_for_byte(stage):
    """`presets = false` and no [stats]: the pages drawn, nothing measured, no statistics/ written, and one a drawing
    made before left as it was. With the default preset its [stats] is the preset's, not the config's own: the
    numbers come from the drawing, in no pass of their own."""
    import hashlib
    from runner import plotdoc
    errand, configuration, plans = stage
    bare = replace(errand, presets=[])
    said = []
    assert staged(bare, configuration, plans, said.append) == 0, said
    assert measure.NOTHING_MEASURED in said and not plans[0].folders.statistics.exists()
    assert len(list((plans[0].folders.plots / "totality").rglob("*.png"))) == 34
    doc = plotdoc.load(plans[0].folders.results / plotdoc.FILE)[0]
    assert doc.source["presets"] is False and doc.stats == {}

    assert staged(errand, configuration, plans, lambda line: None) == 0
    doc = plotdoc.load(plans[0].folders.results / plotdoc.FILE)[0]
    assert doc.stats["metrics"] and set(doc.stats) <= plot._preset_given(doc, "stats")     # all a preset's
    numbers = plans[0].folders.statistics

    def sums():
        return {str(f.relative_to(numbers)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(numbers.rglob("*"))
                if f.is_file()}
    before = sums()
    assert any(k.endswith("statistics.csv") for k in before)
    said = []
    assert staged(bare, configuration, plans, said.append) == 0, said
    assert measure.NOTHING_MEASURED in said and sums() == before


# ── V169: the runs of a run TOML together ───────────────────────────────────────────────────────

def test_the_runs_of_a_run_toml_draw_together(stage):
    """[plot.across]: results/<P>/<name>/plot.toml, the runs' members together with @events, @run and
    @configuration; a set by event count draws each run's points on one page, and the stat set `all` measures them."""
    from runner import plotdoc
    errand, configuration, plans = stage
    two = replace(configuration, key="two", folder="Second", events=20)
    errand.configurations["two"] = two
    others = completed(errand, two)
    plotdoc.across_path(errand.assignment, errand.name).unlink(missing_ok=True)
    across = {"by_events": {"pages": {"lepton": "all"}, "curves": {"@events": "all", "pdf": "NNPDF23lo"}}}
    shown = replace(errand, plot={**errand.plot, "across": across})
    for conf, members in ((configuration, plans), (two, others)):
        assert staged(shown, conf, members, lambda line: None) == 0
    assert "across" not in tomllib.loads((plans[0].folders.results / "plot.toml").read_text(encoding="utf-8"))["plot"]
    target, written = plotdoc.write_across(shown)
    assert written and target == plans[0].folders.results.parent / "plot.toml"
    doc, kept, members = plotdoc.load(target)
    assert doc.quantities["@events"].tags == ["10", "20"] and doc.quantities["@run"].tags == ["Second", "one"]
    assert {m.point.name for m in members} == {f"{f}__{p.point.name}" for f, ps in (("one", plans), ("Second", others)) for p in ps}
    assert painted(doc, kept, members, lambda line: None) == 0
    page = tomllib.loads((members[0].folders.pages / "by_events" / "em" / "d01-x01-y01.toml").read_text(encoding="utf-8"))
    assert [c["label"] for c in page["curve"]] == ["10 events", "20 events"]
    assert (plans[0].folders.results.parent / "plots" / "by_events" / "em" / "d01-x01-y01.png").is_file()
    statistics = plans[0].folders.results.parent / "statistics"            # a stat set is measured, not a plot set (V549)
    assert (statistics / "numbers" / "statistics.csv").is_file() and not (statistics / "by_events").exists()


def test_the_runs_together_by_their_marks(stage):
    """V224: a run marked, @mark pages a set that does not name it and labels the curves of one that does; the mark
    cleared, the page documents are byte for byte those of the runs never marked."""
    import hashlib
    from runner import plotdoc
    errand, configuration, plans = stage
    two = replace(configuration, key="two", folder="Second", events=20)
    errand.configurations["two"] = two
    others = completed(errand, two)
    plotdoc.across_path(errand.assignment, errand.name).unlink(missing_ok=True)
    shown = replace(errand, plot={**errand.plot, "across": {"plain": {"curves": {"pdf": "all"}}}})
    for conf, members in ((configuration, plans), (two, others)):
        assert staged(shown, conf, members, lambda line: None) == 0
    target, _ = plotdoc.write_across(shown)
    second = others[0].folders.results / plotdoc.FILE

    def drawn() -> dict[str, str]:
        doc, kept, members = plotdoc.load(target)
        assert plot.draw(doc, kept, members, lambda line: None) == 0          # the drawing's documents: no stats stage
        pages = members[0].folders.pages
        return {str(p.relative_to(pages)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(pages.rglob("*.toml"))}

    never = drawn()
    assert "plain/em_10/d01-x01-y01.toml" in never
    plotdoc.write_mark(second, "nlo")
    marked = drawn()
    assert "plain/em_10_unmarked/d01-x01-y01.toml" in marked and "plain/em_20_nlo/d01-x01-y01.toml" in marked
    by_mark = {"by_mark": {"pages": {"lepton": "all"}, "curves": {"@mark": "all", "@events": "all", "pdf": "NNPDF23lo"}}}
    plotdoc.write_chosen(target, {**plotdoc.load(target)[0].plot, "sets": by_mark}, {})
    doc, kept, members = plotdoc.load(target)
    assert painted(doc, kept, members, lambda line: None) == 0
    page = tomllib.loads((members[0].folders.pages / "by_mark" / "em" / "d01-x01-y01.toml").read_text(encoding="utf-8"))
    assert [c["label"] for c in page["curve"]] == ["nlo, 20 events", "unmarked, 10 events"]      # in folder order
    plotdoc.write_mark(second, None)
    plotdoc.write_chosen(target, {**doc.plot, "sets": shown.plot["across"]}, {})
    assert drawn() == never                                  # nothing left of the marked pages either


def test_plot_looks_give_a_value_its_look_by_tag(stage, scratch):
    """[plot.looks.<quantity>] (V171): a value's look on every page, by tag; a tag no point has is unused; a set's
    automatic look leaves the axis alone; a bad look is refused when the file is read."""
    from runner.errors import HeimdallError
    errand, configuration, plans = stage
    looks = {"pdf": {"MSTW08lo": "#111111", "NNPDF23lo": {"colour": "#222222", "line": "dashed"}, "gone": "#333333"}}
    made = plot_pages.pages(replace(errand, plot={**errand.plot, "looks": looks}), configuration, plans)
    page = next(p for p in made if p.rel == "em/d02-x01-y01")
    assert [c["style"] for c in page.document["curve"]] == [{"colour": "#111111"}, {"colour": "#222222", "line": "dashed"}]
    two = {"name": "both", "curves": {"lepton": "all", "pdf": "all"}}
    made = plot_pages.pages(replace(errand, plot={**errand.plot, "looks": looks, "sets": [two]}), configuration, plans)
    page = next(p for p in made if p.rel == "d02-x01-y01")
    assert {c["style"]["colour"] for c in page.document["curve"]} == {"#111111", "#222222"}       # no automatic colour
    with pytest.raises(HeimdallError, match="style line = 'wavy' is not one"):
        parse(raw(plot={"looks": {"pdf": {"MSTW08lo": {"line": "wavy"}}}}), scratch)



@pytest.mark.report
def test_a_summary_pdflatex_cannot_set_fails_its_set_and_keeps_its_numbers(stage, monkeypatch):
    """R9: pdflatex failing on a set's summary is said with its first TeX error and its log, the set is not stamped,
    the drawing's exit is 1, and the set's numbers and summary.html are kept."""
    errand, configuration, plans = stage
    from documents import tex as dtex
    lines, real = [], dtex.project

    def broken(*a, **k):                                     # the engine's project, its main.tex past what TeX knows
        files = real(*a, **k)
        return {**files, "main.tex": files["main.tex"].replace("\\end{document}", "\\nosuchmacro\n\\end{document}")}
    monkeypatch.setattr(dtex, "project", broken)
    shown = replace(errand, ranking={"metrics": ["chi2_ndf"]}, plot={**errand.plot, "output": {**errand.plot["output"], "formats": ["png"]}})
    assert painted(shown, configuration, plans, lines.append) == 1
    numbers = plans[0].folders.statistics / "numbers"                  # round 53: the summary beside numbers/
    said = [line for line in lines if "summary.pdf failed" in line]
    assert said and said[0].startswith("stats: all: summary.pdf failed: ! Undefined control sequence. (l.") and "(log: " in said[0]
    log = Path(said[0].rpartition("(log: ")[2].rstrip(")"))
    assert log.is_file() and log.with_suffix(".tex").is_file()
    assert log.parent.parts[-3:] == ("stats", "all", "summary")              # the set's working folder, in the Run's cache
    assert (numbers / "statistics.csv").is_file() and (numbers.parent / "summary.html").is_file()
    assert not (numbers / statstable.STAMP).exists() and not (numbers.parent / "summary").exists()

def streams(pdf: Path) -> list[bytes]:
    """A PDF's bytes and each of its Flate streams inflated: pdflatex packs its link annotations into object streams."""
    import re
    import zlib
    data, parts = pdf.read_bytes(), []
    for raw in re.findall(rb"stream\r?\n(.*?)\r?\nendstream", pdf.read_bytes(), re.S):
        try:
            parts.append(zlib.decompress(raw))
        except zlib.error:
            pass
    return [data, *parts]

@pytest.mark.report
def test_the_summary_is_scored_by_category(stage):
    """V174, V196: statistics/<set>/summary.pdf, every page A4 portrait: the leaderboard (loss, worst page, veto, a column a
    category), then a section per category with a metric on: its ranking, then each metric's ranking, page cells against
    curves and table (a row per point, a column per object in natural order, then the mean; the reference "ref"); each item
    names its notes. A table wider than the page is cut into column blocks, the mean on the last. V197: a table in curve
    order groups its rows under their cells' bands; the facts, contents and notes up front. V199: summary.html beside it.
    A head to head only for the pages `[ranking].head_to_head` names."""
    import re
    from runner import plugins
    from stats import metrics, ranking
    errand, configuration, plans = stage
    names = ["chi2_ndf", "log_yield_ratio", "log_dev_shrunk", "tilt", "peak_pull2", "yield_weighted_abs_dev", "yield_ratio",
             "mean_bin_ratio", "mean_abs_ratio_dev"]
    scored = {"metrics": names, "veto_loss": 5.0, "head_to_head": "photo_eic/d01-x01-y01", "detail": True}
    shown = replace(errand, ranking=scored, plot={**errand.plot, "output": {**errand.plot["output"], "formats": ["pdf", "png"]}})
    assert painted(shown, configuration, plans, lambda line: None) == 0
    numbers = plans[0].folders.statistics / "numbers"                  # round 53: the summary beside numbers/
    info = subprocess.run(["pdfinfo", "-f", "1", "-l", "999", str(numbers.parent / "summary.pdf")], capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout
    count = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))
    sizes = re.findall(r"^Page\s+\d+ size:\s+([\d.]+) x ([\d.]+) pts", info, re.M)
    assert len(sizes) == count and {(float(w), float(h)) for w, h in sizes} == {(595.276, 841.89)}   # A4, every page
    assert len(list((numbers.parent / "summary").glob("summary_*.png"))) == count
    assert re.search(r"<h3>(<span class=n>[^<]*</span> )?Head to head</h3>",                # V199: the same, a page; round 43:
                     (numbers.parent / "summary.html").read_text(encoding="utf-8"))           # the tree's numbered sections
    side = json.loads((numbers / "statistics.json").read_text(encoding="utf-8"))
    assert side["ranking"] == scored and set(names) <= set(side["columns"])        # the table says how it was scored
    drawer = plugins.load(plot.heimdall_root() / "framework" / "plot" / "figures" / "summary.py", "summary")
    st = ranking.settings_of(scored)
    rows = statstable.read(numbers / "statistics.csv")                         # the set's rows: a point and an observable each
    assert any(math.isfinite(r["peak_pull2"]) for r in rows)                          # Paint measured the bins they come from
    document = drawer.summary_model(rows, statstable.heading_of(numbers), ranking.rank(drawer.rows_of(rows), st))
    text = subprocess.run(["pdftotext", "-layout", str(numbers.parent / "summary.pdf"), "-"], capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout                     # not the locale's: a run may leave it ASCII                                   # set by pdflatex: its text is text
    letters = lambda s: re.sub(r"[^A-Za-z]", "", s)                                 # math comes back as its glyphs
    assert all(letters(section.title.split(",")[0]) in letters(text) for section in document.sections)
    assert f"page 1 of {count}" in text and any(b"/Subtype/Link" in part.replace(b" ", b"") for part in streams(numbers.parent / "summary.pdf"))
    assert document.heading.endswith(" · all")
    assert document.facts[0].startswith("4 points, each a run of the generator with one choice of settings. ") \
        and "1 observable (objects)" in document.facts[0]                     # V197: up front; d01 alone has data (K6)
    sections = {s.key: s for s in document.sections}
    assert [k for k in sections if not k in names] == ["leaderboard", "wrong", "category-compatibility", "category-normalisation",
                                                       "category-accuracy", "category-defects", "head-to-head"]
    # no trend: tilt needs three bins, and d01, the one observable with data, compares two (K6: no curve is a reference)
    measured = [n for n in names if n != "tilt"]
    items = {item.key: item for s in document.sections for item in s.items}
    assert [i.key for i in sections["category-compatibility"].items] == [
        "category-compatibility-asks", "category-compatibility-ranking", "category-compatibility-ranking-made"]
    assert list(sections).index("chi2_ndf") == list(sections).index("category-compatibility") + 1      # its detail after it
    assert [i.key for i in sections["chi2_ndf"].items] == ["chi2_ndf-ranking", "chi2_ndf-ranking-made", "chi2_ndf",
                                                           "chi2_ndf-made"]   # no cells against curves: a set has no cell

    def notes(item):
        return " ".join(document.notes[k] for k in item.notes)
    for key in measured:
        assert metrics.describe(key, st.thresholds.get(key)) in notes(items[key])
    assert "Compared bins" in notes(items["chi2_ndf"])

    table = items["chi2_ndf"]
    assert table.headers == ["d01", "median"]                                  # a column an observable, then the engine's value
    assert len(table.rows) == 4 and not any(r.band for r in table.rows)        # a row a point; no cell, no band
    for key in measured:                                   # every block fits the page; the mean on the last
        lines = drawer.typeset.table(items[key], {}, drawer.document.Scale(look.resolve("stats")), drawer.layout.tex,
                                   drawer.typeset.TEXT_W)
        specs = [[float(w) for w in re.findall(r"p\{([\d.]+)bp\}", line)] for line in lines if line.startswith(r"\begin{hdTable}")]
        assert sum(len(spec) - 1 for spec in specs) == 2                          # the label column, then the data's
        assert all(sum(w + 2 * drawer.typeset.PAD for w in spec) <= drawer.typeset.TEXT_W for spec in specs)
        assert [line for line in lines if line.startswith(" & ")][-1].endswith(r"\textbf{median}\\")

    scores = ranking.rank(drawer.rows_of(rows), st)                                # the standings are the engine's
    assert [p.n_pages for p in scores.points] == [1, 1, 1, 1]                   # only d01 has data: one page each
    standings = items["leaderboard"]
    assert scores.flat and not any(r.band and r.label in ("em", "ep") for r in standings.rows)   # d01 against the same data: one order
    assert standings.headers[:4] == ["rank", "loss ↓0", "worst page (highest loss)", "its loss ↓0"]
    shown_rows = [r for r in standings.rows if not r.band]
    assert [r.cells[1].text for r in shown_rows] == [drawer.shown_value(p.loss) for p in scores.points]
    assert [r.cells[0].text for r in shown_rows] == [str(p.rank) if p.rank else "" for p in scores.points]
    for key in measured:
        shown = items[f"{key}-ranking"]
        ratio = key in ("yield_ratio", "mean_bin_ratio")
        have = {r["point"] for r in rows if not r["is_reference"] and math.isfinite(r[key])}
        assert len(shown.values) == len(have) >= 2                            # a point with no number is left out
        assert shown.values == sorted(shown.values, key=lambda m: abs(math.log10(m)) if ratio else m)
        assert all(re.search(r"  \(\d+\)$", n) for n in shown.names)         # the pages it was compared on, in brackets
        assert "the engine's value, the median" in notes(shown)
        assert shown.base == (1.0 if ratio else 0.0)
    match, _ = sections["head-to-head"].items                                   # the one observable asked, and its "Made by"
    labels = {"em_MSTW08lo": "MSTW 2008 LO, em", "em_NNPDF23lo": "NNPDF 2.3 LO, em",                # round 50: by their labels
              "ep_MSTW08lo": "MSTW 2008 LO, ep", "ep_NNPDF23lo": "NNPDF 2.3 LO, ep"}
    assert match.headers == [labels[p.point.name] for p in plans] + ["loss ↓0"] and match.title.endswith("photo_eic/d01-x01-y01")
    assert float(match.rows[0].cells[1].text) == pytest.approx(-float(match.rows[1].cells[0].text))


@pytest.mark.parametrize("where", ["out-right", "out-left", "out-top", "out-bottom"])
@pytest.mark.filterwarnings("ignore:This process .* is multi-threaded:DeprecationWarning")   # an earlier test's fsspec
def test_a_legend_outside_the_frame_and_a_gap_above_the_ratio(stage, where):                  # thread; mpl forks per page
    """V185: legend.position out-right, out-left, out-top, out-bottom, and ratio.gap (points between the frames):
    mpl draws them (its page grows)."""
    from runner.errors import HeimdallError
    errand, configuration, plans = stage
    styled = replace(errand, plot={**errand.plot, "legend": {"position": where}, "ratio": {**errand.plot["ratio"], "gap": 6.0}})
    plot_checks.validate(styled)
    assert painted(styled, configuration, plans, lambda line: None) == 0
    pages = plans[0].folders.plots / "totality"
    assert (pages / "em" / "d01-x01-y01.png").is_file()
    with pytest.raises(HeimdallError, match="must be one of"):
        plot_style.check_style({"legend": {"position": "out-middle"}}, "[plot]")


# ── a curve's fill ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.filterwarnings("ignore:This process .* is multi-threaded:DeprecationWarning")   # mpl forks per page
def test_a_fill_is_drawn_and_changes_no_statistic(stage):
    """A fill is a look: every page drawn with curves.fill = "axis" and one value's own fill; the numbers the engine
    measured, and the set's statistics, are what they were without it, byte for byte."""
    import hashlib
    errand, configuration, plans = stage
    numbers = plans[0].folders.statistics / "numbers"

    def measured() -> dict:
        found = [*numbers.glob("statistics.*"), *plans[0].folders.pages.rglob("*.stats.json")]
        return {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in found}

    assert painted(errand, configuration, plans, lambda line: None) == 0
    plain = measured()
    assert any(k.endswith(".stats.json") for k in plain) and any(k.endswith("statistics.csv") for k in plain)
    filled = replace(errand, plot={**errand.plot, "curves": {**errand.plot["curves"], "fill": "axis"}})
    filled.quantities["pdf"].styles = [{"fill": "axis", "fill_colour": "#99c2e0", "fill_alpha": 0.4}, {}]
    plot_checks.validate(filled)
    assert painted(filled, configuration, plans, lambda line: None, force=True) == 0
    document = tomllib.loads(next(plans[0].folders.pages.rglob("d01-x01-y01.toml")).read_text(encoding="utf-8"))
    assert document["style"]["curves"]["fill"] == "axis" and document["curve"][0]["style"]["fill_colour"] == "#99c2e0"
    assert measured() == plain
    pages = plans[0].folders.plots / "totality"
    assert len(list((pages / "em").glob("d*.png"))) == 17


def shaded_grey(png, level: float) -> tuple[int, int]:
    """Pixels of a grey `level` (±4, r = g = b) in the page's upper 60 % and its lower 35 %: the main frame's and the
    ratio pad's."""
    import numpy as np
    Image = pytest.importorskip("PIL.Image")
    rgb = np.asarray(Image.open(png).convert("RGB"), dtype=int)
    grey = (np.ptp(rgb, axis=2) <= 2) & (np.abs(rgb[..., 0] - level) <= 4)
    height = rgb.shape[0]
    return int(grey[:int(0.6 * height)].sum()), int(grey[int(0.65 * height):].sum())


@pytest.mark.filterwarnings("ignore:This process .* is multi-threaded:DeprecationWarning")   # mpl forks per page
def test_curves_between_shades_between_two_curves_in_both_pads(stage):
    """curves.between from one PDF's curve to the other's, grey at 0.4 (207 over white): each page's document names
    the two curves; mpl shades the main frame and the ratio pad, where nothing was that grey before."""
    errand, configuration, plans = stage
    both = errand
    assert painted(both, configuration, plans, lambda line: None) == 0
    pages = plans[0].folders.plots / "totality"
    before = shaded_grey(pages / "em" / "d02-x01-y01.png", 207)
    entry = {"from": {"pdf": "MSTW08lo"}, "to": {"pdf": "NNPDF23lo"}, "colour": "#888888", "alpha": 0.4, "label": "PDFs"}
    shaded = replace(both, plot={**both.plot, "curves": {**both.plot["curves"], "between": [entry]}})
    plot_checks.validate(shaded)
    assert painted(shaded, configuration, plans, lambda line: None) == 0
    document = tomllib.loads(next(plans[0].folders.pages.rglob("em/d02-x01-y01.toml")).read_text(encoding="utf-8"))
    assert document["fill_between"] == [{"from": 0, "to": 1, "colour": "#888888", "alpha": 0.4, "label": "PDFs"}]
    main, ratio = shaded_grey(pages / "em" / "d02-x01-y01.png", 207)
    assert main > before[0] + 200 and ratio > before[1] + 100, (before, main, ratio)
    refused = replace(both, plot={**both.plot, "curves": {**both.plot["curves"], "between": [{**entry, "from": {"pdf": "all"}}]}})
    with pytest.raises(plot.HeimdallError, match=r"em/d01-x01-y01: curves.between\[1\].from matches 2 curve\(s\) of the page"):
        plot_pages.pages(refused, configuration, plans)


# ── set-merge: a set's `merge` draws a curve of its own ────────────────────────────────────────

def test_a_merge_entry_draws_one_curve_from_the_pdfs_with_a_band(stage):
    errand, configuration, plans = stage
    errand.plot = {**errand.plot, "sets": {"both": {"pages": {"lepton": "all"}, "merge": {"pdf": "all", "label": "Both PDFs",
                                                                                          "tag": "pdfs", "band": "minmax"}}}}
    pages = [p for p in plot_pages.pages(errand, configuration, plans) if p.set == "both"]
    assert len(pages) == 2 * 17 and {p.batch for p in pages} == {"em", "ep"}
    document = tomllib.loads(next(p for p in pages if p.rel == "em/d02-x01-y01").config.read_text(encoding="utf-8"))
    (curve,) = document["curve"]
    assert curve["label"] == "Both PDFs" and curve["point"] == "em_pdfs"
    assert [b["point"] for b in curve["band"]] == ["em_pdfs__lo", "em_pdfs__hi"]
    sets = plans[0].folders.pages / "sets"
    assert (sets / "em_pdfs.yoda").is_file() and (sets / "em_pdfs__lo.yoda").is_file() and (sets / "em_pdfs.sha256").is_file()


def test_a_merged_curve_is_the_linear_mean_of_its_members_and_rebuilt_only_when_they_change(stage):
    errand, configuration, plans = stage
    errand.plot = {**errand.plot, "sets": {"both": {"pages": {"lepton": "all"}, "merge": {"pdf": "all", "tag": "pdfs"}}}}
    plot_pages.pages(errand, configuration, plans)
    target = plans[0].folders.pages / "sets" / "em_pdfs.yoda"
    first = target.stat().st_mtime_ns
    import yoda
    merged = yoda.read(str(target))["/photo_eic/d02-x01-y01"].bins()[3].val()
    mine = [yoda.read(str(plot_data.yoda_of(p)))["/photo_eic/d02-x01-y01"].bins()[3].val() for p in plans if p.point.name.startswith("em_")]
    assert merged == pytest.approx(sum(mine) / len(mine))
    plot_pages.pages(errand, configuration, plans)
    assert target.stat().st_mtime_ns == first


def test_a_set_with_a_merged_curve_and_its_band_draws(stage):
    errand, configuration, plans = stage
    errand.plot = {**errand.plot, "sets": {"both": {"pages": {"lepton": "all"}, "merge": {"pdf": "all", "label": "Both PDFs",
                                                                                          "tag": "pdfs", "band": "minmax"}}}}
    errand.plot["draw"] = ["both"]
    said: list[str] = []
    assert painted(errand, configuration, plans, said.append, stats=False) == 0, said
    drawn = sorted((plans[0].folders.plots / "both").rglob("*.png"))
    assert len(drawn) == 2 * 17 and all(p.stat().st_size > 1000 for p in drawn)


def test_how_combine_pools_the_members_statistics_as_the_merged_figure_does(stage):
    errand, configuration, plans = stage
    errand.plot = {**errand.plot, "sets": {"both": {"pages": {"lepton": "all"}, "merge": {"pdf": "all", "how": "combine", "tag": "pooled"}}}}
    pages = [p for p in plot_pages.pages(errand, configuration, plans) if p.set == "both"]
    assert len(pages) == 2 * 17
    assert (plans[0].folders.pages / "sets" / "em_pooled.yoda").is_file()


def test_a_merged_curve_is_plots_and_no_row_of_a_stat_set(stage):
    """Round 42 (V549): a merged curve is a plot set's drawing; a stat set is points, so `all` holds the Run's own points
    and no merged one, and the plot set has no statistics of its own."""
    from runner import statstable
    errand, configuration, plans = stage
    errand.plot = {**errand.plot, "sets": {"both": {"pages": {"lepton": "all"}, "merge": {"pdf": "all", "tag": "pdfs"}}}, "draw": ["both"]}
    said: list[str] = []
    assert staged(errand, configuration, plans, said.append) == 0, said
    rows = statstable.read(plans[0].folders.statistics / "numbers" / "statistics.csv")
    assert {r["point"] for r in rows} == {p.point.name for p in plans}
    assert (plans[0].folders.plots / "both").is_dir()


# ── derived axes: a set by the parts of a list-valued quantity ─────────────────────────────────

BEAMS = [{"tag": "18x275", "value": [275, 18], "label": "$E_p$ = 275 GeV"},
         {"tag": "18x100", "value": [100, 18], "label": "$E_p$ = 100 GeV"},
         {"tag": "5x275", "value": [275, 5], "label": "$E_p$ = 275 GeV"},
         {"tag": "5x100", "value": [100, 5], "label": "$E_p$ = 100 GeV"}]


def test_a_derived_set_draws_the_pages_the_explicit_sets_draw_file_for_file(scratch):
    """pages = { beam_e = "all" }, curves = { beam_p = "all" } against one explicit set a beam_e value, its curves the
    energies with it: the same page documents once the set's folder is out of their paths, and the same PNGs' pixels."""
    import hashlib
    from PIL import Image
    from runner import plotdoc
    derived = {"beam_p": {"from": "energies", "part": 0, "label": "$E_p$ = {} GeV"},
               "beam_e": {"from": "energies", "part": 1, "tag": "e{}"}}
    sets = {"by_e": {"pages": {"beam_e": "all"}, "curves": {"beam_p": "all"}},
            "e18": {"curves": {"energies": ["18x275", "18x100"]}}, "e5": {"curves": {"energies": ["5x275", "5x100"]}}}
    data = raw(errand__name="plotstage_derived", errand__cfgs__one__sweeps=["energies"], errand__cfgs__one__plot_points=[],
               quantities__energies={"values": [b["value"] for b in BEAMS], "tags": [b["tag"] for b in BEAMS],
                                     "labels": [b["label"] for b in BEAMS]},
               plot={"output": {"formats": ["png"], "dpi": 60}, "objects": ["/photo_eic/d0[12]-*"],
                     "derived": derived, "sets": sets, "draw": ["by_e", "e18", "e5"]})
    errand = parse(data, scratch)
    configuration = errand.pick(None)
    plans = completed(errand, configuration)
    assert staged(errand, configuration, plans, lambda line: None, names=("plot",)) == 0
    pages, plots = plans[0].folders.pages, plans[0].folders.plots

    def document(path, folders: tuple) -> str:
        """The page document, its set's folders out of each path and name: a batch's page is <set>/<batch>/, a
        cell-less set's <set>/."""
        import re
        text = path.read_text(encoding="utf-8")
        for folder in folders:
            text = re.sub(rf"(?<![\w.]){re.escape(folder)}(?=/)", "SET", text)
        return text

    for beam in ("e18", "e5"):
        derived_pages = sorted((pages / "by_e" / beam).rglob("*.toml"))
        explicit = sorted((pages / beam).rglob("*.toml"))
        assert [p.relative_to(pages / "by_e" / beam) for p in derived_pages] == [p.relative_to(pages / beam) for p in explicit]
        assert len(derived_pages) == 2
        for d, e in zip(derived_pages, explicit):
            assert document(d, (f"by_e/{beam}",)) == document(e, (beam,)), d
            page = tomllib.loads(d.read_text(encoding="utf-8"))
            assert [c["label"] for c in page["curve"]] == ["$E_p$ = 275 GeV", "$E_p$ = 100 GeV"]   # as written
        sums = [[hashlib.sha256(Image.open(p).convert("RGBA").tobytes()).hexdigest() for p in sorted(root.rglob("*.png"))]
                for root in (plots / "by_e" / beam, plots / beam)]       # the pixels: each file names its own page (C9)
        assert sums[0] == sums[1] and len(sums[0]) == 2
    doc, _, _ = plotdoc.load(plans[0].folders.results / "plot.toml")
    assert doc.quantities["beam_e"].tags == ["e18", "e5"]


def test_rank_legend_puts_each_curves_place_on_its_page(stage):
    """Round 26 C.2, V592: legend.metric = "rank": each curve's place on its observable's board in its stat set,
    measured first (the stats stage before the plot stage, F1); the reference's entry none."""
    import csv
    errand, configuration, plans = stage
    shown = replace(errand, plot={**errand.plot, "legend": {"metric": "rank"}})
    assert measure.measure(errand, configuration, plans, [].append) == 0
    assert plot.draw(shown, configuration, plans, [].append) == 0
    page = tomllib.loads((plans[0].folders.pages / "totality" / "em" / "d01-x01-y01.toml").read_text(encoding="utf-8"))
    places = {c["point"]: c["label"].rsplit("(rank ", 1)[1].rstrip(")") for c in page["curve"]}
    board = plans[0].folders.statistics / "numbers" / "observables" / "photo_eic" / "d01-x01-y01.csv"   # over both cells
    with open(board, encoding="utf-8", newline="") as handle:
        rows = {r["point"]: r["place"] for r in csv.DictReader(l for l in handle if not l.startswith("#"))}
    assert places and places == {point: rows[point] for point in places}


@pytest.mark.parametrize("where", ["header", "corner"])
def test_a_pages_fixed_quantities_are_shown_where_legend_quantities_says(stage, monkeypatch, where):
    """Round 28 P5b.4 (item 9): legend.quantities "header" or "corner": each page's swept quantities one on all its
    curves (its page axis, lepton), `name = value`, in its document and drawn; "none", the default, writes nothing."""
    from runner import plot, plot_figures
    from plot.mpl import backend
    errand, configuration, plans = stage
    assert all("quantities" not in p.document["page"] for p in plot_pages.pages(errand, configuration, plans))
    shown = replace(errand, plot={**errand.plot, "legend": {"quantities": where}})
    made = plot_pages.pages(shown, configuration, plans)
    assert {p.batch: tuple(p.document["page"]["quantities"]) for p in made} == {"em": ("lepton = em",), "ep": ("lepton = ep",)}
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    page = next(p for p in made if p.batch == "ep" and p.object.endswith("d01-x01-y01"))
    assert not plot._computed([page])
    page.output.parent.mkdir(parents=True, exist_ok=True)              # the stage's work, here by hand
    plot_figures.mpl()._page(page, {})
    texts = [t.get_text() for t in seen[0].findobj(lambda a: hasattr(a, "get_text"))]
    assert any("lepton = ep" in t for t in texts)


def test_a_sweeps_curves_are_coloured_by_its_value_past_colour_by_after_or_when_named(stage):
    """Round 33 P7b.1: curves.colour_by "auto" writes a page's `sweep` only past colour_by_after curves, each one
    value of the one quantity varying over them (pdf, its values not numbers: their places); a quantity named, always,
    for any count (lepton, its values numbers); false never; a name of no quantity refused."""
    errand, configuration, plans = stage
    assert all("sweep" not in p.document["page"] for p in plot_pages.pages(errand, configuration, plans))

    def styled(**keys):
        return replace(errand, plot={**errand.plot, "curves": {**errand.plot["curves"], **keys}})
    made = plot_pages.pages(styled(colour_by_after=1), configuration, plans)
    assert {json.dumps(p.document["page"].get("sweep"), sort_keys=True) for p in made} == {json.dumps(
        {"auto": True, "labels": ["MSTW 2008 LO", "NNPDF 2.3 LO"], "numeric": False, "quantity": "pdf", "values": [0.0, 1.0]}, sort_keys=True)}
    named = plot_pages.pages(styled(colour_by="lepton"), configuration, plans)
    assert {(p.batch, tuple(p.document["page"]["sweep"]["values"])) for p in named} == {("em", (11.0, 11.0)), ("ep", (-11.0, -11.0))}
    assert all("sweep" not in p.document["page"] for p in plot_pages.pages(styled(colour_by=False, colour_by_after=1),
                                                                         configuration, plans))
    with pytest.raises(plot.HeimdallError, match="names no quantity"):
        plot_pages.pages(styled(colour_by="nope"), configuration, plans)


def test_data_map_rivet_draws_rivets_reference_data(stage, scratch, monkeypatch):
    """Round 29 P5c.2 (item 3): a [plot.data].map value "rivet:<Analysis>" is that analysis's /REF object in Rivet's
    reference file, found as Rivet finds it (RIVET_DATA_PATH first), with no [plot.data].file; the page document
    records the file, the analysis and Rivet's version. An analysis Rivet has no data for is said."""
    import os
    from runner import plot_checks
    import yoda
    ref = yoda.read(str(LEGACY / "ydmrg" / "photo_eic_data.yoda"))["/REF/photo_eic/d01-x01-y01"]
    reference = scratch / "photo_eic.yoda"                             # a fixture analysis's reference file
    yoda.write([ref], str(reference))
    monkeypatch.setenv("RIVET_DATA_PATH", f"{scratch}{os.pathsep}{os.environ.get('RIVET_DATA_PATH', '')}")
    errand, configuration, plans = stage
    mapped = replace(errand, plot={**errand.plot, "data": {"legend": "ref", "map": {"d01-x01-y01": "rivet:photo_eic"}}})
    plot_checks.validate(mapped)                                       # a map of rivet: values needs no file
    made = plot_pages.pages(mapped, configuration, plans)
    page = next(p for p in made if p.object.endswith("d01-x01-y01"))
    data = page.document["data"]
    assert data["yoda"] == str(reference) and data["path"] == "/REF/photo_eic/d01-x01-y01"
    assert data["analysis"] == "photo_eic" and data["version"] and data["label"] == "ref"
    assert not any("data" in p.document for p in made if not p.object.endswith("d01-x01-y01"))
    unknown = replace(errand, plot={**errand.plot, "data": {"map": {"d01-x01-y01": "rivet:NOPE_2000_I1"}}})
    with pytest.raises(plot.HeimdallError, match="Rivet has no reference data for NOPE_2000_I1"):
        plot_pages.pages(unknown, configuration, plans)


def test_fits_are_checked_drawn_and_written_to_fits_csv(stage):
    """Round 31 P5e.2: [[plot.fits]] checked when the errand is (a bad expression, an unknown key), fitted on each page,
    named in the method record, and each fit's parameters a row of plots/<set>/fits.csv (round 42: fits are plot's)."""
    import csv
    from runner import plot_checks
    errand, configuration, plans = stage
    for fits, said in (([{"model": "open(x)"}], "holds what a model may not"), ([{"model": "pol1", "colour": "r"}], "has no key"),
                       ([{"model": "pol1", "draw": "dots"}], "draw = 'dots' is not one")):
        with pytest.raises(plot.HeimdallError, match=said):
            plot_checks.validate(replace(errand, plot={**errand.plot, "fits": fits}))
    fitted = replace(errand, plot={**errand.plot, "fits": [{"model": "pol1", "label": "line", "draw": "band"}]})
    plot_checks.validate(fitted)
    assert painted(fitted, configuration, plans, lambda line: None) == 0
    fits = plans[0].folders.plots / "totality" / "fits.csv"                     # plot's, beside the set's pages (round 42)
    rows = list(csv.DictReader(open(fits, encoding="utf-8")))
    d01 = [r for r in rows if r["page"] == "em/d01-x01-y01"]
    assert [r["parameter"] for r in d01] == ["c0", "c1"] and {r["fit"] for r in d01} == {"line"}
    assert all(r["model"] == "pol1" and r["valid"] == "True" and int(r["ndf"]) > 0 and r["value"] for r in d01)
    assert painted(errand, configuration, plans, lambda line: None) == 0     # no fits again: drawn again, no file
    assert not fits.exists() and not (plans[0].folders.statistics / "numbers" / "fits.csv").exists()


# ── legend names (round 40) ─────────────────────────────────────────────────────────────────────

FOUR_CURVES = {"name": "four", "curves": {"lepton": "all", "pdf": "all"}, "objects": ["d01-*"]}


def _entries(errand, configuration, plans, **legend) -> list[tuple]:
    """The d01 page of a set paging nothing over lepton × pdf (the automatic look: lepton the line, pdf the colour):
    each curve's (label, style); `legend` the set's own legend keys."""
    spec = {**FOUR_CURVES, **({"legend": legend} if legend else {})}
    made = plot_pages.pages(replace(errand, plot={**errand.plot, "sets": [spec]}), configuration, plans)
    page, = [p for p in made if p.object.endswith("d01-x01-y01")]
    return [(c["label"], c.get("style")) for c in page.document["curve"]]


def test_legend_names_choose_what_an_entry_names_and_leave_the_looks(stage):
    """V537: "auto" is today's (both quantities); a list keeps those; hide drops one; [] blanks them; the colour and
    line of every curve the same in all."""
    errand, configuration, plans = stage
    auto = _entries(errand, configuration, plans)
    assert [label for label, _ in auto] == ["em, MSTW 2008 LO", "em, NNPDF 2.3 LO", "ep, MSTW 2008 LO", "ep, NNPDF 2.3 LO"]
    assert _entries(errand, configuration, plans, names="auto") == auto
    looks = [style for _, style in auto]
    assert len({json.dumps(s, sort_keys=True) for s in looks}) == 4
    for legend, labels in (({"names": ["lepton"]}, ["em", "em", "ep", "ep"]),
                           ({"names": {"hide": ["lepton"]}}, ["MSTW 2008 LO", "NNPDF 2.3 LO"] * 2),
                           ({"names": ["pdf", "lepton"]}, ["MSTW 2008 LO, em", "NNPDF 2.3 LO, em", "MSTW 2008 LO, ep",
                                                           "NNPDF 2.3 LO, ep"]),
                           ({"names": []}, [""] * 4)):
        got = _entries(errand, configuration, plans, **legend)
        assert [label for label, _ in got] == labels and [style for _, style in got] == looks


def test_legend_names_layer_a_sets_own_over_plots(stage):
    """[plot.legend] names for every set; a set's own over it; on plot_points' pages too (the totality)."""
    errand, configuration, plans = stage
    plot_wide = replace(errand, plot={**errand.plot, "legend": {"names": ["lepton"]},
                                      "sets": [FOUR_CURVES, {**FOUR_CURVES, "name": "own", "legend": {"names": ["pdf"]}}]})
    made = plot_pages.pages(plot_wide, configuration, plans)
    labels = {p.set: [c["label"] for c in p.document["curve"]] for p in made if p.object.endswith("d01-x01-y01")}
    assert labels == {"four": ["em", "em", "ep", "ep"], "own": ["MSTW 2008 LO", "NNPDF 2.3 LO"] * 2}
    totality = plot_pages.pages(replace(errand, plot={**errand.plot, "legend": {"names": []}}), configuration, plans)
    assert {c["label"] for p in totality for c in p.document["curve"] if "label" in c and p.batch} == {""}


def test_a_hidden_quantity_with_a_look_gets_a_key(stage, monkeypatch):
    """V538: names = ["pdf"] hides lepton, which the automatic look dashes: one key, its label then em and ep with their
    dashes, in the page's document and drawn; "auto" none; legend.key = false none."""
    from runner import plot_figures
    from plot.mpl import backend
    errand, configuration, plans = stage

    def d01(**legend):
        spec = {**FOUR_CURVES, "legend": legend}
        made = plot_pages.pages(replace(errand, plot={**errand.plot, "sets": [spec]}), configuration, plans)
        return next(p for p in made if p.object.endswith("d01-x01-y01"))
    page = d01(names=["pdf"])
    lines = [c["style"]["line"] for c in page.document["curve"]]          # the looks are the set's: em solid, ep dashed
    assert page.document["page"]["legend_key"] == [{"title": "lepton", "entries": [
        {"label": "em", "line": "solid"}, {"label": "ep", "line": "dashed"}]}]
    assert lines == ["solid", "solid", "dashed", "dashed"]
    assert "legend_key" not in d01().document["page"] and "legend_key" not in d01(names=["pdf"], key=False).document["page"]
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    assert not plot._computed([page])
    page.output.parent.mkdir(parents=True, exist_ok=True)              # the stage's work, here by hand
    plot_figures.mpl()._page(page, {})
    from matplotlib.legend import Legend
    drawn = {tuple(t.get_text() for t in legend.get_texts()) for legend in seen[0].findobj(Legend)}
    assert drawn == {("legacy", "MSTW 2008 LO", "NNPDF 2.3 LO", "MSTW 2008 LO", "NNPDF 2.3 LO", "lepton", "em", "ep")}, drawn


def test_entries_that_read_alike_are_said(stage):
    """V538: look = "palette" gives lepton no look; names = ["pdf"] then leaves em and ep of a pdf one entry: said, once."""
    errand, configuration, plans = stage
    said = []
    spec = {**FOUR_CURVES, "look": "palette", "legend": {"names": ["pdf"]}}
    plot_pages.pages(replace(errand, plot={**errand.plot, "sets": [spec]}), configuration, plans, notes=said)
    alike = [n for n in said if "read alike" in n]
    assert alike == ["set four: on four, em_MSTW08lo and ep_MSTW08lo read alike in the legend (legend.names hides lepton, "
                     "which has no look): give lepton a look, or name it"]
    said.clear()
    plot_pages.pages(replace(errand, plot={**errand.plot, "sets": [{**spec, "look": {"line": "lepton"}}]}), configuration,
                     plans, notes=said)
    assert not [n for n in said if "read alike" in n]


# ── quantity labels (round 40) ──────────────────────────────────────────────────────────────────

def _labelled(errand, **labels):
    return replace(errand, quantities={n: replace(q, label=labels.get(n, q.label)) for n, q in errand.quantities.items()})


def test_the_fixed_lines_name_a_quantity_by_its_label(stage):
    """V539: legend.quantities' lines read `label = value`: the name with no label, as before; its label with one."""
    errand, configuration, plans = stage
    shown = replace(errand, plot={**errand.plot, "legend": {"quantities": "header"}})
    assert {tuple(p.document["page"]["quantities"]) for p in plot_pages.pages(shown, configuration, plans)} == \
        {("lepton = em",), ("lepton = ep",)}
    made = plot_pages.pages(_labelled(shown, lepton=r"$\ell$"), configuration, plans)
    assert {tuple(p.document["page"]["quantities"]) for p in made} == {(r"$\ell$ = em",), (r"$\ell$ = ep",)}
    assert {p.batch for p in made} == {"em", "ep"}                         # folders keep the tags


def test_a_scan_figures_x_title_is_its_quantitys_label(scratch):
    """V539, V540: a scan figure's x title is its quantity's label, the vocabulary's unit added on an axis."""
    data = raw(errand__name="plotscan", errand__cfgs__one__sweeps=["lepton", "pdf"], errand__cfgs__one__plot_points=["pdf"],
               quantities__lepton={"key": {"pythia": "Beams:idB"}, "values": [11, -11], "tags": ["em", "ep"],
                                   "label": r"lepton ID"},
               plot={"output": {"formats": ["png"]}, "figures": {"xs": {"class": "scan", "x": "lepton", "y": "sigma"}}})
    errand = parse(data, scratch)
    configuration = errand.pick(None)
    plans = completed(errand, configuration)
    page, = [p for p in plot_pages.pages(errand, configuration, plans) if p.rel.endswith("/xs")][:1]
    assert page.document["page"]["x_label"] == "lepton ID"
