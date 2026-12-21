"""The scoring engine (framework/stats/ranking.py): rows in, scores out. The rows are written by hand, so each number is
checked against a hand calculation, and the properties the plan names are tested as properties."""

from __future__ import annotations

from dataclasses import replace

import math

import pytest

from core.primitives.errors import HeimdallError
from stats import metrics, presets, ranking

NAN = float("nan")


def row(point, page="p", stratum="c", obj="run/pt/jet", ndf=10, reference=False, **values):
    base = {name: 0.0 for name in ("log_yield_ratio", "log_dev_shrunk", "tilt", "peak_pull2")}
    base["chi2_ndf"] = 1.0
    return {"stratum": stratum, "page": page, "object": obj, "point": point, "curve": point, "is_reference": reference,
            "ndf": ndf, **base, **values}


def two_categories():
    """chi2_ndf (compatibility) and norm (normalisation): two categories of one metric each."""
    return ranking.settings_of({"metrics": ["chi2_ndf", "log_yield_ratio"]})


def test_the_default_settings_score_the_five_default_metrics_at_weight_one():
    st = ranking.settings_of()
    assert set(st.metrics) == set(presets.ranking_metrics())
    assert set(st.metrics.values()) == {1.0}
    assert st.cost == "thresholds" and st.over_objects == "rms" and st.aggregate == "rms"


@pytest.mark.parametrize("bad", [{"metrics": ["chi2_nfd"]}, {"over_objects": "rsm"}, {"cost": "zscore"},
                                 {"thresholds": {"nrom": [0.1, 0.2]}}, {"metrics": {"log_yield_ratio": 0.0}}, {"aggregate": "borda"}])
def test_a_wrong_name_or_a_scoreless_choice_is_refused_by_name(bad):
    with pytest.raises(HeimdallError):
        ranking.settings_of(bad)


def test_a_set_s_score_table_is_laid_over_the_run_s():
    st = ranking.settings_of(ranking.overlaid({"over_objects": "rms", "veto_loss": 3.0}, {"over_objects": "median"}))
    assert st.over_objects == "median" and st.veto_loss == 3.0


def test_a_perfect_curve_scores_zero_and_a_point_at_bad_scores_one_per_metric():
    rows = [row("good"), row("bad", chi2_ndf=3.0, log_yield_ratio=0.15)]
    out = {p.point: p for p in ranking.rank(rows, two_categories()).points}
    assert out["good"].loss == 0.0
    assert out["bad"].loss == pytest.approx(1.0)                         # both at their `bad` threshold: cost 1 each


def test_the_loss_is_the_rms_over_purposes_of_the_rms_within_each():
    rows = [row("a", chi2_ndf=2.0, log_yield_ratio=0.0)]          # chi2: z = (2−1)/(3−1) = 0.5, c = log2(1.5); norm: 0
    (p,) = ranking.rank(rows, two_categories()).points
    assert p.loss == pytest.approx(math.sqrt((math.log2(1.5) ** 2 + 0.0) / 2))
    assert p.categories == pytest.approx({"compatibility": math.log2(1.5), "normalisation": 0.0})


def test_the_shares_of_the_loss_sum_to_one_and_name_the_purpose_that_costs():
    rows = [row("a", chi2_ndf=3.0, log_yield_ratio=0.02)]                             # chi2 at bad: 1; norm at good: 0
    (p,) = ranking.rank(rows, two_categories()).points
    assert p.shares["compatibility"] == pytest.approx(1.0) and p.shares["normalisation"] == pytest.approx(0.0)
    assert sum(p.shares.values()) == pytest.approx(1.0)


def test_metrics_of_one_purpose_weigh_one_purpose_not_one_each():
    shape = [n for n, m in metrics.REGISTRY.items() if m.category == "accuracy" and n in presets.ranking_metrics()]
    others = [n for n, m in metrics.REGISTRY.items() if m.category == "compatibility" and n in presets.ranking_metrics()]
    assert shape and others
    values = {n: metrics.REGISTRY[n].thresholds[1] for n in shape}        # every shape metric at bad: cost 1
    one = ranking.settings_of({"metrics": [*shape[:1], *others]})
    all_ = ranking.settings_of({"metrics": [*shape, *others]})
    r = [row("a", chi2_ndf=1.0, **values)]
    assert ranking.rank(r, one).points[0].loss == pytest.approx(ranking.rank(r, all_).points[0].loss)


def test_a_metric_weight_counts_within_its_category():
    first, second = [n for n, m in metrics.REGISTRY.items() if m.category == "accuracy" and n in presets.ranking_metrics()]   # 02's pair
    bad, good = metrics.REGISTRY[first].thresholds[1], metrics.REGISTRY[second].thresholds[0]
    st = ranking.settings_of({"metrics": {first: 3.0, second: 1.0, "tilt": 9.0}})
    # costs 1 (weight 3) and 0 (weight 1): the category is √((3·1 + 1·0) / 4); tilt is another category, its weight does not leak
    (p,) = ranking.rank([row("a", **{first: bad, second: good, "tilt": 0.0})], st).points
    assert p.categories["accuracy"] == pytest.approx(math.sqrt(0.75)) and p.categories["trend"] == 0.0


def test_a_points_values_are_the_median_over_its_pages_of_each_scored_default_and_shown_metric():
    rows = [row("a", page=f"p{i}", chi2_sigma=v, n_eff=e) for i, (v, e) in enumerate([(1.0, 500.0), (3.0, NAN), (8.0, 900.0)])]
    (p,) = ranking.rank(rows, ranking.settings_of(CHI2)).points
    assert p.values["chi2_sigma"] == 3.0 and p.values["n_eff"] == pytest.approx(700.0)      # NaN skipped
    told = {n for n, m in metrics.REGISTRY.items() if n in presets.ranking_metrics() or m.shown}
    assert set(p.values) == told | set(CHI2["metrics"]) and math.isnan(p.values["poisson_dev"])   # the scored ones too


def test_adding_a_curve_leaves_the_others_threshold_scores_unchanged():
    rows = [row("a", chi2_ndf=2.0, log_yield_ratio=0.05), row("b", chi2_ndf=1.2, log_yield_ratio=0.01)]
    before = {p.point: p.loss for p in ranking.rank(rows, two_categories()).points}
    more = rows + [row("c", chi2_ndf=40.0, log_yield_ratio=0.9)]
    after = {p.point: p.loss for p in ranking.rank(more, two_categories()).points}
    assert after["a"] == before["a"] and after["b"] == before["b"]


def test_a_pool_normalisation_changes_when_a_curve_is_added_and_says_so():
    rows = [row("a", chi2_ndf=2.0), row("b", chi2_ndf=4.0), row("c", chi2_ndf=3.0)]
    st = ranking.settings_of({"metrics": ["chi2_ndf"], "cost": "minmax"})
    first = {p.point: p.loss for p in ranking.rank(rows, st).points}
    second = {p.point: p.loss for p in ranking.rank(rows + [row("d", chi2_ndf=40.0)], st).points}
    assert first == {"a": 0.0, "b": 1.0, "c": 0.5}
    assert second["b"] != first["b"]                                     # one wild curve compressed the rest


