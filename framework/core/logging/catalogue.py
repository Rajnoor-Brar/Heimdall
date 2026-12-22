"""The log catalogue and the logs' settings (design 31 03): each code's criticality, sentence and args
(`schemas/logs.toml`), intensity and packaging by name, and `[logs]`'s defaults with each packaging level's numbers
(`schemas/defaults/logs.toml`)."""

from __future__ import annotations

import functools
import string
import tomllib
from pathlib import Path

from core.primitives.errors import HeimdallError

SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"
CATALOGUE = SCHEMAS / "logs.toml"
DEFAULTS = SCHEMAS / "defaults" / "logs.toml"
RECORD = SCHEMAS / "logs" / "record.avsc"

CRITICALITY = ("info", "notice", "warning", "error", "failure", "crash")
INTENSITY = ("silence", "emergencies", "standard", "debug", "verbose", "traces")
PACKAGING = ("throughput", "normal", "archive")
#: A record's own fields a sentence may name, beside its args.
FIELDS = frozenset({"staff", "task", "fence", "observed_by"})
#: The renderer's helpers: a sentence's part made from its args.
HELPERS = {"exit_part": lambda args: f" (exit {args['exit']})" if args.get("exit") is not None else ""}


@functools.cache
def codes() -> dict[str, dict]:
    return tomllib.loads(CATALOGUE.read_text(encoding="utf-8"))["codes"]


@functools.cache
def aliases() -> dict[str, str]:
    return tomllib.loads(CATALOGUE.read_text(encoding="utf-8")).get("aliases", {})


def entry(code: str) -> dict | None:
    """A code's table, through its alias; None for a code this Heimdall does not know (a newer one's)."""
    return codes().get(aliases().get(code, code))


def names(text: str) -> set[str]:
    """The fields a sentence names."""
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def render(record: dict) -> str:
    """A record as its sentence; a code not in the catalogue as `<code> {args}`."""
    known = entry(record["code"])
    args = dict(record.get("args") or {})
    if known is None:
        return f"{record['code']} {args}"
    values = {**{f: record.get(f) for f in FIELDS}, **args, **{k: h(args) for k, h in HELPERS.items()}}
    return known["text"].format_map(_Missing(values))


class _Missing(dict):
    def __missing__(self, key):
        return f"{{{key}?}}"


def intensity(value) -> int:
    """An intensity by name or number (0-5)."""
    return _level(value, INTENSITY, "intensity")


def criticality(value) -> int:
    return _level(value, CRITICALITY, "criticality")


def _level(value, named: tuple[str, ...], what: str) -> int:
    if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < len(named):
        return value
    if isinstance(value, str):
        if value.isdigit() and int(value) < len(named):
            return int(value)
        if value.lower() in named:
            return named.index(value.lower())
    raise HeimdallError(f"{what} {value!r} is not one of {', '.join(named)} (or 0-{len(named) - 1})")


def kept(crit: int, level: int) -> bool:
    """Whether an intensity keeps a record of this criticality (03 § Intensity)."""
    return crit >= 5 - level


@functools.cache
def defaults() -> dict:
    return tomllib.loads(DEFAULTS.read_text(encoding="utf-8"))["logs"]


def packaging(name: str = "normal", over: dict | None = None) -> dict:
    """A packaging level's settings, `over` (machine.toml's `[logs.<level>]`) over the defaults."""
    if name not in PACKAGING:
        raise HeimdallError(f"packaging {name!r} is not one of {', '.join(PACKAGING)}")
    return {**defaults()[name], **(over or {})}
