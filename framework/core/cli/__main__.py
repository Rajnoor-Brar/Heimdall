"""`python -m core.cli <command> …` (framework/bin/heimdall runs it): every command of one
parser tree (`core.cli.parse`, round 65 P10d3), handled by `core.cli.commands`. `staff` and `stage` are a launch's
own, run by the overseer and the foremen, and stand outside the tree. No command at all opens the console on a
terminal, and prints the help off one or after a view flag of its own (round 67.1)."""

from __future__ import annotations

import importlib
import sys

from core.primitives.errors import HeimdallError


#: A launch's own commands: what the staff run, never typed, outside the tree.
INTERNAL = {"staff": "core.cli.staff", "stage": "core.cli.stage"}


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0].startswith("-"):
        from core.cli import groups, view
        try:
            asked, rest = groups.view_of(argv)
        except HeimdallError as error:
            print(error.render(), file=sys.stderr)
            return 2
        if not rest:
            if view.on_terminal() and asked in (None, "console"):
                from core.cli.app import open_app
                return open_app()
            from core.cli import parse
            parse.parser().print_help()
            return 0
    if argv[:1] and argv[0] in INTERNAL:
        try:
            return importlib.import_module(INTERNAL[argv[0]]).main(argv[1:])
        except HeimdallError as error:
            print(error.render(), file=sys.stderr)
            return 1
    from core.cli import commands
    return commands.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
