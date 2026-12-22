"""What a command is for, beside its form (round 68): its own help in full, what it touches and lines to start from
(`schemas/ui_commands.toml`), and each argument with its help from the parser. Markup lines for a width; nothing drawn."""

from __future__ import annotations

import textwrap
import tomllib
from functools import lru_cache
from pathlib import Path

from core.ui import formatting as fmt
from core.ui.commands import Arg, Command

FILE = Path(__file__).resolve().parents[2] / "schemas" / "ui_commands.toml"
#: What a command does, and the tone it is said in.
DOES = {"reads": ("only reads", "success"), "writes": ("writes", "primary"), "deletes": ("deletes, after it asked", "error"),
        "asks a site": ("reaches another machine", "warning"), "runs": ("runs the tools", "primary")}
NAMES = 12


@lru_cache(maxsize=1)
def known() -> dict[str, dict]:
    return tomllib.loads(FILE.read_text(encoding="utf-8"))


def lines(command: Command, width: int, chosen: dict[str, str]) -> list[tuple[str, str | None]]:
    """(markup, the line it is a start for). `chosen`: what `{run}`, `{errand}`, `{assignment}` and `{site}` stand for."""
    of = known().get(command.name, {})
    width = max(width, 30)
    out: list[tuple[str, str | None]] = []

    def say(text: str, tone: str = "", indent: int = 0, owner: str | None = None) -> None:
        for row in textwrap.wrap(text, width - indent, break_on_hyphens=False) or [""]:
            out.append((" " * indent + (f"[{tone}]{fmt.esc(row)}[/]" if tone else fmt.esc(row)), owner))

    def row(name: str, text: str, tone: str = "$muted", bold: bool = False) -> None:
        wide = max(NAMES, len(name) + 2) if len(name) < NAMES + 8 else NAMES
        rows = textwrap.wrap(text, width - NAMES, break_on_hyphens=False) or [""]
        if wide > NAMES:                               # a long name has a line of its own
            out.append((f"[bold]{fmt.esc(name)}[/]" if bold else fmt.muted(name), None))
            name = ""
        for n, part in enumerate(rows):
            head = f"{name if not n else '':<{NAMES}}"
            out.append(((f"[bold]{fmt.esc(head)}[/]" if bold else fmt.muted(head)) + (f"[{tone}]{fmt.esc(part)}[/]" if tone else fmt.esc(part)), None))

    does, tone = DOES.get(of.get("does", ""), ("", ""))
    out.append((f"[bold]{fmt.esc(command.name)}[/]" + (f"   [bold ${tone}]{does}[/]" if does else ""), None))
    out.append(("", None))
    say(of.get("use") or f"{command.help[:1].upper()}{command.help[1:]}.")
    out.append(("", None))
    if of.get("touches"):
        row("touches", of["touches"], "")
    if of.get("guide"):
        row("guide", f"docs/stable/guide/{of['guide']}, or heimdall docs", "")
    if tries := starts(command, chosen):
        out += [("", None), ("[bold]Start from[/]   " + fmt.muted("enter takes one"), None)]
        for text, why in tries:
            for n, row_ in enumerate(textwrap.wrap(text, width - 4, break_on_hyphens=False)):
                out.append((f"[$primary]{'    ' if n else '▸ '}{fmt.esc(row_)}[/]", text))
            if why:
                say(why, "$muted", 2, text)
    for title, args in (("What it takes", command.positionals), ("Options, each with a value", [a for a in command.options if a.takes]),
                        ("Flags, on or off", [a for a in command.options if not a.takes])):
        if args:
            out += [("", None), (f"[bold]{title}[/]", None)]
        for arg in args:
            row(arg.flag or arg.tag.lower(), meaning(arg))
    return out


def meaning(arg: Arg) -> str:
    said = arg.help or ("one of " + ", ".join(arg.choices) if arg.choices else arg.word)
    if arg.help and arg.choices:
        said += f" ({', '.join(arg.choices)})"
    return said + (f"; by default {arg.default}" if arg.default and "default" not in arg.help else "")


def starts(command: Command, chosen: dict[str, str]) -> list[tuple[str, str]]:
    """The command's lines to start from, with what is chosen in them; one that needs what is not chosen is left out."""
    out = []
    for words, why in known().get(command.name, {}).get("try", []):
        try:
            words = words.format_map(_Chosen(chosen))
        except KeyError:
            continue
        out.append((" ".join(["heimdall", *command.words, words]).rstrip(), why))
    return out


class _Chosen(dict):
    def __missing__(self, key: str) -> str:
        raise KeyError(key)

    def __getitem__(self, key: str) -> str:
        value = super().__getitem__(key)
        if not value:
            raise KeyError(key)
        return value
