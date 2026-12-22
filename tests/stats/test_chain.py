"""stats/chain.py (round 42 P4, S-10 to S-13, V551): the ranking as a chain of registry means over a stat set's cube.
Round 42 held it to the ranking before it (a frozen copy, tests/runner/legacy_ranking.py) to the last bit; round 50 P4.4
retired the copy, the chain's own tests holding its numbers since."""

from __future__ import annotations

# ── P4.2: the chain ───────────────────────────────────────────────────────────────────────────

import math

import numpy as np
import pytest

from stats import chain, metrics, presets, ranking, spec
from core.primitives.errors import HeimdallError

OBSERVABLES = ["ana/d01-x01-y01", "ana/d02-x01-y01", "ana/d03-x01-y01", "ana/d04-x01-y01", "ana/d05-x01-y01"]
PDFS, TUNES, GENERATORS = ("a", "b", "c"), ("t1", "t2"), ("py8", "sh3")


def cube_rows(seed: int = 7, missing: float = 0.05) -> tuple[list[dict], dict]:
    """A set's rows (format 4: `page` the observable, no stratum, a row a point and observable) of 12 points × 5
    observables, every metric of the default preset and the gates drawn about their thresholds, a few missing; and the
    points' values (pdf × tune × generator)."""
    rng = np.random.default_rng(seed)
    names = [*presets.ranking_metrics(), "chi2_ndf"]
    values = {f"{g}_{p}_{t}": {"generator": g, "pdf": p, "tune": t} for g in GENERATORS for p in PDFS for t in TUNES}
    rows = []
    for o in OBSERVABLES:
        for point in values:
            row = {"page": o, "stratum": "", "object": "/" + o, "curve": point, "point": point, "reference": "data:x#/REF/" + o,
                   "is_reference": False, "ndf": 10}
            for name in names:
                good, bad = metrics.REGISTRY[name].thresholds or (0.0, 1.0)
                v = abs(float(rng.normal(good, (bad - good) * 0.8))) if name != "pull_autocorr" else float(rng.normal(0, 0.5))
                row[name] = math.nan if rng.random() < missing else v
            rows.append(row)
    return rows, values


def test_a_group_split_among_its_members_is_the_nested_mean_at_one_power():
    """A6: a group of n observables of weight W gives each W / n; at one power (linear) the flat mean over observables
    equals the mean of the group means. No over-groups step."""
    rows, values = cube_rows(missing=0.0)
    one = spec.StatSet("g", groups=(("pair", ("d01-*", "d02-*")),))
    weights = spec.group_weights(one, OBSERVABLES)
    assert weights["ana/d01-x01-y01"] == weights["ana/d02-x01-y01"] == 0.5 and weights["ana/d03-x01-y01"] == 1.0
    flat = chain.rank(rows, ranking.settings_of({"over_objects": "linear"}), weights, values)
    plain = chain.rank(rows, ranking.settings_of({"over_objects": "linear"}), None, values)
    for p in flat.points:
        mine = plain.of()[[q.point for q in plain.points].index(p.point)].pages
        pair = (mine["ana/d01-x01-y01"] + mine["ana/d02-x01-y01"]) / 2
        nested = (pair + mine["ana/d03-x01-y01"] + mine["ana/d04-x01-y01"] + mine["ana/d05-x01-y01"]) / 4
        assert p.loss == pytest.approx(nested, rel=1e-12)


def losses(table: dict, page_weights=None) -> dict:
    rows, values = cube_rows(missing=0.0)
    return {p.point: p.loss for p in chain.rank(rows, ranking.settings_of(table), page_weights, values).points}


def observations(table: dict, rows: list[dict]) -> list:
    st = ranking.settings_of(table)
    obs = ranking.observations(rows, st)
    ranking.costs(obs, st)
    return obs


def test_a_category_weight_moves_the_losses_as_its_category_costs():
    """category_weights: an observable's loss rises where the weighted category costs more than its loss, falls where
    less; at 1 nothing moves."""
    rows, _ = cube_rows(missing=0.0)
    plain, heavy = observations({}, rows), observations({"category_weights": {"compatibility": 4.0}}, rows)
    moved = 0
    for a, b in zip(plain, heavy):
        c = a.categories.get("compatibility")
        if c is None or c == a.loss:
            continue
        assert (b.loss > a.loss) == (c > a.loss), (a.point, a.page)
        moved += 1
    assert moved > 0
    assert losses({"category_weights": {"compatibility": 1.0}}) == losses({})


