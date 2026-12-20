"""legend.names (round 40, V537): which varied quantities a curve's legend entry names; its check and its groups."""

from __future__ import annotations

import pytest

from core.errand import derived
from plots import plot_checks
from core.errand import sweep_sets
from core.primitives.errors import HeimdallError

from helpers import parse_at, raw
from test_sweeps import FOUR, four


@pytest.mark.parametrize("value", ["auto", [], ["pdf"], ["pdf", "events"], {"hide": ["pdf"]}, {"hide": []}])
def test_each_form_is_taken(value):
    sweep_sets.check_legend_names(value, list(FOUR), "w")


@pytest.mark.parametrize("value, message", [
    (["pfd"], "legend.names: 'pfd' is no quantity of the run"),
    ({"hide": ["evnets"]}, "legend.names: 'evnets' is no quantity of the run"),
    ("pdf", "is none of its forms"),
    ({"show": ["pdf"]}, "is none of its forms"),
    ({"hide": "pdf"}, "is none of its forms"),
    ([1], "is none of its forms"),
])
def test_a_misspelt_name_or_a_wrong_shape_is_refused(value, message):
    with pytest.raises(HeimdallError, match=message) as caught:
        sweep_sets.check_legend_names(value, list(FOUR), "w")
    assert caught.value.where == "w.legend.names"
    if "pfd" in message:
        assert "did you mean 'pdf'" in caught.value.hint
    if "forms" in message:
        assert "hide" in caught.value.hint


def _errand(scratch, **plot):
    return parse_at(raw(quantities=FOUR, errand__cfgs__one__sweeps=["generator", "energies", "events", "pdf"], plot=plot),
                    scratch / "t.toml")


@pytest.mark.parametrize("plot, where", [
    ({"legend": {"names": ["pfd"]}}, "[plot].legend.names"),
    ({"sets": {"by": {"pages": {"pdf": "all"}, "legend": {"names": {"hide": ["evnets"]}}}}}, "sets[1].legend.names"),
    ({"figures": {"d01": {"objects": ["d01-*"], "legend": {"names": ["generatr"]}}}}, "d01"),
])
def test_a_bad_name_is_refused_at_check_wherever_it_is_set(scratch, plot, where):
    """[plot.legend], a set's own legend, a figure's: each checked by plot_checks.validate, before anything is planned."""
    errand = _errand(scratch, **plot)
    with pytest.raises(HeimdallError, match="is no quantity of the run") as caught:
        plot_checks.validate(errand)
    assert where in caught.value.where


def test_a_derived_axis_is_a_name_the_check_takes(scratch):
    errand = _errand(scratch, derived={"beam1": {"from": "energies", "part": 1}}, legend={"names": ["beam1"]})
    plot_checks.validate(errand)
    assert "beam1" in derived.axes(errand.plot, errand.quantities, "w")


# ── the groups (P1.2) ───────────────────────────────────────────────────────────────────────────────

def _page(scratch):
    """A page of the four's points: py8, 10x20, every event count × pdf (15 curves), labelled by events and pdf."""
    errand, points = four(scratch)
    members = [p for p in points if p.choice["generator"] == 0 and p.choice["energies"] == 0]
    return errand, members, [["events"], ["pdf"]]


def test_auto_is_the_groups_as_they_are(scratch):
    errand, members, labelled = _page(scratch)
    assert sweep_sets.legend_groups(labelled, "auto", errand.quantities, members) == (labelled, False)


def test_a_list_keeps_those_in_its_order(scratch):
    errand, members, labelled = _page(scratch)
    assert sweep_sets.legend_groups(labelled, ["pdf", "events"], errand.quantities, members) == ([["pdf"], ["events"]], False)
    assert sweep_sets.legend_groups(labelled, ["pdf"], errand.quantities, members) == ([["pdf"]], False)


def test_a_name_not_varying_on_the_page_is_left_out(scratch):
    errand, members, labelled = _page(scratch)
    one_count = [m for m in members if m.choice["events"] == 0]
    assert sweep_sets.legend_groups(labelled, ["events", "pdf"], errand.quantities, one_count) == ([["pdf"]], False)
    assert sweep_sets.legend_groups(labelled, ["generator"], errand.quantities, members) == ([], True)


def test_a_page_of_one_curve_keeps_what_it_names(scratch):
    """Nothing varies (a page labelled by every group, as today): a named group is kept."""
    errand, members, labelled = _page(scratch)
    assert sweep_sets.legend_groups(labelled, ["pdf"], errand.quantities, members[:1]) == ([["pdf"]], False)


def test_hide_drops_the_groups_holding_a_name(scratch):
    errand, members, labelled = _page(scratch)
    assert sweep_sets.legend_groups(labelled, {"hide": ["pdf"]}, errand.quantities, members) == ([["events"]], False)
    assert sweep_sets.legend_groups(labelled, {"hide": ["pdf", "events"]}, errand.quantities, members) == ([], True)


def test_an_empty_list_is_blank(scratch):
    errand, members, labelled = _page(scratch)
    assert sweep_sets.legend_groups(labelled, [], errand.quantities, members) == ([], True)


def test_a_name_matches_an_entangled_group_holding_it(scratch):
    errand, members, labelled = _page(scratch)
    tied = [["events", "pdf"]]
    assert sweep_sets.legend_groups(tied, ["pdf"], errand.quantities, members) == (tied, False)
    assert sweep_sets.legend_groups(tied, {"hide": ["events"]}, errand.quantities, members) == ([], True)


def test_a_derived_axis_named_shows_and_its_source_hidden_hides_it(scratch):
    """energies' second part, beam1, varies over two points of different energies."""
    errand, points = four(scratch)
    built = derived.axes({"derived": {"beam1": {"from": "energies", "part": 1}}}, errand.quantities, "w")
    quantities = {**errand.quantities, "beam1": built["beam1"][0]}
    members = [p for p in points if p.choice["generator"] == 0 and p.choice["events"] == 0 and p.choice["pdf"] == 0]

    def values(m):
        return derived.extended(m.choice, built)
    labelled = [["energies"]]
    assert sweep_sets.legend_groups(labelled, ["beam1"], quantities, members, values) == ([["beam1"]], False)
    assert sweep_sets.legend_groups([["beam1"]], {"hide": ["energies"]}, quantities, members, values) == ([], True)
