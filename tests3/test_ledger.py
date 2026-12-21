"""The old tests' ledger (round 65 P10d5, Q1 a): every test file of today's tests/, read at the commit LEDGER.toml
names, is copied (COPIED.toml), ported, carried or retired; what an entry names is there; each old case is held by
name in its copies or carriers, or said in `cases`; each reason cites the decision behind it. Paths are written
`tests3/…` and read against this folder, so the ledger reads the same after the switch moves tests3/ to tests/."""

from __future__ import annotations

import re
import subprocess
import tomllib
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
LEDGER = tomllib.loads((HERE / "LEDGER.toml").read_text(encoding="utf-8"))
SOURCE = LEDGER.pop("ledger")["tests"]
COPIED = tomllib.loads(next(p for p in (REPO / "framework3" / "COPIED.toml", REPO / "framework" / "COPIED.toml")
                            if p.is_file()).read_text(encoding="utf-8"))["copy"]
CASE = re.compile(r"^\s*(?:async )?def (test_\w+)\(", re.M)
#: A decision a reason may cite: a V or A note, a gate (G, Q, F, R, D, L), an issue, a design section, a round.
CITED = re.compile(r"\b(?:[VAGQFRDL]\d+|I-\d+|design \d+|round \d+)\b")
KINDS = ("ported", "carried", "retired")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, encoding="utf-8", check=True).stdout


OLD = sorted(p for p in git("ls-tree", "-r", "--name-only", SOURCE, "tests").split()
             if re.fullmatch(r"tests/.*/test_\w+\.py|tests/test_\w+\.py", p))


def ours(path: str) -> Path:
    """A ledger path (`tests3/…`) in this tree, before the switch or after it."""
    assert path.startswith("tests3/"), path
    return HERE / path.removeprefix("tests3/")


def cases_in(path: Path) -> set[str]:
    return set(CASE.findall(path.read_text(encoding="utf-8"))) if path.is_file() else set()


def node_exists(node: str) -> bool:
    file, _, case = node.partition("::")
    return ours(file).is_file() and (not case or case.split("[")[0] in cases_in(ours(file)))


COPIES: dict[str, list[str]] = {}
for entry in COPIED:
    if entry["from"] in OLD:
        COPIES.setdefault(entry["from"], []).append(entry["to"])


def test_the_source_commit_holds_todays_tests():
    assert len(OLD) > 200 and "tests/runner/test_show.py" in OLD


@pytest.mark.parametrize("old", OLD)
def test_every_old_file_is_copied_or_in_the_ledger(old):
    assert old in COPIES or old in LEDGER, f"{old}: neither copied (COPIED.toml) nor in tests3/LEDGER.toml"


@pytest.mark.parametrize("old", sorted(LEDGER))
def test_an_entry_is_one_kind_says_what_it_held_and_names_what_is_there(old):
    entry = LEDGER[old]
    assert old in OLD, f"{old} is no test file of {SOURCE[:12]}'s tests/"
    assert entry.get("held"), f"{old}: say what it held"
    kinds = [k for k in KINDS if k in entry]
    if old in COPIES:                                  # copied: its copies hold it, and it may say only its `cases`
        assert len(kinds) <= 1, f"{old}: at most one of {KINDS}, not {kinds}"
    else:
        assert len(kinds) == 1, f"{old}: one of {KINDS}, not {kinds}"
    if "ported" in entry:
        assert ours(entry["ported"]).is_file(), entry["ported"]
    if "carried" in entry:
        missing = [n for n in entry["carried"] if not node_exists(n)]
        assert not missing, f"{old}: {missing}"
    if "retired" in entry:
        assert CITED.search(entry["retired"]), f"{old}: a retirement cites its decision"


@pytest.mark.parametrize("old", sorted(set(COPIES) | set(LEDGER)))
def test_each_old_case_is_held_or_said(old):
    entry = LEDGER.get(old, {})
    said = entry.get("cases", {})
    for case, why in said.items():
        kind, _, rest = why.partition(": ")
        assert kind in ("carried", "retired"), f"{old}::{case}: 'carried: <node>' or 'retired: <decision>'"
        if kind == "carried":
            assert node_exists(rest), f"{old}::{case}: {rest} is not there"
        else:
            assert CITED.search(rest), f"{old}::{case}: a retirement cites its decision"
    if "retired" in entry or "carried" in entry:
        return                                         # the whole file: its reason or its carriers
    held = set().union(*(cases_in(ours(t)) for t in COPIES.get(old, []) if t.startswith("tests3/")),
                       cases_in(ours(entry["ported"])) if "ported" in entry else set())
    old_cases = set(CASE.findall(git("show", f"{SOURCE}:{old}")))
    missing = sorted(old_cases - held - set(said))
    assert not missing, f"{old}: held by no copy and said nowhere: {missing}"
    assert not set(said) - old_cases, f"{old}: `cases` names what it never held: {sorted(set(said) - old_cases)}"
