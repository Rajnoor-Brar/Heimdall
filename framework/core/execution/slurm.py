"""A Run on Slurm (rank 5, round 63 P7a, P7c; design 31 · 01 § The initiator 6–7, § The overseer's stages and foremen,
§ The foreman's walltime, § Leases, § Failure modes): the job scripts, `sbatch`, and what the overseer submits.

Today's `runner/cluster.py` keeps the rules a job is sized by; they are copied here (`COPIED.toml`): `settings` and
`job_settings` (the `[slurm]` layers), `directives`, `max_jobs`, `mix` (over each size's workers, `sizing.slots`),
`spread` (one foreman a node, by `sinfo`), `seconds`, and the walltime signal `--signal=B:USR1@<stop_before>`. The scripts are new:

- `run/overseer.sbatch`: `--job-name=heimdall-<run uuid8>`, `--dependency=singleton`, `--requeue`, `[slurm.overseer]
  cpus`, its own resource keys over `[slurm]`'s, running `heimdall staff overseer <AER> --attempt N`;
- `run/foreman.<size>.sbatch`: a foreman job of a `[slurm] sizes` entry, running `heimdall staff foreman <AER> --job
  $SLURM_JOB_ID --cores <size> --slots <its workers> "$@"` (the overseer gives `--who fNN` as the script's argument);
- `run/stage.<stage>.sbatch`: a stage foreman by `[slurm.pre]` or `[slurm.finish]`, for a run-level task that does
  not fit `f00`.

The overseer submits by a `Submitter`, called from its turn and never blocking it: `sbatch` and `sacct` run in a
thread, their answers handled in the next turn. Nothing here is run on a cluster in round 63: Slurm's commands are
emulated on this PC (tests/fake_slurm.py)."""

from __future__ import annotations

import json
import math
import os
import queue
import shlex
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from core.errand import schema
from core.errand.config_check import check_cluster
from core.execution import workdb
from core.offices.probe import sbatch_options
from core.primitives.errors import HeimdallError
from core.primitives.paths import (MACHINE_VAR, STACK_VAR, heimdall_root, himinbjorg, machine_file, machine_settings,
                                   work_meta, work_root)

RUN = Path("run")
#: The roots a job keeps from the shell that submitted it, when set there (the tests set them).
ROOTS = ("HEIMDALL_RECORDS", "HEIMDALL_CACHE", "HEIMDALL_RESULTS", "HEIMDALL_REPORTS", "HEIMDALL_CONFIGS",
         "HEIMDALL_WORKDIRS", "HEIMDALL_RUNS")
#: sacct's states of a job that has ended (01 § Leases: Slurm's word that a holder is gone).
ENDED = {"BOOT_FAIL", "CANCELLED", "COMPLETED", "DEADLINE", "FAILED", "NODE_FAIL", "OUT_OF_MEMORY", "PREEMPTED",
         "TIMEOUT", "REVOKED"}
#: A failed `sbatch` is tried again after these many seconds, then a Failure of that size (01 § Failure modes).
RETRIES = (60.0, 240.0, 960.0)
#: Slurm asked about a job at most this often (01 § Leases: `sacct` at most once a minute a job).
ASK_EVERY = 60.0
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
#: The reasons of a pinned job (`[slurm] spread`) whose node is taken or away: another node may have room.
TAKEN = ("Resources", "Priority", "ReqNodeNotAvail", "NodeDown", "PartitionNodeLimit")
#: A foreman retired by the timeout says this first: its size waits while another foreman is up.
NO_NODE = "no node after"


# ── copied: today's cluster.settings, job_settings, directives, max_jobs, mix, seconds ─────────────────────────

