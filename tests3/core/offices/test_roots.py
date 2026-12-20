"""The program root and the state root apart (design 19 P3 step 3, round 46 P12.2): inside an image, what runs is its
own Himinbjorg ($HIMINBJORG_IMAGE, read-only) and what is kept is the host's ($HIMINBJORG). The image root here is a
read-only folder in the test's scratch; every write lands in the scratch state root."""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

import pytest

from core.primitives import image
from core.primitives import paths
from core.offices import workdirs

from conftest import REPO  # noqa: E402  (the worktree)


@pytest.fixture
def roots(scratch, monkeypatch):
    """(the image's root, read-only, with its stack, apps, base and machine.sh; the host's state root)."""
    program, state = scratch / "opt" / "himinbjorg", scratch / "Himinbjorg"
    env = program / "base" / ".pixi" / "envs" / "default"
    for folder in ("stack/LHAPDF", "apps", "base/.pixi/envs/default/bin"):           # LHAPDF: built into the image
        (program / folder).mkdir(parents=True)
    (program / "base" / "activate.sh").write_text("", encoding="utf-8")      # the build writes it (build_stack.py)
    (program / "machine.sh").write_text("export HEIMDALL_TEST_LINES=image\n", encoding="utf-8")
    state.mkdir()
    read_only = (program / "stack", program / "apps", env / "bin", program / "base", program)
    for folder in read_only:
        folder.chmod(stat.S_IRUSR | stat.S_IXUSR)
    for var in ("HEIMDALL_INSTALL", "HEIMDALL_APPS", "HEIMDALL_FORGE", "HEIMDALL_STACK", "HEIMDALL_RUNS",
                "HEIMDALL_WORKDIRS"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HIMINBJORG_IMAGE", str(program))
    monkeypatch.setenv("HIMINBJORG", str(state))
    monkeypatch.setenv("HEIMDALL_MACHINE", str(state))
    yield program, state
    for folder in reversed(read_only):
        folder.chmod(0o755)                              # the basetemp is wiped by the next session


def test_the_program_runs_from_the_image_and_the_state_is_the_hosts(roots):
    program, state = roots
    assert paths.program_root() == program and paths.himinbjorg() == state
    assert (paths.stack_dir(), paths.installs_dir(), paths.apps_dir()) == (program, program / "stack", program / "apps")
    assert paths.forge_dir() == state / "forge"                       # builds and scratch: writable
    assert paths.machine_file() == state / "machine.toml" and paths.runs_folder() == state / "runs"
    assert workdirs.registry_file() == state / "workdirs.toml" and image.images_dir() == state / "images"
    assert paths.portable_texts()(f"{program}/stack/bin/x {state}/tools/y") == "{stack}/bin/x {machine}/tools/y"
    assert paths.portable_texts()(f"{program}/share/z") == "{machine}/share/z"     # the image's reads as the host's


def test_outside_an_image_both_are_himinbjorg(roots, monkeypatch):
    _, state = roots
    monkeypatch.delenv("HIMINBJORG_IMAGE")
    assert paths.program_root() == state and paths.stack_dir() == state and paths.forge_dir() == state / "forge"


def test_the_loader_takes_the_image_for_the_program_and_the_host_for_the_forge_and_pdf_sets(roots):
    program, state = roots
    (state / "pdfsets").mkdir()
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ["HOME"], "HIMINBJORG": str(state),
           "HIMINBJORG_IMAGE": str(program)}
    shown = subprocess.run(["bash", "-c", 'source "$0" "" >/dev/null 2>&1; echo "$HEIMDALL_INSTALL|$HEIMDALL_APPS|'
                            '$HEIMDALL_VENV|$HEIMDALL_FORGE|${HEIMDALL_TEST_LINES-}|$HIMINBJORG|$LHAPDF_DATA_PATH"',
                            str(REPO / "gjallarhorn.sh")],
                           env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert shown.stdout.strip().split("|") == [str(program / "stack"), str(program / "apps"),
                                               str(program / "base" / ".pixi" / "envs" / "default"),
                                               str(state / "forge"), "image", str(state),
                                               f"{program}/stack/LHAPDF/share/LHAPDF:{state}/pdfsets"], shown.stderr
