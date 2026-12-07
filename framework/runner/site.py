"""Where this Heimdall runs (doc:live-site-role): a Slurm site's login node, one of its compute nodes, or a
workstation; and the build job a login node submits instead of compiling on itself.

The role: `$HEIMDALL_ROLE` when set; else `compute` inside a Slurm job (`SLURM_JOB_ID`, an `srun` shell too, or
Heimdall's own `HEIMDALL_CLUSTER_JOB`); else `login` when Himinbjorg's machine.toml has `[slurm]` (once `[slurm]`);
else `workstation`. On a login node the heavy commands go to Slurm by themselves (`heimdall run`, `u-env stack build`,
`bifrost -b`/`-c`), `--here` keeps one on the node, and `utils build` takes `[slurm] login_cores`.

A site's clients (design 19 P5, round 46 P9): machine.toml's
`[clients.<name>]` (`ssh`, a Host of ~/.ssh/config; `inbox`, under the root its key is locked to on the client; `site`,
this site's name there, else the host's short name), a work dir's `[slurm] sync = ["<client>", …]`, the sync job after
the finish job, and `heimdall runs --sync <A>/<E>/<R>` (or a JOB), which sends again by hand.

The Run goes into `<inbox>/<site>/<work name>/` laid out as `retrieve` lays it out: `records/<A>/<E>/<R>/` without
`logs/`, its `results/` and `reports/`, every link sent as the file it names (a pooled point's library link arrives as a
real folder, X5), with `--partial`, no `--delete`, three tries 1, 4 and 16 minutes apart; then `sync.toml` beside the
record, last: a reader trusts only a Run that `sync.toml` names. Each client's outcome goes into the submission's
`jobs.toml` (`synced`), which `heimdall runs <A>/<E>/<R>` prints. A failing sync never changes the Run's verdict.
"""

from __future__ import annotations

import json
import os
import shlex
import socket
import subprocess
import sys
import tempfile
import time
import tomllib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import tomli_w

