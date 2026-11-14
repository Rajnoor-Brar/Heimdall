"""[ranking] and the new [stats] keys: checked when the file is read, names against the registries, a set's own `ranking`
and a figure's `weight`; `heimdall explain score` lists the metrics and means."""

from __future__ import annotations

import re

import pytest

from helpers import raw
from runner import config, house, schema
from runner.errors import HeimdallError
from runner.sweep import set_entries


def test_ranking_is_a_section_with_its_keys(scratch):
    score = {"metrics": {"chi2_ndf": 1, "log_yield_ratio": 2, "js_divergence": 0.5}, "cost": "thresholds", "thresholds": {"log_yield_ratio": [0.01, 0.1]},
             "weights": {"d01-*": 2}, "over_pages": "rms", "veto_loss": 3.0, "dominated": True, "aggregate": "rms", "weights_by": "equal",
             "by": ["pdf"], "baseline": {"pdf": "NNPDF23lo"}, "gates": ["peak_bin_ratio"], "trim": 0.1}
    errand = config.parse(raw(ranking=score), scratch / "t.toml")
    assert errand.ranking == score
    assert config.parse(raw(), scratch / "u.toml").ranking == {}
    assert config.parse(raw(ranking={"metrics": ["log_yield_ratio", "tilt"]}), scratch / "v.toml").ranking == {"metrics": ["log_yield_ratio", "tilt"]}


