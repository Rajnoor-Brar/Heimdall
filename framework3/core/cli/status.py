"""`heimdall status [CONFIG|AER [CONFIGURATION]]` (rank 9, round 64 P10a): each configuration's points and stages,
planned as `run` plans them (its plot checks too) and read from their records (`core.ui.printers.house`, today's
`status`). An AER is that Run, planned again from its own configs/. A Run is `[running]` when `runs` finds it live."""

from __future__ import annotations

import argparse
import json
import math
import sys
import tomllib

from core.primitives.errors import HeimdallError
from core.primitives.paths import configs_root, records_root


def parser() -> argparse.ArgumentParser:
    out = argparse.ArgumentParser(prog="heimdall status", description="each configuration's points: complete, stale, "
                                  "running, failed or stopped (when, and why), incomplete or to run; its events, seeds and tools")
    out.add_argument("config", nargs="?", metavar="CONFIG|AER", help="one errand file, or a Run <A>/<E>/<R> "
                                                                     "(default: every errand file)")
    out.add_argument("configuration", nargs="?", help="one configuration of it")
    out.add_argument("-D", "--define", metavar="KEY=VALUE", action="append", default=[], dest="overrides",
                     help="a key set, as run takes it")
    out.add_argument("--json", action="store_true", help="the rows as JSON: one object per row, keyed by the columns")
    return out


def config_names() -> list[str]:
    """Every configs/<folder>/<E>.toml that has an [errand] (today's house.config_names)."""
    root = configs_root()
    names = []
    for path in sorted(root.glob("*/*.toml")):
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
            has_run = "errand" in data or "run" in data
        except (OSError, tomllib.TOMLDecodeError):
            has_run = True                                   # a broken file is listed, and says so
        if has_run:
            names.append(str(path.relative_to(root).with_suffix("")))
    return names


def planned_all(names: list[str], configuration: str | None, sets) -> tuple[list, list[str]]:
    """Every configuration of these configs planned as `run` plans it, or a Run's own; and what did not plan."""
    from core.cli.run import PlotChecks
    from core.errand import config as configmod
    from core.tools import planning
    from core.tools.request import RunRequest
    planned, failed = [], []
    for name in names:
        try:
            if len(name.strip("/").split("/")) == 3 and (records_root() / name / "configs").is_dir():
                from core.execution.worker import planned_run
                planned.append(planned_run(records_root() / name))
                continue
            errand = configmod.load(name, sets=list(sets))
            for key in ([configuration] if configuration else list(errand.configurations)):
                planned.append(planning.build_plans(RunRequest(config=name, overrides=tuple(sets)), key,
                                                    checks=PlotChecks))
        except HeimdallError as error:
            failed.append(f"{name}: {error.message}")
    return planned, failed


def _finite(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def main(argv: list[str]) -> int:
    given = parser().parse_args(argv)
    from core.ui.printers import house
    from core.watcher import runs
    names = [given.config] if given.config else config_names()
    planned, failed = planned_all(names, given.configuration, given.overrides)
    running = {entry.record.resolve() for entry in runs.scan() if entry.live}
    if given.json:                                       # what failed to plan: on stderr, the JSON alone on stdout
        keys = [key for key, _ in house.STATUS_COLUMNS]
        print(json.dumps([{key: _finite(row.get(key)) for key in keys} for row in house.status_rows(planned, running)],
                         indent=2, allow_nan=False, ensure_ascii=False))
    else:
        for line in house.status(planned, running):
            print(line)
    for line in failed:
        print(f"not planned: {line}", file=sys.stderr if given.json else sys.stdout)
    return 2 if failed else 0
