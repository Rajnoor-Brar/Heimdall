"""`heimdall utils sites --probe` (core.offices, round 63 P7a: today's cluster_probe.py, copied and extended; rank 4; once heimdall run --with slurm --probe; audit A1, C6): what a job on a node sees, against the login node.

It runs on a site before any stack exists, as `python -m core.offices.probe probe` (PYTHONPATH at Heimdall's
framework3/), so it imports the standard library, core.primitives.paths and core.primitives.errors alone (a test
imports it in a fresh interpreter with only framework3/ on its path). One side a function:

    here(folder)   on the login node: Heimdall, Himinbjorg and the work dir; CPUs, glibc, Python; each folder's file
                   system and free space; a token written; the sha256 of heimdall and of each compiled app; a fifo
                   made; conda-forge and PyPI reached
    node(folder)   in the job: the same, the token read back, Slurm's CPUs and the job's affinity, and a non-blocking
                   flock on the lock the login side holds (acquired: locks are this node's only)

`probe(work)` writes <work>/.cache/probe/<stamp>/, runs `here`, holds the lock, submits one job of its own (the
[slurm] setup lines, then this module's `node`: no gjallarhorn.sh), waits for its node.json, and prints a row a
check, login | node | verdict.

Round 63 P7a adds what the new staff need of a site (design 31 · 01 § The wire): `sbatch --test-only` from a node
(a node may submit the foremen the overseer asks for), a TCP connection from the node to the login side's advertised
address (a foreman reaches its overseer), and `zmq.has("curve")` on each side (CurveZMQ). Each is a row; the node's
side imports pyzmq only when it is there.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import shlex
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from core.primitives.errors import HeimdallError
from core.primitives.paths import (IMAGE_ROOT_VAR, MACHINE_VAR, apps_dir, heimdall_root, himinbjorg, host_run, host_which,
                    machine_settings, work_meta)

#: A job's resources, as sbatch takes them: [slurm] key → option (heimdall run --with slurm's too).
OPTIONS = {"time": "--time", "partition": "--partition", "account": "--account", "qos": "--qos",
           "constraint": "--constraint", "gres": "--gres", "memory": "--mem"}


def slurm_seconds(text, where: str) -> float:
    """A Slurm time as sbatch --time takes it ("M", "M:S", "H:M:S", "D-H", "D-H:M", "D-H:M:S"; "UNLIMITED") in
    seconds."""
    given = str(text).strip()
    if given.lower() in ("unlimited", "infinite"):
        return float("inf")
    days, _, rest = given.rpartition("-")
    parts = rest.split(":")
    if (days and not days.isdigit()) or not all(p.isdigit() for p in parts) or len(parts) > 3:
        raise HeimdallError(f"{where} is {given!r}, not a Slurm time", where=where,
                            hint='"30" (minutes), "02:00:00", "1-00:00:00", "7-00:00:00"')
    n = [int(p) for p in parts]
    if days:                                              # D-H, D-H:M, D-H:M:S
        h, m, sec = (n + [0, 0])[:3]
        return int(days) * 86400 + h * 3600 + m * 60 + sec
    if len(n) == 1:                                       # M
        return n[0] * 60
    if len(n) == 2:                                       # M:S
        return n[0] * 60 + n[1]
    return n[0] * 3600 + n[1] * 60 + n[2]


def with_partition(keys: dict) -> dict:
    """[slurm] partitions (V586): a site's partitions and their time limits, set once in its machine.toml. With no
    `partition` in any layer, a job goes to the one whose limit is the shortest that holds its `time` (the first
    listed of equal ones); a `partition` given anywhere wins. A time no partition holds is refused."""
    table = keys.get("partitions")
    if keys.get("partition") or not table or not keys.get("time"):
        return keys
    need = slurm_seconds(keys["time"], "[slurm] time")
    limits = [(slurm_seconds(limit, f"[slurm] partitions.{name}"), i, name) for i, (name, limit) in enumerate(table.items())]
    fits = sorted(entry for entry in limits if entry[0] >= need)
    if not fits:
        longest = max(limits)[2]
        raise HeimdallError(f"no partition holds time {keys['time']}: the longest is {longest} ({table[longest]})",
                            where="[slurm] partitions",
                            hint=f'a time within {table[longest]} (stop_before ends a worker in time, and run --with slurm '
                                 'again resumes), or partition = "<name>" to choose one')
    return {**keys, "partition": fits[0][2]}


def sbatch_options(keys: dict) -> list[str]:
    """A job's resource options (OPTIONS), its partition chosen by [slurm] partitions when none is given."""
    keys = with_partition(keys)
    return [f"{option}={keys[key]}" for key, option in OPTIONS.items() if keys.get(key)]
