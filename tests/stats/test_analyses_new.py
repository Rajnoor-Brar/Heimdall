"""stats/analyses' new tables (round 42 P5.2, S-15): categories, profiles, duets, slices and the marginals' rank spread,
each against an answer known on a built cube."""

from __future__ import annotations

import json
import math

import pytest

from core.primitives.errors import HeimdallError
from stats import analyses, chain, metrics, ranking
from stats.analyses import duets, robustness
from test_chain import OBSERVABLES, cube_rows


def ran(table: dict | None = None, narrowed=None):
    rows, values = cube_rows(missing=0.0)
    ranked = chain.rank(rows, ranking.settings_of(table or {}), None, values)
    return ranked, values, analyses.run(analyses.Inputs(rows, ranked, values), narrowed)[0]


def test_the_duet_is_its_matrixs_cell_wise_mean():
    ranked, values, results = ran()
    tables = results["duets"].tables
    assert set(tables) == {"generator-pdf", "generator-pdf.matrix", "generator-tune", "generator-tune.matrix", "pdf-tune",
                           "pdf-tune.matrix", "generator-pdf.observables", "generator-tune.observables",
                           "pdf-tune.observables"}
    for name in [n for n in tables if not n.endswith((".matrix", ".observables"))]:
        q, r = name.split("-")
        cells = [c for c in tables[name].rows if c["axis"] == ""]
        matrix = tables[f"{name}.matrix"].rows
        rest = {"generator": 2, "pdf": 3, "tune": 2}[({"generator", "pdf", "tune"} - {q, r}).pop()]
        assert len({(m["panel_row"], m["panel_column"]) for m in matrix}) == rest        # a panel a value of the rest
        for c in cells:
            panels = [m["loss"] for m in matrix if m[q] == c["q"] and m[r] == c["r"]]
            assert len(panels) == rest and math.isclose(c["mean"], sum(panels) / rest, rel_tol=1e-12), (name, c)
            assert c["best"] == min(panels) and c["worst"] == max(panels)
            least = min((m for m in matrix if m[q] == c["q"] and m[r] == c["r"]), key=lambda m: m["loss"])
            assert least["best_point"] == c["best_point"]                  # a matrix cell names its point (its marks)


def test_an_axis_section_is_its_values_best_mean_and_worst():
    ranked, values, results = ran()
    rows = results["duets"].tables["pdf-tune"].rows
    for c in [c for c in rows if c["axis"] == "pdf"]:
        losses = [p.loss for p in ranked.points if values[p.point]["pdf"] == c["q"]]
        assert c["points"] == 4 and c["best"] == min(losses) and c["worst"] == max(losses)
        assert math.isclose(c["mean"], sum(losses) / 4, rel_tol=1e-12)


def test_the_rest_splits_nearest_eight_to_twelve_on_both_axes():
    assert duets.split({"a": 3, "b": 4, "c": 2, "d": 5}) == (("a", "b"), ("c", "d"), ())
    assert duets.split({"g": 2}) == ((), ("g",), ())
    assert duets.split({"g": 2, "h": 30}) == (("g",), ("h",), ())        # two: a grid, as they are


def test_an_unfittable_split_averages_the_smallest_and_says_so(monkeypatch):
    assert duets.split({"a": 13, "b": 13, "c": 2}) == (("a",), ("b",), ("c",))
    rows, values = cube_rows(missing=0.0)
    wide = {p: {**v, "x": str(k), "y": str(k), "z": str(k % 2)} for k, (p, v) in enumerate(values.items())}
    ranked = chain.rank(rows, ranking.settings_of({}), None, wide)
    every = {q: [str(k) for k in range(13)] for q in ("x", "y")}
    every |= {"z": ["0", "1"], "generator": ["py8", "sh3"], "pdf": ["a", "b", "c"], "tune": ["t1", "t2"]}
    i = analyses.Inputs(rows, ranked, wide)
    monkeypatch.setattr(duets, "quantities", lambda _: every)         # 13 values: more than the cube's 12 points
    said = dict(duets.run(i).choices)
    assert "averaged over" in said["generator-pdf"] and "Q3b" in said["generator-pdf"]


