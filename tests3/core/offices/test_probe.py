"""`core.offices.probe`'s rows for the new staff (round 63 P7a; design 31 · 01 § The wire; A19): CurveZMQ on each
side, `sbatch --test-only` from the node, and a TCP connection from the node to the login side's advertised address.
Both sides run on this machine, in the test's scratch, with a stub `sbatch` first on `PATH`; the TCP row crosses a
real socket on 127.0.0.1. Run on a cluster in round 64."""

from __future__ import annotations

import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest
import zmq

from core.offices import probe
from core.primitives import paths

FRAMEWORK3 = Path(probe.__file__).resolve().parents[2]


@pytest.fixture
def site(scratch, monkeypatch):
    """A work dir with [slurm] in its heimdall.toml, a Himinbjorg of the test's, a stub `sbatch` first on PATH."""
    work, bin_ = scratch / "W", scratch / "bin"
    work.mkdir()
    bin_.mkdir()
    (scratch / "machine").mkdir()
    (work / "heimdall.toml").write_text('[work]\nname = "w"\n[slurm]\npartition = "day"\n', encoding="utf-8")
    for var, value in (("HIMINBJORG", scratch / "machine"), ("HEIMDALL_WORK", work),
                       ("HEIMDALL_PROBE_HOSTS", "local=file:///etc/hostname"), ("STUBLOG", scratch / "stub.log")):
        monkeypatch.setenv(var, str(value))
    monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}{os.environ['PATH']}")
    paths.reset()
    yield work, bin_
    paths.reset()


def stub(bin_: Path, name: str, text: str) -> None:
    (bin_ / name).write_text("#!/bin/bash\n" + text, encoding="utf-8")
    (bin_ / name).chmod(0o755)


def test_curve_is_reported_as_libzmq_has_it():
    said = probe.curve()
    assert said.startswith("yes") if zmq.has("curve") else said.startswith("fails")
    assert zmq.zmq_version() in said


def test_sbatch_test_only_is_accepted_or_says_slurms_words(site, scratch):
    _, bin_ = site
    script = scratch / "probe.sbatch"
    script.write_text("#!/bin/bash\n", encoding="utf-8")
    stub(bin_, "sbatch", 'echo "sbatch $*" >> "$STUBLOG"\necho "sbatch: Job 1 to start at now" >&2\n')
    assert probe.test_only(script) == "accepted"
    assert (scratch / "stub.log").read_text(encoding="utf-8").strip() == f"sbatch --test-only {script}"
    stub(bin_, "sbatch", 'echo "sbatch: error: Batch job submission failed: Access denied" >&2\nexit 1\n')
    assert probe.test_only(script) == "fails: sbatch: error: Batch job submission failed: Access denied"


def test_no_sbatch_on_the_node_is_a_failed_row(scratch, monkeypatch):
    monkeypatch.setenv("PATH", str(scratch))                # nothing there
    assert probe.test_only(scratch / "probe.sbatch") == "fails: no sbatch here"


def test_the_node_reaches_the_login_side_over_tcp():
    server, where = probe.listen("127.0.0.1")
    with server:
        thread = threading.Thread(target=probe.serve_one, args=(server, "c0ffee"))
        thread.start()
        assert probe.reach_tcp(where) == "c0ffee"
        thread.join(5)
    assert probe.reach_tcp(where, timeout=1).startswith(f"fails: {where}")     # nothing listens now


def test_both_sides_carry_the_new_rows_and_agree(site):
    work, bin_ = site
    stub(bin_, "sbatch", 'echo "sbatch: Job 1 to start at now" >&2\n')
    folder = work / "probe"
    folder.mkdir()
    (folder / "probe.sbatch").write_text("#!/bin/bash\n", encoding="utf-8")
    server, where = probe.listen("127.0.0.1")
    with server:
        login = probe.here(folder, work, tcp=where)
        thread = threading.Thread(target=probe.serve_one, args=(server, login["token"]))
        thread.start()
        there = probe.node(folder)
        thread.join(5)
    for name in ("curve", "sbatch --test-only", "tcp to the login side"):
        assert probe.verdict(name, login[name], there[name]) == "same", (name, login[name], there[name])
    assert there["tcp address"] == where
    rows = "\n".join(probe.table(login, there))
    assert "tcp to the login side" in rows and "sbatch --test-only" in rows and "curve" in rows


def test_the_probe_imports_nothing_but_paths_and_errors():
    """It runs on a site before any stack: a fresh interpreter, only framework3/ on its path; pyzmq only if there."""
    done = subprocess.run([sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, {str(FRAMEWORK3)!r})\n"
                           "import core.offices.probe\n"
                           "print(sorted(m for m in sys.modules if m.startswith('core') or m == 'zmq'))"],
                          capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    listed = eval(done.stdout.strip())
    assert "zmq" not in listed
    assert {m for m in listed if not m.startswith("core.primitives") and m not in ("core",)} == {"core.offices",
                                                                                               "core.offices.probe"}
