"""The files plot reads, by their ending (round 51, runner/formats.py, doc:live-formats)."""

from __future__ import annotations

import pytest

from runner import formats


@pytest.mark.parametrize("name,kind", [
    ("a.yoda", "yoda"), ("dir/a.yoda.gz", "yoda"), ("a.root", "foreign"),
    ("a.txt", None), (".yoda", None), ("a.yoda.bak", None),
])
def test_a_file_has_the_kind_its_ending_gives(name, kind):
    assert formats.kind(name) == kind
    assert formats.readable(name) is (kind is not None)
    assert formats.is_yoda(name) is (kind == "yoda")


def test_the_table_says_its_endings():
    assert formats.YODA_ENDINGS == tuple(e for e, k in formats.ENDINGS.items() if k == "yoda")
    assert formats.said().endswith(f" or {list(formats.ENDINGS)[-1]}")
    assert formats.glob() == "@(" + "|".join(f"*{e}" for e in formats.ENDINGS) + ")"