def _deep(base: dict, over: dict) -> dict:
    out = dict(base)
    for key, value in over.items():
        out[key] = _deep(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else value
    return out


def settings(configuration) -> dict:
    """[slurm] for this configuration: machine.toml's under the work dir's heimdall.toml, under the run
    TOML's and the configuration's (merged by config.py), checked whole; `time` is required. `threads = 0` is refused
    (today's `cluster.identity_refusals`, D8): it is the planning machine's core count, a login node's, and in each
    point's identity."""
    if getattr(configuration, "threads_auto", False):
        raise HeimdallError("threads = 0 means every core of the machine that plans; on a cluster that is the login "
                            "node's count, not a job's, and threads is in each point's identity", where="threads",
                            hint="set threads to a number, and [slurm] sizes to hold it")
    work = work_root()
    machine = machine_settings().get("slurm", {})
    check_cluster(machine, f"{machine_file()}: [slurm]")
    here = work_meta(work)["slurm"]
    check_cluster(here, f"{work / 'heimdall.toml'}: [slurm]")
    merged = _deep(_deep(machine, here), configuration.cluster)
    if not merged.get("time"):
        raise HeimdallError("heimdall run --with slurm needs each job's time limit", where="[slurm] time",
                            hint='[slurm] time = "02:00:00" in the errand file (or the work dir\'s heimdall.toml): a '
                                 "site's default limit is a surprise TIMEOUT")
    if merged.get("image"):                            # a key this staff cannot honour yet: an error, never ignored
        raise HeimdallError("[slurm] image: the staff run natively until round 66", where="[slurm] image",
                            hint="leave [slurm] image out; a Run in an image comes with round 66")
    from core.offices import site
    site.checked(merged.get("sync", []))
    return merged


def job_settings(merged: dict, job: str) -> dict:
    """One job's keys: the run's, then its own [slurm.pre], [slurm.finish] or [slurm.overseer]."""
    out = {k: v for k, v in merged.items() if k not in ("pre", "finish", "sync", "sync_job", "overseer")}
    if job == "sync_job":
        return {**out, "time": "00:30:00", **merged.get(job, {})}
    return {**out, **merged.get(job, {})} if job in ("pre", "finish", "overseer") else out


def directives(keys: dict, *, name: str, log: Path, cpus: int, array: str = "") -> list[str]:
    """The #SBATCH options of one job."""
    out = [f"--job-name={name}", f"--output={log}", "--nodes=1", "--ntasks=1", f"--cpus-per-task={cpus}"]
    if array:
        out.append(f"--array={array}")
    out += sbatch_options(keys)
    if keys.get("mail"):
        out += [f"--mail-user={keys['mail']}", "--mail-type=END,FAIL"]
    return out + list(keys.get("sbatch", []))


def max_jobs(merged: dict) -> tuple[int, dict[int, int]]:
    """[slurm] max_jobs: (the most workers, 0 for none; a cap a size). max_running, the array's throttle before, is read
    as the most workers when max_jobs is unset."""
    given = merged.get("max_jobs") or merged.get("max_running") or 0
    if isinstance(given, dict):
        return 0, {int(size): int(cap) for size, cap in given.items()}
    return int(given), {}


def mix(merged: dict, workers: dict[int, int], left: int) -> tuple[list[int], list[str]]:
    """The foremen's sizes by the cap (D4): `sizes` largest first, foremen of a size until its cap in max_jobs,
    max_jobs or `cores` is reached, then the next; never more workers than `left` tasks to run. `workers`: each size's
    (`sizing.slots`). ([size a foreman], the lines that say how.)"""
    sizes = sorted(workers, reverse=True)
    most, capped = max_jobs(merged)
    budget = int(merged.get("cores") or 0)
    chosen: list[int] = []
    used = held = 0
    lines = []
    for size in sizes:
        each, count, why = workers[size], 0, ""
        while True:
            if held >= left:
                why = f"the {left} task(s) to run have their workers"
            elif size in capped and count >= capped[size]:
                why = f"max_jobs {{ {size} = {capped[size]} }}"
            elif most and len(chosen) >= most:
                why = f"max_jobs = {most}"
            elif budget and used + size > budget:
                why = f"cores = {budget}"
            if why:
                break
            chosen.append(size)
            count, used, held = count + 1, used + size, held + each
        lines.append(f"{count} × {size} CPUs ({each} worker(s) each): stopped by {why}")
    return chosen, lines


def _hostnames(listed: str) -> list[str]:
    """Slurm's node list (`n[3-5],n9`) as names, by scontrol; a plain name as itself."""
    if "[" not in listed:
        return [n for n in listed.split(",") if n]
    done = _run(["scontrol", "show", "hostnames", listed])
    return done.stdout.split() if done.returncode == 0 else []


def spread(merged: dict, left: int, workers: dict[int, int]) -> tuple[list[tuple[str, int]], list[str]]:
    """One foreman a node ([slurm] spread): each node's idle CPUs on the partition (sinfo), the nodes holding a job of
    ours left out (squeue), a foreman a node of the largest `sizes` entry its gap holds, largest gaps first, until
    `cores` or the tasks to run. Today's gap is any size; here it is a `sizes` entry, so every foreman has its script
    written. ([(node, size)], the lines that say how.)"""
    sizes = sorted(workers)
    partition = merged.get("partition")
    done = _run(["sinfo", "-N", "-h", "-o", "%N %C %t"] + (["-p", partition] if partition else []))
    if done.returncode != 0:
        raise HeimdallError(f"sinfo failed: {(done.stderr or done.stdout).strip()[-300:]}", where="[slurm] spread")
    ours = _run(["squeue", "-h", "-u", os.environ.get("USER", ""), "-o", "%N"])
    taken = {name for line in ours.stdout.split() for name in _hostnames(line)}
    gaps: dict[str, int] = {}
    for line in done.stdout.splitlines():
        parts = line.split()
        if len(parts) < 3 or parts[0] in taken or not parts[2].rstrip("*~#").startswith(("idle", "mix")):
            continue
        counts = parts[1].split("/")                    # allocated/idle/other/total
        if len(counts) == 4 and counts[1].isdigit():
            gaps[parts[0]] = max(gaps.get(parts[0], 0), int(counts[1]))
    budget = int(merged.get("cores") or 0)
    chosen: list[tuple[str, int]] = []
    used = held = 0
    for node, free in sorted(gaps.items(), key=lambda item: (-item[1], item[0])):
        fits = [s for s in sizes if s <= free]
        if not fits or held >= left:
            continue
        size = fits[-1]
        if budget and used + size > budget:
            continue
        chosen.append((node, size))
        used, held = used + size, held + workers[size]
    lines = [f"{len(chosen)} foreman job(s), one a node, {used} CPUs: " + ", ".join(f"{n} {c}" for n, c in chosen),
             f"of the idle gaps sinfo showed ({len(gaps)} node(s), ours left out: {len(taken)}): a snapshot; a gap taken "
             "meanwhile leaves its foreman pending on its node"]
    return chosen, lines


def seconds(text: str, key: str = "stop_before") -> int:
    """`stop_before`'s (or another duration's) "30m", "1h", "90s" or "600" in seconds."""
    text = str(text).strip()
    unit = {"s": 1, "m": 60, "h": 3600}.get(text[-1:].lower(), 0)
    number = text[:-1] if unit else text
    if not number.isdigit():
        raise HeimdallError(f"[slurm] {key} = {text!r} is no duration", where=f"[slurm] {key}",
                            hint='"30m", "1h", "90s", or seconds')
    return int(number) * (unit or 1)


def retire_after(merged: dict) -> int:
    """`[slurm] retire_after` in seconds; 0: never."""
    return seconds(merged.get("retire_after", schema.default("slurm", "retire_after")), "retire_after")


# ── the scripts ───────────────────────────────────────────────────────────────────────────────────────────

def loader() -> Path:
    """The gjallarhorn.sh a job sources: Heimdall's, or the loaded isolated stack's, in Himinbjorg's stacks/."""
    stack = os.environ.get(STACK_VAR)
    return himinbjorg() / "stacks" / stack / "gjallarhorn.sh" if stack else heimdall_root() / "gjallarhorn.sh"


def real(path) -> str:
    """A path as a job's script writes it: resolved, since a node may mount only the real path."""
    return str(Path(path).expanduser().resolve())


def entry() -> str:
    """The new tree's entry, as a job runs it: `framework/bin/heimdall` of this checkout."""
    return real(heimdall_root() / "framework" / "bin" / "heimdall")


def script(directive_list: list[str], keys: dict, command: list[str], *, title: str) -> str:
    """A job script: the directives; the setup lines and Heimdall's environment; the work dir; the command, `exec`ed
    so the walltime signal (`B:`, to the batch shell) reaches the staff itself."""
    q = shlex.quote
    lines = ["#!/bin/bash", f"# {title}: written by heimdall run --with slurm (design 31 · 01).",
             *(f"#SBATCH {d}" for d in directive_list), ""]
    lines += list(keys.get("setup", []))
    lines += [f"export {MACHINE_VAR}={q(real(himinbjorg()))}", f"source {q(real(loader()))}", "set -eo pipefail",
              f"export HEIMDALL_WORK={q(str(work_root()))}",
              *(f"export {var}={q(real(os.environ[var]))}" for var in ROOTS if os.environ.get(var)),
              f"cd {q(str(work_root()))}",
              f'echo "heimdall slurm: {title} (job ${{SLURM_JOB_ID:-?}}, ${{SLURM_CPUS_PER_TASK:-?}} CPUs) on '
              f'$(hostname)"',
              "exec " + " ".join(command)]
    return "\n".join(lines) + "\n"


@dataclass
class Scripts:
    """A launch's scripts in `run/`: the overseer's, a foreman's a size, a stage foreman's a stage."""
    overseer: Path
    foremen: dict[int, Path] = field(default_factory=dict)
    stages: dict[str, Path] = field(default_factory=dict)


def write_scripts(record: Path, aer: str, run: str, attempt: int, merged: dict, workers: dict[int, int], *,
                  overseer_cpus: int, stage_cpus: dict[str, int], runs: dict | None = None) -> Scripts:
    """Every script a launch may submit, into `<record>/run/`: written whole each launch, never by a job."""
    q = shlex.quote
    folder = record / RUN
    folder.mkdir(parents=True, exist_ok=True)
    logs = record / "logs" / f"{attempt:03d}" / "staff"
    logs.mkdir(parents=True, exist_ok=True)
    name = f"heimdall-{run[:8]}"
    title = aer
    over = json.dumps(runs or {}, sort_keys=True)
    keys = job_settings(merged, "overseer")
    retire_after(merged)                               # a wrong one refused here, not by the overseer
    made = Scripts(folder / "overseer.sbatch")
    _put(folder / "slurm.json", json.dumps(merged, sort_keys=True, indent=1) + "\n")   # the overseer's [slurm]
    command = [q(entry()), "staff", "overseer", q(aer), "--attempt", str(attempt), "--runs", q(over)]
    text = script(directives(keys, name=name, log=logs / "overseer-%j.std", cpus=overseer_cpus)
                  + ["--dependency=singleton", "--requeue"], keys, command, title=f"{title}: overseer")
    _put(made.overseer, text)
    keys = job_settings(merged, "points")
    signal = [f"--signal=B:USR1@{seconds(merged['stop_before'])}"] if merged.get("stop_before") else []
    for size, count in sorted(workers.items()):
        path = folder / f"foreman.{size}.sbatch"
        command = [q(entry()), "staff", "foreman", q(aer), "--job", '"$SLURM_JOB_ID"', "--cores", str(size),
                   "--slots", str(count), "--runs", q(over)]
        if merged.get("stop_before"):
            command += ["--stop-before", str(seconds(merged["stop_before"]))]
        _put(path, script(directives(keys, name=f"{name}-f{size}", log=logs / f"foreman-{size}-%j.std", cpus=size)
                          + signal, keys, [*command, '"$@"'], title=f"{title}: a foreman of {size} CPUs"))
        made.foremen[size] = path
    for stage, cpus in sorted(stage_cpus.items()):
        job = "sync_job" if stage == "sync" else "pre" if stage == "pre" else "finish"
        keys = job_settings(merged, job)
        cpus = int((merged.get(job) or {}).get("cpus") or cpus)
        path = folder / f"stage.{stage}.sbatch"
        command = [q(entry()), "staff", "foreman", q(aer), "--job", '"$SLURM_JOB_ID"', "--cores", str(cpus),
                   "--slots", "1", "--stage", q(stage), "--runs", q(over)]
        _put(path, script(directives(keys, name=f"{name}-{stage}", log=logs / f"stage-{stage}-%j.std", cpus=cpus),
                          keys, [*command, '"$@"'], title=f"{title}: stage {stage}"))
        made.stages[stage] = path
    return made


def _put(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".part")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def refuse_too_large(tasks, sizes: list[int]) -> None:
    """Q2 a: a foremen's task needing more cores than every `[slurm] sizes` entry is refused at planning."""
    largest = max(sizes, default=0)
    for task in tasks:
        if task.place == "foremen" and task.cores > largest:
            raise HeimdallError(f"{task.name} needs {task.cores} cores, more than every foreman job's "
                                f"([slurm] sizes = {sorted(sizes)})", where="[slurm] sizes",
                                hint=f"a size of at least {task.cores}, or fewer threads for its tool")


# ── Slurm's commands ──────────────────────────────────────────────────────────────────────────────────────

def _run(argv: list[str], timeout: float = 60) -> subprocess.CompletedProcess:
    return subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", timeout=timeout,
                          stdin=subprocess.DEVNULL)


