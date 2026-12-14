"""`heimdall u-rec clean` (rank 5): what the runner made and no plan uses: old serials, stage folders, a product's `.partial`
leftover; it never deletes from results/ but that, and it refuses while a job is running. Also what `heimdall runs
--clean` selects of the runs registry (V485)."""

from __future__ import annotations

import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from . import runs, tools_point
from .paths import cache_root, disk_size, records_root
from .record import record_dir
from .sweep_sets import OLDER_DRAWINGS


# ── heimdall u-rec clean ──────────────────────────────────────────────────────────────────────────────────

def outs_stages(planned) -> list:
    return [s for p in planned for s in [*([p.pre] if p.pre else []), *p.every, *p.combined, *([p.post] if p.post else [])]]


def _stage_dirs(planned) -> tuple[set[Path], set[Path]]:
    outs, ress = set(), set()
    for p in planned:
        for stage in [*([p.pre] if p.pre else []), *p.every, *p.combined, *([p.post] if p.post else [])]:
            outs.add(stage.out)
            ress.add(stage.res)
    return outs, ress


#: Folders of a configuration's that are no point's: the stages, the pages, the submissions and launches, the plot stage's
#: failures (logs/plot/, V204).
KEEP_NAMES = {"plots", "pre", "post", "cluster", "launches", "compare", "plot"}


def older_serials(planned: list) -> list[Path]:
    """The Runs in records/ of a planned configuration's label that it does not plan into, its folder's name with
    another serial (tools_point.name_pattern): an older serial of a configuration the runner numbers
    (doc:errand-file), whose logs/ a whole clean keeps."""
    found = []
    for p in planned:
        if not p.configuration.serial_auto:
            continue
        here = tools_point.run_folders(p.errand, p.configuration).record
        numbered = tools_point.name_pattern(p.configuration)
        found += [f for f in sorted(here.parent.iterdir()) if f != here and f.is_dir() and numbered.fullmatch(f.name)] \
            if here.parent.is_dir() else []
    return list(dict.fromkeys(found))


def older_drawings(planned: list) -> list[Path]:
    """An older drawing's backend folders (before round 24 drew without them) in a planned configuration's results:
    plots/<set>/root/, mpl/ and yoda/, a compare figure's, and a set's statistics/<set>/figures/. Read by nothing;
    listed for the user to remove (results/ is never removed by clean)."""
    def folders_in(path: Path) -> list[Path]:
        return [d for d in sorted(path.iterdir()) if d.is_dir()] if path.is_dir() else []

    found: list[Path] = []
    for p in planned:
        folders = tools_point.run_folders(p.errand, p.configuration)
        homes = [*folders_in(folders.plots), *folders_in(folders.results.parent / "compare"),
                 *(d / "figures" for d in folders_in(folders.statistics))]
        found += [home / old for home in homes for old in OLDER_DRAWINGS if (home / old).is_dir()]
    return sorted(dict.fromkeys(found))


def clean_targets(planned: list, everything: bool, records: bool = False, report=None) -> tuple[list[Path], list[Path]]:
    """What `heimdall u-rec clean` removes, and the results it only lists, by lifecycle (V157): within each
    planned configuration's records/<A>/<E>/<R>/logs/ (ephemeral), the working folders no plan has, and `.partial`
    leftovers there and in results/<A>/<E>/<R>/. With `everything` (no config named: every config was planned):
    also the logs/ of an assignment's configuration folders no configuration has, and the prepare caches of
    .cache/ (derived) no plan references. A point's records (records/<A>/<E>/<R>/points/) only with `records`:
    those no plan has (never a configuration's cluster/ submissions). results/ is never removed, only
    listed. `report`: a progress.Reporter, its step `scan` counted by Run folder (a planned configuration's)."""
    remove: list[Path] = []
    kept: list[Path] = []
    outs, ress = _stage_dirs(planned)
    recs = {record_dir(s) for s in outs_stages(planned)}
    recs |= {s.folders.points / s.point.name for s in outs_stages(planned) if s.library}      # a Run's link into the library
    if report is not None:
        report.step("scan", len(planned), "Run")
    for number, p in enumerate(planned, start=1):
        run_folders = tools_point.run_folders(p.errand, p.configuration)
        base_out, base_res, base_rec = run_folders.logs, run_folders.products, run_folders.points
        for folder in sorted(base_out.iterdir()) if base_out.is_dir() else ():
            if folder.is_dir() and folder not in outs and folder.name not in KEEP_NAMES:
                remove.append(folder)
        for folder in sorted(base_rec.iterdir()) if records and base_rec.is_dir() else ():
            if folder.is_dir() and folder not in recs and folder.name not in KEEP_NAMES:
                remove.append(folder)
        for folder in sorted(base_res.iterdir()) if base_res.is_dir() else ():
            if folder.is_dir() and folder not in ress and folder.name not in KEEP_NAMES:
                kept.append(folder)
        for root in (base_out, run_folders.results):
            if root.is_dir():
                remove.extend(sorted(f for f in root.rglob("*.partial*") if f.is_file()))
        if report is not None:
            report.count("scan", number)
    if report is not None:
        report.end("scan")
    if everything:
        used_runs: dict[str, set[Path]] = {}
        referenced: set[Path] = set()
        for p in planned:
            used_runs.setdefault(p.errand.assignment, set()).add(tools_point.run_folders(p.errand, p.configuration).record)
            for stage in [*p.every, *p.combined, *([p.pre] if p.pre else []), *([p.post] if p.post else [])]:
                for step in stage.rendered.values():
                    if step.prepare_dir is not None:
                        referenced.add(step.prepare_dir)
        older = set(older_serials(planned))
        for assignment, used in used_runs.items():
            root = records_root() / assignment
            for run_folder in sorted(root.iterdir()) if root.is_dir() else ():
                if run_folder.name.startswith(".") or not run_folder.is_dir():
                    continue
                for cfg in sorted(run_folder.iterdir()):           # another configuration's: its working folders only
                    if cfg.is_dir() and cfg not in used and cfg not in older and (cfg / "logs").is_dir():
                        remove.append(cfg / "logs")
            cache = cache_root() / assignment
            for tool_dir in sorted(cache.iterdir()) if cache.is_dir() else ():
                if tool_dir.name in ("checks", "datasets", "plots") or not tool_dir.is_dir():   # plots/: the drawings' (V164)
                    continue
                for entry in sorted(tool_dir.iterdir()):
                    if entry.is_dir() and entry not in referenced:
                        remove.append(entry)
                        lock = entry.with_name(entry.name + ".lock")
                        if lock.exists():
                            remove.append(lock)
    return list(dict.fromkeys(remove)), kept


