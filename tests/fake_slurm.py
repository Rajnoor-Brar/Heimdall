"""An emulated Slurm on this PC (round 63 P7c, P7e; A19): `sbatch`, `squeue`, `sacct` and `scancel` on `PATH`, with
the real commands' argv and output formats, over a state folder (`$FAKE_SLURM`).

- `sbatch [--parsable] [--test-only] <script> [args…]` reads the script's `#SBATCH` lines (`--job-name`, `--output`,
  `--cpus-per-task`, `--time`, `--dependency=singleton`, `--signal=B:USR1@N`), numbers the job, and starts it as a
  detached process group: `python fake_slurm.py job <id>`, which waits out `singleton` (an earlier job of the same name
  not yet ended), then runs `bash <script> args…` with `SLURM_JOB_ID`, `SLURM_CPUS_PER_TASK`, `SLURM_JOB_NAME` and
  `SLURM_JOB_END_TIME` set, sends `SIGUSR1` at `end − N`, and records the exit (`TIMEOUT` past `--time`, or that many
  seconds sooner that `FAKE_SLURM_SOONER` says, for a job shorter than planning takes).
- `squeue -h [-j ID] [--name NAME] [-o FMT]`: the jobs not ended (`%i`, `%T`, `%j`, `%r`, `%N`, `%k`; `--name` a comma-separated list).
- `sacct -n -P [-X] -j ID -o State,ExitCode,Reason`: a job's state; a job whose group is gone without its record
  is `NODE_FAIL` (a `kill -9` of the group).
- `scancel ID`: SIGTERM to the batch script alone, as Slurm sends it (a foreman's script is the foreman, by `exec`: its
  workers live on and answer), then SIGKILL after 5 s to every process of the job's session, its tools' own groups
  included, as a cgroup's end would (round 64 P0a); `CANCELLED`.
- `scancel --signal=SIG [--full] ID` (round 64 P7d1): SIG to every process of the job's session, the job not ended
  (`STOP`, then `CONT`: a node that froze and came back).
- `scontrol requeue ID` (round 64 P7d1): the job's session killed, then the same job started again from its script, in
  the environment it was submitted with (kept in its record, as Slurm keeps it), as Slurm requeues a `--requeue` job.
- `scontrol update JobId=ID Dependency=…`: what a pending job waits for (`squeue -o %E` shows it).
- `scancel --state=PENDING ID`: only while the job has not started.
- `hold(state, match, after, reason)`: a job whose script's name starts with `match` stays pending with `reason`, but the
  first `after` of them.
- `<state>/largest` holding n: a job of more CPUs is refused, as where the site checks its limits at the submission.
- `cut_off(state, job)`: its node no longer answers Slurm. `scancel` then records the job `CANCELLED` and reaches none of
  its processes, which go on (a lost node, back on the network later).
- `<state>/lose` holding n: the next n `sbatch`es queue their job and answer with an error, as a busy controller does.
- `<state>/fail` holding n: the next n `sbatch`es fail, as a site's limit would (a test writes it).

Every job's session is ended by `stop_all()` (a test's teardown), and `kill_group()` ends a job's whole session."""

from __future__ import annotations

import fcntl
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve()
COMMANDS = ("sbatch", "squeue", "sacct", "scancel", "scontrol")


def install(folder: Path, python: str = sys.executable) -> dict:
    """The fake commands into `folder/bin`, its state in `folder/state`: the environment that puts them first."""
    bin_ = folder / "bin"
    state = folder / "state"
    bin_.mkdir(parents=True, exist_ok=True)
    (state / "jobs").mkdir(parents=True, exist_ok=True)
    for name in COMMANDS:
        path = bin_ / name
        path.write_text(f'#!/bin/sh\nexec "{python}" "{HERE}" {name} "$@"\n', encoding="utf-8")
        path.chmod(0o755)
    return {"PATH": f"{bin_}{os.pathsep}{os.environ.get('PATH', '')}", "FAKE_SLURM": str(state)}


def _state() -> Path:
    return Path(os.environ["FAKE_SLURM"])


def _job_file(job: str) -> Path:
    return _state() / "jobs" / f"{job}.json"


