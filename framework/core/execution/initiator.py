"""The initiator, steps 1–6 (design 01 § The initiator; 02 § The tree, § attempts.jsonl): `heimdall run`'s part before
the overseer. It plans the request, writes the Run's `configs/`, builds the task graph into `live/work.db` (a new one,
or added to the last launch's with its history kept), begins the attempt in `logs/`, and on Slurm makes the Run's
CurveZMQ keys. `start` is step 7 (the overseer started, detached) and `follow` step 8 (what was launched, and with
`--wait` the overseer's state as plain lines until the end, A13). A launch that began and never ended is closed
`lost` by the next one, in `attempts.jsonl` and in `work.db`.

Each file is written whole and renamed in, so a launch stopped between any two steps leaves the Run as it was before
it or with a step's whole result, never a half-written file. Once step 4 is done the initiator writes nothing in
`live/` again. A launch is refused while the last one may still be live (R1): its overseer's state still moving, Slurm
still listing its job, or its lock held. That check runs once planning is done, before anything is written (so a
refused launch leaves the live one's `configs/` whole), and again before `work.db` is renamed in."""

from __future__ import annotations

import fcntl
import getpass
import hashlib
import json
import math
import os
import shutil
import socket
import subprocess
import sys
import time
import uuid as uuidlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import msgspec

from core.errand import schema
from core.execution import settings as runs_settings
from core.execution import asks, sizing, workdb
from core.logging import state as statemod
from core.logging.progress import described
from core.logging.rate import duration
from core.primitives import fileio
from core.primitives.errors import HeimdallError
from core.primitives import paths, processes
from core.primitives.paths import heimdall_root, records_root, results_root
from core.primitives.spec import encode
from core.tools import graph as graphmod, library, planning, record, record_snapshot, tools_point

#: The steps, in order; `initiate`'s `hook` is called with each name once the step is done.
STEPS = ("configure", "configs", "graph", "workdb", "attempt", "keys")
CONFIGS, LIVE, LOGS, KEYS = "configs", "live", "logs", Path("run") / "keys"
ATTEMPTS = "attempts.jsonl"
LIVE_HINT = "a launch of this Run is still live: heimdall runs -s {aer}"


@dataclass
class Run:
    """What a launch made: the Run's `<A>/<E>/<R>`, its records folder, its uuid, the attempt and each task's number."""
    aer: str
    record: Path
    uuid: str
    attempt: int
    tasks: dict[str, int] = field(default_factory=dict)
    skipped: int = 0                                   # points complete before the launch: not enqueued
    scheduler: str = "direct"
    slurm: dict | None = None                          # the merged [slurm] of a Slurm launch
    workers: dict = field(default_factory=dict)        # a Slurm launch's workers a size (P0d)
    stage_cpus: dict = field(default_factory=dict)     # a Slurm launch's stage foremen's CPUs a stage
    overseer_cpus: int = 0
    notes: list = field(default_factory=list)          # lines `follow` says after the launch's own


