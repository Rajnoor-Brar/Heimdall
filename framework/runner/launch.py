"""A launch (design 29 P2.1; rank 3): `records/<A>/<E>/<R>/launches/<stamp>/`, one a run of a Run, local or on Slurm.

Its `launch.json`, written by the launch alone (whole, by rename): the scheduler, the Run's config, configuration and
--set's, the phases and the jobs expected in each (`expected`), the units to run and each its events, the points complete at launch,
its spares, and the run's asks (`asks`, design 29 P5). A Slurm launch's own (its scripts, `jobs.toml`: the job ids, the
sbatch lines, the submission's state, its sync) lives beside it, as do its jobs' folders (`jobs/<id>/`, P2.2).

A run started inside a launch (a Slurm job, a phase the run manager starts) has the launch's folder in `HEIMDALL_LAUNCH`
and joins it; any other run begins its own. Before this, a Slurm submission's folder was `cluster/<stamp>/`, its
`jobs.toml` holding all of it: such folders are read as they are (`recorded`, `of_run`), never rewritten.

Each job's account is its `jobs/<id>/events.jsonl` (events.RunLog: every event of its run but a tool's lines), so
a launch's history is its jobs' (`events_of`), and a Run's runs are its launches (`accounts`); a Run's `run.jsonl` and
its `log/`, an older submission's `events/`, are read as they are. Only the `[run] log runs` latest local launches
are kept (`prune`); a Slurm launch is never removed here.

Here too the tree's intervals, machine.toml `[runs]` (`runs_settings`): a filesystem's speed is the machine's."""

from __future__ import annotations

import fcntl
import json
import os
import socket
import time
import tomllib
from datetime import datetime, timezone
from pathlib import Path

from . import paths
from .errors import HeimdallError, did_you_mean
from .fileio import write_atomic

FOLDER = "launches"
LAUNCH = "launch.json"
#: A Slurm launch's own record, and the folder an older Heimdall kept a submission in (with its record, all of it).
SLURM = "jobs.toml"
OLD_FOLDER = "cluster"
#: Held shared by each points job of a launch while it runs, exclusive by a finish before its first stage (design 29 P4.1).
POINTS_LOCK = "points.lock"
#: The launch a run is started inside: it joins it, begins none.
VAR = "HEIMDALL_LAUNCH"
FORMAT = 1
#: A job's account, beside its state.json (design 29, the gate's 5); an older submission's workers' were in events/.
EVENTS = "events.jsonl"
OLD_EVENTS = "events"


def base(run: Path) -> Path:
    return run / FOLDER


def stamped(run: Path) -> Path:
    """A new launch's folder (not made): its UTC time, a `-2` and so on after it when that one is taken."""
    now = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    target, n = base(run) / now, 1
    while target.exists():
        n += 1
        target = base(run) / f"{now}-{n}"
    return target


