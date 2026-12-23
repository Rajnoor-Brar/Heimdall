"""`[runs]`, the staff's settings (rank 5, round 63 P0b; design 31 · 01, 04; A14): `schemas/defaults/runs.toml`, under
machine.toml's own `[runs]` (`<Himinbjorg>`'s), under a launch's own (`--runs`, a test's). One reader: the
initiator, the overseer, its foremen and their workers all take `runs()`.

Today's own `[runs]` keys (`live_every`, `heartbeat`, `stalled_after`: today's state files, `launch.runs_settings`)
mean nothing to the new staff. In machine.toml they are ignored, and `retired()` names them for the overseer's Notice
`settings.retired`. `lost_after` is a key of both, read as the new one. Any other unknown key is refused, naming the
nearest."""

from __future__ import annotations

import tomllib
from pathlib import Path

from core.execution.order import SPARES
from core.primitives import paths
from core.primitives.errors import HeimdallError, did_you_mean

DEFAULTS = Path(__file__).resolve().parents[2] / "schemas" / "defaults" / "runs.toml"
#: today's `[runs]` keys the new staff do not read (round 62, A14)
RETIRED = ("live_every", "heartbeat", "stalled_after")
#: the keys that take one of a few words
CHOICES = {"spares": SPARES}
#: the keys that moved to another table: refused, naming where
MOVED = {"order": "task_order in [local] (a direct run) or [slurm]: sequential, point_balanced or prepare_balanced"}


def defaults() -> dict:
    """`[runs]`' defaults: `schemas/defaults/runs.toml`."""
    return tomllib.loads(DEFAULTS.read_text(encoding="utf-8"))["runs"]


def _machine() -> dict:
    given = paths.machine_settings().get("runs", {})
    if not isinstance(given, dict):
        raise HeimdallError(f"{paths.machine_file()}: [runs] is a table", where=str(paths.machine_file()),
                            hint="[runs]\nlease = 120.0")
    return given


def retired() -> list[str]:
    """machine.toml's `[runs]` keys that are today's and not the new staff's, in its order."""
    return [key for key in _machine() if key in RETIRED]


def _checked(given: dict, base: dict, where: str, *, retire: bool) -> dict:
    kept = {}
    for key, value in given.items():
        if retire and key in RETIRED:
            continue
        if key in MOVED:
            raise HeimdallError(f"{where}: '{key}' is no key of [runs] now", where=where, hint=MOVED[key])
        if key not in base:
            raise HeimdallError(f"{where}: no '{key}' to set", where=where,
                                hint=did_you_mean(key, base) or f"[runs] has {', '.join(base)}")
        default = base[key]
        if isinstance(default, str):
            good = isinstance(value, str)
        else:
            good = isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0
            if isinstance(default, int) and not isinstance(default, bool):
                good = good and isinstance(value, int)
        if good and value not in (choices := CHOICES.get(key, (value,))):
            raise HeimdallError(f"{where}: {key} is one of {', '.join(choices)}; got {value!r}", where=where,
                                hint=did_you_mean(value, choices))
        if not good:
            kind = "a string" if isinstance(default, str) else "a whole number, 0 or more" if isinstance(default, int) \
                else "a number, 0 or more"
            raise HeimdallError(f"{where}: {key} must be {kind}, like its default {default!r}; got {value!r}",
                                where=where)
        kept[key] = value
    return kept


def runs(over: dict | None = None) -> dict:
    """`[runs]`: its defaults, under machine.toml's, under `over`."""
    base = defaults()
    machine = _checked(_machine(), base, f"{paths.machine_file()}: [runs]", retire=True)
    given = _checked(dict(over or {}), base, "[runs] (this launch's)", retire=False)
    return {**base, **machine, **given}


def run_options(record: Path) -> dict:
    """The current launch's keep and late-stage flags, shared by its separate staff and stage processes."""
    import json
    from core.execution import workdb
    with_path = record / "live" / "work.db"
    if not with_path.is_file():
        return {}
    conn = workdb.read_only(with_path)
    try:
        return json.loads(workdb.meta(conn).get("run_options", "{}"))
    finally:
        conn.close()