def initiate(request, key: str | None, *, argv: list[str], scheduler: str = "direct", intensity: int = 2,
             packaging: str = "normal", slurm: dict | None = None, lost_after: float = 60.0,
             hook: Callable[[str], None] | None = None, sleep: Callable[[float], None] = time.sleep,
             checks=None, notices: list[dict] | None = None, chain_pid: int | None = None,
             needs: list[dict] | None = None, say: Callable[[str], None] = lambda line: None) -> Run:
    """Steps 1–6 for `request` (core.tools.request.RunRequest) and its configuration `key`. `checks`: the plot checks
    (`planning.build_plans`'), handed in by `run`. `notices`: the launch's own, which the overseer logs at its start
    (`{code, args, crit}`; `run`'s `run.beside_live`). `slurm`: the merged
    `[slurm]` settings on a Slurm launch (None: direct). `lost_after`: how long the initiator watches a last overseer's
    state for a sign of life, which `say` tells. `hook(step)`: called after each step (a test stops the launch there). `needs`: the chain's
    launches this one waits for, `{aer, attempt, rule}` (`chain.unmet`)."""
    hook = hook or (lambda step: None)
    # 1. configure
    planned = planning.build_plans(request, key, checks=checks)
    if not planned.every:
        raise HeimdallError(f"{request.config} {key}: no point to run")
    planning.refusals(request, planned)                # before anything is written (today's session_plan.refusals)
    paths.ask_keep(request.keep)
    kept = sorted(paths.keep())
    if "logs" in kept:
        intensity = max(intensity, 4)                 # whole tool output, as --intensity verbose
    if "journal" in kept:
        intensity = max(intensity, 5)                 # all event records in the attempt's logstreams
    options = {"keep": kept, "restat": request.restat, "redraw": request.redraw,
               "rerun_since": time.time() if request.rerun is True else request.rerun or 0}
    if scheduler == "slurm" and slurm is None:
        from core.execution import slurm as slurmmod
        slurm = slurmmod.settings(planned.configuration)
    folders = tools_point.run_folders(planned.errand, planned.configuration)
    run = folders.record
    aer = run.relative_to(records_root()).as_posix()
    seen = check_live(run / LIVE, aer, _run_id(run / LIVE), lost_after=lost_after, sleep=sleep,
                      say=say)
    refuse_fewer(run / LIVE, planned, request.rerun or False)
    hook("configure")
    # 2. the Run's inputs
    paths.check_free([records_root(), results_root()], "a run")      # V443: before anything is written
    if planned.configuration.serial_removal:           # an o: the points the config has not, out of its Run
        remove_points(folders, planned.configuration.serial_removal)
    write_configs(planned, run)
    # the library's points linked, and the shards it holds; a shard to be made is linked by its worker
    held = [s for p in planned.every for s in p.shards if s.library and record.is_complete(s)]
    pooled = library.pool([*planned.every, *held], planned.errand, request.rerun or False)
    hook("configs")
    # 3. the task graph
    overseer = overseer_cpus(slurm) if slurm is not None else None
    built = graph_of(request, planned, slurm)
    staffing = workers_of(planned, slurm)
    staffing["notices"] = [*staffing["notices"], *(notices or [])]
    if slurm is not None:                              # Q2 a: a task no foreman job can hold, refused before writing
        from core.execution import slurm as slurmmod
        slurmmod.refuse_too_large(built.tasks, [int(s) for s in staffing["workers"]])
    hook("graph")
    # 4. work.db
    began = int(time.time() * 1000)
    widths = id_widths(slurm, [t.cores for t in built.tasks], workers=staffing["most"])
    made = write_workdb(run / LIVE, built, aer=aer, scheduler=scheduler, argv=argv, intensity=intensity,
                        packaging=packaging, began=began, widths=widths, since=seen,
                        weights=planned.configuration.stage_weights, staffing=staffing, options=options)
    hook("workdb")
    # 5. the attempt
    skipped = sum(row.state == "complete" for row in built.points)
    begin(run, made, scheduler=scheduler, argv=argv, intensity=intensity, packaging=packaging, widths=widths,
          enqueued=len(made.tasks), skipped=skipped, chain_pid=chain_pid, needs=needs)
    hook("attempt")
    # 6. keys
    if scheduler == "slurm":
        write_keys(run / KEYS)
    hook("keys")
    made.skipped = skipped
    made.scheduler, made.slurm = scheduler, slurm
    made.notes.extend(planned.configuration.serial_lines)      # the Run its baseline chose (auto-serial), as today said
    made.notes.extend(pooled)
    for line in (library.own_line(planned.every, planned.configuration),          # today's session said them once a run
                 library.existing_line(planned.every, planned.configuration)):
        if line:
            made.notes.append(line)
    if "document" in made.tasks and planned.errand.plot:         # graph.build's `document`: nothing drawn
        made.notes.append(f"plot: not drawn (no plot stage): heimdall draw {aer} draws it")
    if slurm is not None:
        made.workers = {int(k): int(v) for k, v in staffing["workers"].items()}
        made.overseer_cpus = overseer or 1
        made.stage_cpus = {}
        for task in built.tasks:
            if task.place == "stage":
                made.stage_cpus[task.stage] = max(made.stage_cpus.get(task.stage, 1), task.cores)
    return made