#: The probe's own defaults, under what [slurm] says: a short job, two CPUs. Its time is its own whatever [slurm] time
#: says: a work dir's hours would hold the probe in the queue for them.
DEFAULTS = {"time": "00:05:00", "cpus": 2}
OWN = ("time",)
#: What each side reaches, in 5 s each ($HEIMDALL_PROBE_HOSTS, `name=url,…`, in its place: the tests').
HOSTS = {"conda-forge": "https://conda.anaconda.org/conda-forge/noarch/repodata.json",
         "pypi": "https://pypi.org/simple/"}
#: Rows that tell, not test: a node differs from the login node in them by design.
INFO = ("host", "cpus (os.cpu_count)", "cpus (affinity)", "slurm cpus", "free: ")
FOLDER = Path(".cache") / "probe"
LOGIN, NODE, TOKEN, LOCK = "login.json", "node.json", "token", "lock"
NOT_HELD = "not held: locks are this node's only"
#: The lock row's verdict when the login node serves the work dir's file system (local there, a network one on the
#: node): a server's own flock never meets its clients', so the row cannot say whether two nodes' locks meet.
SERVED = "unproven: the login node serves this file system; two jobs on two nodes would tell"
NETWORK = ("nfs", "nfs4", "lustre", "gpfs", "beegfs", "cifs", "smb2", "ceph", "fuse")
#: squeue's states of a job that has not ended.
ACTIVE = {"PENDING", "RUNNING", "CONFIGURING", "COMPLETING", "SUSPENDED", "REQUEUED", "RESIZING", "STAGE_OUT"}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _file_system(path: Path) -> tuple[str, str]:
    """The type of the file system holding `path` and its free space, or `fails: …`."""
    try:
        done = subprocess.run(["stat", "-f", "-c", "%T", str(path)], capture_output=True, text=True, encoding="utf-8")
        return (done.stdout.strip() if done.returncode == 0 else "?"), f"{shutil.disk_usage(path).free / 1e9:.0f} GB"
    except OSError as error:
        return f"fails: {error.strerror or error}", "?"


def _glibc() -> str:
    try:
        return " ".join(os.confstr("CS_GNU_LIBC_VERSION").split()[1:]) or "?"
    except (AttributeError, ValueError, OSError):                 # not glibc (a Mac)
        return "none"


def _hosts() -> dict[str, str]:
    given = os.environ.get("HEIMDALL_PROBE_HOSTS")
    return dict(item.split("=", 1) for item in given.split(",") if "=" in item) if given else HOSTS


def _reach(url: str) -> str:
    try:
        urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=5).close()
        return "reached"
    except urllib.error.HTTPError as error:                     # an answer is a reach
        return "reached" if error.code < 500 else f"fails: HTTP {error.code}"
    except (urllib.error.URLError, OSError) as error:
        return f"fails: {getattr(error, 'reason', error)}"


