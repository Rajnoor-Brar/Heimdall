"""runner/statstable.py (V206): the statistics table out of plot.py. A page's numbers as rows, a set's
statistics.csv written and read back as the same rows, and its bar graphs and summary written."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from runner import plot, plot_figures, statstable
from runner.errors import HeimdallError


def binned(numbers: list[dict]) -> list[dict]:
    """The numbers with `measured` bins whose χ²/ndf is each curve's chi2/ndf: ndf bins, the reference 1 ± 0.5, the curve
    above it by √(χ²/ndf ÷ 2) (σ² + σ_ref² = 0.5), so the registry's χ²/ndf is the totals'."""
    out = []
    for n in numbers:
        bins_, step = n.get("ndf") or 11, math.sqrt((n["chi2"] or 0.0) / (n.get("ndf") or 11) * 0.5)
        out.append({**n, "measured": [[float(i), float(i + 1), 1.0 + step, 0.5, 1.0, 0.5] for i in range(bins_)]})
    return out


def page_with_numbers(folder: Path, name: str, numbers: list[dict], bins: bool = False) -> plot_figures.Page:
    """A drawn page as the engine leaves it: its document and, beside it, the numbers it measured (two curves, no data);
    with `bins`, measured bins that give its χ²/ndf (`binned`)."""
    numbers = binned(numbers) if bins else numbers
    config = folder / f"{name}.toml"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text("# a page\n", encoding="utf-8")
    config.with_name(config.name + ".stats.json").write_text(json.dumps({"reference": "curves", "curves": numbers}),
                                                             encoding="utf-8")
    curves = [{"label": label, "path": f"/A/{name}", "point": point} for label, point in (("NNPDF 2.3", "p1"), ("MSTW 2008", "p2"))]
    return plot_figures.Page(f"totality/{name}", config, folder / name, object=f"/A/{name}",
                     document={"curve": curves}, set="totality", rel=name)


NUMBERS = [{"reference": True, "bins": 12, "ndf": 0, "area": 2.5, "area_err": 0.1, "ref_area": 2.5, "cmp_area": 2.5,
            "abs_area": 0.0, "ratio_area": 0.0, "ratio_sum": 12.0, "ratio_width": 12.0, "chi2": None},
           {"reference": False, "bins": 12, "ndf": 11, "area": 3.0, "area_err": 0.2, "ref_area": 2.5, "cmp_area": 3.0,
            "abs_area": 0.6, "ratio_area": 2.4, "ratio_sum": 14.4, "ratio_width": 12.0, "chi2": 22.0}]


def same(a: list[dict], b: list[dict]) -> bool:
    def norm(rows):
        return [{k: ("nan" if isinstance(v, float) and math.isnan(v) else v) for k, v in r.items()} for r in rows]
    return norm(a) == norm(b)


def test_a_statistics_csv_reads_back_as_the_rows_it_was_written_from(tmp_path):
    pages = [page_with_numbers(tmp_path / "pages", name, NUMBERS) for name in ("d01-x01-y01", "d02-x01-y01")]
    rows = [r for p in pages for r in statstable.statistics_of(p)]
    assert statstable.write_statistics(pages, tmp_path / "statistics.csv") == 4
    back = statstable.read(tmp_path / "statistics.csv")
    assert same(back, rows)
    assert back[0]["is_reference"] is True and back[1]["is_reference"] is False
    assert isinstance(back[1]["bins"], int) and isinstance(back[1]["ndf"], int) and math.isnan(back[0]["chi2"])
    assert list(back[0])[:len(statstable.STATISTIC_COLUMNS)] == list(statstable.STATISTIC_COLUMNS)    # the old columns first, in order
    later = ["chi2_sigma", "poisson_dev", "log_yield_ratio", "log_dev_shrunk", "log_dev_l4", "tilt", "pull_autocorr", "peak_pull2",
             "log_ratio_roughness", "n_eff", "peak_bin_ratio", "yield_sign"]
    assert list(back[0])[len(statstable.STATISTIC_COLUMNS):] == later        # then the nine defaults, n_eff shown, the two gates
    assert all(math.isnan(r[k]) for r in back for k in later)                 # no measured bins in these numbers


def test_a_sets_numbers_are_its_csv_bar_graphs_and_summary(tmp_path):
    pages = [page_with_numbers(tmp_path / "pages", name, NUMBERS, bins=True) for name in ("d01-x01-y01", "d02-x01-y01")]
    numbers = tmp_path / "statistics" / "totality"
    count, images = statstable.write_set(pages, numbers, ["png"], ranking={"metrics": ["chi2_ndf"]})
    assert count == 4 and images == 3                                    # a bar graph a page, and the summary
    assert (numbers / "statistics.csv").is_file() and (numbers / "summary.html").is_file()
    assert sorted(p.name for p in (numbers / "bars").iterdir()) == ["d01-x01-y01.png", "d02-x01-y01.png"]
    assert statstable.write_set([], tmp_path / "empty", ["png"]) == (0, 0) and not (tmp_path / "empty").exists()
    bare = tmp_path / "statistics" / "bare"                              # no measured bins: no default metric has a number
    unbinned = [page_with_numbers(tmp_path / "unbinned", name, NUMBERS) for name in ("d01-x01-y01", "d02-x01-y01")]
    assert statstable.write_set(unbinned, bare, ["png"]) == (4, 3) and not (bare / "summary.html").exists()   # its facts page alone


def test_a_commands_head_to_head_flag_reaches_the_sidecar_with_its_source(tmp_path):
    pages = [page_with_numbers(tmp_path / "pages", name, NUMBERS) for name in ("d01-x01-y01", "d02-x01-y01")]
    numbers = tmp_path / "statistics" / "totality"
    with statstable.flagged({"head_to_head": "all"}):                     # `heimdall u-res stats --head-to-head all`
        statstable.write_set(pages, numbers, ["png"], ranking={"metrics": ["chi2_ndf"]})
    side = json.loads((numbers / "statistics.json").read_text(encoding="utf-8"))
    assert side["ranking"]["head_to_head"] == "all" and side["ranking_sources"]["head_to_head"] == "--head-to-head"
    assert {"name": "head_to_head", "value": "all", "source": "--head-to-head"}.items() <= next(
        c for c in side["method"]["optin"] if c["name"] == "head_to_head").items()
    assert statstable.FLAGS.get() == {}                                    # the flag is the command's alone


def measured_page(folder: Path, name: str, y_scale: float = 1.2) -> plot_figures.Page:
    """A page whose stats.json carries `measured` bins: 10 bins, a falling reference, the second curve y_scale times it."""
    ref = [100.0 * math.exp(-0.3 * i) for i in range(10)]
    row = lambda y, i: [float(i), float(i + 1), y, 0.02 * y, ref[i], 0.02 * ref[i]]
    page = page_with_numbers(folder, name, NUMBERS)
    path = page.config.with_name(page.config.name + ".stats.json")
    made = json.loads(path.read_text(encoding="utf-8"))
    made["curves"][0]["measured"] = [row(ref[i], i) for i in range(10)]
    made["curves"][1]["measured"] = [row(y_scale * ref[i], i) for i in range(10)]
    path.write_text(json.dumps(made), encoding="utf-8")
    return page


def test_the_default_metrics_are_columns_computed_from_the_measured_bins(tmp_path):
    page = measured_page(tmp_path / "pages", "d01-x01-y01")
    rows = statstable.statistics_of(page)
    assert [r["log_yield_ratio"] for r in rows][0] == 0.0
    assert rows[1]["log_yield_ratio"] == __import__("pytest").approx(math.log(1.2))
    assert all(math.isfinite(r[k]) for r in rows for k in ("log_dev_shrunk", "tilt", "peak_pull2"))
    assert rows[1]["log_dev_shrunk"] > rows[0]["log_dev_shrunk"]


def test_the_metrics_among_the_old_columns_are_the_registrys_from_the_measured_bins(tmp_path):
    """The five ratios among STATISTIC_COLUMNS are computed once, by stats/ from the measured bins; the engine's
    totals (here saying 1.2, its bins 1.5) are measurements, kept as their own columns, never a second source."""
    from stats import bins, metrics
    page = measured_page(tmp_path / "pages", "d01-x01-y01", y_scale=1.5)
    rows = statstable.statistics_of(page)
    made = json.loads(page.config.with_name(page.config.name + ".stats.json").read_text(encoding="utf-8"))
    curves = bins.curves(made)
    for name in statstable.REGISTRY_COLUMNS:
        assert rows[1][name] == metrics.evaluate(name, curves[1], pool=curves), name
    assert rows[1]["yield_ratio"] == pytest.approx(1.5) and rows[1]["cmp_area"] / rows[1]["ref_area"] == 1.2


def test_a_metric_named_beyond_the_defaults_is_a_column_too(tmp_path):
    page = measured_page(tmp_path / "pages", "d01-x01-y01")
    target = tmp_path / "statistics.csv"
    assert statstable.write_statistics([page], target, ["chi2_ndf", "log_yield_ratio", "js_divergence", "consensus_dev"]) == 2
    back = statstable.read(target)
    assert list(back[0])[-3:] == ["log_yield_ratio", "js_divergence", "consensus_dev"]
    assert math.isnan(back[1]["consensus_dev"])                              # a pooled metric needs three curves; the page has two


def test_the_sidecar_says_what_the_columns_are(tmp_path):
    page = measured_page(tmp_path / "pages", "d01-x01-y01")
    target = tmp_path / "statistics.csv"
    statstable.write_statistics([page], target)
    side = json.loads((tmp_path / "statistics.json").read_text(encoding="utf-8"))
    assert side["format"] == 3 == statstable.FORMAT and statstable.format_of(target) == 3
    assert side["columns"] == list(statstable.read(target)[0])
    assert set(side["metrics"]) == {"chi2_ndf", "yield_weighted_abs_dev", "yield_ratio", "mean_bin_ratio", "mean_abs_ratio_dev",
                                    "chi2_sigma", "poisson_dev", "log_yield_ratio", "log_dev_shrunk", "log_dev_l4", "tilt",
                                    "pull_autocorr", "peak_pull2", "log_ratio_roughness", "n_eff", "peak_bin_ratio",
                                    "yield_sign"}   # the old columns that are metrics too, the nine, n_eff, the gates
    norm = side["metrics"]["log_yield_ratio"]
    assert norm["polarity"] == "lower" and norm["phrase"] == "the smaller the better, and it cannot go below 0" and norm["polarity_name"] == "Lower the Better · floor 0" and norm["scale"] == "linear"
    assert norm["category"] == "normalisation" and norm["thresholds"] == [0.02, 0.15] and norm["default"] and norm["note"]
    assert norm["gate"] is None and not norm["shown"] and side["metrics"]["yield_sign"]["gate"] == 1.0


def test_a_table_of_another_format_is_refused(tmp_path):
    """Format 3 alone: a csv with no sidecar (format 1) or a sidecar of format 2 is refused, saying how to measure it again."""
    old = tmp_path / "statistics.csv"
    old.write_text(",".join(statstable.STATISTIC_COLUMNS) + "\n"
                   + "d01,em,/A/d01,NNPDF,p1,Data,False,9,1.0,0.1,2.0,1.0,1.0,0.5,0.5,0.4,0.3,20.0,9,2.2\n", encoding="utf-8")
    assert statstable.format_of(old) == 1
    for side in (None, {"format": 2}):
        if side:
            (tmp_path / "statistics.json").write_text(json.dumps(side), encoding="utf-8")
        for read in (statstable.sidecar, statstable.read):
            with pytest.raises(HeimdallError, match=f"statistics.json is format {side['format'] if side else 1}; "
                                                    "this Heimdall reads format 3") as caught:
                read(old)
            assert caught.value.hint == "heimdall u-res stats <AER> --restat measures it again"
    assert statstable.columns_for(["log_yield_ratio", "chi2_ndf", "log_yield_ratio"]) == [*statstable.STATISTIC_COLUMNS, "log_yield_ratio"]

def test_a_set_is_ranked_with_the_errands_ranking_and_its_own_laid_over_it(tmp_path):
    from types import SimpleNamespace
    errand = SimpleNamespace(plot={"sets": {"mine": {"points": ["a=1"], "ranking": {"veto_loss": 2.0}}, "other": {"points": ["a=2"]}}},
                             ranking={"over_pages": "median", "veto_loss": 9.0}, stats={"metrics": ["log_yield_ratio"]})
    assert statstable.ranking_of(errand, "mine") == {"over_pages": "median", "veto_loss": 2.0}
    assert statstable.ranking_of(errand, "other") == {"over_pages": "median", "veto_loss": 9.0}
    assert statstable.ranking_of(errand, "totality") == {"over_pages": "median", "veto_loss": 9.0}      # a set it does not name
    assert statstable.ranking_of(SimpleNamespace(plot={}, ranking={}), "totality") == {}


def test_the_columns_are_the_stats_metrics_and_every_metric_scored_and_the_table_keeps_how_it_was_scored(tmp_path):
    assert statstable.metric_names(None, None) == list(statstable.default_metrics())
    score = {"metrics": ["chi2_ndf", "yield_weighted_abs_dev"], "veto_loss": 3.0}
    assert statstable.metric_names({"metrics": ["log_yield_ratio"]}, {**score, "gates": True}) == [
        "log_yield_ratio", "chi2_ndf", "yield_weighted_abs_dev", "peak_bin_ratio", "yield_sign"]                     # the gates in use
    assert statstable.metric_names({"metrics": ["log_yield_ratio"]}, score)[-1] == "yield_weighted_abs_dev"       # gates are opt-in
    pages = [page_with_numbers(tmp_path / "pages", "d01-x01-y01", NUMBERS)]
    numbers = tmp_path / "statistics" / "totality"
    statstable.write_set(pages, numbers, ["png"], None, ["chi2_ndf", "yield_weighted_abs_dev"], score)
    side = statstable.sidecar(numbers / "statistics.csv")
    assert side["ranking"] == score and "yield_weighted_abs_dev" in side["metrics"]
    plain = tmp_path / "plain"
    statstable.write_set(pages, plain, ["png"])
    assert "ranking" not in statstable.sidecar(plain / "statistics.csv")                  # no settings: the defaults, unsaid


def test_a_points_values_are_read_from_the_run_s_plot_document_and_kept_in_the_sidecar(tmp_path):
    run = tmp_path / "run"
    (run / "statistics" / "totality").mkdir(parents=True)
    (run / "plot.toml").write_text(
        '[quantities.generator]\npoints = [{ tag = "py8", value = "pythia" }, { tag = "sh3", value = "sherpa" }]\n'
        '[quantities.pdf]\npoints = [{ tag = "A", value = "a" }, { tag = "B", value = "b" }]\n'
        '[members.py8_B]\nchoice = { generator = 0, pdf = 1 }\n[members.sh3_A]\nchoice = { generator = 1, pdf = 0 }\n'
        '[members.odd]\nchoice = { pdf = 7 }\n', encoding="utf-8")
    numbers = run / "statistics" / "totality"
    axes = statstable.point_values(numbers)
    assert axes == {"py8_B": {"generator": "py8", "pdf": "B"}, "sh3_A": {"generator": "sh3", "pdf": "A"}}
    assert statstable.point_values(tmp_path / "nowhere" / "x") == {}
    pages = [page_with_numbers(tmp_path / "pages", "d01-x01-y01", NUMBERS)]
    statstable.write_set(pages, numbers, ["png"])
    assert statstable.sidecar(numbers / "statistics.csv")["values"] == axes


def test_the_sidecar_names_the_points_a_merged_curve_is_made_of_only_when_there_are_any():
    from stats import table
    assert "merged" not in table.sidecar_of(["chi2_ndf"])
    assert table.sidecar_of(["chi2_ndf"], merged={"em_pdfs": ["em_a", "em_b"]})["merged"] == {"em_pdfs": ["em_a", "em_b"]}


def test_a_table_of_runs_together_has_a_run_column_after_point_and_no_other_table_has(tmp_path):
    from stats import table
    page = page_with_numbers(tmp_path / "pages", "d01-x01-y01", NUMBERS)
    plain = tmp_path / "plain.csv"
    statstable.write_statistics([page], plain)
    assert "run" not in statstable.read(plain)[0] and "run" not in table.sidecar(plain)["columns"]
    page.runs = {"p1": "03·nlo", "p2": "04·pdfs"}
    across = tmp_path / "across.csv"
    assert statstable.write_statistics([page], across) == 2
    rows = statstable.read(across)
    assert [(r["point"], r["run"]) for r in rows] == [("p1", "03·nlo"), ("p2", "04·pdfs")]
    columns = table.sidecar(across)["columns"]
    assert columns[columns.index("point") + 1] == "run" and list(rows[0]) == columns[:len(rows[0])]


def test_a_normalised_pages_curves_know_it_and_their_yield_sign_is_not_asked(tmp_path):
    """A page drawn with `normalise` on: its curves are normalised, so a negative yield is not a gate's failure there."""
    measured = [[0.0, 1.0, -2.0, 0.1, 1.0, 0.1], [1.0, 2.0, -1.0, 0.1, 1.0, 0.1]]
    numbers = [{**NUMBERS[0], "measured": [[lo, hi, ref, e, ref, e] for lo, hi, _, e, ref, _ in measured]},
               {**NUMBERS[1], "measured": measured}]
    flat = page_with_numbers(tmp_path / "flat", "d01-x01-y01", numbers)
    flat.document["page"] = {}
    normed = page_with_numbers(tmp_path / "normed", "d01-x01-y01", numbers)
    normed.document["page"] = {"normalise": "area"}
    assert statstable.statistics_of(flat)[1]["yield_sign"] == 1.0
    assert math.isnan(statstable.statistics_of(normed)[1]["yield_sign"])


