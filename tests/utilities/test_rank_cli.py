"""`heimdall u-res rank`: the leaderboard, marginals and baselines read from a statistics.csv with no page drawn, a row a Run for an
Errand; `heimdall u-res stats` measures them. The tables are written by hand, so each number is
checked against the engine's own."""

from __future__ import annotations

import csv
import json
import shutil
import math

import pytest

from core.cli import parse as cli_parse
from core.cli import drawing as cli_plot
from utilities.rank import rank as rankcmd
from core.primitives.errors import HeimdallError
from stats import table


def row(point, loss, page="p1", obj="run/pt/jet", **values):
    base = {name: 0.0 for name in ("log_yield_ratio", "log_dev_shrunk", "tilt", "peak_pull2")}
    return {"stratum": "c", "page": page, "object": obj, "point": point, "curve": point, "is_reference": False, "ndf": 10, "bins": 10,
            **base, "chi2_ndf": loss, **values}


def reference(page="p1", obj="run/pt/jet"):
    return {**row("data", 1.0, page, obj), "is_reference": True}


def make_run(root, name, rows, serial=None, axes=None, ranking=None):
    folder = root / name
    out = folder / "statistics" / "totality" / "numbers"
    out.mkdir(parents=True)
    names = ["chi2_ndf", "log_yield_ratio", "log_dev_shrunk", "tilt", "peak_pull2"]
    with open(out / "statistics.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=table.columns_for(names), restval="")
        writer.writeheader()
        writer.writerows([{k: ("" if isinstance(v, float) and v != v else v) for k, v in r.items()} for r in rows])
    ranking = {"metrics": ["chi2_ndf"], **(ranking or {})}             # the rows are made to be ranked by their χ²/ndf
    (out / "statistics.json").write_text(json.dumps(table.sidecar_of(names, ranking, axes)), encoding="utf-8")
    if serial is not None:
        (folder / "plot.toml").write_text(f'[source]\nformat = 2\nserial = {serial}\n', encoding="utf-8")
    return folder


@pytest.fixture
def results(tmp_path, monkeypatch):
    monkeypatch.setenv("HEIMDALL_RESULTS", str(tmp_path))
    return tmp_path


def args(target, **over):
    given = {"target": target, "draw_sets": None, "by": None, "baseline": None, "json": False}
    return type("Args", (), {**given, **over})()


AXES = {"py8_a": {"generator": "py8", "pdf": "a"}, "py8_b": {"generator": "py8", "pdf": "b"},
        "hw7_a": {"generator": "hw7", "pdf": "a"}, "hw7_b": {"generator": "hw7", "pdf": "b"}}


def sweep_rows():
    losses = {"py8_a": 1.0, "py8_b": 2.0, "hw7_a": 4.0, "hw7_b": 5.0}
    return [reference(), *(row(p, v) for p, v in losses.items())]


def test_a_run_prints_its_leaderboard_best_first(results, capsys):
    make_run(results, "A/E/R1", sweep_rows(), serial=3, axes=AXES)
    assert rankcmd.run(args("A/E/R1")) == 0
    out = capsys.readouterr().out
    assert "A/E/R1 (run 3) · totality" in out
    places = [line.split()[1] for line in out.splitlines() if line[:2] in ("1.", "2.", "3.", "4.")]
    assert places == ["py8_a", "py8_b", "hw7_a", "hw7_b"]
    assert "By generator:" in out and "By pdf:" in out
    assert "Baseline" not in out                                  # none was asked


def test_the_terminal_says_the_summarys_column_words_shortened_only_to_fit_80_characters(results, capsys):
    """R3: the summary's words; SHORT shortens a long form only, and the leaderboard's header fits 80 characters."""
    from stats import ranking
    long_forms = {words for words, _ in (*ranking.BOARD_HEADERS, *ranking.MARGINAL_HEADERS)} | {ranking.SAME_AS_BEST}
    assert set(rankcmd.SHORT) <= long_forms and all(len(short) < len(long) for long, short in rankcmd.SHORT.items())
    make_run(results, "A/E/R1", sweep_rows(), axes=AXES)
    assert rankcmd.run(args("A/E/R1")) == 0
    lines = capsys.readouterr().out.splitlines()
    board = lines[lines.index("Leaderboard:") + 1]
    assert [h.strip() for h in board.split("  ") if h.strip()][:4] == ["point", "loss ↓0", "worst page", "its loss ↓0"]
    at = next(i for i, l in enumerate(lines) if l.startswith("By generator: "))
    assert [h.strip() for h in lines[at + 1].split("  ") if h.strip()] == \
        ["generator", "× vs peers ↓", "± SE", "× vs best ↓", "typical loss ↓0", "best ↓0", "peer groups", "set aside",
         "vetoed, broken", "no peer"]
    assert len(lines[lines.index("Leaderboard:") + 1]) <= 80                 # the long worst page's header would pass it
    assert "same as best" in lines[at + 4] and "within 2 SE" not in lines[at + 4]
    table = lines[at + 3:at + 5]                                              # a value's mark under the table, never widening it
    assert "not robust" not in "".join(table) and any(r.split()[1].endswith("*") for r in table)
    assert "  * py8: n = 2: not robust" in lines[at + 5:at + 8]


def test_json_carries_the_same_numbers_and_the_baseline(results, capsys):
    make_run(results, "A/E/R1", sweep_rows(), axes=AXES)
    assert rankcmd.run(args("A/E/R1", json=True, baseline="generator=py8")) == 0
    data = json.loads(capsys.readouterr().out)["tables"][0]
    losses = {s["point"]: s["loss"] for s in data["leaderboard"]}
    assert losses["py8_a"] < losses["py8_b"] < losses["hw7_a"] < losses["hw7_b"]
    assert [s["rank"] for s in data["leaderboard"]] == [1, 2, 3, 4] and all(s["vetoed"] is False for s in data["leaderboard"])
    assert not {"standings", "place", "score", "veto", "axis"} & {*data, *data["leaderboard"][0], *data["marginals"][0]}
    marginal = {m["quantity"]: {v["value"]: v for v in m["values"]} for m in data["marginals"]}
    assert marginal["generator"]["py8"]["n"] == 2 and marginal["generator"]["py8"]["effect"] < marginal["generator"]["hw7"]["effect"]
    gen = next(m for m in data["marginals"] if m["quantity"] == "generator")
    assert gen["strata"] == ["pdf"] and gen["headline"].startswith("generator: py8, ×") and "level" in gen["values"][0]
    deltas = {r["point"]: r for r in data["baseline"]["rows"]}
    assert deltas["hw7_a"]["partner"] == "py8_a" and deltas["hw7_a"]["delta"] == pytest.approx(losses["hw7_a"] - losses["py8_a"])
    assert data["baseline"]["filter"] == {"generator": "py8"}


def test_a_filter_is_quantity_value_pairs_or_a_point_name():
    assert rankcmd.parse_filter("generator=py8, pdf=a") == {"generator": "py8", "pdf": "a"}
    assert rankcmd.parse_filter(" py8_a ") == "py8_a"
    with pytest.raises(HeimdallError, match="not quantity=tag"):
        rankcmd.parse_filter("generator=py8,pdf")


def test_a_table_without_values_says_so_when_marginals_were_asked(results, capsys):
    make_run(results, "A/E/R1", sweep_rows())
    assert rankcmd.run(args("A/E/R1", by="generator")) == 0
    out = capsys.readouterr().out
    assert "no marginals or baseline" in out and "By generator" not in out


def test_an_errand_prints_a_row_a_run_over_the_pages_they_share(results, capsys):
    one = [reference("p1"), reference("p2", "run/pt/b"), row("x", 1.0, "p1"), row("x", 1.0, "p2", "run/pt/b")]
    two = [reference("p1"), row("x", 9.0, "p1")]                    # only p1: the shared page
    make_run(results, "A/E/R1", one, serial=1)
    make_run(results, "A/E/R2", two, serial=2)
    assert rankcmd.run(args("A/E", json=True)) == 0
    runs = {r["serial"]: r for r in json.loads(capsys.readouterr().out)["runs"]}
    assert set(runs) == {"1", "2"} and runs["1"]["pages"] == runs["2"]["pages"] == 1
    assert runs["1"]["loss"] < runs["2"]["loss"] and runs["2"]["best"] == "x" and runs["1"]["points"] == 1
    assert rankcmd.run(args("A/E")) == 0
    text = capsys.readouterr().out
    assert "each Run's loss over the 1 page(s) its Runs share" in text and "A/E/R1" in text and "A/E/R2" in text


def test_sets_picks_the_sets_named_and_a_missing_one_is_refused(results):
    make_run(results, "A/E/R1", sweep_rows())
    shutil.copytree(results / "A/E/R1/statistics/totality", results / "A/E/R1/statistics/pdfs")
    assert [t.set for t in rankcmd.tables_of("A/E/R1", "totality", False)] == ["totality"]
    assert [t.set for t in rankcmd.tables_of("A/E/R1", "pdfs,totality", False)] == ["pdfs", "totality"]
    assert cli_parse.parse(["u-res", "rank", "A/E/R1", "--sets", "pdfs,totality"]).draw_sets == "pdfs,totality"
    with pytest.raises(SystemExit):
        cli_parse.parse(["u-res", "rank", "A/E/R1", "--set", "totality"])
    with pytest.raises(HeimdallError, match="no statistics in A/E/R1 for nope"):
        rankcmd.tables_of("A/E/R1", "nope", False)
    with pytest.raises(HeimdallError, match="no results folder"):
        rankcmd.tables_of("A/E/R9", None, False)


def test_the_target_across_reads_the_errands_own_folder(results, capsys):
    make_run(results, "A/E", sweep_rows(), axes=AXES)
    make_run(results, "A/E/R1", sweep_rows())
    assert [t.run for t in rankcmd.tables_of("A/E", None, True)] == ["A/E"]
    assert [t.run for t in rankcmd.tables_of("A/E", None, False)] == ["A/E/R1"]      # <A>/<E>: its Runs
    assert rankcmd.run(args("A/E/across")) == 0
    assert "A/E · totality" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        cli_parse.parse(["u-res", "rank", "A/E", "--across"])


def test_a_table_scored_with_its_own_settings_keeps_them_and_by_overlays(results):
    make_run(results, "A/E/R1", sweep_rows(), axes=AXES, ranking={"by": ["pdf"], "over_objects": "median"})
    (t,) = rankcmd.tables_of("A/E/R1", None, False)
    st, axes = rankcmd.settings_for(t)
    assert st.by == ("pdf",) and st.over_objects == "median" and axes == AXES
    assert rankcmd.settings_for(t, rankcmd.flags_of(args("x", by="generator,pdf")))[0].by == ("generator", "pdf")
    assert rankcmd.settings_for(t, rankcmd.flags_of(args("x", baseline="generator=hw7")))[0].baseline == {"generator": "hw7"}


def test_an_infinite_loss_prints_as_infinity_not_a_crash(results, capsys):
    make_run(results, "A/E/R1", [reference(), row("a", 1.0), row("b", math.inf)], axes={})
    assert rankcmd.run(args("A/E/R1")) == 0
    assert "∞" in capsys.readouterr().out


def test_the_parser_takes_rank_and_plot_stages():
    p = cli_parse.parser()
    got = p.parse_args(["rank", "A/E/across", "--sets", "totality", "--by", "generator", "--baseline", "pdf=a", "--json"])
    assert (got.target, got.draw_sets, got.by, got.baseline, got.json) == ("A/E/across", "totality", "generator", "pdf=a", True)
    assert p.parse_args(["plot", "A/E/R1", "--stages", "stats"]).stages == "stats"


def test_restat_is_a_mode_and_needs_the_stats_stage():
    got = cli_parse.parser().parse_args(["plot", "A/E/R1", "--restat"])
    assert got.restat is True and cli_parse.parser().parse_args(["plot", "A/E/R1"]).restat is False
    assert cli_parse.NOT_PREFERENCES["restat"][0].startswith("a mode")
    with pytest.raises(HeimdallError, match="this job's stages have no stats"):
        cli_plot.document_stages(got)


def test_a_vetoed_point_is_last_with_its_reason_and_the_json_holds_the_record(results, capsys):
    names = ["chi2_ndf", "log_yield_ratio", "log_dev_shrunk", "tilt", "peak_pull2", "peak_bin_ratio", "yield_sign"]
    rows = [reference(), row("blown", 1.0, peak_bin_ratio=10.7, yield_sign=0.0), row("fine", 3.0, peak_bin_ratio=0.1, yield_sign=0.0)]
    folder = make_run(results, "A/E/R1", [reference()], axes={}, ranking={"gates": True})
    out = folder / "statistics" / "totality" / "numbers"
    with open(out / "statistics.csv", "w", encoding="utf-8", newline="") as handle:          # a table with the gate columns
        writer = csv.DictWriter(handle, fieldnames=table.columns_for(names), restval="")
        writer.writeheader()
        writer.writerows(rows)
    assert rankcmd.run(args("A/E/R1", json=True)) == 0
    (got,) = json.loads(capsys.readouterr().out)["tables"]
    board = got["leaderboard"]
    assert [(s["point"], s["rank"], s["vetoed"], s["failed_pages"]) for s in board] == [("fine", 1, False, 0), ("blown", None, True, 1)]
    assert board[1]["gate_reason"] == "a bin 10^10.7 × reference on 1 of 1 page"
    assert got["flat"] is True and list(got["method"])[0] == "gates"
    assert any(c["name"] == "gate peak_bin_ratio" and c["source"] == "registry" for c in got["method"]["gates"])
    assert rankcmd.run(args("A/E/R1")) == 0
    text = capsys.readouterr().out
    assert text.index("fine") < text.index("blown") and "vetoed: blown: a bin 10^10.7 × reference on 1 of 1 page" in text


def test_an_errands_run_row_never_names_a_vetoed_point_its_best(results, capsys):
    """A Run's best and loss are over its passing points; the vetoed are counted beside."""
    names = ["chi2_ndf", "log_yield_ratio", "log_dev_shrunk", "tilt", "peak_pull2", "peak_bin_ratio", "yield_sign"]
    rows = [reference(), row("blown", 1.0, peak_bin_ratio=10.7, yield_sign=0.0), row("fine", 3.0, peak_bin_ratio=0.1, yield_sign=0.0)]
    for name, serial in (("A/E/R1", 1), ("A/E/R2", 2)):
        out = make_run(results, name, [reference()], serial=serial, axes={}, ranking={"gates": True}) / "statistics" / "totality" / "numbers"
        with open(out / "statistics.csv", "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=table.columns_for(names), restval="")
            writer.writeheader()
            writer.writerows(rows)
    assert rankcmd.run(args("A/E", json=True)) == 0
    for run in json.loads(capsys.readouterr().out)["runs"]:
        assert (run["best"], run["points"], run["vetoed"]) == ("fine", 1, 1) and run["loss"] == run["best_loss"]
    assert rankcmd.run(args("A/E")) == 0
    assert "vetoed" in capsys.readouterr().out


# ── the record shown (grand-ranking 5.4) ──────────────────────────────────────────────────────────────

def test_each_terminal_table_has_its_made_by_line_under_it(results, capsys):
    make_run(results, "A/E/R1", sweep_rows(), axes=AXES)
    assert rankcmd.run(args("A/E/R1")) == 0
    lines = capsys.readouterr().out.splitlines()
    board = lines.index("Leaderboard:")
    blank = lines.index("", board)
    assert lines[blank - 1].startswith("  made by: ") and any(l.startswith("  made by: boards: one (table).") for l in lines[board:blank])
    for quantity in ("generator", "pdf"):
        at = next(i for i, l in enumerate(lines) if l.startswith(f"By {quantity}: "))
        under = lines[at:lines.index("", at)]
        assert "  made by: by: every varied quantity (default). the quantities whose marginals are shown" in under
        assert any(l.startswith(f"  made by: Peer groups of {quantity} (table). Points equal in ") for l in under)


def test_method_prints_the_whole_record_and_no_table(results, capsys):
    from stats import ranking
    make_run(results, "A/E/R1", sweep_rows(), axes=AXES)
    assert rankcmd.run(args("A/E/R1", method=True)) == 0
    out = capsys.readouterr().out
    assert "Leaderboard:" not in out
    _, _, _, result = rankcmd.ranked(rankcmd.tables_of("A/E/R1", None, False)[0])
    for stage in ranking.Method.STAGES:
        assert (f"\n{ranking.Method.TITLES[stage]}:\n" in out) == bool(getattr(result.method, stage)), stage
    assert all(f"  {line}" in out for line in result.method.lines())


def test_json_carries_the_method_the_sidecar_holds(results, capsys):
    folder = make_run(results, "A/E/R1", sweep_rows(), axes=AXES)
    side = folder / "statistics" / "totality" / "numbers" / "statistics.json"
    _, _, _, result = rankcmd.ranked(rankcmd.tables_of("A/E/R1", None, False)[0])
    side.write_text(json.dumps({**json.loads(side.read_text(encoding="utf-8")), "method": result.method.as_dict()}), encoding="utf-8")
    assert rankcmd.run(args("A/E/R1", json=True)) == 0
    (got,) = json.loads(capsys.readouterr().out)["tables"]
    assert got["method"] == json.loads(side.read_text(encoding="utf-8"))["method"]
    assert got["made_by"]["leaderboard"] == result.method.made_by("leaderboard")


def test_json_writes_a_number_it_has_not_as_null(results, capsys):
    rows = [*sweep_rows(), row("py8_c", 3.0), row("empty", float("nan"))]    # pdf c in one stratum; a point with no loss
    make_run(results, "A/E/R1", rows, axes={**AXES, "py8_c": {"generator": "py8", "pdf": "c"}, "empty": {"generator": "hw7", "pdf": "d"}})
    assert rankcmd.run(args("A/E/R1", json=True)) == 0
    (got,) = json.loads(capsys.readouterr().out)["tables"]
    empty = next(p for p in got["leaderboard"] if p["point"] == "empty")
    assert empty["loss"] is None and empty["rank"] is None
    assert any(v["effect_se"] is None for m in got["marginals"] for v in m["values"])      # a value with one stratum


def test_a_terminal_that_is_not_utf8_gets_ascii_and_never_an_encoding_error(results, capsys, monkeypatch):
    import io
    import sys
    make_run(results, "A/E/R1", sweep_rows(), axes=AXES)
    real = sys.stdout
    for method in (False, True):
        raw = io.BytesIO()
        shown = io.TextIOWrapper(raw, encoding="ascii")                   # a real ASCII stream: it refuses what it cannot encode
        monkeypatch.setattr("sys.stdout", shown)
        assert rankcmd.run(args("A/E/R1", method=method, detail=True)) == 0
        shown.flush()
        text = raw.getvalue().decode("ascii")
        if not method:
            header = next(l for l in text.splitlines() if "worst page" in l)
            assert "loss [v0]" in header and "x vs peers [v]" in text
            assert "chi2_ndf [v0]" in text                                    # a metric's own: floored at 0
        assert "A/E/R1" in text
    monkeypatch.setattr("sys.stdout", real)
    assert rankcmd.run(args("A/E/R1", detail=True)) == 0
    out = capsys.readouterr().out
    assert "loss ↓0" in out and "× vs peers ↓" in out and "chi2_ndf ↓0" in out  # pytest's capture is UTF-8


def test_head_to_head_all_adds_the_matches_and_the_record_names_the_flag(results, capsys):
    make_run(results, "A/E/R1", sweep_rows(), axes=AXES)
    assert rankcmd.run(args("A/E/R1", head_to_head="all", trim=0.1, detail=True, json=True)) == 0
    (got,) = json.loads(capsys.readouterr().out)["tables"]
    (match,) = got["head_to_head"]["pages"]
    assert match["page"] == "p1" and set(match["points"]) == {"py8_a", "py8_b", "hw7_a", "hw7_b"}
    sources = {c["name"]: c["source"] for stage in got["method"].values() for c in stage}
    assert sources["head_to_head"] == "--head-to-head" and sources["trim"] == "--trim" and sources["detail"] == "--detail"
    assert got["made_by"]["leaderboard"] and "head_to_head: all (--head-to-head)." in got["head_to_head"]["made_by"][0]
    assert rankcmd.run(args("A/E/R1", head_to_head="all", detail=True)) == 0
    out = capsys.readouterr().out
    assert "Head to head: p1 (the row's loss less the column's):" in out and "Metric values:" in out


def test_the_parser_takes_the_flags_that_reach_the_engine():
    p = cli_parse.parser()
    got = p.parse_args(["rank", "A/E/R", "--trim", "0.1", "--head-to-head", "all", "--detail", "--method"])
    assert (got.trim, got.head_to_head, got.detail, got.method) == (0.1, "all", True, True)
    assert rankcmd.flags_of(got) == {"trim": 0.1, "head_to_head": "all", "detail": True}
    assert p.parse_args(["stats", "A/E/R", "--head-to-head", "em/d01"]).head_to_head == "em/d01"
    assert p.parse_args(["report", "A/E/R", "--head-to-head", "all"]).head_to_head == "all"


def test_key_metrics_under_each_marginal_in_json_and_with_detail(results, capsys):
    """Each marginal's key metrics: a value's median over its points of each point's median (here one page each, so the
    point's χ²/ndf), as JSON and, with --detail, as a table with its "Made by"."""
    make_run(results, "A/E/R1", sweep_rows(), axes=AXES)
    assert rankcmd.run(args("A/E/R1", json=True)) == 0
    data = json.loads(capsys.readouterr().out)["tables"][0]
    gen = next(m for m in data["marginals"] if m["quantity"] == "generator")
    assert gen["key_metrics"] == {"py8": {"chi2_ndf": 1.5}, "hw7": {"chi2_ndf": 4.5}}      # median(1, 2), median(4, 5)
    assert any("a plain level, not matched against peers" in line for line in gen["key_metrics_made_by"])
    assert rankcmd.run(args("A/E/R1", detail=True)) == 0
    out = capsys.readouterr().out
    block = out.split("Key metrics by generator:\n", 1)[1].split("\n\n", 1)[0].splitlines()
    assert block[0].split() == ["generator", "chi2_ndf", "↓0"] and block[2].split() == ["py8", "1.5"]
    assert rankcmd.run(args("A/E/R1")) == 0 and "Key metrics" not in capsys.readouterr().out    # --detail's alone


def test_by_value_prints_each_values_best_points(results, capsys):
    """Round 26 C.1: `rank --by-value`, a block a quantity, each value's best points by loss with their rank; JSON too."""
    make_run(results, "A/E/R1", sweep_rows(), serial=3, axes=AXES)
    assert rankcmd.run(args("A/E/R1", by_value=True)) == 0
    out = capsys.readouterr().out
    assert "each value's best 5 point(s) by loss" in out and "By generator:" in out and "Leaderboard" not in out
    hw7 = [line.split() for line in out.split("By generator:")[1].split("By pdf:")[0].splitlines() if "hw7_" in line]
    assert [w[-3] for w in hw7] == ["hw7_a", "hw7_b"] and [w[-1] for w in hw7] == ["3", "4"]
    assert rankcmd.run(args("A/E/R1", by_value=True, json=True)) == 0
    rows = json.loads(capsys.readouterr().out)["tables"][0]["rows"]
    assert {(r["quantity"], r["value"], r["place"], r["point"]) for r in rows if r["place"] == 1} == {
        ("generator", "py8", 1, "py8_a"), ("generator", "hw7", 1, "hw7_a"), ("pdf", "a", 1, "py8_a"), ("pdf", "b", 1, "py8_b")}


def test_the_parser_takes_by_value():
    assert cli_parse.parse(["u-res", "rank", "A/E/R1", "--by-value"]).by_value is True


def test_the_marginals_say_each_values_best_loss_untrimmed(results, capsys):
    """The developer's word (round 26): a column, "best", each value's lowest loss, untrimmed; in JSON with its point."""
    make_run(results, "A/E/R1", sweep_rows(), serial=3, axes=AXES)
    assert rankcmd.run(args("A/E/R1")) == 0
    block = capsys.readouterr().out.split("By generator:")[1].split("By pdf:")[0].splitlines()
    assert any("best" in line.split() for line in block)
    assert rankcmd.run(args("A/E/R1", json=True)) == 0
    report = json.loads(capsys.readouterr().out)["tables"][0]
    loss = {s["point"]: s["loss"] for s in report["leaderboard"]}
    rows = report["marginals"][0]["values"]
    assert {r["value"]: (r["best_point"], r["best"]) for r in rows} == {"py8": ("py8_a", loss["py8_a"]), "hw7": ("hw7_a", loss["hw7_a"])}
    assert rankcmd._num(loss["hw7_a"]) in next(line for line in block if line.startswith("hw7")).split()


def test_by_observable_prints_one_observables_leaderboard_and_refuses_an_unknown_one(results, capsys):
    """Round 26 C.2, round 50 P3.2: `rank --by-observable OBS` (its name, or its last part): its points by their loss
    on it; `--by-page`, its name before, is refused naming it."""
    rows = [reference(), *(row(p, v) for p, v in {"py8_a": 3.0, "py8_b": 2.0}.items()),
            reference("p2"), *(row(p, v, "p2") for p, v in {"py8_a": 1.0, "py8_b": 5.0}.items())]
    make_run(results, "A/E/R1", rows, axes=AXES)
    assert rankcmd.run(args("A/E/R1", by_observable="p2")) == 0
    out = capsys.readouterr().out
    assert "· p2: its points by their loss on it" in out and "Leaderboard" not in out
    assert [line.split()[1] for line in out.splitlines() if line[:2] in ("1.", "2.")] == ["py8_a", "py8_b"]
    with pytest.raises(HeimdallError, match="no observable 'p9'"):
        rankcmd.run(args("A/E/R1", by_observable="p9"))
    assert cli_parse.parse(["u-res", "rank", "A/E/R1", "--by-observable", "p2"]).by_observable == "p2"
    with pytest.raises(HeimdallError, match="rank --by-page is gone .*--by-observable"):
        cli_parse.parse(["u-res", "rank", "A/E/R1", "--by-page", "p2"])


def board_of(run, set_="totality"):
    """The set's leaderboard.csv as the stats stage writes it, from the engine's own ranking of its statistics.csv."""
    table = rankcmd.Table("", "", set_, run / "statistics" / set_ / "numbers" / "statistics.csv")
    board = rankcmd.leaderboard_of(rankcmd.ranked(table)[3])
    with open(table.csv.parent / "leaderboard.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["rank", "point", "stratum", "loss", "worst_observable"])
        writer.writerows([[i, s["point"], "", s["loss"], s.get("worst_page", "")] for i, s in enumerate(board, 1)])
    return board


def test_within_prints_the_sets_board_of_a_stratum_at_its_places_and_refuses_a_value_it_never_held(results, capsys):
    """Round 50 P3.1: `rank --within Q=V …` reads the set's leaderboard.csv, the points holding those values at their
    places in the set (never ranked again); over an errand's Runs, a block each; an unknown value or quantity refused."""
    for name in ("A/E/R1", "A/E/R2"):
        board_of(make_run(results, name, sweep_rows(), axes=AXES))
    assert rankcmd.run(args("A/E/R1", within=["pdf=b"])) == 0
    out = capsys.readouterr().out
    assert "A/E/R1 · totality · within pdf=b: 2 of its 4 point(s)" in out
    assert [line.split()[1:3] for line in out.splitlines() if line[:2] in ("1.", "2.")] == [["2", "py8_b"], ["4", "hw7_b"]]
    assert rankcmd.run(args("A/E", within=["pdf=a,generator=hw7"], json=True)) == 0
    found = json.loads(capsys.readouterr().out)["tables"]
    assert [(f["run"], [r["point"] for r in f["board"]]) for f in found] == [("A/E/R1", ["hw7_a"]), ("A/E/R2", ["hw7_a"])]
    with pytest.raises(HeimdallError, match="pdf=c: .* never held it") as refused:
        rankcmd.run(args("A/E/R1", within=["pdf=c"]))
    assert refused.value.hint == "its values of pdf: a, b"
    with pytest.raises(HeimdallError, match="varies no quantity 'tune'"):
        rankcmd.run(args("A/E/R1", within=["tune=x"]))
    assert cli_parse.parse(["u-res", "rank", "A/E/R1", "--within", "pdf=a", "generator=py8"]).within == ["pdf=a", "generator=py8"]


def test_analysis_prints_an_analysis_tables_as_the_set_holds_them_and_refuses_one_it_lacks(results, capsys):
    """Round 50 P3.1: `rank --analysis ID` prints `<id>.csv` and `<id>/**.csv` as written (`--json` the same rows); an
    analysis the set lacks is refused naming those it holds."""
    run = make_run(results, "A/E/R1", sweep_rows(), axes=AXES)
    folder = run / "statistics" / "totality" / "numbers"
    (folder / "marginals.csv").write_text("quantity,value,n,best\npdf,a,2,1.0\npdf,b,2,2.0\n", encoding="utf-8")
    (folder / "profiles").mkdir()
    (folder / "profiles" / "pdf.csv").write_text("# colour range 0 to 2\nvalue,loss\na,1.5\n", encoding="utf-8")
    assert rankcmd.run(args("A/E/R1", analysis="marginals")) == 0
    out = capsys.readouterr().out
    assert "A/E/R1 · totality · marginals.csv: 2 row(s)" in out and out.splitlines()[1].split() == ["quantity", "value", "n", "best"]
    assert rankcmd.run(args("A/E/R1", analysis="profiles", json=True)) == 0
    assert json.loads(capsys.readouterr().out)["tables"][0]["tables"] == [{"table": "profiles/pdf.csv", "rows": [{"value": "a", "loss": "1.5"}]}]
    with pytest.raises(HeimdallError, match="has no analysis 'ensemble'") as refused:
        rankcmd.run(args("A/E/R1", analysis="ensemble"))
    assert refused.value.hint == "its analyses: marginals, profiles"


def older(run):
    """A Run with `all` in the layout and a `totality/` of the layout before, as round 42 left a plot set's."""
    totality = run / "statistics" / "totality"
    shutil.copytree(totality / "numbers", run / "statistics" / "all" / "numbers")
    for item in list((totality / "numbers").iterdir()):
        shutil.move(item, totality / item.name)
    (totality / "numbers").rmdir()
    return totality


def test_an_older_table_is_skipped_with_a_line_and_an_absolute_path_ranks(results, capsys):
    """Round 44 P0.3, V555: a Run measured before round 42 keeps a format-3 `totality/` beside `all/`: rank reads `all`,
    says `totality` is skipped and exits 0; an absolute Run path ranks (its leading / was stripped)."""
    run = make_run(results, "A/E/R1", sweep_rows())
    side = older(run) / "statistics.json"
    side.write_text(json.dumps({**json.loads(side.read_text(encoding="utf-8")), "format": 3}), encoding="utf-8")
    assert [t.set for t in rankcmd.tables_of("A/E/R1", None, False)] == ["all"]
    assert "statistics/totality/ is format 3, from before round 42: skipped (heimdall u-res stats A/E/R1 removes it)" \
        in capsys.readouterr().err
    assert rankcmd.run(args("A/E/R1")) == 0 and "A/E/R1 · all" in capsys.readouterr().out
    assert [t.set for t in rankcmd.tables_of(str(run) + "/", None, False)] == ["all"]


def test_the_stats_age_line_skips_an_older_table(results):
    run = make_run(results, "A/E/R1", sweep_rows())
    side = older(run) / "statistics.json"
    side.write_text(json.dumps({**json.loads(side.read_text(encoding="utf-8")), "format": 3}), encoding="utf-8")
    said = []
    cli_plot.stats_age(run, said.append)
    assert said[0] == "stats: statistics/totality/ is format 3, from before round 42: skipped (heimdall u-res stats A/E/R1 removes it)"
    assert said[1].startswith("stats: kept as measured")
