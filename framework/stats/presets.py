"""Heimdall's default preset, framework/schemas/presets/default.toml, as the numbers read it: the metrics a table holds and the
metrics scored when a table names none. The file is their one owner; the registry holds no default flag."""

from __future__ import annotations

import functools
import tomllib
from pathlib import Path

#: The default preset (config_imports.preset_path's heimdall:default).
DEFAULT = Path(__file__).resolve().parents[1] / "schemas" / "presets" / "default.toml"


@functools.cache
def defaults() -> dict:
    """The default preset's tables, read once a process."""
    with open(DEFAULT, "rb") as handle:
        return tomllib.load(handle)


def stats_metrics() -> tuple[str, ...]:
    """The metrics a table holds when [stats].metrics names none: the preset's [stats] metrics."""
    return tuple(defaults().get("stats", {}).get("metrics", ()))


def ranking_metrics() -> tuple[str, ...]:
    """The metrics scored when [ranking].metrics names none: the preset's [ranking] metrics."""
    return tuple(defaults().get("ranking", {}).get("metrics", ()))