def test_a_profiles_best_is_the_min_over_its_rest():
    ranked, values, results = ran()
    rows = results["profiles"].tables["pdf"].rows
    for r in [r for r in rows if r["of"] == "loss"]:
        rest = [p for p in ranked.points if values[p.point]["pdf"] == r["value"]]
        assert r["best"] == min(p.loss for p in rest) and r["worst"] == max(p.loss for p in rest)
        assert r["best_point"] == min(rest, key=lambda p: p.loss).point and r["points"] == 4
    assert {r["of"] for r in rows} >= {"loss", *ranked.points[0].values} and len(ranked.points[0].values) > 1


def test_a_points_categories_are_the_rankings():
    ranked, values, results = ran()
    table = results["categories"].tables[""]
    first = ranked.points[0]
    row = next(r for r in table.rows if r["point"] == first.point)
    for k, v in first.categories.items():
        name = metrics.CATEGORIES[k]
        assert row[name] == v and row[f"{name} share"] == first.shares[k]


def test_a_slices_loss_is_its_points_mean_and_worst_holds_the_leaders_worst():
    ranked, values, results = ran()
    tables = results["slices"].tables
    assert set(tables) == {*OBSERVABLES, "worst"}
    page = OBSERVABLES[0]
    row = next(r for r in tables[page].rows if r["quantity"] == "pdf" and r["value"] == "a")
    mine = [p.pages[page] for p in ranked.points if values[p.point]["pdf"] == "a"]
    assert row["points"] == 4 and math.isclose(row["loss"], sum(mine) / 4, rel_tol=1e-9)
    leader = ranked.points[0]
    worst = tables["worst"].rows
    assert [w["observable"] for w in worst] == sorted(leader.pages, key=lambda o: -leader.pages[o])
    assert all(w["point"] == leader.point for w in worst)


def test_a_marginal_holds_its_values_rank_spread():
    ranked, values, results = ran()
    for r in results["marginals"].tables[""].rows:
        ranks = sorted(p.rank for p in ranked.points if p.rank is not None and values[p.point][r["quantity"]] == r["value"])
        assert (r["rank_best"], r["rank_worst"]) == (ranks[0], ranks[-1])
        mid = len(ranks) // 2
        assert r["rank_median"] == (ranks[mid] if len(ranks) % 2 else (ranks[mid - 1] + ranks[mid]) / 2)
        assert r["rank_16"] <= r["rank_median"] <= r["rank_84"]


def test_the_duets_need_two_varied_quantities():
    rows, values = cube_rows(missing=0.0)
    one = {p: {"pdf": v["pdf"]} for p, v in values.items()}
    ranked = chain.rank(rows, ranking.settings_of({}), None, one)
    ids, left = analyses.chosen(ranked.settings, one)
    assert "duets" not in ids and left["duets"] == "fewer than two quantities are varied" and "profiles" in ids


def test_a_log_mean_is_the_marginals_mean_in_ln_turned_back_and_one_far_point_does_not_swamp_it():
    from stats.analyses.common import log_mean
    from stats.analyses.marginals import DELTA
    assert math.isclose(log_mean([(1.0, 1.0), (100.0, 1.0)]), math.sqrt((1 + DELTA) * (100 + DELTA)) - DELTA, rel_tol=1e-12)
    assert math.isclose(log_mean([(2.0, 3.0), (2.0, 1.0)]), 2.0, rel_tol=1e-12) and math.isnan(log_mean([]))
    ranked, values, results = ran()
    for r in [r for r in results["profiles"].tables["pdf"].rows if r["of"] == "loss"]:
        rest = [p.loss for p in ranked.points if values[p.point]["pdf"] == r["value"]]
        assert math.isclose(r["log_mean"], log_mean((x, 1.0) for x in rest), rel_tol=1e-12) and r["log_mean"] <= r["mean"]
    cells = [c for c in results["duets"].tables["pdf-tune"].rows if c["axis"] == ""]
    assert all(c["best"] <= c["log_mean"] <= c["mean"] for c in cells)


