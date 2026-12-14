"""`heimdall run --with slurm`: a run as Slurm jobs (rank 4, V114).

doc:scale. A job is an ordinary `heimdall run` of the Run as configured (`heimdall run <A>/<E>/<R> --as-configured`):
    pre job        --stages pre                         when there are pre tools to run
    workers        --stages points                      arrays of a size each (`workers-<cpus>`, or `worker-<node>`
                                                        spread): each task takes units first come, first served
    finish job     --stages <its stages after points>   after every worker, whatever its outcome; a sync job after it
                                                        when the Run has clients (design 19 P5)

`heimdall run --with slurm` plans everything first (every check of `heimdall run --plan`), writes the scripts into
records/<A>/<E>/<R>/launches/<stamp>/ (a launch: launch.py; an older Heimdall's cluster/<stamp>/ is read as it is) and submits them with sbatch, chained by dependencies: the
workers after the pre job succeeded (afterok), the finish job after every worker ended (afterany). A
unit is the Run's to run, not a task's: a worker takes each by its point lock, so no unit runs twice. A
point is skipped in its job when its identity is complete, as anywhere. Nothing here enters an
identity or a seed, so a point run as a job equals the same point run by hand.

[slurm] comes in layers, lowest first: Himinbjorg's machine.toml (this machine's defaults for
every work dir: account, partition, setup lines), the work dir's heimdall.toml, the errand file's (imports merge
it key by key), the configuration's ([cfgs.<name>].cluster), and -D cluster.<key>=…; `time`
must be in one of them.

The nodes see Heimdall and the work dir on a shared filesystem: each job sources Heimdall's gjallarhorn.sh
after the `setup` lines, and runs in the work dir.
"""

from __future__ import annotations

import os
import re
import shlex
import time
import tomllib
from pathlib import Path

import tomli_w

from . import tools_point
from .cluster_probe import sbatch_options, with_partition
from .config_check import check_cluster
from .config_imports import run_name
from .errors import HeimdallError
from .tools_point import cores, cores_parts, demand
from .image import image_path
from .paths import (IMAGE_ROOT_VAR, MACHINE_VAR, MARKER_FILE, STACK_VAR, heimdall_root, host_run, host_which, machine_file,
                    himinbjorg, machine_settings, records_root, work_meta, work_root)
from . import launch, runs, site
from .tools import shards_of
from .record import is_complete
from .fileio import write_atomic

#: Where a submission's files go, under its Run's records: its launch's folder (launch.py), and its Slurm record there.
FOLDER = launch.FOLDER
RECORD = launch.SLURM
#: Set in a worker's job (design 19 P2): its parallelism is "auto", from the CPUs it asked for.
WORKER_VAR = "HEIMDALL_SLURM_WORKER"
#: The finish job's environment: its submission's folder, whose registry entry it ends (audit C4).
SUBMISSION_VAR = "HEIMDALL_SUBMISSION"
#: The sync job's time limit when [slurm.sync_job] gives none (design 19 P5).
SYNC_TIME = "00:30:00"
#: The roots a job keeps from the shell that submitted it, when set there (the tests set them).
ROOTS = ("HEIMDALL_RECORDS", "HEIMDALL_CACHE", "HEIMDALL_RESULTS", "HEIMDALL_REPORTS", "HEIMDALL_CONFIGS")
#: What squeue and sacct are asked for: a job's (or array task's) id, state, time and reason or node; and
#: id, state, exit code and elapsed time.
SQUEUE = "%i|%T|%M|%R"
SACCT = "JobID,State,ExitCode,Elapsed"
#: squeue's states of a job that has not ended.
ACTIVE = {"PENDING", "RUNNING", "CONFIGURING", "COMPLETING", "SUSPENDED", "REQUEUED", "RESIZING", "STAGE_OUT"}


