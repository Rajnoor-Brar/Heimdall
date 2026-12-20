"""Plot reads its numbers from a stat set (round 50 P1, R42 F1–F4, V592): which set a plot set reads, the legend's
numbers from that set's tables by (point, observable), "–" and one line for a point it lacks, the lens named."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest
import tomllib

from plots import plot
from plots import statstable
from core.primitives.errors import HeimdallError
from plots.plot_figures import Page

from test_stat_sets import errand_of

OBSERVABLE = "ana/d01-x01-y01"


def table(path: Path, columns: list, rows: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, columns)
        writer.writeheader()
        writer.writerows(rows)


def measured(statistics: Path, name: str = "all", points=("p1", "p2"), lens=None, sets=("all",)) -> Path:
    """A stat set's tables as the stats stage writes them, in its numbers/ (`sets` declared): statistics.csv,
    observables.csv, each observable's board, ensemble.csv, set.json."""
    import json

    from stats import folders
    folder = folders.numbers_of(statistics, name, sets)
    table(folder / "statistics.csv", ["page", "stratum", "object", "curve", "point", "reference", "is_reference", "chi2_ndf"],
          [{"page": OBSERVABLE, "stratum": "", "object": "/" + OBSERVABLE, "curve": p, "point": p, "reference": "data:x",
            "is_reference": "False", "chi2_ndf": 1.23456 * (i + 1)} for i, p in enumerate(points)])
    table(folder / "observables.csv", ["point", "stratum", "observable", "loss"],
          [{"point": p, "stratum": "", "observable": OBSERVABLE, "loss": 0.5 * (i + 1)} for i, p in enumerate(points)])
    table(folder / "observables" / f"{OBSERVABLE}.csv", ["place", "point", "stratum", "loss", "rank"],
          [{"place": i + 1, "point": p, "stratum": "", "loss": 0.5 * (i + 1), "rank": i + 1} for i, p in enumerate(points)])
    table(folder / "ensemble.csv", ["point", "stratum", "depth", "flagged", "observables"],
          [{"point": p, "stratum": "", "depth": 0.4, "flagged": str(i == len(points) - 1), "observables": 1}
           for i, p in enumerate(points)])
    (folder / "set.json").write_text(json.dumps({"lens": lens or {"name": "drawn", "normalise": False,
                                                                   "window": "reference"}}), encoding="utf-8")
    return folder


def page_of(tmp: Path, points, metric: str, set_: str = "totality", data: bool = True, normalise=False, style=None) -> Page:
    document = {"page": {"normalise": normalise, "auto_range": True},
                "curve": [{"label": f"curve {p}", "point": p} for p in points]}
    if data:
        document["data"] = {"label": "Data"}
    config = tmp / "pages" / set_ / "d01-x01-y01.toml"
    config.parent.mkdir(parents=True, exist_ok=True)
    return Page(f"{set_}/d01-x01-y01", config, tmp / "plots" / set_ / "d01-x01-y01", object="/" + OBSERVABLE,
                document=document, metric=metric, set=set_, rel="d01-x01-y01", numbers=tmp / "statistics" / set_,
                style=style or {})


# ── P1.1 which set a plot set reads ──────────────────────────────────────────────────────────────────

def test_a_plot_set_reads_its_namesake_else_all(scratch):
    errand, _ = errand_of(scratch, {"sets": {"beams": {"where": {"generator": "py8"}}}})
    assert statstable.stat_set_of(errand, "beams") == "beams"
    assert statstable.stat_set_of(errand, "totality") == "all"
    assert statstable.declared(errand) == ["all", "beams"]


def test_stats_names_the_set_read_and_an_unknown_one_is_refused(scratch):
    errand, _ = errand_of(scratch, {"sets": {"beams": {"where": {"generator": "py8"}}}})
    assert statstable.stat_set_of(errand, "totality", "beams") == "beams"
    with pytest.raises(HeimdallError, match="names the stat set 'beam', which is not declared") as raised:
        statstable.stat_set_of(errand, "totality", "beam")
    assert "beams" in raised.value.hint


def test_a_set_tables_stats_key_is_checked_at_plan_time(scratch):
    from plots import plot_checks
    plot = {"sets": {"py8": {"where": {"generator": "py8"}, "curves": {"pdf": "all"}, "stats": "nope"}}, "draw": ["py8"]}
    errand, points = errand_of(scratch, {}, plot)
    with pytest.raises(HeimdallError, match="'nope', which is not declared"):
        plot_checks.check_figures(errand, errand.pick(None))


def test_numbers_for_reads_the_sets_tables(scratch):
    errand, _ = errand_of(scratch)
    measured(scratch / "statistics")
    read = statstable.numbers_for(errand, "totality", scratch / "statistics")
    assert read and read.name == "all"
    assert read.number("p1", OBSERVABLE, "chi2_ndf") == pytest.approx(1.23456)
    assert read.number("p2", OBSERVABLE, "loss") == 1.0 and read.number("p2", OBSERVABLE, "rank") == 2
    assert read.order[OBSERVABLE] == ["p1", "p2"] and read.flagged == {"p2"}
    assert read.number("p9", OBSERVABLE, "loss") is None
    none = statstable.numbers_for(errand, "totality", scratch / "elsewhere")
    assert not none and "is not measured" in none.why


