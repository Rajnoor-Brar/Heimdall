"""`[ui]` (round 68; design 34, U5 a): the app's settings, `schemas/defaults/ui.toml` under machine.toml's own `[ui]`.
The app writes none of them: `t`, `+` and `-` last for the session. An unknown key, or a word it does not take, is
refused with the ones it does."""

from __future__ import annotations

import tomllib
from pathlib import Path

from core.primitives import paths
from core.primitives.errors import HeimdallError, did_you_mean

DEFAULTS = Path(__file__).resolve().parents[2] / "schemas" / "defaults" / "ui.toml"
DENSITIES = ("compact", "normal", "full")
CHOICES = {"open": ("auto", "run", "runs"), "theme": ("light", "dark"), "density": DENSITIES}


def defaults() -> dict:
    return tomllib.loads(DEFAULTS.read_text(encoding="utf-8"))["ui"]


def ui() -> dict:
    """`[ui]`: its defaults under machine.toml's."""
    base, where = defaults(), f"{paths.machine_file()}: [ui]"
    given = paths.machine_settings().get("ui", {})
    if not isinstance(given, dict):
        raise HeimdallError(f"{where} is a table", where=str(paths.machine_file()), hint='[ui]\ntheme = "dark"')
    for key, value in given.items():
        if key not in base:
            raise HeimdallError(f"{where}: no '{key}' to set", where=str(paths.machine_file()),
                                hint=did_you_mean(key, base) or f"it has {', '.join(base)}")
        if key in CHOICES:
            if value not in CHOICES[key]:
                raise HeimdallError(f"{where}: {key} is one of {', '.join(CHOICES[key])}; got {value!r}",
                                    where=str(paths.machine_file()))
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0.2:
            raise HeimdallError(f"{where}: {key} must be a number of seconds, 0.2 or more; got {value!r}",
                                where=str(paths.machine_file()))
    return {**base, **given}
