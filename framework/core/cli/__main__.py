"""`python -m core.cli <command> …` (framework/bin/heimdall runs it; `bin/heimdall` after the switch): every command of one
parser tree (`core.cli.parse`, round 65 P10d3), handled by `core.cli.commands`. `staff` and `stage` are a launch's
own, run by the overseer and the foremen, and stand outside the tree; no command at all on a terminal opens the app
on its Runs tab (06)."""

from __future__ import annotations

import importlib
import sys

from core.primitives.errors import HeimdallError


#: A launch's own commands: what the staff run, never typed, outside the tree.
INTERNAL = {"staff": "core.cli.staff", "stage": "core.cli.stage"}


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv and sys.stdin.isatty() and sys.stdout.isatty():
        from core.ui.app import open_app
        return open_app("runs")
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
