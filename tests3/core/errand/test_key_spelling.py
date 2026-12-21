"""One spelling rule for every key a user writes (docs/rules/code.md, Names): snake_case in whole words; an object's
property a key of the object's table, never an axis prefix; a switch a noun or adjective, never use_/do_/no_. The
schema's files and Paint's base.toml are walked; nothing is let off."""

from __future__ import annotations

import re
import tomllib

import pytest

from support import REPO

SNAKE = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$")
AXES = ("x", "y", "z")
VERBS = ("use_", "do_", "no_")


def refused(key: str, per_axis: bool) -> str:
    """Why a key breaks the rule, or "" when it keeps it. `per_axis`: its table has a subtable per axis."""
    if not SNAKE.match(key):
        return "not snake_case"
    if per_axis and key.startswith(tuple(f"{a}_" for a in AXES)):
        return "an axis's property belongs in that axis's table"
    if key.startswith(VERBS):
        return "a switch is a noun or adjective"
    return ""


def schema_keys(name: str) -> list[tuple[str, str, bool]]:
    """(where, key, per-axis) for each key of a schema file's tables (run.toml's [tree] is paths, not keys)."""
    spec = tomllib.loads((REPO / "framework3" / "schemas" / name).read_text(encoding="utf-8"))
    tables = {t: v for t, v in spec.items() if t != "tree"}
    return [(f"{name} [{table}]", key, any(f"{table}_{a}" in tables for a in AXES))
            for table, entries in tables.items() for key in [table, *entries]]


def nested_keys(name: str, data, where: str = "") -> list[tuple[str, str, bool]]:
    """(where, key, per-axis) for each key of a nested file, in tables and in lists of tables."""
    out = []
    if isinstance(data, list):
        for entry in data:
            out += nested_keys(name, entry, where)
    elif isinstance(data, dict):
        per_axis = any(isinstance(data.get(a), dict) for a in AXES)
        for key, value in data.items():
            out.append((f"{name} [{where}]", key, per_axis))
            out += nested_keys(name, value, f"{where}.{key}".strip("."))
    return out


def every_key() -> list[tuple[str, str, bool]]:
    base = REPO / "framework3" / "schemas" / "style" / "base.toml"
    classes = REPO / "framework3" / "schemas" / "figure_classes.toml"
    return (schema_keys("run.toml") + schema_keys("report.toml") + schema_keys("documents.toml")
            + nested_keys("base.toml", tomllib.loads(base.read_text(encoding="utf-8")))
            + nested_keys("figure_classes.toml", tomllib.loads(classes.read_text(encoding="utf-8"))))


def test_every_key_keeps_the_spelling_rule():
    broken = sorted({f"{where} {key}: {why}" for where, key, per_axis in every_key() if (why := refused(key, per_axis))})
    assert not broken, "\n  ".join(["keys that break the rule:", *broken])


@pytest.mark.parametrize("key, per_axis, why", [
    ("band_alpha", False, ""),
    ("ticks_all_sides", False, ""),
    ("x_range", False, ""),                                  # no axis subtables: x is a scan's quantity's own
    ("bandAlpha", False, "not snake_case"),
    ("band-alpha", False, "not snake_case"),
    ("band__alpha", False, "not snake_case"),
    ("use_data", False, "a switch is a noun or adjective"),
    ("x_range", True, "an axis's property belongs in that axis's table"),
])
def test_the_rule(key, per_axis, why):
    assert refused(key, per_axis) == why