def _reach_client(alias: str) -> str:
    """A client's ssh port (design 19 P5's "reach client"), its HostName and Port as `ssh -G` resolves its Host."""
    try:
        said = subprocess.run(["ssh", "-G", alias], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"fails: ssh -G: {error}"
    given = dict(line.split(" ", 1) for line in said.splitlines() if " " in line)
    host, port = given.get("hostname", alias), int(given.get("port", "22") or 22)
    try:
        socket.create_connection((host, port), timeout=5).close()
        return f"reached ({host}:{port})"
    except OSError as error:
        return f"fails: {host}:{port}: {error.strerror or error}"


def _fifo(folder: Path, name: str) -> str:
    try:
        os.mkfifo(folder / name)
        return "made"
    except OSError as error:
        return f"fails: {error.strerror or error}"


def _common(folder: Path, work: Path, side: str) -> dict:
    """What both sides check alike, keyed by the row's name."""
    out = {"heimdall": str(heimdall_root()), "himinbjorg": str(himinbjorg()), "work dir": str(work),
           "python": sys.version.split()[0], "cpus (os.cpu_count)": str(os.cpu_count()), "glibc": _glibc()}
    for label, path in (("work dir", work), ("himinbjorg", himinbjorg()),
                        ("$TMPDIR", Path(os.environ.get("TMPDIR") or "/tmp"))):
        out[f"file system: {label}"], out[f"free: {label}"] = _file_system(path)
    out["fifo in the probe's folder"] = _fifo(folder, f"fifo-{side}")
    files = [heimdall_root() / "framework" / "bin" / "heimdall"]
    apps = apps_dir()
    files += sorted(p for p in apps.iterdir() if p.is_file()) if apps.is_dir() else []
    for path in files:
        label = f"sha256: {path.name}"
        try:
            out[label] = _sha256(path)[:16]
        except OSError as error:
            out[label] = f"fails: {error.strerror or error}"
    for name, url in _hosts().items():
        out[f"reach {name}"] = _reach(url)
    for name, client in (machine_settings().get("clients") or {}).items():      # design 19 P5: a sync's way out
        if isinstance(client, dict) and isinstance(client.get("ssh"), str):
            out[f"reach client {name}"] = _reach_client(client["ssh"])
    return out


def curve() -> str:
    """Whether CurveZMQ is here: pyzmq importable and its libzmq built with CURVE."""
    try:
        import zmq
    except ImportError:
        return "fails: no pyzmq"
    return f"yes (libzmq {zmq.zmq_version()})" if zmq.has("curve") else f"fails: libzmq {zmq.zmq_version()} has no CURVE"


def test_only(script: Path) -> str:
    """`sbatch --test-only` of the probe's own script: whether this host may submit (a node submits foremen)."""
    if not host_which("sbatch"):
        return "fails: no sbatch here"
    done = host_run(["sbatch", "--test-only", str(script)])
    said = (done.stderr or done.stdout).strip().splitlines()
    if done.returncode != 0:
        return f"fails: {said[-1][-200:] if said else f'exit {done.returncode}'}"
    return "accepted"


def listen(address: str = "") -> tuple[socket.socket, str]:
    """The login side's listener for the node's TCP row: bound on `address` (this host's name resolved, by default),
    an ephemeral port; (the socket, "host:port"). Each connection is answered with the token and closed."""
    host = address or socket.gethostbyname(socket.gethostname())
    server = socket.create_server((host, 0))
    server.settimeout(1.0)
    return server, f"{host}:{server.getsockname()[1]}"


def serve_one(server: socket.socket, token: str) -> None:
    try:
        conn, _ = server.accept()
    except (TimeoutError, OSError):
        return
    with conn:
        conn.sendall(token.encode("ascii") + b"\n")


def reach_tcp(where: str, timeout: float = 5.0) -> str:
    """The node's TCP row: a connection to the login side's advertised `host:port`, the token read back."""
    host, _, port = where.rpartition(":")
    try:
        with socket.create_connection((host, int(port)), timeout=timeout) as conn:
            return conn.recv(64).decode("ascii", "replace").strip()
    except (OSError, ValueError) as error:
        return f"fails: {where}: {getattr(error, 'strerror', None) or error}"


def here(folder: Path, work: Path, tcp: str = "") -> dict:
    """The login side: the common checks, the token written; written to login.json. `tcp`: its listener's address,
    which the node connects to."""
    token = os.urandom(8).hex()
    (folder / TOKEN).write_text(token + "\n", encoding="utf-8")
    out = {**_common(folder, work, "login"), "token": token, "lock": "held", "host": socket.gethostname(),
           "curve": curve(), "sbatch --test-only": "accepted" if host_which("sbatch") else "fails: no sbatch here",
           "tcp to the login side": token, "tcp address": tcp,
           "slurm cpus": os.environ.get("SLURM_CPUS_PER_TASK", "—"),
           "cpus (affinity)": str(len(os.sched_getaffinity(0))) if hasattr(os, "sched_getaffinity") else "?"}
    _write(folder / LOGIN, out)
    return out


def node(folder: Path) -> dict:
    """The node side, in the job: the common checks, the token read back, the lock tried; written to node.json last,
    whole (renamed into place), so the login side never reads half of it."""
    started = time.time()
    work = Path(os.environ.get("HEIMDALL_WORK") or Path.cwd())
    out = _common(folder, work, "node")
    try:
        out["token"] = (folder / TOKEN).read_text(encoding="utf-8").strip()
    except OSError as error:
        out["token"] = f"fails: {error.strerror or error}"
    out["lock"] = lock_state(folder / LOCK)
    try:
        login = json.loads((folder / LOGIN).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        login = {}
    out["curve"] = curve()
    out["sbatch --test-only"] = test_only(folder / "probe.sbatch")
    out["tcp to the login side"] = reach_tcp(login["tcp address"]) if login.get("tcp address") else "fails: no address"
    out["tcp address"] = login.get("tcp address", "")
    out.update({"host": socket.gethostname(), "slurm cpus": os.environ.get("SLURM_CPUS_PER_TASK", "—"),
                "cpus (affinity)": str(len(os.sched_getaffinity(0))) if hasattr(os, "sched_getaffinity") else "?",
                "started": started, "written": time.time()})
    _write(folder / NODE, out)
    return out


def lock_state(path: Path) -> str:
    """`held` when another process holds a flock on `path` (the login side's, seen from here), else NOT_HELD."""
    try:
        with open(path, "a", encoding="utf-8") as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return "held"
            fcntl.flock(handle, fcntl.LOCK_UN)
            return NOT_HELD
    except OSError as error:
        return f"fails: {error.strerror or error}"


def _write(path: Path, data: dict) -> None:
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    os.replace(part, path)


def verdict(name: str, login, there) -> str:
    """`fails` when the node's check failed or is missing, `same` when both sides agree, else `differs` (`differs, by
    design` in a row that tells, INFO)."""
    if there is None or str(there).startswith("fails"):
        return "fails"
    if str(login) == str(there):
        return "same"
    return "differs, by design" if name.startswith(INFO) else "differs"


def served(login: dict, there: dict) -> bool:
    """Whether the login node serves the work dir's file system: local there, a network one on the node."""
    here_, node_ = login.get("file system: work dir", ""), there.get("file system: work dir", "")
    return node_.startswith(NETWORK) and not here_.startswith(NETWORK)


def table(login: dict, there: dict) -> list[str]:
    """A row a check: its name, the login side's value, the node's, the verdict."""
    names = [n for n in login if n not in ("started", "written")]
    names += [n for n in there if n not in names and n not in ("started", "written")]
    rows = [(n, str(login.get(n, "—")), str(there.get(n, "—")),
             SERVED if n == "lock" and there.get(n) == NOT_HELD and served(login, there) else
             verdict(n, login.get(n), there.get(n))) for n in names]
    widths = [max(len(r[i]) for r in [("check", "login", "node", "verdict"), *rows]) for i in range(3)]
    return [f"  {a:<{widths[0]}}  {b:<{widths[1]}}  {c:<{widths[2]}}  {d}"
            for a, b, c, d in [("check", "login", "node", "verdict"), *rows]]


def settings(work: Path) -> dict:
    """[slurm] for the probe: machine.toml's under the work dir's heimdall.toml, over the probe's own defaults; no
    errand (the probe runs before any). Its time is its own (OWN)."""
    machine = machine_settings().get("slurm", {})
    keys = {**DEFAULTS, **{k: v for k, v in machine.items() if not isinstance(v, dict) or k == "partitions"}}
    keys.update({k: v for k, v in work_meta(work)["slurm"].items() if not isinstance(v, dict) or k == "partitions"})
    return {**keys, **{k: DEFAULTS[k] for k in OWN}}


def job_script(folder: Path, work: Path, keys: dict) -> str:
    """The probe's job: its directives; the [slurm] setup lines; this module's node side, by this Python."""
    q = shlex.quote
    lines = ["#!/bin/bash", "# written by heimdall utils sites --probe: what a node sees", "#SBATCH --job-name=heimdall-probe",
             f"#SBATCH --output={folder / 'probe-%j.log'}", "#SBATCH --nodes=1", "#SBATCH --ntasks=1",
             f"#SBATCH --cpus-per-task={keys['cpus']}",
             *(f"#SBATCH {option}" for option in sbatch_options(keys)),
             *(f"#SBATCH {line}" for line in keys.get("sbatch", [])), ""]
    lines += list(keys.get("setup", []))
    exports = {MACHINE_VAR: str(himinbjorg()), "HEIMDALL_WORK": str(work),
               "PYTHONPATH": str(heimdall_root() / "framework3")}
    if os.environ.get("HEIMDALL_APPS"):
        exports["HEIMDALL_APPS"] = os.environ["HEIMDALL_APPS"]
    shim = os.environ.get("HEIMDALL_SHIM") if os.environ.get(IMAGE_ROOT_VAR) else None
    if shim:                                    # the node side in the same image, by its shim (V583)
        exports.pop("PYTHONPATH")
        exports.update({"HEIMDALL_IMAGE": os.environ.get("HEIMDALL_IMAGE", "")} if os.environ.get("HEIMDALL_IMAGE") else {})
    lines += [f"export {var}={q(value)}" for var, value in exports.items()]
    node = [q(sys.executable), "-m", "core.offices.probe", "node", q(str(folder))]
    if shim:
        node = [q(shim), "--raw", "env", q(f"PYTHONPATH={heimdall_root() / 'framework3'}"), *node]
    lines += [f"cd {q(str(work))}", "exec " + " ".join(node)]
    return "\n".join(lines) + "\n"


def _squeue(job: str) -> tuple[str, str]:
    """The job's state and reason ('' when squeue no longer knows it)."""
    done = host_run(["squeue", "-h", "-j", job, "-o", "%T|%r"])
    fields = done.stdout.strip().splitlines()[0].split("|") if done.returncode == 0 and done.stdout.strip() else []
    return (fields[0], fields[1] if len(fields) > 1 else "") if fields else ("", "")


def _scancel(job: str) -> None:
    host_run(["scancel", job])


def probe(work: Path, wait: float = 15, poll: float = 5, out=print) -> int:
    """Probe a node against this login node: 0 when no check fails, 1 when one does (`wait`: minutes a pending job may
    wait before it is cancelled)."""
    for command in ("sbatch", "squeue", "scancel"):
        if not host_which(command):
            raise HeimdallError(f"no {command} here: the probe submits a job to Slurm", hint="run it on the cluster's login node")
    keys = settings(work)
    folder = work / FOLDER / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    n = 1
    while folder.exists():
        n += 1
        folder = folder.with_name(f"{folder.name.split('-n')[0]}-n{n}")
    folder.mkdir(parents=True)
    server, address = listen(str(keys.get("advertise", "")) if keys.get("advertise") else "")
    token_holder: dict = {}
    login = here(folder, work, tcp=address)
    token_holder["token"] = login["token"]
    import threading
    stop = threading.Event()

    def answer() -> None:
        while not stop.is_set():
            serve_one(server, token_holder["token"])
    threading.Thread(target=answer, daemon=True).start()
    with open(folder / LOCK, "a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)                        # held while the node tries it
        script = folder / "probe.sbatch"
        script.write_text(job_script(folder, work, keys), encoding="utf-8")
        done = host_run(["sbatch", "--parsable", str(script)])
        if done.returncode != 0:
            raise HeimdallError(f"sbatch failed: {(done.stderr or done.stdout).strip()[-300:]}", where=str(script))
        job = done.stdout.strip().split(";")[0]
        out(f"probe: job {job} ({keys['cpus']} CPUs, {keys['time']}) → {folder}")
        begun, shown, gone = time.monotonic(), "", 0
        try:
            while not (folder / NODE).is_file():
                state, reason = _squeue(job)
                elapsed = time.monotonic() - begun
                if state == "PENDING" and elapsed >= wait * 60:
                    _scancel(job)
                    raise HeimdallError(f"the probe's job {job} was still pending after {wait:g} min ({reason or '?'}): "
                                        "cancelled", where=str(folder), hint="--probe-wait MIN waits longer (python -m core.offices.probe probe --wait MIN)")
                if state not in ACTIVE:
                    gone += 1
                    if gone > 2:                                  # ended, and no node.json after two more looks
                        raise HeimdallError(f"the probe's job {job} ended without its report",
                                            where=str(folder / f"probe-{job}.log"), hint="its log says why")
                line = f"  {state or 'ended'} {reason}".rstrip()
                if line != shown:
                    out(f"{line} ({elapsed:.0f} s)")
                    shown = line
                time.sleep(poll)
        except KeyboardInterrupt:
            _scancel(job)
            out(f"probe: interrupted; cancelled job {job}")
            return 130
        seen = time.time()
    stop.set()
    server.close()
    there = json.loads((folder / NODE).read_text(encoding="utf-8"))
    for row in table(login, there):
        out(row)
    out(f"  clock: node − login = {there['written'] - seen:+.1f} s (from −{poll:g} s to 0 when they agree: the poll)")
    failed = [r for r in table(login, there)[1:] if r.rstrip().endswith("fails")]
    if failed:
        out(f"{len(failed)} check(s) fail; the job's log: {folder / f'probe-{job}.log'}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    """`python -m core.offices.probe probe [--wait MIN] [WORK]` (WORK: the work dir, default this folder's), or
    `… node FOLDER` (the job's side)."""
    if argv[:1] == ["node"] and len(argv) == 2:
        node(Path(argv[1]))
        return 0
    if argv[:1] == ["probe"]:
        rest, wait = argv[1:], 15.0
        if rest[:1] == ["--wait"] and len(rest) >= 2:
            wait, rest = float(rest[1]), rest[2:]
        from core.primitives.paths import find_work
        work = Path(rest[0]).resolve() if rest else find_work()
        if work is None:
            raise HeimdallError("not inside a work dir", hint="cd into one, or name it: … probe WORK")
        return probe(work, wait=wait)
    print(main.__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except HeimdallError as error:
        print(error.render(), file=sys.stderr)
        sys.exit(2)