def sbatch(path: Path, *args: str, options: tuple[str, ...] = ()) -> str:
    """`sbatch --parsable [options] <path> [args]`: its job id. A failure is a HeimdallError holding sbatch's own
    words."""
    try:
        done = _run(["sbatch", "--parsable", *options, str(path), *args])
    except (OSError, subprocess.TimeoutExpired) as error:
        raise HeimdallError(f"sbatch {path.name}: {error}", where=str(path)) from None
    if done.returncode != 0:
        said = (done.stderr or done.stdout).strip()
        raise HeimdallError(f"sbatch {path.name} failed: {said[-400:] or f'exit {done.returncode}'}", where=str(path),
                            hint="Slurm's own words above; the site's limits ([slurm] partition, time, max_jobs)")
    return done.stdout.strip().split(";")[0]


def sacct(job: str) -> tuple[str, str]:
    """Slurm's word on a job: (its state, its reason or exit code); ('', '') when Slurm does not answer."""
    try:
        done = _run(["sacct", "-n", "-P", "-X", "-j", job, "-o", "State,ExitCode,Reason"])
    except (OSError, subprocess.TimeoutExpired):
        return "", ""
    for line in done.stdout.splitlines():
        parts = line.split("|")
        if parts and parts[0]:
            return parts[0].split()[0], "|".join(parts[1:])
    return "", ""


