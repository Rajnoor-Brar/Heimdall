"""`heimdall runs` (rank 9, round 63 P9c, P9d; design 31 · 06 § What opens what, 02 § Asks).

    runs                      the Runs found (A17's scan), plain
    runs <AER>                that Run's state once, plain
    runs -w [AER]             the app on Watch (that Run, or the newest live one); with --plain, or when stdout is
                              no terminal, its plain lines until it ends"""

from __future__ import annotations

import argparse
import sys

from rich.console import Console

from core.execution import settings
from core.ui.printers import plain
from core.watcher import runs as found


def parser() -> argparse.ArgumentParser:
    out = argparse.ArgumentParser(prog="heimdall runs", description="the Runs, and one Run's state")
    out.add_argument("aer", nargs="?", help="a Run: its AER (records/<assignment>/<errand>/<…>), or a unique tail")
    out.add_argument("-w", "--watch", action="store_true", help="watch it: the app, or plain lines with --plain")
    out.add_argument("--plain", action="store_true", help="plain lines, never the app")
    return out


def main(argv: list[str]) -> int:
    given = parser().parse_args(argv)
    console = Console(highlight=False, soft_wrap=True)
    lost_after = float(settings.runs()["lost_after"])
    if given.watch:
        entry = found.resolve(given.aer)
        if given.plain or not sys.stdout.isatty():
            verdict = plain.follow(entry.record, console=console, lost_after=lost_after)
            return 0 if verdict in (None, "done") else 1
        from core.ui.app import open_app
        return open_app("watch", entry.record)
    if given.aer:
        entry = found.resolve(given.aer)
        plain.follow(entry.record, console=console, lost_after=lost_after, once=True)
        return 0
    entries = found.scan()
    if not entries:
        console.print("no Run found in the registered work dirs", markup=False)
    width = max((len(e.aer) for e in entries), default=3)
    for e in entries:
        console.print(f"{e.aer:<{width}}  attempt {e.attempt:>3}  {e.state:<8}  {e.at}", markup=False)
    return 0
