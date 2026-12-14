"""A job's present (design 29 P2.2; rank 3): `launches/<stamp>/jobs/<id>/state.json`, written by that job alone, whole
(by rename), at each change of its points and every `[runs] heartbeat` seconds (10), so a reader sees it is alive.

It holds who runs it (`job`, host, pid, `attempt`: one more than the file it found, so a Slurm requeue keeps the id and
raises it), the stages it runs, its `state` (`running`, then `ended` with its `verdict`), `heartbeat`, and its points:
`done`, `failed`, `stopped` (a stop, a requeue or a spare's end) and `skipped` (complete when reached) by name, and the
running ones a line each, from their `live.json`s' writers (point_live): the point, since, its slowest tool, phase,
count, total, rate and time left. A view: nothing decides from it alone; a point is complete by its marker.

At each heartbeat it heeds the job's asks (`launch.asks_of`: the run's in launch.json, its own in `ask.json`), as
their signals would be (Stopper.heed). It is a listener of the job's bus: what it holds comes from the `point` and `run` events, so the point workers know
nothing of it. `<id>`: `<label>-<job>_<task>` on Slurm (its event file's), the registry id locally (session)."""

from __future__ import annotations

import json
import os
import socket
import threading
from pathlib import Path

from . import launch, point_live
from .fileio import iso, write_atomic

JOBS = "jobs"
STATE = "state.json"
#: A point's ending states, and the list of the job's each goes in.
ENDED = {"done": "done", "failed": "failed", "stopped": "stopped", "requeued": "stopped", "spare": "stopped",
         "skipped": "skipped"}


def state_file(folder: Path, job: str) -> Path:
    return folder / JOBS / job / STATE


def read(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


class JobState:
    """One job's `state.json` (the module's docstring): `event` hears its bus, `close` writes its end."""

    def __init__(self, folder: Path, job: str, stages, every: float | None = None, *, stopper=None, say=None):
        self.path, self.folder, self.stopper, self.say = state_file(folder, job), folder, stopper, say
        self._seen: dict = {}                            # the asks heeded (Stopper.heed)
        self._unsaid: list[str] = []                     # those heeded at its start, said when its run starts
        self.every = every if every is not None else launch.runs_settings()["heartbeat"]
        self.record = {"job": job, "host": socket.gethostname(), "pid": os.getpid(),
                       "attempt": int(read(self.path).get("attempt") or 0) + 1, "stages": list(stages),
                       "state": "running", "started": iso(), "heartbeat": None, "verdict": None,
                       "done": [], "failed": [], "stopped": [], "skipped": []}
        self._running: dict[str, str] = {}               # a running point → when it started
        self._lock, self._ring = threading.Lock(), threading.Event()
        self._thread = threading.Thread(target=self._beat, name=f"heimdall-job-{job}", daemon=True)

    def start(self) -> JobState:
        if self.stopper is not None:                     # an ask made before it began (a pending Slurm task): at once
            self._unsaid = self.stopper.heed(launch.asks_of(self.folder, self.record["job"]), self._seen)
        self.write()
        self._thread.start()
        return self

    def event(self, event: dict) -> None:
        kind, state, point = event.get("k"), event.get("state"), event.get("point", "")
        if kind == "run" and state == "started" and self._unsaid and self.say is not None:
            self.say(f"asked: {', '.join(self._unsaid)} (heimdall runs)")     # heeded at its start, said once heard
            self._unsaid = []
        with self._lock:
            if kind == "point" and point:
                if state == "started":
                    self._running[point] = iso()
                elif state in ENDED:
                    self._running.pop(point, None)
                    if point not in self.record[ENDED[state]]:
                        self.record[ENDED[state]].append(point)
                else:
                    return
            elif kind == "run" and state == "finished":
                self.record["verdict"] = event.get("verdict")
            else:
                return
        self.write()

    def snapshot(self) -> dict:
        with self._lock:
            running = [{"point": name, "since": since, **_live(name)} for name, since in self._running.items()]
            return {**self.record, "heartbeat": iso(), "running": running}

    def write(self) -> None:
        try:
            write_atomic(self.path, json.dumps(self.snapshot(), default=str) + "\n")
        except OSError:                                  # a view: one that cannot be written is skipped, never fatal
            pass

    def _beat(self) -> None:
        while not self._ring.wait(self.every):
            self.heed()
            self.write()

    def heed(self) -> list[str]:
        """The launch's asks and this job's own, heeded (design 29 P5.1): at each heartbeat; each said once."""
        if self.stopper is None:
            return []
        heeded = self.stopper.heed(launch.asks_of(self.folder, self.record["job"]), self._seen)
        if heeded and self.say is not None:
            self.say(f"asked: {', '.join(heeded)} (heimdall runs)")
        return heeded

    def close(self, verdict: str | None = None) -> None:
        """The job ended: its last state written, `ended`, with its verdict (or the run's, heard)."""
        self._ring.set()
        if self._thread.is_alive() and self._thread is not threading.current_thread():
            self._thread.join(2.0)
        with self._lock:
            self.record["state"] = "ended"
            if verdict is not None:
                self.record["verdict"] = verdict
            self._running.clear()
        self.write()


def _live(name: str) -> dict:
    """A running point's line, from its live.json's writer in this process: {} before it has one."""
    found = point_live.now(name)
    return {k: found[k] for k in ("attempt", "tool", "phase", "done", "total", "rate", "eta") if k in found} if found else {}