def squeue(jobs: list[str]) -> dict[str, tuple[str, str, str]]:
    """Each of `jobs` Slurm still has queued or running: (its state, its reason, when it is expected to start, `N/A`
    unknown). One that ended is not in it, and none is when Slurm does not answer: `sacct` is asked about those."""
    try:
        done = _run(["squeue", "-h", "-j", ",".join(jobs), "-o", "%i|%T|%r|%S"])
    except (OSError, subprocess.TimeoutExpired):
        return {}
    rows = [line.strip().split("|") for line in done.stdout.splitlines()]
    return {row[0]: (row[1], row[2], row[3]) for row in rows if len(row) == 4}


def scancel(job: str, *, pending: bool = False) -> None:
    """`pending`: only while it has not started, so a job Slurm starts at that moment goes on."""
    try:
        _run(["scancel", *(["--state=PENDING"] if pending else []), job])
    except (OSError, subprocess.TimeoutExpired):
        pass


# ── what the overseer submits ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Job:
    """A foreman job the overseer submitted: its staff id, its kind and size (or stage), its sbatch tries."""
    who: str
    kind: str                                          # 'foreman' or 'stage'
    size: int
    stage: str = ""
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
    leaving: bool = False                              # to be cancelled once its sbatch has answered
    moving: bool = False                               # a pinned job: sinfo asked for another node