def graph_of(request, planned, slurm: dict | None) -> graphmod.Graph:
    """The tasks a launch of `planned` would have, what is complete left out."""
    rerun = request.rerun or False
    aer = tools_point.run_folders(planned.errand, planned.configuration).record.relative_to(records_root()).as_posix()
    return graphmod.build(planned, planning.stages_of(request, planned.configuration), aer=aer,
                          done=lambda plan: not record.stale(plan, rerun),
                          filled=lambda folder: (folder / tools_point.STAMP).exists(),
                          overseer_cpus=overseer_cpus(slurm) if slurm is not None else None,
                          max_requeues=int(runs_settings.runs()["requeues"]), sync=bool(slurm and slurm.get("sync")))


# ── 2. configs/ ───────────────────────────────────────────────────────────────────────────────────────────

def remove_points(folders, names: list[str]) -> list[str]:
    """An `o`'s removal (doc:errand-file; today's `configure.remove_points`), before the launch writes its configs/:
    each point the config no longer has taken out of its Run. A pooled point: its links (`library.unlink`; the entry
    stays); one of the Run's own: its one folder (G14 a) and its results. Its configs/ folder goes as configs/ is
    written anew, its line in points.json when the overseer writes it. The names removed."""
    for name in names:
        if not library.unlink(folders, name):
            for at in (folders.points / name, folders.results / "points" / name):
                shutil.rmtree(at, ignore_errors=True)
    return list(names)


def write_configs(planned, run: Path) -> Path:
    """The Run's `configs/` (02 § The tree; today's `config/` snapshot): staged in `configs.new/`, then renamed in.
    A point whose identity is unchanged keeps its folder of the last launch."""
    target, staged = run / CONFIGS, run / f"{CONFIGS}.new"
    shutil.rmtree(staged, ignore_errors=True)
    record_snapshot.write_snapshot(planned.errand, planned.configuration, planned.every, planning.given_stages(planned),
                                   target=staged, old=target)
    if target.exists():                                # a relaunch: the old one aside, the new one in, the old gone
        aside = run / f"{CONFIGS}.old.{os.getpid()}"
        os.rename(target, aside)
        os.rename(staged, target)
        shutil.rmtree(aside)
    else:
        os.rename(staged, target)
    _fsync_folder(run)
    return target


# ── 4. work.db ────────────────────────────────────────────────────────────────────────────────────────────

def write_workdb(live: Path, built, *, aer: str, scheduler: str, argv: list[str], intensity: int, packaging: str,
                 began: int, widths: dict, since: "Seen | None" = None, weights: dict | None = None,
                 staffing: dict | None = None, options: dict | None = None) -> Run:
    """`live/work.db`: written to `work.db.new` (a copy of the last launch's, when there is one, its history kept) in
    one transaction, then renamed in. Refused while the last launch may be live: `check_live` again, against what
    step 1's check saw (`since`), so a launch begun between the two refuses too."""
    live.mkdir(parents=True, exist_ok=True)
    db, new = live / "work.db", live / "work.db.new"
    last: dict[str, str] = {}
    if db.is_file():
        reader = workdb.read_only(db)
        last = workdb.meta(reader)
        before = reader.execute("SELECT max(launch) FROM launches").fetchone()[0]
        reader.close()
    run_id = last.get("run") or str(uuidlib.uuid4())
    check_live(live, aer, run_id if last else None, lost_after=0, sleep=lambda seconds: None, since=since)
    if last and before is not None:                    # no overseer is live: what waits was asked of the last one
        asks.left_over(live.parent, before)
    for stale in (new, new.with_name("work.db.new-wal"), new.with_name("work.db.new-shm"),
                  new.with_name("work.db.new-journal")):
        stale.unlink(missing_ok=True)
    if last:
        shutil.copyfile(db, new)
    try:
        conn = workdb.open_db(new, create=not last)
        with workdb.transaction(conn):
            if not last:
                workdb.set_meta(conn, run=run_id, aer=aer, created=fileio.iso(), format="1",
                                heimdall=record.git_state(heimdall_root()).get("revision", ""))
            conn.execute("UPDATE launches SET ended = ?, verdict = 'lost' WHERE ended IS NULL", (began,))
            release(conn, began)
            attempt = workdb.add_launch(conn, scheduler=scheduler, argv=argv, intensity=intensity,
                                        packaging=packaging, began=began)
            workdb.set_meta(conn, id_widths=widths, stage_weights=weights or {})   # the run's progress (04)
            if staffing is not None:                   # a foreman's workers and how (P0d), [local]'s cpus and nice; the order
                workdb.set_meta(conn, workers=staffing["workers"], workers_how=staffing["how"],
                                local=staffing["local"], notices=staffing["notices"],
                                task_order=staffing["task_order"])
            workdb.set_meta(conn, run_options=options or {})
            numbers = workdb.add_graph(conn, built, attempt, encode)
        conn.execute("PRAGMA journal_mode=DELETE")     # one whole file, no -wal beside it: what readers open
        conn.close()
        with open(new, "rb") as handle:
            os.fsync(handle.fileno())
        os.replace(new, db)
        _fsync_folder(live)
    finally:
        new.unlink(missing_ok=True)
    return Run(aer, live.parent, run_id, attempt, numbers)


