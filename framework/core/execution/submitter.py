"""What the overseer submits on Slurm (rank 5, round 63 P7a, round 66 P1h; design 31 · 01 § The overseer's stages and
foremen): foremen and stage foremen by the scripts `slurm.write_scripts` made, called from its turn and never blocking
it. Slurm's commands (`slurm.sbatch`, `sacct`, `squeue`, `scancel`) run in a thread, their answers handled in the next
turn."""

from __future__ import annotations

import asyncio
import json
import math
import queue
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from core.execution import workdb
from core.execution.slurm import (ENDED, RUN, max_jobs, mix, retire_after, sacct, sbatch, scancel, spread, squeue,
                                  staffed)
from core.primitives.errors import HeimdallError

#: A failed `sbatch` is tried again after these many seconds, then a Failure of that size (01 § Failure modes).
RETRIES = (60.0, 240.0, 960.0)
#: Slurm asked about a job at most this often (01 § Leases: `sacct` at most once a minute a job).
ASK_EVERY = 60.0
#: At most this many `sbatch` at once: 49 together were each answered with an error on a real cluster, and each queued.
AT_ONCE = 8
#: `squeue`'s reasons that waiting does not clear (Slurm's job_reason_codes): the job can never start as it was asked.
CANNOT_START = {
    "BadConstraints": "its requirements can never be satisfied",
    "DependencyNeverSatisfied": "the job it waits for can no longer satisfy it",
    "ReservationDeleted": "its reservation is no longer on the system",
    "AccountNotAllowed": "its account is not allowed in the partition",
    "InvalidAccount": "its account is invalid",
    "InvalidQOS": "its QOS is invalid",
    "QOSNotAllowed": "its QOS is not allowed by the association or the partition",
    "PartitionTimeLimit": "its time is over the partition's limit",
    "PartitionCpuLimit": "its CPUs are over the partition's limit",
    "PartitionNodeLimit": "its node count is outside the partition's limits",
    "MaxMemPerLimit": "its memory is over the limit a CPU or a node",
    "AssocMaxCpuPerJobLimit": "its CPUs are over the association's limit a job",
    "AssocMaxCpuPerNode": "its CPUs are over the association's limit a node",
    "AssocMaxCpuMinutesPerJobLimit": "its CPU minutes are over the association's limit a job",
    "AssocMaxMemPerJob": "its memory is over the association's limit a job",
    "AssocMaxMemPerNode": "its memory is over the association's limit a node",
    "AssocMaxNodePerJobLimit": "its nodes are over the association's limit a job",
    "AssocMaxWallDurationPerJobLimit": "its time is over the association's limit a job",
    "QOSMaxCpuPerJobLimit": "its CPUs are over the QOS's limit a job",
    "QOSMaxCpuPerNode": "its CPUs are over the QOS's limit a node",
    "QOSMaxCpuMinutesPerJobLimit": "its CPU minutes are over the QOS's limit a job",
    "QOSMaxMemoryPerJob": "its memory is over the QOS's limit a job",
    "QOSMaxMemoryPerNode": "its memory is over the QOS's limit a node",
    "QOSMaxNodePerJobLimit": "its nodes are over the QOS's limit a job",
    "QOSMaxWallDurationPerJobLimit": "its time is over the QOS's limit a job",
    "QOSMinCpuNotSatisfied": "its CPUs are under the QOS's least",
    "QOSMinMemory": "its memory is under the QOS's least",
    "QOSMinNode": "its nodes are under the QOS's least",
}
#: What `sbatch` says of a job that can never start, where the site checks it at the submission (`EnforcePartLimits`):
#: tried again it is refused again. So is a job over a user's limit by itself (a QOS's `DenyOnLimit`): one that only the
#: user's other jobs keep out is taken, and waits. A limit on the number of submitted jobs may clear: not here.
REFUSED = ("QOSMaxCpuPerUserLimit", "QOSMaxNodePerUserLimit", "QOSMaxMemoryPerUser",
           "Requested node configuration is not available", "Requested time limit is invalid",
           "Invalid partition name specified", "Invalid qos specification",
           "Invalid account or account/partition combination", "More processors requested than permitted",
           "CPU count per node can not be satisfied", "Memory specification can not be satisfied")
