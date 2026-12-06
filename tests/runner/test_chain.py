"""stats/chain.py (round 42 P4, S-10 to S-13, V551): the ranking as a chain of registry means over a stat set's cube,
held to today's ranking (tests/runner/legacy_ranking.py, frozen at P3's end) to the last bit."""

from __future__ import annotations

import re
from pathlib import Path

import legacy_ranking

FRAMEWORK = Path(__file__).resolve().parents[2] / "framework"


def test_legacy_imports_and_the_framework_never_imports_it():
    """P4.1: the frozen ranking loads with the live registry, and no framework file names it."""
    assert callable(legacy_ranking.rank) and callable(legacy_ranking.settings_of)
    named = [str(p.relative_to(FRAMEWORK)) for p in FRAMEWORK.rglob("*.py")
             if re.search(r"\blegacy_ranking\b", p.read_text(encoding="utf-8"))]
    assert not named, named


# ── P4.2: the chain ───────────────────────────────────────────────────────────────────────────

import math

import numpy as np
import pytest

from stats import chain, metrics, presets, ranking, spec

OBSERVABLES = ["ana/d01-x01-y01", "ana/d02-x01-y01", "ana/d03-x01-y01", "ana/d04-x01-y01", "ana/d05-x01-y01"]
PDFS, TUNES, GENERATORS = ("a", "b", "c"), ("t1", "t2"), ("py8", "sh3")


def cube_rows(seed: int = 7, missing: float = 0.05) -> tuple[list[dict], dict]:
    """A set's rows (format 4: `page` the observable, no cell, a row a point and observable) of 12 points × 5
    observables, every metric of the default preset and the gates drawn about their thresholds, a few missing; and the
    points' values (pdf × tune × generator)."""
    rng = np.random.default_rng(seed)
    names = [*presets.ranking_metrics(), "chi2_ndf"]
    values = {f"{g}_{p}_{t}": {"generator": g, "pdf": p, "tune": t} for g in GENERATORS for p in PDFS for t in TUNES}
    rows = []
    for o in OBSERVABLES:
        for point in values:
            row = {"page": o, "cell": "", "object": "/" + o, "curve": point, "point": point, "reference": "data:x#/REF/" + o,
                   "is_reference": False, "ndf": 10}
            for name in names:
                good, bad = metrics.REGISTRY[name].thresholds or (0.0, 1.0)
                v = abs(float(rng.normal(good, (bad - good) * 0.8))) if name != "pull_autocorr" else float(rng.normal(0, 0.5))
                row[name] = math.nan if rng.random() < missing else v
            rows.append(row)
    return rows, values


SETTINGS = [{}, {"weights_by": "critic"}, {"over_pages": "median"}, {"cost": "mad"}, {"gates": True, "veto_loss": 1.5},
            {"weights": {"d02-*": 2.0, "d04-*": 0.5}}, {"metrics": {"chi2_sigma": 2.0, "log_dev_shrunk": 1.0, "tilt": 0.5}},
            {"cost": "minmax", "dominated": True}]


def same(a: float, b: float) -> bool:
    return (a != a and b != b) or a == b


@pytest.mark.parametrize("table", SETTINGS, ids=lambda t: ",".join(t) or "default")
def test_the_default_chain_is_todays_ranking_to_the_last_bit(table):
    """S-10's acceptance: on rows where pages and observables coincide, every loss, category, rank and marginal is
    today's (legacy_ranking, frozen at P3's end), `==` on floats."""
    rows, values = cube_rows()
    old = legacy_ranking.rank(rows, legacy_ranking.settings_of(table), None, values)
    new = chain.rank(rows, ranking.settings_of(table), None, values)
    assert [p.point for p in new.points] == [p.point for p in old.points]
    for a, b in zip(new.points, old.points):
        assert same(a.loss, b.loss) and a.rank == b.rank and a.vetoed == b.vetoed, (a.point, a.loss, b.loss)
        assert a.categories.keys() == b.categories.keys() and all(same(a.categories[k], b.categories[k]) for k in a.categories)
        assert a.pages.keys() == b.pages.keys() and all(same(a.pages[k], b.pages[k]) for k in a.pages)
    for m, n in zip(new.marginals, old.marginals):
        assert [(r.value, r.effect, r.level) for r in m.rows] == [(r.value, r.effect, r.level) for r in n.rows] or all(
            r.value == s.value and same(r.effect, s.effect) and same(r.level, s.level) for r, s in zip(m.rows, n.rows))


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


