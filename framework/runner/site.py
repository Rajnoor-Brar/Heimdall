"""Where this Heimdall runs (doc:live-site-role): a Slurm site's login node, one of its compute nodes, or a
workstation; and the build job a login node submits instead of compiling on itself.

The role: `$HEIMDALL_ROLE` when set; else `compute` inside a Slurm job (`SLURM_JOB_ID`, an `srun` shell too, or
Heimdall's own `HEIMDALL_CLUSTER_JOB`); else `login` when Himinbjorg's machine.toml has `[cluster]`; else
`workstation`. On a login node the heavy commands go to Slurm by themselves (`heimdall run`, `u-env stack build`,
`bifrost -b`/`-c`), `--here` keeps one on the node, and `utils build` takes `[cluster] login_cores`.
"""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from .cluster_probe import OPTIONS
from .config_check import check_cluster
from .errors import HeimdallError
from .paths import MACHINE_VAR, heimdall_root, himinbjorg, machine_file, machine_settings

ROLE_VAR = "HEIMDALL_ROLE"
ROLES = ("workstation", "login", "compute")
#: The cores a command takes on a login node when it would take them all ([cluster] login_cores).
LOGIN_CORES = 4
#: A build job's CPUs when [cluster.build] and [cluster] give none: bootstrap.sh --slurm's.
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
    return "login" if "cluster" in machine_settings() else "workstation"


def on_login(here: bool = False) -> bool:
    """Whether a heavy command goes to Slurm: a login node's, unless --here."""
    return not here and role() == "login"


def machine_cluster() -> dict:
    """machine.toml's [cluster], checked."""
    keys = machine_settings().get("cluster", {})
    check_cluster(keys, f"{machine_file()}: [cluster]")
    return keys


def login_cores() -> int:
    """The cores a command takes on a login node when it would take them all."""
    return int(machine_cluster().get("login_cores") or LOGIN_CORES)


def build_keys() -> dict:
    """A build job's keys: machine.toml's [cluster], its [cluster.build] over them; `cpus` 8 unless given; a `time`."""
    machine = machine_cluster()
    keys = {k: v for k, v in machine.items() if k not in ("pre", "finish", "build")}
    keys.update(machine.get("build", {}))
    keys["cpus"] = int(keys.get("cpus") or BUILD_CPUS)
    if not keys.get("time"):
        raise HeimdallError("a build job needs a time limit", where=f"{machine_file()}: [cluster.build] time",
                            hint='[cluster.build] time = "23:00:00" in machine.toml (a stack takes hours)')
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
    """The build job: its directives; the [cluster] setup lines; build_stack.py with these arguments."""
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
        raise HeimdallError("this is a Slurm login node ([cluster] in machine.toml) and sbatch is not on PATH",
                            where=str(script), hint="--here builds on this node") from None
    if done.returncode:
        raise HeimdallError(f"sbatch failed: {(done.stderr or done.stdout).strip()}", where=str(script),
                            hint="--here builds on this node")
    job = done.stdout.strip().split(";")[0]
    out(f"build: job {job} ({keys['cpus']} CPUs, {keys['time']}) on Slurm, this being a login node; "
        f"log {forge / 'logs' / f'build-{job}.log'}")
    out(f"  squeue -j {job} follows it; --here builds on this node instead")
    return job
