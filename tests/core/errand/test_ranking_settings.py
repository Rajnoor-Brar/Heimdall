"""[ranking] and the new [stats] keys: checked when the file is read, names against the registries, a set's own `ranking`
and a figure's `weight`; `heimdall utils explain score` lists the metrics and means."""

from __future__ import annotations

import re

import pytest

from helpers import raw, parse_at
from utilities.knowledge import explain as house_explain
from core.errand import schema
from core.primitives.errors import HeimdallError
from core.errand.sweep_sets import set_entries


def test_ranking_is_a_section_with_its_keys(scratch):
    score = {"metrics": {"chi2_ndf": 1, "log_yield_ratio": 2, "js_divergence": 0.5}, "cost": "thresholds", "thresholds": {"log_yield_ratio": [0.01, 0.1]},
             "weights": {"d01-*": 2}, "over_objects": "rms", "veto_loss": 3.0, "dominated": True, "aggregate": "rms", "weights_by": "equal",
             "by": ["pdf"], "baseline": {"pdf": "NNPDF23lo"}, "gates": ["peak_bin_ratio"], "trim": 0.1}
    errand = parse_at(raw(ranking=score), scratch / "t.toml")
    assert errand.ranking == score
    assert parse_at(raw(), scratch / "u.toml").ranking == {}
    assert parse_at(raw(ranking={"metrics": ["log_yield_ratio", "tilt"]}), scratch / "v.toml").ranking == {"metrics": ["log_yield_ratio", "tilt"]}


@pytest.mark.parametrize("bad,message", [
    ({"metrics": ["chi2_nfd"]}, "no metric 'chi2_nfd'"),
    ({"metrics": {"nope": 1}}, "no metric 'nope'"),
    ({"metrics": {"log_yield_ratio": -1}}, "a number of zero or more"),
    ({"thresholds": {"log_yield_ratio": [0.1]}}, r"\[good, bad\]"),
    ({"thresholds": {"log_yield_ratio": [0.1, 0.1]}}, r"\[good, bad\]"),
    ({"thresholds": {"zzz": [0.1, 0.2]}}, "no metric 'zzz'"),
    ({"thresholds": {"chi2_ndf": [5.0, 1.5]}}, "reversed: good is past bad for Lower the Better"),
    ({"thresholds": {"n_eff": [100.0, 1000.0]}}, "reversed: good is past bad for Higher the Better"),
    ({"thresholds": {"n_eff": [0.0, 100.0]}}, "reversed"),
    ({"thresholds": {"yield_ratio": [0.065, 0.009]}}, "reversed: good is past bad for Target One"),
    ({"thresholds": {"pull_autocorr": [0.8, 0.35]}}, "reversed: good is past bad for Target Zero"),
    ({"weights": {"d01-*": "heavy"}}, "a number of zero or more"),
    ({"over_objects": "rmss"}, "no mean 'rmss'"),
    ({"over_pages": "rms"}, "over_pages is over_objects"),
    ({"cost": "zscore"}, "must be one of"),
    ({"veto_loss": -1.0}, "at least"),
    ({"aggregate": "sum"}, "must be one of"),
    ({"surprise": 1}, "unknown key 'surprise'"),
    ({"gates": ["chi2_ndf"]}, "'chi2_ndf' is not a gate metric"),
    ({"gates": "peak_bin_ratio"}, "true or false"),
    ({"trim": 0.5}, "under 0.5"),
    ({"trim": -0.1}, "at least"),
    ({"trim_min": -1}, "at least"),
    ({"trim_min": 2.5}, "int|whole"),
    ({"trim_min": True}, "int|whole"),
])
def test_a_bad_ranking_is_refused_with_a_hint(scratch, bad, message):
    with pytest.raises(HeimdallError, match=message):
        parse_at(raw(ranking=bad), scratch / "t.toml")


def test_thresholds_in_their_polarity_s_order_are_taken(scratch):
    pairs = {"chi2_ndf": [1.5, 5.0], "n_eff": [1000.0, 100.0], "yield_ratio": [0.01, 0.1], "pull_autocorr": [0.3, 0.9]}
    assert parse_at(raw(ranking={"thresholds": pairs}), scratch / "t.toml").ranking == {"thresholds": pairs}


def test_a_mistyped_metric_gets_a_hint(scratch):
    with pytest.raises(HeimdallError) as caught:
        parse_at(raw(ranking={"metrics": ["chi2_nfd"]}), scratch / "t.toml")
    assert "chi2_ndf" in str(caught.value)
    with pytest.raises(HeimdallError) as caught:
        parse_at(raw(ranking={"over_objects": "trimed"}), scratch / "t.toml")
    assert "trimmed" in str(caught.value)


def test_stats_takes_metrics_and_centres_and_checks_the_names(scratch):
    errand = parse_at(raw(stats={"metrics": ["chi2_ndf", "log_yield_ratio", "js_divergence"], "centres": "barycentre"}), scratch / "t.toml")
    assert errand.stats == {"metrics": ["chi2_ndf", "log_yield_ratio", "js_divergence"], "centres": "barycentre"}
    with pytest.raises(HeimdallError, match="no metric 'jss'"):
        parse_at(raw(stats={"metrics": ["jss"]}), scratch / "u.toml")
    with pytest.raises(HeimdallError, match="must be one of"):
        parse_at(raw(stats={"centres": "median"}), scratch / "v.toml")


