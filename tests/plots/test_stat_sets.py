"""Stat sets (round 42 P3.1, S-7, V549): `all` always there, `[stats.sets.<name>]` apart from plot sets, `like`, the
refusal of `[stats] sets` naming a plot set (round 50 P6.1), and each refusal naming its key."""

from __future__ import annotations

import pytest

from plots import measures
from plots import statstable
from core.errand import sweep
from core.primitives.errors import HeimdallError
from stats import spec

from helpers import parse_at, raw
from test_sweeps import FOUR

OBSERVABLES = [measures.Observable("ana/d01-x01-y01", "/ana/d01-x01-y01"), measures.Observable("ana/d02-x01-y01", "/ana/d02-x01-y01")]


def errand_of(scratch, stats=None, plot=None):
    data = raw(quantities={k: FOUR[k] for k in ("generator", "pdf")}, errand__cfgs__one__sweeps=["generator", "pdf"],
               plot=plot or {}, stats=stats or {})
    errand = parse_at(data, scratch / "t.toml")
    return errand, sweep.points(errand, errand.pick(None))


def names(points) -> list[str]:
    return [p.name for p in points]


def test_all_is_always_there_and_every_point(scratch):
    errand, points = errand_of(scratch)
    sets, lines = measures.stat_sets(errand, points, OBSERVABLES)
    assert list(sets) == ["all"] and not lines
    assert measures.set_members(errand, sets["all"], points) == points and len(points) == 10


def test_a_set_of_its_own_keeps_its_points_observables_and_weights(scratch):
    stats = {"sets": {"py8": {"where": {"generator": "py8", "pdf": ["pdf1", "pdf2"]}, "objects": {"d01-*": 2.0},
                              "groups": {"jets": ["d0*"]}}}}
    errand, points = errand_of(scratch, stats)
    sets, _ = measures.stat_sets(errand, points, OBSERVABLES)
    assert list(sets) == ["all", "py8"]
    kept = measures.set_members(errand, sets["py8"], points)
    assert len(kept) == 2 and all("py8" in n for n in names(kept))
    assert spec.group_weights(sets["py8"], [o.name for o in OBSERVABLES]) == {"ana/d01-x01-y01": 2.0}


def test_like_reads_the_plot_sets_points(scratch):
    plot = {"sets": {"sherpa": {"where": {"generator": "sh3"}, "curves": {"pdf": "all"}}}}
    errand, points = errand_of(scratch, {"sets": {"sh": {"like": "plot:sherpa", "where": {"pdf": "pdf3"}}}}, plot)
    sets, _ = measures.stat_sets(errand, points, OBSERVABLES)
    kept = measures.set_members(errand, sets["sh"], points)
    assert len(kept) == 1 and "sh3" in kept[0].name and "pdf3" in kept[0].name


@pytest.mark.parametrize("stats", [{"sets": ["all", "sherpa"]}, {"sets": {"lo": {"where": {"pdf": "all"}}}, "compute": ["sherpa"]}])
def test_a_plot_sets_name_in_stats_sets_is_refused_naming_its_table(scratch, stats):
    """Round 50 P6.1 (Z1): round 42 read it as a stat set like the plot set; written that way it plans as it did."""
    plot = {"sets": {"sherpa": {"where": {"generator": "sh3"}, "curves": {"pdf": "all"}}}}
    with pytest.raises(HeimdallError) as caught:
        errand_of(scratch, stats, plot)
    said = f"{caught.value} {caught.value.hint}"
    assert 'write [stats.sets.sherpa] like = "plot:sherpa"' in said and "forge/rewrites/stats_forms.py" in said
    errand, points = errand_of(scratch, {"sets": {"sherpa": {"like": "plot:sherpa"}}}, plot)
    sets, lines = measures.stat_sets(errand, points, OBSERVABLES)
    assert sets["sherpa"].like == "plot:sherpa" and not lines
    assert len(measures.set_members(errand, sets["sherpa"], points)) == 5


def test_compute_chooses_among_declared_sets(scratch):
    errand, points = errand_of(scratch, {"sets": {"a": {"where": {"pdf": "pdf1"}}}, "compute": ["a"]})
    assert list(measures.stat_sets(errand, points, OBSERVABLES)[0]) == ["a"]