def test_an_observable_weight_moves_the_losses_toward_it():
    plain = losses({})
    heavy = losses({}, {"ana/d01-x01-y01": 10.0})
    rows, values = cube_rows(missing=0.0)
    pages = {p.point: p.pages for p in chain.rank(rows, ranking.settings_of({}), None, values).points}
    for point, loss in heavy.items():
        assert (loss > plain[point]) == (pages[point]["ana/d01-x01-y01"] > plain[point])


def test_decorrelated_observables_weigh_a_repeated_one_less():
    """objects_by = "decorrelated": an observable that another repeats (here d05 made d01) weighs less than it did."""
    rows, values = cube_rows(missing=0.0)
    before = chain.decorrelated(observations({}, rows))
    copy = {r["point"]: r for r in rows if r["page"] == "ana/d01-x01-y01"}
    for r in rows:
        if r["page"] == "ana/d05-x01-y01":
            r.update({k: v for k, v in copy[r["point"]].items() if k in metrics.REGISTRY})
    after = chain.decorrelated(observations({}, rows))
    assert after["ana/d05-x01-y01"] == after["ana/d01-x01-y01"] < before["ana/d01-x01-y01"]
    assert losses({"objects_by": "decorrelated"}) != losses({})


def test_the_means_of_the_first_two_steps_are_settings():
    plain = losses({})
    assert losses({"over_metrics": "max"}) != plain and losses({"over_categories": "linear"}) != plain
    assert all(v <= plain[p] for p, v in losses({"over_categories": "linear"}).items())   # linear ≤ rms


def test_priors_and_stratum_weights_move_the_marginals_never_a_points_loss():
    """A7: a prior weighs a point where points are averaged; stratum weights weigh a marginal's peer groups."""
    rows, values = cube_rows(missing=0.0)
    base = chain.rank(rows, ranking.settings_of({"by": ["pdf"]}), None, values)
    weighed = chain.rank(rows, ranking.settings_of({"by": ["pdf"], "priors": {"tune": {"t1": 5.0}}}), None, values)
    assert [p.loss for p in weighed.points] == [p.loss for p in base.points]
    assert [r.effect for r in weighed.marginals[0].rows] != [r.effect for r in base.marginals[0].rows]
    flat = chain.rank(rows, ranking.settings_of({"by": ["pdf"], "priors": {"tune": {"t1": 1.0}}}), None, values)
    assert [r.effect for r in flat.marginals[0].rows] == pytest.approx([r.effect for r in base.marginals[0].rows], rel=1e-12)
    points = chain.rank(rows, ranking.settings_of({"by": ["pdf"], "stratum_weights": "points"}), None, values)
    assert [p.loss for p in points.points] == [p.loss for p in base.points]


def test_debiased_values_are_shown_and_never_in_a_cost():
    """Beside each metric shown, its value less its null; χ²/ndf's is 1, a pull's 0. Never in a cost."""
    rows, values = cube_rows(missing=0.0)
    table = {"metrics": {"chi2_ndf": 1.0, "chi2_sigma": 1.0, "log_dev_shrunk": 1.0}}
    plain = chain.rank(rows, ranking.settings_of(table), None, values)
    shown = chain.rank(rows, ranking.settings_of({**table, "debias": True}), None, values)
    assert [p.loss for p in shown.points] == [p.loss for p in plain.points] and not plain.points[0].debiased
    p = shown.points[0]
    assert p.debiased["chi2_ndf"] == p.values["chi2_ndf"] - 1.0 and p.debiased["chi2_sigma"] == p.values["chi2_sigma"]
    assert "log_dev_shrunk" not in p.debiased                         # its null is the curve's own noise floor (Issues)


def test_over_objects_is_said_by_its_name_in_the_record():
    st = ranking.settings_of({"over_objects": "median"})
    assert st.over_objects == "median" and st.source("over_objects") == "[ranking]"
    rows, values = cube_rows(missing=0.0)
    [said] = [c for c in chain.rank(rows, st, None, values).method.as_dict()["pages"] if c["name"] == "over_objects"]
    assert "averaged by over_objects = median" in said["note"] and said["value"] == "median"