def test_points_of_different_cells_are_scored_apart():
    rows = [row("a", stratum="x", chi2_ndf=1.0), row("a", stratum="y", chi2_ndf=3.0)]
    out = {(p.stratum, p.point): p.loss for p in ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"]})).points}
    assert out == {("x", "a"): 0.0, ("y", "a"): pytest.approx(1.0)}


def test_a_page_s_reference_row_is_not_scored():
    rows = [row("ref", reference=True), row("a", chi2_ndf=3.0)]
    out = ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"]}))
    assert [p.point for p in out.points] == ["a"]


def test_pages_against_data_win_over_pages_against_a_curve():
    rows = [row("ref", page="vs_curve", reference=True), row("a", page="vs_curve", chi2_ndf=3.0),
            row("a", page="vs_data", chi2_ndf=1.0)]
    (p,) = ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"]})).points
    assert set(p.pages) == {"vs_data"} and p.loss == 0.0


def test_the_worst_page_and_the_veto():
    rows = [row("a", page="good", chi2_ndf=1.0), row("a", page="awful", chi2_ndf=9.0)]
    st = ranking.settings_of({"metrics": ["chi2_ndf"], "veto_loss": 2.0})
    (p,) = ranking.rank(rows, st).points
    assert p.worst_page == "awful" and p.worst_loss == pytest.approx(math.log2(5.0))     # z = (9−1)/2 = 4, c = log2(5)
    assert p.vetoed is True
    assert ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"], "veto_loss": 5.0})).points[0].vetoed is False
    assert ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"]})).points[0].vetoed is False


def test_page_weights_by_figure_and_by_glob_and_the_figure_wins():
    rows = [row("a", page="p1", obj="run/pt/jet_pt", chi2_ndf=1.0), row("a", page="p2", obj="run/pt/mass", chi2_ndf=3.0)]
    st = ranking.settings_of({"metrics": ["chi2_ndf"], "weights": {"jet_*": 3.0}})
    assert ranking.rank(rows, st).points[0].loss == pytest.approx(math.sqrt((3 * 0 + 1 * 1) / 4))    # rms: Σw l² / Σw
    by_figure = ranking.rank(rows, st, page_weights={"p1": 1.0, "p2": 1.0}).points[0].loss
    assert by_figure == pytest.approx(math.sqrt(0.5))
    assert ranking.page_weight("run/pt/jet_pt", "p1", st, None) == 3.0
    assert ranking.page_weight("run/pt/mass", "p2", st, None) == 1.0


def test_the_mean_is_a_setting_median_ignores_one_bad_page():
    rows = [row("a", page=f"p{i}", chi2_ndf=1.0) for i in range(4)] + [row("a", page="bad", chi2_ndf=9.0)]
    rms = ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"]})).points[0].loss
    med = ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"], "over_objects": "median"})).points[0].loss
    assert med == 0.0 and rms > 1.0


def test_a_missing_metric_is_skipped_not_scored_as_zero():
    rows = [row("a", chi2_ndf=NAN, log_yield_ratio=0.15)]
    (p,) = ranking.rank(rows, two_categories()).points
    assert list(p.categories) == ["normalisation"] and p.loss == pytest.approx(1.0)


def test_a_point_with_nothing_to_score_has_a_nan_score_and_ranks_last():
    rows = [row("none", chi2_ndf=NAN, log_yield_ratio=NAN), row("ok", chi2_ndf=1.0, log_yield_ratio=0.0)]
    out = ranking.rank(rows, two_categories())
    assert math.isnan({p.point: p for p in out.points}["none"].loss)
    assert [p.point for p in out.of()] == ["ok", "none"]


def test_dominated_is_pareto_over_categories():
    rows = [row("best", chi2_ndf=1.0, log_yield_ratio=0.0), row("worse", chi2_ndf=2.0, log_yield_ratio=0.1),
            row("tradeoff", chi2_ndf=1.0, log_yield_ratio=0.3), row("other", chi2_ndf=3.0, log_yield_ratio=0.0)]
    st = ranking.settings_of({"metrics": ["chi2_ndf", "log_yield_ratio"], "dominated": True})
    out = {p.point: p.dominated for p in ranking.rank(rows, st).points}
    assert out == {"best": False, "worse": True, "tradeoff": True, "other": True}


# ── the null distributions ─────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("chi2, ndf, p", [(3.841459, 1, 0.05), (5.991465, 2, 0.05), (18.307038, 10, 0.05), (0.0, 5, 1.0),
                                          (6.634897, 1, 0.01)])
def test_the_chi_square_survival_function_matches_the_tables(chi2, ndf, p):
    assert ranking.chi2_p(chi2, ndf) == pytest.approx(p, abs=2e-6)


def test_the_gaussian_nulls():
    assert ranking.null_p("tail_excess_sigma", 1.959964, {}) == pytest.approx(0.05, abs=1e-6)       # two-sided
    assert ranking.null_p("chi2_sigma", 1.644854, {}) == pytest.approx(0.05, abs=1e-6)     # one-sided
    assert ranking.null_p("chi2_ndf", 1.0, {"ndf": 10}) == pytest.approx(ranking.chi2_p(10, 10))
    with pytest.raises(HeimdallError, match="no null"):
        ranking.null_p("log_yield_ratio", 0.1, {})


def test_surprisal_is_minus_the_log_of_the_null_probability():
    rows = [row("a", chi2_ndf=1.8307038, ndf=10)]                         # χ² = 18.307: p = 0.05
    st = ranking.settings_of({"metrics": ["chi2_ndf"], "cost": "surprisal"})
    assert ranking.rank(rows, st).points[0].loss == pytest.approx(-math.log(0.05), rel=1e-4)


def test_surprisal_refuses_a_metric_with_no_null():
    with pytest.raises(HeimdallError, match="no null"):
        ranking.rank([row("a")], ranking.settings_of({"metrics": ["log_yield_ratio"], "cost": "surprisal"}))


# ── the pool normalisations ───────────────────────────────────────────────────────────────────