def release(conn, now: int) -> list[str]:
    """What the last launch's workers held, back in the queue: no launch is live (checked twice), so no holder of it
    may yet commit. Each goes back as a staff requeue (cause `lost`, no try) with its open try ended; Recovery then
    finds done each whose unit holds its identity (a commit whose `.complete` was written, its `done` never
    published). Their names."""
    names = []
    for task, name, fence in conn.execute("SELECT task, name, fence FROM tasks WHERE state IN "
                                          "('leased','running','committing','suspect')").fetchall():
        conn.execute("""UPDATE tries SET ended = ?, verdict = 'requeued', cause = 'lost'
                        WHERE task = ? AND fence = ? AND ended IS NULL""", (now, task, fence))
        workdb.transition(conn, task, "ready", fence, cause="lost")
        names.append(name)
    return names


def refuse_fewer(live: Path, planned, rerun) -> None:
    """A launch that leaves out a shard its point has done: a merge would count it for one it has not,
    and the count of shards done could pass its shards. A point that is complete, and so is not made again, may."""
    if not (live / "work.db").is_file():
        return
    reader = workdb.read_only(live / "work.db")
    try:
        done: dict[str, list[str]] = {}
        for point, name in reader.execute("SELECT point, name FROM tasks WHERE stage = 'points' AND state = 'done' "
                                          "AND point IS NOT NULL ORDER BY task").fetchall():
            done.setdefault(point, []).append(name)
        had = dict(reader.execute("SELECT point, shards FROM points").fetchall())
    finally:
        reader.close()
    for plan in planned.every:
        name = plan.point.name
        names, had_done = graphmod.shard_names(plan), done.get(name, ())
        left = [n for n in had_done if n not in names]
        if left and (len(had_done) > len(names) or record.stale(plan, rerun)):
            tags = [n.rsplit("/", 1)[-1] for n in left]
            whole = left == [name]
            raise HeimdallError(
                f"{name} was made whole, and this launch makes it of {len(names)} shards" if whole else
                f"{name} has {len(had_done)} of its {had.get(name, '?')} shards done, {len(left)} of which this launch "
                f"leaves out: {', '.join(tags[:4])}{' …' if len(tags) > 4 else ''}", where=str(live.parent),
                hint="--new-serial makes a Run of its own of it; this one goes on with "
                                              + ("the point whole" if whole else f"{had.get(name, '?')} shards or more"))


@dataclass(frozen=True)
class Seen:
    """What a live check saw of a last launch: whether it had an endpoint, and its state's `seq`."""
    endpoint: bool
    seq: int | None


def _run_id(live: Path) -> str | None:
    """The Run's uuid from its published `work.db`; None for a first launch."""
    if not (live / "work.db").is_file():
        return None
    reader = workdb.read_only(live / "work.db")
    try:
        return workdb.meta(reader).get("run")
    finally:
        reader.close()