@pytest.mark.parametrize("table, words, where", [
    ({"where": {"events": "10M"}}, "is not a quantity|not vary", "where"),
    ({"where": {"pdf": "pdf9"}}, "pdf9", "where.pdf"),
    ({"groups": {"none": ["d99-*"]}}, "names no observable", "groups.none"),
    ({"lens": "shape"}, "no lens", "lens"),
    ({"within": ["energies"]}, "names energies, which the Run does not vary", "within"),
    ({"like": "plot:nothing"}, "which \\[plot\\] has not", "like"),
    ({"wehre": {}}, "no key 'wehre'", ""),
    ({"like": "sherpa"}, "like is \"plot:<set>\"", ""),
])
def test_each_refusal_names_its_key(scratch, table, words, where):
    errand, points = errand_of(scratch, {"sets": {"bad": table}})
    with pytest.raises(HeimdallError, match=words) as caught:
        measures.stat_sets(errand, points, OBSERVABLES)
    assert "[stats.sets.bad]" in str(caught.value.where) and where in str(caught.value.where)


def test_a_name_neither_stat_set_nor_plot_set_is_refused(scratch):
    errand, points = errand_of(scratch, {"sets": ["all", "sherpa"]})
    with pytest.raises(HeimdallError, match="no stat set and no plot set"):
        measures.stat_sets(errand, points, OBSERVABLES)


# ── round 50 P1.4: a point by its label ──────────────────────────────────────────────────────

def test_a_points_label_is_its_varied_quantities_labels(scratch):
    errand, _ = errand_of(scratch)
    tags = {"a": {"generator": "py8", "pdf": "pdf1"}, "b": {"generator": "sh3", "pdf": "pdf1"}}
    assert statstable.point_labels(errand, tags) == {"a": "Pythia", "b": "Sherpa"}         # pdf does not vary
    tags["b"]["pdf"] = "pdf2"
    assert statstable.point_labels(errand, tags) == {"a": "Pythia, pdf1", "b": "Sherpa, pdf2"}   # a tag where no label
    assert statstable.point_labels(errand, {"a": tags["a"]}) == {"a": "a"}                   # none varies: its name


def test_a_tables_point_columns_are_followed_by_their_labels():
    from stats import analyses
    from stats.analyses import Result, Table
    results = {"x": Result({"": Table(("point", "stratum", "loss"), [{"point": "p1", "stratum": "", "loss": 1.0},
                                                                  {"point": "p9", "stratum": "", "loss": 2.0}]),
                            "h": Table(("observable", "a", "b"), [{"observable": "o", "a": "p1", "b": "p9"}]),
                            "q": Table(("quantity",), [{"quantity": "pdf"}])})}
    made = analyses.labelled(results, {"p1": "Pythia"})["x"].tables
    assert made[""].columns == ("point", "label", "stratum", "loss") and [r["label"] for r in made[""].rows] == ["Pythia", "p9"]
    assert made["h"].columns == ("observable", "a", "a_label", "b", "b_label") and made["h"].rows[0]["a_label"] == "Pythia"
    assert made["q"] is results["x"].tables["q"]


def test_a_compound_quantitys_later_field_is_no_quantity_of_a_stat_set(scratch):
    """A compound quantity's later field (silent, its first's tags) is left out of a stat set's tags and of a point's
    label, as point names leave it: no duet of a quantity with itself, no label twice (found in round 52)."""
    import dataclasses
    errand, points = errand_of(scratch)
    field = dataclasses.replace(errand.quantities["generator"], silent=True)
    errand = dataclasses.replace(errand, quantities={**errand.quantities, "generator_processtype": field})
    for p in points:
        p.choice["generator_processtype"] = p.choice["generator"]
    tags = measures.point_tags(errand, points)
    assert all(set(t) == {"generator", "pdf"} for t in tags.values())
    labels = statstable.point_labels(errand, {n: {**t, "generator_processtype": t["generator"]} for n, t in tags.items()})
    assert all(label.count("Pythia") + label.count("Sherpa") <= 1 for label in labels.values())


def test_rank_shows_a_point_by_its_label():
    from utilities.rank import rank as rankcmd
    rows = [{"point": "p1", "curve": "Pythia"}, {"point": "p2", "curve": "p2"}]
    assert rankcmd.labels_of(rows) == {"p1": "Pythia"}
