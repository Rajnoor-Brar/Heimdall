"""A Run on Slurm (rank 5, round 63 P7a, P7c; design 31 · 01 § The initiator 6–7, § The overseer's stages and foremen,
§ The foreman's walltime, § Leases, § Failure modes): the job scripts, `sbatch`, and what the overseer submits.

Today's `runner/cluster.py` keeps the rules a job is sized by; they are copied here (`COPIED.toml`): `settings` and
`job_settings` (the `[slurm]` layers), `directives`, `max_jobs`, `mix` (over each size's workers, `sizing.slots`),
`spread` (one foreman a node, by `sinfo`), `seconds`, and the walltime signal `--signal=B:USR1@<stop_before>`. The scripts are new:

- `run/overseer.sbatch`: `--job-name=heimdall-<run uuid8>`, `--dependency=singleton`, `--requeue`, `[slurm.overseer]
  cpus`, its own resource keys over `[slurm]`'s, `--signal=B:USR1@<its stop_before>`, running `heimdall staff overseer
  <AER> --attempt N`; the overseer submits it again at that signal (`Overseer.hand_over`);
- `run/foreman.<size>.sbatch`: a foreman job of a `[slurm] sizes` entry, running `heimdall staff foreman <AER> --job
  $SLURM_JOB_ID --cores <size> --slots <its workers> "$@"` (the overseer gives `--who fNN` as the script's argument);
- `run/stage.<stage>.sbatch`: a stage foreman by `[slurm.pre]` or `[slurm.finish]`, for a run-level task that does
  not fit `f00`.

The overseer submits by `submitter.Submitter`, called from its turn and never blocking it. The tests emulate Slurm's
commands on one PC (tests/fake_slurm.py); the drills (tests/drills/) ran on clusters."""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from core.errand import schema
from core.errand.config_check import check_cluster
from core.offices.probe import sbatch_options, slurm_seconds, with_partition
from core.primitives.errors import HeimdallError
from core.primitives.image import images_dir
from core.primitives.paths import (IMAGE_ROOT_VAR, MACHINE_VAR, STACK_VAR, heimdall_root, himinbjorg, host_run,
                                   machine_file, machine_settings, work_meta, work_root)

RUN = Path("run")
#: The roots a job keeps from the shell that submitted it, when set there (the tests set them).
ROOTS = ("HEIMDALL_RECORDS", "HEIMDALL_CACHE", "HEIMDALL_RESULTS", "HEIMDALL_REPORTS", "HEIMDALL_CONFIGS",
         "HEIMDALL_WORKDIRS", "HEIMDALL_RUNS")
#: sacct's states of a job that has ended (01 § Leases: Slurm's word that a holder is gone).
ENDED = {"BOOT_FAIL", "CANCELLED", "COMPLETED", "DEADLINE", "FAILED", "NODE_FAIL", "OUT_OF_MEMORY", "PREEMPTED",
         "TIMEOUT", "REVOKED"}
#: The shim this process runs under, inside an image (recipes/platforms/container/shim.sh): a job runs it, not heimdall.
SHIM_VAR = "HEIMDALL_SHIM"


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
    if merged.get("image"):
        refuse_other_image(merged["image"])
    from core.offices import site
    site.checked(merged.get("sync", []))
    check_handover(merged)
    return merged


def refuse_other_image(name: str) -> None:
    """`[slurm] image` says where the jobs run, and they run where the plan was made (`script`): so it holds inside that
    image alone. A job in another would run its binaries under identities hashed from these."""
    here = os.environ.get("HEIMDALL_IMAGE") if os.environ.get(IMAGE_ROOT_VAR) else None
    named = Path(name).expanduser() if "/" in name or name.endswith(".sif") else images_dir() / f"{name}.sif"
    if here and Path(here).resolve() == named.resolve():       # the file itself need not be seen from inside
        return
    ran = f"the image {here}'s" if here else "this machine's"
    raise HeimdallError(f"[slurm] image: a job in an image runs the image's binaries, but this plan hashed {ran}, so every "
                        "point would be refused as changed", where="[slurm] image",
                        hint="plan in the image too: its shim on the login node (apptainer run NAME.sif --install-shim "
                             "~/bin) or its shell (gjallarhorn --image NAME); or leave [slurm] image out")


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


def _ours() -> set[str]:
    """The nodes that hold a job of ours (squeue)."""
    ours = _run(["squeue", "-h", "-u", os.environ.get("USER", ""), "-o", "%N"])
    return {name for line in ours.stdout.split() for name in _hostnames(line)}


def _excluded(lines: list[str]) -> list[str]:
    """Each value `--exclude` or `-x` has in these `[slurm] sbatch` lines, in any form sbatch reads."""
    found = []
    for line in lines:
        words = shlex.split(line)
        for i, word in enumerate(words):
            if word in ("-x", "--exclude"):
                found += words[i + 1:i + 2]
            elif word.startswith("--exclude="):
                found.append(word.partition("=")[2])
            elif word.startswith("-x"):
                found.append(word[2:])
    return found