def check_live(live: Path, aer: str, run_id: str | None, *, lost_after: float, sleep: Callable[[float], None],
               since: Seen | None = None, say: Callable[[str], None] = lambda line: None) -> Seen:
    """Design 01's three signs of a live launch (R1), any one refusing: a job `heimdall-<uuid8>` in `squeue` (on a
    Slurm site, failing closed); a held `live/overseer.lock`; an `overseer.state` whose `seq` moves while the initiator
    watches it `lost_after`, said by `say`, when a `live/endpoint` is there and its overseer is not known to be gone.
    Run before anything is written (step 1) and again at step 4 with `since`, step 1's sight: an endpoint new since
    then, or a `seq` moved since then, refuses too."""
    signs = []
    endpoint = (live / "endpoint").exists()
    seq = _seq(live / "overseer.state")
    asked = run_id is not None and bool(paths.host_which("squeue"))
    if asked:
        name = f"heimdall-{run_id[:8]}"
        done = paths.host_run(["squeue", "-h", "--name", name, "-o", "%i"], timeout=60)
        if done.returncode != 0:
            said = (done.stderr or done.stdout).strip()
            raise HeimdallError(f"squeue failed: {said[-300:] or f'exit {done.returncode}'}",
                                hint=f"Slurm could not say whether {name} still runs; try again once it answers")
        if done.stdout.strip():
            signs.append(f"Slurm lists {name}: {' '.join(done.stdout.split())}")
    if (live / "overseer.lock").exists():
        fd = os.open(live / "overseer.lock", os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            signs.append("live/overseer.lock is held")
        finally:
            os.close(fd)
    if endpoint and not signs:
        if since is None and not _overseer_gone(live, asked):
            say(f"{aer}: its last overseer left no end, and may be at work: watching its state for {lost_after:g} s")
            sleep(lost_after)
        if _seq(live / "overseer.state") != seq:
            signs.append(f"its overseer's state moved within {lost_after:g} s")
        elif since is not None and (not since.endpoint or since.seq != seq):
            signs.append("an overseer began, or its state moved, since this launch's first check")
    if signs:
        raise HeimdallError(LIVE_HINT.format(aer=aer), where=str(live), hint="; ".join(signs))
    return Seen(endpoint, seq)


def _overseer_gone(live: Path, asked: bool) -> bool:
    """Whether the last overseer is known to be gone, its lock being free: a job that Slurm, `asked`, does not list, or
    a process that is not on this host. False when nothing here can tell."""
    last = next((line.get("overseer") or {} for line in reversed(attempts(live.parent / LOGS / ATTEMPTS))
                 if line.get("kind") == "submitted"), {})
    if last.get("job"):
        return asked
    return bool(last.get("pid")) and last.get("host") == socket.gethostname() and not processes.started(int(last["pid"]))


def _seq(path: Path) -> int | None:
    try:
        return msgspec.msgpack.decode(path.read_bytes()).get("seq")
    except (OSError, msgspec.DecodeError, AttributeError):
        return None


def overseer_cpus(slurm: dict) -> int:
    """`[slurm.overseer] cpus` of the merged `[slurm]`, its default run.toml's (`slurm_overseer.cpus`)."""
    given = (slurm.get("overseer") or {}).get("cpus")
    return int(given if given is not None else schema.default("slurm_overseer", "cpus"))


def workers_of(planned, slurm: dict | None) -> dict:
    """A foreman's workers (P0d, V663). Direct: `f00`'s, by `[local]` (`sizing.direct`), with its CPUs and nice.
    Slurm: a foreman job's, a `[slurm] sizes` entry each (`sizing.slots`); `[local]` is not read. `most`: the
    largest, for the id widths."""
    from core.tools import tools as toolsmod
    units = toolsmod.shards_of(planned.every)          # a sharded point's tasks are its shards (today's `units`)
    if slurm is None:
        settings, notices = sizing.local(planned.configuration)
        count, how, cpus = sizing.direct(units, settings)
        return {"workers": count, "how": how, "most": count, "notices": notices, "task_order": settings["task_order"],
                "local": {"cpus": cpus, "nice": int(settings.get("nice", 0))}}
    sizes = [int(s) for s in slurm.get("sizes") or [slurm.get("cpus") or max(
        (tools_point.cores(p) for p in units), default=1)]]
    by_size = sizing.slurm_workers(units, sizes)
    how = ", ".join(f"{size} CPUs: {n} ({sizing.said(units, n, size)})" for size, n in by_size.items())
    return {"workers": {str(k): v for k, v in by_size.items()}, "how": how, "most": max(by_size.values()),
            "notices": [], "local": {}, "task_order": slurm.get("task_order") or schema.default("slurm", "task_order")}


def id_widths(slurm: dict | None, cores: list[int], *, workers: int) -> dict[str, int]:
    """01 § Names: the digits of the attempt's most foremen and of the most workers a foreman may have, each at least
    2. Direct: one foreman (`f00`) with `workers`. Slurm: 1 + the foremen `[slurm] max_jobs` allows (a cap a size
    summed; none: one a task) × (1 + `replace`), and `workers` the largest size's (P0d: `slots`)."""
    if slurm is None:
        foremen, slots = 1, workers
    else:
        given = slurm.get("max_jobs") or slurm.get("max_running") or 0
        jobs = sum(int(c) for c in given.values()) if isinstance(given, dict) else int(given)
        jobs = jobs or len(cores)
        foremen = 1 + jobs * (1 + int(slurm.get("replace", 0)))
        slots = workers
    return {"foreman": _digits(foremen), "worker": _digits(max(slots, 1))}


def _digits(n: int) -> int:
    return max(2, math.floor(math.log10(n)) + 1 if n > 0 else 1)


# ── 5. the attempt ────────────────────────────────────────────────────────────────────────────────────────

def begin(run: Path, made: Run, *, scheduler: str, argv: list[str], intensity: int, packaging: str, widths: dict,
          enqueued: int, skipped: int, chain_pid: int | None = None, needs: list[dict] | None = None) -> None:
    """`logs/<attempt>/` and the attempt's `begin` line in `logs/attempts.jsonl` (02 § attempts.jsonl)."""
    logs = run / LOGS
    close_lost(logs / ATTEMPTS)
    (logs / f"{made.attempt:03d}").mkdir(parents=True, exist_ok=True)
    work = record.work_record()
    heimdall, here = record.git_state(heimdall_root()), record.git_state(Path(work["root"])) if work else {}
    fileio.append_line(logs / ATTEMPTS, {
        "format": 1, "kind": "begin", "attempt": made.attempt, "at": fileio.iso(), "scheduler": scheduler,
        "argv": list(argv), "intensity": intensity, "packaging": packaging, "id_widths": widths,
        "heimdall": {"commit": heimdall.get("revision", ""), "dirty": bool(heimdall.get("dirty"))},
        "work": {"commit": here.get("revision", ""), "dirty": bool(here.get("dirty"))},
        "host": socket.gethostname(), "user": getpass.getuser(),
        **({"chain_pid": chain_pid, "chain_started": processes.started(chain_pid)} if chain_pid is not None else {}),
        **({"needs": needs} if needs else {}),
        "tasks": {"enqueued": enqueued, "skipped_complete": skipped}, "configs_sha256": configs_digest(run / CONFIGS),
    }, lock=True)


def attempts(path: Path) -> list[dict]:
    """`attempts.jsonl`'s lines; a torn last line (a writer killed mid-line) left out."""
    out = []
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return out
    for line in text.splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def close_lost(path: Path) -> list[int]:
    """Each attempt with a `begin` and no `end` closed `lost`, by the initiator (02 § attempts.jsonl); their numbers."""
    lines = attempts(path)
    ended = {line.get("attempt") for line in lines if line.get("kind") == "end"}
    lost = [line["attempt"] for line in lines if line.get("kind") == "begin" and line.get("attempt") not in ended]
    for attempt in lost:
        fileio.append_line(path, {"format": 1, "kind": "end", "attempt": attempt, "at": fileio.iso(),
                                  "verdict": "lost", "by": "initiator"}, lock=True)
    return lost


def configs_digest(folder: Path) -> str:
    """sha256 over `configs/`: each file's path and bytes, in path order (two Runs' inputs equal when it is)."""
    digest = hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        digest.update(path.relative_to(folder).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


# ── 6. keys ───────────────────────────────────────────────────────────────────────────────────────────────

def write_keys(folder: Path) -> None:
    """A CurveZMQ server pair and one client pair, fresh each launch, into `run/keys/` (each file 0600)."""
    import zmq
    folder.mkdir(parents=True, exist_ok=True)
    folder.chmod(0o700)
    for who in ("server", "client"):
        public, secret = zmq.curve_keypair()
        fileio.write_atomic(folder / f"{who}.key", public.decode("ascii") + "\n", mode=0o600)
        fileio.write_atomic(folder / f"{who}.key_secret", secret.decode("ascii") + "\n", mode=0o600)


def _fsync_folder(folder: Path) -> None:
    fd = os.open(folder, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


# ── 7. the overseer ───────────────────────────────────────────────────────────────────────────────────────

def start(made: Run, *, runs: dict | None = None, workers: str | None = None,
          command: list[str] | None = None) -> subprocess.Popen | str:
    """Step 7. Direct: `heimdall staff overseer <AER> --attempt N` in its own session, stdin from /dev/null, stdout and
    stderr to `logs/<attempt>/staff/overseer.std`; the `submitted` line appended. `runs`: `[runs]` over its defaults
    (a test's); `command`: the process started in its place (a test's seam). Slurm: `submit`, the overseer's job id."""
    if made.scheduler == "slurm":
        return submit(made, runs=runs)
    staff = made.record / LOGS / f"{made.attempt:03d}" / "staff"
    staff.mkdir(parents=True, exist_ok=True)
    argv = command or [sys.executable, "-P", "-m", "core.cli", "staff", "overseer", made.aer, "--attempt", str(made.attempt),
                       "--runs", json.dumps(runs or {})] + (["--workers", workers] if workers else [])
    tree = str(Path(__file__).resolve().parents[2])                 # framework/
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [tree, os.environ.get("PYTHONPATH")]))}
    with open(staff / "overseer.std", "ab") as out, open(os.devnull, "rb") as nothing:
        process = subprocess.Popen(argv, stdin=nothing, stdout=out, stderr=subprocess.STDOUT, env=env,
                                   start_new_session=True)
    fileio.append_line(made.record / LOGS / ATTEMPTS, {
        "format": 1, "kind": "submitted", "attempt": made.attempt, "at": fileio.iso(),
        "overseer": {"pid": process.pid, "host": socket.gethostname()}}, lock=True)
    return process


