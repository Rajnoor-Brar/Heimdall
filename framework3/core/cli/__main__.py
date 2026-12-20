"""`python -m core.cli <command> …` (A13: env/heimdall3 runs it). Round 62: `run` (P6e), `staff` (P6e), `stage` (P5b);
round 63: `runs` (P9c, P9d), and no command at all opens the app on its Runs tab (06); round 64: `status`, `show`
and `log` (P10a), `u-rec`, `u-lib` and `unify` (P10b). A `<site>:A/E/R` in the arguments reads that site's fetched
snapshot in place of records/, results/ and reports/ (`utilities.fetched.read_in_place`)."""

from __future__ import annotations

import sys

from core.primitives.errors import HeimdallError


#: The commands that read a Run, so read a `<site>:A/E/R` in place (today's every command but `run`'s own).
READERS = ("status", "show", "log", "u-rec", "u-lib")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    commands = {"run": "core.cli.run", "runs": "core.cli.runs", "staff": "core.cli.staff", "stage": "core.cli.stage",
                "status": "core.cli.status", "show": "core.cli.show", "log": "core.cli.log", "u-rec": "core.cli.rec",
                "u-lib": "core.cli.lib", "unify": "core.cli.unify"}
    if not argv and sys.stdin.isatty() and sys.stdout.isatty():
        from core.ui.app import open_app
        return open_app("runs")
    if not argv or argv[0] not in commands:
        print(f"usage: heimdall3 {{{','.join(commands)}}} …", file=sys.stderr)
        return 2
    import argparse
    import importlib
    try:
        if argv[0] in READERS:
            from utilities.fetched import fetched
            given = argparse.Namespace(argv=list(argv[1:]))
            fetched.read_in_place(given)
            argv = [argv[0], *given.argv]
        return importlib.import_module(commands[argv[0]]).main(argv[1:])
    except HeimdallError as error:
        print(error.render(), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