def test_a_figures_weight_reaches_the_loss_and_the_sidecar_holds_the_same_record_as_rank(tmp_path):
    """d01's curve has χ²/ndf 22/11 = 2 (z 0.5, cost log2 1.5) and weight 3 from its figure; d02's 44/11 = 4 (z 1.5, cost
    log2 2.5) and weight 1. One category, so a page's loss is its cost, and the point's the ω-weighted RMS:
    √((3 · log2(1.5)² + log2(2.5)²) / 4)."""
    from runner import rankcmd
    from stats import ranking
    worse = [dict(NUMBERS[0]), {**NUMBERS[1], "chi2": 44.0}]
    pages = [page_with_numbers(tmp_path / "pages", "d01-x01-y01", NUMBERS, bins=True), page_with_numbers(tmp_path / "pages", "d02-x01-y01", worse, bins=True)]
    pages[0].weight = 3.0
    numbers = tmp_path / "statistics" / "totality"
    table = {"metrics": ["chi2_ndf"], "weights": {"d01-*": 5.0}}
    statstable.write_set(pages, numbers, ["png"], ranking=table, over={"over_pages": "rms"}, set_name="totality")
    side = json.loads((numbers / "statistics.json").read_text(encoding="utf-8"))
    assert side["page_weights"] == {"d01-x01-y01": 3.0}
    assert side["ranking_sources"] == {"metrics": "[ranking]", "weights": "[ranking]", "over_pages": "set totality"}
    report = rankcmd.report_of(rankcmd.Table("A/E/R", "", "totality", numbers / "statistics.csv"))
    (p2,) = [s for s in report["leaderboard"] if s["point"] == "p2"]
    assert p2["loss"] == pytest.approx(math.sqrt((3 * math.log2(1.5) ** 2 + math.log2(2.5) ** 2) / 4))
    assert json.loads(json.dumps(report["method"])) == side["method"]                  # one record, wherever it is read
    pages_stage = ranking.Method(**{k: tuple(ranking.Choice(**c) for c in v) for k, v in side["method"].items()}).lines("pages")
    assert "page d01-x01-y01: 3 (figure). over [ranking].weights' 'd01-*' = 5" in pages_stage     # the figure's weight won
    assert "Loss of a point (set totality). The rms of its pages' losses, each page weighted (1 by default). This is the number " \
           "the leaderboard ranks." in pages_stage


