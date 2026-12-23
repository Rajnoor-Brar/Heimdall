"""The app opened from the command line (rank 9, round 68): `core.ui` stands below the CLI, so what the app shows of the
commands is given to it here, from the one parser: each command with its arguments (`commands_of`), and what an argument
may be (`candidates`, the completion's readers)."""

from __future__ import annotations

import argparse
import tomllib
from pathlib import Path

from core.primitives.errors import HeimdallError


def commands_of(parser: argparse.ArgumentParser) -> dict:
    from core.cli import completion, groups
    from core.ui import commands
    fixed = {key: commands.Fixed(completion.words_of(key[0], kind), kind in completion.SEVERAL, kind == "intensity")
             for key, kind in completion.KINDS.items() if kind in completion.WORDS}
    return commands.tree(parser, kinds=completion.KINDS, group_of=groups.GROUP_OF, rest=completion.REST, fixed=fixed)


def candidates(command: str, kind: str, typed: list[str], current: str) -> tuple[list[str], str]:
    """What TAB would offer for an argument of `kind`, and the completion's directive; nothing where a reader cannot."""
    from core.cli import completion
    if kind not in completion.KIND:
        return [], "plain"
    try:
        return completion.KIND[kind](current, typed, command)
    except (HeimdallError, OSError, ValueError, KeyError, tomllib.TOMLDecodeError):
        return [], "plain"


def form_of(args) -> list[str] | None:
    """The command line whose form `heimdall -c <command>` opens, its group left out; None for a command that has none,
    or that opens a view of its own (a Run, a long action, `runs` with an ask or a Run named)."""
    from core.ui import commands
    argv = getattr(args, "argv", None) or [args.command, *getattr(args, "rest", [])]
    argv = argv[1:] if argv[0] == getattr(args, "group", None) else argv
    if argv[0] == "run":
        return argv if "--plan" in argv else None
    if argv[0] == "runs":
        return argv[:1] if all(word.lstrip("-") in ("5", "10", "20", "50", "week", "month") for word in argv[1:]) else None
    return argv if any(argv[0] in names for names in commands.PAGES.values()) else None


def open_app(page: str | None = None, record: Path | None = None, job: str | None = None,
             command: list[str] | None = None) -> int:
    """The app on `page` ('watch' with its `record`, 'jobs' with its `job`; None: as `[ui] open` says), or with a `command`'s
    form open and filled in, until it is left."""
    from core.cli import parse
    from core.ui import app
    return app.open_app(page, record, job=job, command=command, known=commands_of(parse.parser()), candidates=candidates)