# ── round 44 P1: sensitivity, correlations, robustness, pareto, ensemble ─────────────────────────────────────────

def grid(*sizes):
    """Every combination of quantities q0, q1, … with `sizes` values: their tags."""
    import itertools
    return [dict(zip((f"q{k}" for k in range(len(sizes))), map(str, combo)))
            for combo in itertools.product(*(range(n) for n in sizes))]


def every_of(tags):
    return {q: sorted({t[q] for t in tags}) for q in tags[0]}


def test_sensitivity_a_quantity_that_alone_moves_the_loss_has_it_all_by_either_method():
    from stats.analyses import sensitivity
    tags = grid(3, 2, 2)
    ell = [1.7 * int(t["q0"]) ** 2 for t in tags]
    rows = {r["term"]: r for r in sensitivity.decompose(ell, tags, every_of(tags))}
    assert rows["q0"]["method"] == "matched" and abs(rows["q0"]["share"] - 1) < 1e-9
    assert all(abs(r["share"]) < 1e-9 for t, r in rows.items() if t != "q0")
    unequal = [t for t in grid(3, 2) for _ in range(1 + int(t["q1"]))]       # proportional counts: not full, orthogonal
    ell = [1.7 * int(t["q0"]) ** 2 for t in unequal]
    rows = {r["term"]: r for r in sensitivity.decompose(ell, unequal, every_of(unequal))}
    assert rows["q0"]["method"] == "anova" and abs(rows["q0"]["share"] - 1) < 1e-9


def test_sensitivity_on_a_balanced_grid_anova_is_the_matched_effects():
    import numpy as np
    from stats.analyses import sensitivity
    tags = grid(3, 2, 2) * 2
    ell = list(np.random.default_rng(5).normal(size=len(tags)))
    every = every_of(tags)
    (a, method), m = sensitivity.anova(ell, tags, every), sensitivity.matched(ell, tags, every)
    assert method == "anova"
    assert set(a) == set(m) and all(abs(a[t][1] - m[t][1]) < 1e-9 and a[t][0] == m[t][0] for t in m)


def test_sensitivity_type_two_sums_on_an_unbalanced_set_are_the_nested_fits():
    import numpy as np
    from stats.analyses import sensitivity
    tags = [t for t in grid(3, 2) for _ in range(1 + (int(t["q0"]) + 2 * int(t["q1"])) % 3)]
    ell = np.random.default_rng(9).normal(size=len(tags))

    def rss(*terms):
        cols = [np.ones(len(tags))]
        for term in terms:
            levels = [sorted({tuple(t[q] for q in term) for t in tags})[1:]][0]
            cols += [np.array([float(tuple(t[q] for q in term) == lv) for t in tags]) for lv in levels]
        x = np.column_stack(cols)
        beta = np.linalg.lstsq(x, ell, rcond=None)[0]
        return float(((ell - x @ beta) ** 2).sum())
    # dummies of a pair's cells span its interaction with both mains: RSS of the full model is the cells' model
    got, _ = sensitivity.anova(list(ell), tags, every_of(tags))
    assert abs(got["q0"][1] - (rss(("q1",)) - rss(("q0",), ("q1",)))) < 1e-9
    assert abs(got["q1"][1] - (rss(("q0",)) - rss(("q0",), ("q1",)))) < 1e-9
    assert abs(got["q0 × q1"][1] - (rss(("q0",), ("q1",)) - rss(("q0", "q1")))) < 1e-9