from .cluster_probe import sbatch_options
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
             *(f"#SBATCH {option}" for option in sbatch_options(keys)),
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
    """`heimdall runs --sync`: a submission's Run (`folder`, its cluster/<stamp>/) sent to each client its `jobs.toml` names. 0 when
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


# ── sites driven from this client (design 19 P4, round 46 P11) ─────────────────────────────────────────

#: A site's keys in machine.toml's [sites.<name>]; heimdall.toml's [sites.<name>] has `work` alone.
SITE_KEYS = ("ssh", "with", "route", "heimdall", "himinbjorg")
#: [sites]'s own keys and their defaults: seconds a profile has to answer; GB a retrieve may fetch unasked.
SITES_OWN = {"connect_timeout": 8, "retrieve_warn": 1.0}
#: What a send carries from the work dir to its twin.
SENDS = ("configs", "modules", "tools", "heimdall.toml")
#: The twin's manifest of the last send.
SENT = ".heimdall/sent.toml"
KINDS = ("records", "results", "reports")


@dataclass(frozen=True)
class Site:
    """A site as this client reaches it: machine.toml's [sites.<name>] and the work dir's [sites.<name>] work."""
    name: str
    ssh: tuple[str, ...]
    work: str
    with_: str = "direct"
    route: str = "native"
    heimdall: str = "~/Github/Heimdall"
    himinbjorg: str = ""
    timeout: float = 8


def sites_settings() -> tuple[dict, dict]:
    """machine.toml's [sites]: its own keys (SITES_OWN, defaults filled) and each site's table, checked."""
    where = f"{machine_file()}: [sites]"
    own, tables = dict(SITES_OWN), {}
    for key, value in machine_settings().get("sites", {}).items():
        if isinstance(value, dict):
            if unknown := sorted(set(value) - set(SITE_KEYS)):
                raise HeimdallError(f"[sites.{key}] has no key {unknown[0]!r}", where=where, hint=f"its keys: {', '.join(SITE_KEYS)}")
            ssh = [value["ssh"]] if isinstance(value.get("ssh"), str) else value.get("ssh")
            if not ssh or not all(isinstance(s, str) and s for s in ssh):
                raise HeimdallError(f"[sites.{key}] needs ssh", where=where, hint='ssh = ["hpc", "hpc-ts"]: Hosts of ~/.ssh/config, tried in order')
            if value.get("route", "native") not in ("native", "image"):
                raise HeimdallError(f"[sites.{key}] route is {value['route']!r}", where=where, hint='"native" or "image"')
            if value.get("with", "direct") not in ("direct", "slurm"):
                raise HeimdallError(f"[sites.{key}] with is {value['with']!r}", where=where, hint='"direct" or "slurm"')
            tables[key] = {**value, "ssh": tuple(ssh)}
        elif key in SITES_OWN and isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0:
            own[key] = value
        else:
            raise HeimdallError(f"[sites] {key} = {value!r}", where=where,
                                hint=f"[sites] holds {', '.join(SITES_OWN)} (numbers) and a table a site")
    return own, tables


def site(name: str, twin: bool = True) -> Site:
    """The site `name`, as machine.toml reaches it and (`twin`) heimdall.toml places its twin."""
    own, tables = sites_settings()
    if name not in tables:
        raise HeimdallError(f"this machine knows no site {name!r}", where=f"{machine_file()}: [sites]",
                            hint=f'[sites.{name}] ssh = ["<Host>"] in machine.toml' + (f"; it knows {', '.join(tables)}" if tables else ""))
    given = tables[name]
    if not twin:
        return Site(name, given["ssh"], "", timeout=own["connect_timeout"])
    marker = work_root() / "heimdall.toml"
    placed = work_meta(work_root())["sites"].get(name, {})
    if set(placed) - {"work"} or not isinstance(placed.get("work"), str) or not placed["work"]:
        raise HeimdallError(f"this work dir has no twin on {name}", where=f"{marker}: [sites.{name}]",
                            hint=f'[sites.{name}] work = "<its folder on {name}>" (work alone)')
    return Site(name, given["ssh"], placed["work"], given.get("with", "direct"), given.get("route", "native"),
                given.get("heimdall", Site.heimdall), given.get("himinbjorg", ""), own["connect_timeout"])


def _home(path: str) -> str:
    """A site's path for its shell: `~/x` as "$HOME"/x, anything else quoted."""
    return f'"$HOME"/{shlex.quote(path[2:])}' if path.startswith("~/") else shlex.quote(path)


def _rsync_path(path: str) -> str:
    return path[2:] if path.startswith("~/") else path              # rsync's remote paths start at $HOME


def ssh_argv(s: Site, profile: str, batch: bool = True, tty: bool = False) -> list[str]:
    """ssh to the site through the master Heimdall keeps in <Himinbjorg>/sites/ (ControlPersist 10 min)."""
    control = himinbjorg() / "sites"
    control.mkdir(parents=True, exist_ok=True)
    return ["ssh", *(["-t"] if tty else []), "-o", f"ConnectTimeout={int(s.timeout)}", "-o", "ControlMaster=auto",
            "-o", f"ControlPath={control}/%C", "-o", "ControlPersist=10m", *(["-o", "BatchMode=yes"] if batch else []), profile]


def heimdall_line(s: Site, argv: list[str]) -> str:
    """`heimdall <argv>` in the twin, as the site's shell runs it: the checkout's gjallarhorn.sh, or the image's shim."""
    run = " ".join(shlex.quote(a) for a in argv)
    head = f"export HIMINBJORG={_home(s.himinbjorg)}; " if s.himinbjorg else ""
    if s.route == "image":
        return f"{head}cd {_home(s.work)} && {_home(s.heimdall)} {run}"
    return f"{head}. {_home(s.heimdall)}/gjallarhorn.sh >/dev/null 2>&1; cd {_home(s.work)} && heimdall {run}"