def test_over_pages_is_read_as_over_objects_and_the_record_says_so():
    st = ranking.settings_of({"over_pages": "median"})
    assert st.over_objects == "median" == st.over_pages and st.source("over_objects") == "[ranking]"
    assert st.read_as == {"over_pages": "over_objects"}
    rows, values = cube_rows(missing=0.0)
    [said] = [c for c in chain.rank(rows, st, None, values).method.as_dict()["pages"] if c["name"] == "over_pages"]
    assert "averaged by over_pages = median" in said["note"] and said["value"] == "median"


def test_over_pages_is_said_once_where_it_is_given():
    """X6: the stage's line, for the errand's [ranking] and for a plot set's own; none where over_objects is given."""
    from types import SimpleNamespace
    from runner import measures
    errand = SimpleNamespace(ranking={"over_pages": "median"},
                             plot={"sets": {"mine": {"points": ["all"], "ranking": {"over_pages": "linear"}},
                                            "both": {"points": ["all"], "ranking": {"over_pages": "linear", "over_objects": "rms"}}}})
    lines = measures.ranking_bridges(errand, ["mine", "both"])
    assert len(lines) == 2 and lines[0].startswith("stats: [ranking] over_pages: read as over_objects")
    assert lines[1].startswith("stats: [plot.sets.mine].ranking over_pages") and "round 44" in lines[1]
    assert ranking.settings_of({"over_pages": "median", "over_objects": "linear"}).over_objects == "linear"


@pytest.mark.parametrize("bad, where", [({"over_metrics": "rsm"}, "over_metrics"), ({"category_weights": {"compat": 1}}, "category_weights"),
                                        ({"priors": {"pdf": 2}}, "priors"), ({"objects_by": "pca"}, "objects_by"),
                                        ({"stratum_weights": "all"}, "stratum_weights"), ({"debias": "yes"}, "debias")])
def test_each_chain_key_is_checked_naming_itself(bad, where):
    from runner.errors import HeimdallError
    with pytest.raises(HeimdallError) as caught:
        ranking.settings_of(bad)
    assert where in str(caught.value.where)


# ── P4.3: coverage and within ─────────────────────────────────────────────────────────────────

def test_coverage_any_ranks_a_point_over_what_it_has_and_marks_it():
    """A8, E3: a point missing an observable is ranked over the others, n of N in the leaderboard, named in the record."""
    from runner import rankcmd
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


def test_within_gives_a_leaderboard_a_stratum_each_point_once():
    """A9, I2: a set's `within` makes a row's cell its point's stratum; a board each, its ranks from 1, a point in one."""
    rows, values = cube_rows(missing=0.0)
    one = spec.StatSet("w", within=("generator",))
    for r in rows:
        r["cell"] = spec.stratum(one, values[r["point"]])
    out = chain.rank(rows, ranking.settings_of({}), None, values)
    assert not out.flat and out.cells == ["generator=py8", "generator=sh3"]
    for cell in out.cells:
        mine = [p for p in out.points if p.cell == cell]
        assert len(mine) == 6 and sorted(p.rank for p in mine)[0] == 1
        assert {values[p.point]["generator"] for p in mine} == {cell.split("=")[1]}
    assert len({p.point for p in out.points}) == len(out.points) == 12
    [boards] = [c for c in out.method.as_dict()["order"] if c["name"] == "boards"]
    assert boards["value"] == "a stratum each" and "generator=py8" in boards["note"]
    assert spec.stratum(spec.StatSet("all"), values["py8_a_t1"]) == ""


def test_two_cells_are_never_one_board_whatever_their_objects():
    """No rule judges two cells alike by their objects' names and references; `_flat` is gone."""
    rows, values = cube_rows(missing=0.0)
    for r in rows:
        r["cell"] = "x" if r["point"].endswith("t1") else "y"     # the same observables, the same references
    out = chain.rank(rows, ranking.settings_of({}), None, values)
    assert not out.flat and not hasattr(ranking, "_flat")


# ── P4.5: the record ──────────────────────────────────────────────────────────────────────────

