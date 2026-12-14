"""A Slurm submission looked at from its login node (rank 5; round 47, design 24): the submission a JOB or a Run names
(`heimdall runs JOB|<A>/<E>/<R>`, `-s`, `--sync`); a worker's own event file; a submission's progress; its watch."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import cluster, job_state, launch, launch_read, paths, record_snapshot, runs
from .errors import HeimdallError

#: A submission's folder of its workers' event files.
EVENTS = "events"


def submission_named(ref: str) -> tuple[Path, runs.RunEntry | None] | None:
    """The Slurm submission a Run names (round 47 P0): `<A>/<E>/<R>`, or a path into a Run, its latest submission and its
    registry entry (None when this machine's registry has none). None when `ref` is no Run's form: a job's, for run_ref."""
    if "/" not in ref:
        return None
    from .cluster import submissions_of
    run = record_snapshot.record_of(ref, need_snapshot=False)
    if run is None:
        if ref.count("/") < 2 and not ref.startswith(("/", ".")):
            return None                                     # a job's form (e.g. CONFIG/configuration): run_ref's to refuse
        raise HeimdallError(f"no Run {ref}", hint="a Run is <A>/<E>/<R>, as records/ holds it; a job is as heimdall runs lists it")
    folders = submissions_of(run)
    if not folders:
        raise HeimdallError(f"{run.relative_to(paths.records_root())} has no Slurm submission", where=str(run / launch.FOLDER),
                            hint="heimdall run CONFIG --with slurm submits one")
    entry = next((e for e in runs.entries() if e.cluster and e.submission == str(folders[-1])), None)
    return folders[-1], entry


def worker_log() -> Path | None:
    """A Slurm worker's run log (round 47 P1): `<submission>/events/<label>-<job>_<task>.jsonl`, beside its Slurm log
    (`logs/<label>-%A_%a.log`), named by the job and task Slurm gave it (by its pid outside Slurm). None for any other
    run, whose log is the Run's run.jsonl."""
    label, folder = os.environ.get(cluster.WORKER_VAR), os.environ.get(cluster.SUBMISSION_VAR)
    if not label or not folder:
        return None
    job, task = os.environ.get("SLURM_ARRAY_JOB_ID"), os.environ.get("SLURM_ARRAY_TASK_ID")
    name = f"{job}_{task}" if job and task else os.environ.get("SLURM_JOB_ID") or f"pid{os.getpid()}"
    return Path(folder) / EVENTS / f"{'worker' if label == '1' else label}-{name}.jsonl"


# ── a submission's progress (round 47 P2): its markers, and its workers' own event files ─────────────────────────

@dataclass
class Running:
    """A unit (a shard, or a point of no shards) a worker has started and not ended: its latest count, rate and phase."""
    unit: str
    worker: str                                # its event file's stem, `<label>-<job>_<task>`
    done: int | None = None
    total: int | None = None
    rate: float = 0.0
    phase: str = ""


@dataclass
class Progress:
    """A submission's progress: points complete by their markers (`cluster.counts`); with the units the submission
    recorded (its launch's `units`, each its events), shards complete by theirs and events done (a complete unit's
    whole, a running one's latest count); the rate, the running units' latest rates together; what each runs."""
    points: int
    points_total: int
    shards: int = 0
    shards_total: int = 0
    spares: int = 0                                  # spare shards (V596), beside shards_total: not needed to merge
    events: int = 0
    events_total: int = 0
    rate: float = 0.0
    running: list[Running] = field(default_factory=list)

    @property
    def eta(self) -> float | None:
        return (self.events_total - self.events) / self.rate if self.rate > 0 and self.events_total else None

    def said(self) -> str:
        """'0/4 points · 23/64 shards · 3.10M/40.0M events · 85/s · ETA 09:12:00 · 2 integrating'."""
        from .watch import _count, clock
        parts = [f"{self.points}/{self.points_total} points"]
        if self.shards_total:
            parts.append(f"{self.shards}/{self.shards_total} shards" + (f" (+{self.spares} spare)" if self.spares else ""))
        if self.events_total:
            parts.append(f"{_count(self.events)}/{_count(self.events_total)} events")
        if self.rate > 0:
            parts.append(f"{self.rate:.3g}/s")
        if self.eta is not None:
            parts.append(f"ETA {clock(self.eta)}")
        waiting = sum(1 for r in self.running if r.done is None)
        if waiting:
            parts.append(f"{waiting} {next(r.phase for r in self.running if r.done is None) or 'starting'}")
        return " · ".join(parts)


def unit_complete(run: Path, unit: str) -> bool:
    """A shard's marker, `points/<point>/shards/<tag>/.complete` (through a library link). Configuration records no
    shard's identity, so any marker counts; a whole point's is checked against its point.toml (`progress`)."""
    return (run / "points" / unit / ".complete").is_file()


def running_units(folder: Path) -> list[Running]:
    """The units running: a launch's from its jobs' state files (design 29 P3.1, launch_read); an older submission's,
    those its workers' event files say started and not ended, each with its latest progress or phase."""
    if (folder / job_state.JOBS).is_dir():
        return [Running(r.point, r.job, r.done, r.total, float(r.rate or 0.0), r.phase or "")
                for r in launch_read.Reader(folder).read().running]
    found: dict[str, Running] = {}
    for file in sorted((folder / EVENTS).glob("*.jsonl")) if (folder / EVENTS).is_dir() else []:
        try:
            lines = file.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            unit, kind = event.get("point") or "", event.get("k")
            if not unit:
                continue
            if kind == "point" and event.get("state") == "started":
                found[unit] = Running(unit, file.stem)
            elif kind == "point" and event.get("state") != "started":
                found.pop(unit, None)
            elif unit in found and kind == "progress" and isinstance(event.get("done"), int):
                seen = found[unit]
                if seen.done is None or event["done"] >= seen.done:
                    seen.done, seen.total = event["done"], event.get("total", seen.total)
                    seen.rate = float(event.get("rate") or seen.rate)
            elif unit in found and kind == "phase":
                found[unit].phase = event.get("phase") or ""
    return list(found.values())


def progress(folder: Path, running: bool = True) -> Progress:
    """A submission's progress (its folder, `<Run>/launches/<stamp>/`), from the record alone: no plan, no Slurm.
    `running` False: its markers alone, no event file read (`heimdall runs`' listing, for every submission listed)."""
    run = folder.parent.parent
    points, total = cluster.counts(folder)
    recorded = launch.recorded(folder)
    units, spares = recorded.get("units") or {}, set(recorded.get("spares") or [])
    seen = Progress(points, total)
    if not units:
        return seen
    given = cluster._given_points(run)                  # a whole point's marker holds its identity: of another, not complete
    complete = {unit for unit in units
                if (cluster.recorded_complete(run, unit, given[unit]) if unit in given else unit_complete(run, unit))}
    seen.running = [r for r in running_units(folder) if r.unit in units and r.unit not in complete] if running else []
    shards = [unit for unit in units if "/shards/" in unit]
    needed: dict[str, int] = {}                     # a point's shards it merges: with spares (V596), all but its spares
    done: dict[str, int] = {}
    for unit in shards:
        point = unit.split("/shards/")[0]
        needed[point] = needed.get(point, 0) + (unit not in spares)
        done[point] = done.get(point, 0) + (unit in complete)
    seen.shards, seen.shards_total = sum(min(done[p], needed[p]) for p in needed), len(shards) - len(spares)
    seen.spares = len(spares)
    seen.events_total = sum(int(n) for unit, n in units.items() if unit not in spares)
    seen.events = min(seen.events_total, sum(int(units[unit]) for unit in complete) + sum(r.done or 0 for r in seen.running))
    seen.rate = sum(r.rate for r in seen.running if r.done is not None)
    return seen


def progress_lines(folder: Path, out=print) -> None:
    """A submission's progress under its state (`heimdall runs JOB|<A>/<E>/<R>`): its totals, then each running unit by
    its worker, its count and rate, or its phase."""
    from .watch import _count
    seen = progress(folder)
    out(f"progress: {seen.said()}")
    for r in seen.running:
        count = (f"{_count(r.done)}/{_count(r.total)}" + (f" {r.rate:.3g}/s" if r.rate else "")) if r.done is not None \
            else (r.phase or "starting")
        out(f"  {r.worker}  {r.unit}  {count}")


# ── heimdall runs -w on a submission (round 47 P3) ─────────────────────────────────────────────────────────────

#: Slurm's words of a job that has not ended (squeue, sacct).
GOING = ("PENDING", "RUNNING", "CONFIGURING", "COMPLETING", "SUSPENDED", "REQUEUED", "RESIZING")


def slurm_said(folder: Path) -> tuple[str, bool]:
    """A submission's jobs as Slurm says (`cluster._states`, sacct under squeue): 'Slurm: 8 RUNNING, 2 PENDING', and
    whether any has not ended. ('', True) where neither command is (a client reading a synced Run)."""
    ids = list(launch.recorded(folder).get("jobs", {}).values())
    states = cluster._states(ids) if ids else {}
    if not states:
        return "", True
    words: dict[str, int] = {}
    for text in states.values():
        word = text.split()[0] if text else "?"
        words[word] = words.get(word, 0) + 1
    return "Slurm: " + ", ".join(f"{n} {w}" for w, n in sorted(words.items(), key=lambda x: -x[1])), \
        any(w in GOING for w in words)


def follow_submission(folder: Path, entry_id: str | None, *, plain: bool = False, poll: float = 0.5,
                      every: float = 60.0) -> int:
    """`heimdall runs -w JOB|<A>/<E>/<R>` on a Slurm submission, from its login node (or any machine sharing its
    file system): its workers' event files (`events/*.jsonl`, a file begun meanwhile too) into one view, each
    worker's run kept apart by its file's name and only the first one's title said; every `every` seconds a line of
    Slurm's word and the totals (`progress`). It leaves when the finish job has ended the entry (or, with no entry,
    when Slurm has no job of it left), with a last line; Ctrl-C leaves it running."""
    from .watch import show, view
    shown, told = view(plain), []
    offsets: dict[Path, int] = {}
    titled = False
    last = float("-inf")

    def header(prefix: str = "") -> bool:
        said, going = slurm_said(folder)
        shown.say(prefix + " · ".join(p for p in (said, f"progress: {progress(folder).said()}") if p))
        return going

    try:
        while True:
            for file in sorted((folder / EVENTS).glob("*.jsonl")) if (folder / EVENTS).is_dir() else []:
                try:
                    with open(file, encoding="utf-8") as handle:
                        handle.seek(offsets.get(file, 0))
                        chunk = handle.read()
                except OSError:
                    continue
                complete = chunk[:chunk.rfind("\n") + 1]
                offsets[file] = offsets.get(file, 0) + len(complete.encode("utf-8"))
                for line in complete.splitlines():
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    event["run"] = file.stem                    # a worker's run apart from the others'
                    if event.get("k") == "run" and event.get("state") == "started":
                        if titled:
                            event["title"] = event["header"] = ""
                        titled = True
                    show(shown, event, told)
            entry = runs.entry(entry_id) if entry_id else None
            if entry is not None and entry.finished is not None:
                header(f"ended: {entry.verdict or 'ended'} · ")
                return 0
            if time.monotonic() - last >= every:
                last = time.monotonic()
                if not header() and entry is None:
                    return 0
            time.sleep(poll)
    except KeyboardInterrupt:
        shown.say("left it; its jobs go on (heimdall runs -w again follows them)")
        return 0
    finally:
        shown.end()