def _read(job: str) -> dict:
    try:
        return json.loads(_job_file(job).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write(job: str, data: dict) -> None:
    path = _job_file(job)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    os.replace(tmp, path)


def _update(job: str, unless: str = "", **said) -> dict | None:
    """The job's record with `said`, read afresh and written under a lock: its own process, `sbatch` and `scancel` each
    know a part of it. None, and nothing written, if it holds `unless`."""
    with open(_state() / "lock", "a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = _read(job)
        if unless and data.get(unless):
            return None
        data.update(said)
        _write(job, data)
        return data


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:                                               # a zombie is not alive
        return Path(f"/proc/{pid}/stat").read_text().split(")")[-1].split()[0] != "Z"
    except OSError:
        return False


def _session(sid: int) -> list[int]:
    """Every process whose session is `sid` (a job's: its leader started it with `start_new_session`)."""
    found = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        if int(fields[3]) == sid:
            found.append(int(entry.name))
    return found


def end_session(sid: int) -> None:
    """SIGKILL to every process of a job's session, as a cgroup's end would."""
    for pid in _session(sid):
        try:
            os.kill(pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass


def state_of(job: str) -> tuple[str, str]:
    """(State, reason): RUNNING or PENDING while its group lives, else its recorded end, else NODE_FAIL."""
    data = _read(job)
    if not data:
        return "", ""
    if data.get("ended"):
        return data["ended"], data.get("exit", "0:0")
    if data.get("pid") and _alive(int(data["pid"])):
        return ("RUNNING" if data.get("started") else "PENDING"), data.get("reason", "")
    return "NODE_FAIL", "the job's processes are gone"


def _directives(script: Path) -> dict:
    out: dict = {}
    for line in script.read_text(encoding="utf-8").splitlines():
        if not line.startswith("#SBATCH "):
            continue
        option = line.split(None, 1)[1]
        key, _, value = option.partition("=")
        out[key.lstrip("-")] = value
    return out


def _seconds(text: str) -> float:
    parts = [int(p) for p in text.replace("-", ":").split(":")]
    if "-" in text:
        d, h, m, s = (parts + [0, 0, 0])[:4]
        return d * 86400 + h * 3600 + m * 60 + s
    if len(parts) == 1:
        return parts[0] * 60
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def sbatch(argv: list[str]) -> int:
    parsable = "--parsable" in argv
    test_only = "--test-only" in argv
    rest = [a for a in argv if a not in ("--parsable", "--test-only")]
    if not rest:
        print("sbatch: error: no script", file=sys.stderr)
        return 1
    options = {}
    while rest and rest[0].startswith("--") and "=" in rest[0]:
        key, value = rest.pop(0)[2:].split("=", 1)
        options[key] = value
    script, args = Path(rest[0]), rest[1:]
    if test_only:
        print("sbatch: Job 0 to start at now using 1 processors on nodes localhost", file=sys.stderr)
        return 0
    fails = _state() / "fail"
    if fails.exists() and int(fails.read_text() or 0) > 0:
        fails.write_text(str(int(fails.read_text()) - 1))
        print("sbatch: error: QOSMaxSubmitJobPerUserLimit", file=sys.stderr)
        return 1
    found = {**_directives(script), **options}
    largest = _state() / "largest"
    if largest.exists() and int(found.get("cpus-per-task", 1)) > int(largest.read_text()):
        print("sbatch: error: Batch job submission failed: Requested node configuration is not available", file=sys.stderr)
        return 1
    with open(_state() / "next", "a+", encoding="utf-8") as counter:      # locked: two sbatches at once, two numbers
        fcntl.flock(counter, fcntl.LOCK_EX)
        counter.seek(0)
        job = counter.read().strip() or "1000"
        counter.truncate(0)
        counter.write(str(int(job) + 1))
    _write(job, {"job": job, "script": str(script), "args": args, "name": found.get("job-name", script.name),
                 "directives": found, "submitted": time.time(), "env": dict(os.environ)})
    _start(job)
    lose = _state() / "lose"
    if lose.exists() and int(lose.read_text() or 0) > 0:
        lose.write_text(str(int(lose.read_text()) - 1))
        print("sbatch: error: Batch job submission failed: Unexpected message received", file=sys.stderr)
        return 1
    print(job if parsable else f"Submitted batch job {job}")
    return 0


def _start(job: str) -> None:
    """The job's own process started, detached, its output appended to the job's `--output`."""
    data = _read(job)
    out = data["directives"].get("output", f"slurm-{job}.out").replace("%j", job)
    with open(os.devnull, "rb") as nothing, open(out, "ab") as log:
        child = subprocess.Popen([sys.executable, str(HERE), "job", job], stdin=nothing, stdout=log,
                                 stderr=subprocess.STDOUT, start_new_session=True, env=data.get("env") or dict(os.environ))
    _update(job, pid=child.pid)


def run_job(job: str) -> int:
    """The job's own process (its group's leader): singleton, then the script; its end recorded."""
    data = _read(job)
    found = data["directives"]
    while True:
        dependencies = _read(job)["directives"].get("dependency", "").split(",")     # `scontrol update` may move it
        if (held := _held(job)) is not None:
            _update(job, reason=held)
            time.sleep(0.1)
            continue
        earlier = [j for j in _jobs() if int(j) < int(job) and _read(j).get("name") == data["name"]
                   and state_of(j)[0] in ("RUNNING", "PENDING")] if "singleton" in dependencies else []
        after = [j for dependency in dependencies if dependency.startswith("afterany:")
                 for j in dependency.split(":")[1:] if state_of(j)[0] in ("", "RUNNING", "PENDING")]
        if not earlier and not after:
            break
        _update(job, reason="Dependency")
        time.sleep(0.1)
    limit = _seconds(found["time"]) - float(os.environ.get("FAKE_SLURM_SOONER", 0)) if found.get("time") else 86400.0
    began = time.time()
    if _update(job, unless="cancelled", started=began, reason="None") is None:
        return 0                                       # cancelled as it was to start
    env = {**os.environ, "SLURM_JOB_ID": job, "SLURM_CPUS_PER_TASK": found.get("cpus-per-task", "1"),
           "SLURM_JOB_NAME": data["name"], "SLURM_JOB_END_TIME": str(int(began + limit))}
    child = subprocess.Popen(["bash", data["script"], *data["args"]], env=env)
    ended = {"why": ""}

    def forward(signum, frame):
        child.send_signal(signum)
    signal.signal(signal.SIGTERM, forward)
    timers = []
    match = re.match(r"B:USR1@(\d+)", found.get("signal", ""))
    if match:
        timers.append(threading.Timer(max(limit - int(match.group(1)), 0), lambda: child.send_signal(signal.SIGUSR1)))

    def timeout():
        ended["why"] = "TIMEOUT"
        child.terminate()
    timers.append(threading.Timer(limit, timeout))
    for t in timers:
        t.daemon = True
        t.start()
    code = child.wait()
    data = _read(job)
    if not data.get("ended"):
        why = ended["why"] or ("COMPLETED" if code == 0 else "CANCELLED" if data.get("cancelled")
                               else "FAILED")
        _update(job, unless="ended", ended=why, exit=f"{code if code >= 0 else 0}:{-code if code < 0 else 0}")
    return 0


def hold(state: Path, match: str, *, after: int, reason: str) -> None:
    (state / "hold.json").write_text(json.dumps({"match": match, "after": after, "reason": reason}), encoding="utf-8")


def cut_off(state: Path, job: str) -> None:
    (state / f"cut_off.{job}").touch()


def _held(job: str) -> str | None:
    """The reason the job is held for, or None."""
    try:
        rule = json.loads((_state() / "hold.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    alike = [j for j in _jobs() if Path(_read(j).get("script", "")).name.startswith(rule["match"])]
    return rule["reason"] if job in alike[rule["after"]:] else None


def _jobs() -> list[str]:
    return sorted((p.stem for p in (_state() / "jobs").glob("*.json")), key=int)


def squeue(argv: list[str]) -> int:
    fmt, wanted, name, only = "%i %T %j %r", None, None, None
    i = 0
    while i < len(argv):
        if argv[i] == "-o":
            fmt, i = argv[i + 1], i + 2
        elif argv[i] == "-j":
            wanted, i = argv[i + 1].split(","), i + 2
        elif argv[i] == "--name":
            name, i = argv[i + 1], i + 2
        elif argv[i] == "-t":
            only, i = {"PD": "PENDING", "R": "RUNNING"}[argv[i + 1]], i + 2
        elif argv[i].startswith("--name="):
            name, i = argv[i].split("=", 1)[1], i + 1
        else:
            i += 1
    for job in _jobs():
        data = _read(job)
        state, reason = state_of(job)
        if state not in ("RUNNING", "PENDING") or (wanted and job not in wanted) or (name and data.get("name") not in name.split(",")) or (
                only and state != only):
            continue
        waits = ",".join(f"{d}(unfulfilled)" for d in data["directives"].get("dependency", "").split(",") if d)
        line = fmt.replace("%i", job).replace("%T", state).replace("%j", data.get("name", "")).replace(
            "%k", data["directives"].get("comment", "(null)")).replace(
            "%r", reason or "None").replace("%R", reason or "localhost").replace("%N", "localhost").replace("%S", "N/A").replace("%E", waits).replace(
            "%M", f"{int(time.time() - data.get('started', time.time()))}")
        print(line)
    return 0


def sacct(argv: list[str]) -> int:
    job = argv[argv.index("-j") + 1] if "-j" in argv else ""
    state, reason = state_of(job)
    if state:
        exit_ = _read(job).get("exit", "0:0")
        print(f"{state}|{exit_}|{reason}")
    return 0


def _signal_of(argv: list[str]) -> str | None:
    """`--signal=SIG`, `--signal SIG` or `-s SIG`: the signal's name, without its SIG."""
    for i, a in enumerate(argv):
        if a.startswith("--signal="):
            return a.split("=", 1)[1].removeprefix("SIG")
        if a in ("--signal", "-s") and i + 1 < len(argv):
            return argv[i + 1].removeprefix("SIG")
    return None


def scancel(argv: list[str]) -> int:
    sent = _signal_of(argv)
    taken = {i + 1 for i, a in enumerate(argv) if a in ("--signal", "-s")}
    jobs_ = [a for i, a in enumerate(argv) if not a.startswith("-") and i not in taken]
    if sent is not None:                               # a signal: the job goes on
        for job in jobs_:
            pid = int(_read(job).get("pid") or 0)
            for each in _session(pid) if pid else ():
                try:
                    os.kill(each, getattr(signal, f"SIG{sent}"))
                except (ProcessLookupError, PermissionError):
                    pass
        return 0
    for job in jobs_:
        data = _read(job)
        if not data or data.get("ended"):
            continue
        if (data := _update(job, unless="started" if "--state=PENDING" in argv else "", cancelled=True)) is None:
            continue
        if (_state() / f"cut_off.{job}").exists():
            _update(job, ended="CANCELLED", exit="0:15")
            continue
        pid = int(data.get("pid") or 0)
        if pid and _alive(pid):
            try:
                os.kill(pid, signal.SIGTERM)           # which hands it to the batch script (`forward`)
            except ProcessLookupError:
                pass
            end = time.time() + 5
            while time.time() < end and _alive(pid):
                time.sleep(0.1)
        if pid:
            end_session(pid)
        _update(job, ended="CANCELLED", exit="0:15")
    return 0


def scontrol(argv: list[str]) -> int:
    """`scontrol requeue ID`: the job's session killed and the job started again, its id kept. `scontrol update JobId=ID
    Dependency=…`: a pending job's."""
    if argv[:1] == ["update"]:
        given = dict(a.split("=", 1) for a in argv[1:])
        data = _read(given["JobId"])
        if not data or data.get("started"):
            print("slurm_update error: Job is no longer pending execution", file=sys.stderr)
            return 1
        _update(given["JobId"], directives={**data["directives"], "dependency": given["Dependency"]})
        return 0
    if argv[:1] != ["requeue"] or len(argv) < 2:
        print("scontrol: this emulation knows requeue and update alone", file=sys.stderr)
        return 1
    for job in argv[1:]:
        data = _read(job)
        if not data or data.get("ended"):
            print(f"scontrol: error: Job {job} is not requeueable", file=sys.stderr)
            return 1
        if data.get("pid"):
            end_session(int(data["pid"]))
        for key in ("pid", "started", "cancelled"):
            data.pop(key, None)
        data.update(requeued=data.get("requeued", 0) + 1, reason="BeginTime")
        _write(job, data)
        _start(job)
    return 0


def jobs(state: Path) -> list[dict]:
    """Every job of a state folder, as recorded (a test's view)."""
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((state / "jobs").glob("*.json"),
                                                                       key=lambda p: int(p.stem))]


def stop_all(state: Path) -> None:
    """Every job's session killed (a test's teardown)."""
    for data in jobs(state):
        pid = int(data.get("pid") or 0)
        if pid:
            end_session(pid)


def held_in(folder: Path) -> list[str]:
    """Every live process (not a zombie) whose working directory is in `folder`, but this one: what a run left."""
    folder, found = folder.resolve(), []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            if (entry / "stat").read_text().rsplit(")", 1)[1].split()[0] == "Z":
                continue
            cwd = Path(os.readlink(entry / "cwd"))
            if cwd == folder or folder in cwd.parents:
                found.append(f"{entry.name} {(entry / 'cmdline').read_bytes().replace(b'\0', b' ').decode()[:200]}")
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return found


def kill_group(state: Path, job: str) -> None:
    """`kill -9` of a job's whole session: what a node's death looks like (P7e)."""
    data = json.loads((state / "jobs" / f"{job}.json").read_text(encoding="utf-8"))
    end_session(int(data["pid"]))


if __name__ == "__main__":
    command, rest = sys.argv[1], sys.argv[2:]
    if command == "job":
        raise SystemExit(run_job(rest[0]))
    raise SystemExit({"sbatch": sbatch, "squeue": squeue, "sacct": sacct, "scancel": scancel,
                     "scontrol": scontrol}[command](rest))
