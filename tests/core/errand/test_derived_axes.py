"""Derived axes, [plot.derived] (doc:plots-sets): a quantity cut from the parts of another's list values, built
when a plot document is loaded. The documents are written here by hand, as a run writes them (`plotdoc.dumps`), from
the fixture's `energies` (its values `[E_p, E_e]`); nothing runs."""

from __future__ import annotations

import argparse
import shutil
import tomllib

import pytest

from helpers import parse, raw, file_text
from core.cli import drawing as cli_plot
from plots import plotdoc
from core.tools.record import FORMAT
from core.primitives.errors import HeimdallError
from core.primitives.paths import results_root
from support import REPO

ENERGIES = tomllib.loads((REPO / "tests" / "fixtures" / "work" / "configs" / "Demo" / "inproc_validation.toml").read_text(encoding="utf-8"))[
    "quantities"]["energies"]["points"]
PDF = [{"tag": "MSTW08lo", "value": "LHAPDF6:MSTW2008lo68cl"}, {"tag": "NNPDF23lo", "value": "LHAPDF6:NNPDF23_lo_as_0130_qed"}]


def a_document(derived: dict, *, energies: list | None = None, name: str = "derived", bare: bool = True,
               plot: dict | None = None, yodas: bool = False) -> plotdoc.Path:
    """results/Demo/<name>/01_one/plot.toml: energies × pdf, every member complete, and (`bare`) one member that never
    names energies; its [plot] holds `derived` and `plot`; `yodas`: each member's YODA there (empty), so it is drawable."""
    rows = energies if energies is not None else ENERGIES
    members = {}
    for e, row in enumerate(rows):
        for p, pdf in enumerate(PDF):
            point = f"{row['tag']}_{pdf['tag']}"
            members[point] = {"index": len(members) + 1, "identity": point, "complete": True, "yoda": f"points/{point}/out.yoda",
                              "choice": {"energies": e, "pdf": p}, "values": {"energies": e, "pdf": p}}
    members.update({"bare": {"index": len(members) + 1, "identity": "bare", "complete": True, "yoda": "points/bare/out.yoda",
                       "choice": {"pdf": 0}, "values": {"pdf": 0}}} if bare else {})
    document = {"source": {"format": FORMAT, "config": "Demo/t", "configuration": "one", "label": "01_one", "errand": name,
                           "assignment": "Demo", "folder": f"Demo/{name}/01_one"},
                "axes": {"vary": [["energies"], ["pdf"]], "plot_points": [], "combine": [], "fixed": {}},
                "quantities": {"energies": {"points": rows}, "pdf": {"points": PDF}}, "members": members,
                "plot": {"derived": derived, **(plot or {})}}
    where = results_root() / "Demo" / name / "01_one"
    shutil.rmtree(where.parent, ignore_errors=True)
    where.mkdir(parents=True)
    for member in members.values() if yodas else ():
        (where / member["yoda"]).parent.mkdir(parents=True, exist_ok=True)
        (where / member["yoda"]).write_text("", encoding="utf-8")
    (where / plotdoc.FILE).write_text(plotdoc.dumps(document), encoding="utf-8")
    return where / plotdoc.FILE


def test_a_derived_axis_is_the_parts_of_its_sources_values_in_the_order_they_first_appear(scratch):
    target = a_document({"beam2": {"from": "energies", "part": 1, "tag": "b2_{}", "label": "$E_e$ = {} GeV"},
                         "beam1": {"from": "energies", "part": 0}})
    assert '[plot.derived]\nbeam2 = { from = "energies", part = 1, tag = "b2_{}", label = "$E_e$ = {} GeV" }' in \
        target.read_text(encoding="utf-8")                                    # a table of its own, an axis a line
    doc, _, members = plotdoc.load(target)
    beam2, beam1 = doc.quantities["beam2"], doc.quantities["beam1"]
    assert beam2.values == [5, 10, 18, 27.5] and beam2.tags == ["b2_5", "b2_10", "b2_18", "b2_27.5"]
    assert beam2.labels[0] == "$E_e$ = 5 GeV" and beam2.derived_from == "energies"
    assert beam1.values == [41, 100, 275, 920] and beam1.tags == ["41", "100", "275", "920"]   # the defaults
    assert beam1.labels == ["$E$ (part 0) = 41", "$E$ (part 0) = 100", "$E$ (part 0) = 275", "$E$ (part 0) = 920"]   # V541
    assert (beam1.label, beam2.label) == ("$E$ (part 0)", "$E$ (part 1)")
    by_name = {m.point.name: m for m in members}
    assert by_name["18x275_MSTW08lo"].values["beam2"] == 2 and by_name["18x275_MSTW08lo"].values["beam1"] == 2
    assert "beam1" not in by_name["bare"].values                              # a member without the source has none
    assert doc.quantities["energies"].derived_from is None


