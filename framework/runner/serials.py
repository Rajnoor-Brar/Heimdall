"""A Run's baseline (rank 3): what a configuration gives every point before a point's own values, so that two
runs of one configuration whose swept values alone differ are one Run.

* **The parts** (`baseline_parts`): each tool the chain can name (its tool, its executable's sha256, its base cards' text,
  its table as written), the fixed quantities' values, events, threads, the seed rule, the chain as written, `prelim`,
  `pre`, `post`, and the swept quantities' names. Not a swept value, nor what one writes; not `[plot]`, `[stats]`,
  `[report]`, a title, a tag, a description, the file's path or the work dir's.
* **The fingerprint** (`baseline`): the sha256 of the parts, as JSON with sorted keys.
* **The Run a run goes into** (`choose`), for a configuration the runner numbers: the newest of its Runs whose recorded
  `config/baseline.toml` is this baseline, with the same points; else a new number (`append_last`, `occupy_first`).
  `changed_line` counts the points of the Run taken whose inputs changed inside it.

Nothing here is a point's identity: `record.identity_parts` is apart, and no point reruns for a baseline.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import tomllib
from pathlib import Path

from . import quantities as qmod
from . import sweep
from .config import fragment_tags
from .errors import HeimdallError
from .tools import executable_of, folder_of, resolve, run_folders, serials_taken, sha256_file

# a tool table's keys that say how it runs, not what it is given: never in a baseline
RUNTIME = ("tag", "timeout", "stall_after", "status", "cores")


def _tags(errand, configuration) -> list[str]:
    """Every tool the configuration can run, in order: its chain (a `@quantity` entry by every tool any of its values
    can choose), its pre and post stages, and the tables it generates cards for."""
    tags: list[str] = []
    for group in (*configuration.tools, *configuration.pre, *configuration.post):
        for entry in group:
            if entry.startswith("@") and entry[1:] in errand.quantities:
                tags += [t for v in errand.quantities[entry[1:]].values for t in fragment_tags(v) if t in errand.tools]
            elif entry in errand.tools:
                tags.append(entry)
    tags += [entry.split(":")[0] for entry in configuration.generate_cards if entry.split(":")[0] in errand.tools]
    return list(dict.fromkeys(tags))


def _tool_part(errand, tag: str) -> dict:
    tool = errand.tools[tag]
    folder = folder_of(tool)
    try:
        exe = executable_of(tool, folder, errand.assignment)
        exe_sha = sha256_file(exe) if exe.is_file() else None
    except Exception:                        # not built yet: planning a point says so; a baseline has no binary
        exe_sha = None
    cards = [resolve(b, "baseconfig", assignment=errand.assignment, folder=errand.folder, where=f"[tools.{tag}].baseconfig")
             for b in tool.baseconfig]
    table = {k: v for k, v in dataclasses.asdict(tool).items() if k not in RUNTIME and k != "baseconfig"}
    return {"tool": tool.tool, "exe_sha256": exe_sha,
            "base_cards": [c.read_text(encoding="utf-8") if c.is_file() else None for c in cards], "table": table}


def _swept(configuration) -> list[str]:
    return [name for entry in configuration.sweeps for name in (entry if isinstance(entry, list) else [entry])]


def baseline_parts(errand, configuration) -> dict:
    """What a Run's every point is given before its own values, as plain values."""
    swept = _swept(configuration)
    fixed = {name: errand.quantities[name].values[index]
             for name, index in qmod.static_values(errand, configuration).items() if name not in swept}
    return {"tools": {tag: _tool_part(errand, tag) for tag in _tags(errand, configuration)},
            "fixed": fixed, "events": configuration.event_count, "threads": configuration.threads,
            "seed_type": configuration.seed_type, "manual_seed": configuration.manual_seed,
            "chain": configuration.tools, "prelim": configuration.prelim, "pre": configuration.pre,
            "post": configuration.post, "swept": swept}


def digest(parts: dict) -> str:
    """The sha256 of baseline parts, as JSON with sorted keys."""
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def baseline(errand, configuration) -> str:
    """The sha256 of `baseline_parts`: equal for two runs a Run may hold."""
    return digest(baseline_parts(errand, configuration))


