"""Where this Heimdall runs (doc:live-site-role): a Slurm site's login node, one of its compute nodes, or a
workstation; and the build job a login node submits instead of compiling on itself.

The role: `$HEIMDALL_ROLE` when set; else `compute` inside a Slurm job (`SLURM_JOB_ID`, an `srun` shell too, or
Heimdall's own `HEIMDALL_CLUSTER_JOB`); else `login` when Himinbjorg's machine.toml has `[slurm]` (once `[slurm]`);
else `workstation`. On a login node the heavy commands go to Slurm by themselves (`heimdall run`, `u-env stack build`,
`bifrost -b`/`-c`), `--here` keeps one on the node, and `utils build` takes `[slurm] login_cores`.

A site's clients (design 19 P5, round 46 P9): machine.toml's
`[clients.<name>]` (`ssh`, a Host of ~/.ssh/config; `inbox`, under the root its key is locked to on the client; `site`,
this site's name there, else the host's short name), a work dir's `[slurm] sync = ["<client>", …]`, the sync job after
the finish job, and `heimdall run <A>/<E>/<R> --with slurm --sync`, which sends again by hand.

The Run goes into `<inbox>/<site>/<work name>/` laid out as `retrieve` lays it out: `records/<A>/<E>/<R>/` without
`logs/`, its `results/` and `reports/`, every link sent as the file it names (a pooled point's library link arrives as a
real folder, X5), with `--partial`, no `--delete`, three tries 1, 4 and 16 minutes apart; then `sync.toml` beside the
record, last: a reader trusts only a Run that `sync.toml` names. Each client's outcome goes into the submission's
`jobs.toml` (`synced`), which `--status` prints. A failing sync never changes the Run's verdict.
"""

from __future__ import annotations

import os
import shlex
import socket
import subprocess
import sys
import tempfile
import time
import tomllib
from datetime import datetime, timezone
from pathlib import Path

import tomli_w

from .cluster_probe import OPTIONS
from .config_check import check_cluster
from .errors import HeimdallError
from .fileio import write_atomic
from .paths import (MACHINE_VAR, heimdall_root, himinbjorg, machine_file, machine_settings, records_root, reports_root,
                    results_root, work_meta, work_root)
from .record import git_state

ROLE_VAR = "HEIMDALL_ROLE"
ROLES = ("workstation", "login", "compute")
#: The cores a command takes on a login node when it would take them all ([slurm] login_cores).
LOGIN_CORES = 4
#: A build job's CPUs when [slurm.build] and [slurm] give none: bootstrap.sh --slurm's.
BUILD_CPUS = 8
#: build_stack.py's options that only read or print: on a login node they stay there.
READS = ("--list", "--toolkits", "--dry-run", "--check-urls", "--sha256", "--packages-sh", "--help", "-h")


def role() -> str:
    """workstation | login | compute (the module's docstring)."""
    given = os.environ.get(ROLE_VAR, "")
    if given:
        if given not in ROLES:
            raise HeimdallError(f"${ROLE_VAR} is {given!r}", hint=f"one of {', '.join(ROLES)}, or unset")
        return given
    if os.environ.get("SLURM_JOB_ID") or os.environ.get("HEIMDALL_CLUSTER_JOB"):
        return "compute"
    return "login" if "slurm" in machine_settings() else "workstation"


def on_login(here: bool = False) -> bool:
    """Whether a heavy command goes to Slurm: a login node's, unless --here."""
    return not here and role() == "login"


def machine_cluster() -> dict:
    """machine.toml's [slurm], checked."""
    keys = machine_settings().get("slurm", {})
    check_cluster(keys, f"{machine_file()}: [slurm]")
    return keys


def login_cores() -> int:
    """The cores a command takes on a login node when it would take them all."""
    return int(machine_cluster().get("login_cores") or LOGIN_CORES)


def build_keys() -> dict:
    """A build job's keys: machine.toml's [slurm], its [slurm.build] over them; `cpus` 8 unless given; a `time`."""
    machine = machine_cluster()
    keys = {k: v for k, v in machine.items() if k not in ("pre", "finish", "build")}
    keys.update(machine.get("build", {}))
    keys["cpus"] = int(keys.get("cpus") or BUILD_CPUS)
    if not keys.get("time"):
        raise HeimdallError("a build job needs a time limit", where=f"{machine_file()}: [slurm.build] time",
                            hint='[slurm.build] time = "23:00:00" in machine.toml (a stack takes hours)')
    return keys