@pytest.mark.parametrize("table", [{"over_pages": "median"}, {"over_pages": "linear", "over_objects": "rms"}])
def test_over_pages_is_refused_naming_over_objects_and_the_script(table):
    """Round 50 P6.1 (Z1): round 42's bridge is gone; the settings refuse it wherever they are read from."""
    with pytest.raises(HeimdallError) as caught:
        ranking.settings_of(table)
    said = f"{caught.value} {caught.value.hint}"
    assert "over_pages is over_objects" in said and f"over_objects = {table['over_pages']!r}" in said
    assert "forge/rewrites/stats_forms.py" in said


@pytest.mark.parametrize("bad, where", [({"over_metrics": "rsm"}, "over_metrics"), ({"category_weights": {"compat": 1}}, "category_weights"),
                                        ({"priors": {"pdf": 2}}, "priors"), ({"objects_by": "pca"}, "objects_by"),
                                        ({"stratum_weights": "all"}, "stratum_weights"), ({"debias": "yes"}, "debias")])
def test_each_chain_key_is_checked_naming_itself(bad, where):
    from core.primitives.errors import HeimdallError
    with pytest.raises(HeimdallError) as caught:
        ranking.settings_of(bad)
    assert where in str(caught.value.where)


# ── P4.3: coverage and within ─────────────────────────────────────────────────────────────────


def test_within_gives_a_leaderboard_a_stratum_each_point_once():
    """A9, I2: a set's `within` makes a row's stratum its point's stratum; a board each, its ranks from 1, a point in one."""
    rows, values = cube_rows(missing=0.0)
    one = spec.StatSet("w", within=("generator",))
    for r in rows:
        r["stratum"] = spec.stratum(one, values[r["point"]])
    out = chain.rank(rows, ranking.settings_of({}), None, values)
    assert not out.flat and out.strata == ["generator=py8", "generator=sh3"]
    for stratum in out.strata:
        mine = [p for p in out.points if p.stratum == stratum]
        assert len(mine) == 6 and sorted(p.rank for p in mine)[0] == 1
        assert {values[p.point]["generator"] for p in mine} == {stratum.split("=")[1]}
    assert len({p.point for p in out.points}) == len(out.points) == 12
    [boards] = [c for c in out.method.as_dict()["order"] if c["name"] == "boards"]
    assert boards["value"] == "a stratum each" and "generator=py8" in boards["note"]
    assert spec.stratum(spec.StatSet("all"), values["py8_a_t1"]) == ""


def test_two_cells_are_never_one_board_whatever_their_objects():
    """No rule judges two strata alike by their objects' names and references; `_flat` is gone."""
    rows, values = cube_rows(missing=0.0)
    for r in rows:
        r["stratum"] = "x" if r["point"].endswith("t1") else "y"     # the same observables, the same references
    out = chain.rank(rows, ranking.settings_of({}), None, values)
    assert not out.flat and not hasattr(ranking, "_flat")


# ── P4.5: the record ──────────────────────────────────────────────────────────────────────────

#: A changed value of each stat set key and where it is recorded: "record" (it moves a ranking's numbers, and the
#: ranking's record names it), "set" (it moves which points or curves are read: set.json, `described()`, holds it),
#: "drawing" (it moves no number). A key of `spec.KEYS` without a row fails the test by name.
CHANGED = {"objects": ((("d01-*", 3.0),), "record"), "groups": ((("pair", ("d01-*", "d02-*")),), "record"),
           "within": (("generator",), "record"), "ranking": ({"over_objects": "median"}, "record"),
           "where": ({"pdf": "a"}, "set"), "lens": ("raw", "set"), "like": ("plot:mine", "set"),
           "analyses": (("leaderboard",), "set"), "coverage": ("any", "one value"),
           "views": (("+forest", "-pareto"), "drawing"), "look": ({"bars": {"width": 2}}, "drawing")}


def ranked_as(one) -> object:
    """A built cube's rows ranked as the stage ranks set `one` (runner/measure.py, statstable.set_tables)."""
    rows, values = cube_rows(missing=0.0)
    for r in rows if one.within else ():
        r["stratum"] = spec.stratum(one, values[r["point"]])
    weights = spec.group_weights(one, OBSERVABLES)
    sources = {k: f"set {one.name}" for k in one.ranking}
    return chain.rank(rows, ranking.settings_of(dict(one.ranking), None, sources),
                      weights if one.objects or one.groups else None, values)


