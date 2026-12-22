"""Helpers the integration tests share: run `heimdall` in the scratch work, with its outputs under a scratch folder.

The work dir is forge/scratch/work, the fixture's synced copy (HEIMDALL_WORK, set by conftest.py and inherited
here): configs resolve under its configs/, module programs and plugins are in its build/ (`work_built`).
"""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]                  # Heimdall
LEGACY_TAG = "heimdall-2-final"                             # Heimdall 2, as `main` was before the overhaul's merge


def _legacy_checkout() -> Path:
    """Heimdall 2's checkout, `LEGACY_TAG` as a git worktree in the live forge's scratch: made once, by whichever
    session needs it first, and shared by them all."""
    import fcntl
    machine = Path(os.environ.get("HEIMDALL_TESTS_LIVE_MACHINE") or os.environ.get("HIMINBJORG")
                   or "~/Himinbjorg").expanduser()
    at = machine / "forge" / "scratch" / LEGACY_TAG
    if not (at / ".git").exists():
        at.parent.mkdir(parents=True, exist_ok=True)
        with (at.parent / f".{LEGACY_TAG}.lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not (at / ".git").exists():
                subprocess.run(["git", "worktree", "prune"], cwd=REPO, check=True)
                subprocess.run(["git", "worktree", "add", "--detach", str(at), LEGACY_TAG], cwd=REPO, check=True,
                               capture_output=True)
    return at


LEGACY_REPO = _legacy_checkout()
LEGACY_HEIMDALL = LEGACY_REPO / "framework" / "bin" / "heimdall"  # intentional comparisons only
HEIMDALL = REPO / "framework" / "bin" / "heimdall"
HEIMDALL3 = HEIMDALL          # the new tree's (round 65 P10d4), on $PY3 in tests
WORK = Path(os.environ.get("HEIMDALL_WORK") or Path(os.environ.get("HEIMDALL_FORGE") or Path(os.environ.get("HIMINBJORG") or "~/Himinbjorg").expanduser() / "forge") / "scratch" / "work")
BUILD = WORK / "build"


def python_env() -> str | None:
    """How this Himinbjorg's Python environment is loaded: "base" (the conda base, `<machine>/base/activate.sh`), or
    None when it is not made yet."""
    machine = Path(os.environ.get("HIMINBJORG") or "~/Himinbjorg").expanduser()
    return "base" if (machine / "base" / "activate.sh").is_file() else None


def needs_env():
    """A test that loads the stack's environment in a shell: skipped where there is none to load."""
    import pytest
    return pytest.mark.skipif(python_env() is None, reason="no Python environment in Himinbjorg: build the stack")


def beside(folder: Path) -> Path:
    """The fixture's cards (configs/Demo/'s files that are no TOML) copied into `folder`, so an errand file written
    there finds them (a bare name is beside the file naming it)."""
    import shutil
    from core.primitives.paths import configs_root
    for card in (configs_root() / "Demo").iterdir():
        if card.is_file() and card.suffix != ".toml" and not (folder / card.name).exists():
            shutil.copy(card, folder / card.name)
    return folder


def apps() -> Path:
    """Heimdall's compiled apps, for the loaded stack (`heimdall utils build --framework`)."""
    from core.primitives.paths import apps_dir
    return apps_dir()


def env(where: Path) -> dict:
    """The environment of a run whose records/, cache/ and results/ are under `where`."""
    return dict(os.environ, HEIMDALL_RECORDS=str(where / "records"), HEIMDALL_CACHE=str(where / "cache"),
                HEIMDALL_RESULTS=str(where / "results"))


def heimdall(where: Path, *args: str, command: str = "run", plain: bool = True, timeout: float = 1800,
        wait: bool = True):
    """The new tree's `heimdall <command> ARGS` with outputs under `where` (round 65 P10d5: today's took `--plain`; a
    `run` now takes `--wait`, followed to its end): the finished process, or (wait=False) the running one, its output
    merged into stdout."""
    args = [str(a) for a in args]
    keep = []
    while "--keep" in args:                            # run --keep waits for round 66: the work dir's [run] keep
        at = args.index("--keep")
        keep.append(args.pop(at + 1))
        args.pop(at)
    args = [w for a in args for w in (["--intensity", "verbose"] if a == "--logs" else [a])]   # --logs is that now
    argv = [str(HEIMDALL3), command, *args, *(["--wait"] if plain and command == "run" else [])]
    environment = {**env(where), "PY3": sys.executable}
    if keep:
        with kept(keep):
            return subprocess.run(argv, cwd=WORK, env=environment, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=timeout)
    if not wait:
        return subprocess.Popen(argv, cwd=WORK, env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8")
    return subprocess.run(argv, cwd=WORK, env=environment, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


@contextlib.contextmanager
def kept(words: list[str]):
    """The scratch work dir's heimdall.toml with `[run] keep = words` for the while (a test's scratch, restored)."""
    marker = WORK / "heimdall.toml"
    text = marker.read_text(encoding="utf-8")
    marker.write_text(text + f"\n[run]\nkeep = {json.dumps(words)}\n", encoding="utf-8")
    try:
        yield
    finally:
        marker.write_text(text, encoding="utf-8")


def heimdall_ok(where: Path, *args: str, timeout: float = 1800) -> str:
    """`heimdall run ARGS --wait` (the new tree's), which must succeed; its stdout."""
    done = heimdall(where, *args, timeout=timeout)
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    return done.stdout


def folder(config: str, configuration: str | None = None, where: Path | None = None) -> Path:
    """<project>/<run name>/<NN_label> of a configuration, as the runner names it (tools_point.run_dir, V45):
    tests never spell the layout out. A v3 configuration without a serial is numbered by the runner
    (V131): its newest folder under `where`'s records/ or results/, else 01, its first."""
    from core.errand import config as configmod
    from core.tools import tools_point
    errand = configmod.load(config)
    c = errand.pick(configuration)
    if c.serial_auto:
        taken = set()
        for root in ((where / "records", where / "results") if where is not None else ()):
            parent = root / errand.assignment / (c.run_folder or errand.name)
            taken |= {int(p.name.split("_", 1)[0]) for p in (parent.iterdir() if parent.is_dir() else ())
                      if p.name.split("_", 1)[0].isdigit() and p.name.split("_", 1)[-1] == c.folder}
        c.serial = max(taken, default=1)
    return tools_point.run_dir(errand, c)


def records(where: Path) -> Path:
    """`where`'s records/: a configuration's points.json, cluster submissions, journal and folders (V157)."""
    return where / "records"


def point_records(where: Path, run_folder: Path, point: str) -> Path:
    """A point's provenance, identity and .complete: records/<run>/points/<point> (V157)."""
    return where / "records" / run_folder / "points" / point


def point_logs(where: Path, run_folder: Path, point: str) -> Path:
    """A point's one folder (G14 a): its cards and configs, its working files while it runs or with `[run] keep`
    work: records/<run>/points/<point>."""
    return where / "records" / run_folder / "points" / point


def tool_log(where: Path, run_folder: Path, point: str, stem: str) -> str:
    """A tool's whole stream, its newest try's, as text (a failed tool's, every tool's with --intensity verbose):
    records/<run>/logs/<attempt>/points/<point>/<stem>.<try>.log[.zst] (design 31 · 03)."""
    from core.logging import read
    found = sorted((where / "records" / run_folder / "logs").glob(f"*/points/{point}/{stem}.*.log*"),
                   key=lambda p: p.stat().st_mtime)
    assert found, f"no log {stem} of {point} under {where / 'records' / run_folder / 'logs'}"
    return read.plain_text(found[-1])


def prepared(where: Path, run_folder: Path, point: str, tag: str, attempt: int) -> bool:
    """Whether a tool's prepare ran in a launch (its log there: a hit on its cache writes none), not a cache hit."""
    return any((where / "records" / run_folder / "logs" / f"{attempt:03d}" / "points" / point).glob(f"{tag}:prepare.*.log*"))


def point_results(where: Path, run_folder: Path, point: str) -> Path:
    """A point's products: results/<run>/points/<point> (V157)."""
    return where / "results" / run_folder / "points" / point


def pages(where: Path, run_folder: Path, set_name: str = "totality") -> Path:
    """A configuration's page documents, a set's (V164): .cache/<P>/plots/<name>/<NN_cfg>/<set>."""
    return where / "cache" / run_folder.parts[0] / "plots" / Path(*run_folder.parts[1:]) / set_name


def v3(text: str) -> str:
    """A test's errand text written in the model's keys (event_count, [errand.cfgs.<n>], baseconfig, …) as the errand
    file that reads to it (helpers.as_file): only that form is read."""
    import tomllib
    from helpers import file_text                    # tests's own (round 64 P10c), never tests/runner's: it imports runner
    return file_text(tomllib.loads(text))


def shipped_release(name: str) -> str:
    """The release a shipped recipe builds by default (recipes/packages/<name>/recipe.toml): a test names no version."""
    import tomllib
    data = tomllib.loads((REPO / "recipes" / "packages" / name / "recipe.toml").read_text(encoding="utf-8"))
    return str(data.get("release", data.get("default")))


def account(run: Path) -> list[dict]:
    """A Run's latest run's account: its latest launch's jobs' events.jsonl, in the order they began (design 29)."""
    import json
    from runner import launch
    found = launch.accounts(run)
    return [json.loads(line) for file in (launch.events_of(found[-1]) if found else [])
            for line in file.read_text(encoding="utf-8").splitlines()]