def write(folder: Path, record: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    write_atomic(folder / LAUNCH, json.dumps({"format": FORMAT, **record}, indent=1, default=str) + "\n")


def read(folder: Path) -> dict:
    """A launch's `launch.json`; {} when it has none (an older submission's, or one being written)."""
    try:
        return json.loads((folder / LAUNCH).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def recorded(folder: Path) -> dict:
    """What a launch recorded: its `jobs.toml` (a Slurm launch's; an older submission's whole record), under its
    `launch.json`. {} when neither reads."""
    try:
        slurm = tomllib.loads((folder / SLURM).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        slurm = {}
    return {**slurm, **read(folder)}


def of_run(run: Path, *, slurm: bool = False) -> list[Path]:
    """A Run's launches, oldest first by stamp: `launches/<stamp>/` with a launch.json, and an older Heimdall's
    `cluster/<stamp>/` with a jobs.toml. `slurm`: the Slurm ones alone (with a jobs.toml; a --plan's has none)."""
    found = list((run / OLD_FOLDER).glob(f"*/{SLURM}"))
    found += base(run).glob(f"*/{SLURM}" if slurm else f"*/{LAUNCH}")
    return sorted({p.parent for p in found}, key=lambda p: p.name)


def events_of(folder: Path) -> list[Path]:
    """A launch's accounts, a job's each, in the order its jobs began (their state.json's `started`); an older
    submission's workers' event files when it has none."""
    def began(path: Path) -> tuple:                      # a second's tie broken by the phases' order
        name = path.parent.name
        return (_state(path.parent).get("started") or "", 0 if name.startswith("pre-") else
                2 if name.startswith(("finish-", "sync-")) else 1, name)
    found = sorted(folder.glob(f"jobs/*/{EVENTS}"), key=began)
    return found or sorted((folder / OLD_EVENTS).glob("*.jsonl"))


def _state(job: Path) -> dict:
    try:
        return json.loads((job / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def accounts(run: Path) -> list[Path]:
    """A Run's launches whose jobs hold an account, oldest first: its runs, as `heimdall log --run N` counts them (an
    older Run's run.jsonl and log/ after them)."""
    return [folder for folder in of_run(run) if any(folder.glob(f"jobs/*/{EVENTS}"))]


def prune(run: Path, keep: int, now: float | None = None) -> list[Path]:
    """The Run's local launches but the latest `keep` removed, each whose jobs have all ended or gone silent past
    `[runs] lost_after` (a live one is kept); a Slurm launch is never removed. The launches removed."""
    import shutil
    now = time.time() if now is None else now
    local = [f for f in of_run(run) if read(f).get("scheduler") == "local" and not (f / SLURM).exists()]
    quiet = runs_settings()["lost_after"]
    gone = []
    for folder in local[:max(0, len(local) - keep)]:
        if any(_state(job).get("state") == "running" and now - (job / "state.json").stat().st_mtime < quiet
               for job in folder.glob("jobs/*") if (job / "state.json").is_file()):
            continue
        shutil.rmtree(folder, ignore_errors=True)
        gone.append(folder)
    return gone


#: A launch's phases, in their order, and the stages each runs (a Slurm launch's jobs: cluster.submit).
PHASES = {"pre": ("pre",), "points": ("points",), "finish": ("combine", "post", "stats", "plot", "report")}


def phases_of(stages) -> list[str]:
    """The phases that run `stages`, in their order."""
    return [phase for phase, its in PHASES.items() if set(its) & set(stages)]


#: An ask file of one job's, beside its state.json (design 29 P5.1); a run's asks are its launch.json's `asks`.
ASK = "ask.json"


def ask(folder: Path, kind: str, job: str | None = None, **fields) -> dict:
    """An ask written (`heimdall runs -s / --pause / --jobs`): a `stop` or `pause` counted up (its count, when, by
    whom), or a cap (`jobs`: `count`, `force`, when) given; the run's in launch.json, or one job's in its ask.json.
    Each job heeds them at its heartbeat (Stopper.heed); locally a signal rings at once besides. The asks after."""
    path = folder / "jobs" / job / ASK if job else folder / LAUNCH
    try:
        whole = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        whole = {}
    asks = dict(whole.get("asks") or {}) if not job else dict(whole)
    stamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    if kind == "jobs":
        asks["jobs"] = {"at": stamp, **fields}
    else:
        asks[kind] = {"count": int((asks.get(kind) or {}).get("count") or 0) + 1, "at": stamp, **fields}
    if job:
        path.parent.mkdir(parents=True, exist_ok=True)
        write_atomic(path, json.dumps(asks) + "\n")
    else:
        write(folder, {**{k: v for k, v in whole.items() if k != "format"}, "asks": asks})
    return asks


def asks_of(folder: Path, job: str) -> dict:
    """What a job is asked: the run's asks and its own, the larger count of each, the later cap."""
    run = read(folder).get("asks") or {}
    try:
        own = json.loads((folder / "jobs" / job / ASK).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        own = {}
    out = {}
    for kind in ("stop", "pause"):
        counts = [a for a in (run.get(kind), own.get(kind)) if a]
        if counts:
            out[kind] = max(counts, key=lambda a: int(a.get("count") or 0))
    caps = [a for a in (run.get("jobs"), own.get("jobs")) if a and a.get("at")]
    if caps:
        out["jobs"] = max(caps, key=lambda a: a["at"])
    return out


def of_entry(entry) -> Path | None:
    """A local run's launch, its registry entry's: the latest launch of its Run its manager began (`entry`), or that
    expects a job of its id."""
    for record in reversed(list(getattr(entry, "records", None) or [])):
        for folder in reversed(of_run(Path(record))):
            record = read(folder)
            if record.get("entry") == entry.id or any(entry.id in jobs for jobs in (record.get("expected") or {}).values()):
                return folder
    return None


def ring(pid, kind: str, **fields) -> None:
    """A local run asked (`stop`, `pause`, `jobs`): the ask written to its launch (its registry entry's, by its pid) for
    the jobs it runs, then its process signalled, the bell that rings at once (SIGINT, SIGUSR1, SIGUSR2)."""
    import signal
    from . import runs
    entry = next((e for e in runs.entries() if str(e.pid) == str(pid)), None)
    folder = of_entry(entry) if entry is not None else None
    if folder is not None:
        try:
            ask(folder, kind, by="heimdall runs", **fields)
        except OSError:
            pass                                         # the bell still rings: this process hears it
    os.kill(int(pid), {"stop": signal.SIGINT, "pause": signal.SIGUSR1, "jobs": signal.SIGUSR2}[kind])


def joined() -> Path | None:
    """The launch this process was started inside (`HEIMDALL_LAUNCH`), or None."""
    folder = os.environ.get(VAR)
    return Path(folder) if folder else None


def fields(planned, scheduler: str, phases: list[str], jobs: dict, *, units: list, todo: list, sets=(),
           rerun: bool = False, spares=()) -> dict:
    """A launch's record: what `launch.json` holds (the module's docstring). `jobs`: each phase's jobs expected, by
    their label (a Slurm array's, its tasks)."""
    from .paths import heimdall_root, work_root
    from .record import git_state, is_complete
    errand, configuration = planned.errand, planned.configuration
    return {"stamp": None, "scheduler": scheduler, "config": str(errand.path), "configuration": configuration.key,
            "sets": list(sets), "rerun": rerun, "work": str(work_root()), "heimdall": git_state(heimdall_root()),
            "host": socket.gethostname(), "pid": os.getpid(),
            "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "phases": list(phases), "expected": jobs, "points": [p.point.name for p in todo],
            "complete": [p.point.name for p in planned.every if is_complete(p)],
            "units": {u.point.name: int(u.events or 0) for u in units}, "spares": list(spares), "asks": {}}


def begin(run: Path, record: dict, folder: Path | None = None) -> Path:
    """A launch begun: its folder (`folder`, or a new one) and its `launch.json`."""
    folder = folder or stamped(run)
    write(folder, {**record, "stamp": folder.name})
    return folder


def note(folder: Path, **changed) -> None:
    """The launch's record with `changed` (a phase's start, an ask): by its one writer, the launch or its manager."""
    record = read(folder)
    if record:
        write(folder, {**record, **changed})


class PhaseLock:
    """A launch's `points.lock`: a points job holds it shared from its start; a finish takes it exclusive before its
    first stage, so it starts only once every points job of the launch has ended, however (the kernel frees a dead
    one's). One process running both lets its share go first. Its file is never removed: a lock, not a mark."""

    POLL = 1.0

    def __init__(self, folder: Path):
        self.path = folder / POINTS_LOCK
        self._handle = None
        self.held = ""                                   # "", "shared" or "exclusive"

    def _open(self):
        if self._handle is None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._handle = open(self.path, "a+", encoding="utf-8")
        return self._handle

    def points(self) -> None:
        """Held shared while this job runs points (a finish holding it makes a points job wait; none does in order)."""
        fcntl.flock(self._open(), fcntl.LOCK_SH)
        self.held = "shared"

    def finish(self, say=print, stopper=None) -> bool:
        """Held exclusive, waiting for the points jobs and saying so once; False when a stop ended the wait."""
        handle = self._open()
        if self.held == "shared":
            fcntl.flock(handle, fcntl.LOCK_UN)
            self.held = ""
        said = False
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.held = "exclusive"
                return True
            except BlockingIOError:
                if stopper is not None and stopper.halted:
                    return False
                if not said:
                    said = True
                    say("finish: waiting for this launch's points jobs to end (points.lock)")
                time.sleep(self.POLL)

    def release(self) -> None:
        if self._handle is not None:
            fcntl.flock(self._handle, fcntl.LOCK_UN)
            self._handle.close()
            self._handle, self.held = None, ""


# ── the tree's intervals: machine.toml [runs] (design 29) ──

#: machine.toml's [runs]: how a run's state files are kept and read here (design 29): a point's live.json
#: rewritten every `live_every` seconds, a job's state.json every `heartbeat`; a job silent `lost_after` seconds is asked after, and a
#: point's live.json `stalled_after` intervals old while its job lives is stalled. Its filesystem's speed decides.
RUNS_DEFAULTS = {"live_every": 5, "heartbeat": 10, "lost_after": 180, "stalled_after": 6}


def runs_settings() -> dict:
    """machine.toml's [runs] over RUNS_DEFAULTS, the machine's alone: each a number of seconds above 0, but
    `stalled_after`, a whole number of intervals, 1 or more."""
    given = paths.machine_settings().get("runs", {})
    where = f"{paths.machine_file()}: [runs]"
    if not isinstance(given, dict):
        raise HeimdallError(f"{where} is a table, [runs] live_every = 5", where=str(paths.machine_file()))
    for key, value in given.items():
        if key not in RUNS_DEFAULTS:
            raise HeimdallError(f"{where}: no '{key}' to set", where=str(paths.machine_file()),
                                hint=did_you_mean(key, RUNS_DEFAULTS) or f"it has {', '.join(RUNS_DEFAULTS)}")
        whole = key == "stalled_after"
        if isinstance(value, bool) or not isinstance(value, int if whole else (int, float)) or value < (1 if whole else 0) \
                or (not whole and value == 0):
            raise HeimdallError(f"{where}: {key} must be " + ("a whole number, 1 or more" if whole else
                                                              "a number of seconds above 0") + f", got {value!r}",
                                where=str(paths.machine_file()))
    return {**RUNS_DEFAULTS, **given}