@pytest.mark.parametrize("key", spec.KEYS)
def test_every_set_key_that_moves_a_number_moves_the_record(key):
    if key not in CHANGED:
        pytest.fail(f"stat set key {key} has no row in CHANGED: give it a changed value and where it is recorded")
    value, where = CHANGED[key]
    base, one = spec.StatSet("S"), spec.StatSet("S", **{key: value})
    if where == "record":
        before, after = ranked_as(base), ranked_as(one)
        moved = [(p.point, p.loss, p.rank, p.stratum) for p in after.points] != [(p.point, p.loss, p.rank, p.stratum) for p in before.points]
        was, now = before.method.as_dict(), after.method.as_dict()
        assert moved and now != was, key
        changed = [c for stage in now for c in now[stage] if c not in was[stage]]
        assert changed, key
    elif where == "set":
        assert one.described() != base.described(), key
    elif where == "drawing":
        assert one.described() == base.described() or key in ("views", "look")


def test_a_weights_glob_keyed_by_page_is_refused_naming_the_observables():
    """Round 50 P6.1 (Z1): `NNPDF*/d02*` matched a plot set's page; it weighs nothing now, and the stage refuses it,
    naming the glob on the observable (`d02*`) and the script; a glob on the observable or its path passes."""
    from types import SimpleNamespace
    from plots import measures
    st = ranking.settings_of({"weights": {"NNPDF*/d02*": 3.0}})
    assert chain.weight_of("/ana/d02-x01-y01", "ana/d02-x01-y01", st, None)[0] == 1.0
    with pytest.raises(HeimdallError) as caught:
        measures.refuse_page_weights(SimpleNamespace(ranking={"weights": {"NNPDF*/d02*": 3.0, "d03*": 2.0}}, plot={}), [],
                                     OBSERVABLES)
    said = f"{caught.value} {caught.value.where} {caught.value.hint}"
    assert "weights 'NNPDF*/d02*' is keyed by a page" in said and "[ranking].weights" in said
    assert "'d02*' = 3.0" in said and "forge/rewrites/stats_forms.py" in said
    measures.refuse_page_weights(SimpleNamespace(ranking={"weights": {"d02*": 3.0, "/ana/d03*": 2.0}}, plot={}), [],
                                 [*OBSERVABLES, *("/" + o for o in OBSERVABLES)])


def test_each_chain_step_lists_its_weights_not_at_one():
    rows, values = cube_rows(missing=0.0)
    out = chain.rank(rows, ranking.settings_of({"metrics": {"chi2_sigma": 2.0, "tilt": 1.0, "log_dev_shrunk": 0.5},
                                                "category_weights": {"trend": 2.0}, "over_objects": "median"}), None, values)
    record = out.method.as_dict()
    [unequal] = [c for c in record["category"] if c["name"] == "metric weights not at 1"]
    assert unequal["value"] == ["chi2_sigma 2", "log_dev_shrunk 0.5"] and unequal["note"] == "every other metric 1 (1 of 3)"
    names = [c["name"] for c in record["category"]]
    assert names.index("metric weights not at 1") == 1                                # after the mean, before the rest
    assert [c["name"] for c in record["page_loss"]][1] == "weight of category trend"
    plain = chain.rank(rows, ranking.settings_of({}), None, values).method.as_dict()
    assert not [c for s in plain.values() for c in s if c["name"] == "metric weights not at 1"]


# ── round 57 P5: the explorer's data ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("table, weights", [
    ({}, None),
    ({"category_weights": {"compatibility": 3.0, "normalisation": 0.5}}, None),
    ({"over_objects": "linear", "over_categories": "cubic"}, {"ana/d01-x01-y01": 2.0, "ana/d02-x01-y01": 0.25}),
    ({"over_objects": "geometric", "over_categories": "max", "objects_by": "decorrelated"}, None),
], ids=["default", "category-weights", "observable-weights", "decorrelated"])
def test_costs_csv_and_explorer_json_give_back_each_points_loss(scratch, table, weights):
    """P5.1: the loss the chain recorded for each point is over_objects of over_categories over costs.csv with
    explorer.json's weights, to 1e-12."""
    import json
    from stats import explorer
    rows, values = cube_rows()
    ranked = chain.rank(rows, ranking.settings_of(table), weights, values)
    explorer.write(scratch, ranked, {"pair": ["ana/d01-x01-y01", "ana/d02-x01-y01"]})
    data = json.loads((scratch / explorer.EXPLORER).read_text(encoding="utf-8"))
    costs = explorer.read_costs(scratch / explorer.COSTS)
    again = explorer.reweighed(costs, data)
    assert data["follows"] == (table.get("objects_by") != "decorrelated") and data["groups"]["pair"] == ["ana/d01-x01-y01", "ana/d02-x01-y01"]
    assert data["split"] == {"ana/d01-x01-y01": 2, "ana/d02-x01-y01": 2}
    assert [p["point"] for p in data["points"]] == [p.point for p in ranked.points]
    for p in ranked.points:
        assert again[("", p.point)] == pytest.approx(p.loss, rel=1e-12, abs=0)
    assert {(r["point"], r["observable"]) for r in costs} <= {(r["point"], r["page"]) for r in rows}


