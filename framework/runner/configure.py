"""A run's two phases (doc:run-flow): configuration, then execution. Configuration plans every configuration of the
command (`configure`), each refusal said before anything detaches, queues or runs; acceptance (`commit`) writes what
was configured: each Run's config/ (record.write_snapshot) and its entry in the registry, live or queued, before any
worker is spawned. `heimdall run` then executes, in this process or in a worker that takes the entry over.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from . import house, paths, record, runs, tools
from .errors import HeimdallError


@dataclass
class Configured:
    """One configuration of a command, configured: its key, its plan, the Run it goes into, the answer to a question
    configuration asked (None when none was), its run's id (given at acceptance) and what its entry says."""
    key: str
    planned: object                               # cli.Planned
    run: Path                                     # the Run's record folder
    answer: str | None = None
    id: str | None = None
    fields: dict = field(default_factory=dict)


def entry_fields(args, errand, keys: list[str], *, detached: bool, log: str | None,
                 configured: list[Configured] | None = None) -> dict:
    """A run's entry as it begins (runs.begin): what it runs, from where, its progress not yet counted; `configured`:
    the serials configuration chose and its Runs (`records`, whose config/ its worker executes)."""
    work = paths.find_work()
    chosen = {each.key: each for each in configured or ()}
    return {"config": str(errand.path), "run": errand.name, "configurations": keys, "argv": getattr(args, "argv", []),
            "configuration_serials": {key: chosen[key].planned.configuration.serial if key in chosen
                                      else errand.configurations[key].serial for key in keys},
            **({"records": [str(chosen[key].run) for key in keys if key in chosen]} if chosen else {}),
            "points_completed": 0, "points_total": None, "active_parallel_points": 0,
            "work": str(work) if work else None, "checkout": str(paths.heimdall_root()), "detached": detached, "log": log}


def configure(args, errand, keys: list[str], *, plan, say: bool = True) -> list[Configured]:
    """Every configuration of the command planned, in turn, before any executes: `plan(args, key, alone)` (cli's plan
    and its refusals; `alone`: the command's one configuration). A refusal in a sweep names its configuration. `say`:
    a `configuring <A>/<E> · <key>: N point(s) … T s` line each."""
    if len(keys) > 1 and getattr(args, "points", None):
        raise HeimdallError("--points picks points of one configuration, and this sweep runs several",
                            where=f"{errand.path}: [errand].sweep_runs",
                            hint=f"name it: heimdall {getattr(args, 'command', 'run')} {args.config} <configuration> --points …")
    out = []
    for key in keys:
        began = time.monotonic()
        try:
            planned = plan(args, key, len(keys) == 1)
        except HeimdallError as error:
            if len(keys) > 1:
                error.message = f"configuration '{key}': {error.message}"
            raise
        if say:
            print(f"configuring {errand.assignment}/{errand.name} · {key}: {len(planned.every)} point(s) … "
                  f"{time.monotonic() - began:.1f} s", flush=True)
            for line in planned.configuration.serial_lines:      # the Run its baseline chose (auto-serial)
                print(f"   {line}", flush=True)
        out.append(Configured(key, planned, tools.run_folders(planned.errand, planned.configuration).record))
    return out


def given_stages(planned) -> list:
    """The stages a Run's config/ records beside its points: (folder, plan) of pre, post and each combined group."""
    return [*((("pre", planned.pre),) if planned.pre is not None else ()),
            *((("post", planned.post),) if planned.post is not None else ()),
            *((group.point.name, group) for group in planned.combined)]


def commit(configured: list[Configured], fields: list[dict], *, write: bool = True) -> None:
    """Acceptance, before anything executes: each Run's config/ written as a run records it (`write`: False for a run
    whose stages leave it out, the points of a cluster job), then its entry begun with its `fields` (live, or queued with
    its queue's; one entry for every configuration when one is given), its id `Configured.id` or a new one. A read-only registry writes no entry: the id stands."""
    for each in configured:
        planned = each.planned
        if write and planned.every and planned.configuration.library != "only":
            record.write_snapshot(planned.errand, planned.configuration, planned.every, given_stages(planned))
            planned.written = True
    if len(fields) == 1 and len(configured) > 1:          # a sweep run in one process: one entry
        configured[0].id = configured[0].id or runs.new_id()
        for each in configured[1:]:
            each.id = configured[0].id
    for each, given in zip(configured, fields):
        each.id = each.id or runs.new_id()
        each.fields = given
        runs.begin(each.id, given)


def number_of(run_id: str | None) -> int | None:
    """A run's [N] in `heimdall runs`, None when it is not listed there."""
    listed = house.live_entries(runs.entries(), house.live_runs())
    return next((n for n, (entry, _) in enumerate(listed, 1) if entry.id == run_id), None)


def shown(run_id: str | None) -> str:
    number = number_of(run_id)
    return f"[{number}] {run_id}" if number else str(run_id)


def configured_line(each: Configured) -> str:
    """`configured: <A>/<E>/<R> (N to run, M complete) · [N] <id>`."""
    plans = each.planned.plans
    left = sum(not record.is_complete(p) for p in plans)
    errand = each.planned.errand
    return (f"configured: {errand.assignment}/{errand.name}/{each.run.name} ({left} to run, {len(plans) - left} complete)"
            f" · {shown(each.id)}")