def test_median_normalisation_makes_the_typical_curve_cost_one():
    rows = [row("a", chi2_ndf=2.0), row("b", chi2_ndf=4.0), row("c", chi2_ndf=8.0)]
    out = {p.point: p.loss for p in ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"], "cost": "median"})).points}
    assert out == {"a": pytest.approx(0.5), "b": pytest.approx(1.0), "c": pytest.approx(2.0)}


def test_mad_normalisation_orders_by_the_metric_and_stays_positive():
    rows = [row(c, chi2_ndf=v) for c, v in zip("abcde", (1.0, 1.1, 1.2, 1.3, 9.0))]
    out = ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"], "cost": "mad"}))
    s = {p.point: p.loss for p in out.points}
    assert all(v > 0 for v in s.values()) and s["a"] < s["d"] < s["e"]


def test_a_pool_normalisation_refuses_a_higher_is_better_metric():
    higher = [n for n, m in metrics.REGISTRY.items() if m.polarity == "higher"]
    if not higher:
        pytest.skip("no higher-is-better metric")
    rows = [row("a", **{higher[0]: 0.5})]
    with pytest.raises(HeimdallError, match="pool"):
        ranking.rank(rows, ranking.settings_of({"metrics": [higher[0]], "cost": "minmax"}))


# ── CRITIC ────────────────────────────────────────────────────────────────────────────────────

def test_critic_needs_enough_curves_to_correlate():
    rows = [row(f"p{i}", chi2_ndf=1.0 + i, log_yield_ratio=0.01 * i) for i in range(5)]
    with pytest.raises(HeimdallError, match="critic"):
        ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf", "log_yield_ratio"], "weights_by": "critic"}))


def test_critic_downweights_a_metric_that_repeats_another():
    # three metrics, two of which are the same ranking: the independent one weighs more than each of the repeated pair
    shape, tilt, norm = "log_dev_shrunk", "tilt", "log_yield_ratio"
    rows = []
    for i in range(20):
        rows.append(row(f"p{i}", log_dev_shrunk=0.01 * i, tilt=0.01 * i + 0.001, log_yield_ratio=0.01 * ((i * 7) % 20)))
    obs = ranking.observations(rows, ranking.settings_of({"metrics": [shape, tilt, norm]}))
    st = ranking.settings_of({"metrics": [shape, tilt, norm]})
    ranking.costs(obs, st)
    w = ranking.critic_weights(obs, [shape, tilt, norm])
    assert w[norm] > w[shape] and w[norm] > w[tilt]
    assert sum(w.values()) == pytest.approx(3.0)


def test_critic_through_the_score_runs_and_keeps_the_ranking_of_a_clear_case():
    rows = [row(f"p{i}", chi2_ndf=1.0 + 0.1 * i, log_yield_ratio=0.01 * i, log_dev_shrunk=0.01 * i) for i in range(20)]
    st = ranking.settings_of({"metrics": ["chi2_ndf", "log_yield_ratio", "log_dev_shrunk"], "weights_by": "critic"})
    order = [p.point for p in ranking.rank(rows, st).of()]
    assert order[0] == "p0" and order[-1] == "p19"


# ── the other aggregators ─────────────────────────────────────────────────────────────────────

def test_fisher_orders_by_the_probability_and_is_pool_independent():
    rows = [row("fit", chi2_ndf=1.0), row("poor", chi2_ndf=2.0), row("awful", chi2_ndf=5.0)]
    st = ranking.settings_of({"metrics": ["chi2_ndf"], "aggregate": "fisher"})
    out = ranking.rank(rows, st)
    s = {p.point: p.loss for p in out.points}
    assert s["fit"] < s["poor"] < s["awful"]
    assert s["fit"] == pytest.approx(-2 * math.log(ranking.chi2_p(10, 10)))
    again = {p.point: p.loss for p in ranking.rank(rows[:2], st).points}
    assert again["fit"] == s["fit"]
    assert any("fisher" in n for n in out.notes)


def test_cct_counts_two_pages_that_say_the_same_once_where_fisher_counts_them_twice():
    """Round 50 P4.3: the Cauchy combination of k copies of one p is that p; Fisher's Σ −2 ln p doubles. The order follows
    the probability."""
    one = [row("a", chi2_sigma=2.0)]
    two = [row("a", chi2_sigma=2.0), row("a", page="q", chi2_sigma=2.0)]
    cct = ranking.settings_of({"metrics": ["chi2_sigma"], "aggregate": "cct"})
    p = ranking.null_p("chi2_sigma", 2.0, {})
    assert ranking.rank(one, cct).points[0].loss == pytest.approx(-math.log(p), rel=1e-9)
    assert ranking.rank(two, cct).points[0].loss == pytest.approx(-math.log(p), rel=1e-9)
    fisher = ranking.settings_of({"metrics": ["chi2_ndf"], "aggregate": "fisher"})
    f1 = ranking.rank([row("a", chi2_ndf=1.5)], fisher).points[0].loss
    f2 = ranking.rank([row("a", chi2_ndf=1.5), row("a", page="q", chi2_ndf=1.5)], fisher).points[0].loss
    assert f2 == pytest.approx(f1)                                  # fisher averages its pages: their sum doubles
    out = ranking.rank([row("fit", chi2_sigma=0.0), row("poor", chi2_sigma=2.0), row("awful", chi2_sigma=5.0)], cct)
    assert [q.point for q in out.points] == ["fit", "poor", "awful"] and any(n.startswith("cct:") for n in out.notes)


def test_tippett_flags_one_bad_page_alone_that_the_rms_dilutes():
    """Round 50 P4.3: a point bad on one page of ten (6σ) and a point off on all ten (4σ): Tippett puts the one
    bad page last; the default RMS of costs puts the spread one last."""
    spiky = [row("spiky", page=f"p{i}", chi2_sigma=6.0 if i == 0 else 0.0) for i in range(10)]
    spread = [row("spread", page=f"p{i}", chi2_sigma=4.0) for i in range(10)]
    tippett = ranking.settings_of({"metrics": ["chi2_sigma"], "aggregate": "tippett"})
    rms = ranking.settings_of({"metrics": ["chi2_sigma"]})
    assert [q.point for q in ranking.rank(spiky + spread, tippett).points] == ["spread", "spiky"]
    assert [q.point for q in ranking.rank(spiky + spread, rms).points] == ["spiky", "spread"]
    least = ranking.null_p("chi2_sigma", 6.0, {})
    loss = {q.point: q.loss for q in ranking.rank(spiky, tippett).points}
    assert loss["spiky"] == pytest.approx(-math.log(-math.expm1(10 * math.log1p(-least))), rel=1e-9)


@pytest.mark.parametrize("aggregate", ["cct", "tippett"])
def test_a_p_value_aggregate_over_a_metric_with_no_null_is_refused_naming_those_with_one(aggregate):
    """Round 50 P4.3, V594: at plan time, in settings_of and in a file's [ranking] check."""
    from core.errand import config_check
    with pytest.raises(HeimdallError, match=f'aggregate = "{aggregate}" combines p-values, and log_yield_ratio has no null') as refused:
        ranking.settings_of({"metrics": ["chi2_sigma", "log_yield_ratio"], "aggregate": aggregate})
    assert refused.value.hint == "[ranking].metrics of those with one: chi2_ndf, chi2_sigma, tail_excess_sigma"
    with pytest.raises(HeimdallError, match="have no null"):
        ranking.settings_of({"aggregate": aggregate})                # the default metrics: most have none
    with pytest.raises(HeimdallError, match="no null") as refused:
        config_check.ranking_rules({"metrics": ["tilt"], "aggregate": aggregate}, "[ranking]")
    assert refused.value.where == "[ranking].aggregate"
    ranking.settings_of({"metrics": ["chi2_ndf", "tail_excess_sigma"], "aggregate": aggregate})


def test_topsis_is_pool_dependent_and_says_so():
    rows = [row("a", chi2_ndf=1.0, log_yield_ratio=0.0), row("b", chi2_ndf=2.0, log_yield_ratio=0.1), row("c", chi2_ndf=3.0, log_yield_ratio=0.2)]
    st = ranking.settings_of({"metrics": ["chi2_ndf", "log_yield_ratio"], "aggregate": "topsis"})
    out = ranking.rank(rows, st)
    s = {p.point: p.loss for p in out.points}
    assert s["a"] == pytest.approx(0.0) and s["c"] == pytest.approx(1.0) and 0 < s["b"] < 1
    assert any("rank reversal" in n for n in out.notes)
    wider = {p.point: p.loss for p in ranking.rank(rows + [row("d", chi2_ndf=9.0, log_yield_ratio=0.9)], st).points}
    assert wider["b"] != s["b"]


def test_promethee_ranks_by_net_outranking_flow():
    rows = [row("a", chi2_ndf=1.0), row("b", chi2_ndf=2.0), row("c", chi2_ndf=3.0)]
    st = ranking.settings_of({"metrics": ["chi2_ndf"], "aggregate": "promethee"})
    out = ranking.rank(rows, st)
    s = {p.point: p.loss for p in out.points}
    assert s["a"] < s["b"] < s["c"]
    assert any("promethee" in n for n in out.notes)


# ── head to head ──────────────────────────────────────────────────────────────────────────────

def test_head_to_head_gives_the_pairwise_differences_and_counts_no_wins():
    rows = [row("a", chi2_ndf=1.0, log_yield_ratio=0.0), row("b", chi2_ndf=3.0, log_yield_ratio=0.02), row("c", chi2_ndf=2.0, log_yield_ratio=0.15)]
    out = ranking.head_to_head(rows, "p", two_categories())
    assert out["points"] == ["a", "b", "c"]
    pairs = {(p["a"], p["b"]): p for p in out["pairs"]}
    assert set(pairs) == {("a", "b"), ("a", "c"), ("b", "c")}
    assert pairs[("a", "b")]["metrics"]["chi2_ndf"] == pytest.approx(0.0 - 1.0)       # a is better by one on χ²
    assert pairs[("a", "b")]["loss"] < 0
    assert pairs[("b", "c")]["metrics"]["log_yield_ratio"] == pytest.approx(0.0 - 1.0)
    assert not any("wins" in p for p in out["pairs"])


def test_head_to_head_on_a_page_that_is_not_there_names_the_pages():
    with pytest.raises(HeimdallError, match="no page"):
        ranking.head_to_head([row("a")], "nope")


# ── marginals and baselines ───────────────────────────────────────────────────────────────────

def sweep_rows(losses: dict, drop=()):
    """A point per (generator, pdf), its d01 page's χ²/ndf set so that the page costs losses[(g, p)] and its d02 page twice that:
    a cost c is z = 2^c − 1 on the hinge (1, 3), so χ²/ndf = 1 + 2·(2^c − 1)."""
    rows, axes = [], {}
    for (g, p), loss in losses.items():
        if (g, p) in drop:
            continue
        name = f"{g}_{p}"
        rows.append(row(name, page="c/d01-x01-y01", stratum="c", obj="run/pt/d01-x01-y01", chi2_ndf=1.0 + 2.0 * (2 ** loss - 1)))
        rows.append(row(name, page="c/d02-x01-y01", stratum="c", obj="run/pt/d02-x01-y01", chi2_ndf=1.0 + 2.0 * (2 ** (2 * loss) - 1)))
        axes[name] = {"generator": g, "pdf": p}
    return rows, axes


BALANCED = {("py8", "A"): 0.5, ("py8", "B"): 1.0, ("sh3", "A"): 1.5, ("sh3", "B"): 2.0}
ONE = ranking.settings_of({"metrics": ["chi2_ndf"]})


def ell(loss):
    return math.log(0.01 + loss)


def test_a_marginal_is_the_matched_effect_of_each_value_against_its_strata():
    rows, axes = sweep_rows(BALANCED)
    out = ranking.rank(rows, ONE, values=axes)
    by = {m.quantity: m for m in out.marginals}
    assert set(by) == {"generator", "pdf"} and by["generator"].strata == ("pdf",)
    s = {p.point: ell(p.loss) for p in out.points}
    py8 = next(r for r in by["generator"].rows if r.value == "py8")
    # each stratum (a pdf) holds both generators: py8's deviation from the stratum's mean, averaged over A and B (n = 2, no trim)
    assert py8.effect == pytest.approx(((s["py8_A"] - (s["py8_A"] + s["sh3_A"]) / 2) + (s["py8_B"] - (s["py8_B"] + s["sh3_B"]) / 2)) / 2)
    assert py8.level == pytest.approx((s["py8_A"] + s["py8_B"]) / 2) and (py8.n, py8.g, py8.mark) == (2, 0, "n = 2: not robust")
    assert [r.value for r in by["generator"].rows] == ["py8", "sh3"] and by["generator"].confounded == ""
    assert by["generator"].headline.startswith("generator: py8, ×") and " against sh3, 2 peer groups" in by["generator"].headline


def test_a_marginal_counts_a_stratum_without_another_value_as_unmatched_and_a_wholly_confounded_one_says_so():
    rows, axes = sweep_rows(BALANCED, drop=[("sh3", "B")])                       # B only with py8
    out = ranking.rank(rows, ONE, values=axes)
    by = {m.quantity: {r.value: r for r in m.rows} for m in out.marginals}
    assert (by["generator"]["py8"].n, by["generator"]["py8"].unmatched) == (1, 1) and by["generator"]["py8"].mark == "one peer group"
    assert (by["pdf"]["A"].unmatched, by["pdf"]["B"].unmatched) == (1, 0)
    together = {"x1": {"generator": "py8", "pdf": "A"}, "x2": {"generator": "sh3", "pdf": "B"}}      # varied only together
    points = [ranking.PointLoss(stratum="c", point="x1", loss=1.0), ranking.PointLoss(stratum="c", point="x2", loss=2.0)]
    found, _ = ranking.marginals(points, together, ONE)
    (gen,) = [m for m in found if m.quantity == "generator"]
    assert all(r.n == 0 and r.mark == "no peer group holds another value" for r in gen.rows)
    assert [r.value for r in gen.rows] == ["py8", "sh3"] and gen.confounded.startswith("pdf = A only with generator = py8")
    assert "by level alone" in gen.headline


def test_an_axis_that_is_not_varied_is_refused_and_by_chooses_the_axes():
    rows, axes = sweep_rows(BALANCED)
    out = ranking.rank(rows, ONE)
    only = ranking.settings_of({"metrics": ["chi2_ndf"], "by": "pdf"})
    assert [m.quantity for m in ranking.marginals(out.points, axes, only)[0]] == ["pdf"]
    with pytest.raises(HeimdallError, match="not a quantity"):
        ranking.marginals(out.points, axes, ranking.settings_of({"metrics": ["chi2_ndf"], "by": ["beams"]}))
    fixed = {k: {**v, "generator": "py8"} for k, v in axes.items()}
    assert [m.quantity for m in ranking.marginals(out.points, fixed, ONE)[0]] == ["pdf"]          # a fixed axis is not varied


def test_a_point_with_no_axes_never_enters_a_marginal():
    rows, axes = sweep_rows(BALANCED)
    rows += [row("merged", page="c/d01-x01-y01", stratum="c", obj="run/pt/d01-x01-y01", chi2_ndf=99.0)]
    by = {m.quantity: m for m in ranking.rank(rows, ONE, values=axes).marginals}
    assert sum(r.n for r in by["generator"].rows) == 4


# ── gated, matched marginals on built designs (losses given) ────────────────────────────────────

def design(losses: dict, vetoed=()) -> tuple[list, dict]:
    """PointLosses from {(a, b): loss}, a point a stratum of two quantities, and their values."""
    points = [ranking.PointLoss(stratum="c", point=f"{a}_{b}", loss=loss, vetoed=(a, b) in vetoed) for (a, b), loss in losses.items()]
    return points, {f"{a}_{b}": {"pdf": a, "gen": b} for a, b in losses}


def rows_of(found, quantity):
    return {r.value: r for r in next(m for m in found if m.quantity == quantity).rows}


def test_balanced_the_effect_is_the_level_less_a_constant_and_orders_alike():
    import random
    rng = random.Random(42)
    losses = {(a, b): rng.uniform(0.2, 5.0) for a in ("p1", "p2", "p3") for b in ("g1", "g2", "g3", "g4")}
    plain = ranking.settings_of({"metrics": ["chi2_ndf"], "trim": 0.0})          # exact for plain means; a trim keeps other points
    pdf = rows_of(ranking.marginals(*design(losses), plain)[0], "pdf")
    offsets = {round(r.level - r.effect, 12) for r in pdf.values()}
    assert len(offsets) == 1                                              # one constant: the mean of the strata means
    assert [r.value for r in sorted(pdf.values(), key=lambda r: r.effect)] == [r.value for r in sorted(pdf.values(), key=lambda r: r.level)]
    found, stage = ranking.marginals(*design(losses), ONE)
    assert all(r.n == 4 and r.g == 0 for r in rows_of(found, "pdf").values())    # four strata: fewer than trim_min, untrimmed
    assert any(c.name == "trim" and c.value == 0.2 for c in stage)
    assert any(c.name == "trim_min" and c.value == 5 and c.source == "default" for c in stage)
    said = next(c.note for c in stage if c.name == "strata of pdf")
    assert "not trimmed: 4 peer groups, fewer than trim_min = 5" in said
    found, stage = ranking.marginals(*design(losses), replace(ONE, trim_min=0))
    assert all(r.n == 4 and r.g == 1 for r in rows_of(found, "pdf").values())    # trim_min = 0: today's, at least one
    assert "not trimmed" not in next(c.note for c in stage if c.name == "strata of pdf")


def test_a_constant_added_to_one_strata_leaves_every_effect_and_moves_a_level():
    import random
    rng = random.Random(6)
    losses = {(a, b): rng.uniform(0.2, 5.0) for a in ("p1", "p2", "p3") for b in ("g1", "g2", "g3", "g4", "g5")}
    harder = {k: (0.01 + v) * math.e ** 0.7 - 0.01 if k[1] == "g2" else v for k, v in losses.items()}   # ℓ + 0.7 on stratum g2
    before, after = rows_of(ranking.marginals(*design(losses), ONE)[0], "pdf"), rows_of(ranking.marginals(*design(harder), ONE)[0], "pdf")
    assert all(after[v].effect == pytest.approx(before[v].effect, abs=1e-12) for v in before)
    assert any(abs(after[v].level - before[v].level) > 0.01 for v in before)


def test_a_slice_half_vetoed_counts_its_vetoed_and_a_stratum_left_with_one_value_is_unmatched():
    losses = {(a, b): 1.0 + i for i, (a, b) in enumerate((a, b) for a in ("p1", "p2") for b in ("g1", "g2", "g3", "g4"))}
    found, _ = ranking.marginals(*design(losses, vetoed={("p2", "g1"), ("p2", "g2")}), ONE)
    pdf = rows_of(found, "pdf")
    assert (pdf["p2"].vetoed, pdf["p2"].n, pdf["p2"].unmatched) == (2, 2, 0)
    assert (pdf["p1"].vetoed, pdf["p1"].n, pdf["p1"].unmatched) == (0, 2, 2)  # g1, g2 hold p1 alone now
    allout, _ = ranking.marginals(*design(losses, vetoed={(a, b) for a, b in losses if a == "p2"}), ONE)
    assert rows_of(allout, "pdf")["p2"].mark == "every point vetoed (4 of 4)"


def test_a_broken_point_is_out_of_the_marginals_with_gates_off_and_said():
    """Gates off, a broken point (its integrity cost past bad, 1) stays on the leaderboard but leaves the marginals as a
    vetoed one does, counted as broken: its noise hid a real 1.3× effect, read as indistinguishable."""
    import random
    rng = random.Random(3)
    points, values = [], {}
    for g in [f"g{i}" for i in range(6)] + [f"k{i}" for i in range(4)]:
        base = rng.uniform(0.5, 3.0)
        for a in ("a", "b"):
            broken = g.startswith("k")
            loss = 12 * math.exp(rng.gauss(0, 1.0)) if broken else (0.01 + base) * (1.3 if a == "b" else 1.0) - 0.01
            points.append(ranking.PointLoss(stratum="c", point=f"{a}_{g}", loss=loss,
                                            categories={"integrity": 2.0 if broken else 0.1, "accuracy": 1.0}))
            values[f"{a}_{g}"] = {"pdf": a, "gen": g}
    found, stage = ranking.marginals(points, values, ONE)
    pdf = rows_of(found, "pdf")
    assert not pdf["b"].same_as_best and pdf["b"].vs_best == pytest.approx(math.log(1.3))
    assert (pdf["a"].broken, pdf["b"].broken, pdf["a"].vetoed, pdf["a"].n) == (4, 4, 0, 6)
    headline = next(m.headline for m in found if m.quantity == "pdf")
    assert "indistinguishable" not in headline and "8 broken points left out" in headline
    assert next(c for c in stage if c.name == "broken").value == "out"
    assert "4 broken" in next(c.note for c in stage if c.name == "strata of pdf")
    surprisal = ranking.settings_of({"metrics": ["chi2_ndf"], "cost": "surprisal"})
    assert all(r.broken == 0 for r in rows_of(ranking.marginals(points, values, surprisal)[0], "pdf").values())


def test_a_value_whose_only_survivor_is_in_the_easy_stratum_has_the_best_level_and_not_the_best_effect():
    """The confounded case: g1 is the easy generator. qed's g2 point is vetoed, so its level is its g1 point alone and looks best;
    its effect compares that point with g1's own mean, where it is the worse."""
    losses = {("nn", "g1"): 0.5, ("nn", "g2"): 3.0, ("ms", "g1"): 0.6, ("ms", "g2"): 3.2, ("qed", "g1"): 0.8, ("qed", "g2"): 9.0}
    pdf = rows_of(ranking.marginals(*design(losses, vetoed={("qed", "g2")}), ONE)[0], "pdf")
    assert min(pdf, key=lambda v: pdf[v].level) == "qed"
    assert min(pdf, key=lambda v: pdf[v].effect) == "nn" and pdf["qed"].effect > pdf["ms"].effect


@pytest.mark.parametrize("strata,g,mark", [(1, 0, "one peer group"), (2, 0, "n = 2: not robust"), (3, 0, ""), (4, 0, ""), (5, 1, "")])
def test_the_small_n_marks_and_trims(strata, g, mark):
    losses = {(a, f"g{i}"): 1.0 + 0.1 * i + (0.5 if a == "p2" else 0.0) for a in ("p1", "p2") for i in range(strata)}
    row = rows_of(ranking.marginals(*design(losses), ONE)[0], "pdf")["p1"]
    assert (row.n, row.g, row.mark) == (strata, g, mark)
    assert math.isnan(row.effect_se) == (strata - 2 * g < 2)


def test_two_values_a_constant_ratio_apart_are_told_apart_and_with_noise_larger_they_are_not():
    import random
    rng = random.Random(9)
    base = {i: rng.uniform(0.5, 5.0) for i in range(10)}
    clean = {**{("a", f"g{i}"): v for i, v in base.items()}, **{("b", f"g{i}"): (0.01 + v) * 1.2 - 0.01 for i, v in base.items()}}
    pdf = rows_of(ranking.marginals(*design(clean), ONE)[0], "pdf")
    assert pdf["a"].same_as_best and pdf["a"].vs_best == 0 and not pdf["b"].same_as_best
    assert pdf["b"].vs_best == pytest.approx(math.log(1.2))
    noisy = {**{("a", f"g{i}"): v for i, v in base.items()},
             **{("b", f"g{i}"): (0.01 + v) * 1.02 * math.exp(rng.gauss(0, 0.5)) - 0.01 for i, v in base.items()}}
    rows = rows_of(ranking.marginals(*design(noisy), ONE)[0], "pdf")
    assert all(r.same_as_best for r in rows.values())


def test_the_trim_is_a_setting_and_the_record_holds_the_marginals_stage():
    losses = {(a, f"g{i}"): 1.0 + i + (a == "p2") for a in ("p1", "p2") for i in range(6)}
    st = ranking.settings_of({"metrics": ["chi2_ndf"], "trim": 0.0})
    found, stage = ranking.marginals(*design(losses), st)
    assert all(r.g == 0 for r in rows_of(found, "pdf").values())
    lines = ranking.Method(marginals=stage).lines("marginals")
    assert lines[0] == "by: every varied quantity (default). the quantities whose marginals are shown"
    assert lines[1] == "Trimming ([ranking]). α = 0: nothing is set aside, the plain mean; its standard error."
    assert any(l.startswith("Against the best value (default).") and "some will pass by chance" in l for l in lines)
    assert any(l.startswith("Peer groups of pdf (table). Points equal in gen. p1: 6 groups, 0 set aside each end, 0 vetoed, "
                            "0 broken, 0 with no peer") for l in lines)
    assert next(c for c in stage if c.name == "strata of pdf").value == ["gen"]                  # the record keeps its value
    with pytest.raises(HeimdallError, match="trim"):
        ranking.settings_of({"trim": 0.5})


def test_a_baseline_is_taken_against_the_point_equal_on_every_other_axis():
    rows, axes = sweep_rows(BALANCED)
    out = ranking.rank(rows, ONE)
    result = ranking.baseline(out, axes, {"generator": "py8"})
    s = {p.point: p.loss for p in out.points}
    by = {r.point: r for r in result.rows}
    assert by["sh3_A"].partner == "py8_A" and by["sh3_A"].delta == pytest.approx(s["sh3_A"] - s["py8_A"])
    assert by["sh3_B"].partner == "py8_B" and by["py8_B"].delta == 0 and by["py8_B"].is_baseline
    assert by["sh3_A"].objects["d01-x01-y01"] == pytest.approx((1.5 - 0.5))      # the page loss less its partner's
    assert by["sh3_A"].objects["d02-x01-y01"] == pytest.approx(2 * (1.5 - 0.5))
    assert result.unmatched == []


def test_a_baseline_by_point_name_and_a_point_without_a_partner_is_listed_not_dropped():
    rows, axes = sweep_rows(BALANCED, drop=[("py8", "B")])
    out = ranking.rank(rows, ONE)
    result = ranking.baseline(out, axes, {"generator": "py8"})
    assert [(p, why.split(" but")[0]) for _, p, why in result.unmatched] == [("sh3_B", "no point equal to it")]
    one = ranking.baseline(out, axes, "py8_A")                                      # a name: that point's every axis
    assert {r.partner for r in one.rows} == {"py8_A"} and len(one.rows) == 3
    with pytest.raises(HeimdallError, match="no point 'nope'"):
        ranking.baseline(out, axes, "nope")
    with pytest.raises(HeimdallError, match="not a quantity"):
        ranking.baseline(out, axes, {"beams": "ep"})
    with pytest.raises(HeimdallError, match="no baseline"):
        ranking.baseline(out, axes)


def test_three_points_on_two_pages_lose_what_the_hinge_and_the_rms_give_by_hand():
    """chi2_ndf hinged on (1, 3), log_yield_ratio on (0.02, 0.15), each excess z compressed to c = log2(1 + z); a page's loss is
    the RMS over its two categories, a point's the RMS over its two pages. a: z (0.5, 0) and (0, 0.5), so c = log2 1.5 on one
    category of each page: each page log2(1.5)/√2, and so the point. b: z (1, 1) and (0, 0): c 1 and 0, pages 1 and 0, so √0.5.
    c: z (1.5, 0) and (0.25, 0.25): page 1 log2(2.5)/√2, page 2 log2(1.25), so √((log2(2.5)²/2 + log2(1.25)²) / 2)."""
    values = {("a", "p1"): (2.0, 0.02), ("a", "p2"): (1.0, 0.085), ("b", "p1"): (3.0, 0.15), ("b", "p2"): (1.0, 0.02),
              ("c", "p1"): (4.0, 0.02), ("c", "p2"): (1.5, 0.0525)}
    rows = [row(point, page=page, chi2_ndf=chi2, log_yield_ratio=norm) for (point, page), (chi2, norm) in values.items()]
    got = {p.point: p.loss for p in ranking.rank(rows, two_categories()).points}
    assert got["a"] == pytest.approx(math.log2(1.5) / math.sqrt(2), abs=1e-12)                  # 0.41363
    assert got["b"] == pytest.approx(0.7071067811865476, abs=1e-12)
    assert got["c"] == pytest.approx(math.sqrt((math.log2(2.5) ** 2 / 2 + math.log2(1.25) ** 2) / 2), abs=1e-12)   # 0.69907


# ── the gates and the order ─────────────────────────────────────────────────────────────────────

def gated(point, loss_chi2=1.0, pages=1, failed=0, failure="peak_bin_ratio", stratum="c"):
    """A point on `pages` pages, its chi2_ndf on each; `failed` of them fail the gate `failure`."""
    out = []
    for i in range(pages):
        bad = i < failed
        out.append(row(point, page=f"p{i}", stratum=stratum, chi2_ndf=loss_chi2, peak_bin_ratio=4.0 if bad and failure == "peak_bin_ratio" else 0.0,
                       yield_sign=1.0 if bad and failure == "yield_sign" else 0.0))
    return out


CHI2 = {"metrics": ["chi2_ndf"]}
GATED = {**CHI2, "gates": True}


def test_a_vetoed_point_ranks_after_every_passing_point_whatever_the_losses():
    import random
    rng = random.Random(20261110)
    for _ in range(200):
        rows = []
        for i in range(rng.randint(2, 7)):
            rows += gated(f"pt{i}", loss_chi2=rng.choice([1.0, rng.uniform(1, 40)]), pages=3, failed=rng.choice([0, 0, 1, 2, 3]),
                          failure=rng.choice(["peak_bin_ratio", "yield_sign"]))
        order = ranking.rank(rows, ranking.settings_of(GATED)).points
        flags = [p.vetoed for p in order]
        assert flags == sorted(flags)
        assert all((p.rank is None) == p.vetoed for p in order)


def test_among_the_vetoed_fewer_failed_pages_first_then_the_smaller_loss():
    rows = (gated("three", 1.0, 3, 3) + gated("one", 30.0, 3, 1) + gated("two_bad", 20.0, 3, 2) + gated("two_good", 2.0, 3, 2)
            + gated("ok", 40.0, 3, 0) + [row("empty", page="p0", chi2_ndf=NAN, peak_bin_ratio=0.0, yield_sign=0.0)])
    out = ranking.rank(rows, ranking.settings_of(GATED))
    assert [p.point for p in out.points] == ["ok", "empty", "one", "two_good", "two_bad", "three"]
    assert [p.rank for p in out.points] == [1, None, None, None, None, None]
    one = out.points[2]
    assert one.failed_pages == 1 and one.gate_reason == "a bin 10^4 × reference on 1 of 3 pages"


def test_ties_at_three_figures_share_a_rank_and_the_next_skips():
    rows = [row("d", chi2_ndf=4.0), row("b", chi2_ndf=2.0), row("c", chi2_ndf=2.0001), row("a", chi2_ndf=1.5)]
    out = ranking.rank(rows, ranking.settings_of(CHI2))
    assert [(p.point, p.rank) for p in out.points] == [("a", 1), ("b", 2), ("c", 2), ("d", 4)]


def test_gates_are_opt_in_and_the_record_says_where_that_came_from():
    rows = gated("bad", 1.0, 2, 2) + gated("ok", 3.0, 2, 0)
    on = ranking.rank(rows, ranking.settings_of(GATED))
    assert [p.point for p in on.points] == ["ok", "bad"] and on.points[1].vetoed
    off = ranking.rank(rows, ranking.settings_of(CHI2))
    assert [p.point for p in off.points] == ["bad", "ok"] and not any(p.vetoed for p in off.points)
    assert off.method.lines("gates")[0].startswith("Gates: off (default). No page is rejected outright; a bad page counts through "
                                                   "its cost alone.")
    said = ranking.rank(rows, ranking.settings_of({**CHI2, "gates": False}))
    assert said.method.lines("gates")[0].startswith("Gates: off ([ranking]). No page is rejected outright")


def test_by_default_a_broken_curve_is_ranked_by_its_cost_not_vetoed_and_costs_more_the_worse_it_is():
    ordinary = [row(f"ok{i}", page=f"p{j}", chi2_sigma=1.0 + i, peak_bin_ratio=0.5, yield_sign=0.0) for i in range(3) for j in range(2)]
    def broken(name, decades):
        return [row(name, page=f"p{j}", chi2_sigma=0.0, peak_bin_ratio=decades, yield_sign=0.0) for j in range(2)]
    out = ranking.rank(ordinary + broken("bad4", 4.0) + broken("bad8", 8.0), ranking.settings_of({}))
    assert not any(p.vetoed for p in out.points) and all(p.rank is not None for p in out.points)
    assert [p.point for p in out.points] == ["ok0", "ok1", "ok2", "bad4", "bad8"]
    loss = {p.point: p.loss for p in out.points}
    assert loss["ok2"] < loss["bad4"] < loss["bad8"]
    negative = ranking.rank([row("neg", chi2_sigma=0.0, peak_bin_ratio=0.0, yield_sign=1.0), row("pos", chi2_sigma=0.0, peak_bin_ratio=0.0,
                             yield_sign=0.0)], ranking.settings_of({})).points
    assert [(p.point, p.vetoed) for p in negative] == [("pos", False), ("neg", False)] and negative[1].loss > 0
    lines = out.method.lines("metrics")
    assert "peak_bin_ratio: Lower the Better · floor 0, linear scale (registry). category integrity" in lines
    assert any(l.startswith("thresholds of yield_sign: 0, 1 (registry).") for l in lines)


def test_a_named_gate_list_leaves_the_other_gate_unapplied():
    rows = gated("negative", 1.0, 2, 2, failure="yield_sign")
    st = ranking.settings_of({**CHI2, "gates": ["peak_bin_ratio"]})
    (p,) = ranking.rank(rows, st).points
    assert not p.vetoed and p.rank == 1
    (q,) = ranking.rank(rows, ranking.settings_of(GATED)).points
    assert q.vetoed and q.gate_reason == "a yield of zero or less on 2 of 2 pages"
    with pytest.raises(HeimdallError, match="not a gate metric"):
        ranking.settings_of({**CHI2, "gates": ["chi2_ndf"]})


def test_veto_loss_is_a_gate_on_the_page_loss():
    rows = [row("a", page="good", chi2_ndf=1.0), row("a", page="awful", chi2_ndf=9.0), row("b", page="good", chi2_ndf=5.0),
            row("b", page="awful", chi2_ndf=5.0)]
    out = ranking.rank(rows, ranking.settings_of({**CHI2, "veto_loss": 2.0}))      # a's awful page: z 4, c log2 5 = 2.32 > 2
    assert [p.point for p in out.points] == ["b", "a"]                              # b's pages: z 2, c log2 3 = 1.58: it passes
    assert out.points[1].gate_reason == "a page loss of up to 2.32 on 1 of 2 pages"
    lines = out.method.lines("gates")
    assert "Gates: off (default). No gate metric is applied; veto_loss alone vetoes." in lines      # the record never says none is
    assert not any("no gate is applied" in l for l in lines)


def test_a_table_without_the_gate_columns_vetoes_none_and_says_not_evaluated():
    out = ranking.rank([row("a"), row("b", chi2_ndf=3.0)], ranking.settings_of(GATED))
    assert not any(p.vetoed for p in out.points)
    lines = out.method.lines("gates")
    assert any(l.startswith("gate peak_bin_ratio: 3 (table). not evaluated: no `peak_bin_ratio` column") for l in lines)
    assert any("not evaluated: no `yield_sign` column" in l for l in lines)


def test_the_record_holds_every_stage_and_the_sources_follow_the_flags():
    st = ranking.settings_of({"cost": "thresholds"}, {"by": ["pdf"]}, None)
    assert st.sources["cost"] == "[ranking]" and st.sources["by"] == "--by" and st.sources["over_objects"] == "default"
    assert ranking.settings_of({"cost": "mad"}, sources={"cost": "set lo"}).sources["cost"] == "set lo"
    assert ranking.settings_of(flags={"head_to_head": "all"}).sources["head_to_head"] == "--head-to-head"
    record = ranking.rank([row("a")], ranking.settings_of(CHI2)).method.as_dict()
    assert list(record) == [s for s in ranking.Method.STAGES if s != "views"] and record["marginals"] == []     # 4.2
    #   a record without views (a plot page's) leaves the stage out (round 44 P5.1)
    assert all(record[stage] for stage in ("gates", "metrics", "cost", "category", "page_loss", "pages", "order", "optin"))


def test_the_choices_with_a_formula_carry_it_in_latex_and_plain():
    """The cost, a category's and a page's means, the point's rms, the trim and the matched effect each carry their formula;
    every formula has its plain form, and the record's dict holds both."""
    rows, axes = sweep_rows(BALANCED)
    method = ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"], "cost": "thresholds"}), values=axes).method
    every = [c for stage in ranking.Method.STAGES for c in getattr(method, stage)]
    assert all(c.formula_text for c in every if c.formula) and all(c.formula for c in every if c.formula_text)
    assert not any(r"\bar" in c.formula for c in every)        # sans maths' \bar strikes through ℓ: \overline
    shown = {c.name: c.formula_text for c in every if c.formula}
    assert shown == {"cost": "z = max(0, (q − q_good) / (q_bad − q_good)) ; c = log₂(1 + z)",
                     "mean in a category": "C = √( Σ wᵢ cᵢ² / Σ wᵢ )",
                     "mean over categories": "L_page = √( mean of C² over its K categories )",
                     "over_objects": "L = √( Σ w_page L_page² / Σ w_page )",
                     "trim": "g = max(1, ⌊α n⌋) when n ≥ 3, n ≥ trim_min and α > 0; else g = 0",
                     "order": "ℓ(p) = ln(δ + L(p)) ; E = trimmed mean over the peer groups g of [ mean ℓ of the value's points "
                              "in g − mean ℓ of all g's points ] ; shown: e^E"}
    record = method.as_dict()
    assert record["cost"][0]["formula"].startswith(r"z = \max") and record["cost"][0]["formula_text"] == shown["cost"]
    assert "formula" not in record["gates"][0]
    other = ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"], "cost": "mad", "over_objects": "linear"})).method
    assert not other.cost[0].formula and not other.pages[0].formula             # a formula only where it is the one applied


def test_cells_are_strata_an_order_each_whatever_their_pages():
    """A stratum of the set's `within` (round 42 A9) is never ranked with another, even of the same pages."""
    same = [row("a", stratum="x", chi2_ndf=3.0), row("b", stratum="y", chi2_ndf=1.0)]
    out = ranking.rank(same, ranking.settings_of(CHI2))
    assert not out.flat and [(p.point, p.rank) for p in out.points] == [("a", 1), ("b", 1)]
    assert out.method.lines("order")[-1].startswith("boards: a stratum each (table).")
    one = ranking.rank([row("a", chi2_ndf=3.0), row("b", chi2_ndf=1.0)], ranking.settings_of(CHI2))
    assert one.flat and [(p.point, p.rank) for p in one.points] == [("b", 1), ("a", 2)]
    assert one.method.lines("order")[-1].startswith("boards: one (table).")


# ── compression and the record of how a loss is made ────────────────────────────────────────────

def test_raising_one_metric_past_good_never_lowers_the_loss():
    import random
    rng = random.Random(311)
    names = ["chi2_ndf", "log_yield_ratio", "log_dev_shrunk", "tilt", "peak_pull2"]
    st = ranking.settings_of({"metrics": names})
    for _ in range(200):
        values = {n: rng.uniform(0, 3) if n == "tilt" else rng.uniform(0, 0.4) if n != "chi2_ndf" else rng.uniform(0.5, 30) for n in names}
        before = ranking.rank([row("a", **values)], st).points[0].loss
        name = rng.choice(names)
        after = ranking.rank([row("a", **{**values, name: values[name] * rng.uniform(1, 50) + 1e-3})], st).points[0].loss
        assert after >= before - 1e-12, (name, values)


def test_adding_a_point_changes_no_other_points_loss_over_random_tables():
    import random
    rng = random.Random(312)
    st = ranking.settings_of({"metrics": ["chi2_ndf", "log_yield_ratio", "tilt"]})
    for _ in range(50):
        rows = [row(f"p{i}", page=f"g{j}", chi2_ndf=rng.uniform(0.5, 20), log_yield_ratio=rng.uniform(0, 0.5), tilt=rng.uniform(0, 4))
                for i in range(4) for j in range(3)]
        before = {p.point: p.loss for p in ranking.rank(rows, st).points}
        more = rows + [row("new", page=f"g{j}", chi2_ndf=rng.uniform(0.5, 100), log_yield_ratio=1.0, tilt=9.0) for j in range(3)]
        after = {p.point: p.loss for p in ranking.rank(more, st).points}
        assert all(after[k] == before[k] for k in before)


ROWS_R19 = [row("a", chi2_ndf=1.2, log_yield_ratio=0.03), row("b", chi2_ndf=2.5, log_yield_ratio=0.2),
            row("c", chi2_ndf=6.0, log_yield_ratio=0.01), row("d", chi2_ndf=1.0, log_yield_ratio=0.09)]


@pytest.mark.parametrize("cost,metrics_on,expected", [               # each as the engine gave it before compression came
    ("median", ["chi2_ndf", "log_yield_ratio"], {"a": 0.5791135766815168, "b": 2.5433503087374962}),
    ("mad", ["chi2_ndf", "log_yield_ratio"], {"a": 0.4576540454378009, "c": 2.667813189863337}),
    ("minmax", ["chi2_ndf", "log_yield_ratio"], {"a": 0.07962516062769448, "b": 0.73824115301167}),
    ("surprisal", ["chi2_ndf"], {"d": 0.8198600776149134, "c": 19.435604408046576}),
])
def test_an_opt_in_cost_is_not_compressed_and_its_numbers_do_not_move(cost, metrics_on, expected):
    out = ranking.rank(ROWS_R19, ranking.settings_of({"metrics": metrics_on, "cost": cost}))
    got = {p.point: p.loss for p in out.points}
    assert {k: got[k] for k in expected} == pytest.approx(expected, rel=1e-12)
    (line,) = out.method.lines("cost")
    assert line.startswith(f"Cost of a metric: {cost} ([ranking]).") and "not compressed" in line
    assert not out.method.cost[0].formula                                          # the thresholds' formula is not this one
    assert ("pool-dependent" in line) == (cost != "surprisal")


def test_the_record_names_each_metric_its_thresholds_weight_and_what_is_computed_but_not_scored():
    rows = [row("a", tail_slope=0.3, n_eff=5000.0, peak_bin_ratio=0.0, yield_sign=0.0)]
    st = ranking.settings_of({"metrics": {"chi2_ndf": 2, "log_yield_ratio": 1, "chi2_sigma": 1},
                              "thresholds": {"log_yield_ratio": [0.01, 0.1]}})
    lines = ranking.rank(rows, st).method.lines("metrics")
    assert "chi2_ndf: Lower the Better · floor 0, linear scale (registry). category compatibility" in lines
    assert any(l.startswith("thresholds of chi2_ndf: 1, 3 (registry).") for l in lines)
    assert "thresholds of log_yield_ratio: 0.01, 0.1 ([ranking])." in lines
    assert "weight of chi2_ndf: 2 ([ranking])." in lines
    assert any(l.startswith("chi2_sigma: not in this table (table).") for l in lines)
    assert any(l.startswith("tail_slope: computed, not scored (registry). a descriptor") for l in lines)
    assert any(l.startswith("n_eff: computed, not scored (registry). shown") for l in lines)
    assert any(l.startswith("peak_bin_ratio: computed, not scored (registry). not named") for l in lines)    # not a gate: gates are off
    record = ranking.rank(rows, st).method
    assert record.lines("cost")[0].startswith("Cost of a metric (default). Each metric has two thresholds fixed in advance")
    assert "log₂(1 + z)" in record.cost[0].formula_text and record.cost[0].value == "thresholds"
    assert [c.name for c in record.optin] == ["aggregate", "dominated", "weights_by", "baseline", "head_to_head", "detail"]
    assert "categories with a cost: compatibility, normalisation (table)." in record.lines("page_loss")


def test_the_pages_stage_names_each_weight_and_its_source_and_the_pages_left_out():
    rows = [row("a", page="p1", obj="run/pt/jet_pt"), row("a", page="p2", obj="run/pt/mass"), row("a", page="p3", obj="run/pt/eta"),
            row("data", page="vs_curve", reference=True), row("a", page="vs_curve")]
    st = ranking.settings_of({**CHI2, "weights": {"jet_*": 2.0}})
    lines = ranking.rank(rows, st, page_weights={"p2": 4.0}).method.lines("pages")
    assert "page p1: 2 ([ranking]). the glob 'jet_*'" in lines and "page p2: 4 (figure)." in lines
    assert any(l.startswith("every other page: 1 (default). 1 page(s)") for l in lines)
    assert any(l.startswith("pages left out: 1 (table). against their first curve") for l in lines)


# ── property 9: no setting moves a number the record does not name ──────────────────────────────────────

def record_table():
    """Two strata of the same three objects (one order), a point a value of `a` × `b` in each, every default and gate column
    drawn from a seeded stream; one point fails a gate on one page."""
    import random
    draw = random.Random(9)
    rows, values = [], {}
    for stratum in ("c1", "c2"):
        for a in ("a1", "a2"):
            for b in ("b1", "b2"):
                point = f"{stratum}_{a}_{b}"
                values[point] = {"c": stratum, "a": a, "b": b}
                for k in (1, 2, 3):
                    rows.append(row(point, page=f"{stratum}/d0{k}-x01-y01", stratum=stratum, obj=f"run/pt/d0{k}-x01-y01",
                                    chi2_ndf=draw.uniform(0.5, 6.0), chi2_sigma=draw.uniform(-1.0, 6.0),
                                    poisson_dev=draw.uniform(0.5, 6.0), log_yield_ratio=draw.uniform(0.0, 0.4),
                                    log_dev_shrunk=draw.uniform(0.0, 0.4), log_dev_l4=draw.uniform(0.0, 0.6),
                                    tilt=draw.uniform(0.0, 0.4), pull_autocorr=draw.uniform(0.0, 0.8),
                                    peak_pull2=draw.uniform(1.0, 30.0), log_ratio_roughness=draw.uniform(0.0, 0.5),
                                    n_eff=draw.uniform(200.0, 1e4), yield_sign=0.0,
                                    peak_bin_ratio=5.0 if (point, k) == ("c2_a2_b1", 2) else 0.0) | {"reference": "data"})
    return rows, values


RECORD = record_table()

#: A value a test gives each `[ranking]` key, off its default. A key of the schema without one fails the test by name.
EXAMPLES = {"metrics": ["chi2_sigma", "tilt", "peak_pull2"], "cost": "median", "thresholds": {"tilt": [0.05, 0.3]},
            "weights": {"*d02*": 3.0}, "weights_by": "critic", "veto_loss": 1.0, "gates": False,
            "aggregate": "fisher", "dominated": True, "trim": 0.0, "trim_min": 0, "by": ["a"], "baseline": {"b": "b1"},
            "head_to_head": "all", "detail": True, "over_metrics": "max", "over_categories": "linear", "over_objects": "median",
            "category_weights": {"compatibility": 3.0}, "priors": {"a": {"a1": 3.0}}, "stratum_weights": "points",
            "objects_by": "decorrelated", "debias": True, "bootstrap": 40}
FLAGS = ("by", "baseline", "trim", "head_to_head", "detail")       # the flags of `heimdall u-res rank` that reach the engine


def _keys():
    from core.errand import schema
    return list(schema.keys("ranking"))


def ranked_with(table=None, flags=None, sources=None, page_weights=None):
    rows, values = RECORD
    return ranking.rank(rows, ranking.settings_of(table, flags, sources), page_weights, values)


def numbers_of(result) -> str:
    """Every number of a Ranking, its marginals and its baseline, as one comparable text (NaN as nan)."""
    import dataclasses
    points = [(p.stratum, p.point, p.rank, p.loss, p.vetoed, p.failed_pages, p.gate_reason, p.worst_page, p.worst_loss,
               sorted(p.categories.items()), sorted(p.pages.items()), sorted(p.values.items()), p.dominated) for p in result.points]
    marginals = [(m.quantity, [dataclasses.astuple(r) for r in m.rows]) for m in result.marginals]
    base = None if result.baseline is None else [dataclasses.asdict(r) for r in result.baseline.rows]
    return repr((result.flat, points, marginals, base))


@pytest.mark.parametrize("case", [*_keys(), "set", "figure weight", *(f"--{f.replace('_', '-')}" for f in FLAGS)])
def test_no_setting_moves_a_number_the_record_does_not_name(case):
    before = ranked_with()
    if case == "set":
        after, source = ranked_with({"over_objects": "median"}, sources={"over_objects": "set S"}), "set S"
    elif case == "figure weight":
        after, source = ranked_with(page_weights={"c1/d02-x01-y01": 3.0, "c2/d02-x01-y01": 3.0}), "figure"
    elif case.startswith("--"):
        key = case[2:].replace("-", "_")
        after, source = ranked_with(flags={key: EXAMPLES[key]}), case
    else:
        if case not in EXAMPLES:
            pytest.fail(f"[ranking].{case} has no example value here: give it one in EXAMPLES")
        after, source = ranked_with({case: EXAMPLES[case]}), "[ranking]"
    was, now = before.method.as_dict(), after.method.as_dict()
    assert not (numbers_of(after) != numbers_of(before) and now == was), f"{case} moved a number and the record did not change"
    if now != was:
        changed = [c for stage in now for c in now[stage] if c not in was[stage]]
        assert any(c["source"] == source for c in changed), (case, changed)


def test_best_by_value_lists_each_values_best_points_by_loss_with_their_rank():
    """Round 26 C.1 (item 11): for each varied quantity and value, its n best points, lowest loss first, with the
    leaderboard's rank; the ranking's own numbers."""
    rows, axes = sweep_rows(BALANCED)
    out = ranking.rank(rows, ONE, values=axes)
    rank_of = {p.point: (p.rank, p.loss) for p in out.points}
    best = ranking.best_by_value(out, axes, 1)
    assert [(r["quantity"], r["value"], r["place"], r["point"]) for r in best] == [
        ("generator", "py8", 1, "py8_A"), ("generator", "sh3", 1, "sh3_A"), ("pdf", "A", 1, "py8_A"), ("pdf", "B", 1, "py8_B")]
    assert all((r["rank"], r["loss"]) == rank_of[r["point"]] for r in best)
    two = ranking.best_by_value(out, axes, 5)
    assert [r["point"] for r in two if r["value"] == "sh3"] == ["sh3_A", "sh3_B"] and {r["place"] for r in two} == {1, 2}


def test_a_marginal_row_holds_its_values_best_loss_untrimmed():
    """The developer's word (round 26): beside the trimmed numbers, each value's best point and its loss, the lowest
    over its slice, nothing trimmed; a vetoed point is out of it as of every number."""
    rows, axes = sweep_rows(BALANCED)
    out = ranking.rank(rows, ONE, values=axes)
    loss = {p.point: p.loss for p in out.points}
    by = {m.quantity: {r.value: r for r in m.rows} for m in out.marginals}
    assert (by["generator"]["sh3"].best_point, by["generator"]["sh3"].best) == ("sh3_A", loss["sh3_A"])
    assert (by["pdf"]["B"].best_point, by["pdf"]["B"].best) == ("py8_B", loss["py8_B"])
    assert loss["sh3_A"] < loss["sh3_B"]


def test_per_page_a_pages_leaderboard_is_its_points_by_their_loss_there_and_its_marginals_the_sets_rule():
    """Round 26 C.2 (item 12): page_board, from the ranking's page losses, lowest first, with the set's rank; the
    marginals of one page, the set's rule over that page's losses."""
    rows, axes = sweep_rows(BALANCED)
    out = ranking.rank(rows, ONE, values=axes)
    assert ranking.pages_of(out) == ["c/d01-x01-y01", "c/d02-x01-y01"]
    board = ranking.page_board(out, "c/d02-x01-y01")
    there = {p.point: p.pages["c/d02-x01-y01"] for p in out.points}
    assert [r["point"] for r in board] == sorted(there, key=there.get) and [r["place"] for r in board] == [1, 2, 3, 4]
    assert all(r["loss"] == there[r["point"]] and r["rank"] == next(p.rank for p in out.points if p.point == r["point"]) for r in board)
    assert ranking.page_board(out, "c/nowhere") == []
    mine = {m.quantity: m for m in ranking.page_marginals(out, "c/d01-x01-y01", axes)}
    alone = ranking.rank([r for r in rows if r["page"] == "c/d01-x01-y01"], ONE, values=axes)
    assert {q: [(r.value, r.best) for r in m.rows] for q, m in mine.items()} == \
        {m.quantity: [(r.value, r.best) for r in m.rows] for m in alone.marginals}
    assert ranking.page_marginals(out, "c/d01-x01-y01", {}) == []