def test_sensitivity_too_few_points_drop_the_interactions_then_say_not_estimable():
    from stats.analyses import sensitivity
    tags = [{"q0": "0", "q1": "0"}, {"q0": "1", "q1": "0"}, {"q0": "0", "q1": "1"}, {"q0": "1", "q1": "1"},
            {"q0": "0", "q1": "0"}][:4] + [{"q0": "2", "q1": "0"}]     # 5 points, 6 cells: the pair saturates
    got, method = sensitivity.anova([0.1, 0.4, 0.2, 0.9, 0.3], tags, every_of(tags))
    assert method == "anova, main effects" and set(got) == {"q0", "q1"}
    two = [{"q0": "a", "q1": "x"}, {"q0": "b", "q1": "y"}]                 # the stage's fixture: two points, confounded
    got, why = sensitivity.anova([-0.5, 0.3], two, every_of(two))
    assert got == {} and why.startswith("not estimable")
    assert sensitivity.decompose([-0.5, 0.3], two, every_of(two)) == []


def test_sensitivity_a_pairs_df_is_what_its_points_estimate():
    """3 × 3 with one stratum empty: the interaction's nominal 4 df, 3 estimable (statsmodels says 4)."""
    import numpy as np
    from stats.analyses import sensitivity
    tags = [t for t in grid(3, 3) for _ in range(2) if (t["q0"], t["q1"]) != ("2", "2")]
    ell = list(np.random.default_rng(2).normal(size=len(tags)))
    got, _ = sensitivity.anova(ell, tags, every_of(tags))
    assert (got["q0"][0], got["q1"][0], got["q0 × q1"][0]) == (2, 2, 3)
    rows = {r["term"]: r for r in sensitivity.decompose(ell, tags, every_of(tags))}
    assert rows["q0 × q1"]["empty_strata"] == 1


def test_sensitivity_is_anova_lm_on_a_full_rank_design_and_bounded_where_one_is_not():
    import numpy as np
    import pandas as pd
    import statsmodels.formula.api as smf
    from statsmodels.stats.anova import anova_lm
    from stats.analyses import sensitivity
    tags = [t for t in grid(3, 2) for _ in range(1 + (int(t["q0"]) + 2 * int(t["q1"])) % 3)]
    ell = np.random.default_rng(9).normal(size=len(tags))
    frame = pd.DataFrame({"ell": ell, "q0": [t["q0"] for t in tags], "q1": [t["q1"] for t in tags]})
    table = anova_lm(smf.ols("ell ~ C(q0) + C(q1) + C(q0):C(q1)", data=frame).fit(), typ=2)
    got, _ = sensitivity.anova(list(ell), tags, every_of(tags))
    for term, name in (("C(q0)", "q0"), ("C(q1)", "q1"), ("C(q0):C(q1)", "q0 × q1")):
        assert abs(got[name][1] - table.loc[term, "sum_sq"]) < 1e-9 and got[name][0] == table.loc[term, "df"]
    rng = np.random.default_rng(1)                  # the copy's antikt set's shape: 6 × 6, 22 strata held, 24 points
    held = [grid(6, 6)[k] for k in sorted(rng.choice(36, 22, replace=False))]
    sparse = held + held[:2]
    ell = list(rng.normal(size=len(sparse)) * 0.3 + [int(t["q0"]) ** 2 for t in sparse])
    rows = sensitivity.decompose(ell, sparse, every_of(sparse))
    assert all(0 <= r["share"] <= 1 + 1e-12 for r in rows)          # anova_lm's Wald sums gave pdf 2.16 of the total


def test_sensitivity_runs_on_a_set_and_says_its_method():
    ranked, values, results = ran()
    rows = results["sensitivity"].tables[""].rows
    assert {r["term"] for r in rows} >= {"generator", "pdf", "tune", "generator × pdf", "residual"}
    assert {r["method"] for r in rows} == {"matched"} and abs(sum(r["share"] for r in rows) - 1) < 1e-9
    assert {r["observable"] for r in results["sensitivity"].tables["observables"].rows} == set(OBSERVABLES)
    assert "full grid" in dict(results["sensitivity"].choices)["sensitivity"]


