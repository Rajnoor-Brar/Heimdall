"""A Run's baseline (rank 3): what a configuration gives every point before a point's own values, so that two
runs of one configuration whose swept values alone differ are one Run.

* **The parts** (`baseline_parts`): each tool the chain can name (its tool, its executable's sha256, its base cards' text,
  its table as written), the fixed quantities' values, events, threads, the seed rule, the chain as written, `prelim`,
  `pre`, `post`, and the swept quantities' names. Not a swept value, nor what one writes; not `[plot]`, `[stats]`,
  `[report]`, a title, a tag, a description, the file's path or the work dir's.
* **The fingerprint** (`baseline`): the sha256 of the parts, as JSON with sorted keys.

Nothing here is a point's identity: `record.identity_parts` is apart, and no point reruns for a baseline.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json

from . import quantities as qmod
from .config import fragment_tags
from .errors import HeimdallError
from .tools import executable_of, folder_of, resolve, sha256_file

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