def submit(made: Run, *, runs: dict | None = None, dependency: str | None = None) -> str:
    """Step 7, Slurm (P7a): the launch's scripts written into `run/`, the overseer's submitted, and `{"kind":
    "submitted", "overseer": {"job": …}}` appended. A failed `sbatch` whose job Slurm does not have closes the attempt `failed` and is refused with
    Slurm's own words (a Failure `slurm.submit`)."""
    from core.execution import slurm as slurmmod
    scripts = slurmmod.write_scripts(made.record, made.aer, made.uuid, made.attempt, made.slurm or {}, made.workers,
                                     overseer_cpus=made.overseer_cpus, stage_cpus=made.stage_cpus, runs=runs)
    try:
        after = (f"--dependency=singleton,afterany:{dependency}",) if dependency else ()
        off, why = slurmmod.apart(made.slurm or {})
        try:
            job = slurmmod.sbatch(scripts.overseer, options=(*after, *off))
        except HeimdallError:                          # it may have queued the job all the same
            if not (there := slurmmod.overseers(made.uuid)):
                raise
            job = there[-1]
    except HeimdallError as error:
        fileio.append_line(made.record / LOGS / ATTEMPTS, {
            "format": 1, "kind": "end", "attempt": made.attempt, "at": fileio.iso(), "verdict": "failed",
            "by": "initiator", "failure": {"code": "slurm.submit", "stderr": str(error)[-400:]}}, lock=True)
        raise
    fileio.append_line(made.record / LOGS / ATTEMPTS, {
        "format": 1, "kind": "submitted", "attempt": made.attempt, "at": fileio.iso(),
        "overseer": {"job": job, "host": socket.gethostname()}, **({"not_apart": "; ".join(why)} if why else {})}, lock=True)
    made.notes += [f"[slurm] spread: {one}" for one in why]
    return job