def apart(merged: dict) -> tuple[tuple[str, ...], list[str]]:
    """The overseer's `sbatch` option with `[slurm] spread`: off the nodes that hold a job of ours, since a site that
    cleans a user's jobs on a node together would end it with the first that ends. `sbatch` reads one `--exclude`, so
    the overseer's own (`sbatch` lines) is in it. No exclusion when `squeue` does not answer, or when it would leave the
    partition no node: (the option, why there is none)."""
    if not merged.get("spread"):
        return (), []
    keys = job_settings(merged, "overseer")
    given = _excluded(keys.get("sbatch", []))
    if files := [value for value in given if "/" in value]:
        return (), [f"its --exclude is a file ({files[0]}): the nodes of your other jobs are not added to it"]
    try:
        done = _run(["squeue", "-h", "-u", os.environ.get("USER", ""), "-o", "%N"])
        failed = "" if done.returncode == 0 else (done.stderr or done.stdout).strip()[-200:] or f"exit {done.returncode}"
        ours = {name for line in done.stdout.split() for name in _hostnames(line)}
    except (OSError, subprocess.SubprocessError) as error:
        failed, ours = str(error), set()
    if failed:
        return (), [f"squeue gave no answer ({failed}): the overseer may share a node with another job of yours"]
    if not ours:
        return (), []
    theirs = {name for value in given for name in _hostnames(value) or [value]}
    every = _nodes(with_partition(keys).get("partition"))
    if every is not None and every <= ours | theirs:
        return (), ["your jobs are on every node it may use: the overseer shares one with them"]
    return (f"--exclude={','.join(sorted(ours | theirs))}",), []


def _nodes(partition: str | None) -> set[str] | None:
    """The nodes of the partition (without one, the default's, which sinfo marks `*`) that run jobs, not down or
    drained; None when sinfo does not answer."""
    try:
        done = _run(["sinfo", "-N", "-h", "-o", "%N %t %P", *(["-p", partition] if partition else [])])
    except (OSError, subprocess.SubprocessError):
        return None
    rows = [line.split() for line in done.stdout.splitlines()]
    return {row[0] for row in rows if len(row) == 3 and (partition or row[2].endswith("*"))
            and not row[1].endswith("*") and row[1].startswith(("idle", "mix", "alloc", "comp"))
            } if done.returncode == 0 else None


def spread(merged: dict, left: int, workers: dict[int, int], sent: frozenset[str] = frozenset()) -> tuple[list[tuple[str, int]], list[str]]:
    """One foreman a node ([slurm] spread): each node's idle CPUs on the partition (sinfo), the nodes holding a job of
    ours left out (squeue; `sent`: those a job still pending was sent to), a foreman a node of the largest `sizes` entry its gap holds, largest gaps first, until
    `cores` or the tasks to run. Today's gap is any size; here it is a `sizes` entry, so every foreman has its script
    written. ([(node, size)], the lines that say how.)"""
    sizes = sorted(workers)
    partition = merged.get("partition")
    done = _run(["sinfo", "-N", "-h", "-o", "%N %C %t"] + (["-p", partition] if partition else []))
    if done.returncode != 0:
        raise HeimdallError(f"sinfo failed: {(done.stderr or done.stdout).strip()[-300:]}", where="[slurm] spread")
    taken = _ours() | sent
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


def overseer_stop_before(merged: dict) -> int:
    """`[slurm.overseer] stop_before` in seconds; 0: no handover. Never the foremen's (`[slurm] stop_before`)."""
    given = (merged.get("overseer") or {}).get("stop_before", schema.default("slurm_overseer", "stop_before"))
    return seconds(given, "overseer.stop_before") if str(given).strip() else 0


#: Seconds an overseer's job needs beyond its `stop_before`: Slurm's signal up to 60 s early, and Python's start.
STARTS = 120