#: The reasons of a pinned job (`[slurm] spread`) whose node is taken or away: another node may have room.
TAKEN = ("Resources", "Priority", "ReqNodeNotAvail", "NodeDown", "PartitionNodeLimit")
#: A foreman retired by the timeout says this first: its size waits while another foreman is up.
NO_NODE = "no node after"


# ── what the overseer submits ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Job:
    """A foreman job the overseer submitted: its staff id, its kind and size (or stage), its sbatch tries."""
    who: str
    kind: str                                          # 'foreman' or 'stage'
    size: int
    stage: str = ""
    tag: str = ""                                      # its `sbatch --comment`: what Slurm is asked for it by
    node: str = ""                                     # [slurm] spread: the node it is sent to
    job: str = ""
    tries: int = 0
    next_at: float = 0.0                               # monotonic: when a failed sbatch is tried again
    busy: bool = False                                 # an sbatch in its thread
    asked_at: float = float("-inf")                    # monotonic: when sacct was last asked
    asking: bool = False
    state: str = ""                                    # Slurm's last word: its state, why it waits, its expected start
    reason: str = ""
    starts: str = "N/A"
    retiring: str = ""                                 # why it was asked to go before it started; until Slurm says so
    retired_at: float = float("-inf")                  # monotonic: when it was last asked to go
    leaving: bool = False                              # to be cancelled once its sbatch has answered
    moving: bool = False                               # a pinned job: sinfo asked for another node
    adopted: bool = False                              # a predecessor's, until it is seen to have left