def stamp_errand(**over):
    from types import SimpleNamespace
    fields = {"plot": {"sets": {"mine": {"points": ["a=1"], "ranking": {"veto_loss": 2.0}}}},
              "stats": {"metrics": ["log_yield_ratio"]}, "ranking": {"over_pages": "median"}}
    return SimpleNamespace(**{**fields, **over})


def test_a_sets_stamp_is_the_same_for_the_same_inputs_and_changes_with_each_of_them(tmp_path, monkeypatch):
    pages = [page_with_numbers(tmp_path / "pages", name, NUMBERS) for name in ("d01-x01-y01", "d02-x01-y01")]
    base = statstable.stamp_of(pages, stamp_errand(), "mine", ["png"])
    assert statstable.stamp_of(list(reversed(pages)), stamp_errand(), "mine", ["png"]) == base      # pages in any order
    assert len(base) == 64
    changed = {
        "[stats]": statstable.stamp_of(pages, stamp_errand(stats={"metrics": ["chi2_ndf"]}), "mine", ["png"]),
        "[ranking]": statstable.stamp_of(pages, stamp_errand(ranking={"over_pages": "mean"}), "mine", ["png"]),
        "own ranking": statstable.stamp_of(pages, stamp_errand(), "totality", ["png"]),
        "formats": statstable.stamp_of(pages, stamp_errand(), "mine", ["png", "pdf"]),
        "a page Paint failed on": statstable.stamp_of(pages, stamp_errand(), "mine", ["png"],
                                                      measured=lambda page: page is not pages[0]),
    }
    stats = pages[0].config.with_name(pages[0].config.name + ".stats.json")
    stats.write_text(json.dumps({"reference": "curves", "curves": NUMBERS[:1]}), encoding="utf-8")
    changed["a page's stats.json"] = statstable.stamp_of(pages, stamp_errand(), "mine", ["png"])
    assert all(stamp != base for stamp in changed.values()), [k for k, v in changed.items() if v == base]
    assert len(set(changed.values())) == len(changed)