def check_handover(merged: dict) -> None:
    """The overseer hands over `stop_before` its end: refused when its job is hardly longer than that. Slurm may send
    the signal a minute early, and until Python runs it would end the job's shell: `STARTS` seconds besides."""
    before, time = overseer_stop_before(merged), job_settings(merged, "overseer").get("time")
    if before and time and before + STARTS > slurm_seconds(time, "[slurm.overseer] time"):
        raise HeimdallError(f"[slurm.overseer] stop_before is {before} s, and its job's time limit {time}: it would hand the "
                            f"Run over as it starts (the limit is to be {STARTS} s longer, at least)", where="[slurm.overseer] stop_before",
                            hint='a longer [slurm.overseer] time, a shorter stop_before ("1m"), or "0": no handover, for '
                                 "a Run sure to end within that time")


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
    so the walltime signal (`B:`, to the batch shell) reaches the staff itself. Inside an image, the command is the shim's,
    so the job runs in the image its plan was made in, and loads nothing of the host's; the shim hands the signal on."""
    q = shlex.quote
    shim = os.environ.get(SHIM_VAR) if os.environ.get(IMAGE_ROOT_VAR) else None
    image = os.environ.get("HEIMDALL_IMAGE")
    if shim:
        environment = [f"export HEIMDALL_IMAGE={q(image)}"] if image else []
        if os.environ.get("HEIMDALL_DEV"):                    # the checkout bound over the image's Heimdall
            environment.append(f"export HEIMDALL_DEV={q(os.environ['HEIMDALL_DEV'])}")
        command = [q(shim), *command[1:]]
    else:
        environment = [f"source {q(real(loader()))}"]
    lines = ["#!/bin/bash", f"# {title}: written by heimdall run --with slurm (design 31 · 01).",
             *(f"#SBATCH {d}" for d in directive_list), ""]
    lines += list(keys.get("setup", []))
    lines += [f"export {MACHINE_VAR}={q(real(himinbjorg()))}", *environment, "set -eo pipefail",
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
    before = overseer_stop_before(merged)
    warned = [f"--signal=B:USR1@{before}"] if before else []
    text = script(directives(keys, name=name, log=logs / "overseer-%j.std", cpus=overseer_cpus)
                  + ["--dependency=singleton", "--requeue", *warned], keys, command, title=f"{title}: overseer")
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
    return host_run(argv, timeout=timeout)              # inside an image, on the host, by the shim's relay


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


def follow_on(job: str, successor: str) -> list[str]:
    """Each pending job of ours that waits for `job` made to wait for `successor` in its place: a sweep's next Run, when
    this one's overseer hands over. What failed, a line each."""
    try:
        done = _run(["squeue", "-h", "-u", os.environ.get("USER", ""), "-t", "PD", "-o", "%i|%E"])
    except (OSError, subprocess.TimeoutExpired) as error:
        return [f"squeue: {error}"]
    if done.returncode != 0:
        return [f"squeue: {(done.stderr or done.stdout).strip()[-200:]}"]
    failed = []
    for line in done.stdout.splitlines():
        waiting, _, waits = line.strip().partition("|")
        waits = re.sub(r"\([^)]*\)", "", waits)        # `afterany:77(unfulfilled)`
        moved = re.sub(rf"(?<=:){re.escape(job)}(?=[:,?+]|$)", successor, waits)
        if moved == waits:
            continue
        try:
            done_ = _run(["scontrol", "update", f"JobId={waiting}", f"Dependency={moved}"])
            said = "" if done_.returncode == 0 else (done_.stderr or done_.stdout).strip()[-200:] or f"exit {done_.returncode}"
        except (OSError, subprocess.TimeoutExpired) as error:
            said = str(error)
        if said:
            failed.append(f"job {waiting}: {said}")
    return failed


def overseers(run: str, *, pending: bool = False) -> list[str]:
    """The overseer jobs of this Run that Slurm has (`pending`: not started yet), by their name; none when it does not
    answer. One may be there that no `sbatch` of ours told of: it took the job and its answer was lost."""
    try:
        done = _run(["squeue", "-h", "--name", f"heimdall-{run[:8]}", *(["-t", "PD"] if pending else []), "-o", "%i"])
    except (OSError, subprocess.TimeoutExpired):
        return []
    return done.stdout.split() if done.returncode == 0 else []


def staffed(run: str, record: Path) -> dict[str, str] | None:
    """The foreman and stage jobs of this Run that Slurm has, by the names its scripts give them: each one's comment,
    what its `sbatch` called it by (`Submitter`). None when Slurm does not answer: nothing is known then."""
    folder, base = Path(record) / RUN, f"heimdall-{run[:8]}"
    names = [f"{base}-{'f' if path.name.startswith('foreman.') else ''}{path.name.split('.')[1]}"
             for path in sorted([*folder.glob("foreman.*.sbatch"), *folder.glob("stage.*.sbatch")])]
    if not names:
        return {}
    try:
        done = _run(["squeue", "-h", "--name", ",".join(names), "-o", "%i|%k"])
    except (OSError, subprocess.TimeoutExpired):
        return None
    if done.returncode != 0:
        return None
    return {job: comment for job, _, comment in (line.strip().partition("|") for line in done.stdout.splitlines()) if job}


def scancel(job: str, *, pending: bool = False) -> None:
    """`pending`: only while it has not started, so a job Slurm starts at that moment goes on."""
    try:
        _run(["scancel", *(["--state=PENDING"] if pending else []), job])
    except (OSError, subprocess.TimeoutExpired):
        pass


def workers_at(meta: dict) -> dict[int, int]:
    """`meta.workers` on a Slurm launch: each size's workers."""
    given = json.loads(meta.get("workers") or "{}")
    return {int(k): int(v) for k, v in given.items()} if isinstance(given, dict) else {}
