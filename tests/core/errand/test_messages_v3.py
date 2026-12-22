"""An error of the loader and the planner names a key as the errand file writes it: a table and a key the schema
has, and no name the file no longer has."""

from __future__ import annotations

import re

import pytest

from core.errand import config
from core.errand import schema
from core.primitives.errors import HeimdallError
from test_errand_file import V3, written

#: The file's table words → the schema's table.
TABLE = {"errand": "errand", "cfgs": "cfg", "tools": "tool", "quantities": "quantity", "file": "file"}
#: Names the file does not have.
GONE = re.compile(r"errand\.cfgs|event_count|\bsweeps\b|\bstatic\b|\[prelim\]|seed_type|manual_seed|baseconfig|output_file|\[config\]")


@pytest.mark.parametrize("old, new", [
    ("threads = 1", 'threads = "one"'),                                                # [errand]
    ('points = "pdf"', 'points = "pdff"'),                                             # [cfgs.pdf]
    ('description = "One run at the fixed point"', 'fixed = { pdf = "CT18" }'),        # [cfgs.single]
    ('output   = "jets.yoda"', 'output   = "jets.yoda"\ncopies = 0'),                  # [tools.rivet]
    ('fixed  = "MSTW08lo"', 'fixed  = "MSTW08lo"\nbundles = { all = ["#1"] }'),        # [quantities.pdf]
    ("[errand]", "[file]\npresets = 3\n\n[errand]"),                                   # [file]
])
def test_an_error_names_the_files_key(scratch, old, new):
    from core.errand import quantities
    from core.errand import sweep
    from core.tools import tools
    assert V3.count(old) == 1
    with pytest.raises(HeimdallError) as caught:
        errand = config.load(written(scratch, V3.replace(old, new)))
        master = quantities.load_master(errand.assignment, errand.master_toml)
        for key in errand.configurations:                                   # the planner's errors too
            conf = errand.pick(key)
            for point in sweep.points(errand, conf):
                tools.plan_point(errand, conf, point, master)
    error = caught.value
    found = re.findall(r"\[(\w+)(?:\.[\w-]+)?\]\.(\w+)", error.where or "")
    assert found, (error.where, str(error))
    table, key = found[-1]
    assert key in schema.keys(TABLE[table]), (table, key, error.where)
    for text in (str(error), error.where or "", error.hint or ""):
        assert not GONE.search(text), text


def test_a_table_no_errand_file_has_is_refused_where_it_is_written(scratch):
    """An imported file's [prelim] is refused in that file (V402: as any unknown table), not in the one importing it."""
    (scratch / "common.toml").write_text('[prelim]\nfifo = ["events.hepmc"]\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match=r"unknown table \[prelim\]") as caught:
        config.load(written(scratch, '[file]\nimport = ["common"]\n\n' + V3))
    assert caught.value.where.endswith("common.toml") and "is now" not in caught.value.hint
