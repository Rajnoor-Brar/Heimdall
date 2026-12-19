"""How many workers a foreman has (rank 5, round 63 P0d; V663, L1 a, L2 a): fixed, each running one task at a time.

- **Direct:** `f00` has `[local] workers` workers: a number, or `"auto"` (the default), the largest P whose demand by
  the costliest point fits `[local] cores` (`auto_parallelism`, today's `execute.auto_parallelism`).
- **Slurm:** a foreman job of S CPUs has `slots(plans, S)` workers (today's `cluster.slots`); `[local]` is not read.

`[local]` is layered as `[slurm]` is (today's `cluster.settings`): machine.toml's, under the work dir's
`heimdall.toml`, under the errand file's, a configuration's, `-D`. Its keys are run.toml's `[local.*]`: `workers`,
`cores` (the first N usable cores, or a CPU list `"0-5"`, `"0,2,4-7"`; set as the overseer's affinity, so every process
it starts inherits it; it narrows a `taskset`, never widens it), `nice` (0–19, `os.nice` at the overseer's start).

Until round 65's switch an errand's or configuration's `parallelism` is read as `[local] workers`, with a Notice
`settings.renamed` (`notices`); both set is refused."""

from __future__ import annotations

import os

from core.primitives.errors import HeimdallError
from core.primitives.paths import machine_file, machine_settings, work_meta, work_root
from core.tools.tools_point import cores_parts, costliest, demand

DEFAULTS = {"workers": "auto", "cores": 0, "nice": 0}


# ── copied: today's cluster.slots and execute.auto_parallelism ────────────────────────────────────────────────

def slots(plans: list, size: int) -> int:
    """The shards a worker of `size` CPUs runs at once: the largest P whose demand, by the costliest, fits it; at least
    one (as parallelism = "auto" counts them in the worker, from $SLURM_CPUS_PER_TASK)."""
    best = 1
    for at in range(2, size + 1):
        if max((demand(p, at) for p in plans), default=at) > size:
            break
        best = at
    return best


def auto_parallelism(plans: list, usable: int) -> int:
    """`parallelism = "auto"` (V75): the largest P whose weighted demand, by the costliest point, fits the cores this
    process may use (site.usable_cores); at least one."""
    best = 1
    for at in range(2, usable + 1):
        if max((demand(p, at) for p in plans), default=at) > usable:
            break
        best = at
    return best


# ── [local] ───────────────────────────────────────────────────────────────────────────────────────────────

