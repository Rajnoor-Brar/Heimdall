"""`heimdall show [TARGET]` (rank 9): what is there, by what the target names.

    show                      every errand and its configurations (`core.offices.configs.ls`); show <A>: that assignment's
    show <A>/<E> [CFG]        its configurations, each its points; the default one (or CFG; --all: every one) planned as
                              `run` plans it and its points counted by state, --each a line a point
    show <A>/<E>/<R>[/POINT[/TOOL]]   what a Run, a point or a tool did, read from its records alone; --each: the Run
                              planned again from its own configs/, a line a point

`--log`, `--full` and `--attempt` are `heimdall log`'s output."""

from __future__ import annotations

import argparse
import json
import math
import sys

from core.cli import view
from core.cli.strict import Parser
from core.primitives.errors import HeimdallError
from core.primitives.paths import configs_root, records_root
from core.tools import old_runs


def parser(prog: str = "heimdall show") -> argparse.ArgumentParser:
    out = Parser(prog=prog, description="what is there: the errands; one errand's configurations and "
                                  "their points; or what a Run, a point or a tool did, read from its record")
    out.add_argument("target", nargs="?", metavar="A|AE|AER[/POINT[/TOOL]]",
                     help="an assignment, an errand <A>/<E> (or its file), or a Run <A>/<E>/<R>, then a point and a tool, or "
                          "a path under records/ (default: every errand)")
    out.add_argument("configuration", nargs="?", help="of an errand: this configuration, counted")
    out.add_argument("--all", action="store_true", dest="every", help="of an errand: every configuration counted, not the default one alone "
                                                                      "(each is planned: a large sweep takes a while)")
    out.add_argument("--each", action="store_true", help="a line for each point counted: its state, when, its size, why it failed")
    out.add_argument("-D", "--define", metavar="KEY=VALUE", action="append", default=[], dest="overrides",
                     help="of an errand: a key set, as run takes it")
    out.add_argument("--parts", action="store_true", help="a point's identity parts too (what its identity hashes)")
    out.add_argument("--json", action="store_true", help="the same as JSON")
    out.add_argument("--log", action="store_true", help="the logs, as heimdall log prints them (--full and --attempt imply it)")
    out.add_argument("--full", action="store_true", help="every line of the logs, not their last ones")
    out.add_argument("--attempt", type=int, metavar="N", help="a launch's logs, not the last's")
    return out


def kind_of(target: str | None) -> str:
    """What a target names: `errands` (none, or an assignment), `errand`, or `record` (a Run and below, or a path to one)."""
    if not target:
        return "errands"
    name = target.rstrip("/")
    if name.endswith(".toml"):
        return "errand"
    if name.startswith((".", "/", "~")) or name.startswith("records/"):
        return "record"
    parts = name.split("/")
    if len(parts) == 1:
        if (configs_root() / name).is_dir():
            return "errands"
        from core.offices.configs import assignments_near
        raise HeimdallError(f"no assignment {name}", where=str(configs_root()), hint=assignments_near(name) or "heimdall show lists the errands")
    return "errand" if len(parts) == 2 else "record"


def main(argv: list[str]) -> int:
    given = parser().parse_intermixed_args(argv)
    kind = kind_of(given.target)
    logs = given.log or given.full or given.attempt is not None
    if kind != "record" and (logs or given.parts):
        raise HeimdallError("--log, --full, --attempt and --parts are for a Run or a point of one", hint="heimdall show <A>/<E>/<R>")
    if kind != "errand" and (given.configuration or given.overrides or given.every):
        raise HeimdallError("a configuration, -D and --all are for an errand", hint="heimdall show <A>/<E> [CONFIGURATION]")
    if kind == "errands":
        return errands(given)
    if kind == "errand":
        return errand(given)
    if logs:
        from core.cli import log
        return log.run(given.target, full=given.full, attempt=given.attempt)
    from core.ui.printers import house
    record, point, tag = house.log_target(given.target)
    if given.each:
        return run_points(given, record, point)
    data = house.show_data(record, point, tag, parts=given.parts)
    if given.json:
        print(json.dumps(data, indent=1, sort_keys=True))
    elif view.view() == "dashboard":
        from core.ui.printers import dash
        title, *lines = house.show_lines(data)
        dash.printed(title, "\n".join(lines))
    else:
        for line in house.show_lines(data):
            print(line)
    return 0


def errands(given) -> int:
    """Every errand, or an assignment's, and their configurations; nothing planned."""
    from core.offices import configs
    if given.each:
        raise HeimdallError("--each is for one errand or Run", hint="heimdall show <A>/<E> --each")
    assignment = (given.target or "").rstrip("/") or None
    if given.json:
        from core.primitives import render
        print(render.render(configs.ls_rows(assignment), configs.LS_COLUMNS, as_json=True))
        return 0
    from reports import report_sources
    found = report_sources.recipes(assignment)                 # V207: the reports' recipes (reports sit above offices)
    said = "reports: " + ", ".join(found) + "   (heimdall report <recipe>.toml <source>)" if found else ""
    if view.view() == "dashboard":
        from core.ui.printers import dash
        dash.errands(configs.ls_rows(assignment), said)
        return 0
    for line in [*configs.ls(assignment), *([said] if said else [])]:
        print(line)
    return 0


