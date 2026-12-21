"""`heimdall show AER[/POINT[/TOOL]]` (rank 9, round 64 P10a): what a Run, a point or a tool did, read from its records
alone (`core.ui.printers.house`, today's `show`). `--log`, `--full` and `--attempt` are `heimdall log`'s output."""

from __future__ import annotations

import argparse
import json


def parser(prog: str = "heimdall show") -> argparse.ArgumentParser:
    out = argparse.ArgumentParser(prog=prog, description="what a Run, a point or a tool did, read from its record: "
                                                         "identity, seed, tools, cross section, products, attempts")
    out.add_argument("target", metavar="AER[/POINT[/TOOL]]",
                     help="a Run, <A>/<E>/<R>, then a point and a tool, or a path under records/")
    out.add_argument("--parts", action="store_true", help="a point's identity parts too (what its identity hashes)")
    out.add_argument("--json", action="store_true", help="the view as JSON")
    out.add_argument("--log", action="store_true", help="the logs, as heimdall log prints them (--full and --attempt imply it)")
    out.add_argument("--full", action="store_true", help="every line of the logs, not their last ones")
    out.add_argument("--attempt", type=int, metavar="N", help="a launch's logs, not the last's")
    return out


def main(argv: list[str]) -> int:
    given = parser().parse_args(argv)
    if given.log or given.full or given.attempt is not None:
        from core.cli import log
        return log.run(given.target, full=given.full, attempt=given.attempt)
    from core.ui.printers import house
    record, point, tag = house.log_target(given.target)
    data = house.show_data(record, point, tag, parts=given.parts)
    if given.json:
        print(json.dumps(data, indent=1, sort_keys=True))
    else:
        for line in house.show_lines(data):
            print(line)
    return 0
