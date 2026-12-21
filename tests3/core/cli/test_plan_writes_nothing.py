"""`--plan` writes nothing (V434, the 2026-11-29 decision): every command that takes it, run under a work dir, a second
work dir made read-only, changes no file and meets no write it was refused."""

from __future__ import annotations

from pathlib import Path

import pytest

from work_stub import RUN, Work


def _tree(*roots: Path) -> dict[str, tuple]:
    """Each file's and folder's (kind, size, mtime) under `roots`, links not followed."""
    out = {}
    for root in roots:
        for path in [root, *root.rglob("*")]:
            st = path.lstat()
            out[str(path)] = ("d" if path.is_dir() and not path.is_symlink() else "f", st.st_size, st.st_mtime_ns)
    return out


def _mode(roots: list[Path], writable: bool) -> None:
    for root in roots:
        for path in [root, *root.rglob("*")]:
            if path.is_symlink():
                continue
            mode = path.stat().st_mode
            path.chmod(mode | 0o200 if writable else mode & ~0o222)


@pytest.fixture
def frozen(scratch):
    """A work dir with a Run (its points) and an archive of its assignment, and a second empty work dir: each read-only
    while the test runs."""
    work = Work(scratch)
    done = work.heimdall("run", "P/c", "--stages", "points", "--plain", "--wait")   # the new run returns at the launch
    assert done.returncode == 0, done.stdout + done.stderr
    done = work.heimdall("u-lib", "archive", "P", "--keep", "--yes")
    assert done.returncode == 0, done.stdout + done.stderr
    (packed,) = (work.root / "archives").glob("P-*.tar.gz")
    second = scratch / "second"
    second.mkdir()
    (second / "heimdall.toml").write_text('[work]\nname = "s"\n', encoding="utf-8")
    roots = [work.root, second]                       # no registry until G25 (round 66)
    _mode(roots, writable=False)
    try:
        yield work, packed, second, roots
    finally:
        _mode(roots, writable=True)


def test_every_plan_writes_nothing(frozen):
    work, packed, second, roots = frozen
    before = _tree(*roots)
    commands = [
        ("run", "P/c", "--plan"),
        ("run", "--with", "slurm", "P/c", "--plan"),
        ("plot", f"P/c/{RUN}", "--plan"),
        ("u-res", "stats", f"P/c/{RUN}", "--plan"),
        ("u-res", "report", f"P/c/{RUN}", "--plan"),
        ("u-rec", "clean", "--plan"),
        ("runs", "--clean", "--plan"),
        ("u-lib", "prune", "--plan"),
        ("u-lib", "adopt", f"P/c/{RUN}", "--plan"),
        ("u-lib", "archive", "P", "--plan"),
        ("u-lib", "reinstate", str(packed), "--into", str(second), "--plan"),
    ]
    for argv in commands:
        done = work.heimdall(*argv)
        said = done.stdout + done.stderr
        assert "Traceback" not in said and "Permission denied" not in said and "Read-only" not in said, (argv, said)
        assert done.returncode in (0, 2), (argv, said)
    assert _tree(*roots) == before


def test_report_init_with_plan_is_refused_before_a_write(frozen):
    work, *_ = frozen
    done = work.heimdall("u-res", "report", "P/new.toml", "--init", f"P/c/{RUN}", "--plan")
    assert done.returncode == 2 and "--init writes a recipe; --plan writes nothing" in done.stderr