def test_reweighing_a_category_is_the_chain_ranked_with_its_weight():
    """The page's arithmetic is the chain's: a category's weight moved in reweighed is the chain ranked with it."""
    from stats import explorer
    rows, values = cube_rows(missing=0.0)
    ranked = chain.rank(rows, ranking.settings_of({}), None, values)
    data = explorer.data_of(ranked)
    assert {"accuracy", "compatibility", "normalisation"} <= set(data["category_weights"])     # the weights move something
    moved = {**data["category_weights"], "accuracy": 4.0}
    again = explorer.reweighed(explorer.cost_rows(ranked.observations), data, category_weights=moved)
    truth = chain.rank(rows, ranking.settings_of({"category_weights": {"accuracy": 4.0}}), None, values)
    assert all(again[("", p.point)] == pytest.approx(p.loss, rel=1e-12, abs=0) for p in truth.points)


@pytest.mark.parametrize("table, said", [
    ({"aggregate": "fisher"}, '[ranking].aggregate is "fisher"'),
    ({"debias": True}, "[ranking].debias is on"),
    ({"over_objects": "median"}, '[ranking].over_objects is "median", a mean the page does not hold'),
    ({"objects_by": "decorrelated"}, '[ranking].objects_by is "decorrelated"'),
])
def test_a_chain_the_page_cannot_follow_says_why(table, said):
    from stats import explorer
    rows, values = cube_rows(missing=0.0)
    data = explorer.data_of(chain.rank(rows, ranking.settings_of(table), None, values))
    assert not data["follows"] and any(why.startswith(said) for why in data["why"]), data["why"]


def test_strata_ranked_apart_are_not_followed():
    from stats import explorer
    rows, values = cube_rows(missing=0.0)
    for row in rows:
        row["stratum"] = row["point"].split("_")[0]
    data = explorer.data_of(chain.rank(rows, ranking.settings_of({}), None, values))
    assert data["why"] == ["its strata are ranked apart, a leaderboard each"]


def test_coverage_any_ranks_a_point_over_what_it_has_and_marks_it():
    """A8, E3: a point missing an observable is ranked over the others, n of N in the leaderboard, named in the record."""
    from utilities.rank import rank as rankcmd
    rows, values = cube_rows(missing=0.0)
    rows = [r for r in rows if not (r["point"] == "py8_a_t1" and r["page"] == "ana/d03-x01-y01")]
    out = chain.rank(rows, ranking.settings_of({}), None, values)
    [p] = [p for p in out.points if p.point == "py8_a_t1"]
    assert p.rank is not None and (p.n_pages, p.of_pages) == (4, 5) and "ana/d03-x01-y01" not in p.pages
    assert all((q.n_pages, q.of_pages) == (5, 5) for q in out.points if q is not p)
    [said] = [c for c in out.method.as_dict()["order"] if c["name"] == "short of observables"]
    assert said["value"] == ["py8_a_t1 (4 of 5)"]
    board = rankcmd.leaderboard_of(out)
    assert rankcmd.observables(board[0]["pages"], board[0]["of_pages"]) in ("5 of 5", "4 of 5 *")
    assert rankcmd.observables(4, 5) == "4 of 5 *" and rankcmd.observables(5, 5) == "5 of 5"
    full = chain.rank(cube_rows(missing=0.0)[0], ranking.settings_of({}), None, values)
    assert not [c for c in full.method.as_dict()["order"] if c["name"] == "short of observables"]