def remote(s: Site, profile: str, line: str, tty: bool = False, given: str | None = None) -> subprocess.CompletedProcess:
    """A shell line run on the site over the master; its output captured unless `tty`."""
    argv = [*ssh_argv(s, profile, tty=tty), "bash -c " + shlex.quote(line)]
    if tty:
        return subprocess.run(argv)
    return subprocess.run(argv, input=given, capture_output=True, text=True, encoding="utf-8", errors="replace")


def _kept(name: str) -> Path:
    return himinbjorg() / "sites" / f"{name}.toml"


def _said(done: subprocess.CompletedProcess) -> str:
    return ((done.stderr or done.stdout or "").strip().splitlines() or [f"exit {done.returncode}"])[-1][-200:]


def connect(s: Site, via: str | None = None, twin: bool = True, out=print) -> tuple[str, dict]:
    """The profile that answers (the one kept first, then the others in order; `via` alone), kept in
    <Himinbjorg>/sites/<site>.toml, and what the site said: its `revision`, and with `twin` its heimdall.toml checked
    to name this work dir. The first connection asks for a password or a second factor when a terminal is there."""
    if via and via not in s.ssh:
        raise HeimdallError(f"--via {via}: [sites.{s.name}] ssh has no such profile", hint=f"its profiles: {', '.join(s.ssh)}")
    try:
        kept = tomllib.loads(_kept(s.name).read_text(encoding="utf-8")).get("profile")
    except (OSError, tomllib.TOMLDecodeError):
        kept = None
    order = [via] if via else [*([kept] if kept in s.ssh else []), *(p for p in s.ssh if p != kept)]
    probe = (f"git -C {_home(s.heimdall)} rev-parse HEAD 2>/dev/null || echo -; echo @@; "
             f"cat {_home(s.work)}/heimdall.toml 2>/dev/null; true")
    failed = []
    for profile in order:
        argv = [*ssh_argv(s, profile, batch=not sys.stdin.isatty()), "bash -c " + shlex.quote(probe)]
        done = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if done.returncode == 0:
            break
        failed.append(f"{profile}: {_said(done)}")
    else:
        raise HeimdallError(f"the site {s.name} answers on no profile", hint="; ".join(failed) or "no profile")
    if profile != kept:
        write_atomic(_kept(s.name), tomli_w.dumps({"profile": profile, "time": datetime.now(timezone.utc).isoformat(timespec="seconds")}))
    revision, _, marker = done.stdout.partition("@@\n")
    said = {"revision": revision.strip().strip("-"), "marker": marker}
    if twin:
        try:
            name = tomllib.loads(marker).get("work", {}).get("name") if marker.strip() else None
        except tomllib.TOMLDecodeError:
            name = "?"
        mine = work_meta(work_root())["name"]
        if name != mine:
            raise HeimdallError(f"{s.name}:{s.work} is not this work dir's twin" + (f" (its heimdall.toml names {name!r})" if name else ""),
                                hint=f"heimdall site init {s.name} makes it" if name is None else
                                     f"[sites.{s.name}] work names another work dir's folder, or {profile} reaches another machine")
    return profile, said


def revision_note(s: Site, said: dict, out=print) -> None:
    """A difference between the two ends' Heimdall revisions, said, not refused."""
    mine = git_state(heimdall_root()).get("revision", "")
    if said.get("revision") and mine and said["revision"] != mine:
        out(f"note: {s.name}'s Heimdall is at {said['revision'][:12]}, this one at {mine[:12]}")