def test_correlations_duplicated_observables_have_rho_one_and_merge_first():
    rows, values = cube_rows(missing=0.0)
    twin = [{**r, "page": "ana/twin", "object": "/ana/twin"} for r in rows if r["page"] == OBSERVABLES[2]]
    ranked = chain.rank(rows + twin, ranking.settings_of({}), None, values)
    result = analyses.REGISTRY["correlations"].run(analyses.Inputs(rows + twin, ranked, values))
    rho = {(r["a"], r["b"]): r for r in result.tables["observables"].rows}
    assert rho[(OBSERVABLES[2], "ana/twin")]["rho"] == 1.0 and rho[(OBSERVABLES[2], "ana/twin")]["n"] == 12
    first = sorted(r["leaf"] for r in result.tables["observables.tree"].rows if r["parent"] == len(OBSERVABLES) + 1)
    assert first == sorted([OBSERVABLES[2], "ana/twin"])


def test_correlations_a_constant_metric_is_nan_with_its_n_and_said_and_words_are_left_out():
    rows, values = cube_rows(missing=0.0)
    rows = [{**r, "tilt": 0.5} for r in rows]
    ranked = chain.rank(rows, ranking.settings_of({}), None, values)
    result = analyses.REGISTRY["correlations"].run(analyses.Inputs(rows, ranked, values))
    tilt = next(r for r in result.tables["metrics"].rows if r["a"] == "tilt" and r["b"] == "chi2_ndf")
    assert math.isnan(tilt["rho"]) and tilt["n"] == 60
    said = dict(result.choices)
    assert "tilt" in said["metrics"] and said["quantities"] == "left out, its values words: generator, pdf, tune"
    numbered = {p: {**v, "seed": str(k % 3)} for k, (p, v) in enumerate(values.items())}
    ranked = chain.rank(rows, ranking.settings_of({}), None, numbered)
    got = analyses.REGISTRY["correlations"].run(analyses.Inputs(rows, ranked, numbered)).tables["quantities"].rows
    assert {r["a"] for r in got} == {"seed"} and {r["b"] for r in got} >= {"loss", "chi2_ndf"}


def robust(table: dict | None = None, rows=None, seed: int = 7):
    rows, values = rows or cube_rows(missing=0.0)
    ranked = chain.rank(rows, ranking.settings_of({"bootstrap": 20, **(table or {})}), None, values)
    return analyses.REGISTRY["robustness"].run(analyses.Inputs(rows, ranked, values, seed=seed))


def test_robustness_a_point_best_on_every_observable_leads_every_resample():
    rows, values = cube_rows(missing=0.0)
    lead = next(iter(values))
    rows = [{**r, **{n: 0.0 for n in r if n in metrics.REGISTRY and n != "chi2_ndf"}, "chi2_ndf": 1.0}
            if r["point"] == lead else r for r in rows]
    got = {r["point"]: r for r in robust(rows=(rows, values)).tables[""].rows}
    assert got[lead]["p_best"] == 1.0 and got[lead]["rank_84"] == 1.0
    assert sum(r["p_best"] for r in got.values()) == 1.0


def test_robustness_is_the_same_twice_and_moves_with_its_seed_and_its_b():
    first, again = robust(), robust()
    assert first.tables[""].rows == again.tables[""].rows and first.tables["chains"].rows == again.tables["chains"].rows
    assert robust(seed=8).tables[""].rows != first.tables[""].rows
    assert robust({"bootstrap": 40}).tables[""].rows != first.tables[""].rows
    assert all(r["resamples"] == 20 for r in first.tables[""].rows)


