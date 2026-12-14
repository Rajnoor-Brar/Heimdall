"""`heimdall runs -w` on a launch (design 29 P3.2; rank 5): what launch_read reads, shown. Never a history: a watch begun
three hours in costs and shows what one begun at once does.

* **On a terminal**, a frame fitted to it, drawn again each read: the run's line (points, events, rate, time left, the
  jobs by state, Slurm's word), a line a job, the running points slowest first ("… and N more" past its height), the
  ended by verdict, each failure with its reason, each job in trouble (lost, failed, unheard) with its host and its
  log's last line.
* **Piped** (or `--plain`), what changed between two reads ("point a done (w-1_3)", "job w-1_4 lost on n118: …",
  "point b failed: pythia failed: exit 2"), and the run's line once a minute.
* **A point** (`runs -w <A>/<E>/<R>/<point>`): its `live.json` a line when it changes, its tools' logs followed, and its
  attempt's verdict when it ends.

It leaves when the launch's registry entry has ended, or with none when every job has ended and Slurm (on a Slurm
launch) has none of it left; Ctrl-C leaves it, the jobs going on."""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

from . import cluster_watch, launch, launch_read, runs
from .watch import _count, clock

#: How often a launch is read: locally, and over a shared filesystem (Slurm's).
POLL = {"local": 2.0, "slurm": 5.0}
#: How often Slurm is asked for its word, at most.
SLURM_EVERY = 60.0


def run_line(seen: launch_read.Seen, said: str = "") -> str:
    """'3/6 points · 250/600 events · 3/s · ETA 01:56 · jobs: 1 running, 1 lost · Slurm: 8 RUNNING'."""
    parts = [f"{seen.points}/{seen.points_total} points"]
    if seen.events_total:
        parts.append(f"{_count(seen.events)}/{_count(seen.events_total)} events")
    if seen.rate > 0:
        parts.append(f"{seen.rate:.3g}/s")
    if seen.eta is not None:
        parts.append(f"ETA {clock(seen.eta)}")
    states: dict[str, int] = {}
    for job in seen.jobs:
        states[job.state] = states.get(job.state, 0) + 1
    if states:
        parts.append("jobs: " + ", ".join(f"{n} {state}" for state, n in states.items()))
    return " · ".join(parts + ([said] if said else []))


def job_line(job: launch_read.JobSeen) -> str:
    record = job.record
    counts = ", ".join(f"{len(record.get(k) or [])} {k}" for k in ("done", "failed", "stopped") if record.get(k))
    running = len(record.get("running") or [])
    beat = f"heard {clock(job.age)} ago" if job.age is not None else "not heard"
    tail = record.get("verdict") if job.state == "ended" and record.get("verdict") else beat
    return f"  {job.id}  {job.state}" + (f" · {running} running" if running and not job.lost else "") + \
        (f" · {counts}" if counts else "") + f" · {tail}"


def point_line(point: launch_read.PointSeen) -> str:
    count = (f"{_count(point.done)}/{_count(point.total)}" + (f" {point.rate:.3g}/s" if point.rate else "")
             + (f" ETA {clock(point.eta)}" if point.eta is not None else "")) if point.done is not None \
        else (point.phase or "starting")
    return f"    {point.point}  {point.job}  " + " ".join(p for p in (point.tool or "", count) if p) + \
        ("  STALLED" if point.stalled else "")


def _slowest(running: list) -> list:
    """The running points slowest first: the most time left; those with none (a phase alone) after."""
    return sorted(running, key=lambda r: (r.eta is None, -(r.eta or 0.0)))


def frame(seen: launch_read.Seen, said: str = "", height: int = 24, width: int = 80) -> list[str]:
    """The terminal's frame, fitted to `height` lines of `width`."""
    head = [run_line(seen, said), *(job_line(job) for job in seen.jobs)]
    tail = [f"  job {line}" for line in seen.troubles]
    for verdict in ("done", "failed", "stopped"):
        points = seen.ended.get(verdict) or []
        if not points:
            continue
        if verdict == "failed":
            tail += [f"  failed: {p}" + (f" ({seen.reasons[p]})" if seen.reasons.get(p) else "") for p in points]
        else:
            shown = ", ".join(points[:8]) + (f", … ({len(points)})" if len(points) > 8 else "")
            tail.append(f"  {verdict}: {shown}")
    running = _slowest(seen.running)
    room = max(1, height - len(head) - len(tail) - 1)
    body = [point_line(r) for r in running[:room]]
    if len(running) > room:
        body[-1:] = [f"    … and {len(running) - room + 1} more"]
    lines = [*head, *(["  running:"] + body if body else []), *tail]
    return [line if len(line) <= width else line[:width - 1] + "…" for line in lines]


def changes(before: launch_read.Seen | None, after: launch_read.Seen) -> list[str]:
    """What changed between two reads, a line each."""
    out = []
    jobs_before = {job.id: job for job in (before.jobs if before else [])}
    for job in after.jobs:
        was = jobs_before.get(job.id)
        if was is None or was.state != job.state:
            word = "started" if was is None and job.state == "running" else job.state
            out.append(f"job {job.id} {word}" + (f": {job.record.get('verdict')}" if job.state == "ended"
                                                 and job.record.get("verdict") else "")
                       + (f"{' on ' + job.record['host'] if job.record.get('host') else ''}"
                          f"{': ' + job.last if job.last else ''}" if job.trouble else ""))
    by = {p: job.id for job in after.jobs for k in ("done", "failed", "stopped") for p in job.record.get(k) or []}
    for verdict in ("done", "failed", "stopped"):
        old = set(before.ended.get(verdict) or []) if before else set()
        for point in after.ended.get(verdict) or []:
            if point not in old:
                reason = after.reasons.get(point) if verdict == "failed" else ""
                out.append(f"point {point} {verdict}" + (f" ({by[point]})" if point in by else "")
                           + (f": {reason}" if reason else ""))
    stalled_before = {r.point for r in (before.running if before else []) if r.stalled}
    out += [f"point {r.point} stalled ({r.job}): its tools quiet" for r in after.running
            if r.stalled and r.point not in stalled_before]
    return out


