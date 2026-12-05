"""Two stamps (round 41 P5, V545): a set's numbers' stamp holds no look, so a look, a format or a drawing choice
measures nothing again; a drawing's stamp is its own."""

from __future__ import annotations

import glob
import shutil

import pytest

from runner import look, measure, progress, statstable
from runner.paths import heimdall_root

from test_statstable import NUMBERS, page_with_numbers, stamp_errand
from test_stats_graph import SETS, three_sets


@pytest.fixture
def pages(tmp_path):
    return [page_with_numbers(tmp_path / "pages", name, NUMBERS) for name in ("d01-x01-y01", "d02-x01-y01")]


def with_stats(**over) -> dict:
    return {**stamp_errand().stats, **over}


DRAWING_CHOICES = {"summary.density": {"summary": {"density": "compact"}}, "landscape_map": {"landscape_map": "magma"},
                   "formats": {"formats": ["svg"]}, "bars": {"bars": False}, "landscape": {"landscape": False}}


@pytest.mark.parametrize("key", DRAWING_CHOICES)
def test_numbers_stamp_keeps_through_a_drawing_choice(pages, key):
    """P5.1: [stats]'s drawing keys (DRAWING_KEYS) are in no numbers' stamp."""
    base = statstable.stamp_of(pages, stamp_errand(), "mine")
    assert statstable.stamp_of(pages, stamp_errand(stats=with_stats(**DRAWING_CHOICES[key])), "mine") == base


def test_numbers_stamp_keeps_through_a_style_value(pages, monkeypatch):
    """P5.1: stats' look (stats/style.toml, a house style.toml's [stats]) is read by no numbers' stamp."""
    base = statstable.stamp_of(pages, stamp_errand(), "mine")
    real = look.resolve
    monkeypatch.setattr(look, "resolve", lambda kind, *a, **k: {**real(kind, *a, **k), "colours": {"ink": "#ff0000"}})
    assert statstable.stamp_of(pages, stamp_errand(), "mine") == base


def test_numbers_stamp_moves_with_what_the_tables_are_made_from(pages):
    """P5.1: [stats] metrics, [ranking], best_n (W6: best_by_value.csv) and a page's stats.json each move it."""
    base = statstable.stamp_of(pages, stamp_errand(), "mine")
    changed = {
        "metrics": statstable.stamp_of(pages, stamp_errand(stats=with_stats(metrics=["chi2_ndf"])), "mine"),
        "[ranking]": statstable.stamp_of(pages, stamp_errand(ranking={"over_pages": "mean"}), "mine"),
        "best_n": statstable.stamp_of(pages, stamp_errand(stats=with_stats(best_n=3)), "mine"),
    }
    assert statstable.stamp_of(pages, stamp_errand(stats=with_stats(best_n=5)), "mine") == base     # its default
    stats = pages[0].config.with_name(pages[0].config.name + ".stats.json")
    stats.write_text('{"reference": "curves", "curves": []}', encoding="utf-8")
    changed["stats.json"] = statstable.stamp_of(pages, stamp_errand(), "mine")
    assert all(stamp != base for stamp in changed.values()), [k for k, v in changed.items() if v == base]


def test_numbers_code_and_drawing_code_split_every_file_once():
    """P5.1's rule: a file that computes what goes into a table under statistics/<set>/ is numbers code, one that only
    draws is drawing code; every file of CODE_FILES is in exactly one, and each pattern names a file."""
    root = heimdall_root()
    numbers = set(statstable.code_files(statstable.NUMBERS_CODE))
    drawing = set(statstable.code_files(statstable.DRAWING_CODE))
    assert all(glob.glob(str(root / pattern)) for pattern in statstable.CODE_FILES)
    assert not numbers & drawing and numbers | drawing == set(statstable.code_files(statstable.CODE_FILES))
    assert root / "framework" / "plot" / "figures" / "bars_page.py" in drawing
    assert root / "framework" / "stats" / "table.py" in numbers


def test_numbers_stamp_of_round_40s_form_is_measured_again_and_said(tmp_path, monkeypatch):
    """W6: a stored stamp without the form (a bare sha256) is measured again once, saying so."""
    bars = statstable.bars()
    real = shutil.which
    monkeypatch.setattr(bars.summary.shutil, "which", lambda tool: None if tool == "pdflatex" else real(tool))
    errand, groups, outcomes = three_sets(tmp_path, ["png"])
    for set_ in SETS:
        (tmp_path / "run" / "statistics" / set_ / statstable.STAMP).write_text("ab" * 32 + "\n", encoding="utf-8")
    said = []
    drawn, _ = measure._tables(errand, groups, outcomes, said.append)
    assert [line for line in said if "form" in line] == [
        f"stats: {set_}: numbers' stamp changed form (round 41): measured again" for set_ in SETS]
    from runner import plot
    plot.run_passes([drawn], errand, progress.of(said.append))
    said.clear()
    measure._tables(errand, groups, outcomes, said.append)
    assert not [line for line in said if "form" in line] and all(line.endswith(": kept") for line in said)