def _hashes(root: Path) -> dict[str, str]:
    import hashlib
    out = {}
    for name in SENDS:
        for path in ([root / name] if (root / name).is_file() else sorted((root / name).rglob("*"))):
            if path.is_file():
                out[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def send(s: Site, profile: str, said: dict, overwrite: bool = False, out=print) -> None:
    """configs/, modules/, tools/ and heimdall.toml sent to the twin. A file changed on the twin since the last send
    refuses it (`--overwrite` sends anyway); a send from another client is said. The manifest is written last."""
    root = work_root()
    listing = remote(s, profile, f"cd {_home(s.work)} && cat {SENT} 2>/dev/null; echo @@; "
                                 f"find {' '.join(SENDS)} -type f -exec sha256sum {{}} + 2>/dev/null; true")
    if listing.returncode:
        raise HeimdallError(f"cannot read the twin on {s.name}: {_said(listing)}")
    manifest_text, _, found = listing.stdout.partition("@@\n")
    manifest = tomllib.loads(manifest_text) if manifest_text.strip() else {}
    there = {line[66:].strip(): line[:64] for line in found.splitlines() if len(line) > 66}
    sent = manifest.get("files", {})
    changed = sorted({f for f, h in there.items() if sent.get(f) != h} | {f for f in sent if f not in there}) if manifest else []
    if changed and not overwrite:
        raise HeimdallError(f"{len(changed)} file(s) changed on {s.name}'s twin since the last send: {', '.join(changed[:5])}",
                            where=f"{s.name}:{s.work}", hint="bring the edit here, or --overwrite to send anyway")
    me = socket.gethostname().split(".")[0]
    if manifest and (manifest.get("host"), manifest.get("work")) != (me, str(root)):
        out(f"note: last sent from {manifest.get('host')} ({manifest.get('work')}) at {manifest.get('time')}")
    shipped = [n for n in SENDS if (root / n).exists()]
    remote(s, profile, f"mkdir -p {_home(s.work)}")
    ssh = " ".join(shlex.quote(a) for a in ssh_argv(s, profile)[:-1])
    done = subprocess.run(["rsync", "-aR", "--delete", "-e", ssh, *shipped, f"{profile}:{_rsync_path(s.work)}/"], cwd=root,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise HeimdallError(f"the send to {s.name} failed: {_said(done)}")
    state = git_state(heimdall_root())
    written = remote(s, profile, f"cd {_home(s.work)} && mkdir -p .heimdall && cat > {SENT}", given=tomli_w.dumps({
        "host": me, "work": str(root), "revision": state.get("revision", ""), "dirty": bool(state.get("dirty")),
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"), "files": _hashes(root)}))
    if written.returncode:
        raise HeimdallError(f"the send's manifest was not written on {s.name}: {_said(written)}")
    out(f"sent {', '.join(shipped)} → {s.name}:{s.work}")
    revision_note(s, said, out)


def init(s: Site, via: str | None = None, out=print) -> None:
    """`heimdall site init <site>`: the twin made, refused when its folder is another work dir's, then sent."""
    profile, said = connect(s, via, twin=False, out=out)
    if said["marker"].strip():
        try:
            name = tomllib.loads(said["marker"]).get("work", {}).get("name")
        except tomllib.TOMLDecodeError:
            name = None
        if name != work_meta(work_root())["name"]:
            raise HeimdallError(f"{s.name}:{s.work} is another work dir ({name!r})", hint=f"[sites.{s.name}] work: a folder of its own")
    else:
        listed = remote(s, profile, f"ls -A {_home(s.work)} 2>/dev/null | head -3")
        if listed.stdout.strip():
            raise HeimdallError(f"{s.name}:{s.work} holds files and is no work dir", hint="name an empty or new folder")
    send(s, profile, said, out=out)
    out(f"twin ready: {s.name}:{s.work}")


def profiles(s: Site, out=print) -> int:
    """`heimdall utils sites`: each profile tried, how fast, which is kept."""
    try:
        kept = tomllib.loads(_kept(s.name).read_text(encoding="utf-8")).get("profile")
    except (OSError, tomllib.TOMLDecodeError):
        kept = None
    answered = 0
    for profile in s.ssh:
        start = time.monotonic()
        done = subprocess.run([*ssh_argv(s, profile), "true"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        took = time.monotonic() - start
        answered += done.returncode == 0
        out(f"{s.name} {profile}: " + (f"answers in {took:.1f} s" if done.returncode == 0 else f"no answer ({_said(done)})")
            + (" · in use" if profile == kept else ""))
    return 0 if answered else 1


def on_site(s: Site, argv: list[str], via: str | None, overwrite: bool, slurm: bool, out=print) -> int:
    """`heimdall run … --on <site>`: sent, then run in the twin over the master (`--with slurm`: submitted; else
    detached), and an entry of kind `site` written here naming the site, the twin and the twin's own entry."""
    from . import runs
    profile, said = connect(s, via, out=out)
    send(s, profile, said, overwrite, out)
    looks = bool({"--plan", "--why", "--show-config"} & set(argv))   # nothing runs there: no --detach, no entry here
    there = [*argv, *(["--with", "slurm"] if slurm and "--with" not in argv else []), *([] if slurm or looks else ["--detach"])]
    began = time.time()
    done = remote(s, profile, heimdall_line(s, ["run", *there]))
    print(done.stdout, end="")
    print(done.stderr, end="", file=sys.stderr)
    if looks:
        return done.returncode
    twin_id = next(iter(runs.ID.findall(done.stdout)), None)
    if twin_id is None and not done.returncode:                      # a submission says no id: its newest entry there
        listed = remote(s, profile, heimdall_line(s, ["runs", "--json", "--week"]))
        try:
            rows = [r for r in json.loads(listed.stdout or "[]") if (r.get("started") or 0) >= began - 60]
        except ValueError:
            rows = []
        twin_id = max(rows, key=lambda r: r.get("started") or 0)["id"] if rows else None
    run = next((line.split()[1] for line in done.stdout.splitlines() if line.startswith("configured: ")), None)
    entry = runs.begin(runs.new_id(), {"kind": "site", "site": s.name, "twin": s.work, "twin_id": twin_id, "run": run,
                                        "argv": ["run", *there], "work": str(work_root()), "detached": True,
                                        **({"code": done.returncode, "verdict": "not run", "finished": round(time.time(), 3)}
                                           if done.returncode else {})})
    out(f"on {s.name}: {'its run ' + twin_id if twin_id else 'started'} · here {entry}")
    return done.returncode


def twin_command(s: Site, argv: list[str], via: str | None = None) -> int:
    """`heimdall site do <site> -- <command>`: a heimdall command run in the twin with this terminal (`status`, `log`,
    `runs -w`, `-s`, `--pause`). A connection that drops (ssh's 255) ends with the line that reconnects."""
    if not argv:
        raise HeimdallError("site do needs a command", hint=f"heimdall site do {s.name} -- runs -w")
    profile, _ = connect(s, via)
    done = subprocess.run([*ssh_argv(s, profile, tty=sys.stdin.isatty()), "bash -c " + shlex.quote(heimdall_line(s, argv))])
    if done.returncode == 255:
        print(f"heimdall: the connection to {s.name} dropped; again: heimdall site do {s.name} -- {shlex.join(argv)}",
              file=sys.stderr)
    return done.returncode


def refresh(entries: list) -> None:
    """The site entries that have not ended, each read by one `heimdall runs --json --month` a site: an ended twin
    run ends its entry here, with its verdict and counts."""
    from . import runs
    waiting: dict[str, list] = {}
    for e in entries:
        if e.kind == "site" and e.finished is None and e.extra.get("twin_id"):
            waiting.setdefault(e.extra.get("site"), []).append(e)
    for name, mine in waiting.items():
        try:
            s = site(name)
            profile, _ = connect(s, twin=False)
            done = remote(s, profile, heimdall_line(s, ["runs", "--json", "--month"]))
            rows = {row.get("id"): row for row in json.loads(done.stdout or "[]")} if not done.returncode else {}
        except (HeimdallError, ValueError):
            continue
        for e in mine:
            row = rows.get(e.extra["twin_id"])
            if row is None:
                continue
            fields = {k: row.get(k) for k in ("points_completed", "points_total", "points_failed")}
            if row.get("ended"):
                fields.update(verdict=row.get("state"), finished=row.get("ended"))
            else:
                fields["twin_state"] = row.get("state")
            runs.update(e.id, **fields)


def read_in_place(args) -> None:
    """`<site>:A/E/R` in a command's arguments: the fetched snapshot sites/<site>/ read in place of records/,
    results/ and reports/ for this command (one site a command)."""
    from . import paths
    root = paths.find_work()
    if root is None:
        return
    chosen = None
    for key, value in vars(args).items():
        values = value if isinstance(value, list) else [value]
        for i, item in enumerate(values):
            head, colon, rest = item.partition(":") if isinstance(item, str) else ("", "", "")
            if colon and rest and head.isidentifier() and (root / "sites" / head).is_dir():
                if chosen not in (None, head):
                    raise HeimdallError(f"{chosen}: and {head}: in one command", hint="one site's snapshot a command")
                chosen = head
                values[i] = rest
        if isinstance(value, str) and values[0] != value:
            setattr(args, key, values[0])
    if chosen:
        snapshot = root / "sites" / chosen
        for var, kind in ((paths.RECORDS_VAR, "records"), (paths.RESULTS_VAR, "results"), (paths.REPORTS_VAR, "reports")):
            os.environ[var] = str(snapshot / kind)
        paths.reset()


def _size(argv: list[str]) -> int:
    done = subprocess.run([*argv[:1], "-n", "--stats", *argv[1:]], capture_output=True, text=True, encoding="utf-8", errors="replace")
    found = [line for line in done.stdout.splitlines() if line.startswith("Total file size:")]
    return int(found[0].split(":")[1].split()[0].replace(",", "")) if found else 0


def retrieve(s: Site, target: str, via: str | None = None, library: bool = False, logs: bool = False, plan: bool = False,
             yes: bool = False, out=print) -> int:
    """`heimdall retrieve <site> [A[/E[/R]]]` into sites/<site>/, laid out as a work dir and never edited: a Run the
    site pushed to this machine's inbox (newer than the last fetch) first, then the twin's, links copied as files (--copy-links: under -R a library link is inside the tree, X5's --copy-unsafe-links would keep it)
    unless --library, without logs/ unless --logs; sites/<site>/sync.toml says what was fetched, when, from which
    revision."""
    dest = work_root() / "sites" / s.name
    work = work_meta(work_root())["name"]
    note = dest / SYNC_FILE
    try:
        last = tomllib.loads(note.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        last = {}
    rel = target.strip("/")
    inbox = himinbjorg() / "inbox" / s.name / work
    taken = []
    for pushed in sorted((inbox / "records").glob("**/" + SYNC_FILE)) if (inbox / "records").is_dir() else []:
        said = tomllib.loads(pushed.read_text(encoding="utf-8"))
        run = said.get("run", "")
        if (not rel or run == rel or run.startswith(rel + "/")) and said.get("time", "") > last.get("time", ""):
            for kind in KINDS:
                if (inbox / kind / run).is_dir():
                    (dest / kind / run).mkdir(parents=True, exist_ok=True)
                    subprocess.run(["rsync", "-a", f"{inbox / kind / run}/", f"{dest / kind / run}/"], check=True)
            taken.append(run)
            out(f"from the inbox: {s.name}:{run} (pushed {said.get('time')}, Heimdall {str(said.get('heimdall', ''))[:12]})")
    try:
        profile, answer = connect(s, via, out=out)
    except HeimdallError as error:
        if not taken:
            raise
        out(f"note: {s.name} not reached ({error.message}): the inbox's Runs alone")
        profile, answer = None, {}
    if profile:
        ssh = " ".join(shlex.quote(a) for a in ssh_argv(s, profile)[:-1])
        kinds = [*KINDS, *(["library"] if library else [])]
        sources = [f"{profile}:{_rsync_path(s.work)}/./{kind}/{rel}" if kind != "library" else f"{profile}:{_rsync_path(s.work)}/./library"
                   for kind in kinds]
        argv = ["rsync", "-aR", "--ignore-missing-args", "-e", ssh, *([] if library else ["--copy-links"]),
                *([] if logs else ["--exclude=/records/*/*/*/logs/"]), *sources, f"{dest}/"]
        size = _size(argv)
        out(f"{s.name}:{rel or 'everything'}: {size / 1e9:.2f} GB")
        if plan:
            return 0
        own = sites_settings()[0]
        if size > own["retrieve_warn"] * 1e9 and not yes:
            if not sys.stdin.isatty() or input(f"fetch {size / 1e9:.2f} GB? [y/N] ").strip().lower() != "y":
                raise HeimdallError("not fetched", hint=f"--yes fetches it; [sites] retrieve_warn is {own['retrieve_warn']} GB")
        dest.mkdir(parents=True, exist_ok=True)
        done = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if done.returncode:
            raise HeimdallError(f"the fetch from {s.name} failed: {_said(done)}")
        revision_note(s, answer, out)
    fetched = sorted({*last.get("fetched", []), *taken, *([rel or "*"] if profile else [])})
    dest.mkdir(parents=True, exist_ok=True)
    write_atomic(note, tomli_w.dumps({"site": s.name, "twin": s.work, "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                      "heimdall": answer.get("revision") or last.get("heimdall", ""), "fetched": fetched}))
    out(f"fetched into {dest}")
    return 0


def unify(name: str, run: str, as_: str | None = None, out=print) -> Path:
    """`heimdall unify <site> A/E/R [--as A/E/R]`: a fetched Run copied into this work dir's records/, results/ and
    reports/ under the next free number (or the one named), links copied as files; `unified.toml` beside its record
    says where from; its documents and marks naming the site's Run renamed. Refused: a newer record format, a target
    that holds a Run."""
    import re
    import shutil
    from .record import FORMAT
    source = work_root() / "sites" / name
    parts = run.strip("/").split("/")
    if len(parts) != 3 or not (source / "records" / run).is_dir():
        raise HeimdallError(f"{name}:{run} is no fetched Run", where=str(source / "records"),
                            hint=f"heimdall retrieve {name} {run} first; a Run is A/E/R")
    manifest = source / "records" / run / "points.json"
    made = json.loads(manifest.read_text(encoding="utf-8")).get("format", 0) if manifest.is_file() else 0
    if made > FORMAT:
        raise HeimdallError(f"{name}:{run} was recorded in format {made}, this Heimdall reads {FORMAT}", hint="update this Heimdall first")
    if as_:
        new = as_.strip("/")
        if len(new.split("/")) != 3:
            raise HeimdallError(f"--as {as_}: a Run is A/E/R")
    else:
        taken = [int(m.group(1)) for kind in ("records", "results") for f in (work_root() / kind / "/".join(parts[:2])).glob("*")
                 if (m := re.match(r"(\d+)_", f.name))]
        number = max(taken, default=0) + 1
        new = "/".join([*parts[:2], re.sub(r"^\d+", f"{number:02d}", parts[2])])
    for kind, root in (("records", records_root()), ("results", results_root()), ("reports", reports_root())):
        if (root / new).exists() and any((root / new).iterdir()):
            raise HeimdallError(f"{new} already holds a Run", where=str(root / new), hint="--as names a free one")
    for kind, root in (("records", records_root()), ("results", results_root()), ("reports", reports_root())):
        if (source / kind / run).is_dir():
            shutil.copytree(source / kind / run, root / new, symlinks=False, dirs_exist_ok=True)
            if new != run:
                for path in (root / new).rglob("*"):
                    if path.suffix in (".toml", ".json", ".yaml") and path.is_file():
                        text = path.read_text(encoding="utf-8", errors="replace")
                        if run in text:
                            path.write_text(text.replace(run, new), encoding="utf-8")
    try:
        fetched = tomllib.loads((source / SYNC_FILE).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        fetched = {}
    write_atomic(records_root() / new / "unified.toml", tomli_w.dumps({
        "unified_from": f"{name}:{run}", "heimdall": fetched.get("heimdall", ""),
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds")}))
    out(f"unified {name}:{run} as {new}: its points keep the site's identities, so this machine's plan never skips them, "
        "and the library is not merged")
    return records_root() / new