def test_a_sets_stamp_changes_with_the_statistics_code(tmp_path, monkeypatch):
    pages = [page_with_numbers(tmp_path / "pages", "d01-x01-y01", NUMBERS)]
    code = tmp_path / "code" / "metrics.py"
    code.parent.mkdir()
    code.write_text("a = 1\n", encoding="utf-8")
    monkeypatch.setattr(statstable, "heimdall_root", lambda: tmp_path)
    monkeypatch.setattr(statstable, "CODE_FILES", ("code/*.py",))
    statstable.code_hash.cache_clear()
    before = statstable.stamp_of(pages, stamp_errand(), "mine", ["png"])
    code.write_text("a = 2\n", encoding="utf-8")
    statstable.code_hash.cache_clear()
    after = statstable.stamp_of(pages, stamp_errand(), "mine", ["png"])
    statstable.code_hash.cache_clear()
    assert before != after


def test_every_pattern_the_stamps_code_names_has_a_file():
    from runner.paths import heimdall_root
    import glob
    assert all(glob.glob(str(heimdall_root() / pattern)) for pattern in statstable.CODE_FILES)
    assert heimdall_root() / "framework" / "plot" / "engine" / "stats.py" in statstable.code_files()   # round 23: it measures


def test_without_pdflatex_the_summary_is_its_web_page_and_says_so(tmp_path, monkeypatch):
    pages = [page_with_numbers(tmp_path / "pages", name, NUMBERS, bins=True) for name in ("d01-x01-y01", "d02-x01-y01")]
    numbers, lines = tmp_path / "statistics" / "totality", []
    monkeypatch.setenv("PATH", str(tmp_path / "bin"))                     # no pdflatex, nor anything else
    count, images = statstable.write_set(pages, numbers, ["png", "pdf"], ranking={"metrics": ["chi2_ndf"]},
                                         work=tmp_path / "work", say=lines.append)
    assert count == 4 and images == 3 and (numbers / "summary.html").is_file()
    assert lines == ["stats: summary.pdf not made: pdflatex is not on PATH (summary.html is)"]
    assert not (numbers / "summary.pdf").exists() and not (numbers / "summary").exists() and not (tmp_path / "work").exists()


