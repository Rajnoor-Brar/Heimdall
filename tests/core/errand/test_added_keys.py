"""The copy's run.toml is today's but for the keys the overhaul adds, each listed once in added_keys.toml (round 62
P0c), and its run.schema.json is the one run.toml makes."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

from support import LEGACY_REPO
from core.errand import schema

ADDED = Path(__file__).with_name("added_keys.toml")
OLD = LEGACY_REPO / "framework" / "schema" / "run.toml"


def _added() -> list:
    """Each added key's path: dotted, or a list of parts when a part holds a dot (a tree's `"cfgs.*.local"`)."""
    return [entry["path"] for entry in tomllib.loads(ADDED.read_text(encoding="utf-8"))["added"]]


def _changed() -> list[dict]:
    return tomllib.loads(ADDED.read_text(encoding="utf-8")).get("changed", [])


def _parts(path) -> list[str]:
    return list(path) if isinstance(path, list) else path.split(".")


#: The commands' names of round 67.1, in every text: the old one, and what it is written as now.
RENAMED = ((r"heimdall u-lib (adopt|archive|list|prune|reinstate|verify)", r"heimdall library \1"),
           (r"heimdall (?:utils|u-\w+) ", "heimdall "), (r"heimdall plot\b", "heimdall draw"), (r"heimdall status\b", "heimdall show"))


def _renamed(value):
    """`value` with each text in it naming the commands as they are now."""
    if isinstance(value, dict):
        return {k: _renamed(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_renamed(v) for v in value]
    if isinstance(value, str):
        for old, new in RENAMED:
            value = re.sub(old, new, value)
    return value


def _without(spec: dict, dotted) -> None:
    *tables, key = _parts(dotted)
    table = spec
    for part in tables:
        table = table[part]
    del table[key]
    if not table and len(tables) == 1:                 # a schema table of added keys alone: gone with them
        del spec[tables[0]]


def test_each_added_key_is_listed_once():
    added = [tuple(_parts(p)) for p in _added()]
    assert len(added) == len(set(added)), added


def test_the_copys_run_toml_is_todays_but_the_added_keys():
    new = tomllib.loads(schema.path().read_text(encoding="utf-8"))
    for dotted in _added():
        _without(new, dotted)
    for entry in _changed():
        *tables, key = _parts(entry["path"])
        table = new
        for part in tables:
            table = table[part]
        table[key] = entry["was"]
    old = tomllib.loads(OLD.read_text(encoding="utf-8"))
    for dotted in ("errand.parallelism", "cfg.parallelism"):
        _without(old, dotted)
    assert _renamed(new) == _renamed(old)


def test_run_schema_json_is_run_tomls():
    written = json.loads(schema.path().with_name("run.schema.json").read_text(encoding="utf-8"))
    assert written == schema.json_schema()