# ── 8. the hand-over ──────────────────────────────────────────────────────────────────────────────────────

def follow(made: Run, process: "subprocess.Popen | str", *, wait: bool, say: Callable[[str], None] = print,
           every: float = 0.5, sleep: Callable[[float], None] = time.sleep) -> str | None:
    """Step 8: the Run, the attempt and how to follow it; with `wait`, `overseer.state` as plain lines, one a change,
    until the end. The verdict (`done`, `failed`, `stopped`, or `lost` when the overseer died without one); None
    without `wait`."""
    live = made.record / LIVE
    say(f"{made.aer}: attempt {made.attempt} launched, {len(made.tasks)} tasks"
        + (f", {made.skipped} points complete before it" if made.skipped else "")
        + (f"; overseer job {process}" if isinstance(process, str) else f"; overseer pid {process.pid}"))
    say(f"  its state: {live / 'overseer.state'}; its log: {made.record / LOGS / f'{made.attempt:03d}' / 'staff'}")
    for note in made.notes:
        say(f"  {note}")
    if not wait:
        return None
    seq = None
    while True:
        verdict = _ended(made)
        if verdict is None and overseer_gone(process, made):
            verdict = _ended(made) or "lost"
        path = live / "overseer.state" if verdict is None else (
            made.record / LOGS / f"{made.attempt:03d}" / "state" / "overseer.state")
        try:
            now = statemod.read(path, statemod.OverseerState)
        except (OSError, ValueError):
            now = None
        if now is not None and now.seq != seq:
            seq = now.seq
            say(state_line(now))
        if verdict is not None:
            say(f"{made.aer}: attempt {made.attempt} ended {verdict}")
            return verdict
        sleep(every)