# ── P1.2 the legend's numbers from the set ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("metric,shown", [("chi2_ndf", ["1.23", "2.47"]), ("loss", ["0.5", "1"]), ("rank", ["1", "2"])])
def test_a_legend_number_is_its_sets_row(scratch, metric, shown):
    errand, _ = errand_of(scratch)
    measured(scratch / "statistics")
    page = page_of(scratch, ["p1", "p2"], metric)
    said = []
    plot._with_statistics([page], errand, said.append)
    label = plot.metric_label(metric)
    assert [c["label"] for c in page.document["curve"]] == [f"curve {p} ({label} {n})" for p, n in zip(("p1", "p2"), shown)]
    assert tomllib.loads(page.config.read_text(encoding="utf-8"))["curve"] == page.document["curve"]
    assert page.plain == ["curve p1", "curve p2"] and not said


def test_a_point_the_set_lacks_shows_a_dash_and_one_line(scratch):
    errand, _ = errand_of(scratch)
    measured(scratch / "statistics")
    page = page_of(scratch, ["p1", "p3", "p4"], "chi2_ndf")
    said = []
    plot._with_statistics([page], errand, said.append)
    assert [c["label"] for c in page.document["curve"]][1:] == ["curve p3 ($\\chi^{2}$/ndf –)", "curve p4 ($\\chi^{2}$/ndf –)"]
    assert len(said) == 1 and said[0].startswith("plot: totality: 2 point(s) not in stat set all (measured ")
    assert said[0].endswith("): shown –")


def test_with_no_data_the_first_curve_is_the_reference_and_gets_no_number(scratch):
    errand, _ = errand_of(scratch)
    measured(scratch / "statistics")
    page = page_of(scratch, ["p1", "p2"], "rank", data=False)
    plot._with_statistics([page], errand, print)
    assert [c["label"] for c in page.document["curve"]] == ["curve p1", "curve p2 (rank 2)"]


def test_a_page_in_another_lens_names_the_sets(scratch):
    errand, _ = errand_of(scratch)
    measured(scratch / "statistics")
    page = page_of(scratch, ["p1"], "loss", normalise="area")
    plot._with_statistics([page], errand, print)
    assert page.document["curve"][0]["label"] == "curve p1 (loss 0.5 · drawn lens)"


def test_a_plot_set_naming_its_stat_set_reads_it(scratch):
    plot_ = {"sets": {"py8": {"where": {"generator": "py8"}, "curves": {"pdf": "all"}, "stats": "beams"}}}
    errand, _ = errand_of(scratch, {"sets": {"beams": {"where": {"generator": "py8"}}}}, plot_)
    measured(scratch / "statistics", "all", points=("p1",), sets=("all", "beams"))
    measured(scratch / "statistics", "beams", points=("p2", "p1"), sets=("all", "beams"))
    page = page_of(scratch, ["p1"], "rank", set_="py8")
    plot._with_statistics([page], errand, print)
    assert page.document["curve"][0]["label"] == "curve p1 (rank 2)"                # beams' board, not all's


# ── P1.3 the outlier mark, rank order, highlight ─────────────────────────────────────────────────────

def test_flag_marks_the_points_the_sets_ensemble_flags(scratch):
    errand, _ = errand_of(scratch)
    measured(scratch / "statistics")                                  # p2 flagged
    page = page_of(scratch, ["p1", "p2"], "", style={"legend": {"flag": True}})
    plot._with_statistics([page], errand, print)
    assert [c["label"] for c in page.document["curve"]] == ["curve p1", "curve p2 ♦"]


def test_order_by_rank_and_highlight_write_the_boards_order_into_the_page(scratch):
    errand, _ = errand_of(scratch)
    measured(scratch / "statistics", points=("p2", "p1"))             # p2 first on the board
    page = page_of(scratch, ["p1", "p3", "p2"], "", style={"curves": {"order": "rank", "highlight": 1}})
    plot._with_statistics([page], errand, print)
    assert page.document["page"]["order"] == [2, 0, 1] and page.document["page"]["highlight"] == [2]   # p3 off the board, last
    written = tomllib.loads(page.config.read_text(encoding="utf-8"))
    assert written["page"]["order"] == [2, 0, 1]
    bare = page_of(scratch, ["p1", "p2"], "rank", data=False, style={"curves": {"order": "rank"}})
    plot._with_statistics([bare], errand, print)
    assert bare.document["page"]["order"] == [0, 1]                   # the reference first


def test_a_page_asking_nothing_of_its_set_is_not_written(scratch):
    errand, _ = errand_of(scratch)
    measured(scratch / "statistics")
    page = page_of(scratch, ["p1", "p2"], "", style={"legend": {"flag": False}, "curves": {"order": "document", "highlight": 0}})
    plot._with_statistics([page], errand, print)
    assert not page.config.exists() and "order" not in page.document["page"]
