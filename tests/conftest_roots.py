"""The roots of the overhaul's tests (round 61 P0c), set without pytest so the plan recorder (tests/golden/record.py,
on the old tree) and tests/conftest.py (on the new) plan in the same work, with the same build."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

ROOT_VARS = ("HEIMDALL_WORK", "HEIMDALL_RESULTS", "HEIMDALL_RECORDS", "HEIMDALL_CACHE", "HEIMDALL_REPORTS",
             "HEIMDALL_WORKDIRS", "HEIMDALL_RUNS", "HIMINBJORG")


def _sync(src: Path, dst: Path) -> None:
    """dst mirrors src file by file: only what differs is copied, and dst's build/ is left alone."""
    want = {p.relative_to(src) for p in src.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    for rel in sorted(want):
        a, b = src / rel, dst / rel
        if not b.is_file() or b.read_bytes() != a.read_bytes():
            b.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(a, b)
    for path in sorted(dst.rglob("*"), reverse=True) if dst.is_dir() else ():
        rel = path.relative_to(dst)
        if rel.parts[0] == "build":
            continue
        if path.is_file() and rel not in want:
            path.unlink()
        elif path.is_dir() and not any(path.iterdir()):
            path.rmdir()


def _shadow_machine(repo: Path, real: Path, forge: Path, shadow: Path) -> None:
    """Build `shadow` and make it Himinbjorg: the built parts linked, the settings its own. The apps, installs and
    forge stay the real root's, as the stack loaded them, so the identities are as they were."""
    pinned = {"HEIMDALL_APPS": os.environ.get("HEIMDALL_APPS") or str(real / "apps"),
              "HEIMDALL_INSTALL": os.environ.get("HEIMDALL_INSTALL") or str(real / "stack"),
              "HEIMDALL_FORGE": str(forge)}
    (shadow / "forge").mkdir(parents=True, exist_ok=True)
    links = {name: real / name for name in ("stack", "base", "apps", "stacks", "venv3")}
    links["forge/downloads"] = real / "forge" / "downloads"
    for name, target in links.items():
        link = shadow / name
        if link.is_symlink() and link.resolve() != target.resolve():
            link.unlink()
        if target.exists() and not link.is_symlink():
            link.symlink_to(target)
    (shadow / "machine.toml").write_bytes((repo / "recipes" / "config" / "machine.template.toml").read_bytes())
    (shadow / "recipes.toml").write_text("# this test session's own recipes: none\n", encoding="utf-8")
    os.environ["HIMINBJORG"] = str(shadow)
    os.environ.update(pinned)


def set_roots(repo: Path, real: Path, forge: Path, scratch: Path) -> None:
    """The fixture work synced into `scratch`/work, the shadow Himinbjorg `scratch`/machine, every HEIMDALL_* root."""
    _sync(repo / "tests" / "fixtures" / "work", scratch / "work")
    os.environ["HEIMDALL"] = str(repo)
    os.environ["HEIMDALL_TESTS_LIVE_MACHINE"] = str(real)
    _shadow_machine(repo, real, forge, scratch / "machine")
    os.environ.pop("HEIMDALL_CONFIGS", None)
    os.environ["HEIMDALL_WORK"] = str(scratch / "work")
    os.environ["HEIMDALL_RESULTS"] = str(scratch / "results")
    os.environ["HEIMDALL_RECORDS"] = str(scratch / "records")
    os.environ["HEIMDALL_CACHE"] = str(scratch / "cache")
    os.environ["HEIMDALL_REPORTS"] = str(scratch / "reports")
    os.environ["HEIMDALL_WORKDIRS"] = str(scratch / "workdirs.toml")
    os.environ["HEIMDALL_RUNS"] = str(scratch / "runs")
    os.environ["HEIMDALL_CHECK_EVENTS"] = "1"
    os.environ.pop("HEIMDALL_CLUSTER_JOB", None)