def overseer_gone(process: "subprocess.Popen | str", made: Run | None = None) -> bool:
    """Whether the overseer is gone: its process exited, or Slurm says its job ended; with `made`, every job of the
    attempt's overseers: the one launched may have handed over, or taken its successor back and gone on."""
    if isinstance(process, str):
        from core.execution import slurm as slurmmod
        if made is not None:
            jobs = [str(line["overseer"]["job"]) for line in attempts(made.record / LOGS / ATTEMPTS)
                    if line.get("kind") == "submitted" and line.get("attempt") == made.attempt
                    and (line.get("overseer") or {}).get("job")]
            return all(slurmmod.sacct(job)[0] in slurmmod.ENDED for job in reversed(jobs or [process]))
        return slurmmod.sacct(process)[0] in slurmmod.ENDED
    return process.poll() is not None


def _ended(made: Run) -> str | None:
    for line in attempts(made.record / LOGS / ATTEMPTS):
        if line.get("kind") == "end" and line.get("attempt") == made.attempt:
            return line.get("verdict")
    return None


def state_line(state) -> str:
    """`overseer.state` as one plain line: its phase, its counts, its progress and ETA, each with its method (04)."""
    tasks = state.totals.tasks
    counts = f"tasks {tasks.done}/{tasks.total} done, {tasks.running + tasks.held} running"
    counts += f", {tasks.failed} failed" if tasks.failed else ""
    eta = (f"ETA {duration(state.eta.seconds)} ({state.eta.method})" if state.eta.seconds is not None else
           f"ETA unknown ({state.eta.method})")
    phase = f"waits for its overseer (job {state.successor})" if state.phase == "handed over" else state.phase
    return f"  {phase} · {counts} · {described(state.progress)} · {eta}"