def errand(given) -> int:
    """One errand's configurations: the points of each, and of those planned (the default one, the one named, or
    --all) how many are done, failed or to run."""
    from core.errand import config as configmod
    from core.ui.printers import house
    loaded = configmod.load(given.target, sets=list(given.overrides))
    named = loaded.runs(given.configuration) if given.configuration else []
    keys = list(loaded.configurations) if given.every else named or default_of(loaded)
    planned, failed = planned_all(given.target, keys, given.overrides)
    running = live_records()
    if given.json:                                       # what failed to plan: on stderr, the JSON alone on stdout
        rows = house.status_rows(planned, running) if given.each else configuration_rows(loaded, planned, running, named)
        columns = [key for key, _ in house.STATUS_COLUMNS] if given.each else None
        print(json.dumps([{k: _finite(row.get(k)) for k in columns or row} for row in rows], indent=2, allow_nan=False, ensure_ascii=False))
    elif view.view() == "dashboard":
        from core.ui.printers import dash
        dash.errand(given.target, configuration_rows(loaded, planned, running, named), "\n".join(house.status(planned, running, each=given.each)),
                    "" if given.every or len(loaded.configurations) == len(keys) else "one named, or --all, is counted by state")
    else:
        for line in house.status(planned, running, each=given.each):
            print(line)
        others = [row for row in configuration_rows(loaded, planned, running, named)
                  if row["states"] is None and row["configuration"] not in keys]
        if others:
            print(f"not counted ({'--all counts each, or ' if len(others) > 1 else ''}name one):")
            width = max(len(row["configuration"]) for row in others)
            for row in others:
                print(f"  {row['configuration']:{width}s}  {row['points']:>7,} point{'s' if row['points'] != 1 else ' '}  {row['about']}".rstrip())
    for line in failed:
        print(f"not planned: {line}", file=sys.stderr if given.json else sys.stdout)
    return 2 if failed else 0


def run_points(given, record, point) -> int:
    """`show <A>/<E>/<R> --each`: the Run planned again from its own configs/, a line a point."""
    from core.execution.worker import planned_run
    from core.ui.printers import house
    if point:
        raise HeimdallError("--each lists a Run's points", hint=f"heimdall show {record.relative_to(records_root())} --each")
    old_runs.refuse(record)
    if not (record / "configs").is_dir():
        raise HeimdallError(f"{record.relative_to(records_root())} has no configs/ to plan it from", hint="heimdall show without --each")
    planned, running = [planned_run(record)], live_records()
    if given.json:
        keys = [key for key, _ in house.STATUS_COLUMNS]
        print(json.dumps([{key: _finite(row.get(key)) for key in keys} for row in house.status_rows(planned, running)],
                         indent=2, allow_nan=False, ensure_ascii=False))
        return 0
    for line in house.status(planned, running):
        print(line)
    return 0


def default_of(loaded) -> list[str]:
    """The configuration `run` runs when none is named; of a sweep of several, the first."""
    own = loaded.families.get(loaded.configuration) or ([loaded.configuration] if loaded.configuration in loaded.configurations else [])
    return [*own, *loaded.runs(None)][:1]


def planned_all(name: str, keys: list[str], sets) -> tuple[list, list[str]]:
    """These configurations of an errand planned as `run` plans them; and what did not plan."""
    from core.cli.run import PlotChecks
    from core.tools import planning
    from core.tools.request import RunRequest
    planned, failed = [], []
    for key in keys:
        try:
            planned.append(planning.build_plans(RunRequest(config=name, overrides=tuple(sets)), key, checks=PlotChecks))
        except HeimdallError as error:
            failed.append(f"{name} {key}: {error.message}")
    return planned, failed


def live_records() -> set:
    from core.watcher import runs
    return {entry.record.resolve() for entry in runs.scan() if entry.live}


def configuration_rows(loaded, planned: list, running: set, named: list[str]) -> list[dict]:
    """A row a configuration (the named ones alone, when some are): its points, and of a planned one its Run and its
    points by state (`states`; None: not planned)."""
    from core.errand import config as configmod
    from core.errand import sweep
    from core.ui.printers import house
    counted = {p.configuration.key: p for p in planned}
    rows = []
    for key in named or loaded.configurations:
        row = {"errand": str(loaded.path), "configuration": key, "points": None, "run": None, "mark": None, "running": False, "states": None}
        if (p := counted.get(key)) is not None:
            row |= house.counted_row(p, running)
            configuration = p.configuration
        else:
            own, configuration = configmod.for_configuration(loaded, key)
            row["points"] = len(sweep.points(own, configuration))
        title = configuration.title if configuration.title != key else ""
        rows.append(row | {"about": configuration.description or title or ""})
    return rows


def _finite(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value