def test_a_tex_error_in_the_summary_is_raised_once_its_numbers_are_written_and_its_log_kept(tmp_path):
    bars = statstable.bars()
    pages = [page_with_numbers(tmp_path / "pages", name, NUMBERS, bins=True) for name in ("d01-x01-y01", "d02-x01-y01")]
    for page in pages:
        page.document["curve"][1]["label"] = r"$\mathdefault{MSTW}$"   # mathtext's, so the bar graphs draw; not LaTeX's
    numbers, work = tmp_path / "statistics" / "totality", tmp_path / "work"
    with pytest.raises(bars.Typesetting) as raised:
        statstable.write_set(pages, numbers, ["png", "pdf"], bars, ranking={"metrics": ["chi2_ndf"]}, work=work,
                             say=lambda line: None)
    assert raised.value.line.startswith("! Undefined control sequence") and raised.value.log == work / "summary.log"
    assert (work / "summary.tex").is_file() and (work / "summary.log").is_file()
    assert (numbers / "statistics.csv").is_file() and (numbers / "summary.html").is_file()
    assert sorted(p.name for p in (numbers / "bars").iterdir()) == ["d01-x01-y01.pdf", "d01-x01-y01.png", "d02-x01-y01.pdf",
                                                                   "d02-x01-y01.png"]
    assert not (numbers / "summary.pdf").exists()