def test_robustness_tau_b_of_the_recorded_chain_against_itself_is_one():
    rows, values = cube_rows(missing=0.0)
    ranked = chain.rank(rows, ranking.settings_of({}), None, values)
    recorded = robustness.ranks_of(ranked)
    tau, n, moved = robustness.against(recorded, recorded)
    assert tau == pytest.approx(1.0, abs=1e-12) and n == len(recorded) and moved == ""
    chains = robust().tables["chains"].rows
    assert [c["alternative"] for c in chains] == [f"{s} = {m}" for s in robustness.STEPS for m in robustness.MEANS]
    weighted = robust({"metrics": {"chi2_ndf": 2.0, "log_yield_ratio": 1.0}}).tables["chains"].rows
    assert weighted[-1]["alternative"] == "metric weights at 1" and weighted[-1]["changed"] == "chi2_ndf 2"


def test_robustness_a_drawn_twice_observable_counts_twice():
    rows = [{"page": "a", "point": "p"}, {"page": "b", "point": "p"}]
    got, weights = robustness.resampled(rows, ["a", "a"], {"a": 2.0})
    assert [r["page"] for r in got] == ["a", "a#2"] and weights == {"a": 2.0, "a#2": 2.0}


def test_robustness_bootstrap_is_in_the_record_and_its_table(tmp_path):
    from plots import statstable
    rows, values = cube_rows(missing=0.0)

    def made(b: int):
        out = tmp_path / str(b)
        out.mkdir()
        statstable.set_tables(rows, out, ranking={"bootstrap": b}, values=values, seed=7)
        record = json.loads((out / "statistics.json").read_text())
        return ([c for c in record["method"]["analyses"] if c["name"] == "bootstrap"],
                (out / "robustness.csv").read_text())
    (twenty, table20), (forty, table40) = made(20), made(40)
    assert twenty[0]["value"] == 20 and forty[0]["value"] == 40 and table20 != table40
    assert (tmp_path / "20" / "robustness" / "chains.csv").is_file()


def test_robustness_bootstrap_is_twenty_or_more():
    with pytest.raises(HeimdallError):
        ranking.settings_of({"bootstrap": 19})
    assert ranking.settings_of({}).bootstrap == 200


def test_pareto_a_built_set_of_three_fronts_gives_them():
    from stats.analyses import pareto
    costs = [{"a": 0, "b": 3}, {"a": 3, "b": 0}, {"a": 1, "b": 1},          # front 1: a trade-off of three
             {"a": 1, "b": 4}, {"a": 2, "b": 2},                            # front 2: each beaten by front 1 alone
             {"a": 3, "b": 3}, {}]                                          # front 3; no cost, no front
    assert pareto.fronts(costs) == [1, 1, 1, 2, 2, 3, None]


def test_pareto_dominated_is_the_old_pairwise_rule_on_random_boards():
    """The leaderboard's `dominated` reads front 1: the same points as round 42's pairwise rule (`order.mark_dominated`),
    over ties, missing categories, NaN and two boards."""
    import random
    from types import SimpleNamespace
    from stats.analyses import pareto
    draw = random.Random(3)
    for _ in range(200):
        points = [SimpleNamespace(point=f"p{k}", stratum=draw.choice("xy"), dominated=None,
                                  categories={c: draw.choice([0.0, 1.0, 2.0, math.nan]) for c in "abc" if draw.random() < 0.8})
                  for k in range(draw.randint(1, 9))]

        def old(p):
            mine = p.categories
            return any(q is not p and q.stratum == p.stratum and q.categories and all(
                q.categories.get(k, math.inf) <= v for k, v in mine.items()) and any(
                q.categories.get(k, math.inf) < v for k, v in mine.items()) for q in points) if mine else None
        want = [old(p) for p in points]
        pareto.mark(SimpleNamespace(points=points))
        assert [p.dominated for p in points] == want