class Submitter:
    """The overseer's submissions on Slurm (01): foremen once `pre` is done, `n = min(max_jobs, ⌈ready work ÷ a job's
    workers⌉)` by the mix; a stage foreman a stage whose run-level task does not fit `f00`; nothing once no work for
    foremen remains. A failed `sbatch` is tried again at 1, 4 and 16 minutes (`RETRIES`), then a Failure
    `slurm.submit` of that size. A lost foreman is replaced at most `[slurm] replace` times a size, then a Failure
    `slurm.replace`. Once every size is given up and no foreman is alive or submitted, the foremen's work still
    waiting fails (cause `slurm`, at no try) with a Failure `slurm.no_foremen`, so the run ends `failed`; a relaunch
    takes it again (round 64 P0b). Slurm's commands run in a thread; `tend` reads their answers, in the overseer's
    turn.

    **A pending foreman** (round 66 P1h) holds no task, so letting its job go costs its place in the queue alone. One
    `squeue` asks about them all, at most once a minute. It is retired (`_retire`) at once when the others hold the
    work left (`_not_needed`), when Slurm says it can never start (`CANNOT_START`: its size given up), and when it is
    pinned to a node taken meanwhile and another is idle; and after `[slurm] retire_after` while another foreman is up,
    its size then not submitted until none is. Its row is `gone` only once Slurm says the job ended."""

    def __init__(self, record: Path, merged: dict, workers: dict[int, int], *, clock=time.monotonic):
        self.record, self.merged = Path(record), merged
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
        self.cancels: list[threading.Thread] = []
        self.closed: set[int] = set()                  # sizes retired by `retire_after`, while another foreman is up
        self.why: dict[int, str] = {}                  # why a size was given up
        self.queueing = False                          # a squeue in its thread
        self.queued_at = float("-inf")
        self.retire_after = retire_after(merged)

    # the thread's side
    def _submit(self, job: Job) -> None:
        path = self.stage_scripts[job.stage] if job.kind == "stage" else self.scripts[job.size]
        try:
            options = (f"--nodelist={job.node}",) if job.node else ()
            self.answers.put(("submitted", job.who, sbatch(path, "--who", job.who, options=options), ""))
        except HeimdallError as error:
            self.answers.put(("refused", job.who, "", error.message))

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
        except HeimdallError:
            found = []
        self.answers.put(("moved", job.who, next(((n, s) for n, s in found if n not in ours), None), ""))

    def _place(self, left: int) -> None:
        try:
            placed, _ = spread(self.merged, left, self._usable())
            self.answers.put(("placed", "", placed, ""))
        except HeimdallError as error:
            self.answers.put(("placed", "", [], str(error)))

    def _thread(self, target, job) -> None:
        threading.Thread(target=target, args=(job,), daemon=True, name=f"slurm-{job.who}").start()

    # the overseer's side
    def tend(self, ov) -> None:
        """One turn's submissions; `ov`: the overseer (its connection, log, numbering). Inside its transaction."""
        self._answers(ov)
        if ov.stopping or ov.ended:
            return
        now = self.clock()
        self._ask_queue(ov)
        for job in self.jobs.values():                 # a failed sbatch, tried again when its wait has passed
            if not job.job and not job.busy and job.tries and job.next_at <= now and job.size not in self.given_up:
                self._start(job)
        self._foremen(ov)
        self._stages(ov)

    def _start(self, job: Job) -> None:
        job.busy, job.tries = True, job.tries + 1
        self._thread(self._submit, job)

    def _new(self, ov, kind: str, size: int, stage: str = "", node: str = "") -> None:
        widths = json.loads(workdb.meta(ov.conn).get("id_widths", "{}"))
        who = ov._number(widths)
        job = Job(who=who, kind=kind, size=size, stage=stage, node=node)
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
        if job.retiring:                               # its scancel did not reach it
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
        job.retiring = why
        if self.placed is not None:
            self.placed = [p for p in self.placed if p[0] != job.node]
        self._thread(self._leave, job)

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
        if not left and not held:
            return                                     # nothing once no work for foremen remains
        if any(state == "up" for _, _, state in alive_rows):
            self._timed_out(ov, alive_rows)
        elif self.closed:                              # the last one up has ended with work left: open again
            self.closed.clear()
            self.placed = None
        alive = [r[1] for r in alive_rows]
        if not alive and not held and self.workers and set(self.workers) <= self.given_up:
            self._no_foremen(ov)
            return
        if self.spread:
            if self.placed is not None and not alive and self.clock() - self.placed_at >= ASK_EVERY:
                self.placed = None                     # no node had room, or none has now: sinfo asked again
            if self.placed is None:
                if not self.placing:
                    self.placing = True
                    self._thread(self._place, left + held)
                return
            sent = {self.jobs[who].node for who, _, _ in alive_rows if who in self.jobs}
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
                self.placing, self.placed, self.placed_at = False, value, self.clock()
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
                if job.tries > len(RETRIES):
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

    def lost_one(self, ov, size: int) -> None:
        """A foreman of `size` lost: replaced by the next tend, at most `replace` times a size."""
        self.lost[size] = self.lost.get(size, 0) + 1
        if self.spread:
            self.placed = None                         # placed again by sinfo, our nodes left out
        if self.lost[size] > self.replace and size not in self.given_up:
            self.given_up.add(size)
            self.why[size] = f"lost {self.lost[size]} times"
            ov.log.log(4, "slurm.replace", size=size, lost=self.lost[size], replace=self.replace)

    def adopt(self, rows) -> None:
        """A successor overseer's: the jobs its predecessor submitted, from `staff` (`who, kind, size, job`)."""
        for who, kind, size, job in rows:
            if who not in self.jobs and job:
                self.jobs[who] = Job(who=who, kind=kind, size=int(size or 0), job=job)

    def adopt_closed(self, sizes) -> None:
        """The sizes a predecessor retired by the timeout: closed until no foreman is up."""
        self.closed.update(int(s) for s in sizes)


def _label(job: Job) -> str:
    return f"stage {job.stage}" if job.kind == "stage" else f"a foreman of {job.size} CPUs"


def workers_at(meta: dict) -> dict[int, int]:
    """`meta.workers` on a Slurm launch: each size's workers."""
    given = json.loads(meta.get("workers") or "{}")
    return {int(k): int(v) for k, v in given.items()} if isinstance(given, dict) else {}


def ceil_div(a: int, b: int) -> int:
    return math.ceil(a / max(b, 1))