def remove(paths: list[Path]) -> int:
    """Deletes them (folders whole); returns the bytes freed."""
    freed = 0
    for path in paths:
        if path.is_symlink():                  # a Run's link into the points library: the link goes, never the entry
            path.unlink()
            continue
        freed += disk_size(path)
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
    return freed


# ── heimdall runs --clean ─────────────────────────────────────────────────────────────────────────────


#: The states of a run not over (V485): never cleaned, and a chain any of them names is kept.
GOING = frozenset({"live", "queued", "held", "paused", "unknown", "submitted", "on Slurm"})


@dataclass
class Chain:
    """A run's attempts (chain_of), for `heimdall runs --clean`: its id, its attempts with their files and states, the
    last end, and why it is kept (\"\" when it may go)."""
    id: str
    attempts: list
    last: float
    kept: str = ""

    @property
    def latest(self):
        """Its latest attempt: (path, entry, state)."""
        return self.attempts[-1]


def clean_selection(now: float | None = None, older_days: float | None = 1.0,
                    states: set | None = None) -> tuple[list[Chain], list[Chain]]:
    """`heimdall runs --clean` (V485): this user's chains whose every attempt ended (none live, queued, held or paused),
    whose last end is more than `older_days` ago (None: any age) and whose latest attempt is in `states` (None: any):
    (to remove, kept). A chain a live entry still names (its `queued_to`, `queue` or `dispatched_from`) is kept, with
    the reason: a waiter reads the run it waits for. A resumed pause is in its resumption's chain, so never alone."""
    now = time.time() if now is None else now
    edge = None if older_days is None else now - older_days * 86400
    where = runs.folder()
    if not where.is_dir():
        return [], []
    own = list(runs.owned(where.glob("*.json"), mine=True))
    found = [data for _, data in own]
    keys = runs.chain_keys(found)
    chains: dict[str, list] = {}
    for path, data in own:
        chains.setdefault(keys.get(data.id, data.id), []).append((path, data, runs.state_of(data)))
    going = [data for _, data, state in (a for c in chains.values() for a in c) if state.word in GOING]
    named: dict[str, str] = {}
    for data in going:
        for field_name, value in (("queued_to", data.queued_to), ("queue", data.queue_id),
                                  ("dispatched_from", data.queue.dispatched_from if data.queue else None)):
            if value:
                named.setdefault(value, f"{data.id} is live and names it ({field_name.replace('_', ' ')})")
    remove, kept = [], []
    for chain_id, attempts in chains.items():
        attempts.sort(key=lambda a: (a[1].started or 0, a[1].attempt or 0))
        last = max((a[1].finished or a[1].started or now) for a in attempts)
        chain = Chain(chain_id, attempts, last)
        if any(st.word in GOING for _, _, st in attempts):
            continue                                        # not ended: never a candidate, and not listed
        if edge is not None and last >= edge:
            continue
        if states and chain.latest[2].word not in states:
            continue
        reason = next((named[a[1].id] for a in attempts if a[1].id in named), "")
        if reason:
            chain.kept = reason
            kept.append(chain)
        else:
            remove.append(chain)
    order = lambda c: c.last
    return sorted(remove, key=order), sorted(kept, key=order)
