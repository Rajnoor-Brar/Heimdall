"""A pass's drawing jobs and their order (round 41, V542, doc:plot-backends).

A `Job` is one thing drawn or typeset: a `py` job a function called in a worker (`Call`: a plugin file loaded there by
path, or a dotted module), a `cmd` job one or more argv run in order. It names the jobs it `needs` (one failed, it
is skipped) and those it `follows` (an order alone: it is ready once they settle, however; round 50 P0.1), the files it
`writes`, its `group` (`plot:<set>`, `stats:<set>`, `report:<drawing>`: what is stamped whole) and its `cost` (a
page's objects); a stats drawing its `stamp` and the `look` it was given (draw.stamps, V545). `after`, a callable kept in the parent and never pickled, adds jobs once it is done (a typeset
summary's pages); `prepare`, likewise the parent's, is given the pass's outcome once the job is ready and returns the
job to run (the summary, told which of its views were not drawn). A `Graph` refuses what cannot run: a duplicate id, a need that is no job, a cycle, two jobs writing
one file. Its jobs are ready in the order listed by group, the costliest first within one.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable, Literal

from core.primitives.errors import HeimdallError


@dataclass(frozen=True)
class Call:
    """A `py` job's work: `function` of the module at `where` (a Path: a plugin file, loaded by path in the worker; a
    str: a dotted module), called with `args` and, when the job writes files, `writes=` their partial paths."""
    where: str | Path
    function: str
    args: tuple = ()


@dataclass(frozen=True)
class Job:
    id: str
    kind: Literal["py", "cmd"]
    run: Call | tuple                     # a cmd job: ((argv, cwd), …), each run in order
    needs: tuple[str, ...] = ()
    writes: tuple[Path, ...] = ()
    group: str = ""
    label: str = ""
    cost: float = 1.0
    after: Callable[[object], list] | None = field(default=None, compare=False)
    stamp: str = ""                       # what it is drawn from (draw.stamps): kept when stored and its files are there
    look: dict | None = field(default=None, compare=False)   # the look it was given, its stamp's: kept beside it
    follows: tuple[str, ...] = ()         # ready once these settle, done or not (an order, not a need)
    prepare: Callable[[object], "Job"] | None = field(default=None, compare=False)
    pages: int = 1                        # how many it draws, each said as it is done (draw.ticks)

    def __post_init__(self):
        if self.kind == "py" and not isinstance(self.run, Call):
            raise HeimdallError(f"drawing job {self.id!r}: a py job runs a Call", hint="Call(where, function, args)")
        if self.kind == "cmd" and (isinstance(self.run, Call) or not self.run):
            raise HeimdallError(f"drawing job {self.id!r}: a cmd job runs argv", hint="((argv, cwd), …)")


@dataclass
class Pass:
    """What one caller draws in a pass: its jobs, and `finish(outcome) -> failed`, its own in the parent once the pass
    is over (stopped or not): its lines, indexes and stamps. Several callers' passes run as one graph."""
    jobs: list
    finish: Callable[[object], int]
    stamps: dict = field(default_factory=dict)       # group → its draw.stamps.Stamps: a job stamped is kept or recorded


class Graph:
    """The jobs of one pass, checked whole: `add` checks what an `after` adds against all of them."""

    def __init__(self, jobs=()):
        self.jobs: dict[str, Job] = {}
        self._groups: dict[str, int] = {}
        self._order: dict[str, int] = {}
        self.add(jobs)

    def __len__(self) -> int:
        return len(self.jobs)

    def __iter__(self):
        return iter(self.jobs.values())

    def add(self, jobs) -> None:
        jobs = list(jobs)
        seen: dict[str, Job] = dict(self.jobs)
        for job in jobs:
            if job.id in seen:
                raise HeimdallError(f"drawing jobs: two jobs are {job.id!r}", hint="a job's id is its own")
            seen[job.id] = job
        for job in jobs:
            missing = [n for n in (*job.needs, *job.follows) if n not in seen]
            if missing:
                raise HeimdallError(f"drawing job {job.id!r} needs {', '.join(map(repr, missing))}, which is no job",
                                    hint="a need or a follow names a job of the same graph")
        writers: dict[Path, str] = {Path(w): j.id for j in self.jobs.values() for w in j.writes}
        for job in jobs:
            for path in map(Path, job.writes):
                if path in writers and writers[path] != job.id:
                    raise HeimdallError(f"drawing jobs {writers[path]!r} and {job.id!r} both write {path}",
                                        hint="a file is one job's")
                writers[path] = job.id
        cycle = _cycle(seen)
        if cycle:
            raise HeimdallError(f"drawing jobs need each other: {' → '.join(map(repr, cycle))}",
                                hint="a job needs only jobs that can finish without it")
        for job in jobs:
            self._groups.setdefault(job.group, len(self._groups))
            self._order[job.id] = len(self._order)
            self.jobs[job.id] = job

    def ready(self, done, running=(), settled=None) -> list[Job]:
        """The jobs not done nor running whose needs are all done and whose follows have all settled (`settled`: done
        when not given): the earliest-listed group first, the costliest first within one, ties as listed."""
        done, running = set(done), set(running)
        settled = done if settled is None else set(settled)
        free = [j for j in self.jobs.values()
                if j.id not in done and j.id not in running and all(n in done for n in j.needs)
                and all(n in settled for n in j.follows)]
        return sorted(free, key=lambda j: (self._groups[j.group], -j.cost, self._order[j.id]))

    def prepared(self, job: Job, outcome) -> Job:
        """`job` as its `prepare` makes it from `outcome`, put in its place (once: the job returned prepares nothing)."""
        if job.prepare is None:
            return job
        made = job.prepare(outcome)
        if made.id != job.id:
            raise HeimdallError(f"drawing job {job.id!r} prepared as {made.id!r}", hint="a job prepared keeps its id")
        made = replace(made, prepare=None)
        self.jobs[job.id] = made
        return made

    def needing(self, job_id: str) -> list[str]:
        """Every job that needs `job_id`, directly or not, in listed order."""
        out: set[str] = set()
        grew = True
        while grew:
            grew = False
            for job in self.jobs.values():
                if job.id not in out and any(n == job_id or n in out for n in job.needs):
                    out.add(job.id)
                    grew = True
        return sorted(out, key=self._order.__getitem__)


def _cycle(jobs: dict[str, Job]) -> list[str]:
    """One cycle among the jobs' needs and follows, as the ids round it, else []."""
    state: dict[str, int] = {}                     # 1 on the path, 2 finished
    trail: list[str] = []

    def visit(node: str) -> list[str]:
        state[node] = 1
        trail.append(node)
        for need in (*jobs[node].needs, *jobs[node].follows):
            if state.get(need) == 1:
                return trail[trail.index(need):] + [need]
            if need in jobs and not state.get(need):
                if found := visit(need):
                    return found
        trail.pop()
        state[node] = 2
        return []

    for node in jobs:
        if not state.get(node) and (found := visit(node)):
            return found
    return []
