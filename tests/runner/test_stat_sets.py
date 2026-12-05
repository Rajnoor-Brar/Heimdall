"""Stat sets (round 42 P3.1, S-7, V549): `all` always there, `[stats.sets.<name>]` apart from plot sets, `like`, the
bridge from `[stats] sets` naming a plot set (X6), and each refusal naming its key."""

from __future__ import annotations

import pytest

from runner import measures, sweep
from runner.errors import HeimdallError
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


def test_a_plot_sets_name_in_stats_sets_is_bridged_and_said(scratch):
    plot = {"sets": {"sherpa": {"where": {"generator": "sh3"}, "curves": {"pdf": "all"}}}}
    errand, points = errand_of(scratch, {"sets": ["all", "sherpa"]}, plot)
    sets, lines = measures.stat_sets(errand, points, OBSERVABLES)
    assert list(sets) == ["all", "sherpa"] and sets["sherpa"].like == "plot:sherpa" and sets["sherpa"].bridged
    assert lines == ['stats: [stats] sets names the plot set sherpa: read as [stats.sets.sherpa] like = "plot:sherpa" '
                     '(round 44 refuses it; its script rewrites it)']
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
    assert f"[stats.sets.bad]" in str(caught.value.where) and where in str(caught.value.where)


def test_a_name_neither_stat_set_nor_plot_set_is_refused(scratch):
    errand, points = errand_of(scratch, {"sets": ["all", "sherpa"]})
    with pytest.raises(HeimdallError, match="no stat set and no plot set"):
        measures.stat_sets(errand, points, OBSERVABLES)