def test_a_set_may_carry_its_own_ranking_and_a_figure_its_weight():
    got = set_entries([{"name": "lo", "points": ["py8"], "ranking": {"over_objects": "median", "veto_loss": 2.0}}], "w")
    assert got[0].ranking == {"over_objects": "median", "veto_loss": 2.0}
    with pytest.raises(HeimdallError, match="unknown key"):
        set_entries([{"name": "lo", "points": ["py8"], "ranking": {"bogus": 1}}], "w")
    assert "weight" in schema.FIGURE_OWN and schema.keys("figure")["weight"]["min"] == 0


def test_explain_ranking_lists_the_keys_the_metrics_by_category_and_the_means():
    lines = "\n".join(house_explain.explain("ranking"))
    for word in ("[ranking]", "thresholds", "metrics, statistical compatibility", "metrics, local defects", "chi2_ndf", "(default)", "wasserstein", "trimmed"):
        assert word in lines, word


def test_explain_one_metric_or_mean_in_full():
    tilt = "\n".join(house_explain.explain("ranking.tilt"))
    assert "good 0.03, bad 0.25" in tilt and "because" in tilt and "by default" in tilt
    trimmed = "\n".join(house_explain.explain("ranking.trimmed"))
    assert "guard" in trimmed and "approximate" in trimmed and "alpha" in trimmed
    assert "[ranking].over_objects" in "\n".join(house_explain.explain("ranking.over_objects"))


def test_trim_min_is_a_whole_number_its_default_five_and_its_source_kept():
    from stats import ranking
    assert ranking.settings_of({}).trim_min == 5 and ranking.settings_of({}).source("trim_min") == "default"
    st = ranking.settings_of({"trim_min": 0})
    assert st.trim_min == 0 and st.source("trim_min") == "[ranking]"
    for bad in (-1, 2.5, True, "5"):
        with pytest.raises(HeimdallError, match="trim_min is a whole number"):
            ranking.settings_of({"trim_min": bad})


DERIVED = {"beam_e": {"from": "energies", "part": 1}}
ENERGIES = {"values": [[41, 5], [275, 18]], "tags": ["5x41", "18x275"]}


@pytest.mark.parametrize("given", [{"ranking": {"by": ["beam_e"]}},
                                   {"ranking": {"by": "beam_e"}},
                                   {"plot__sets": {"mine": {"points": ["all"], "ranking": {"by": ["pdf", "beam_e"]}}}}])
def test_a_derived_axis_in_ranking_by_is_refused_naming_its_source(scratch, given):
    from plots import plot_checks
    changes = {"quantities__energies": ENERGIES, "plot__derived": DERIVED, **given}
    errand = parse_at(raw(**changes), scratch / "t.toml")
    with pytest.raises(HeimdallError, match=re.escape("beam_e is a derived axis; marginals take quantities (energies)")):
        plot_checks.validate(errand)
    plot_checks.validate(parse_at(raw(**{**changes, "plot__derived": None}), scratch / "u.toml"))     # no such axis: not refused here


def test_a_derived_axis_in_by_is_refused_where_a_drawing_ranks_and_by_heimdall_rank(scratch):
    import json
    from types import SimpleNamespace
    from plots import plotdoc
    from utilities.rank import rank as rankcmd
    from plots import statstable
    doc = SimpleNamespace(plot={"derived": DERIVED, "sets": {"mine": {"points": ["all"]}}}, ranking={"by": ["beam_e"]}, path="p.toml")
    with pytest.raises(HeimdallError, match="beam_e is a derived axis"):
        statstable.ranking_of(doc, "mine")
    assert statstable.ranking_of(SimpleNamespace(plot={"sets": {}}, ranking={"by": ["beam_e"]}, path="p"), "x") == {"by": ["beam_e"]}
    run = scratch / "derived_rank" / "R"
    (run / "statistics" / "totality").mkdir(parents=True, exist_ok=True)
    (run / plotdoc.FILE).write_text('[plot.derived.beam_e]\nfrom = "energies"\npart = 1\n', encoding="utf-8")
    (run / "statistics" / "totality" / "statistics.csv").write_text("page\n", encoding="utf-8")
    (run / "statistics" / "totality" / "statistics.json").write_text(json.dumps({"format": 5}), encoding="utf-8")
    table = rankcmd.Table("R", "", "totality", run / "statistics" / "totality" / "statistics.csv")
    with pytest.raises(HeimdallError, match=re.escape("beam_e is a derived axis; marginals take quantities (energies)")):
        rankcmd.settings_for(table, {"by": ["beam_e"]})
    assert rankcmd.settings_for(table, {"by": ["pdf"]})[0].by == ("pdf",)


def test_the_engines_defaults_are_run_tomls():
    """stats may not read the schema (test_imports), so its defaults are its own: each one a [ranking] key of run.toml
    defaults too is that default."""
    import dataclasses
    from core.errand import schema
    from stats.settings import settings_of
    made = settings_of({})
    keys = schema.keys("ranking")
    checked = []
    for field in dataclasses.fields(made):
        entry = keys.get(field.name) or {}
        if "default" in entry:
            value = getattr(made, field.name)
            want = entry["default"]
            if isinstance(value, tuple) and isinstance(want, list):
                want = tuple(want)
            assert value == want or (field.name == "gates" and not value and not want), (field.name, value, want)
            checked.append(field.name)
    assert {"trim", "trim_min", "bootstrap", "cost", "aggregate"} <= set(checked), checked
