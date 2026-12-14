"""A launch read (design 29 P3.1; rank 4): what `heimdall runs -w` shows, from the state files alone, never a history.

Each `read()`: the launch's record (`launch.json` under a Slurm launch's `jobs.toml`, launch.recorded), each job's
`jobs/<id>/state.json` read again only when a `stat` says it changed, and the points' markers. From them:

* **jobs:** each with its state file's age (its heartbeat's); one `running` whose heartbeat is older than `[runs]
  lost_after` (180 s) and whose process is not known alive is **lost**, its points with it. Alive is asked at most once
  a minute a job (`alive`: on its own host, `kill -0` of its pid; elsewhere unknown, so lost by its silence alone);
* **running points:** the jobs' lines (not lost), each **stalled** when its `live.json` was not rewritten for
  `stalled_after` intervals of `live_every` (a tool gone quiet) while its job lives;
* **ended points:** by verdict (done, failed, stopped), the jobs' together; a failed one's reason, the last line of
  its `attempts.jsonl`, read once;
* **totals:** points complete (their markers) of those of the launch (to run, and complete at launch); events: the
  complete units' (each its events as the launch recorded) and the running ones' counts; the rate, the running
  points' summed (each its writer's, by its own clock); the time left, the events left at that rate."""

from __future__ import annotations

import json
import os
import socket
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import job_state, launch
from .fileio import epoch

#: How often a silent job's process is asked after, at most.
ASK_EVERY = 60.0
#: A job's states that name it, with its log's last line.
TROUBLE = ("lost", "failed", "unheard")


@dataclass
class JobSeen:
    id: str
    record: dict
    age: float | None = None                      # seconds since its heartbeat
    lost: bool = False
    last: str = ""                                # its log's last line, when it is in trouble

    @property
    def state(self) -> str:
        state = self.record.get("state") or "?"
        return "lost" if self.lost else "failed" if state == "ended" and not self.record.get("verdict") else state

    @property
    def trouble(self) -> bool:
        return self.state in TROUBLE


@dataclass
class PointSeen:
    point: str
    job: str
    since: str = ""
    tool: str | None = None
    phase: str | None = None
    done: int | None = None
    total: int | None = None
    rate: float | None = None
    eta: float | None = None
    stalled: bool = False


@dataclass
class Seen:
    record: dict
    jobs: list[JobSeen] = field(default_factory=list)
    running: list[PointSeen] = field(default_factory=list)
    ended: dict[str, list[str]] = field(default_factory=dict)      # verdict → points
    reasons: dict[str, str] = field(default_factory=dict)          # a failed point → why
    points: int = 0
    points_total: int = 0
    events: int = 0
    events_total: int = 0
    rate: float = 0.0

    @property
    def eta(self) -> float | None:
        return (self.events_total - self.events) / self.rate if self.rate > 0 and self.events_total else None

    @property
    def lost(self) -> list[str]:
        return [job.id for job in self.jobs if job.lost]

    @property
    def troubles(self) -> list[str]:
        """'workers-4-102_16 lost on n118: slurmstepd: … CANCELLED … DUE TO TIME LIMIT', a line a job in trouble."""
        return [f"{job.id} {job.state}" + (f" on {job.record['host']}" if job.record.get("host") else "")
                + (f": {job.last}" if job.last else "") for job in self.jobs if job.trouble]


