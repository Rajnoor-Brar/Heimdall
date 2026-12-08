"""A run's stop, and a point's own (rank 3, cut from execute): `Stopper`, set by the CLI's signal handlers and a job's
control file and read by execute's supervisor (its stop ladder, doc:failures); `PointStop`, one point's view of it,
which `heimdall runs --jobs JOB M --force` stops alone and puts back in the run's todo (V484)."""

from __future__ import annotations

import threading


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
    `--jobs … --force` that puts it back in the run's todo). Its tools' states give its progress. `spare` (V592): a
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
        """Stopped as a spare: its point was merged without it (V592)."""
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
    """A point's cause: `spare` when its point was merged without it (V592), `requeued` when its own shed stopped it
    (the run goes on), else the tool blamed."""
    if getattr(stopper, "spare", False) is True:
        return "spare"
    return "requeued" if getattr(stopper, "requeued", False) else blamed
