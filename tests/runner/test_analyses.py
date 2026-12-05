"""stats/analyses (round 42 P5.1, S-14): the registry, the ported analyses' tables byte for byte the writers' before
them, each analysis computed when its needs are met and a set's `analyses` narrowing them."""

from __future__ import annotations

import math

import pytest

from stats import analyses, chain, ranking, spec
from test_chain import OBSERVABLES, cube_rows


def ranked_of(table: dict | None = None):
    rows, values = cube_rows(missing=0.0)
    return rows, values, chain.rank(rows, ranking.settings_of(table or {}), None, values)


def test_the_ported_tables_are_the_writers_before_them_byte_for_byte(tmp_path):
    """best_by_value.csv and observables/<o>.csv as statstable.write_best and write_pages wrote them (P4's)."""
    from runner import statstable
    rows, values, ranked = ranked_of()
    results, _ = analyses.run(analyses.Inputs(rows, ranked, values, 3))
    analyses.write(tmp_path / "new", results)
    statstable.write_best(tmp_path / "old" / statstable.BEST, ranking.best_by_value(ranked, values, 3))
    statstable.write_pages(tmp_path / "old" / statstable.OBSERVABLES, ranked)
    old = sorted(p.relative_to(tmp_path / "old") for p in (tmp_path / "old").rglob("*.csv"))
    assert len(old) == 1 + len(OBSERVABLES)
    for rel in old:
        assert (tmp_path / "new" / rel).read_bytes() == (tmp_path / "old" / rel).read_bytes(), rel


def test_each_new_table_holds_the_engines_numbers():
    rows, values, ranked = ranked_of({"by": ["pdf"], "debias": True, "metrics": {"chi2_ndf": 1.0, "tilt": 1.0}})
    results, _ = analyses.run(analyses.Inputs(rows, ranked, values))
    board = results["leaderboard"].tables[""].rows
    assert [(r["point"], r["rank"], r["loss"], r["observables"], r["of"]) for r in board] == \
        [(p.point, p.rank, p.loss, p.n_pages, p.of_pages) for p in ranked.points]
    shown = results["values"].tables[""]
    assert "chi2_ndf debiased" in shown.columns and shown.rows[0]["chi2_ndf debiased"] == ranked.points[0].values["chi2_ndf"] - 1
    margins = results["marginals"].tables[""].rows
    assert [(r["quantity"], r["value"], r["effect"]) for r in margins] == \
        [(m.quantity, r.value, r.effect) for m in ranked.marginals for r in m.rows] and margins
    every = results["observables"].tables[""].rows
    assert len(every) == 12 * 5 and all(r["loss"] == next(p for p in ranked.points if p.point == r["point"]).pages[r["observable"]]
                                        for r in every)


def test_an_analysis_runs_when_its_needs_are_met_and_a_set_narrows_them():
    """K1: baseline when one is named, head_to_head when observables are, the value-wise ones when values are known."""
    rows, values, ranked = ranked_of()
    ids, left = analyses.chosen(ranked.settings, values)
    assert ids == ["leaderboard", "values", "observables", "marginals", "best_by_value", "categories", "profiles", "duets",
                   "slices", "sensitivity", "correlations", "robustness", "pareto", "ensemble"]
    assert left == {"baseline": "no baseline is named ([ranking] baseline)",
                    "head_to_head": "no observable is named ([ranking] head_to_head)"}
    named = ranking.settings_of({"baseline": {"pdf": "a"}, "head_to_head": "ana/d01-x01-y01"})
    assert analyses.chosen(named, values)[0][-2:] == ["baseline", "head_to_head"]
    assert analyses.chosen(named, {})[0] == ["leaderboard", "values", "observables", "categories", "correlations",
                                              "robustness", "pareto", "ensemble", "head_to_head"]
    ids, left = analyses.chosen(ranked.settings, values, ("leaderboard", "marginals"))
    assert ids == ["leaderboard", "marginals"] and left["values"] == "not in the set's analyses"


def test_baseline_and_head_to_head_tables_hold_the_engines_pairs():
    rows, values = cube_rows(missing=0.0)
    st = ranking.settings_of({"baseline": {"pdf": "a"}, "head_to_head": "ana/d01-x01-y01"})
    ranked = chain.rank(rows, st, None, values)
    results, left = analyses.run(analyses.Inputs(rows, ranked, values))
    assert not left
    base = results["baseline"].tables[""].rows
    assert [(r["point"], r["delta"]) for r in base] == [(r.point, r.delta) for r in ranked.baseline.rows]
    played = ranking.head_to_head(rows, "ana/d01-x01-y01", st)
    h2h = results["head_to_head"].tables[""].rows
    assert len(h2h) == len(played["pairs"]) == 66 and h2h[0]["loss"] == played["pairs"][0]["loss"]


def test_the_writer_leaves_no_table_of_an_analysis_left_out(tmp_path):
    rows, values = cube_rows(missing=0.0)
    named = chain.rank(rows, ranking.settings_of({"baseline": {"pdf": "a"}}), None, values)
    analyses.write(tmp_path, analyses.run(analyses.Inputs(rows, named, values))[0])
    assert (tmp_path / "baseline.csv").is_file() and (tmp_path / "observables" / "ana").is_dir()
    plain = chain.rank(rows, ranking.settings_of({}), None, values)
    analyses.write(tmp_path, analyses.run(analyses.Inputs(rows, plain, values), ("leaderboard",))[0])
    assert sorted(p.name for p in tmp_path.iterdir()) == ["leaderboard.csv"]
    text = (tmp_path / "leaderboard.csv").read_text(encoding="utf-8").splitlines()
    first = plain.points[0]
    assert text[1].startswith(f"1,{first.point},,{'%.10g' % first.loss},")


def test_a_sets_analyses_are_checked_by_name_and_narrow_no_observable():
    from runner.errors import HeimdallError
    one = spec.parse("s", {"analyses": ["leaderboard", "marginals"]}, "[stats.sets.s]")
    assert one.analyses == ("leaderboard", "marginals")
    assert all(one.weight_of(o) == 1.0 for o in OBSERVABLES)             # an analysis is no Rivet analysis's name
    with pytest.raises(HeimdallError, match="analyses names 'marginal', which is no analysis") as caught:
        spec.parse("s", {"analyses": ["marginal"]}, "[stats.sets.s]")
    assert "marginals" in str(caught.value.hint)


def test_set_tables_writes_each_analysis_and_names_each_in_the_record(tmp_path):
    from runner import statstable
    rows, values = cube_rows(missing=0.0)
    made = statstable.set_tables(rows, tmp_path, None, {}, set_name="all", values=values, analyses=["leaderboard", "values"])
    assert (tmp_path / "leaderboard.csv").is_file() and (tmp_path / "values.csv").is_file()
    assert not (tmp_path / "best_by_value.csv").exists() and not (tmp_path / "observables").exists()
    record = {c["name"]: c for c in made.ranked.method.as_dict()["analyses"]}
    assert record["leaderboard"]["value"] == ["leaderboard.csv"] and record["marginals"]["value"] == "left out"
    assert record["marginals"]["note"] == "not in the set's analyses" and not math.isnan(made.ranked.points[0].loss)
