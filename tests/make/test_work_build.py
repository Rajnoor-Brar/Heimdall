"""Round 65 P10d4: the copied `make/work.mk` builds a work dir's module program, included as a work dir's Makefile
includes it, and through a one-line `framework/work.mk` (A29): it finds `rules.mk` beside itself, wherever the tree is.
One small program needing no library (`// requires: none`), -j 1, no Rivet plugin: the build stays light."""

from __future__ import annotations

import os
import shutil
import subprocess

import pytest

from conftest import REPO

WORK_MK = REPO / "framework" / "make" / "work.mk"

pytestmark = pytest.mark.skipif(not os.environ.get("HEIMDALL_INSTALL") or not shutil.which("make"),
                                reason="the stack is not loaded (source Heimdall's gjallarhorn.sh)")


def _work(root, include: str):
    (root / "modules" / "P").mkdir(parents=True)
    (root / "modules" / "P" / "T.cc").write_text("// requires: none\nint main() { return 0; }\n", encoding="utf-8")
    (root / "Makefile").write_text(f"include {include}\n", encoding="utf-8")
    return root


def _make(work, *goals: str) -> subprocess.CompletedProcess:
    return subprocess.run(["make", "-C", str(work), "--no-print-directory", "-j", "1", *goals], capture_output=True,
                          text=True, encoding="utf-8", timeout=300)


@pytest.mark.parametrize("through", ["direct", "one_line"])
def test_a_work_dir_builds_its_module_program_with_the_copied_rules(scratch, through):
    include = str(WORK_MK)
    if through == "one_line":                           # A29: framework/work.mk, one line including make/work.mk
        wrapper = scratch / "framework" / "work.mk"
        wrapper.parent.mkdir()
        wrapper.write_text(f"include {WORK_MK}\n", encoding="utf-8")
        include = str(wrapper)
    work = _work(scratch / "w", include)
    counted = _make(work, "counts")
    assert counted.returncode == 0, counted.stderr
    assert counted.stdout.split() == ["1", "0"]
    built = _make(work, "all")
    assert built.returncode == 0, built.stdout[-2000:] + built.stderr[-2000:]
    assert os.access(work / "build" / "P" / "T.exe", os.X_OK)


@pytest.mark.parametrize("second", [False, True])
def test_the_stacks_pythia_comes_before_the_bases(tmp_path, second):
    """A base with conda-forge's Pythia in it: the stack's own folder is first on the line; without one, not named."""
    base, stack = tmp_path / "base", tmp_path / "stack"
    for folder in (stack / "pythia8" / "lib", base / "lib"):
        folder.mkdir(parents=True)
    (stack / "pythia8" / "lib" / "libpythia8.so").touch()
    if second:
        (base / "lib" / "libpythia8.so").touch()
    rules = (REPO / "framework" / "make" / "rules.mk").read_text(encoding="utf-8")
    lines = [line for line in rules.splitlines() if line.split(" ")[0] in ("BASE", "ON_BASE", "OWN_PYTHIA", "comma")]
    assert len(lines) == 4
    (tmp_path / "Makefile").write_text("\n".join([*lines, "all:", "\t@echo '$(BASE)'"]) + "\n", encoding="utf-8")
    said = subprocess.run(["make", "-s", f"HEIMDALL_BASE={base}", f"HEIMDALL_INSTALL={stack}"], cwd=tmp_path, text=True,
                          capture_output=True, check=True).stdout.split()
    folders = [word for word in said if word.startswith("-L")]
    assert folders == [*([f"-L{stack}/pythia8/lib"] if second else []), f"-L{base}/lib"]