def builder_python() -> str:
    """A Python of at least 3.9 to run build_stack.py, never the base's or the venv's (the build makes them):
    $HEIMDALL_PYTHON; python3.14 … python3.9, then python3, on PATH; else this one."""
    skip = {str((himinbjorg() / folder).resolve()) for folder in ("venv/bin", "base/.pixi/envs/default/bin")}
    if os.environ.get("HEIMDALL_VENV"):
        skip.add(str((Path(os.environ["HEIMDALL_VENV"]) / "bin").resolve()))
    names = [f"python3.{minor}" for minor in range(14, 8, -1)] + ["python3"]
    found = [os.environ["HEIMDALL_PYTHON"]] if os.environ.get("HEIMDALL_PYTHON") else []
    for name in names:
        for folder in os.environ.get("PATH", "").split(os.pathsep):
            candidate = Path(folder) / name
            if folder and str(Path(folder).resolve()) not in skip and candidate.is_file() and os.access(candidate, os.X_OK):
                found.append(str(candidate))
    for candidate in found:
        try:
            done = subprocess.run([candidate, "-c", "import sys; print(sys.version_info >= (3, 9))"],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        except (OSError, subprocess.SubprocessError):
            continue
        if done.stdout.strip() == "True":
            return candidate
    return sys.executable


def build_script(argv: list[str], keys: dict, python: str, log: Path) -> str:
    """The build job: its directives; the [slurm] setup lines; build_stack.py with these arguments."""
    q = shlex.quote
    lines = ["#!/bin/bash", "# written by heimdall on a login node: a stack build as one Slurm job (doc:live-site-role)",
             "#SBATCH --job-name=heimdall-build", f"#SBATCH --output={log}", "#SBATCH --nodes=1", "#SBATCH --ntasks=1",
             f"#SBATCH --cpus-per-task={keys['cpus']}",
             *(f"#SBATCH {option}={keys[key]}" for key, option in OPTIONS.items() if keys.get(key)),
             *(f"#SBATCH {line}" for line in keys.get("sbatch", [])), "", "set -eu"]
    lines += list(keys.get("setup", []))
    lines += [f"export {MACHINE_VAR}={q(str(himinbjorg()))}", f"cd {q(str(heimdall_root()))}",
              f"exec {q(python)} recipes/build_stack.py {' '.join(q(a) for a in argv)}".rstrip()]
    return "\n".join(lines) + "\n"


def submit_build(argv: list[str], python: str | None = None, out=print) -> str:
    """Write the build job into <Himinbjorg>/forge/ and submit it; its id."""
    keys = build_keys()
    forge = himinbjorg() / "forge"
    (forge / "logs").mkdir(parents=True, exist_ok=True)
    script = forge / f"build-{datetime.now().strftime('%Y%m%d-%H%M%S')}.sbatch"
    script.write_text(build_script(argv, keys, python or builder_python(), forge / "logs" / "build-%j.log"),
                      encoding="utf-8")
    try:
        done = subprocess.run(["sbatch", "--parsable", str(script)], capture_output=True, text=True, encoding="utf-8")
    except FileNotFoundError:
        raise HeimdallError("this is a Slurm login node ([slurm] in machine.toml) and sbatch is not on PATH",
                            where=str(script), hint="--here builds on this node") from None
    if done.returncode:
        raise HeimdallError(f"sbatch failed: {(done.stderr or done.stdout).strip()}", where=str(script),
                            hint="--here builds on this node")
    job = done.stdout.strip().split(";")[0]
    out(f"build: job {job} ({keys['cpus']} CPUs, {keys['time']}) on Slurm, this being a login node; "
        f"log {forge / 'logs' / f'build-{job}.log'}")
    out(f"  squeue -j {job} follows it; --here builds on this node instead")
    return job


# ── a site's clients: a Run pushed when it ends (design 19 P5) ─────────────────────────────────────────

#: A client's keys in machine.toml.
CLIENT_KEYS = ("ssh", "inbox", "site")
SYNC_FILE = "sync.toml"
#: The waits before each retry, in seconds: 1, 4 and 16 minutes.
WAITS = (60, 240, 960)
RECORD = "jobs.toml"                  # cluster.RECORD (cluster imports this module)
SSH = "ssh -o BatchMode=yes -o ConnectTimeout=20"


def clients() -> dict[str, dict]:
    """machine.toml's [clients.<name>], checked: `ssh` and `inbox` strings, `site` optional, nothing else."""
    given = machine_settings().get("clients", {})
    where = f"{machine_file()}: [clients]"
    if not isinstance(given, dict):
        raise HeimdallError("[clients] is a table of clients", where=where, hint='[clients.lab] ssh = "lab", inbox = "…"')
    for name, client in given.items():
        if not isinstance(client, dict):
            raise HeimdallError(f"[clients.{name}] is a table", where=where, hint='ssh = "lab", inbox = "Himinbjorg/inbox"')
        unknown = sorted(set(client) - set(CLIENT_KEYS))
        if unknown:
            raise HeimdallError(f"[clients.{name}] has no key {unknown[0]!r}", where=where, hint=f"its keys: {', '.join(CLIENT_KEYS)}")
        for key in ("ssh", "inbox"):
            if not isinstance(client.get(key), str) or not client[key]:
                raise HeimdallError(f"[clients.{name}] needs {key}", where=where,
                                    hint='ssh = "<a Host of ~/.ssh/config>", inbox = "<a folder under its key\'s root>"')
    return given


def checked(names) -> list[str]:
    """`[slurm] sync`'s clients, each one machine.toml names (refused at --plan otherwise)."""
    if not names:
        return []
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        raise HeimdallError("[slurm] sync is a list of clients' names", hint='sync = ["lab"]')
    known = clients()
    for name in names:
        if name not in known:
            raise HeimdallError(f"[slurm] sync names the client {name!r}, which this machine does not know",
                                where=f"{machine_file()}: [clients]",
                                hint=f"[clients.{name}] ssh = \"<Host>\", inbox = \"<folder>\" in machine.toml"
                                     + (f"; it knows {', '.join(known)}" if known else ""))
    return list(names)


def site_name(client: dict) -> str:
    return client.get("site") or socket.gethostname().split(".")[0]


def _rsync(source: Path, target: str, excludes: list[str]) -> subprocess.CompletedProcess:
    argv = ["rsync", "-a", "--copy-links", "--partial", "-e", SSH, *(f"--exclude={e}" for e in excludes), f"{source}/", target]
    return subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace")


def _send(stage: Path, target: str, excludes: list[str], waits, sleep, out) -> str:
    """One tree sent, tried again after each wait: "" when it arrived, else the last error."""
    said = ""
    for attempt, wait in enumerate((0, *waits)):
        if wait:
            out(f"  rsync failed ({said}); again in {wait // 60 or wait} {'min' if wait >= 60 else 's'}")
            sleep(wait)
        done = _rsync(stage, target, excludes)
        if done.returncode == 0:
            return ""
        said = (done.stderr or done.stdout).strip().splitlines()[-1:] or [f"exit {done.returncode}"]
        said = said[0][-200:]
    return said


def sync(folder: Path, out=print, waits=WAITS, sleep=time.sleep) -> int:
    """`--sync`: a submission's Run (`folder`, its cluster/<stamp>/) sent to each client its `jobs.toml` names. 0 when
    every client has it, else 1; the outcomes kept in `jobs.toml`'s `synced`."""
    record_file = folder / RECORD
    record = tomllib.loads(record_file.read_text(encoding="utf-8"))
    names = checked(record.get("sync") or [])
    if not names:
        raise HeimdallError(f"the submission {folder.name} syncs to no client", where=str(record_file),
                            hint='[slurm] sync = ["<client>"] in heimdall.toml, then submit again')
    run = folder.parent.parent
    rel = run.relative_to(records_root())
    work = work_meta(work_root())["name"]
    known = clients()
    revision = git_state(heimdall_root()).get("revision", "")
    synced = dict(record.get("synced") or {})
    for name in names:
        client = known[name]
        site = site_name(client)
        target = f"{client['ssh']}:{client['inbox'].rstrip('/')}/"
        with tempfile.TemporaryDirectory(prefix="heimdall-sync-") as tmp:
            stage = Path(tmp) / "run"
            top = stage / site / work
            for kind, root in (("records", records_root()), ("results", results_root()), ("reports", reports_root())):
                if (root / rel).is_dir():
                    (top / kind / rel).parent.mkdir(parents=True, exist_ok=True)
                    (top / kind / rel).symlink_to(root / rel)       # sent as what it names (--copy-links)
            out(f"sync {rel} → {name} ({target}{site}/{work}/)")
            failed = _send(stage, target, [f"/{site}/{work}/records/{rel}/logs/"], waits, sleep, out)
            if not failed:                                          # sync.toml last, alone
                note = Path(tmp) / "note"
                (note / site / work / "records" / rel).mkdir(parents=True)
                write_atomic(note / site / work / "records" / rel / SYNC_FILE, tomli_w.dumps({
                    "site": site, "work": work, "run": str(rel), "stamp": folder.name,
                    "time": datetime.now(timezone.utc).isoformat(timespec="seconds"), "heimdall": revision}))
                failed = _send(note, target, [], waits, sleep, out)
        synced[name] = "done" if not failed else f"failed: {failed}"
        out(f"  {name}: {synced[name]}")
    record["synced"] = synced
    write_atomic(record_file, tomli_w.dumps(record))
    return 0 if all(v == "done" for v in synced.values()) else 1
