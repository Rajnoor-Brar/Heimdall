"""Apptainer images (runner/image.py, launch.sh --image; V150). Nothing runs Apptainer here: a fake runtime on
PATH (a script, as the real one is a program) records what it was asked."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from core.primitives import plugins

REPO = Path(__file__).resolve().parents[3]


@pytest.fixture
def fake(tmp_path, monkeypatch):
    """A fake `apptainer` first on PATH: its arguments to calls.txt, its definition file copied beside them."""
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "apptainer").write_text('#!/bin/bash\nprintf "%s\\n" "$*" >> "$(dirname "$0")/calls.txt"\n'
                                    'for a; do case "$a" in *.def) cp "$a" "$(dirname "$0")/seen.def" ;; esac; done\n',
                                    encoding="utf-8")
    (bin_ / "apptainer").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_}:{os.environ['PATH']}")
    monkeypatch.setenv("HIMINBJORG", str(tmp_path / "Himinbjorg"))
    (tmp_path / "Himinbjorg" / "images").mkdir(parents=True)
    return bin_


IMAGES = plugins.load(REPO / "recipes" / "engine" / "images.py", "images")
VALUES = {"HEIMDALL": "/tmp/h", "ANSWERS": "/tmp/answers.toml", "PACKAGES": "@core", "SETTINGS": "whizard.release=3.1.8",
          "REVISION": "abc", "ANSWERS_SHA": "0123456789ab", "BUILT": "2026-10-14"}


def test_launch_runs_in_an_image_with_a_clean_environment(fake, tmp_path, monkeypatch):
    (tmp_path / "Himinbjorg" / "images" / "core.sif").write_text("x", encoding="utf-8")
    study = tmp_path / "Study"
    study.mkdir()
    (study / "heimdall.toml").write_text('[work]\nname = "Demo"\n', encoding="utf-8")
    monkeypatch.setenv("HEIMDALL_WORKDIRS", str(tmp_path / "workdirs.toml"))
    from core.offices import workdirs
    workdirs.record(study)
    env = {**os.environ}
    sif = tmp_path / "Himinbjorg" / "images" / "core.sif"
    done = subprocess.run([str(REPO / "launch.sh"), "--image", "core", "heimdall", "u-env", "where"], cwd=tmp_path, env=env,
                          capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    done = subprocess.run([str(REPO / "launch.sh"), "--gjallarhorn", "--image", "core", "--dev", "Demo"], cwd=tmp_path,
                          env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    first, second = (fake / "calls.txt").read_text(encoding="utf-8").splitlines()
    assert first == f"exec --cleanenv --bind {tmp_path} --pwd {tmp_path} {sif} /opt/heimdall/launch.sh heimdall u-env where"   # passed on as typed
    assert second == f"exec --cleanenv --bind {study} --bind {REPO}:/opt/heimdall --pwd {study} {sif} /opt/heimdall/launch.sh"


# ── the shim and its relay (design 19 P3 steps 4–6, round 46 P12.3–P12.4) ──────────────────────────────────────────

#: A fake runtime that is the image: `exec [--cleanenv] [--bind B]… [--pwd P] <sif> /opt/heimdall/launch.sh <argv…>`
#: runs this checkout's launch.sh with only what APPTAINERENV_ passes (a clean environment), the loaded stack as the
#: image's own program root, and a PATH with no Slurm on it: whatever reaches Slurm goes through the relay.
RUNTIME = '''#!/bin/bash
printf "%s\\n" "$*" >> "$(dirname "$0")/calls.txt"
[ "$1" = inspect ] && { echo "heimdall.revision: 0abc12"; exit 0; }
shift
while [ $# -gt 0 ]; do case $1 in --cleanenv) shift ;; --bind|--pwd) shift 2 ;; *) break ;; esac; done
shift
[ "$1" = /opt/heimdall/launch.sh ] && shift
passed=()
for v in $(compgen -e); do case $v in APPTAINERENV_*) passed+=("${v#APPTAINERENV_}=${!v}") ;; esac; done
printf "%s\\n" "${passed[@]}" | sort > "$(dirname "$0")/env.txt"
exec env -i HOME="$HOME" PATH="$INSIDE_PATH" HIMINBJORG_IMAGE="$INSIDE_PROGRAM" "${passed[@]}" "$INSIDE_LAUNCH" "$@"
'''


@pytest.fixture
def shimmed(scratch):
    """test_cluster's work dir (stub sbatch, squeue, scancel on the host's PATH), a fake image and its shim."""
    from test_cluster import Work
    work = Work(scratch)
    runtime = scratch / "runtime"
    runtime.mkdir()
    (runtime / "apptainer").write_text(RUNTIME, encoding="utf-8")
    (runtime / "apptainer").chmod(0o755)
    sif = scratch / "core.sif"
    sif.write_text("x", encoding="utf-8")
    shims = scratch / "shims"
    done = subprocess.run([str(REPO / "launch.sh"), "--install-shim", str(shims)], env={**os.environ, "APPTAINER_CONTAINER": str(sif)},
                          capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    host = os.environ["PATH"]
    work.env.update(PATH=f"{runtime}{os.pathsep}{scratch / 'bin'}{os.pathsep}{host}", INSIDE_PATH=host,
                    INSIDE_PROGRAM=str(Path(os.environ["HEIMDALL_INSTALL"]).parent), INSIDE_LAUNCH=str(REPO / "launch.sh"),
                    SLURM_JOB_ID="7", HEIMDALL_TEST_PASSED="yes")
    for var in ("HEIMDALL_INSTALL", "HEIMDALL_APPS", "HEIMDALL_FORGE", "HEIMDALL_BASE", "HEIMDALL_VENV"):
        work.env.pop(var, None)                                       # a host with no stack: the image's
    return work, shims / "heimdall", runtime, sif


def shim(work, path: Path, *argv: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(path), *argv], cwd=work.root, env=work.env, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


def test_shim_binds_by_one_rule_and_passes_a_clean_environment(shimmed):
    work, path, runtime, sif = shimmed
    done = shim(work, path, "u-env", "where")
    assert done.returncode == 0, done.stdout + done.stderr
    call = (runtime / "calls.txt").read_text(encoding="utf-8").splitlines()[-1].split()
    binds = [call[i + 1] for i, word in enumerate(call) if word == "--bind"]
    state = os.environ["HIMINBJORG"]
    assert call[:2] == ["exec", "--cleanenv"] and binds[:2] == [state, str(work.root)]       # the work dir is $PWD here
    assert Path(binds[2]).name.startswith("heimdall-relay.") and not Path(binds[2]).exists()   # gone with the command
    assert call[-5:] == [str(sif), "/opt/heimdall/launch.sh", "heimdall", "u-env", "where"]
    passed = dict(line.split("=", 1) for line in (runtime / "env.txt").read_text(encoding="utf-8").splitlines())
    assert passed["HIMINBJORG"] == state and passed["HEIMDALL_IMAGE"] == str(sif) and passed["HEIMDALL_SHIM"] == str(path)
    assert passed["SLURM_JOB_ID"] == "7" and passed["HEIMDALL_TEST_PASSED"] == "yes"
    assert passed["HEIMDALL_WORK"] == str(work.root) and "PATH" not in passed and "HEIMDALL_INSTALL" not in passed


def test_build_the_work_dirs_code_is_the_images_own_by_its_revision(shimmed):
    work, path, runtime, sif = shimmed
    assert shim(work, path, "u-env", "where").returncode == 0
    binds = [w for line in (runtime / "calls.txt").read_text(encoding="utf-8").splitlines()
             for i, w in enumerate(line.split()) if i and line.split()[i - 1] == "--bind"]
    assert binds[-1] == f"{work.root}/build-images/unknown:{work.root}/build"          # this test's image has no labels
    other = sif.with_name("other.sif")
    other.write_text("x", encoding="utf-8")
    assert shim(work, path, "u-env", "where", ).returncode == 0
    done = subprocess.run([str(path), "u-env", "where"], cwd=work.root, env={**work.env, "HEIMDALL_IMAGE": str(other)},
                          capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert done.returncode == 0, done.stderr
    calls = (runtime / "calls.txt").read_text(encoding="utf-8").splitlines()
    assert calls[-2] == f"inspect --labels {other}" and f"--bind {work.root}/build-images/0abc12:{work.root}/build" in calls[-1]
    assert (work.root / "build-images" / "0abc12").is_dir() and (work.root / "build").is_dir()


# ── a checkout over the image (round 48 P0) ─────────────────────────────────────────────────────────────────────

def test_shim_binds_a_checkout_over_the_images_heimdall_and_passes_its_revision(shimmed):
    """HEIMDALL_DEV (or --install-shim's --dev): that checkout runs as /opt/heimdall, on the image's stack and apps; the
    image has no git, so the shim reads the checkout's revision on the host for the record."""
    work, path, runtime, _ = shimmed
    done = subprocess.run([str(path), "u-env", "where"], cwd=work.root, env={**work.env, "HEIMDALL_DEV": str(REPO)},
                          capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert done.returncode == 0, done.stderr
    call = (runtime / "calls.txt").read_text(encoding="utf-8").splitlines()[-1].split()
    assert f"{REPO}:/opt/heimdall" in [call[i + 1] for i, word in enumerate(call) if word == "--bind"]
    passed = dict(line.split("=", 1) for line in (runtime / "env.txt").read_text(encoding="utf-8").splitlines())
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    assert passed["HEIMDALL_DEV"] == str(REPO) and passed["HEIMDALL_DEV_REVISION"].split("+")[0] == head
    refused = subprocess.run([str(path), "u-env", "where"], cwd=work.root, env={**work.env, "HEIMDALL_DEV": str(work.root)},
                             capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert refused.returncode == 1 and "no Heimdall checkout" in refused.stderr
    baked = path.parent.parent / "baked"                     # the checkout written in by --install-shim's --dev (param's)
    assert subprocess.run([str(REPO / "launch.sh"), "--install-shim", str(baked), "--dev", str(REPO)], capture_output=True,
                          env={**os.environ, "APPTAINER_CONTAINER": str(path.parent.parent / "core.sif")}).returncode == 0
    done = subprocess.run([str(baked / "heimdall"), "u-env", "where"], cwd=work.root, env=work.env, capture_output=True, text=True,
                          encoding="utf-8", timeout=300)
    assert done.returncode == 0, done.stderr
    assert f"--bind {REPO}:/opt/heimdall" in (runtime / "calls.txt").read_text(encoding="utf-8").splitlines()[-1]