class Submitter:
    """The overseer's submissions on Slurm (01): foremen once `pre` is done, `n = min(max_jobs, ⌈ready work ÷ a job's
    workers⌉)` by the mix; a stage foreman a stage whose run-level task does not fit `f00`; nothing once no work for
    foremen remains. A failed `sbatch` is tried again at 1, 4 and 16 minutes (`RETRIES`), then a Failure
    `slurm.submit` of that size; at once when Slurm's words say it never can (`REFUSED`). One that failed may have queued
    its job all the same: Slurm is asked for it by its comment, then and before each next try, and a job found
    is taken; nothing is sent again while Slurm cannot say. A lost foreman is replaced at most `[slurm] replace` times a size, then a Failure
    `slurm.replace`. Once every size is given up and no foreman is alive or submitted, the foremen's work still
    waiting fails (cause `slurm`, at no try) with a Failure `slurm.no_foremen`, so the run ends `failed`; a relaunch
    takes it again (round 64 P0b). Slurm's commands run in a thread; `tend` reads their answers, in the overseer's
    turn.

    **A pending foreman** (round 66 P1h) holds no task, so letting its job go costs its place in the queue alone. One
    `squeue` asks about them all, at most once a minute. It is retired (`_retire`) at once when the others hold the
    work left (`_not_needed`), when Slurm says it can never start (`CANNOT_START`: its size given up), and when it is
    pinned to a node taken meanwhile and another is idle; and after `[slurm] retire_after` while another foreman is up,
    its size then not submitted until none is. Its row is `gone` only once Slurm says the job ended."""

    def __init__(self, record: Path, merged: dict, workers: dict[int, int], *, run: str = "", clock=time.monotonic):
        self.record, self.merged, self.run = Path(record), merged, run
        self.gate = threading.BoundedSemaphore(AT_ONCE)
        self.workers = {int(k): int(v) for k, v in workers.items()}
        self.scripts = {size: record / RUN / f"foreman.{size}.sbatch" for size in self.workers}
        self.stage_scripts = {p.name.split(".")[1]: p for p in (record / RUN).glob("stage.*.sbatch")}
        self.jobs: dict[str, Job] = {}
        self.answers: queue.SimpleQueue = queue.SimpleQueue()
        self.clock = clock
        self.lost: dict[int, int] = {}                 # a size's foremen lost so far
        self.given_up: set[int] = set()                # sizes past `replace`, or past their sbatch retries
        self.replace = int(merged.get("replace", 3))
        self.spread = bool(merged.get("spread"))
        self.placed: list[tuple[str, int]] | None = None   # spread: the nodes sinfo gave, until a foreman is lost
        self.placing = False
        self.placed_at = float("-inf")
        self.fleet = 0                                 # spread: the cores the foremen have held at most, to be kept up
        self.cancels: list[threading.Thread] = []
        self.closed: set[int] = set()                  # sizes retired by `retire_after`, while another foreman is up
        self.why: dict[int, str] = {}                  # why a size was given up
        self.queueing = False                          # a squeue in its thread
        self.queued_at = float("-inf")
        self.retire_after = retire_after(merged)

    # the thread's side
    def _submit(self, job: Job) -> None:
        path = self.stage_scripts[job.stage] if job.kind == "stage" else self.scripts[job.size]
        with self.gate:
            if job.tries > 1:                          # the try before may have queued it
                there = self._there(job)
                if there or there is None:
                    self.answers.put(("submitted", job.who, there, "") if there else
                                     ("refused", job.who, "", "squeue did not say whether Slurm has its job already"))
                    return
            try:
                options = (f"--comment={job.tag}", *((f"--nodelist={job.node}",) if job.node else ()))
                self.answers.put(("submitted", job.who, sbatch(path, "--who", job.who, options=options), ""))
            except HeimdallError as error:
                if not _never(error.message) and (there := self._there(job)):
                    self.answers.put(("submitted", job.who, there, ""))
                else:
                    self.answers.put(("refused", job.who, "", error.message))

    def _there(self, job: Job) -> str | None:
        """The job Slurm has by `job`'s comment; "" none, None when it does not answer."""
        found = staffed(self.run, self.record)
        return None if found is None else next((i for i, comment in found.items() if comment == job.tag), "")

    def _ask(self, job: Job) -> None:
        state, reason = sacct(job.job)
        self.answers.put(("slurm", job.who, state, reason))

    def _queue(self, jobs: list[tuple[str, str]]) -> None:
        found = squeue([job for _, job in jobs])
        self.answers.put(("queue", "", {who: found.get(job) for who, job in jobs}, ""))

    def _leave(self, job: Job) -> None:
        scancel(job.job, pending=True)
        self._ask(job)

    def _move(self, job: Job, ours: set[str]) -> None:
        """Another idle node for a pinned job, at most its size: [slurm] cores counts the job already."""
        try:
            found, _ = spread({**self.merged, "cores": 0}, sys.maxsize,
                              {s: w for s, w in self._usable().items() if s <= job.size})
        except (HeimdallError, OSError, subprocess.TimeoutExpired):
            found = []
        self.answers.put(("moved", job.who, next(((n, s) for n, s in found if n not in ours), None), ""))

    def _place(self, left: int, cores: int, sent: frozenset[str]) -> None:
        try:
            placed, _ = spread({**self.merged, "cores": cores}, left, self._usable(), sent)
            self.answers.put(("placed", "", placed, ""))
        except (HeimdallError, OSError, subprocess.TimeoutExpired) as error:      # asked again in a minute
            self.answers.put(("placed", "", [], str(error)))

    def _thread(self, target, job) -> None:
        threading.Thread(target=target, args=(job,), daemon=True, name=f"slurm-{job.who}").start()

    # the overseer's side
    def tend(self, ov) -> None:
        """One turn's submissions; `ov`: the overseer (its connection, log, numbering). Inside its transaction."""
        self._answers(ov)
        if ov.ended or ov.handover is not None:
            return
        if ov.stopping:
            self._withdraw(ov)
            return
        now = self.clock()
        self._ask_queue(ov)
        for job in self.jobs.values():                 # a failed sbatch, tried again when its wait has passed
            if (not job.job and not job.busy and job.tries and job.next_at <= now and job.size not in self.given_up
                    and not self._joined(ov, job)):
                self._start(job)
        self._foremen(ov)
        self._stages(ov)

    def _withdraw(self, ov) -> None:
        """A stop: the foremen still in the queue let go, since the tasks that run may take hours to end, and one that
        joined since told to leave, as those up were. One Slurm says has started is left to join: a `scancel` of the
        pending does not reach it, and it would be asked again each turn."""
        self._ask_queue(ov)
        for who, state in ov.conn.execute("SELECT staff, state FROM staff WHERE launch = ? AND kind IN "
                                          "('foreman','stage') AND staff != 'f00' AND state IN ('submitted','up')",
                                          (ov.attempt,)).fetchall():
            job = self.jobs.get(who)
            if state == "up":
                ov.drain(who)
            elif job is not None and job.job and not job.retiring and job.state in ("", "PENDING"):
                self._retire(ov, job, "the Run is stopping")

    def _joined(self, ov, job: Job) -> bool:
        """Whether its foreman has joined, or its row has ended: no `sbatch` of it is needed. The job is its row's."""
        state, number = ov.conn.execute("SELECT state, job FROM staff WHERE launch = ? AND staff = ?",
                                        (ov.attempt, job.who)).fetchone()
        job.job = job.job or number or ""
        return state != "submitted" or bool(job.job)

    def _start(self, job: Job) -> None:
        job.busy, job.tries = True, job.tries + 1
        self._thread(self._submit, job)

    def _new(self, ov, kind: str, size: int, stage: str = "", node: str = "") -> None:
        widths = json.loads(workdb.meta(ov.conn).get("id_widths", "{}"))
        who = ov._number(widths)
        job = Job(who=who, kind=kind, size=size, stage=stage, node=node, tag=f"heimdall.{self.run[:8]}.{ov.attempt}.{who}")
        self.jobs[who] = job
        ov.conn.execute("""INSERT INTO staff(staff, launch, kind, size, state, submitted, slots)
                           VALUES (?, ?, ?, ?, 'submitted', ?, ?)""",
                        (who, ov.attempt, kind, size, ov.now(), self.workers.get(size, 1)))
        self._start(job)

    # a pending foreman (round 66 P1h)
    def _usable(self) -> dict[int, int]:
        return {s: w for s, w in self.workers.items() if s not in self.given_up and s not in self.closed}

    def _holds(self, sizes) -> int:
        """The workers foremen of these sizes hold."""
        return sum(self.workers.get(size, 1) for size in sizes)

    def _ask_queue(self, ov) -> None:
        """One `squeue` for every job submitted and not yet heard from, at most once a minute, in a thread."""
        if self.queueing or self.clock() - self.queued_at < ASK_EVERY or any(j.busy for j in self.jobs.values()):
            return
        jobs = [(who, self.jobs[who].job) for (who,) in ov.conn.execute(
            "SELECT staff FROM staff WHERE launch = ? AND state = 'submitted'", (ov.attempt,)).fetchall()
            if who in self.jobs and self.jobs[who].job]
        if jobs:
            self.queueing, self.queued_at = True, self.clock()
            threading.Thread(target=self._queue, args=(jobs,), daemon=True, name="slurm-queue").start()

    def _pending_said(self, ov, job: Job, said: tuple[str, str, str] | None) -> None:
        """`squeue`'s word on a job not heard from yet."""
        row = ov.conn.execute("SELECT state FROM staff WHERE launch = ? AND staff = ?", (ov.attempt, job.who)).fetchone()
        if row is None or row[0] != "submitted":
            return
        if said is None:                               # not queued: ended, or squeue did not answer
            self.ask(job.who)
            return
        job.state, job.reason, job.starts = said
        ov.slurm_said(job, job.state, job.reason)
        if job.state != "PENDING":
            return
        reason = job.reason.split(",")[0].strip()      # `ReqNodeNotAvail, UnavailableNodes:n1`
        if job.retiring:
            if job.retired_at < self.queued_at:        # squeue was asked after its scancel, which did not reach it
                self._retire(ov, job, job.retiring)
        elif job.node and reason in TAKEN:
            if not job.moving:
                job.moving = True
                ours = {j.node for j in self.jobs.values() if j.node} | {n for n, _ in self.placed or ()}
                threading.Thread(target=self._move, args=(job, ours), daemon=True, name=f"slurm-{job.who}").start()
        elif reason in CANNOT_START:
            why = f"{reason}: {CANNOT_START[reason]}"
            if job.kind == "foreman" and job.size not in self.given_up:
                self.given_up.add(job.size)
                self.why[job.size] = why
                label = _label(job)
                ov.log.log(4, "slurm.cannot_start", observed_by=job.who, what=label, size=job.size, reason=reason,
                           meaning=CANNOT_START[reason])
            self._retire(ov, job, why)

    def _retire(self, ov, job: Job, why: str) -> None:
        """A pending job let go; `slurm_said` ends its row once Slurm says it ended, and keeps one that started."""
        job.retiring, job.retired_at = why, self.clock()
        self._let_go(job.node, job.size)
        self._thread(self._leave, job)

    def _let_go(self, node: str, size: int) -> None:
        """With `spread`: a foreman let go on purpose is not to be made up for."""
        if self.placed is not None:
            self.placed = [p for p in self.placed if p[0] != node]
            self.fleet = max(self.fleet - size, 0)

    def _idle(self, ov, rows, work: int) -> None:
        """A foreman up that holds no task, with none ready for it, leaves while the others up hold as many workers as
        `mix` wants for the work left: its cores are another job's, not kept through the statistics and plots. If one
        of the others is lost, its tasks are ready again and a foreman is submitted for them, as ever."""
        if ov.conn.execute("SELECT 1 FROM tasks WHERE place = 'foremen' AND spare = 0 AND state = 'ready' LIMIT 1"
                           ).fetchone():
            return
        busy = {f"f{holder.split('_')[1]}" for (holder,) in ov.conn.execute(
            "SELECT holder FROM tasks WHERE state IN ('leased','running','committing','suspect')").fetchall()
            if holder and holder.count("_") == 2}
        wanted = self._holds(mix(self.merged, self.workers, work)[0])
        up = {who: size or 0 for who, size, state in rows if state == "up" and who in ov.idents}
        for who in sorted(up, key=lambda w: int(w[1:]), reverse=True):
            if who in busy or self._holds(size for other, size in up.items() if other != who) < wanted:
                continue
            size, job = up.pop(who), self.jobs.get(who)
            ov.log.log(1, "foreman.dismissed", observed_by=who,
                       why="the other foremen hold the work left" if work else "no work is left for it")
            self._let_go(job.node if job is not None else "", size)
            ov.drain(who, leaving=True)

    def _waiting(self, rows) -> list[Job]:
        """The foremen Slurm last said are pending, not asked to go yet."""
        return [self.jobs[who] for who, _, state in rows if state == "submitted" and who in self.jobs
                and self.jobs[who].state == "PENDING" and not self.jobs[who].retiring]

    def _not_needed(self, ov, rows, work: int) -> None:
        """While the foremen but one hold as many workers as `mix` wants for the work left, a pending one goes: the
        one Slurm expects to start last, else the newest."""
        wanted = self._holds(mix(self.merged, self.workers, work)[0])
        staying = [(who, size) for who, size, _ in rows if who not in self.jobs or not self.jobs[who].retiring]
        jobs = sorted(self._waiting(rows), key=lambda j: (j.starts if j.starts[:1].isdigit() else "", int(j.who[1:])))
        for job in reversed(jobs):
            left = [size for who, size in staying if who != job.who]
            if self._holds(left) >= wanted:
                staying = [(who, size) for who, size in staying if who != job.who]
                self._retire(ov, job, "the other foremen hold the work left")

    def _timed_out(self, ov, rows) -> None:
        """Past `retire_after`, while another foreman is up."""
        if not self.retire_after:
            return
        for job in self._waiting(rows):
            since = ov.conn.execute("SELECT submitted FROM staff WHERE launch = ? AND staff = ?",
                                    (ov.attempt, job.who)).fetchone()[0]
            if ov.now() - since >= self.retire_after * 1000:
                self.closed.add(job.size)
                self._retire(ov, job, f"{NO_NODE} {round((ov.now() - since) / 60_000)} min ({job.reason})")

    def _foremen(self, ov) -> None:
        conn = ov.conn
        pre = conn.execute("SELECT count(*) FROM tasks WHERE stage = 'pre' AND state NOT IN "
                           "('done','spared','cancelled','failed')").fetchone()[0]
        if pre:
            return                                     # foremen once pre is done (01)
        # a spare that has not stepped in asks for no foreman and keeps none, whether it waits or runs
        left = conn.execute("SELECT count(*) FROM tasks WHERE place = 'foremen' AND spare = 0 AND state IN "
                            "('ready','blocked','suspect')").fetchone()[0]
        held = conn.execute("SELECT count(*) FROM tasks WHERE place = 'foremen' AND spare = 0 AND state IN "
                            "('leased','running','committing')").fetchone()[0]
        alive_rows = conn.execute(
            "SELECT staff, size, state FROM staff WHERE launch = ? AND kind = 'foreman' AND staff != 'f00' AND state IN "
            "('submitted','up','draining')", (ov.attempt,)).fetchall()
        for who, _, state in alive_rows:               # it said Hello before its scancel: kept
            if state != "submitted" and who in self.jobs:
                self.jobs[who].retiring = ""
        self._not_needed(ov, alive_rows, left + held)
        self._idle(ov, alive_rows, left + held)
        if not left and not held:
            return                                     # nothing once no work for foremen remains
        if any(state == "up" for _, _, state in alive_rows):
            self._timed_out(ov, alive_rows)
        elif self.closed:                              # the last one up has ended with work left: open again
            self.closed.clear()
            self.placed = None
        alive = [r[1] or 0 for r in alive_rows]        # no size: it joined an overseer that had lost its row
        for who, job in self.jobs.items():             # its node is in no `placed` of ours: placed again
            if not self.placing and job.adopted and job.kind == "foreman" and who not in {r[0] for r in alive_rows}:
                job.adopted, self.placed = False, None
        if not alive and not held and self.workers and set(self.workers) <= self.given_up:
            self._no_foremen(ov)
            return
        if self.spread:
            sent = {self.jobs[who].node for who, _, _ in alive_rows if who in self.jobs}
            coming = sum(size for node, size in self.placed or () if node not in sent and size in self._usable())
            self.fleet = max(self.fleet, sum(alive))
            if (self.placed is not None and sum(alive) + coming < max(self.fleet, 1)
                    and self.clock() - self.placed_at >= ASK_EVERY):
                self.placed = None                     # no node had room, or fewer than hold the fleet: sinfo asked again
            if self.placed is None:
                budget = int(self.merged.get("cores") or 0)     # what the foremen alive hold is spent already
                work, cores = left + held - self._holds(alive), budget - sum(alive)
                if work <= 0 or budget and cores <= 0:
                    self.placed, self.placed_at = self._held(ov), self.clock()
                elif not self.placing:
                    self.placing = True
                    threading.Thread(target=self._place, args=(work, max(cores, 0), frozenset(sent)), daemon=True, name="slurm-place").start()
                return
            for node, size in self.placed:
                if node not in sent and size in self._usable():
                    self._new(ov, "foreman", size, node=node)
            return
        wanted, _ = mix(self.merged, self._usable(), left + held)
        # no more than hold the work: one submitted past that would be retired again (_not_needed)
        enough = min(self._holds(wanted), self._holds(mix(self.merged, self.workers, left + held)[0]))
        most, _ = max_jobs(self.merged)
        missing = [size for size in dict.fromkeys(wanted) for _ in range(wanted.count(size) - alive.count(size))]
        for size in missing:
            if self._holds(alive) >= enough or most and len(alive) >= most:
                break
            self._new(ov, "foreman", size)
            alive.append(size)

    def _no_foremen(self, ov) -> None:
        """Every size given up, no foreman left: the foremen's work waiting fails, at no try, and what needs it."""
        names = [r[0] for r in ov.conn.execute("SELECT name FROM tasks WHERE place = 'foremen' AND state IN "
                                               "('ready','blocked') ORDER BY task").fetchall()]
        if failed := self._fail(ov, names):
            why = "; ".join(f"{size}: {self.why.get(size, '?')}" for size in sorted(self.given_up))
            sizes = ",".join(str(s) for s in sorted(self.given_up))
            ov.log.log(4, "slurm.no_foremen", sizes=sizes, tasks=failed, why=why)

    def _fail(self, ov, names: list[str]) -> int:
        """These waiting tasks failed, cause `slurm`, at no try, and what needs them; how many."""
        failed = 0
        for name in names:
            row = ov._task(name)
            if row["state"] not in ("ready", "blocked"):
                continue                               # failed already, as a dependant of one before it
            workdb.transition(ov.conn, row["task"], "failed", row["fence"], cause=workdb.SLURM)
            ov.log.log(3, "task.failed", task=name, fence=row["fence"], tool=None, cause=workdb.SLURM, exit=None)
            ov._failed(row, workdb.SLURM)
            failed += 1
        return failed

    def _stages(self, ov) -> None:
        for (stage,) in ov.conn.execute("SELECT DISTINCT stage FROM tasks WHERE place = 'stage' AND state IN "
                                        "('ready')").fetchall():
            if stage not in self.stage_scripts:
                continue
            # an adopted job's stage is not known: taken for this one's
            mine = [j for j in self.jobs.values() if j.kind == "stage" and j.stage in (stage, "")]
            if any(self._alive(ov, j.who) for j in mine):
                continue
            if len(mine) > self.replace:
                names = [r[0] for r in ov.conn.execute("SELECT name FROM tasks WHERE place = 'stage' AND stage = ? AND "
                                                       "state = 'ready'", (stage,)).fetchall()]
                self._fail(ov, names)
                jobs, last = len(mine), mine[-1].reason or mine[-1].state or "?"
                ov.log.log(4, "slurm.no_stage", stage=stage, jobs=jobs, last=last)
                continue
            cpus = ov.conn.execute("SELECT max(cores) FROM tasks WHERE place = 'stage' AND stage = ?",
                                   (stage,)).fetchone()[0] or 1
            self._new(ov, "stage", int(cpus), stage)

    def _alive(self, ov, who: str) -> bool:
        return ov.conn.execute("SELECT state FROM staff WHERE launch = ? AND staff = ?", (ov.attempt, who)
                               ).fetchone()[0] in ("submitted", "up", "draining")

    def _answers(self, ov) -> None:
        while True:
            try:
                kind, who, value, said = self.answers.get_nowait()
            except queue.Empty:
                return
            if kind == "placed":
                held = self._held(ov)                  # sinfo's answer leaves our own nodes out: kept beside it
                new = [p for p in value if p[0] not in {node for node, _ in held}]
                self.placing, self.placed, self.placed_at = False, [*held, *new], self.clock()
                if said:
                    ov.log.log(4, "slurm.submit", observed_by="overseer", job="spread", stderr=said[-300:])
                continue
            if kind == "queue":
                self.queueing = False
                for asked, about in value.items():
                    self._pending_said(ov, self.jobs[asked], about)
                continue
            job = self.jobs.get(who)
            if job is None:
                continue
            label = _label(job)
            if kind == "submitted":
                job.busy, job.job = False, value
                ov.conn.execute("UPDATE staff SET job = ?, submitted = ? WHERE launch = ? AND staff = ?",
                                (value, ov.now(), ov.attempt, who))
                ov.log.log(1, "slurm.submitted", observed_by=who, job=value, what=label)
            elif kind == "refused":
                job.busy = False
                if self._joined(ov, job):
                    continue
                if job.tries > len(RETRIES) or _never(said):
                    if job.kind == "foreman":
                        self.given_up.add(job.size)
                        self.why[job.size] = f"sbatch failed: {said[-120:]}"
                    ov.conn.execute("UPDATE staff SET state = 'failed', reason = ? WHERE launch = ? AND staff = ?",
                                    (said[-200:], ov.attempt, who))
                    ov.log.log(4, "slurm.submit", observed_by=who, job=label, stderr=said[-300:], tries=job.tries)
                else:
                    job.next_at = self.clock() + RETRIES[job.tries - 1]
                    ov.log.log(2, "slurm.retry", observed_by=who, job=label, tries=job.tries,
                               after_s=RETRIES[job.tries - 1], stderr=said[-300:])
            elif kind == "slurm":
                job.asking = False
                job.state = value or job.state
                if value and value != "PENDING" and value not in ENDED:
                    job.retiring = ""                  # it started before its scancel: kept
                ov.slurm_said(job, value, said)
            elif kind == "moved":
                job.moving = False
                if value is not None and job.state == "PENDING" and not job.retiring:
                    node = job.node
                    self._retire(ov, job, f"its node {node} is taken; {value[0]} has room")
                    self.placed = [*(self.placed or ()), value]

    def ask(self, who: str) -> bool:
        """`sacct` of `who`'s job, at most once a minute (`ASK_EVERY`), in a thread; whether it was asked now."""
        job = self.jobs.get(who)
        if job is None or not job.job or job.asking or self.clock() - job.asked_at < ASK_EVERY:
            return False
        job.asking, job.asked_at = True, self.clock()
        self._thread(self._ask, job)
        return True

    def cancel(self, who: str) -> None:
        """Its job cancelled, in a thread; one whose sbatch is under way once its number is known (`leaving`)."""
        job = self.jobs.get(who)
        if job is None:
            return
        job.leaving = not job.job
        if job.job:
            thread = threading.Thread(target=scancel, args=(job.job,), daemon=True)
            self.cancels.append(thread)
            thread.start()

    def leaving(self, ov) -> bool:
        """At the Run's end: whether a job is still being cancelled, or an sbatch under way to be."""
        self._answers(ov)
        for job in self.jobs.values():
            if job.leaving and job.job:
                self.cancel(job.who)
        return any(j.leaving and j.busy for j in self.jobs.values()) or any(t.is_alive() for t in self.cancels)

    async def strays(self, ov) -> None:
        """At the Run's end, once its foremen have left: every job of the Run's names whose row has not ended, or that
        no row holds, cancelled. A foreman that left ends by itself."""
        left = {job for (job,) in ov.conn.execute("SELECT job FROM staff WHERE launch = ? AND state IN ('gone','lost') "
                                                  "AND job IS NOT NULL", (ov.attempt,)).fetchall()}
        found = await asyncio.to_thread(staffed, self.run, self.record)
        stray = [job for job in found or () if job not in left]
        for job in stray:
            await asyncio.to_thread(scancel, job)
        if stray:
            ids = " ".join(stray)[:300]
            ov.log.log(2, "slurm.strays", observed_by="overseer", ids=ids, jobs=len(stray))

    def _held(self, ov) -> list[tuple[str, int]]:
        """The nodes our foremen alive were sent to: one that ends has another sent there."""
        return [(job.node, job.size) for job in self.jobs.values()
                if job.node and job.kind == "foreman" and not job.retiring and self._alive(ov, job.who)]

    def lost_one(self, ov, size: int) -> None:
        """A foreman of `size` lost: replaced by the next tend, at most `replace` times a size."""
        self.lost[size] = self.lost.get(size, 0) + 1
        if self.spread:
            self.placed = None                         # placed again by sinfo, our nodes left out
        if self.lost[size] > self.replace and size not in self.given_up:
            self.given_up.add(size)
            self.why[size] = f"lost {self.lost[size]} times"
            ov.log.log(4, "slurm.replace", size=size, lost=self.lost[size], replace=self.replace)

    def busy(self) -> bool:
        """Whether an `sbatch` is under way, whose job id only this overseer will hear."""
        return any(job.busy for job in self.jobs.values())

    def adopt(self, rows) -> None:
        """A successor overseer's: the jobs its predecessor submitted, from `staff` (`who, kind, size, job`)."""
        for who, kind, size, job in rows:
            if who not in self.jobs and job:
                self.jobs[who] = Job(who=who, kind=kind, size=int(size or 0), job=job, adopted=True)

    def adopt_closed(self, sizes) -> None:
        """The sizes a predecessor retired by the timeout: closed until no foreman is up."""
        self.closed.update(int(s) for s in sizes)


def _never(said: str) -> bool:
    """Whether `sbatch`'s words say that the job can never start."""
    return any(words in said for words in (*REFUSED, *CANNOT_START))


def _label(job: Job) -> str:
    return f"stage {job.stage}" if job.kind == "stage" else f"a foreman of {job.size} CPUs"


def ceil_div(a: int, b: int) -> int:
    return math.ceil(a / max(b, 1))