def follow(folder: Path, entry_id: str | None = None, *, plain: bool = False, poll: float | None = None,
           every: float = 60.0, out=print, tty: bool | None = None, sleep=time.sleep, slurm=None) -> int:
    """A launch followed until it ends (the module's docstring)."""
    reader = launch_read.Reader(folder)
    scheduler = reader.read().record.get("scheduler") or "local"
    poll = poll if poll is not None else POLL.get(scheduler, 5.0)
    terminal = (sys.stdout.isatty() if tty is None else tty) and not plain
    slurm = slurm or cluster_watch.slurm_said
    said, going, asked = "", True, float("-inf")
    before, last = None, float("-inf")
    try:
        while True:
            seen = reader.read()
            if scheduler == "slurm" and time.monotonic() - asked >= SLURM_EVERY:
                asked = time.monotonic()
                said, going = slurm(folder)
            entry = runs.entry(entry_id) if entry_id else None
            ended = (entry is not None and entry.finished is not None) or (
                entry is None and seen.jobs and all(job.state != "running" for job in seen.jobs)
                and not (scheduler == "slurm" and going))
            if terminal:
                size = shutil.get_terminal_size((80, 24))
                out("\x1b[H\x1b[2J" + "\n".join(frame(seen, said, size.lines - 1, size.columns)))
            else:
                for line in changes(before, seen):
                    out(line)
                if time.monotonic() - last >= every and not ended:
                    last = time.monotonic()
                    out(run_line(seen, said))
            before = seen
            if ended:
                verdict = entry.verdict if entry is not None and entry.verdict else "ended"
                out(f"{verdict}: {run_line(seen, said)}")
                return 0
            sleep(poll)
    except KeyboardInterrupt:
        out("left it; its jobs go on (heimdall runs -w again follows them)")
        return 0


def point_named(ref: str) -> tuple[Path, str] | None:
    """`<A>/<E>/<R>/<point>` (a shard's `…/<point>/shards/<tag>`): the Run and the point, when the Run has it; else None."""
    from .record_snapshot import record_of
    parts = [p for p in ref.split("/") if p]
    if len(parts) < 4 or ref.startswith(("/", ".")):
        return None
    run = record_of("/".join(parts[:3]), need_snapshot=False)
    point = "/".join(parts[3:])
    if run is None or not ((run / "points" / point).is_dir() or (run / "logs" / point).is_dir()):
        return None
    return run, point


def follow_point(run: Path, point: str, *, poll: float = 1.0, out=print, sleep=time.sleep, limit: float | None = None) -> int:
    """One point followed: its live.json a line when it changes, its tools' logs as they grow, its attempt's verdict
    when it ends (its live.json gone, a new attempt recorded). `limit`: seconds before leaving (tests)."""
    live, logs, attempts = run / "points" / point / "live.json", run / "logs" / point, run / "points" / point / "attempts.jsonl"

    def count() -> int:
        try:
            return len(attempts.read_text(encoding="utf-8").splitlines())
        except OSError:
            return 0

    begun, offsets, said, started = count(), {}, "", time.monotonic()
    seen_live = False
    try:
        while True:
            try:
                now = json.loads(live.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                now = None
            if now is None and not seen_live and count() == begun and limit is None:
                out(f"{point} is not running" + (f"; its last attempt: {_last(attempts)}" if begun else ""))
                return 0
            if now:
                seen_live = True
                line = f"{point} · attempt {now.get('attempt')} · " + " ".join(str(p) for p in (
                    now.get("tool") or "", now.get("phase") or "",
                    f"{_count(now.get('done'))}/{_count(now.get('total'))}" if now.get("done") is not None else "",
                    f"{now['rate']:.3g}/s" if now.get("rate") else "",
                    f"ETA {clock(now['eta'])}" if now.get("eta") is not None else "") if p)
                if line != said:
                    said = line
                    out(line)
            for log in sorted(logs.glob("*.log")) if logs.is_dir() else []:
                try:
                    with open(log, encoding="utf-8", errors="replace") as handle:
                        handle.seek(offsets.get(log, 0))
                        text = handle.read()
                        offsets[log] = handle.tell()
                except OSError:
                    continue
                for text_line in text.splitlines():
                    out(f"  [{log.stem}] {text_line}")
            if now is None and count() > begun:
                last = json.loads(attempts.read_text(encoding="utf-8").splitlines()[-1])
                out(f"{point}: {last.get('verdict')}" + (f" ({last.get('blamed')}: {last.get('message')})"
                                                          if last.get("verdict") != "ok" and last.get("message") else ""))
                return 0
            if limit is not None and time.monotonic() - started > limit:
                return 0
            sleep(poll)
    except KeyboardInterrupt:
        return 0


def _last(attempts: Path) -> str:
    try:
        return str(json.loads(attempts.read_text(encoding="utf-8").splitlines()[-1]).get("verdict"))
    except (OSError, ValueError, IndexError):
        return "?"


def is_launch(folder: Path) -> bool:
    """A launch this view reads: a launch.json (an older submission has none, and keeps its own view)."""
    return (folder / launch.LAUNCH).is_file()