#: A changed value of each stat set key and where it is recorded: "record" (it moves a ranking's numbers, and the
#: ranking's record names it), "set" (it moves which points or curves are read: set.json, `described()`, holds it),
#: "drawing" (it moves no number). A key of `spec.KEYS` without a row fails the test by name.
CHANGED = {"objects": ((("d01-*", 3.0),), "record"), "groups": ((("pair", ("d01-*", "d02-*")),), "record"),
           "within": (("generator",), "record"), "ranking": ({"over_pages": "median"}, "record"),
           "where": ({"pdf": "a"}, "set"), "lens": ("raw", "set"), "like": ("plot:mine", "set"),
           "analyses": (("leaderboard",), "set"), "coverage": ("any", "one value"),
           "views": (("+forest", "-pareto"), "drawing"), "look": ({"bars": {"width": 2}}, "drawing")}


def ranked_as(one) -> object:
    """A built cube's rows ranked as the stage ranks set `one` (runner/measure.py, statstable.set_tables)."""
    rows, values = cube_rows(missing=0.0)
    for r in rows if one.within else ():
        r["cell"] = spec.stratum(one, values[r["point"]])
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
        moved = [(p.point, p.loss, p.rank, p.cell) for p in after.points] != [(p.point, p.loss, p.rank, p.cell) for p in before.points]
        was, now = before.method.as_dict(), after.method.as_dict()
        assert moved and now != was, key
        changed = [c for stage in now for c in now[stage] if c not in was[stage]]
        assert changed, key
    elif where == "set":
        assert one.described() != base.described(), key
    elif where == "drawing":
        assert one.described() == base.described() or key in ("views", "look")


def test_a_weights_glob_keyed_by_page_is_read_as_keyed_by_observable_and_said():
    """X6: `NNPDF*/d02*` matched a plot set's page; on a stat set it is read on the observable (`d02*`), said by the
    stage and in the record's line for each observable it weighs."""
    from types import SimpleNamespace
    from runner import measures
    rows, values = cube_rows(missing=0.0)
    st = ranking.settings_of({"weights": {"NNPDF*/d02*": 3.0}})
    weight, source, note = chain.weight_of("/ana/d02-x01-y01", "ana/d02-x01-y01", st, None)
    assert (weight, source) == (3.0, "[ranking]") and "read as keyed by observable ('d02*')" in note
    assert chain.weight_of("/ana/d01-x01-y01", "ana/d01-x01-y01", st, None)[0] == 1.0
    assert losses({"weights": {"NNPDF*/d02*": 3.0}}) == losses({"weights": {"d02*": 3.0}})
    lines = measures.ranking_bridges(SimpleNamespace(ranking={"weights": {"NNPDF*/d02*": 3.0, "d03*": 2.0}}, plot={}), [],
                                     OBSERVABLES)
    assert lines == ["stats: [ranking] weights 'NNPDF*/d02*' is keyed by a page: read as keyed by observable 'd02*' "
                     "(round 44 refuses it; its script rewrites it)"]


def test_each_chain_step_lists_its_weights_not_at_one_and_the_bridges_used():
    rows, values = cube_rows(missing=0.0)
    out = chain.rank(rows, ranking.settings_of({"metrics": {"chi2_sigma": 2.0, "tilt": 1.0, "log_dev_shrunk": 0.5},
                                                "category_weights": {"trend": 2.0}, "over_pages": "median"}), None, values)
    record = out.method.as_dict()
    [unequal] = [c for c in record["category"] if c["name"] == "metric weights not at 1"]
    assert unequal["value"] == ["chi2_sigma 2", "log_dev_shrunk 0.5"] and unequal["note"] == "every other metric 1 (1 of 3)"
    names = [c["name"] for c in record["category"]]
    assert names.index("metric weights not at 1") == 1                                # after the mean, before the rest
    assert [c["name"] for c in record["page_loss"]][1] == "weight of category trend"
    [bridge] = [c for c in record["pages"] if c["name"] == "over_pages read as over_objects"]
    assert bridge["source"] == "[ranking]" and "round 44 refuses it" in bridge["note"]
    plain = chain.rank(rows, ranking.settings_of({}), None, values).method.as_dict()
    assert not [c for s in plain.values() for c in s if c["name"] in ("metric weights not at 1", "over_pages read as over_objects")]
