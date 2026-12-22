"""A Run's statistics/ laid out (round 53, stats.folders): numbers/ and views/, flat until a set of its own; a
folder of the layout before, and a flat one that gains sets, moved by `arrange`."""

from __future__ import annotations

import pytest

from stats import folders


def made(root, files):
    for name in files:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name, encoding="utf-8")


def test_flat_until_a_set_of_its_own_then_each_set_in_its_folder(scratch):
    statistics = scratch / "run" / "statistics"
    assert folders.numbers_of(statistics, "all", ["all"]) == statistics / "numbers"
    assert folders.numbers_of(statistics, "all", ["all", "lo"]) == statistics / "all" / "numbers"
    numbers = statistics / "lo" / "numbers"
    assert folders.views_of(numbers) == statistics / "lo" / "views" and folders.summary_of(numbers) == statistics / "lo"
    assert folders.run_of(numbers) == folders.run_of(statistics / "numbers") == scratch / "run"
    assert folders.set_name(numbers) == "lo" and folders.set_name(statistics / "numbers") == "all"


def test_the_layout_before_is_moved_its_tables_into_numbers_its_views_and_summary_beside(scratch):
    statistics = scratch / "statistics"
    made(statistics, ["all/statistics.csv", "all/set.json", "all/slices/d01.csv", "all/views/strata/a.png",
                      "all/summary.html", "all/summary/p.png", "table/lens.csv", "gone/statistics.csv"])
    folders.arrange(statistics, ["all"])
    assert (statistics / "numbers" / "statistics.csv").is_file() and (statistics / "numbers" / "slices" / "d01.csv").is_file()
    assert (statistics / "views" / "strata" / "a.png").is_file() and (statistics / "summary.html").is_file()
    assert (statistics / "summary" / "p.png").is_file() and not (statistics / "all").exists()
    assert (statistics / "table" / "lens.csv").is_file() and (statistics / "gone" / "statistics.csv").is_file()
    assert folders.found(statistics) == {"all": statistics / "numbers"}
    assert [n for n, _ in folders.tables(statistics)] == ["all", "gone"] and folders.before(statistics / "gone" / "statistics.csv")


def test_a_first_set_moves_alls_into_its_folder_and_its_going_moves_it_back(scratch):
    statistics = scratch / "statistics"
    made(statistics, ["numbers/statistics.csv", "views/strata/a.png", "summary.html", "lo/statistics.csv"])
    folders.arrange(statistics, ["all", "lo"])
    assert (statistics / "all" / "numbers" / "statistics.csv").is_file() and (statistics / "all" / "views").is_dir()
    assert (statistics / "all" / "summary.html").is_file() and (statistics / "lo" / "numbers" / "statistics.csv").is_file()
    assert not (statistics / "numbers").exists() and set(folders.found(statistics)) == {"all", "lo"}
    folders.arrange(statistics, ["all"])
    assert (statistics / "numbers" / "statistics.csv").is_file() and (statistics / "summary.html").is_file()
    assert not (statistics / "all").exists()
    assert folders.arrange(statistics, ["all"]) == []                     # arranged: nothing moves


@pytest.mark.parametrize("name", folders.RESERVED)
def test_a_stat_set_may_not_take_a_folders_name(name):
    from core.primitives.errors import HeimdallError
    from stats import spec
    with pytest.raises(HeimdallError, match="is a folder of statistics/"):
        spec.parse(name, {}, f"[stats.sets.{name}]")
