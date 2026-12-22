"""Names drawn as a tree (round 68), as the prototype drew its errands and Runs."""

from core.ui.tree import rows


def drawn(names):
    return [branch + leaf for branch, leaf, _ in rows(names)]


def test_two_levels():
    assert drawn(["lab/jets", "lab/shapes", "Demo/mini"]) == ["lab  ─┬─ jets", "      └─ shapes", "Demo ─── mini"]


def test_three_levels_and_their_names():
    names = ["lab/jets/04_pdf", "lab/jets/03_pdf", "lab/shapes/01_lo", "Demo/jets/00_single"]
    assert drawn(names) == ["lab  ─┬─ jets   ─┬─ 04_pdf", "      │          └─ 03_pdf", "      └─ shapes ─── 01_lo",
                            "Demo ─── jets ─── 00_single"]
    assert [name for _, _, name in rows(names)] == names


def test_a_name_with_others_under_it_is_a_leaf_too():
    assert rows(["A/E", "A/E/R1"]) == [("A ─── E ─┬─ ", "all", "A/E"), ("         └─ ", "R1", "A/E/R1")]
