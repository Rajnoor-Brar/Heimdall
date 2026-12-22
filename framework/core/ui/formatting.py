"""How the app writes a number (round 63 P9b; carried from the prototype's `heimdall_ui/formatting.py`): durations,
counts, rates, the spinner, the banner; themes from `schemas/style/ui_themes.toml`. A number the staff did not give
(None) is written `—`, never 0."""

from __future__ import annotations

import tomllib
from pathlib import Path

from textual.theme import Theme

from core.logging.progress import Fraction
from core.logging.rate import Eta, Rate

SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"
THEMES = SCHEMAS / "style" / "ui_themes.toml"
STYLES = Path(__file__).resolve().parent / "styles"
TCSS = [STYLES / f"{name}.tcss" for name in ("base", "watch", "runs", "run", "commands")]
NONE = "—"
SPINNER = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")


def load_themes(path: Path = THEMES) -> list[Theme]:
    return [Theme(**entry) for entry in tomllib.loads(path.read_text(encoding="utf-8"))["theme"]]


def duration(seconds: float | None) -> str:
    """MM:SS, or HH:MM:SS from an hour."""
    if seconds is None:
        return NONE
    whole = max(0, int(seconds))
    hours, rest = divmod(whole, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


def count(value: float | None) -> str:
    """840, 544.8k, 10.00M."""
    if value is None:
        return NONE
    n = max(0.0, float(value))
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return f"{int(round(n))}"


def rate(given: Rate | None) -> str:
    if given is None or given.value is None:
        return NONE
    r = max(0.0, given.value)
    unit = given.unit or "/s"
    return f"{r:,.0f} {unit}" if r >= 100 else f"{r:.1f} {unit}"


def percent(given: Fraction | None) -> str:
    return NONE if given is None else f"{given.value:.0%}"


def eta(given: Eta | None) -> str:
    return NONE if given is None or given.seconds is None else duration(given.seconds)


def spinner(step: int, state: str = "") -> str:
    """A spinner's frame; ✓ once done, · while queued or idle."""
    state = state.strip().lower()
    if state in ("done", "complete", "completed"):
        return "✓"
    if state in ("queued", "idle", "waiting", ""):
        return "·"
    return SPINNER[step % len(SPINNER)]


def bar(given: Fraction | None, width: int) -> str:
    """A bar of `width` cells for a fraction (the staff's own), eighths at its edge."""
    if given is None or width <= 0:
        return " " * max(width, 0)
    cells = max(0.0, min(1.0, given.value)) * width
    full = int(cells)
    part = "▏▎▍▌▋▊▉"[int((cells - full) * 7) - 1] if cells - full >= 1 / 7 and full < width else ""
    return ("█" * full + part).ljust(width)


def method(name: str, given) -> str:
    """'<name>: <its method>' for the `m` key."""
    said = getattr(given, "method", "") if given is not None else ""
    return f"{name}: {said or 'not given'}"


def spares(n: int) -> str:
    return f"{n} spare{'s' if n != 1 else ''}"