def test_a_derived_axis_takes_its_axis_label_and_its_parts_labels_from_it(scratch):
    """V541: axis_label is the axis's label and its parts' default; `label` still formats a part; its tags unchanged."""
    doc, _, _ = plotdoc.load(a_document({"beam1": {"from": "energies", "part": 0, "axis_label": "$E_p$"},
                                         "beam2": {"from": "energies", "part": 1, "axis_label": "$E_e$", "label": "{} GeV"}}))
    beam1, beam2 = doc.quantities["beam1"], doc.quantities["beam2"]
    assert beam1.label == "$E_p$" and beam1.labels[0] == "$E_p$ = 41" and beam1.tags[0] == "41"
    assert beam2.label == "$E_e$" and beam2.labels[0] == "5 GeV"
    with pytest.raises(HeimdallError, match="axis_label must be a string"):
        plotdoc.load(a_document({"beam1": {"from": "energies", "part": 0, "axis_label": 3}}))


def test_parts_shared_by_two_values_are_one_value_of_the_axis(scratch):
    rows = [{"tag": "18x275", "value": [275, 18]}, {"tag": "18x100", "value": [100, 18]}, {"tag": "5x100", "value": [100, 5]}]
    doc, _, members = plotdoc.load(a_document({"beam1": {"from": "energies", "part": 1, "tag": "b1_{:02d}"}}, energies=rows))
    assert doc.quantities["beam1"].values == [18, 5] and doc.quantities["beam1"].tags == ["b1_18", "b1_05"]
    assert [m.values.get("beam1") for m in members if "MSTW" in m.point.name] == [0, 0, 1]


@pytest.mark.parametrize("derived, energies, message", [
    ({"pdf": {"from": "energies", "part": 0}}, None, "pdf is already a quantity"),
    ({"beam": {"from": "energy", "part": 0}}, None, "beam's from = 'energy' is no quantity"),
    ({"beam": {"from": "pdf", "part": 0}}, None, "pdf's value MSTW08lo is 'LHAPDF6:MSTW2008lo68cl', not a list"),
    ({"beam": {"from": "energies", "part": 2}}, None, "energies's value 5x41 has 2 part\\(s\\): beam's part = 2 is past its end"),
    ({"beam": {"from": "energies", "part": 1, "tag": "b_{:02d}"}}, None,
     "beam's tag \"b_{:02d}\" cannot format energies's value 27x920's part 27.5"),
    ({"beam": {"from": "energies", "part": 0, "tag": "b"}}, None,
     "beam's parts 41 \\(energies's value 5x41\\) and 100 \\(energies's value 10x100\\) both have the tag b"),
    ({"beam": {"from": "energies", "part": -1}}, None, "beam's part must be a whole number from 0"),
    ({"beam": {"from": "energies", "parts": 0}}, None, "unknown key 'parts'"),
])
def test_each_refusal_names_the_source_and_its_value(scratch, derived, energies, message):
    with pytest.raises(HeimdallError, match=message) as caught:
        plotdoc.load(a_document(derived, energies=energies))
    assert "[plot].derived." in caught.value.where


def test_a_config_s_derived_axis_is_checked_at_plan_time_and_keep_style_carries_it(scratch, capsys):
    from plots import plot_checks
    quantities = {"energies": {"values": [r["value"] for r in ENERGIES], "tags": [r["tag"] for r in ENERGIES]},
                  "pdf": raw()["quantities"]["pdf"]}
    bad = parse(raw(quantities=quantities, plot={"derived": {"beam": {"from": "energies", "part": 3}}}), scratch)
    with pytest.raises(HeimdallError, match="has 2 part"):
        plot_checks.validate(bad)
    target = a_document({}, bare=False)                                        # a run's own: every member on its axes
    derived = {"beam1": {"from": "energies", "part": 1, "tag": "b1_{}"}}
    config = scratch / "synced.toml"
    config.write_text(file_text(raw(quantities=quantities, errand__cfgs__one__sweeps=["energies", "pdf"],
                                        plot={"derived": derived, "sets": {"by_beam1": {"pages": {"beam1": "all"}}}})),
                      encoding="utf-8")
    args = argparse.Namespace(targets=["Demo/derived/01_one"], with_file=str(config), plan=False)
    assert cli_plot.keep_styles(args) == 0
    assert "left" not in capsys.readouterr().out
    assert tomllib.loads(target.read_text(encoding="utf-8"))["plot"]["derived"] == derived
    doc, _, _ = plotdoc.load(target)
    assert doc.quantities["beam1"].tags == ["b1_5", "b1_10", "b1_18", "b1_27.5"]