def alive(record: dict) -> bool | None:
    """A job's process alive: True or False on its own host (`kill -0`), None elsewhere (unknown)."""
    if record.get("host") != socket.gethostname() or not isinstance(record.get("pid"), int):
        return None
    try:
        os.kill(record["pid"], 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class Reader:
    """A launch's folder read again and again at a fixed cost: what changed is read, what did not is kept."""

    def __init__(self, folder: Path, *, ask=alive, clock=time.time, settings: dict | None = None):
        self.folder, self.run = Path(folder), Path(folder).parent.parent
        self.ask, self.clock = ask, clock
        self.settings = settings or launch.runs_settings()
        self._jobs: dict[Path, tuple[tuple, dict]] = {}          # state.json → (its stat, its record)
        self._asked: dict[str, tuple[float, bool | None]] = {}   # job → (when asked, what was said)
        self._reasons: dict[str, str] = {}
        self._record: tuple[tuple, dict] | None = None
        self._lasts: dict[Path, tuple[tuple, str]] = {}          # a log → (its stat, its last line)

    def _launch(self) -> dict:
        stats = tuple(_stat(self.folder / name) for name in (launch.LAUNCH, launch.SLURM))
        if self._record is None or self._record[0] != stats:
            self._record = (stats, launch.recorded(self.folder))
        return self._record[1]

    def _job(self, path: Path) -> dict:
        stat = _stat(path)
        if path not in self._jobs or self._jobs[path][0] != stat:
            self._jobs[path] = (stat, job_state.read(path))
        return self._jobs[path][1]

    def _alive(self, record: dict) -> bool | None:
        job, now = record.get("job", ""), self.clock()
        if job not in self._asked or now - self._asked[job][0] >= ASK_EVERY:
            self._asked[job] = (now, self.ask(record))
        return self._asked[job][1]

    def _reason(self, point: str) -> str:
        if point not in self._reasons:
            last = {}
            try:
                lines = (self.run / "points" / point / "attempts.jsonl").read_text(encoding="utf-8").splitlines()
                last = json.loads(lines[-1]) if lines else {}
            except (OSError, ValueError):
                pass
            said = " ".join(str(last.get(k)) for k in ("blamed", "cause") if last.get(k))
            self._reasons[point] = ": ".join(p for p in (said, str(last.get("message") or "")) if p)
        return self._reasons[point]

    def _last(self, job: str) -> str:
        path = self.folder / "logs" / f"{job}.log"
        stat = _stat(path)
        if path not in self._lasts or self._lasts[path][0] != stat:
            self._lasts[path] = (stat, last_line(path))
        return self._lasts[path][1]

    def _unheard(self, record: dict, heard: set[str], now: float) -> list[JobSeen]:
        """The launch's logs of jobs that never wrote a state, quiet past `lost_after`: each a job unheard."""
        labels = tuple(f"{label}-" for jobs in (record.get("expected") or {}).values() for label in jobs)
        out = []
        for log in sorted((self.folder / "logs").glob("*.log")) if labels else []:
            stat = _stat(log)
            if log.stem in heard or not log.stem.startswith(labels) or not stat or \
                    now - stat[0] / 1e9 <= self.settings["lost_after"]:
                continue
            out.append(JobSeen(log.stem, {"job": log.stem, "state": "unheard"}, age=now - stat[0] / 1e9))
        return out

    def read(self) -> Seen:
        now, record = self.clock(), self._launch()
        seen = Seen(record)
        seen.ended = {"done": [], "failed": [], "stopped": []}
        for path in sorted((self.folder / job_state.JOBS).glob(f"*/{job_state.STATE}")):
            state = self._job(path)
            if not state:
                continue
            job = JobSeen(state.get("job") or path.parent.name, state)
            if state.get("heartbeat"):
                job.age = max(0.0, now - epoch(state["heartbeat"]))
            job.lost = (state.get("state") == "running" and job.age is not None
                        and job.age > self.settings["lost_after"] and self._alive(state) is not True)
            seen.jobs.append(job)
            for verdict in ("done", "failed", "stopped"):
                for point in state.get(verdict) or []:
                    if point not in seen.ended[verdict]:
                        seen.ended[verdict].append(point)
            if job.lost or state.get("state") != "running":
                continue
            for line in state.get("running") or []:
                point = PointSeen(line.get("point", ""), job.id, line.get("since", ""),
                                  **{k: line.get(k) for k in ("tool", "phase", "done", "total", "rate", "eta")})
                written = _stat(self.run / "points" / point.point / "live.json")
                point.stalled = bool(written) and now - written[0] / 1e9 > \
                    self.settings["stalled_after"] * self.settings["live_every"]
                seen.running.append(point)
        seen.jobs += self._unheard(record, {job.id for job in seen.jobs}, now)
        for job in seen.jobs:
            if job.trouble:
                job.last = self._last(job.id)
        done = set(seen.ended["done"])
        for verdict, points in seen.ended.items():            # a point failed in one job and done in another: done
            if verdict != "done":
                seen.ended[verdict] = [p for p in points if p not in done]
        seen.reasons = {point: self._reason(point) for point in seen.ended["failed"]}
        every = list(dict.fromkeys([*(record.get("points") or []), *(record.get("complete") or [])]))
        seen.points_total = len(every)
        seen.points = sum(_complete(self.run, point) for point in every)
        units, spares = record.get("units") or {}, set(record.get("spares") or [])
        counting = {r.point: r for r in seen.running if r.done is not None}
        seen.events_total = sum(int(n) for unit, n in units.items() if unit not in spares)
        seen.events = min(seen.events_total, sum(int(n) for unit, n in units.items() if unit not in spares and
                                                 _complete(self.run, unit)) +
                          sum(r.done for unit, r in counting.items() if unit in units and not _complete(self.run, unit)))
        seen.rate = sum(r.rate or 0.0 for r in counting.values())
        return seen


def _stat(path: Path) -> tuple:
    try:
        st = path.stat()
    except OSError:
        return ()
    return (st.st_mtime_ns, st.st_size)


def last_line(path: Path, size: int = 4096) -> str:
    """A file's last line that says something (its last `size` bytes read); '' when it has none."""
    try:
        with open(path, "rb") as handle:
            handle.seek(max(0, handle.seek(0, os.SEEK_END) - size))
            text = handle.read().decode("utf-8", errors="replace")
    except OSError:
        return ""
    return next((line.strip() for line in reversed(text.splitlines()) if line.strip()), "")


def _complete(run: Path, unit: str) -> bool:
    """A unit's marker (through a library link): any marker counts, as a submission's progress has it."""
    return (run / "points" / unit / ".complete").is_file()
