"""How the app writes a number, a time, a state and a row (round 63 P9b, round 68; carried from the prototype's
`heimdall_ui/formatting.py`); themes from `schemas/style/ui_themes.toml`. A number the staff did not give (None) is
written `—`, never 0. What a file or a person named goes into markup through `esc`."""

from __future__ import annotations

import time
import tomllib
from datetime import datetime
from pathlib import Path

from textual.theme import Theme

from core.logging.progress import Fraction
from core.logging.rate import Eta, Rate

SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"
THEMES = SCHEMAS / "style" / "ui_themes.toml"
STYLES = Path(__file__).resolve().parent / "styles"
TCSS = [STYLES / "app.tcss"]
NONE = "—"
BANNER = ("██  ██ █████ ████ ██▄  ▄██ ████▄  ▄████▄ ██    ██   \n"
          "██▄▄██ ██▄▄   ██  ██▀██▀██ ██  ██ ██  ██ ██    ██   \n"
          "██▀▀██ ██▀▀   ██  ██ ▀▀ ██ ██  ██ ██████ ██    ██   \n"
          "██  ██ █████ ████ ██    ██ ████▀  ██  ██ █████ █████")
SMALL = ("█▄█ █▀▀ ▀█▀ █▄ ▄█ █▀▄ ▄▀▄ █   █  \n"
         "█ █ ██▄ ▄█▄ █ ▀ █ █▄▀ █▀█ █▄▄ █▄▄")
#: The margin's width, right-aligned against its rule (the prototype's `render_margin_line`).
MARGIN = 21
#: The widest the app's frame gets, in columns; past it the sides are left empty.
FRAME = 150
#: A state → its word and its colour in the theme. A state not here is its own word, uncoloured.
STATES = {"live": ("RUNNING", "primary"), "running": ("RUNNING", "primary"), "starting": ("STARTING", "primary"),
          "pending": ("PENDING", "warning"), "paused": ("PAUSED", "warning"), "draining": ("ENDING", "warning"),
          "waiting": ("WAITING", "warning"), "queued": ("QUEUED", "muted"), "stopping": ("STOPPING", "warning"),
          "done": ("DONE", "success"), "failed": ("FAILED", "error"), "stopped": ("STOPPED", "warning"),
          "lost?": ("LOST?", "error"), "lost": ("LOST", "error"), "gone": ("GONE", "muted")}
SPINNER = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")


def load_themes(path: Path = THEMES) -> list[Theme]:
    return [Theme(**entry) for entry in tomllib.loads(path.read_text(encoding="utf-8"))["theme"]]


def esc(text: str) -> str:
    """`text` as markup that says it and nothing else. Textual's own `escape` leaves a `[` that is not closed, such as a
    name cut short, and then the markup after it breaks; a last `\\` would take the bracket of the tag after it."""
    text = str(text).replace("[", "\\[")
    return text + "\u200b" if text.endswith("\\") else text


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


def fixed(value: float | None, whole: bool = False) -> str:
    """A number in six cells whatever its size: 48.0, 812.3, 12.7k, 123.4k, 10.0M, 1.2B; `whole`: 380 under a thousand."""
    if value is None:
        return f"{NONE:>6}"
    n, unit = max(0.0, float(value)), ""
    for unit in ("", "k", "M", "B"):
        if round(n, 1) < 1000 or unit == "B":
            break
        n /= 1000
    return f"{f'{n:.0f}' if whole and not unit else f'{n:.1f}{unit}':>6}"


def rate_fixed(given: Rate | None, unit: int = 4) -> str:
    """A rate in a width of its own: six cells for the number, `unit` for what it counts a second."""
    known = given is not None and given.value is not None
    return f"{fixed(given.value if known else None)} {(given.unit or '/s') if known else '':<{unit}}"


def spoken(seconds: float | None) -> str:
    """40 s, 6 min 41 s, 1 h 18 min."""
    if seconds is None:
        return NONE
    whole = max(0, int(seconds))
    if whole < 60:
        return f"{whole} s"
    if whole < 3600:
        return f"{whole // 60} min {whole % 60} s"
    return f"{whole // 3600} h {whole % 3600 // 60} min"


def when(stamp: str, now: datetime | None = None) -> str:
    """A record's time in this machine's: today 10:28, yesterday 21:11, 12-16 13:52, 2025-12-16."""
    try:
        at = datetime.fromisoformat(stamp).astimezone()
    except ValueError:
        return stamp
    here = now or datetime.now().astimezone()
    days = (here.date() - at.date()).days
    if days in (0, 1):
        return f"{('today', 'yesterday')[days]} {at:%H:%M}"
    return f"{at:%m-%d %H:%M}" if at.year == here.year else f"{at:%Y-%m-%d}"


def when_short(stamp: str) -> str:
    """10:28 today, 12-21 before: beside a name in a list."""
    said = when(stamp)
    return said.removeprefix("today ") if said.startswith("today") else datetime.fromisoformat(stamp).astimezone().strftime("%m-%d") \
        if said != stamp else said


def clock(ms: float) -> str:
    return time.strftime("%H:%M:%S", time.localtime(ms / 1000))


def state(word: str) -> str:
    """A state as markup: its word, bold, in its colour."""
    said, tone = STATES.get(word.lower(), (word.upper(), "foreground"))
    return f"[bold ${tone}]{esc(said)}[/]"


def state_note(word: str, stamp: str) -> str:
    """A Run's state and when, beside its name in a list."""
    said = STATES.get(word.lower(), (word.upper(), ""))[0]
    return f"{state(word)}{' ' * max(1, 9 - len(said))}{muted(when_short(stamp))}"


def state_dot(word: str) -> str:
    """… where its name leaves no room for the word: a dot in its colour."""
    return f"[${STATES.get(word.lower(), ('', 'foreground'))[1]}]●[/]"


def home(path: Path) -> str:
    """A path as one writes it: `~/…` under the home."""
    at = Path.home()
    return f"~/{path.relative_to(at)}" if path != at and path.is_relative_to(at) else str(path)


def muted(text: str) -> str:
    return f"[$muted]{esc(text)}[/]"


def row(margin: str, body: str, bold: bool = False, width: int = MARGIN) -> str:
    """The prototype's row: a right-aligned margin (plain text), a rule, the body (markup)."""
    margin = margin if len(margin) <= width else margin[:width - 1] + "…"
    return f"[{'bold ' if bold else ''}$muted]{esc(f'{margin:>{width}}')}[/] [$panel]│[/] {body}"


def strip(value: float, width: int, tone: str = "primary") -> str:
    """A thin bar as markup, `value` from 0 to 1."""
    full = round(max(0.0, min(1.0, value)) * width)
    return f"[${tone}]{'━' * full}[/][$panel]{'━' * (width - full)}[/]"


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
