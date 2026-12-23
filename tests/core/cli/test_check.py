"""`heimdall check` (round 67.1 P3): an events list planned once, two of a split's shards, and in processes the same words."""

from __future__ import annotations

import shutil

import pytest

from core.cli import check
from core.cli import parse as cli_parse
from core.errand import config as configmod
from core.tools import planning
from core.tools.request import RunRequest
from helpers import file_text, raw
from support import REPO

FIXTURES = REPO / "tests" / "fixtures"


@pytest.fixture
def written(scratch):
    shutil.copy(FIXTURES / "work" / "configs" / "Demo" / "ep.cmnd", scratch / "ep.cmnd")

    def write(name: str, **changes) -> str:
        path = scratch / f"{name}.toml"
        path.write_text(file_text(raw(**changes)), encoding="utf-8")
        return str(path)
    return write


@pytest.fixture
def planned(monkeypatch):
    """The (configuration, split) of each configuration planned whole."""
    seen, build = [], planning.build_plans

    def noted(request, key, **given):
        seen.append((key, given.get("split")))
        return build(request, key, **given)
    monkeypatch.setattr(planning, "build_plans", noted)
    return seen


def check_of(*names) -> int:
    return check.cmd_check(cli_parse.parse(["check", *names]))


def test_an_events_list_is_planned_at_its_smallest_count_and_each_counted(written, planned, capsys):
    path = written("counts", errand__configuration="one_10", errand__cfgs__one__events=[1000, 10, 100])
    assert check_of(path) == 0
    assert [key for key, _ in planned if key.startswith("one")] == ["one_10"]
    keys = configmod.load(path).configurations
    points = sum(len(planning.build_plans(RunRequest(config=path), key).every) for key in keys)
    assert capsys.readouterr().out.startswith(f"ok    {path}: {len(keys)} configuration(s), {points} point(s)")


def test_two_of_a_splits_shards_are_planned_and_every_one_by_a_run(written):
    path = written("split", errand__cfgs__one__shards=5)
    whole = planning.build_plans(RunRequest(config=path), "one").every
    short = planning.build_plans(RunRequest(config=path), "one", split=check.SPLIT).every
    assert [len(p.shards) for p in whole] == [5] * len(whole) and [len(p.shards) for p in short] == [2] * len(whole)
    for a, b in zip(whole, short):                                     # the two are the run's own first two
        assert [s.identity for s in a.shards[:2]] == [s.identity for s in b.shards]


def test_processes_say_what_one_does(written, monkeypatch, capsys):
    good = written("good", errand__configuration="one_10", errand__cfgs__one__events=[10, 20])
    bad = written("bad", errand__cfgs__one__sweeps=["pfd"])
    monkeypatch.setattr(check, "_cores", lambda: 1)
    alone = check_of(good, bad, good), capsys.readouterr().out
    monkeypatch.setattr(check, "_cores", lambda: 3)
    monkeypatch.setattr(check, "POOLED", 0)
    assert (check_of(good, bad, good), capsys.readouterr().out) == alone
    assert alone[0] == 2 and "FAIL  " in alone[1] and "pfd" in alone[1]
