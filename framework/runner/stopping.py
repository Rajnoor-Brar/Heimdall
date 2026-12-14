"""A run's stop, and a point's own (rank 3, cut from execute): `Stopper`, set by the CLI's signal handlers and a job's
control file and read by execute's supervisor (its stop ladder, doc:failures); `PointStop`, one point's view of it,
which `heimdall runs --jobs JOB M --force` stops alone and puts back in the run's todo (V484); `prepare_lock`, a prepare cache entry's lock, whose wait a stop ends."""

from __future__ import annotations

import fcntl
import threading
import time
from contextlib import contextmanager
from pathlib import Path


class Stopper:
    """Set by the CLI's signal handlers; the supervisor turns it into the stop ladder. `hard` (a second
    Ctrl-C, V181): the tools are killed at once, not after the ladder's graces; the stop is still recorded.
    `pausing` (a `p`, SIGUSR1): no point, stage or run is begun any more, the running points run to their
    end; a second `p` is a force pause, `requested` and `hard` as a hard stop. `paused`: the run ends as a pause
    (a stop after it, a `q`, clears it)."""

    #: The most points at once a live `heimdall runs --jobs JOB M` may ask for (threads are made as points start).
    CEILING = 256

    def __init__(self):
        self.requested = False
        self.hard = False
        self.pausing = False
        self.paused = False
        self.parallelism: int | None = None         # a live `--jobs`: the points at once, over each configuration's own
        self.control = threading.Event()            # SIGUSR2: the control file is to be read (never in the handler itself)
        self.force = False                          # a `--jobs … --force`: run_points sheds the points over the cap, once
        self.rang = {"stop": 0, "pause": 0}         # the signals of each kind received …
        self.heard = {"stop": 0, "pause": 0}        # … and the stops and pauses applied, by a signal or an ask

    def bell(self, kind: str) -> bool:
        """A stop's or a pause's signal received: whether it is to be applied. An ask rings its signal after it is
        written (launch.ring), so a signal whose ask was heeded first is that ask's bell, not one more."""
        self.rang[kind] += 1
        if self.rang[kind] <= self.heard[kind]:
            return False
        self.heard[kind] = self.rang[kind]
        return True

    def heed(self, asks: dict, seen: dict) -> list[str]:
        """A launch's asks (design 29 P5.1: `stop`, `pause`, each with its `count`; `jobs`, a cap) applied as their
        signals would be, each new one once (counted with the signals: `heard`; `seen`, the cap's time already heeded,
        kept by the caller): a first stop is clean, a second hard; a first pause a pause, a second a force pause; a stop
        stays a stop. What was heeded, a word each."""
        heeded = []
        for kind in ("stop", "pause"):
            count = int((asks.get(kind) or {}).get("count") or 0)
            for n in range(self.heard[kind] + 1, count + 1):
                if kind == "stop":
                    self.hard, self.requested, self.paused = self.requested, True, False   # as catch_signals
                elif not (self.requested and not self.paused):
                    if self.pausing:
                        self.requested = self.hard = True
                    self.pausing = self.paused = True
                heeded.append(f"{kind} {n}")
            self.heard[kind] = max(count, self.heard[kind])
        jobs = asks.get("jobs") or {}
        if jobs.get("at") and jobs.get("at") != seen.get("jobs") and isinstance(jobs.get("count"), int):
            seen["jobs"] = jobs["at"]
            self.set_parallelism(jobs["count"])
            self.force = self.force or jobs.get("force") is True
            heeded.append(f"jobs {jobs['count']}")
        return heeded

    def track(self, state) -> None:
        """A running tool's state, for its point's progress: kept by a point's own stop (PointStop), not by the run's."""

    def cap(self, configured: int) -> int:
        """The points at once now: a live `--jobs` if one was given, else the configuration's."""
        return max(1, self.parallelism or configured)

    def set_parallelism(self, count: int) -> int | None:
        """A live cap (read at every dispatch: raising starts more points, lowering starts none until fewer run, and no
        running point is stopped); the one it replaces (None: the configuration's). `CEILING` at most."""
        before, self.parallelism = self.parallelism, max(1, min(int(count), self.CEILING))
        return before

    @property
    def halted(self) -> bool:
        """Nothing more is begun: a stop or a pause."""
        return self.requested or self.pausing


