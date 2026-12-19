"""`python -m core.cli <command> …` (A13: env/heimdall3 runs it until round 63's CLI). Round 62 P5b: `stage`."""

from __future__ import annotations

import sys

from core.primitives.errors import HeimdallError


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    commands = {"stage": "core.cli.stage"}
    if not argv or argv[0] not in commands:
        print(f"usage: heimdall3 {{{','.join(commands)}}} …", file=sys.stderr)
        return 2
    import importlib
    try:
        return importlib.import_module(commands[argv[0]]).main(argv[1:])
    except HeimdallError as error:
        print(error.render(), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
