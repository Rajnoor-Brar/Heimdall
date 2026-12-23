"""`heimdall check` (rank 10, round 67.1 P3): every errand file loaded, validated and planned, nothing run or written.

The configurations are planned in processes when there are many points (`POOLED`). An `events` list's configurations are
one table with another count, so the smallest count is planned whole, and of the others only the points and their shards; of a point's shards, the first two."""

from __future__ import annotations

import multiprocessing
import signal
import sys
import tomllib
from concurrent import futures

from core.cli.parse import heimdall_flags
from core.errand import config as configmod
from core.errand import sweep
from core.primitives.errors import HeimdallError
from core.primitives.paths import configs_root, usable_cores
from core.tools import planning, tools, tools_packages
from core.tools.request import RunRequest

#: Points from which a check is planned in processes (one plans about 400 a second), and the most of these.
POOLED, PROCESSES = 1000, 8

#: Of a split's shards, how many are planned: the first, and one that carries its number (the others differ in seed alone).
SPLIT = 2


def cmd_check(args) -> int:
    """`heimdall check [CONFIG…]` (V57): each config loaded, its [plot] validated and every configuration's
    points planned (the C-rules, paths, consumers, connections, cards), nothing run or written. 0 when
    all are well, 2 when any is not: for a pre-commit hook, or before a long sweep."""
    from core.offices import configs
    names = list(args.configs) or configs.config_names()   # a file with [run] too: it fails, saying what rewrites it
    importers = configs.importers()                            # a shared file: checked through them
    sets = tuple(args.overrides)
    loaded = {name: _loaded(name, sets) for name in names}
    failed = 0
    for name, planned in _planned({n: e for n, e in loaded.items() if not isinstance(e, HeimdallError)}, names, sets):
        error = loaded[name] if isinstance(loaded[name], HeimdallError) else \
            next((p for p in planned if isinstance(p, HeimdallError)), None)
        if error is None:
            errand = loaded[name]
            print(f"ok    {name}: {len(errand.configurations)} configuration(s), {sum(planned)} point(s)")
            for warning in [*tools_packages.meta_notes(errand), *configs.unused_tools(errand), *tex_notes(errand)]:   # said, never failed
                print(f"      warning: {warning}")
        elif importers.get(name) and not args.configs and not _has_configurations(name):
            print(f"ok    {name}: shared, imported by {', '.join(importers[name])} (checked through them)")
        else:
            failed += 1
            print(f"FAIL  {name}")
            print("      " + error.render().replace("\n", "\n      "))
        sys.stdout.flush()
    from reports import report_sources
    for name in (report_sources.recipes() if not args.configs else ()) or ():   # V207: a report's recipe, its keys
        try:
            recipe = report_sources.load_recipe(configs_root() / name)
            print(f"ok    {name}: a report, {len(recipe.get('section', []))} section(s)")
        except HeimdallError as error:
            failed += 1
            print(f"FAIL  {name}")
            print("      " + error.render().replace("\n", "\n      "))
    return 2 if failed else 0


def _loaded(name: str, sets: tuple):
    """The errand file `name`, its [heimdall] checked too (V188); or the error that says what is wrong."""
    try:
        errand = configmod.load(name, sets=list(sets))
        heimdall_flags(configmod.heimdall_table(name, sets=list(sets)), f"{errand.path}: [heimdall]")
        return errand
    except HeimdallError as error:
        return error


def _planned(errands: dict, names: list[str], sets: tuple):
    """Each of `names` with its configurations' points, or errors, in the file's order, as soon as they are known."""
    counted_alone = {name: _counted_alone(errand) for name, errand in errands.items()}
    tasks = [(name, key) for name, errand in errands.items() for key in errand.configurations]
    workers = min(_cores(), PROCESSES, len(tasks))
    if workers < 2 or _size(errands, counted_alone) < POOLED:
        for name in names:
            yield name, [_plan(name, key, sets, key in counted_alone[name]) for key in errands[name].configurations] if name in errands else []
        return
    with futures.ProcessPoolExecutor(workers, mp_context=_context(), initializer=_deaf) as pool:
        asked = {(name, key): pool.submit(_plan, name, key, sets, key in counted_alone[name]) for name, key in tasks}
        try:
            for name in names:
                yield name, [asked[name, key].result() for key in errands[name].configurations] if name in errands else []
        except BaseException:                                  # Ctrl-C, or the reader gone: what has not begun does not
            pool.shutdown(wait=False, cancel_futures=True)
            raise


def _counted_alone(errand) -> set[str]:
    """The configurations another plans for: an `events` list's, but its smallest count."""
    out = set()
    for keys in errand.families.values():
        smallest = min(keys, key=lambda key: errand.configurations[key].events)
        out |= set(keys) - {smallest}
    return out


def _size(errands: dict, counted_alone: dict) -> int:
    """How many points there are to plan; a configuration whose points cannot be counted is none (its plan says why)."""
    total = 0
    for name, errand in errands.items():
        for key, configuration in errand.configurations.items():
            if key not in counted_alone[name]:
                try:
                    total += len(sweep.points(errand, configuration))
                except HeimdallError:
                    pass
    return total


def _plan(name: str, key: str, sets: tuple, count_alone: bool):
    """How many points configuration `key` has, once planned; or the error that says why it has not."""
    try:
        if not count_alone:
            return len(planning.build_plans(RunRequest(config=name, overrides=sets), key, split=SPLIT).every)
        errand, configuration = configmod.for_configuration(configmod.load(name, sets=list(sets)), key)
        points = sweep.points(errand, configuration)
        return len(tools.units(errand, configuration, points) if tools.sharded(configuration) else points)
    except HeimdallError as error:
        return error


def _cores() -> int:
    from core.offices import site
    usable = usable_cores()
    return min(usable, site.login_cores()) if site.role() == "login" else usable


def _context():
    """`fork` on Linux: the files read and the modules loaded are the workers' already. Else what the platform has."""
    return multiprocessing.get_context("fork" if sys.platform == "linux" else None)


def _deaf() -> None:
    signal.signal(signal.SIGINT, signal.SIG_IGN)


def tex_notes(errand) -> list[str]:
    """The summary's TeX (round 43 P4.5, V598): where the errand's summary is a PDF too ([stats] formats), what its
    engine ([stats.summary.layout] engine) lacks here, said and never failed: the summary is its web page alone."""
    from documents import build, typeset
    from plots.plot_style import stats_formats
    if "pdf" not in stats_formats(errand):
        return []
    engine = build.build("summary", (errand.stats or {}).get("summary")).layout["engine"]
    lacking = typeset.missing(engine)
    if not lacking:
        return []
    return [f"its summary.pdf is typeset by latexmk with {engine}, which lacks {', '.join(lacking[:4])}"
            f"{' …' if len(lacking) > 4 else ''} here: summary.html alone (heimdall stack doctor says what is missing)"]


def _has_configurations(name: str) -> bool:
    """An errand file with configurations of its own is a study, checked on its own even when imported; one
    without (a shared file of tools and quantities) is checked through the files that import it."""
    try:
        data = tomllib.loads(configmod.config_file(name).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, HeimdallError):
        return True
    return bool(data.get("cfgs") or (data.get("errand") or data.get("run") or {}).get("cfgs"))   # an old file: its refusal said
