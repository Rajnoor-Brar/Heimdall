"""The new tree's tests see only the new tree, and write only `forge/scratch/v3/` (round 61 P0c, F5)."""

import importlib
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import REPO, ROOT_VARS, SCRATCH


def test_the_old_runner_is_not_importable():
    """`runner` is the tree's own (framework/runner/, for plugins, rt2yd and scripts), each module the new one, and
    no checkout's framework/ is on the path (round 61 F5)."""
    assert all(Path(p).resolve() == REPO / "framework" for p in sys.path if p.rstrip("/").endswith("/framework"))
    runner = importlib.import_module("runner")
    assert Path(runner.__file__).resolve().parent == REPO / "framework" / "runner"
    from core.primitives import errors
    for name, target in runner.KEPT.items():
        assert importlib.import_module(f"runner.{name}") is importlib.import_module(target), name
    assert importlib.import_module("runner.errors").HeimdallError is errors.HeimdallError
    assert set(runner.KEPT) == {"errors", "formats", "results"}
    assert "core.tools.cards" in runner.PLUGINS_MAY_IMPORT
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("runner.session_plan")


def test_the_new_tree_is_first_on_the_path():
    """framework/ comes before any old framework/ on the path (a loaded recipes/ script may put its own folder first)."""
    at = sys.path.index(str(REPO / "framework"))
    assert not [p for p in sys.path[:at] if Path(p).name == "framework"]
    import core
    assert Path(core.__file__).resolve().parent == REPO / "framework" / "core"


def test_every_root_is_in_the_v3_scratch():
    assert SCRATCH.parts[-2:] == ("scratch", "v3")
    for var in ROOT_VARS:
        assert Path(os.environ[var]).is_relative_to(SCRATCH), (var, os.environ[var])


def test_the_basetemp_is_in_the_v3_scratch(tmp_path):
    assert tmp_path.is_relative_to(SCRATCH / "pytest")


def test_the_ranks_hold():
    """import-linter's contracts in pyproject.toml (design 05's ranks, corrected by round 61 F1)."""
    lint = Path(sys.executable).parent / "lint-imports"
    if not lint.exists():
        pytest.skip("no lint-imports beside this Python (recipes/config/base.toml's pypi)")
    done = subprocess.run([str(lint), "--no-cache"], cwd=REPO, capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, "PYTHONPATH": str(REPO / "framework")})
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-2000:]


def test_subprocess_checks_use_the_new_staff_cli():
    """A copied check's default launcher must exercise the new staff, not silently execute today's tree."""
    from support import HEIMDALL
    done = subprocess.run([str(HEIMDALL), "staff", "--help"], cwd=REPO, capture_output=True, text=True,
                          encoding="utf-8", env={**os.environ, "PY3": sys.executable}, timeout=30)
    assert done.returncode == 0 and "overseer" in done.stdout and "foreman" in done.stdout, done.stdout + done.stderr


def test_each_test_gets_a_scratch_home():
    assert Path(os.environ["HOME"]).is_relative_to(SCRATCH)