def _deep(base: dict, over: dict) -> dict:
    out = dict(base)
    for key, value in over.items():
        out[key] = _deep(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else value
    return out


def settings(configuration) -> dict:
    """[slurm] for this configuration: machine.toml's under the work dir's heimdall.toml, under the run
    TOML's and the configuration's (merged by config.py), checked whole; `time` is required."""
    work = work_root()
    machine = machine_settings().get("slurm", {})
    check_cluster(machine, f"{machine_file()}: [slurm]")
    here = work_meta(work)["slurm"]
    check_cluster(here, f"{work / MARKER_FILE}: [slurm]")
    merged = _deep(_deep(machine, here), configuration.cluster)
    if not merged.get("time"):
        raise HeimdallError("heimdall run --with slurm needs each job's time limit", where="[slurm] time",
                       hint='[slurm] time = "02:00:00" in the errand file (or the work dir\'s heimdall.toml): a site\'s default '
                            'limit is a surprise TIMEOUT')
    return merged


def job_settings(merged: dict, job: str) -> dict:
    """One job's keys: the run's, then its own [slurm.pre] or [slurm.finish]."""
    out = {k: v for k, v in merged.items() if k not in ("pre", "finish", "sync", "sync_job")}
    if job == "sync_job":                                  # the sync job: 30 min unless its own table says
        return {**out, "time": SYNC_TIME, **merged.get(job, {})}
    return {**out, **merged.get(job, {})} if job in ("pre", "finish") else out


def directives(keys: dict, *, name: str, log: Path, cpus: int, array: str = "") -> list[str]:
    """The #SBATCH options of one job."""
    out = [f"--job-name={name}", f"--output={log}", "--nodes=1", "--ntasks=1", f"--cpus-per-task={cpus}"]
    if array:
        out.append(f"--array={array}")
    out += sbatch_options(keys)
    if keys.get("mail"):
        out += [f"--mail-user={keys['mail']}", "--mail-type=END,FAIL"]
    return out + list(keys.get("sbatch", []))


#: The shim this process runs under, inside an image (recipes/platforms/container/shim.sh): a job runs it, not heimdall.
SHIM_VAR = "HEIMDALL_SHIM"


def loader() -> Path:
    """The gjallarhorn.sh a job sources: Heimdall's, or the loaded isolated stack's, in Himinbjorg's
    stacks/ (doc:stack)."""
    stack = os.environ.get(STACK_VAR)
    return himinbjorg() / "stacks" / stack / "gjallarhorn.sh" if stack else heimdall_root() / "gjallarhorn.sh"


def real(path) -> str:
    """A path as a job's script writes it: resolved, as the work dir is, since a node may mount only the real path and
    not the login node's links to it (a /home/<user> that is a link to /users/home/<user>)."""
    return str(Path(path).expanduser().resolve())


def script(directive_list: list[str], keys: dict, command: list[str], *, title: str, worker: str = "",
           submission: Path | None = None, launched: Path | None = None) -> str:
    """A job script: the directives; the setup lines and Heimdall's environment; the work dir; the heimdall run. A
    worker's (`worker`, its label) exports its label and its submission, where it keeps its own events (round 47 P1).
    Every job of a launch (`launched`, its folder) exports it, so its run joins the launch (design 29 P2.1)."""
    q = shlex.quote
    lines = ["#!/bin/bash", f"# {title}: written by heimdall run --with slurm (V114). A job is an ordinary heimdall run.",
             *(f"#SBATCH {d}" for d in directive_list), ""]
    lines += list(keys.get("setup", []))
    if keys.get("image"):                                         # an Apptainer image (V150): its Heimdall, its stack
        sif = image_path(keys["image"])
        roots = {var: real(os.environ[var]) for var in ROOTS if os.environ.get(var)}
        binds = [str(work_root()), *(str(Path(v)) for v in roots.values())]
        lines += ["set -eo pipefail",
                  'runtime=$(command -v apptainer || command -v singularity) || '
                  '{ echo "heimdall slurm: no apptainer on $(hostname)" >&2; exit 127; }',
                  f"cd {q(str(work_root()))}"]
        command = ['"$runtime" exec --cleanenv', *(f"--bind {q(b)}" for b in dict.fromkeys(binds)),
                   f"--env HEIMDALL_WORK={q(str(work_root()))}", *(f"--env {var}={q(v)}" for var, v in roots.items()),
                   f"--env {runs.CLUSTER_VAR}={q(title)}",                  # recorded by its submission (V184)
                   *([f"--env {WORKER_VAR}={q(worker)}"] if worker else []),
                   *([f"--env {SUBMISSION_VAR}={q(str(submission))}"] if submission else []),
                   *([f"--env {launch.VAR}={q(str(launched))}"] if launched else []),
                   q(str(sif)), "/opt/heimdall/launch.sh", "heimdall", *command[1:]]
    else:                                     # natively; or in the image this plan was made in, by its shim (V583)
        shim = os.environ.get(SHIM_VAR) if os.environ.get(IMAGE_ROOT_VAR) else None
        lines += [f"export {MACHINE_VAR}={q(real(himinbjorg()))}",
                  *([f"export HEIMDALL_IMAGE={q(os.environ['HEIMDALL_IMAGE'])}"] if shim and os.environ.get("HEIMDALL_IMAGE")
                    else [] if shim else [f"source {q(real(loader()))}"]), "set -eo pipefail",
                  f"export HEIMDALL_WORK={q(str(work_root()))}",
                  *(f"export {var}={q(real(os.environ[var]))}" for var in ROOTS if os.environ.get(var)),
                  f"export {runs.CLUSTER_VAR}={q(title)}",                  # recorded by its submission (V184)
                  *([f"export {WORKER_VAR}={q(worker)}"] if worker else []),   # its shards as many at once as fit its CPUs
                  *([f"export {SUBMISSION_VAR}={q(str(submission))}"] if submission else []),   # the finish job ends its entry
                  *([f"export {launch.VAR}={q(str(launched))}"] if launched else []),         # its run joins the launch
                  f"cd {q(str(work_root()))}"]
        if shim:
            command = [q(shim), *command[1:]]
    lines.append(f'echo "heimdall slurm: {title} (job ${{SLURM_JOB_ID:-?}}, ${{SLURM_CPUS_PER_TASK:-?}} CPUs) on $(hostname)"')
    lines.append("exec " + " ".join(command))
    return "\n".join(lines) + "\n"


def entry_fields(planned) -> dict:
    """A submission's registry entry as configuration begins it (V184): kind cluster, its Run; its jobs to come."""
    errand, configuration = planned.errand, planned.configuration
    return {"kind": "cluster", "config": str(errand.path), "configuration": configuration.key,
            "configurations": [configuration.key], "configuration_serials": {configuration.key: configuration.serial},
            "configuration_folders": {configuration.key: tools_point.run_dir(errand, configuration).name},
            "records": [str(records_root() / tools_point.run_dir(errand, configuration))], "jobs": [],
            "work": str(work_root())}


#: The stages a finish job may run, in their order: what comes after the points.
FINISH = ("combine", "post", "stats", "plot", "report")


def finish_stages(configuration) -> str:
    """The finish job's `--stages`: the configuration's stages after its points (combine alone when none is)."""
    return ",".join(s for s in FINISH if s in configuration.stages) or "combine"


def heimdall_run(planned, args, stages: str, since: float | None = None) -> list[str]:
    """The heimdall run a job makes: the submission's Run, as configured (`heimdall run <A>/<E>/<R> --as-configured`:
    its config/, its configuration and --set's, its serial and its points' identities as configuration recorded). A
    worker's --rerun is `--rerun-since` its submission (`since`): a shard another worker reran meanwhile is not run again."""
    q = shlex.quote
    run = records_root() / tools_point.run_dir(planned.errand, planned.configuration)
    argv = [q(str(heimdall_root() / "framework" / "bin" / "heimdall")), "run", q(str(run)), "--as-configured",
            "--stages", stages, "--plain"]
    for item in getattr(args, "keep", None) or []:              # what the submission keeps, each job keeps (V149)
        argv += ["--keep", q(item)]
    if not getattr(args, "rerun", False):
        return argv
    return argv + (["--rerun-since", repr(since)] if since is not None else ["--rerun"])


def run_of(planned) -> Path:
    """records/<A>/<E>/<R>: the Run, whose launches/ holds every submission's folder."""
    return records_root() / tools_point.run_dir(planned.errand, planned.configuration)


def latest(planned) -> Path | None:
    """The latest submission's folder (one with a record; a --plan's has none), an older cluster/<stamp>/ too."""
    found = submissions_of(run_of(planned))
    return found[-1] if found else None


def _need(command: str) -> None:
    if not host_which(command):
        raise HeimdallError(f"no {command} here: heimdall run --with slurm submits to Slurm", hint="run it on the cluster's login node, "
                       "with Heimdall loaded (source <Heimdall>/gjallarhorn.sh)")


def _sbatch(argv: list[str]) -> str:
    done = host_run(argv)
    if done.returncode != 0:
        raise HeimdallError(f"sbatch failed: {(done.stderr or done.stdout).strip()[-300:]}", where=argv[-1])
    job = done.stdout.strip().split(";")[0]
    if not job.isdigit():
        raise HeimdallError(f"sbatch said '{done.stdout.strip()}', not a job id", where=argv[-1])
    return job


#: What squeue says, exiting nonzero, of ids it no longer knows: they ended long ago.
UNKNOWN = "Invalid job id"
FORCE_HINT = "heimdall run … --with slurm --force submits anyway"


def active(ids: list[str]) -> list[str]:
    """The lines of squeue for these jobs that have not ended ([] when squeue knows none of them). Any other failure
    of squeue (a timeout, a controller down) raises: the guard fails closed."""
    done = host_run(["squeue", "-h", "-o", SQUEUE, "-j", ",".join(ids)])
    if done.returncode != 0:
        said = (done.stderr or done.stdout).strip()
        if UNKNOWN in said:                            # ended long ago: squeue no longer knows the ids
            return []
        raise HeimdallError(f"squeue failed: {said[-300:] or f'exit {done.returncode}'}", hint=FORCE_HINT)
    return [line for line in done.stdout.splitlines() if len(line.split("|")) >= 2 and line.split("|")[1] in ACTIVE]


def cpus(merged: dict, job: str, plans: list) -> tuple[int, str]:
    """A job's --cpus-per-task and how it was reached, as its line's tail: [slurm] cpus (or the job's own table's)
    when set; else the finish job's one, or the busiest plan's busiest group, each table's terms, weighted
    (tools_point.cores_parts: ⌈instances × cores × weight⌉ a table)."""
    own = merged.get(job, {}) if job in ("pre", "finish") else {}
    if own.get("cpus"):
        return int(own["cpus"]), f" ([slurm.{job}] cpus)"
    if job == "finish":
        return 1, " (the finish job's default)"
    if merged.get("cpus"):
        return int(merged["cpus"]), " ([slurm] cpus)"
    busiest = max(plans, key=cores)
    parts = " + ".join(term.said() for term in cores_parts(busiest))
    return cores(busiest), (": the busiest point's busiest group, " if job == "points" else ": its busiest group, ") + parts


# ── the workers (design 19 P2): the mix by the cap, or one a node ──────────────────────────────────────────────

def slots(plans: list, size: int) -> int:
    """The shards a worker of `size` CPUs runs at once: the largest P whose demand, by the costliest, fits it; at least
    one (as parallelism = "auto" counts them in the worker, from $SLURM_CPUS_PER_TASK)."""
    best = 1
    for at in range(2, size + 1):
        if max((demand(p, at) for p in plans), default=at) > size:
            break
        best = at
    return best


def max_jobs(merged: dict) -> tuple[int, dict[int, int]]:
    """[slurm] max_jobs: (the most workers, 0 for none; a cap a size). max_running, the array's throttle before, is read
    as the most workers when max_jobs is unset."""
    given = merged.get("max_jobs") or merged.get("max_running") or 0
    if isinstance(given, dict):
        return 0, {int(size): int(cap) for size, cap in given.items()}
    return int(given), {}


def mix(merged: dict, plans: list, left: int, default: int) -> tuple[list[int], list[str]]:
    """The workers' sizes by the cap (D4): `sizes` largest first, workers of a size until its cap in max_jobs, max_jobs
    or `cores` is reached, then the next; never more slots than `left` shards to run. ([size a worker], the lines that
    say how: a size each, and a warning for a size below a shard's cores.)"""
    sizes = sorted({int(s) for s in merged.get("sizes") or [default]}, reverse=True)
    most, capped = max_jobs(merged)
    budget = int(merged.get("cores") or 0)
    workers: list[int] = []
    used = held = 0
    lines = []
    for size in sizes:
        each, count, why = slots(plans, size), 0, ""
        while True:
            if held >= left:
                why = f"the {left} shard(s) to run have their slots"
            elif size in capped and count >= capped[size]:
                why = f"max_jobs {{ {size} = {capped[size]} }}"
            elif most and len(workers) >= most:
                why = f"max_jobs = {most}"
            elif budget and used + size > budget:
                why = f"cores = {budget}"
            if why:
                break
            workers.append(size)
            count, used, held = count + 1, used + size, held + each
        lines.append(f"{count} × {size} CPUs ({each} shard(s) at once each): stopped by {why}")
    need = max((cores(p) for p in plans), default=1)
    lines += [f"warning: a worker of {size} CPUs is below a shard's {need} cores: its shards run on fewer CPUs than "
              "their threads (slower; the same identities)" for size in sizes if size < need]
    return workers, lines


def _hostnames(listed: str) -> list[str]:
    """Slurm's node list (`n[3-5],n9`) as names, by scontrol; a plain name as itself."""
    if "[" not in listed:
        return [n for n in listed.split(",") if n]
    done = host_run(["scontrol", "show", "hostnames", listed])
    return done.stdout.split() if done.returncode == 0 else []


def spread(merged: dict, left: int, plans: list) -> tuple[list[tuple[str, int]], list[str]]:
    """One worker a node ([slurm] spread): each node's idle CPUs on the partition (sinfo), the nodes holding a job of
    ours left out (squeue), a worker a node with its gap capped at `sizes`' first, largest gaps first, until `cores` or
    the shards to run; a gap below `sizes`' last is left. ([(node, CPUs)], the lines that say how.)"""
    sizes = sorted(int(s) for s in merged.get("sizes") or [cores(max(plans, key=cores))])
    largest, smallest = sizes[-1], sizes[0]
    partition = with_partition(merged).get("partition")              # the workers' own, by their time
    argv = ["sinfo", "-N", "-h", "-o", "%N %C %t"] + (["-p", partition] if partition else [])
    done = host_run(argv)
    if done.returncode != 0:
        raise HeimdallError(f"sinfo failed: {(done.stderr or done.stdout).strip()[-300:]}", where="[slurm] spread")
    ours = host_run(["squeue", "-h", "-u", os.environ.get("USER", ""), "-o", "%N"])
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
        size = min(free, largest)
        if size < smallest or held >= left or (budget and used + size > budget):
            continue
        chosen.append((node, size))
        used, held = used + size, held + slots(plans, size)
    lines = [f"{len(chosen)} worker(s), one a node, {used} CPUs: " + ", ".join(f"{n} {c}" for n, c in chosen),
             f"of the idle gaps sinfo showed ({len(gaps)} node(s), ours left out: {len(taken)}): a snapshot; a gap taken "
             "meanwhile leaves its worker pending on its node"]
    return chosen, lines


def seconds(text: str) -> int:
    """`stop_before`'s "30m", "1h", "90s" or "600" in seconds."""
    text = str(text).strip()
    unit = {"s": 1, "m": 60, "h": 3600}.get(text[-1:].lower(), 0)
    number = text[:-1] if unit else text
    if not number.isdigit():
        raise HeimdallError(f"[slurm] stop_before = {text!r} is no duration", where="[slurm] stop_before",
                            hint='"30m", "1h", "90s", or seconds')
    return int(number) * (unit or 1)


def notes(planned) -> list[str]:
    out = []
    if planned.configuration.parallelism > 1 and not planned.configuration.parallelism_auto:
        out.append(f"parallelism {planned.configuration.parallelism} is not used: a worker runs as many shards at once "
                   "as its CPUs fit ([slurm] sizes)")
    if planned.configuration.seed == "random":
        out.append('seed = "random": each point draws its seed in its job (its provenance records it)')
    return out


def identity_refusals(planned) -> None:
    """What a cluster cannot run as planned, said at --plan too (D8, D9): a threads of 0, resolved on this machine but
    in each point's identity; an image, whose binaries are not the ones this plan hashed."""
    errand, configuration = planned.errand, planned.configuration
    where = f"{errand.path}: {run_name(errand, configuration)} · {configuration.key}"
    if configuration.threads_auto:
        raise HeimdallError("threads = 0 means every core of the machine that plans; on a cluster that is the login "
                            "node's count, not a job's, and threads is in each point's identity", where=f"{where}: threads",
                            hint="set threads to a number, and [slurm] cpus to match it")
    if settings(configuration).get("image"):
        raise HeimdallError("[slurm] image: a job in an image runs the image's binaries, but this plan hashed this "
                            "machine's, so every point would be refused as changed", where=f"{where}: [slurm] image",
                            hint="plan in the image too: its shim on the login node (apptainer run NAME.sif --install-shim "
                                 "~/bin) or its shell (gjallarhorn --image NAME); or leave [slurm] image out")


def refusals(planned, args) -> None:
    """What refuses a submission, said in configuration (before its config/ and its entry are written): no sbatch;
    the latest submission's jobs still pending or running, or not checkable (no squeue, squeue failing) unless
    --force. Nothing for --plan."""
    if getattr(args, "plan", False):
        return
    errand, configuration = planned.errand, planned.configuration
    _need("sbatch")
    live_submission(planned, getattr(args, "force", False), "a second would run the same points in the same folders",
                    hint=f"heimdall runs {tools_point.run_dir(errand, configuration).as_posix()}: where they are; "
                         f"heimdall runs -s {tools_point.run_dir(errand, configuration).as_posix()} cancels them")


def live_submission(planned, force: bool, why: str, *, hint: str, force_hint: str = FORCE_HINT) -> None:
    """The latest submission's jobs still pending or running, or not checkable (no squeue, squeue failing), refuse
    what would run its points again (`why`), unless `force`: a second submission (refusals), or a --here run on the
    login node beside it (session_plan.refusals, K7)."""
    if force or (last := latest(planned)) is None:
        return
    errand, configuration = planned.errand, planned.configuration
    ids = list(launch.recorded(last).get("jobs", {}).values())
    if ids and not host_which("squeue"):
        raise HeimdallError(f"{run_name(errand, configuration)} · {configuration.key}: no squeue here to check the "
                            f"submission {last.name}'s jobs", where=str(last), hint=force_hint)
    try:
        live = bool(ids) and active(ids)
    except HeimdallError as error:
        raise HeimdallError(error.message, where=error.where, hint=force_hint) from None
    if live:
        raise HeimdallError(f"{run_name(errand, configuration)} · {configuration.key}: the submission {last.name} still has "
                            f"jobs pending or running, and {why}", where=str(last), hint=hint)


def submit(planned, args, out=print, entry: str | None = None) -> int:
    """Write a submission's scripts and submit them (--plan: write nothing, print each script and its sbatch line).
    `entry`: the registry entry configuration began for it (configure.commit), given its jobs; else one is begun."""
    errand, configuration = planned.errand, planned.configuration
    merged = settings(configuration)
    rerun, dry = bool(getattr(args, "rerun", False)), bool(getattr(args, "plan", False))
    todo = [p for p in planned.plans if rerun or not is_complete(p)]
    pre = planned.pre if planned.pre is not None and (rerun or not is_complete(planned.pre)) and todo else None
    refusals(planned, args)
    clients = site.checked(merged.get("sync"))   # a client machine.toml does not know: refused before writing
    folder = launch.stamped(run_of(planned))
    if not dry:
        (folder / "logs").mkdir(parents=True)

    def put(path: Path, text: str) -> None:            # a script: written, or under --plan printed (the 2026-11-29 decision)
        if dry:
            out(f"── {path.name} (not written) ──")
            for line in text.rstrip("\n").splitlines():
                out(f"    {line}")
        else:
            write_atomic(path, text)
    name = f"heimdall-{run_name(errand, configuration)}-{configuration.key}"
    jobs: dict[str, tuple[Path, list[str]]] = {}       # job → (its script, its sbatch line once known)
    asked: dict[str, tuple[int, str]] = {}             # job → its CPUs, and how they were reached
    if pre is not None:
        keys = job_settings(merged, "pre")
        asked["pre"] = cpus(merged, "pre", [pre])
        text = script(directives(keys, name=f"{name}-pre", log=folder / "logs" / "pre-%j.log", cpus=asked["pre"][0]),
                      keys, heimdall_run(planned, args, "pre"), title=f"{run_name(errand, configuration)} · {configuration.key}: pre", launched=folder)
        jobs["pre"] = (folder / "pre.sbatch", [])
        put(folder / "pre.sbatch", text)
    every = shards_of(planned.plans)
    spared = {p.point.name for p in planned.plans if p.quorum and not rerun and is_complete(p)}   # its spares run no more
    units = [u for u in every if rerun or not (is_complete(u) or u.point.name.split("/shards/")[0] in spared)]
    said: list[str] = []
    if units:
        keys = job_settings(merged, "points")
        asked["points"] = cpus(merged, "points", every)           # a worker's size when [slurm] sizes is unset
        if merged.get("spread"):
            placed, said = spread(merged, len(units), every)
            groups = [(f"worker-{node}", size, 1, [f"--nodelist={node}"]) for node, size in placed]
        else:
            sizes, said = mix(merged, every, len(units), asked["points"][0])
            groups = [(f"workers-{size}", size, sizes.count(size), []) for size in dict.fromkeys(sizes)]
        if not groups:
            raise HeimdallError(f"{run_name(errand, configuration)} · {configuration.key}: no worker fits", where="[slurm]",
                                hint="; ".join(said) or "[slurm] sizes, cores and max_jobs")
        signal = [f"--signal=B:USR1@{seconds(merged['stop_before'])}"] if merged.get("stop_before") else []
        since = time.time()                                       # a worker's --rerun: what completed before it
        for label, size, count, extra in groups:
            log = folder / "logs" / (f"{label}-%A_%a.log" if count > 1 else f"{label}-%j.log")
            text = script(directives(keys, name=f"{name}-{label}", log=log, cpus=size,
                                     array=f"1-{count}" if count > 1 else "") + extra + signal,
                          keys, heimdall_run(planned, args, "points", since=since),
                          title=f"{run_name(errand, configuration)} · {configuration.key}: {label}", worker=label,
                          submission=folder, launched=folder)
            jobs[label] = (folder / f"{label}.sbatch", [])
            put(folder / f"{label}.sbatch", text)
    keys = job_settings(merged, "finish")
    asked["finish"] = cpus(merged, "finish", [])
    text = script(directives(keys, name=f"{name}-finish", log=folder / "logs" / "finish-%j.log", cpus=asked["finish"][0]),
                  keys, heimdall_run(planned, args, finish_stages(configuration)), title=f"{run_name(errand, configuration)} · {configuration.key}: finish",
                  submission=folder, launched=folder)
    jobs["finish"] = (folder / "finish.sbatch", [])
    put(folder / "finish.sbatch", text)
    if clients:                                            # design 19 P5: after the finish job, whatever it did
        keys = job_settings(merged, "sync_job")
        q = shlex.quote
        run = records_root() / tools_point.run_dir(errand, configuration)
        text = script(directives(keys, name=f"{name}-sync", log=folder / "logs" / "sync-%j.log", cpus=1), keys,
                      [q(str(heimdall_root() / "framework" / "bin" / "heimdall")), "runs", "--sync", q(str(run))],
                      title=f"{run_name(errand, configuration)} · {configuration.key}: sync", launched=folder)
        jobs["sync"] = (folder / "sync.sbatch", [])
        put(folder / "sync.sbatch", text)

    for note in notes(planned):
        out(f"note: {note}")
    out(f"{run_name(errand, configuration)} · {configuration.key}: {len(todo)} point(s) to run of {len(planned.plans)}"
        + (f", {len(units)} shard(s)" if len(units) != len(todo) else "")
        + (", and the pre tools" if pre is not None else "") + f" → {folder}" + (" (not made)" if dry else ""))
    for line in said:
        out(f"  workers: {line}")
    if not todo:
        out("every point is complete: only the finish job (combined groups, post tools, plots)")
    for job, (count, how) in asked.items():
        out(f"  {job}: {count} CPU{'s' if count != 1 else ''}{how}")
    ids: dict[str, str] = {}
    forced = bool(getattr(args, "force", False))
    if forced and not dry:
        out("--force: the previous submission's jobs were not checked")
    expected = {**({"pre": {"pre": 1}} if "pre" in jobs else {}),
                **({"points": {label: count for label, _, count, _ in groups}} if units else {}),
                "finish": {"finish": 1}, **({"sync": {"sync": 1}} if clients else {})}
    record = {"stamp": folder.name, "scheduler": "slurm", "state": "submitting", "forced": forced, "jobs": ids,
              "sbatch": {}, "sync": clients}               # Slurm's own; the launch's is its launch.json (design 29 P2.1)

    def keep(state: str) -> None:                      # written before the first sbatch, after each: the guard reads it
        record.update(state=state, jobs=dict(ids), sbatch={job: argv for job, (_, argv) in jobs.items() if argv})
        write_atomic(folder / RECORD, tomli_w.dumps(record))

    if not dry:
        launch.begin(run_of(planned), launch.fields(          # each shard's events: its progress (round 47 P2)
            planned, "slurm", list(expected), expected, units=every, todo=todo,
            sets=getattr(args, "overrides", None) or [], rerun=rerun,
            spares=[s.point.name for p in planned.plans if p.quorum for s in p.shards[p.quorum:]]), folder)   # V596
        keep("submitting")
    workers = [job for job in jobs if job not in ("pre", "finish", "sync")]
    for job, (path, _) in jobs.items():                # the workers after the pre job, the finish after every worker
        argv = ["sbatch", "--parsable"]
        after = ((["pre"] if "pre" in jobs else []) if job in workers else workers if job == "finish"
                 else ["finish"] if job == "sync" else [])
        if after:
            kind = "afterany" if job in ("finish", "sync") else "afterok"
            argv += [f"--dependency={kind}:" + ":".join(ids.get(a, f"<{a}>") for a in after), "--kill-on-invalid-dep=yes"]
        argv.append(str(path))
        jobs[job] = (path, argv)
        if dry:
            out("  " + " ".join(argv))
            continue
        try:
            ids[job] = _sbatch(argv)
        except HeimdallError:
            if ids and host_which("scancel"):          # no half a chain left queued
                host_run(["scancel", *ids.values()])
            keep("failed")
            raise
        keep("submitting")
        out(f"  {job}: job {ids[job]}")
    if dry:
        out("dry run: nothing written, nothing submitted")
        return 0
    keep("submitted")
    given = {"jobs": list(ids.values()), "submission": str(folder), "points": len(todo)}
    if entry is None or not runs.update(entry, **given):                 # V184
        runs.begin(runs.new_id(), {**entry_fields(planned), **given})
    out(f"heimdall runs {tools_point.run_dir(errand, configuration).as_posix()}: where they are")
    return 0


# ── a submission's state and its cancelling: heimdall runs <A>/<E>/<R>, heimdall runs -s ───────────────────────────────────────────────────────────────────────

_TASKS = re.compile(r"^(\d+)(?:_(\d+|\[[^\]]*\]))?$")


def tasks_of(job_id: str) -> tuple[str, list[int] | None]:
    """'102_3' → ('102', [3]); '102_[3-5,7%2]' → ('102', [3, 4, 5, 7]); '101' → ('101', None)."""
    match = _TASKS.match(job_id.strip())
    if not match:
        return job_id.strip(), None
    job, part = match.group(1), match.group(2)
    if part is None:
        return job, None
    if part.isdigit():
        return job, [int(part)]
    found = []
    for piece in part.strip("[]").split("%")[0].split(","):
        low, _, high = piece.partition("-")
        if low.isdigit():
            found += list(range(int(low), int(high or low) + 1))
    return job, found


def _states(ids: list[str]) -> dict:
    """(job, task or None) → a short state, from sacct (what ended) under squeue (what has not)."""
    states: dict = {}
    if host_which("sacct"):
        done = host_run(["sacct", "-n", "-P", "-X", "-j", ",".join(ids), f"--format={SACCT}"])
        for line in done.stdout.splitlines():
            fields = line.split("|")
            if len(fields) < 4:
                continue
            job, found = tasks_of(fields[0])
            state = fields[1].split()[0] if fields[1] else "?"
            text = state + (f" exit {fields[2]}" if state not in ("COMPLETED", "PENDING", "RUNNING") else "") + \
                (f" {fields[3]}" if state not in ("PENDING",) else "")
            for task in found or [None]:
                states[(job, task)] = text
    if host_which("squeue"):
        done = host_run(["squeue", "-h", "-o", SQUEUE, "-j", ",".join(ids)])
        for line in done.stdout.splitlines() if done.returncode == 0 else []:
            fields = line.split("|")
            if len(fields) < 4:
                continue
            job, found = tasks_of(fields[0])
            text = f"{fields[1]} {fields[2]} {fields[3]}" if fields[1] == "RUNNING" else f"{fields[1]} {fields[3]}"
            for task in found or [None]:
                states[(job, task)] = text
    return states


def submissions_of(run: Path) -> list[Path]:
    """A Run's Slurm submissions, records/<A>/<E>/<R>/launches/<stamp>/ (an older cluster/<stamp>/) holding a jobs.toml,
    oldest first (a --plan's has none)."""
    return launch.of_run(run, slurm=True)


def submissions(errand, configuration) -> list[Path]:
    """A configuration's submissions in every Run of its errand, records/<A>/<run_folder or name>/*/cluster/*/, read
    from their jobs.toml (its configuration and config), oldest first by stamp: no plan, so an errand edited since
    (a new baseline, a new Run) still finds them."""
    runs_of = records_root() / errand.assignment / (configuration.run_folder or errand.name)
    found = []
    for run in sorted(p for p in runs_of.glob("*") if p.is_dir()) if runs_of.is_dir() else []:
        for folder in submissions_of(run):
            record = launch.recorded(folder)
            if record.get("configuration") == configuration.key and Path(record.get("config", "")) == Path(errand.path):
                found.append(folder)
    return sorted(found, key=lambda p: p.name)


def _given_points(run: Path) -> dict[str, dict]:
    """A Run's points as configuration recorded them, config/<point>/point.toml (its stages' left out)."""
    out = {}
    for path in sorted((run / "config").glob("*/point.toml")):
        try:
            given = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            continue
        if "stage" not in given:
            out[path.parent.name] = given
    return out


def recorded_complete(run: Path, name: str, given: dict) -> bool:
    """A point complete by its record alone: points/<name>/.complete (through a library link) holds what configuration
    recorded, its library key (point.toml keeps its first 16 characters) or else its identity."""
    try:
        text = (run / "points" / name / ".complete").read_text(encoding="utf-8").strip()
    except OSError:
        return False
    if given.get("library"):
        return text.startswith(given["library"])
    return bool(given.get("identity")) and text == given["identity"]


def counts(folder: Path) -> tuple[int, int]:
    """A submission's points complete by their markers, and its Run's points (configuration's point.toml files)."""
    run = folder.parent.parent
    given = _given_points(run)
    return sum(recorded_complete(run, name, g) for name, g in given.items()), len(given)


def ended(code: int) -> bool:
    """The finish job's end (audit C4): its submission's registry entry given its verdict and counts from the markers,
    `done` when every point is complete and the job exited 0, else `failed: k of n points complete`. Whether an entry
    was written; nothing outside a finish job."""
    folder = os.environ.get(SUBMISSION_VAR)
    if not folder or os.environ.get(WORKER_VAR):            # a worker knows its submission too (round 47 P1)
        return False
    complete, total = counts(Path(folder))
    verdict = "done" if code == 0 and complete == total else f"failed: {complete} of {total} points complete"
    written = False
    for entry in runs.entries():
        if entry.cluster and entry.submission == folder and entry.verdict != "cancelled":
            written |= runs.update(entry.id, code=code, verdict=verdict, finished=round(time.time(), 3),
                                   points_completed=complete, points_total=total)
    return written


def submission_log(target: str) -> Path | None:
    """`heimdall log <A>/<E>/<R>/launches[/<stamp>[/<job>]]` (design 19 P2; an older Run's cluster/): a Slurm job's log, `<job>` its file's name
    without `.log` (`workers-4-102_3`, `finish-105`) or its start; a submission's logs folder when none is named, its
    latest submission's when no stamp is. None when the target names no submission."""
    parts = [part for part in target.split("/") if part]
    path = Path(target).expanduser()
    if (path.is_absolute() or path.exists()) and path.resolve().is_relative_to(records_root().resolve()):
        parts = list(path.resolve().relative_to(records_root().resolve()).parts)
    if len(parts) < 4 or parts[3] not in (launch.OLD_FOLDER, launch.FOLDER):
        return None
    folder = records_root() / Path(*parts[:4])
    stamps = sorted(p for p in folder.glob("*") if (p / "logs").is_dir()) if folder.is_dir() else []
    if not stamps:
        raise HeimdallError(f"{'/'.join(parts[:3])} has no Slurm submission", where=str(folder))
    given = len(parts) > 4 and (folder / parts[4] / "logs").is_dir()      # else a job of the latest submission
    stamp = folder / parts[4] if given else stamps[-1]
    rest = [p for p in parts[5 if given else 4:] if p != "logs"]
    if not rest:
        return stamp / "logs"
    found = sorted(stamp.glob(f"logs/{rest[0].removesuffix('.log')}*.log"))
    if len(found) != 1:
        raise HeimdallError(f"'{rest[0]}' names {len(found) or 'no'} log{'s' if len(found) != 1 else ''} of the submission",
                            where=str(stamp / "logs"), hint=", ".join(p.stem for p in sorted(stamp.glob("logs/*.log")))
                            or "its jobs have not started")
    return found[0]


def status(folder: Path, out=print) -> int:
    """Each point of a submission (its folder): complete (its marker against its point.toml) or to run; then what Slurm
    says of each job, a worker array's each task (a submission before workers: its points array's)."""
    record = launch.recorded(folder)
    run = folder.parent.parent
    given = _given_points(run)
    complete = sum(recorded_complete(run, name, g) for name, g in given.items())
    ids = record["jobs"]
    states = _states(list(ids.values())) if ids else {}
    shown = f"{run.relative_to(records_root()) if run.is_relative_to(records_root()) else run} · {record['configuration']}"
    out(f"{shown}: submission {record['stamp']} ("
        + (", ".join(f"{job} {job_id}" for job, job_id in ids.items()) or record.get("state", "no jobs")) + ")")
    workers = {job: sorted({t for (j, t) in states if j == job_id and t is not None}) or [None]
               for job, job_id in ids.items() if job not in ("pre", "finish", "sync")}
    width = max([len(n) for n in record["points"]] + [len(f"{j}_{t}") for j, ts in workers.items() for t in ts] + [6])
    counts: dict[str, int] = {}

    def line(label: str, state: str, log: Path | None = None) -> None:
        word = state.split()[0].lower() if state else "unknown"
        counts[word] = counts.get(word, 0) + 1
        failed = word in ("failed", "timeout", "out_of_memory", "cancelled", "node_fail")
        out(f"  {label:<{width}}  {state or 'unknown'}" + (f"   log: {log}" if failed and log else ""))

    for point in record["points"]:
        if point not in given:
            out(f"  {point:<{width}}  not in the Run any more")
        else:
            out(f"  {point:<{width}}  " + ("complete" if recorded_complete(run, point, given[point]) else "to run"))
    if "pre" in ids:
        line("pre", states.get((ids["pre"], None), ""), next(folder.glob(f"logs/pre-{ids['pre']}.log"), None))
    for job, tasks in workers.items():
        job_id = ids[job]
        for task in tasks:
            line(job if task is None else f"{job}_{task}", states.get((job_id, task), states.get((job_id, None), "")),
                 folder / "logs" / (f"{job}-{job_id}.log" if task is None else f"{job}-{job_id}_{task}.log"))
    line("finish", states.get((ids.get("finish", ""), None), ""),
         next(folder.glob(f"logs/finish-{ids.get('finish', '')}.log"), None))
    if "sync" in ids:
        line("sync", states.get((ids["sync"], None), ""), next(folder.glob(f"logs/sync-{ids['sync']}.log"), None))
    for client, said in (record.get("synced") or {}).items():          # design 19 P5: each client's outcome
        out(f"  synced to {client}: {said}")
    out(", ".join(f"{n} job(s) {w}" for w, n in counts.items()) + f"; {complete} of {len(given)} point(s) complete")
    return 0


def stop(folder: Path, force: bool = False, out=print) -> int:
    """`heimdall runs -s` on a submission (design 29 P5.2): a launch's first stop is an ask (its running jobs end their
    points cleanly, partial outputs kept, a rerun resumes; one not yet started begins nothing), naming what it stops;
    a second, `--force`, or an older submission (no launch.json) is `scancel`."""
    if force or not (folder / launch.LAUNCH).is_file() or (launch.read(folder).get("asks") or {}).get("stop"):
        return cancel(folder, out)
    from .launch_read import Reader
    launch.ask(folder, "stop", by="heimdall runs -s")
    seen, run = Reader(folder).read(), folder.parent.parent
    jobs, points = [j.id for j in seen.jobs if j.state == "running"], [r.point for r in seen.running]
    shown = f"{run.relative_to(records_root()) if run.is_relative_to(records_root()) else run}"
    few = lambda names: ", ".join(names[:6]) + (f", … ({len(names)})" if len(names) > 6 else "")   # noqa: E731
    out(f"{shown}: asked the submission {folder.name} to stop: {len(jobs)} job(s) running" + (f" ({few(jobs)})" if jobs else "")
        + f" end their {len(points)} running point(s) cleanly" + (f" ({few(points)})" if points else "")
        + " within a heartbeat, partial outputs kept; a job not yet started begins nothing")
    out(f"heimdall runs -s {shown} again, or with --force, scancels its jobs at once")
    return 0


def cancel(folder: Path, out=print) -> int:
    """scancel a submission's jobs (its folder)."""
    _need("scancel")
    record = launch.recorded(folder)
    ids = list(record["jobs"].values())
    run = folder.parent.parent
    shown = f"{run.relative_to(records_root()) if run.is_relative_to(records_root()) else run} · {record['configuration']}"
    if ids:
        done = host_run(["scancel", *ids])
        if done.returncode != 0:
            raise HeimdallError(f"scancel failed: {(done.stderr or done.stdout).strip()[-300:]}", where=str(folder))
    out(f"{shown}: cancelled the submission {folder.name} (jobs {' '.join(ids) or 'none'})")
    for entry in runs.entries():                                 # its registry entry (V184)
        if entry.cluster and entry.submission == str(folder):
            runs.update(entry.id, verdict="cancelled", finished=round(time.time(), 3))
    return 0
