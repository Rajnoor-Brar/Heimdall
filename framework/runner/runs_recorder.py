"""A run's registry entry kept as it goes (rank 1): `Recorder`, which writes it whole from the events, and `Tally`, its counts."""

from __future__ import annotations

import re
import threading
import time
from pathlib import Path

from .runs import _entry_dict, _write, folder
from .sweep import SHARDS


class Recorder:
    """A bus subscriber: the record folders a run wrote, each run's verdict and its points' counts (V202: done,
    failed, stopped, done with warnings), in memory, for its entry; and, while the run lives, its progress in the
    entry: the configuration points ended (done, failed, stopped or skipped) of those planned, and those running;
    at its drawing or its report, its `stage` and its latest `step` (`name`, `done`, `total`, `phase`), from the
    stage's step events (doc:events), both None once the stage ends. Only a sweep's configuration points count, not
    its pre, post or combined stages (their events carry `stage`).
    The entry is kept in memory and written at most every EVERY seconds, and at each run's start and end; the
    run's own finish writes the last state (`progress`)."""

    #: Seconds between two writes of the progress: the bus waits on a subscriber.
    EVERY = 2.0

    def __init__(self, run_id: str | None = None, configuration_serials: dict | None = None,
                 configuration_labels: dict | None = None):
        self.run_id = run_id
        self.configuration_serials = dict(configuration_serials or {})
        self.configuration_labels = dict(configuration_labels or {})
        self.configuration_tags: dict[str, str] = {}         # a configuration → its folder's tag (V223)
        self.configuration_folders: dict[str, str] = {}      # … and its Run's folder, as named
        self.parallelism: int | None = None                 # points at once, as the latest run began (not in an identity)
        self.point_cores = 0                                # the most cores a point of any run keeps busy
        self.records: list[str] = []
        self.verdicts: dict[str, str] = {}
        self.tally = Tally()
        self.totals: dict[str, int] = {}                    # a run (its sweep key) → its points planned
        self.planned: set[str] = set()                      # the runs whose total was given up front (plan)
        self.ended: set[tuple[str, str]] = set()            # (run, point) of the points ended
        self.active: set[tuple[str, str]] = set()           # … and of those running
        self.shard_totals: dict[str, int] = {}              # a run → its shards (design 22), when its points have any
        self.shards_ended: set[tuple[str, str]] = set()     # (run, shard) of the shards ended: within the points, not them
        self.stage: str | None = None                       # plotting, measuring or reporting, while a stage goes
        self.step: dict | None = None                       # … its latest step's count
        self._staged = False                                # a stage was heard: the entry says its stage (None after)
        self._written = 0.0                                 # when (time.monotonic)
        self._timer: threading.Timer | None = None
        self._closed = False
        self._lock = threading.Lock()

    def set_parallelism(self, count: int) -> None:
        """A live `--jobs`: the entry says it at once."""
        with self._lock:
            self.parallelism = count
        self._save(now=True)

    def plan(self, totals: dict[str, int]) -> None:
        """Each run's points planned, before the first starts (a sweep's key, "" for one run): the total is the
        whole command's from the start, not only of the runs begun so far."""
        with self._lock:
            self.totals.update(totals)
            self.planned.update(totals)
        self._save(now=True)

    def progress(self) -> dict:
        """The entry's progress fields: points ended, of the total (None until planned), and running now."""
        return {"points_completed": len(self.ended), "points_total": sum(self.totals.values()) if self.totals else None,
                "active_parallel_points": len(self.active),
                "points_failed": sum(len(r["failed"]) for r in self.tally.runs.values()),
                **({"shards_completed": len(self.shards_ended), "shards_total": sum(self.shard_totals.values())}
                   if self.shard_totals else {}),
                **({"parallelism": self.parallelism} if self.parallelism is not None else {}),
                **({"point_cores": self.point_cores} if self.point_cores else {}),
                "configuration_serials": self.configuration_serials,
                **({"configuration_tags": self.configuration_tags} if self.configuration_tags else {}),
                **({"configuration_folders": self.configuration_folders} if self.configuration_folders else {}),
                **({"records": list(self.records)} if self.records else {}),
                **({"stage": self.stage, "step": self.step} if self._staged else {})}

    def counts(self) -> dict:
        """Every run's points together: done, failed, stopped, and done with warnings."""
        runs = self.tally.runs.values()
        return {"done": sum(r["done"] for r in runs), "failed": sum(len(r["failed"]) for r in runs),
                "stopped": sum(r["stopped"] for r in runs), "warned": sum(len(r["warned"]) for r in runs)}

    def _save(self, now: bool = False) -> None:
        """The progress into the entry: at once (`now`), or once EVERY seconds have passed since the last write
        (a timer writes what is left meanwhile)."""
        if self.run_id is None:
            return
        with self._lock:
            if self._closed:
                return
            wait = self._written + self.EVERY - time.monotonic()
            if now or wait <= 0:
                self._write_locked()
            elif self._timer is None:
                self._timer = threading.Timer(wait, self._flush)
                self._timer.daemon = True
                self._timer.start()

    def _flush(self) -> None:
        with self._lock:
            self._timer = None
            if not self._closed:
                self._write_locked()

    def _write_locked(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        kept = _entry_dict(self.run_id)                     # read fresh: what another writer put there stays
        if kept is None:                                    # nothing recorded (a read-only root, pruned): no more writes
            self.run_id = None
            return
        kept.update(self.progress())
        _write(folder() / f"{self.run_id}.json", kept)
        self._written = time.monotonic()

    def close(self) -> dict:
        """No more writes of its own (the run's finish writes next): the last progress."""
        with self._lock:
            self._closed = True
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
        return self.progress()

    def _record_serial(self, event: dict) -> None:
        """A configuration's serial as the runner chose it (doc:errand-file): the event's `serial`, or (an older event's) the
        number its record folder begins with; its folder, the event's `folder` or its record's last part; and its
        folder's tag, when the run gave it one (V223)."""
        folder = str(event.get("folder") or Path(event.get("record") or "").name)
        match = re.match(r"^(\d+)_", folder)
        serial = event["serial"] if isinstance(event.get("serial"), int) else int(match.group(1)) if match else None
        key = event.get("run") or ""
        if key not in self.configuration_serials:
            key = next((name for name, label in sorted(self.configuration_labels.items(),
                                                       key=lambda item: len(item[1]), reverse=True)
                        if folder == label or folder.endswith(f"_{label}")), "")
        if key and serial is not None:
            self.configuration_serials[key] = serial
        if key and folder:
            self.configuration_folders[key] = folder
        if key and event.get("tag"):
            self.configuration_tags[key] = str(event["tag"])

    def event(self, event: dict) -> None:
        self.tally.event(event)
        kind, state, key = event.get("k"), event.get("state"), event.get("run") or ""
        if kind == "point" and event.get("point") and not event.get("stage"):       # a configuration point
            point = (key, event["point"])
            with self._lock:                                # the timer's write reads them
                shard = f"/{SHARDS}/" in event["point"]       # a shard runs as a point, and ends within its point
                if point in self.ended or point in self.shards_ended \
                        or state not in ("started", "done", "failed", "stopped", "skipped", "requeued"):
                    return
                if state == "requeued":                     # V484: running no more, not ended
                    self.active.discard(point)
                elif state == "started":
                    self.active.add(point)
                else:
                    self.active.discard(point)
                    (self.shards_ended if shard else self.ended).add(point)
            self._save()
        elif kind == "run" and state == "started":
            if event.get("record") and event["record"] not in self.records:
                self.records.append(event["record"])
            for path in event.get("library") or []:          # a `fill_only` run's records are its library entries
                if path not in self.records:
                    self.records.append(path)
            with self._lock:
                if key not in self.planned or self.totals.get(key):     # planned again at its turn: its own count
                    self.totals[key] = int(event.get("points", 0))
                if event.get("shards"):
                    self.shard_totals[key] = int(event["shards"])
                self._record_serial(event)
                if isinstance(event.get("parallelism"), int):
                    self.parallelism = event["parallelism"]
                if isinstance(event.get("cores"), int):
                    self.point_cores = max(self.point_cores, event["cores"])
            self._save(now=True)
        elif kind == "run" and state == "finished":
            self.verdicts[key] = event.get("verdict", "")
            self._save(now=True)
        elif kind == "step":
            name = event.get("name") or ""
            with self._lock:
                self._staged = True
                if not name and state == "ended":            # the stage ends
                    self.stage, self.step, moved = None, None, True
                else:
                    moved = self.stage != event.get("stage") or state != "counted"
                    self.stage = event.get("stage")
                    last = self.step if self.step and self.step["name"] == name else {}
                    phase = (event.get("extra") or {}).get("phase", last.get("phase") if state == "counted" else None)
                    self.step = {"name": name, "done": event.get("done", last.get("done", 0)),
                                 "total": event.get("total", last.get("total")), "phase": phase}
            self._save(now=moved)


class Tally:
    """A bus subscriber (V200): per run (a sweep's `run` key, "" for one run), its points done, failed and stopped,
    those that ended with a warning or an error said, and each failed point's cause, for the run's verdict."""

    def __init__(self):
        self.runs: dict[str, dict] = {}

    def _run(self, key: str) -> dict:
        return self.runs.setdefault(key, {"done": 0, "failed": [], "stopped": 0, "warned": set(), "said": set()})

    def event(self, event: dict) -> None:
        kind, point, key = event.get("k"), event.get("point", ""), event.get("run") or ""
        if kind == "log" and point and event.get("level") in ("warn", "warning", "error"):
            self._run(key)["said"].add(point)
        elif kind == "point" and event.get("state") in ("done", "failed", "stopped"):
            tally = self._run(key)
            if event["state"] == "done":
                tally["done"] += 1
                if point in tally["said"]:
                    tally["warned"].add(point)
            elif event["state"] == "stopped":
                tally["stopped"] += 1
            else:
                tally["failed"].append((point, event.get("cause", ""), event.get("msg", "")))
            tally["said"].discard(point)

    def warned(self, key: str = "") -> int:
        return len(self._run(key)["warned"])

    def stopped(self, key: str = "") -> int:
        """The points stopped (a force pause's discarded ones)."""
        return self._run(key)["stopped"]

    def failures(self, key: str = "") -> list[str]:
        """The failed points, a line each: its name, the tool blamed, the message's first line."""
        rows = self._run(key)["failed"]
        width = max((len(name) for name, _, _ in rows), default=0)
        return [f"   {name:{width}s}  {f'[{cause}] ' if cause else ''}{(message.strip().splitlines() or [''])[0][:160]}"
                for name, cause, message in rows]
