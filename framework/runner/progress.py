"""A stage's steps and their counts (rank 1): what the plot and report stages say while they work.

doc:events. A `Reporter` is what the plot stage, its statistics and the report are handed in place of a bare
`say`: called, it says a line, as `say` did. Its steps are the stage's blocks ("plot (root)", "stats",
"plot (mpl)", "report"), each a `step` event onto the run's bus,

    step  state = started | counted | ended (stage, name, done, total, unit, extra, line)

a stage's section in the watch view (watch.State), its steps the rows under it, as a point's tools are. A step
`ended` with an empty `name` ends the stage, and its section becomes a block. With no bus (`heimdall plot` in
this process, a test), there are no events: a step's last line is printed as `say` prints any other.
"""

from __future__ import annotations

import time


class Reporter:
    """`say`, and a stage's steps. `bus`: the run's (a worker, a run's plot stage), whose events the views and the
    run log hear; else `say` (print by default) gets every line, a step's last included. `stage`: "plotting" or
    "reporting"; `of`: the Run (or folder) its section is named by. `prefix`: before every line said (a sweep's
    drawings on threads, plain, each line naming its Run)."""

    def __init__(self, say=print, *, bus=None, stage: str = "plotting", of: str = "", prefix: str = ""):
        self._say, self.bus, self.stage, self.of, self.prefix = say, bus, stage, of, prefix
        self._open: set[str] = set()
        self._stepped = False                         # a step began: the stage has a section to close
        self.cleared: set[str] = set()                # the sets whose folders a drawing cleared and has not finished
        self.began = time.time()

    def stage_of(self, stage: str) -> "Reporter":
        """The same voice for the next stage of one drawing ("reporting" after "plotting")."""
        return Reporter(self._say, bus=self.bus, stage=stage, of=self.of, prefix=self.prefix)

    def __call__(self, text: str) -> None:
        self.say(text)

    def say(self, text: str) -> None:
        if self.bus is not None:
            self.bus.say(self.prefix + text)
        else:
            self._say(self.prefix + text)

    def _emit(self, name: str, state: str, **fields) -> None:
        if self.bus is not None:
            self.bus.emit(self.of, name, {"k": "step", "stage": self.stage, "name": name, "state": state,
                                          "of": self.of, **fields})

    def step(self, name: str, total: int | None, unit: str) -> None:
        """A step begins: its count's total, in its unit (page, figure)."""
        self._open.add(name)
        self._stepped = True
        self._emit(name, "started", done=0, total=total, unit=unit)

    def count(self, name: str, done: int, total: int | None = None, **extra) -> None:
        """A step's count moves: `done`, and its extras (`phase`, `note`: the line under its row)."""
        self._emit(name, "counted", done=done, **({"total": total} if total is not None else {}),
                   **({"extra": extra} if extra else {}))

    def end(self, name: str, line: str = "", **extra) -> None:
        """A step ends, with its last line ("" when it said its own): the line its block keeps."""
        self._open.discard(name)
        if self.bus is not None:
            self._emit(name, "ended", line=self.prefix + line if line else "", **({"extra": extra} if extra else {}))
        elif line:
            self._say(self.prefix + line)

    def close(self, verdict: str = "ok") -> None:
        """The stage ends: its section, a block (`verdict`: "ok", "FAILED", "stopped"). A step left open ends first;
        a stage that began no step has no section, and says nothing."""
        for name in sorted(self._open):
            self.end(name)
        if self._stepped:
            self._emit("", "ended", line=verdict)
            self._stepped = False


def of(say) -> Reporter:
    """A Reporter for whatever a caller hands the plot stage: a Reporter itself, else a function of one line."""
    return say if isinstance(say, Reporter) else Reporter(say)
