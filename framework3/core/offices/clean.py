"""`heimdall u-rec clean` (rank 4, round 64 P10b): what the runner made and no plan uses; today's `runner/house_clean.py`,
its clean part (copied, split; `runs --clean`'s part waits for round 65's registry), over the new records.

Changed from today's: a point's working folder is its one folder, `records/<A>/<E>/<R>/points/<p>/` (G14 a), so a
working folder no plan has is a record folder, removed only with `--records`; and `logs/` is no working folder but
the Run's account (`attempts.jsonl`, the logstreams, what `runs` lists it by), so clean never removes it, a Run's or
another configuration's. `.partial` leftovers, in `points/` and `results/`, and (with no config named) the prepare
caches no plan references go as today; results/ is never removed, only listed."""

from __future__ import annotations

import shutil
from pathlib import Path

from core.errand.sweep_sets import OLDER_DRAWINGS
from core.primitives.paths import cache_root, disk_size
from core.tools import tools_point
from core.tools.record import record_dir


def outs_stages(planned) -> list:
    return [s for p in planned for s in [*([p.pre] if p.pre else []), *p.every, *p.combined, *([p.post] if p.post else [])]]


#: Folders of a configuration's that are no point's: the stages, the pages, the submissions and launches, the plot stage's
#: failures (logs/plot/, V204).
KEEP_NAMES = {"plots", "pre", "post", "cluster", "launches", "compare", "plot"}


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
    """What `heimdall u-rec clean` removes, and the results it only lists: within each planned configuration's
    records/<A>/<E>/<R>/points/, only with `records`, the folders no plan has; `.partial` leftovers there and in
    results/<A>/<E>/<R>/. With `everything` (no config named: every config was planned): also the prepare caches of
    .cache/ (derived) no plan references. results/ is never removed, only listed. `report`: a progress.Reporter, its
    step `scan` counted by Run folder (a planned configuration's)."""
    remove: list[Path] = []
    kept: list[Path] = []
    stages = outs_stages(planned)
    ress = {s.res for s in stages}
    recs = {record_dir(s) for s in stages} | {s.out for s in stages}
    recs |= {s.folders.points / s.point.name for s in stages if s.library}      # a Run's link into the library
    if report is not None:
        report.step("scan", len(planned), "Run")
    for number, p in enumerate(planned, start=1):
        run_folders = tools_point.run_folders(p.errand, p.configuration)
        base_res, base_rec = run_folders.products, run_folders.points
        for folder in sorted(base_rec.iterdir()) if records and base_rec.is_dir() else ():
            if folder.is_dir() and folder not in recs and folder.name not in KEEP_NAMES:
                remove.append(folder)
        for folder in sorted(base_res.iterdir()) if base_res.is_dir() else ():
            if folder.is_dir() and folder not in ress and folder.name not in KEEP_NAMES:
                kept.append(folder)
        for root in (base_rec, run_folders.results):
            if root.is_dir():
                remove.extend(sorted(f for f in root.rglob("*.partial*") if f.is_file()))
        if report is not None:
            report.count("scan", number)
    if report is not None:
        report.end("scan")
    if everything:
        referenced: set[Path] = set()
        assignments: set[str] = set()
        for p in planned:
            assignments.add(p.errand.assignment)
            for stage in [*p.every, *p.combined, *([p.pre] if p.pre else []), *([p.post] if p.post else [])]:
                for step in stage.rendered.values():
                    if step.prepare_dir is not None:
                        referenced.add(step.prepare_dir)
        for assignment in sorted(assignments):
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
