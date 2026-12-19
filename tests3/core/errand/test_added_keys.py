"""The copy's run.toml is today's but for the keys the overhaul adds, each listed once in added_keys.toml (round 62
P0c), and its run.schema.json is the one run.toml makes."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from conftest import REPO
from core.errand import schema

ADDED = Path(__file__).with_name("added_keys.toml")
OLD = REPO / "framework" / "schema" / "run.toml"


def _added() -> list[str]:
    return [entry["path"] for entry in tomllib.loads(ADDED.read_text(encoding="utf-8"))["added"]]


def _without(spec: dict, dotted: str) -> None:
    *tables, key = dotted.split(".")
    table = spec
    for part in tables:
        table = table[part]
    del table[key]
    if not table and len(tables) == 1:                 # a schema table of added keys alone: gone with them
        del spec[tables[0]]


def test_each_added_key_is_listed_once():
    added = _added()
    assert len(added) == len(set(added)), added


def test_the_copys_run_toml_is_todays_but_the_added_keys():
    new = tomllib.loads(schema.path().read_text(encoding="utf-8"))
    for dotted in _added():
        _without(new, dotted)
    assert new == tomllib.loads(OLD.read_text(encoding="utf-8"))


def test_run_schema_json_is_run_tomls():
    written = json.loads(schema.path().with_name("run.schema.json").read_text(encoding="utf-8"))
    assert written == schema.json_schema()