class PointStop:
    """One point's view of its run's Stopper (V484): the run's every field, and `shed`, a stop of this point alone (a
    `--jobs … --force` that puts it back in the run's todo). Its tools' states give its progress. `spare` (V596): a
    shard whose point was merged without it, set by its run or found by `unwanted` (quorum.unwanted), stops it too."""

    OWN = ("run", "shed", "states", "spare", "unwanted")

    def __init__(self, run: Stopper, unwanted=None):
        object.__setattr__(self, "run", run)
        object.__setattr__(self, "shed", False)
        object.__setattr__(self, "states", [])
        object.__setattr__(self, "spare", False)
        object.__setattr__(self, "unwanted", unwanted)

    def __getattr__(self, name):
        return getattr(self.run, name)

    def __setattr__(self, name, value):            # a stop, a pause, a cap: the run's own (only `shed` is the point's)
        if name in self.OWN:
            object.__setattr__(self, name, value)
        else:
            setattr(self.run, name, value)

    @property
    def spared(self) -> bool:
        """Stopped as a spare: its point was merged without it (V596)."""
        if not self.spare and self.unwanted is not None and self.unwanted():
            self.spare = True
        return self.spare

    @property
    def requested(self) -> bool:
        return self.run.requested or self.shed or self.spared

    @property
    def halted(self) -> bool:
        return self.run.halted or self.shed or self.spared

    @property
    def requeued(self) -> bool:
        """Stopped by its shed alone: the run goes on, and so will it."""
        return self.shed and not self.run.requested

    def track(self, state) -> None:
        self.states.append(state)

    def progress(self) -> float:
        """Its tools' largest done/total; 0 in a prepare step, or before a tool says a total (V484)."""
        return max((s.done / s.total for s in self.states if s.total and s.done is not None), default=0.0)


#: A point a `--jobs … --force` stopped: its message, and its attempt's cause (V484).
REQUEUED = "requeued by heimdall runs --jobs … --force: it runs again from its start"


def cause_of(stopper, blamed: str) -> str:
    """A point's cause: `spare` when its point was merged without it (V596), `requeued` when its own shed stopped it
    (the run goes on), else the tool blamed."""
    if getattr(stopper, "spare", False) is True:
        return "spare"
    return "requeued" if getattr(stopper, "requeued", False) else blamed


_PREPARE_LOCKS: dict[Path, threading.Lock] = {}
_PREPARE_GUARD = threading.Lock()


#: How often a point waiting for a prepare entry another point fills looks again, and at its stopper (K2).
PREPARE_POLL = 1.0


@contextmanager
def prepare_lock(directory: Path, stopper: Stopper):
    """One point at a time in a prepare cache entry: a lock per entry in this process, and flock on
    <entry>.lock beside it across processes (two heimdall runs), so the entry's own folder stays the tool's. Both are
    polled (K2): a stop (Ctrl-C, or the point shed) ends the wait, and it yields False, the entry untouched. A pause
    waits on: the point is running, and a pause lets it end."""
    with _PREPARE_GUARD:
        lock = _PREPARE_LOCKS.setdefault(directory, threading.Lock())
    while not lock.acquire(timeout=PREPARE_POLL):
        if stopper.requested:
            yield False
            return
    try:
        directory.parent.mkdir(parents=True, exist_ok=True)
        with open(directory.with_name(directory.name + ".lock"), "w", encoding="utf-8") as handle:
            while True:
                try:
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if stopper.requested:
                        yield False
                        return
                    time.sleep(PREPARE_POLL)
            try:
                yield True
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)
    finally:
        lock.release()