def _deep(base: dict, over: dict) -> dict:
    out = dict(base)
    for key, value in over.items():
        out[key] = _deep(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else value
    return out


def local(configuration) -> tuple[dict, list[dict]]:
    """`[local]` for this configuration, through its layers, checked; and the Notices to log (`parallelism` read as
    `workers`). Refused: both `parallelism` and `[local] workers` set."""
    machine = machine_settings().get("local", {})
    here = work_meta(work_root()).get("local", {})
    check(machine, f"{machine_file()}: [local]")
    check(here, f"{work_root() / 'heimdall.toml'}: [local]")
    given = dict(getattr(configuration, "local", {}) or {})
    check(given, "the errand's [local]")
    merged = _deep(_deep(_deep(DEFAULTS, machine), here), given)
    notices = []
    origin = (getattr(configuration, "origins", {}) or {}).get("parallelism", "default")
    if origin != "default":
        said = "auto" if configuration.parallelism_auto else configuration.parallelism
        if "workers" in given:
            raise HeimdallError(f"both parallelism = {said!r} ({origin}) and [local] workers = {given['workers']!r}",
                                where=f"{origin}.parallelism",
                                hint="parallelism is now [local] workers: keep [local] workers alone")
        merged["workers"] = said
        notices.append({"code": "settings.renamed",
                        "args": {"old": f"{origin}.parallelism", "new": "[local] workers", "value": str(said)}})
    return merged, notices


def check(table, where: str) -> None:
    if not isinstance(table, dict):
        raise HeimdallError(f"{where} is a table", where=where, hint='[local]\nworkers = "auto"')
    for key, value in table.items():
        if key not in DEFAULTS:
            from core.primitives.errors import did_you_mean
            raise HeimdallError(f"{where}: no '{key}' to set", where=where,
                                hint=did_you_mean(key, DEFAULTS) or f"[local] has {', '.join(DEFAULTS)}")
        if key == "workers" and not (value == "auto" or (_whole(value) and value >= 1)):
            raise HeimdallError(f"{where}: workers is a whole number of at least 1, or \"auto\"; got {value!r}",
                                where=where)
        if key == "nice" and not (_whole(value) and 0 <= value <= 19):
            raise HeimdallError(f"{where}: nice is a whole number 0–19; got {value!r}", where=where)
        if key == "cores":
            if not ((_whole(value) and value >= 0) or isinstance(value, str)):
                raise HeimdallError(f"{where}: cores is a number of cores, or a CPU list such as \"0-5\"; got "
                                    f"{value!r}", where=where)
            if isinstance(value, str):
                cpu_list(value, where)


def _whole(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def cpu_list(text: str, where: str = "[local] cores") -> list[int]:
    """`"0-5"`, `"0,2,4-7"` → the CPUs, in order, each once."""
    out: list[int] = []
    for part in text.split(","):
        part = part.strip()
        low, dash, high = part.partition("-")
        try:
            first, last = int(low), int(high) if dash else int(low)
        except ValueError:
            raise HeimdallError(f"{where}: {text!r} is not a CPU list", where=where,
                                hint='CPUs by number and range: "0-5", "0,2,4-7"') from None
        if first < 0 or last < first:
            raise HeimdallError(f"{where}: {part!r} is not a range of CPUs", where=where)
        out += [c for c in range(first, last + 1) if c not in out]
    return out


def cpus(given, usable: list[int] | None = None) -> list[int]:
    """The CPUs `[local] cores` names, within those this process may use (it narrows a `taskset`, never widens it):
    0, all; N, the first N; a list, those of it that are usable. Refused when none is."""
    usable = sorted(usable if usable is not None else os.sched_getaffinity(0))
    if given in (0, None, ""):
        return usable
    if _whole(given):
        return usable[:given]
    chosen = [c for c in cpu_list(given) if c in usable]
    if not chosen:
        raise HeimdallError(f"[local] cores = {given!r}: none of these CPUs is usable here ({_ranges(usable)})",
                            where="[local] cores", hint="name CPUs this process may run on (taskset narrows them)")
    return chosen


def _ranges(cpus_: list[int]) -> str:
    out, start = [], None
    for i, c in enumerate(cpus_):
        if start is None:
            start = c
        if i + 1 == len(cpus_) or cpus_[i + 1] != c + 1:
            out.append(f"{start}-{c}" if c != start else f"{c}")
            start = None
    return ",".join(out)


def direct(plans: list, settings: dict, usable: list[int] | None = None) -> tuple[int, str, list[int]]:
    """`f00`'s workers on a direct run: (the count, how it was found, its CPUs)."""
    chosen = cpus(settings.get("cores", 0), usable)
    given = settings.get("workers", "auto")
    if given != "auto":
        return int(given), f"[local] workers = {given}", chosen
    count = auto_parallelism(plans, len(chosen))
    return count, f"[local] workers = \"auto\": {said(plans, count)} ≤ {len(chosen)} cores", chosen


def said(plans: list, at: int) -> str:
    """The costliest point's demand at `at` at once, term by term: `5 + 3 = 8`."""
    plan = costliest(plans, at)
    if plan is None:
        return f"{at}"
    terms = [term.need(at) for term in cores_parts(plan)]
    return " + ".join(map(str, terms)) + (f" = {sum(terms)}" if len(terms) > 1 else "")


def slurm_workers(plans: list, sizes: list[int]) -> dict[int, int]:
    """A Slurm foreman job's workers, a size each: `slots(plans, S)`."""
    return {int(size): slots(plans, int(size)) for size in sizes}