@pytest.mark.parametrize("bad,message", [
    ({"metrics": ["chi2_nfd"]}, "no metric 'chi2_nfd'"),
    ({"metrics": {"nope": 1}}, "no metric 'nope'"),
    ({"metrics": {"log_yield_ratio": -1}}, "a number of zero or more"),
    ({"thresholds": {"log_yield_ratio": [0.1]}}, r"\[good, bad\]"),
    ({"thresholds": {"log_yield_ratio": [0.1, 0.1]}}, r"\[good, bad\]"),
    ({"thresholds": {"zzz": [0.1, 0.2]}}, "no metric 'zzz'"),
    ({"weights": {"d01-*": "heavy"}}, "a number of zero or more"),
    ({"over_pages": "rmss"}, "no mean 'rmss'"),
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
        config.parse(raw(ranking=bad), scratch / "t.toml")


def test_a_mistyped_metric_gets_a_hint(scratch):
    with pytest.raises(HeimdallError) as caught:
        config.parse(raw(ranking={"metrics": ["chi2_nfd"]}), scratch / "t.toml")
    assert "chi2_ndf" in str(caught.value)
    with pytest.raises(HeimdallError) as caught:
        config.parse(raw(ranking={"over_pages": "trimed"}), scratch / "t.toml")
    assert "trimmed" in str(caught.value)


def test_stats_takes_metrics_and_centres_and_checks_the_names(scratch):
    errand = config.parse(raw(stats={"metrics": ["chi2_ndf", "log_yield_ratio", "js_divergence"], "centres": "barycentre"}), scratch / "t.toml")
    assert errand.stats == {"metrics": ["chi2_ndf", "log_yield_ratio", "js_divergence"], "centres": "barycentre"}
    with pytest.raises(HeimdallError, match="no metric 'jss'"):
        config.parse(raw(stats={"metrics": ["jss"]}), scratch / "u.toml")
    with pytest.raises(HeimdallError, match="must be one of"):
        config.parse(raw(stats={"centres": "median"}), scratch / "v.toml")


def test_a_set_may_carry_its_own_ranking_and_a_figure_its_weight():
    got = set_entries([{"name": "lo", "points": ["py8"], "ranking": {"over_pages": "median", "veto_loss": 2.0}}], "w")
    assert got[0].ranking == {"over_pages": "median", "veto_loss": 2.0}
    with pytest.raises(HeimdallError, match="unknown key"):
        set_entries([{"name": "lo", "points": ["py8"], "ranking": {"bogus": 1}}], "w")
    assert "weight" in schema.FIGURE_OWN and schema.keys("figure")["weight"]["min"] == 0


def test_explain_ranking_lists_the_keys_the_metrics_by_category_and_the_means():
    lines = "\n".join(house.explain("ranking"))
    for word in ("[ranking]", "thresholds", "metrics, statistical compatibility", "metrics, local defects", "chi2_ndf", "(default)", "wasserstein", "trimmed"):
        assert word in lines, word


def test_explain_one_metric_or_mean_in_full():
    tilt = "\n".join(house.explain("ranking.tilt"))
    assert "good 0.03, bad 0.25" in tilt and "because" in tilt and "by default" in tilt
    trimmed = "\n".join(house.explain("ranking.trimmed"))
    assert "guard" in trimmed and "approximate" in trimmed and "alpha" in trimmed
    assert "[ranking].over_pages" in "\n".join(house.explain("ranking.over_pages"))


def test_explain_score_is_refused_naming_explain_ranking():
    for word in ("score", "score.tilt"):
        with pytest.raises(HeimdallError, match="renamed: explain score is explain ranking") as caught:
            house.explain(word)
        assert "heimdall explain ranking" in caught.value.hint


# ── an old metric id: refused in a user's file, read in a record ──────────────────────────────

OLD_IN_PLACE = [
    ({"stats": {"metrics": ["chi2_ndf", "norm"]}}, "[stats].metrics", "norm", "log_yield_ratio"),
    ({"ranking": {"metrics": ["shape"]}}, "[ranking].metrics", "shape", "log_dev_shrunk"),
    ({"ranking": {"metrics": {"worst": 2}}}, "[ranking].metrics", "worst", "peak_pull2"),
    ({"ranking": {"thresholds": {"rho1": [0.3, 0.9]}}}, "[ranking].thresholds", "rho1", "pull_autocorr"),
    ({"plot": {"sets": [{"name": "a", "ranking": {"metrics": ["L4"]}}]}}, "[plot].sets[1].ranking.metrics", "L4", "log_dev_l4"),
    ({"plot": {"sets": {"a": {"ranking": {"thresholds": {"cvar": [1, 2]}}}}}}, "[plot].sets.a.ranking.thresholds", "cvar", "peak_deviance"),
    ({"plot": {"legend_metric": "ratio_dev"}}, "[plot].legend_metric", "ratio_dev", "mean_abs_ratio_dev"),
    ({"plot": {"figures": {"f": {"class": "metric", "metric": "area_ratio"}}}}, "[plot.figures.f].metric", "area_ratio",
     "yield_ratio"),
    ({"plot": {"sets": [{"name": "a", "legend_metric": "ratio_mean"}]}}, "[plot].sets[1].legend_metric", "ratio_mean",
     "mean_bin_ratio"),
    ({"report": {"section": [{"title": "a", "plot": {"legend_metric": "rel_abs_area"}}]}}, "[report].section[1].plot.legend_metric",
     "rel_abs_area", "yield_weighted_abs_dev"),
    ({"report": {"section": [{"title": "a", "stats": ["leaderboard", "chi2_z:ranking"]}]}}, "[report].section[1].stats", "chi2_z",
     "chi2_sigma"),
]


@pytest.mark.parametrize("given,place,old,new", OLD_IN_PLACE)
def test_an_old_metric_id_in_a_users_file_is_refused_naming_its_id_now(given, place, old, new):
    with pytest.raises(HeimdallError, match=f"renamed: {old} is {new}") as caught:
        config.renamed(given, "configs/T/t.toml", recorded=False)
    assert caught.value.where == f"configs/T/t.toml: {place}" and "heimdall migrate" in caught.value.hint


@pytest.mark.parametrize("given,place,old,new", OLD_IN_PLACE)
def test_an_old_metric_id_in_a_record_is_read_as_its_id_now_and_noted_once(given, place, old, new, monkeypatch):
    monkeypatch.setattr(config, "OLD_NAMES", [])
    import json
    read = config.renamed(given, "records/…/config/T/t.toml", recorded=True)
    read = config.renamed(given, "records/…/config/T/t.toml", recorded=True)
    assert old not in json.dumps(read).replace(f'"{new}"', "") and new in json.dumps(read)
    assert config.OLD_NAMES == [f"`{old}` → `{new}`"]
    assert given != read                                                         # a copy: the file's tables are left alone


def test_a_file_with_no_old_name_is_returned_as_it_is():
    given = {"ranking": {"metrics": ["log_dev_shrunk"]}, "plot": {"legend_metric": "chi2_ndf", "sets": ["pdf=A"]}}
    assert config.renamed(given, "t.toml", recorded=False) is given


# ── the table was [score]: its old name and keys refused in a user's file, read in a record ───────────────

OLD_TABLE = [
    ({"score": {"veto": 2}}, "[score]", "[score]", "[ranking]"),
    ({"ranking": {"mean": "median"}}, "[ranking].mean", "mean", "over_pages"),
    ({"ranking": {"normalise": "median"}}, "[ranking].normalise", "normalise", "cost"),
    ({"plot": {"sets": [{"name": "a", "score": {}}]}}, "[plot].sets[1].score", "score", "ranking"),
    ({"report": {"section": [{"title": "a", "stats": ["standings"]}]}}, "[report].section[1].stats", "standings", "leaderboard"),
]


@pytest.mark.parametrize("given,place,old,new", OLD_TABLE)
def test_the_old_ranking_table_and_keys_in_a_users_file_are_refused(given, place, old, new):
    with pytest.raises(HeimdallError, match=f"renamed: {re.escape(old)} is {re.escape(new)}") as caught:
        config.renamed(given, "configs/T/t.toml", recorded=False)
    assert caught.value.where == f"configs/T/t.toml: {place}"


def test_a_records_score_table_reads_as_ranking_with_its_keys_now(monkeypatch):
    monkeypatch.setattr(config, "OLD_NAMES", [])
    read = config.renamed({"score": {"normalise": "median", "veto": 2}}, "records/…/config/T/t.toml", recorded=True)
    assert read == {"ranking": {"cost": "median", "veto_loss": 2}}
    sets = config.renamed({"plot": {"sets": [{"name": "a", "score": {"mean": "rms"}}]}}, "records/…/t.toml", recorded=True)
    assert sets["plot"]["sets"][0] == {"name": "a", "ranking": {"over_pages": "rms"}}


# ── legend_statistic, the figure class statistic and its key: refused in a user's file ──────────────────────

OLD_FIGURE = [
    ({"plot": {"legend_statistic": "chi2_ndf"}}, "[plot].legend_statistic", "legend_statistic", "legend_metric"),
    ({"plot": {"figures": {"f": {"class": "statistic"}}}}, "[plot.figures.f].class", 'class = "statistic"', 'class = "metric"'),
    ({"plot": {"figures": {"f": {"class": "metric", "statistic": "chi2_ndf"}}}}, "[plot.figures.f].statistic", "statistic", "metric"),
]


@pytest.mark.parametrize("given,place,old,new", OLD_FIGURE)
def test_the_old_legend_and_figure_names_in_a_users_file_are_refused(given, place, old, new):
    with pytest.raises(HeimdallError, match=f"renamed: {re.escape(old)} is {re.escape(new)}") as caught:
        config.renamed(given, "configs/T/t.toml", recorded=False)
    assert caught.value.where == f"configs/T/t.toml: {place}"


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
    from runner import plot
    changes = {"quantities__energies": ENERGIES, "plot__derived": DERIVED, **given}
    errand = config.parse(raw(**changes), scratch / "t.toml")
    with pytest.raises(HeimdallError, match=re.escape("beam_e is a derived axis; marginals take quantities (energies)")):
        plot.validate(errand)
    plot.validate(config.parse(raw(**{**changes, "plot__derived": None}), scratch / "u.toml"))     # no such axis: not refused here


def test_a_derived_axis_in_by_is_refused_where_a_drawing_ranks_and_by_heimdall_rank(scratch):
    import json
    from types import SimpleNamespace
    from runner import plotdoc, rankcmd, statstable
    doc = SimpleNamespace(plot={"derived": DERIVED, "sets": {"mine": {"points": ["all"]}}}, ranking={"by": ["beam_e"]}, path="p.toml")
    with pytest.raises(HeimdallError, match="beam_e is a derived axis"):
        statstable.ranking_of(doc, "mine")
    assert statstable.ranking_of(SimpleNamespace(plot={"sets": {}}, ranking={"by": ["beam_e"]}, path="p"), "x") == {"by": ["beam_e"]}
    run = scratch / "derived_rank" / "R"
    (run / "statistics" / "totality").mkdir(parents=True, exist_ok=True)
    (run / plotdoc.FILE).write_text('[plot.derived.beam_e]\nfrom = "energies"\npart = 1\n', encoding="utf-8")
    (run / "statistics" / "totality" / "statistics.csv").write_text("page\n", encoding="utf-8")
    (run / "statistics" / "totality" / "statistics.json").write_text(json.dumps({"format": 2}), encoding="utf-8")
    table = rankcmd.Table("R", "", "totality", run / "statistics" / "totality" / "statistics.csv")
    with pytest.raises(HeimdallError, match=re.escape("beam_e is a derived axis; marginals take quantities (energies)")):
        rankcmd.settings_for(table, {"by": ["beam_e"]})
    assert rankcmd.settings_for(table, {"by": ["pdf"]})[0].by == ("pdf",)
