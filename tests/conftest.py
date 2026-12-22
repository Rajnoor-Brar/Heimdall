"""Test setup for the overhaul's tree (round 61 P0c), the same shape as tests/conftest.py, in roots of its own.

* `framework/` is first on sys.path, and every entry ending in `/framework` is removed: the base's `heimdall.pth` puts
  the main checkout's `framework/` on every Python's path, so a new module importing `runner` would silently get
  `main`'s (round 61 F5). `tests/test_isolation.py` proves only the three external runner aliases remain.
* Every root is under `<forge>/scratch/v3/`, never the old suite's `<forge>/scratch/`: the fixture work synced into
  `v3/work/`, the `HEIMDALL_*` roots, a shadow Himinbjorg `v3/machine/` (the real root's stack/, base/, apps/ and
  forge/downloads/ linked, its own settings), the basetemp `v3/pytest/` and hypothesis' database `v3/hypothesis/`.
  So the two suites never share a folder (round 61 RD4).
* The session guards: tests/fixtures and tests/reference come out byte for byte as they went in, and the live
  Himinbjorg's settings, stamps and apps are untouched.
* The scratch work's module programs and Rivet plugins are made once per session (framework/work.mk), when the stack
  is loaded: planning reads a plugin's .info. `work_built` is that build, or a skip without the stack.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]                  # the worktree
sys.path[:] = [p for p in sys.path if not p.rstrip("/").endswith("/framework")]
sys.path.insert(0, str(REPO / "framework"))
sys.path.insert(1, str(REPO / "tests"))
for _helpers in ("painter", "plots", "stats", "core/errand", "golden"):  # today's plot tests import each other's helpers by name (P10c)
    sys.path.append(str(REPO / "tests" / _helpers))

from conftest_roots import ROOT_VARS, set_roots  # noqa: E402,F401  (ROOT_VARS: test_isolation)

REAL_MACHINE = Path(os.environ.get("HEIMDALL_TESTS_LIVE_MACHINE") or os.environ.get("HIMINBJORG")
                    or "~/Himinbjorg").expanduser()          # live: read, never written
FORGE = Path(os.environ.get("HEIMDALL_FORGE") or REAL_MACHINE / "forge")
SCRATCH = FORGE / "scratch" / "v3"
SHADOW = SCRATCH / "machine"
FIXTURE = REPO / "tests" / "fixtures" / "work"
WORK = SCRATCH / "work"


set_roots(REPO, REAL_MACHINE, FORGE, SCRATCH)
TEST_HOME = SCRATCH / "home"
TEST_HOME.mkdir(parents=True, exist_ok=True)
os.environ["HOME"] = str(TEST_HOME)
#: bin/heimdall runs this session's Python, not a scratch machine's base (which few scratch machines have).
os.environ.setdefault("PY3", sys.executable)

try:                                                    # hypothesis keeps its examples in scratch, not ./.hypothesis
    from hypothesis import settings
    from hypothesis.database import DirectoryBasedExampleDatabase
    settings.register_profile("v3", database=DirectoryBasedExampleDatabase(str(SCRATCH / "hypothesis")))
    settings.load_profile("v3")
except ImportError:                                     # a base without hypothesis: no property tests to run
    pass

OURS = (REPO / "tests" / "fixtures", REPO / "tests" / "reference")


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    if not config.option.basetemp:
        config.option.basetemp = str(SCRATCH / "pytest")
    # a session started in the background inherits SIGINT ignored, and Python then raises no KeyboardInterrupt
    if signal.getsignal(signal.SIGINT) == signal.SIG_IGN:
        signal.signal(signal.SIGINT, signal.default_int_handler)


def _hashes(tops) -> dict[str, str]:
    seen = {}
    for top in tops:
        for path in sorted(top.rglob("*")) if top.is_dir() else ():
            if path.is_file() and "__pycache__" not in path.parts:
                seen[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return seen


def _changed(before: dict, after: dict) -> list[str]:
    return sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))


@pytest.fixture(scope="session", autouse=True)
def the_fixtures_are_left_alone():
    ours = _hashes(OURS)
    yield
    changed = _changed(ours, _hashes(OURS))
    assert not changed, "tests changed their fixtures or reference data:\n  " + "\n  ".join(changed[:20])


def _live_state() -> dict[str, str]:
    """The real Himinbjorg's settings (hashed), its stamps and its apps (size and mtime)."""
    seen = {}
    for name in ("machine.toml", "recipes.toml"):
        path = REAL_MACHINE / name
        seen[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""
    for top in (Path(os.environ["HEIMDALL_APPS"]), Path(os.environ["HEIMDALL_INSTALL"]) / ".stamps"):
        for path in sorted(top.rglob("*")) if top.is_dir() else ():
            if path.is_file() and "__pycache__" not in path.parts:
                info = path.stat()
                seen[str(path)] = f"{info.st_size}:{info.st_mtime_ns}"
    return seen


@pytest.fixture(scope="session", autouse=True)
def the_live_himinbjorg_is_left_alone():
    live = _live_state()
    yield
    changed = _changed(live, _live_state())
    assert not changed, "tests changed the live Himinbjorg:\n  " + "\n  ".join(changed[:20])


_made: list[subprocess.CompletedProcess] = []
#: What one of ROOT's or Rivet's compilers takes at its most, in GB (docs/rules/invariants.md § Machine).
COMPILER_GB = 3


def _jobs() -> int:
    """How many compilers at once: no more than the cores this may use, nor than the memory free now holds. One a
    core, they once took the whole machine down."""
    cores = len(os.sched_getaffinity(0))
    free = next((int(line.split()[1]) for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines()
                 if line.startswith("MemAvailable:")), 0) / 1024 ** 2
    return max(1, min(cores, int(free // COMPILER_GB)))


def _make_work() -> subprocess.CompletedProcess | None:
    """`make all` in the scratch work, once per session; None without the stack."""
    if not os.environ.get("HEIMDALL_INSTALL") or not shutil.which("rivet-build"):
        return None
    if not _made:
        _made.append(subprocess.run(["make", "-C", str(WORK), "--no-print-directory", "-j", str(_jobs()), "all"], capture_output=True, text=True, encoding="utf-8"))
    return _made[0]


@pytest.fixture(scope="session")
def work_built() -> Path:
    """The scratch work's build/ (module programs, Rivet/), made by framework/work.mk."""
    done = _make_work()
    if done is None:
        pytest.skip("the stack is not loaded (source Heimdall's gjallarhorn.sh)")
    if done.returncode:
        pytest.fail("make in the scratch work failed:\n" + done.stdout[-3000:] + done.stderr[-3000:])
    return WORK / "build"


def pytest_collection_modifyitems(config, items):
    """A slow test runs only when a `-m` names it (`-m slow`), alone (invariants); with the scratch work built."""
    for item in items:
        if item.get_closest_marker("slow"):
            item.fixturenames.insert(0, "work_built")
            if not config.option.markexpr:
                item.add_marker(pytest.mark.skip(reason="slow: run with -m slow, alone"))


@pytest.fixture(autouse=True)
def an_empty_registry():
    """Each test starts with no work dir recorded and no run recorded."""
    Path(os.environ["HEIMDALL_WORKDIRS"]).unlink(missing_ok=True)
    shutil.rmtree(os.environ["HEIMDALL_RUNS"], ignore_errors=True)


@pytest.fixture
def scratch(tmp_path_factory) -> Path:
    """A fresh directory under the basetemp (forge/scratch/v3/pytest/) for one test."""
    return Path(tmp_path_factory.mktemp("t", numbered=True))


@pytest.fixture(autouse=True)
def a_scratch_home_and_fresh_work_root(tmp_path_factory, monkeypatch):
    """A test may change its own rc files, never the developer's; each test resolves its own work dir."""
    from core.primitives import paths
    monkeypatch.setenv("HOME", str(tmp_path_factory.mktemp("home")))
    paths.forget_work()
    paths.ask_keep([])
    yield
    paths.forget_work()


@pytest.fixture
def fork_server(monkeypatch):
    """A test's own, for one that runs a foreman in the test's process. A fork server keeps the environment it was
    started in, so one left by an earlier test gave the process workers that test's folders. The one the other tests
    share (the drawing pool's) is untouched."""
    from multiprocessing import forkserver
    own = forkserver.ForkServer()
    for name in ("ensure_running", "get_inherited_fds", "connect_to_new_process", "set_forkserver_preload"):
        monkeypatch.setattr(forkserver, name, getattr(own, name))
    yield
    if own._forkserver_alive_fd is not None:
        os.close(own._forkserver_alive_fd)             # it ends once its last worker has; nobody waits for it


@pytest.fixture(scope="session", autouse=True)
def the_scratch_work_is_built():
    _make_work()
