"""The log catalogue (round 61 P4a; design 31 03 § Criticality, § The catalogue): every code the designs name is in it
at the criticality design 03's table gives; every code the new tree emits is in it, with each arg its sentence names;
every sentence renders."""

from __future__ import annotations

import re

import pytest

from conftest import REPO
from support import LEGACY_REPO
from core.logging import catalogue

DESIGN = LEGACY_REPO / ".plans" / "design_plans" / "31_overhaul"
#: A writer's call: `<stream>.log(<crit>, "<code>"`, its args as keywords.
CALL = re.compile(r"\.log\(\s*(?P<crit>\w+)\s*,\s*\"(?P<code>[a-z_]+(?:\.[a-z_]+)?)\"(?P<rest>[^)]*)\)", re.S)


def _design_table() -> dict[str, int]:
    """03's criticality table: each code in a row's last column, at the row's n."""
    out = {}
    for line in (DESIGN / "03_Logstreams.md").read_text(encoding="utf-8").splitlines():
        if m := re.match(r"\| (\d) \| [A-Z][a-z]+ \|", line):
            for code in re.findall(r"`([a-z_]+\.[a-z_]+|beat)`", line.rsplit("|", 2)[-2]):
                out[code] = int(m.group(1))
    return out


def test_every_code_of_the_designs_table_is_in_the_catalogue_at_its_criticality():
    if not DESIGN.is_dir():
        pytest.skip("design 31 has closed")
    table = _design_table()
    assert len(table) > 30
    for code, crit in table.items():
        assert catalogue.entry(code) is not None, code
        assert catalogue.entry(code)["crit"] == crit, code


#: Names in the designs shaped like a code that are not one: a file, a column.
NOT_CODES = {"overseer.state", "staff.job", "launch.sh", "workdb.transition"}
#: … and a file's name: what ends in a file's suffix.
FILE = re.compile(r"\.(json|db|py|toml|md|sh|avro|parquet|log|zst|jsonl|state|lock|out)$")


def test_every_code_the_designs_name_is_in_the_catalogue():
    if not DESIGN.is_dir():
        pytest.skip("design 31 has closed")
    prefixes = {c.split(".")[0] for c in [*catalogue.codes(), *catalogue.aliases()]}
    named = {c for page in DESIGN.glob("0*.md")
             for c in re.findall(r"`([a-z_]+\.[a-z_]+)`", page.read_text(encoding="utf-8"))
             if c.split(".")[0] in prefixes and not FILE.search(c)} - NOT_CODES
    assert len(named) > 30
    assert not {c for c in named if catalogue.entry(c) is None}


@pytest.mark.parametrize("code", sorted(catalogue.codes()))
def test_each_sentence_names_only_its_fields_args_and_helpers(code):
    known = catalogue.codes()[code]
    assert known["crit"] in range(6)
    unknown = catalogue.names(known["text"]) - set(known["args"]) - catalogue.FIELDS - set(catalogue.HELPERS)
    assert not unknown, unknown
    record = {"code": code, "staff": "w_03_017", "task": "p1", "fence": 2, "observed_by": "f03",
              "args": {a: "x" for a in known["args"]}}
    assert "?}" not in catalogue.render(record)


def test_every_code_the_new_tree_emits_is_in_the_catalogue_with_its_args():
    calls = []
    for path in (REPO / "framework").rglob("*.py"):
        for m in CALL.finditer(path.read_text(encoding="utf-8")):
            calls.append((path.name, m.group("code"), set(re.findall(r"(\w+)\s*=", m.group("rest")))))
    for where, code, given in calls:
        known = catalogue.entry(code)
        assert known is not None, (where, code)
        missing = set(known["args"]) - given - {"exc", "task", "fence", "observed_by"}
        assert not missing or "**" in where, (where, code, missing)


def test_an_unknown_code_renders_as_itself():
    assert catalogue.render({"code": "task.teleported", "args": {"to": "mars"}}) == "task.teleported {'to': 'mars'}"


def test_the_exit_helper():
    record = {"code": "task.failed", "task": "p1", "args": {"tool": "pythia", "cause": "failed", "exit": 2}}
    assert catalogue.render(record) == "p1 failed: pythia failed (exit 2)"
    record["args"]["exit"] = None
    assert catalogue.render(record) == "p1 failed: pythia failed"


def test_an_alias_is_its_code():
    assert catalogue.entry("workdb.corrupt") is catalogue.entry("overseer.workdb_corrupt")


def test_intensity_and_kept():
    assert catalogue.intensity("standard") == catalogue.intensity(2) == catalogue.intensity("2") == 2
    assert [catalogue.kept(c, 2) for c in range(6)] == [False, False, False, True, True, True]
    assert [catalogue.kept(c, 0) for c in range(6)] == [False] * 5 + [True]
    assert all(catalogue.kept(c, 5) for c in range(6))
    with pytest.raises(Exception, match="intensity"):
        catalogue.intensity("loud")
