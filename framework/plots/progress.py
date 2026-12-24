"""A stage's steps and their counts (rank 1): what the plot and report stages say while they work.

doc:events. A `Reporter` is what the plot stage, its statistics and the report are handed in place of a bare
`say`: called, it says a line, as `say` did. Its steps are the stage's blocks ("plot (root)", "stats",
"draw", "report"), each a `step` event onto the run's bus,

    step  state = started | counted | ended (stage, name, done, total, unit, extra, line)

a stage's section in the watch view (watch.State), its steps the rows under it, as a point's tools are. A step
`ended` with an empty `name` ends the stage, and its section becomes a block. With no bus (`heimdall draw` in
this process, a test), there are no events: a step's last line is printed as `say` prints any other.
"""

from __future__ import annotations

import time


#: The bus of a process that is a job of its own (core.offices.jobs), which every Reporter speaks to; None: there is none.
BUS = None


class Reporter:
    """`say`, and a stage's steps. `bus`: the run's (a worker, a run's plot stage), whose events the views and the
    run log hear; else `say` (print by default) gets every line, a step's last included. `stage`: "plotting" or
    "reporting"; `of`: the Run (or folder) its section is named by. `prefix`: before every line said (a sweep's
    drawings on threads, plain, each line naming its Run)."""

    def __init__(self, say=print, *, bus=None, stage: str = "plotting", of: str = "", prefix: str = ""):
        self._say, self.bus, self.stage, self.of, self.prefix = say, bus if bus is not None else BUS, stage, of, prefix
        self._open: set[str] = set()
        self._stepped = False                         # a step began: the stage has a section to close
        self.cleared: set[str] = set()                # the sets whose folders a drawing cleared and has not finished
        self.began = time.time()

    def stage_of(self, stage: str) -> "Reporter":
        """The same voice for the next stage of one drawing ("reporting" after "plotting"): its half-drawn sets the
        same set (`cleared`), so a stop names stats' with plot's."""
        voice = Reporter(self._say, bus=self.bus, stage=stage, of=self.of, prefix=self.prefix)
        voice.cleared = self.cleared
        return voice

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


def plural(word: str) -> str:
    return word[:-1] + "ies" if word.endswith("y") else word + "s"


def kinds(done: dict, totals: dict, failed: int = 0) -> str:
    """A drawing step's note, its jobs counted by kind (round 41, W2): `pages 212/340 · bars 31/48 · 4 failed`."""
    shown = [f"{plural(kind)} {done.get(kind, 0)}/{total}" for kind, total in totals.items()]
    return " · ".join(shown + ([f"{failed} failed"] if failed else []))


class Drawn:
    """A pass's `say_done` (draw.pool): each page drawn counts the `draw` step, a job of one page when it settles and
    one of several as it draws them (`page`); its note counts the jobs settled, by kind (`kinds`)."""

    def __init__(self, say, jobs):
        self.count = getattr(say, "count", None)
        self.totals: dict[str, int] = {}
        self.known = {job.id: job.pages for job in jobs}
        self.part: dict[str, int] = {}                 # a running job's pages so far
        for job in jobs:
            self.totals[job.label or "job"] = self.totals.get(job.label or "job", 0) + 1
        self.done: dict[str, int] = {}
        self.settled, self.failed = 0, 0

    def page(self, job, drawn: int) -> None:
        self.part[job.id] = min(drawn, job.pages)
        self._said()

    def _said(self) -> None:
        if self.count:
            self.count("draw", self.settled + sum(self.part.values()), note=kinds(self.done, self.totals, self.failed))

    def __call__(self, job, state: str) -> None:
        self.part.pop(job.id, None)
        self.settled += job.pages
        kind = job.label or "job"
        if job.id not in self.known:                  # a job another's `after` added (a summary's pages): counted in
            self.known[job.id] = job.pages
            self.totals[kind] = self.totals.get(kind, 0) + 1
            if self.count:
                self.count("draw", self.settled - job.pages + sum(self.part.values()), total=sum(self.known.values()))
        if state in ("done", "kept"):                 # kept: drawn before, its stamp unchanged (draw.stamps)
            self.done[kind] = self.done.get(kind, 0) + 1
        elif state in ("failed", "skipped"):
            self.failed += 1
        self._said()


class Counted(Reporter):
    """A command's steps on one terminal line, rewritten in place as they count (`verify: 1,204/2,400 points`) and
    cleared when the step ends: `library adopt`, `library verify` and `clean` in their own process, where no bus hears
    a step. A step's last line is printed as `say` prints any other. A count redraws at most every `every` seconds."""

    def __init__(self, stream, say=print, every: float = 0.1):
        super().__init__(say)
        self.stream, self.every = stream, every
        self._shown: dict[str, tuple[int | None, str]] = {}
        self._drawn = 0.0

    def _draw(self, name: str, done: int, force: bool = False) -> None:
        now = time.monotonic()
        if not force and now - self._drawn < self.every:
            return
        self._drawn = now
        total, unit = self._shown[name]
        units = unit if (total if total is not None else done) == 1 else unit + "s"
        self.stream.write(f"\r\033[K{name}: {done:,}/{total:,} {units}" if total is not None else f"\r\033[K{name}: {done:,} {units}")
        self.stream.flush()

    def step(self, name: str, total: int | None, unit: str) -> None:
        super().step(name, total, unit)
        self._shown[name] = (total, unit)
        self._draw(name, 0, force=True)

    def count(self, name: str, done: int, total: int | None = None, **extra) -> None:
        if name in self._shown:
            if total is not None:
                self._shown[name] = (total, self._shown[name][1])
            self._draw(name, done)

    def end(self, name: str, line: str = "", **extra) -> None:
        if self._shown.pop(name, None) is not None:
            self.stream.write("\r\033[K")
            self.stream.flush()
        super().end(name, line, **extra)


def counted(stream=None) -> Reporter | None:
    """A Counted on stderr when it is a terminal, else None: a pipe, a log or a test gets no count. In a
    job, one that speaks to its bus."""
    import sys
    if BUS is not None:
        return Reporter(stage="")
    stream = stream if stream is not None else sys.stderr
    return Counted(stream) if stream.isatty() else None


def of(say) -> Reporter:
    """A Reporter for whatever a caller hands the plot stage: a Reporter itself, else a function of one line."""
    return say if isinstance(say, Reporter) else Reporter(say)