def test_the_summary_sets_the_records_formulas_as_display_maths_and_its_web_page_plain(tmp_path):
    bars = statstable.bars()
    pages = [page_with_numbers(tmp_path / "pages", name, NUMBERS, bins=True) for name in ("d01-x01-y01", "d02-x01-y01")]
    numbers, work = tmp_path / "statistics" / "totality", tmp_path / "work"
    statstable.write_set(pages, numbers, ["pdf"], bars, ranking={"metrics": ["chi2_ndf"]}, work=work)
    tex = (work / "summary.tex").read_text(encoding="utf-8")
    record = tex[tex.index(bars.METHOD):]
    for formula in (r"\[ z = \max\left(0,", r"\[ C = \sqrt{", r"\[ L_{\mathrm{page}} = \sqrt{", r"\[ L = \sqrt{"):
        assert formula in record
    assert record.index(r"\[ L = \sqrt{") > record.index(r"\textbf{Loss of a point} (default).") and (numbers / "summary.pdf").is_file()
    page = (numbers / "summary.html").read_text(encoding="utf-8")
    assert '<p class="formula">z = max(0, (q − q_good) / (q_bad − q_good)) ; c = log₂(1 + z)</p>' in page
    assert '<p class="formula">C = √( Σ wᵢ cᵢ² / Σ wᵢ )</p>' in page


@pytest.mark.parametrize("level", ["compact", "dense", "normal", "roomy", "spacious"])
def test_each_density_builds_the_summary_with_its_lengths(tmp_path, level):
    """[stats.summary] density: the summary's .tex holds the level's body, table text and gaps, and is typeset."""
    bars = statstable.bars()
    lengths = bars.typeset.density_of(level)
    pages = [page_with_numbers(tmp_path / "pages", name, NUMBERS) for name in ("d01-x01-y01", "d02-x01-y01")]
    numbers, work = tmp_path / "statistics" / "totality", tmp_path / "work"
    statstable.write_set(pages, numbers, ["pdf"], bars, ranking={"metrics": ["chi2_ndf"]}, work=work, stats={"summary": {"density": level}})
    tex = (work / "summary.tex").read_text(encoding="utf-8")
    line = f"{round(lengths['body'] * lengths['stretch'], 1):g}"
    assert rf"\@setfontsize\normalsize{{{lengths['body']:g}}}{{{line}}}" in tex and rf"\hdSize{{{lengths['table']:g}}}" in tex
    assert rf"\setlength{{\parskip}}{{{lengths['parskip']:g}pt}}" in tex and (numbers / "summary.pdf").is_file()


def test_without_pdftoppm_the_summary_has_its_pdf_and_says_its_png_pages_are_not_made(tmp_path, monkeypatch):
    import os

    def without(folder: str) -> str:                                     # a folder holding pdftoppm: all of it but that
        if not (Path(folder) / "pdftoppm").exists():
            return folder
        bin_ = tmp_path / f"bin{len(list(tmp_path.glob('bin*')))}"
        bin_.mkdir()
        for tool in Path(folder).iterdir():
            if tool.name != "pdftoppm" and tool.is_file() and os.access(tool, os.X_OK):
                (bin_ / tool.name).symlink_to(tool)
        return str(bin_)
    monkeypatch.setenv("PATH", os.pathsep.join(without(d) for d in os.environ["PATH"].split(os.pathsep)))
    pages = [page_with_numbers(tmp_path / "pages", name, NUMBERS) for name in ("d01-x01-y01", "d02-x01-y01")]
    numbers, lines = tmp_path / "statistics" / "totality", []
    statstable.write_set(pages, numbers, ["png", "pdf"], ranking={"metrics": ["chi2_ndf"]}, work=tmp_path / "work",
                         say=lines.append)
    assert lines == ["stats: summary PNG pages not made: pdftoppm is not on PATH"]
    assert (numbers / "summary.pdf").is_file() and not list(numbers.glob("summary/summary_*.png"))


def test_the_count_moves_as_each_bar_graph_settles_and_ends_with_the_summarys_phase(tmp_path, monkeypatch):
    """Round 41 (V542): the summary's web page and summary.tex are written as the set's jobs are listed; the count moves
    as each bar graph's job settles, then the summary's phase."""
    bars = statstable.bars()
    order, real = [], bars.summary_files
    monkeypatch.setattr(bars, "summary_files", lambda *a, **k: order.append(("summary",)) or real(*a, **k))
    pages = [page_with_numbers(tmp_path / "pages", name, NUMBERS) for name in ("d01-x01-y01", "d02-x01-y01")]
    statstable.write_set(pages, tmp_path / "statistics" / "totality", ["png"], bars, ranking={"metrics": ["chi2_ndf"]},
                         counted=lambda n: order.append(("counted", n)), phase=lambda word: order.append(("phase", word)))
    assert order == [("summary",), ("counted", 1), ("counted", 2), ("phase", "summary")]


def test_the_csv_and_its_sidecar_are_each_written_whole_then_renamed(tmp_path, monkeypatch):
    """V444: neither file of the pair is ever half written where a reader looks: each goes to a temporary file first."""
    from pathlib import Path
    renamed, real = [], Path.replace
    monkeypatch.setattr(Path, "replace", lambda self, target: (renamed.append(Path(target).name), real(self, target))[1])
    pages = [page_with_numbers(tmp_path / "pages", "d01-x01-y01", NUMBERS)]
    assert statstable.write_statistics(pages, tmp_path / "statistics.csv") == 2
    assert renamed == ["statistics.csv", statstable.SIDECAR]
    assert sorted(p.name for p in tmp_path.iterdir() if p.is_file()) == ["statistics.csv", statstable.SIDECAR]
    assert statstable.read(tmp_path / "statistics.csv")


