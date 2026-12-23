"""What the Run page says of an errand (round 68; design 34 · 01 § Run), read in a thread: the errands there are, and
one errand as a line's `-D` leave it: its configurations, the chosen one's points and settings, each with where it is
from. `core.errand` reads the files; nothing is planned here."""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass, field

from core.errand import config as configmod
from core.errand import schema, sweep
from core.errand.config_model import Errand
from core.offices import configs
from core.primitives import paths
from core.primitives.errors import HeimdallError
from core.tools import record_snapshot

#: The settings of a configuration the card shows, in its order; `+ another key` reaches the rest.
SHOWN = ("events", "threads", "shards", "seed", "serial", "stages", "library")
STAGES = ("pre", "points", "combine", "post", "stats", "plots")
#: One reader at a time: the page's threads share the readers' caches.
READING = threading.Lock()


@dataclass(frozen=True)
class Setting:
    name: str
    value: str
    key: str                                           # what `-D` names to set it here
    origin: str                                        # where the value comes from
    files: str = ""                                    # the file's own, when `-D` changed it


@dataclass
class ErrandFacts:
    name: str
    configurations: list[tuple[str, str, bool]] = field(default_factory=list)   # (key, what it is, whether a plain run runs it)
    chosen: str | None = None                          # the one whose settings are shown: the one named, else the first that runs
    runs: dict[str, int] = field(default_factory=dict)  # what the line runs, in its order: each with its points
    named: bool = False                                # the line names a configuration, which runs alone
    record: str = ""                                   # the Run the line names in an errand's place: it is run as it ran
    points: list[str] = field(default_factory=list)    # the chosen one's, those `--points` keeps
    every: int = 0                                     # … and how many it has
    settings: list[Setting] = field(default_factory=list)
    said: str = ""                                     # why it, or the line's -D or --points, is refused


def errands() -> list[tuple[str, int, str]]:
    """Each errand file: (its name, how many configurations, why it does not load)."""
    out: dict[str, list] = {}
    with READING:
        try:
            rows = configs.ls_rows()
        except HeimdallError as error:
            if "no errand file" in error.message:
                return []
            raise
    for row in rows:
        entry = out.setdefault(row["config"], [0, ""])
        if "error" in row:
            entry[1] = row["error"]
        else:
            entry[0] += 1
    return [(name, n, wrong) for name, (n, wrong) in out.items()]


def state_of_files() -> tuple:
    """What an errand is read from, each file with its time and its size: another tuple once one is written, new or gone."""
    root = paths.configs_root()
    work = paths.find_work()
    found = [*root.rglob("*.toml"), *([work / paths.MARKER_FILE] if work else []), paths.machine_file()]
    out = []
    for path in found:
        try:
            stat = path.stat()
        except OSError:
            continue
        out.append((str(path), stat.st_mtime_ns, stat.st_size))
    return tuple(sorted(out))


def shown(value) -> str:
    if value is None:
        return "auto"
    if isinstance(value, (frozenset, set)):
        return " ".join(s for s in STAGES if s in value)
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value)


def key_of(name: str, origin: str) -> str:
    """The `-D` key that sets a value where it is set now, so that it wins: its configuration's, else `[errand]`'s."""
    found = re.match(r"\[(cfgs\.[^\]]+)\]", origin)
    return f"{found[1] if found else 'errand'}.{name}"


def read(name: str, configuration: str | None = None, sets: list[str] = (), points: str | None = None) -> ErrandFacts:
    """An errand as `heimdall run` would read it with these `-D`."""
    out = ErrandFacts(name)
    if (record := record_snapshot.record_of(name)) is not None:
        return _run(out, record, configuration)
    with READING:
        try:
            errand = configmod.load(name, sets=list(sets))
        except HeimdallError as error:
            out.said = error.message
            if not sets:
                return out
            try:                                       # the file is right, and the line's -D is not
                errand, sets = configmod.load(name), ()
            except HeimdallError:
                return out
        out.configurations = [(key, c.description or (c.title if c.title != key else ""), False)
                              for key, c in errand.configurations.items()]
        try:
            plain = errand.runs(None)                  # `sweep`, `sweep_runs` or the one it names
            out.configurations = [(key, about, key in plain) for key, about, _ in out.configurations]
        except HeimdallError as error:
            plain, out.said = [], out.said or error.message
        try:
            will = errand.runs(configuration) if configuration else plain
        except HeimdallError:
            will, out.said = [], out.said or f"{name} has no configuration '{configuration}'"
        out.named = bool(configuration)
        out.chosen = next(iter(will), None)
        if out.chosen is None:
            return out
        for key in will:
            try:
                out.runs[key] = len(_points(errand, key, points))
            except HeimdallError as error:
                out.runs[key], out.said = 0, out.said or error.message
        _chosen(out, errand, list(sets), points)
    return out


def _points(errand: Errand, key: str, points: str | None) -> list:
    configuration = errand.configurations[key]
    every = sweep.points(errand, configuration)
    return sweep.select_points(errand, configuration, every, points) if points else every


def _run(out: ErrandFacts, record, configuration: str | None) -> ErrandFacts:
    """A Run in an errand's place: `heimdall run` reads its snapshot, and makes what is not complete in it."""
    snap = record_snapshot.read_snapshot(record)
    key = snap["configuration"]
    out.record = record.relative_to(paths.records_root()).as_posix()
    out.configurations, out.chosen, out.named = [(key, f"of {snap['config']}, as it ran", True)], key, True
    if configuration and configuration != key:
        out.said = f"{out.record} is configuration '{key}', not '{configuration}'"
    return out


def _chosen(out: ErrandFacts, errand: Errand, sets: list[str], points: str | None) -> None:
    c = errand.configurations[out.chosen]
    try:
        every = sweep.points(errand, c)
        out.every = len(every)
        out.points = [p.name for p in (sweep.select_points(errand, c, every, points) if points else every)]
    except HeimdallError as error:
        out.said = out.said or error.message
    given = {k.strip(): v for k, _, v in (item.partition("=") for item in sets)}
    files = configmod.load(out.name).configurations.get(out.chosen) if given else None
    for name in SHOWN:
        value, origin = shown(getattr(c, name)), c.origins.get(name, "default")
        own = shown(getattr(files, name)) if files is not None else value
        key = key_of(name, origin)
        lost = next((k for k in given if k != key and k.endswith(f".{name}")), "")   # a -D whose key another table is over
        origin = "-D" if key in given else f"{origin}, over -D {lost}" if lost else origin
        out.settings.append(Setting(name, value, key, origin, own if own != value else ""))


def keys() -> list[tuple[str, str]]:
    """Every key `-D` can give a configuration for the whole errand, and what it means."""
    return [(f"errand.{name}", entry.get("doc", "")) for name, entry in schema.keys("cfg").items()]