def check_names(errand, plans: list) -> None:
    """A point named as a file or folder of its Run's config/ (the Assignment's config files, snapshot, baseline, a
    tool's base card, the pre and post stages) is refused at plan time: its folder there would clash."""
    taken = {errand.assignment, "snapshot", "baseline", "pre", "post", *(f"{tag}.base" for tag in errand.tools)}
    for plan in plans:
        name = plan.point.name
        if name in taken:
            tags = [errand.quantities[q].tags[i] for q, i in plan.point.choice.items()
                    if q in errand.quantities and i < len(errand.quantities[q].tags)]
            raise HeimdallError(f"{name}: a point named {name} would clash with config/{name}: "
                                f"retag the quantity value {' or '.join(tags) or name}", where=str(errand.path))


def _recorded(folder: Path) -> tuple[str | None, set[str]]:
    """A Run's config/: its baseline's sha256 (None when it has none) and the names of its points (not its stages)."""
    try:
        sha = tomllib.loads((folder / "baseline.toml").read_text(encoding="utf-8")).get("sha256")
    except (OSError, tomllib.TOMLDecodeError):
        return None, set()
    names = set()
    for entry in folder.iterdir() if folder.is_dir() else ():
        try:
            given = tomllib.loads((entry / "point.toml").read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            continue
        if not given.get("stage"):
            names.add(entry.name)
    return sha, names


def choose(errand, configuration) -> None:
    """The serial of a configuration the runner numbers (doc:errand-file): the newest Run of its label (the latest
    written baseline.toml) whose recorded baseline is this one, when its points are the configuration's; else a new
    number by `serial_mode`. Sets `configuration.serial`, `serial_note` and `serial_lines` (what --plan and the run's
    start say)."""
    sha = baseline(errand, configuration)
    names = {p.name for p in sweep.points(errand, configuration)}
    label = configuration.label
    taken = sorted(serials_taken(errand, configuration))
    matching, bare, lines = [], [], []
    for number in taken:
        folder = run_folders(errand, dataclasses.replace(configuration, serial=number)).config
        recorded, points = _recorded(folder)
        if recorded is None:
            bare.append(f"{number:02d}_{label}")
        elif recorded == sha:
            matching.append(((folder / "baseline.toml").stat().st_mtime, number, points))
    if bare:
        lines.append(f"serial: {', '.join(bare)} {'has' if len(bare) == 1 else 'have'} no recorded baseline: "
                     f"heimdall records upgrade {errand.assignment} records them")
    if matching:
        _, number, points = max(matching)
        if points == names:
            configuration.serial = number
            configuration.serial_note = f"folder {number:02d}: made with this baseline"
            configuration.serial_lines = [*lines, f"serial: {number:02d}_{label} has this baseline: its complete points are skipped"]
            return
        new = _new_number(taken, configuration.serial_mode)
        lines.append(f"serial: {number:02d}_{label} has this baseline, with other points ({len(names - points)} more, "
                     f"{len(points - names)} fewer): a new serial, {new:02d}_{label}")
    else:
        new = _new_number(taken, configuration.serial_mode)
    configuration.serial = new
    configuration.serial_note = (f"folder {new:02d}: new, by {configuration.serial_mode}" if taken
                                 else f"folder {new:02d}: the first")
    configuration.serial_lines = lines


def _new_number(taken: list[int], mode: str) -> int:
    if mode == "occupy_first":
        return next(n for n in range(1, len(taken) + 2) if n not in taken)
    return max(taken, default=0) + 1


def changed_line(configuration, plans: list) -> str:
    """The points of the Run taken whose identity differs from what its config/ recorded: they run again in place, a
    pooled one relinked to its new entry (the old one kept), one of the Run's own overwritten. "" when none."""
    changed = []
    for plan in plans:
        try:
            given = tomllib.loads((plan.folders.config / plan.point.name / "point.toml").read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            continue
        if given.get("identity") != plan.identity:
            changed.append(plan)
    if not changed:
        return ""
    pooled = sum(1 for p in changed if p.library)
    return (f"{len(changed)} point(s) changed inside {plans[0].folders.record.name}: run again in place "
            f"({pooled} relinked, {len(changed) - pooled} overwritten)")