def test_bars_are_wanted_by_the_key_unless_the_flag_turns_them_off():
    from types import SimpleNamespace
    assert statstable.bars_wanted(SimpleNamespace(stats=None)) is True
    assert statstable.bars_wanted(SimpleNamespace(stats={"bars": False})) is False
    with statstable.bars_off():
        assert statstable.bars_wanted(SimpleNamespace(stats={"bars": True})) is False
    assert statstable.BARS.get() is None


def test_a_set_measured_without_bars_has_its_tables_and_summary_and_no_bars(tmp_path):
    pages = [measured_page(tmp_path / "pages", name) for name in ("d01-x01-y01", "d02-x01-y01")]
    numbers = tmp_path / "statistics" / "totality"
    drawn = []
    count, images = statstable.write_set(pages, numbers, ["png"], ranking={"metrics": ["chi2_ndf"]}, bars=False,
                                         counted=drawn.append)
    assert count == 4 and images == 1 and drawn == []                     # the summary alone, no page counted
    assert all((numbers / f).is_file() for f in ("statistics.csv", "statistics.json", "summary.html"))
    assert not (numbers / "bars").exists()


def test_a_sets_stamp_says_whether_its_bars_were_drawn(tmp_path):
    pages = [page_with_numbers(tmp_path / "pages", "d01-x01-y01", NUMBERS)]
    on = statstable.stamp_of(pages, stamp_errand(), "mine", ["png"])
    assert statstable.stamp_of(pages, stamp_errand(), "mine", ["png"], bars=True) == on
    assert statstable.stamp_of(pages, stamp_errand(), "mine", ["png"], bars=False) != on


def test_the_bar_graphs_drawn_on_the_commands_pool_are_the_same_bytes_at_one_worker_and_at_two(tmp_path, monkeypatch):
    """Round 26 A.1, round 41 (V542): `workers` above 1 draws the pages on the command's pool (draw.pool), each page a
    job of its own, so its bytes are those of the one-process drawing, and the count still moves page by page."""
    from draw import pool
    slots, real = [], pool._executor
    monkeypatch.setattr(pool, "_executor", lambda workers, tasks: slots.append(workers) or real(workers, tasks))
    monkeypatch.setattr(pool.os, "sched_getaffinity", lambda pid: set(range(4)), raising=False)
    pages = [measured_page(tmp_path / "pages", name) for name in ("d01-x01-y01", "d02-x01-y01", "d03-x01-y01")]
    out = {}
    for workers in (1, 2):
        numbers = tmp_path / str(workers)
        drawn = []
        statstable.write_set(pages, numbers, ["png", "pdf"], ranking={"metrics": ["chi2_ndf"]}, counted=drawn.append,
                             workers=workers)
        assert drawn == [1, 2, 3]
        out[workers] = {p.relative_to(numbers): p.read_bytes() for p in sorted((numbers / "bars").iterdir())}
    assert set(slots) == {2}
    assert out[1] == out[2] and len(out[1]) == 6


def test_a_pages_rows_come_from_the_engines_numbers_in_memory_as_from_its_file(tmp_path):
    """Round 26 A.3: within a drawing, a page's rows are made from Page.computed (no stats.json read); they are the
    rows its stats.json gives, as that file is the same text. Without Page.computed, the file (`--stages stats`)."""
    from paint_goldens import answers, page_of
    from plot.engine import load, page as engine
    golden = next(g for _, g in sorted(answers().items())
                  if "error" not in (g["ranges"] or {}) and not (g["ranges"] or {}).get("heatmap"))
    computed = engine.numbers(page_of(golden), load.Reader())
    drawn = page_with_numbers(tmp_path / "pages", "d01-x01-y01", NUMBERS)
    stats = drawn.config.with_name(drawn.config.name + ".stats.json")
    stats.write_text(computed.to_stats_json() + "\n", encoding="utf-8")
    from_file = statstable.statistics_of(drawn)
    stats.unlink()
    assert statstable.statistics_of(drawn) is None
    drawn.computed = computed
    assert same(statstable.statistics_of(drawn), from_file) and from_file


def test_a_sets_best_points_per_value_are_a_csv_and_a_summary_section_and_its_sidecar_keeps_best_n(tmp_path):
    """Round 26 C.1: best_by_value.csv (ranking.BEST_COLUMNS, written whole; none without rows); the sidecar keeps
    [stats] best_n for `rank --by-value`; the summary's Best by value section, a table a quantity."""
    from stats import ranking
    statstable.write_best(tmp_path / statstable.BEST, [{"quantity": "pdf", "value": "a", "place": 1, "point": "py8_a",
                                                        "cell": "c", "loss": 0.25, "rank": 1}])
    assert (tmp_path / statstable.BEST).read_text(encoding="utf-8") == "quantity,value,place,point,cell,loss,rank\npdf,a,1,py8_a,c,0.25,1\n"
    statstable.write_best(tmp_path / statstable.BEST, [])
    assert not (tmp_path / statstable.BEST).exists()
    pages = [page_with_numbers(tmp_path / "pages", "d01-x01-y01", NUMBERS)]
    numbers = tmp_path / "statistics" / "totality"
    statstable.write_set(pages, numbers, ["png"], ranking={"metrics": ["chi2_ndf"]}, bars=False, best_n=2)
    assert statstable.sidecar(numbers / "statistics.csv")["best_n"] == 2
    base = {"cell": "c", "page": "p1", "object": "run/pt/jet", "is_reference": False, "ndf": 10, "bins": 10, "reference": "data"}
    rows = [{**base, "point": p, "curve": p, "chi2_ndf": v} for p, v in (("py8_a", 1.0), ("py8_b", 2.0), ("hw7_a", 4.0))]
    values = {"py8_a": {"generator": "py8", "pdf": "a"}, "py8_b": {"generator": "py8", "pdf": "b"},
              "hw7_a": {"generator": "hw7", "pdf": "a"}}
    ranked = ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"]}), values=values)
    model = statstable.bars().summary_model(rows, "h", ranked, best_n=1)
    section = next(s for s in model.sections if s.key == "best-by-value")
    assert [t.key for t in section.items] == ["best-generator", "best-generator-made", "best-pdf", "best-pdf-made"]
    assert [r.label for r in section.items[0].rows] == ["generator = py8", "1", "generator = hw7", "1"]