def test_pareto_runs_on_a_set_and_over_its_groups():
    rows, values = cube_rows(missing=0.0)
    ranked = chain.rank(rows, ranking.settings_of({"dominated": True}), None, values)
    groups = {"first": OBSERVABLES[:2], "rest": OBSERVABLES[2:]}
    result = analyses.REGISTRY["pareto"].run(analyses.Inputs(rows, ranked, values, groups=groups))
    fronts = {r["point"]: r["front"] for r in result.tables[""].rows}
    assert {p.point for p in ranked.points if p.dominated is False} == {p for p, f in fronts.items() if f == 1}
    by_group = result.tables["groups"].rows
    assert {r["front"] for r in by_group} >= {1} and set(by_group[0]) == {"point", "stratum", "front", "first", "rest"}
    p = ranked.points[0]
    assert math.isclose(by_group[0]["first"], (sum(p.pages[o] ** 2 for o in OBSERVABLES[:2]) / 2) ** 0.5, rel_tol=1e-12)
    assert "groups" in dict(result.choices)


def test_ensemble_depth_by_ranks_is_the_pairwise_formula_on_a_set_of_eight():
    import itertools
    import random
    from stats.analyses import ensemble
    draw = random.Random(11)
    curves = {f"p{k}": {(b, b + 1): float(draw.choice(range(5))) for b in range(6) if draw.random() < 0.9}
              for k in range(8)}                                         # ties and a missing bin or two

    def brute(p):
        held = []
        for b, y in curves[p].items():
            others = [q for q in curves if b in curves[q]]
            if len(others) < 3:
                continue
            pairs = list(itertools.combinations(others, 2))
            held.append(sum(min(curves[j][b], curves[k][b]) <= y <= max(curves[j][b], curves[k][b]) for j, k in pairs)
                        / len(pairs))
        return sum(held) / len(held)
    got = ensemble.depths(curves)
    assert all(math.isclose(got[p], brute(p), rel_tol=1e-12) for p in curves)


def test_ensemble_a_planted_outlier_is_the_least_deep_and_flagged():
    import random
    from types import SimpleNamespace
    from stats.analyses import ensemble
    draw = random.Random(4)
    bins = [(b, b + 1.0) for b in range(10)]
    curves = {o: {f"p{k}": [(lo, hi, 1.0 + 0.1 * draw.gauss(0, 1)) for lo, hi in bins] for k in range(12)}
              for o in ("a/d01", "a/d02")}
    for o in curves:
        curves[o]["odd"] = [(lo, hi, 3.0) for lo, hi in bins]
    points = [SimpleNamespace(point=p, stratum="") for p in curves["a/d01"]]
    i = SimpleNamespace(curves=curves, ranked=SimpleNamespace(points=points))
    result = ensemble.run(i)
    rows = {r["point"]: r for r in result.tables[""].rows}
    assert min(rows, key=lambda p: rows[p]["depth"]) == "odd"
    assert {p for p, r in rows.items() if r["flagged"]} == {"odd"} and rows["odd"]["observables"] == 2
    assert [r["curves"] for r in result.tables["a/d01"].rows] == [13] * 10
    assert "odd" in dict(result.choices)["flagged"]


def test_ensemble_reads_the_stores_bins():
    from plots import measure
    entries = [(p, "ana/d01", {"measured": [[0, 1, y + k, 0.1, 1, 0.1], [1, 2, y, 0.1, 1, 0.1]]})
               for k, (p, y) in enumerate((("a", 1.0), ("b", 1.5), ("c", 2.0), ("d", 9.0)))]
    entries.append(("e", "ana/d02", {"set_level": True, "curve": [[0, 1, 2.0, 0.1]]}))
    assert measure.curves_of(entries) == {"ana/d01": {p: [(0, 1, e["measured"][0][2]), (1, 2, e["measured"][1][2])]
                                                      for p, _, e in entries[:4]}, "ana/d02": {"e": [(0, 1, 2.0)]}}