def test_a_set_writes_each_pages_leaderboard_and_its_summary_has_the_pages(tmp_path):
    """Round 26 C.2: statistics/<set>/pages/<page>.csv, each page's points by their loss there (the folder emptied
    first); the summary's Pages section: a table a row a page (every page on the web page), the leaderboards of the
    pages where the leader does worst."""
    from stats import ranking
    base = {"cell": "c", "object": "run/pt/jet", "is_reference": False, "ndf": 10, "bins": 10, "reference": "data"}
    rows = [{**base, "page": page, "point": p, "curve": p, "chi2_ndf": v}
            for page, losses in (("c/d01", {"a": 1.0, "b": 2.0}), ("c/d02", {"a": 9.0, "b": 3.0}))
            for p, v in losses.items()]
    ranked = ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"]}))
    folder = tmp_path / "pages"
    (folder / "old.csv").parent.mkdir(parents=True)
    (folder / "old.csv").write_text("x\n", encoding="utf-8")
    statstable.write_pages(folder, ranked)
    assert sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*.csv")) == ["c/d01.csv", "c/d02.csv"]
    lines = (folder / "c" / "d02.csv").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "place,point,cell,loss,rank" and [line.split(",")[1] for line in lines[1:]] == ["b", "a"]
    model = statstable.bars().summary_model(rows, "h", ranked, best_n=1)
    section = next(s for s in model.sections if s.key == "pages")
    table = section.items[0]
    assert table.key == "pages" and [r.label for r in table.rows] == ["c/d01", "c/d02"]
    assert [c.text.split(" (")[0] for r in table.rows for c in r.cells] == ["c · a", "c · b"]
    assert [i.key for i in section.items if not i.key.endswith("-made")] == ["pages", "page-1", "page-2"]


def test_a_sets_landscape_is_drawn_linked_and_stamped_and_off_with_the_bars(tmp_path):
    """Round 34 P7c.3: with `landscape`, write_set draws each pair of the varied quantities into landscape/<x>-<y>.<fmt>
    and the summary's web page shows it (its PDF does not); the stamp says whether they were drawn; [stats] landscape
    and the bar graphs' switches decide; a set varying one quantity draws none."""
    from types import SimpleNamespace
    run = tmp_path / "run"
    numbers = run / "statistics" / "totality"
    numbers.mkdir(parents=True)
    (run / "plot.toml").write_text(
        '[quantities.a]\npoints = [{ tag = "lo", value = 1.0 }, { tag = "hi", value = 2.0 }]\n'
        '[quantities.b]\npoints = [{ tag = "x", value = "ex" }, { tag = "y", value = "why" }]\n'
        '[members.p2]\nchoice = { a = 0, b = 0 }\n[members.p3]\nchoice = { a = 1, b = 1 }\n', encoding="utf-8")
    assert statstable.quantity_numbers(numbers) == {"a": {"lo": 1.0, "hi": 2.0}}
    three = NUMBERS + [{**NUMBERS[1], "chi2": 44.0}]
    pages = []
    for name in ("d01-x01-y01", "d02-x01-y01"):
        page = page_with_numbers(tmp_path / "pages", name, three, bins=True)
        page.document = {"curve": [{"label": p, "path": f"/A/{name}", "point": p} for p in ("p1", "p2", "p3")]}
        pages.append(page)
    statstable.write_set(pages, numbers, ["png"], ranking={"metrics": ["chi2_ndf"]}, landscape=True)
    assert sorted(p.name for p in (numbers / "landscape").iterdir()) == ["a-b.csv", "a-b.png"]          # the page and its matrices
    assert 'src="landscape/a-b.png"' in (numbers / "summary.html").read_text(encoding="utf-8")
    plain = run / "statistics" / "plain"
    statstable.write_set(pages, plain, ["png"], ranking={"metrics": ["chi2_ndf"]})
    assert not (plain / "landscape").exists() and "landscape/" not in (plain / "summary.html").read_text(encoding="utf-8")

    on = statstable.stamp_of(pages, stamp_errand(), "mine", ["png"], landscape=True)
    assert statstable.stamp_of(pages, stamp_errand(), "mine", ["png"], landscape=False) != on
    assert statstable.landscape_wanted(SimpleNamespace(stats={})) is True
    assert statstable.landscape_wanted(SimpleNamespace(stats={"landscape": False})) is False
    assert statstable.landscape_wanted(SimpleNamespace(stats={"bars": False})) is False
    with statstable.bars_off():
        assert statstable.landscape_wanted(SimpleNamespace(stats={})) is False
