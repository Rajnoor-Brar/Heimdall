"""Apptainer images (runner/image.py, launch.sh --image; V150). Nothing runs Apptainer here: a fake runtime on
PATH (a script, as the real one is a program) records what it was asked."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from runner import image
from runner.errors import HeimdallError

REPO = Path(__file__).resolve().parents[2]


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


def test_the_definition_is_filled_or_refused():
    text = image.render({"HEIMDALL": "/tmp/h", "PACKAGES": "@core-conda", "CORES": "4", "ROOT_CORES": "2",
                         "SETTINGS": "whizard.release=3.1.8", "REVISION": "abc", "BUILT": "2026-10-14"})
    assert "    /tmp/h /opt/heimdall" in text and 'packages="@core-conda"' in text and "cores=4 root_cores=2" in text
    assert "shell_rc=false whizard.release=3.1.8" in text
    assert text.index("OMPI_ALLOW_RUN_AS_ROOT=1") < text.index("python3 /opt/heimdall/recipes/build_stack.py")       # --fakeroot builds as root
    assert "heimdall.revision abc" in text and "shell_rc=false" in text and "Bootstrap: docker" in text
    with pytest.raises(HeimdallError, match="not given"):
        image.render({"HEIMDALL": "/tmp/h"})


def test_an_image_by_name_or_path(fake, tmp_path):
    (tmp_path / "Himinbjorg" / "images" / "core-conda.sif").write_text("x", encoding="utf-8")
    assert image.image_path("core-conda") == tmp_path / "Himinbjorg" / "images" / "core-conda.sif"
    with pytest.raises(HeimdallError, match="no image") as missing:
        image.image_path("core-cond")
    assert "'core-conda'" in missing.value.hint
    assert image.runtime() == str(fake / "apptainer")


def test_a_build_takes_a_clean_copy_with_fakeroot(fake, tmp_path, monkeypatch):
    monkeypatch.setattr(image, "dirty", lambda: True)
    with pytest.raises(HeimdallError, match="uncommitted changes"):
        image.build("@core-conda", out=lambda _: None)
    monkeypatch.setattr(image, "dirty", lambda: False)
    assert image.build("@core-conda", cores="4", settings=["whizard.release=3.1.8"], out=lambda _: None) == 0
    [call] = (fake / "calls.txt").read_text(encoding="utf-8").splitlines()
    words = call.split()
    assert words[:2] == ["build", "--fakeroot"] and words[2] == str(tmp_path / "Himinbjorg" / "images" / "core-conda.sif")
    seen = (fake / "seen.def").read_text(encoding="utf-8")
    assert 'packages="@core-conda"' in seen and "cores=4" in seen and "{{" not in seen.split("\nBootstrap", 1)[1]
    assert "shell_rc=false whizard.release=3.1.8" in seen


def test_a_build_binds_the_hosts_download_cache(fake, tmp_path, monkeypatch):
    monkeypatch.setattr(image, "dirty", lambda: False)
    stash = tmp_path / "Himinbjorg" / "forge" / "downloads"
    stash.mkdir(parents=True)
    assert image.build("@core-conda", out=lambda _: None) == 0
    words = (fake / "calls.txt").read_text(encoding="utf-8").split()
    assert words[:4] == ["build", "--fakeroot", "--bind", f"{stash}:/mnt"]
    seen = (fake / "seen.def").read_text(encoding="utf-8")
    assert "ln -sfn /mnt /opt/himinbjorg/forge/downloads" in seen
    assert seen.index("rm /opt/himinbjorg/forge/downloads") < seen.index("rm -rf /opt/himinbjorg/forge")   # never emptied


def test_a_point_in_an_image_records_it(tmp_path, monkeypatch):
    assert image.inside() is None or os.environ.get("APPTAINER_CONTAINER")
    labels = tmp_path / "labels.json"
    labels.write_text(json.dumps({"heimdall.revision": "abc", "org.label-schema.x": "y"}), encoding="utf-8")
    monkeypatch.setattr(image, "LABELS", labels)
    monkeypatch.setenv("APPTAINER_CONTAINER", "/images/core.sif")
    assert image.inside() == {"path": "/images/core.sif", "labels": {"heimdall.revision": "abc"}}


def test_launch_runs_in_an_image_with_a_clean_environment(fake, tmp_path, monkeypatch):
    (tmp_path / "Himinbjorg" / "images" / "core.sif").write_text("x", encoding="utf-8")
    study = tmp_path / "Study"
    study.mkdir()
    (study / "heimdall.toml").write_text('[work]\nname = "Demo"\n', encoding="utf-8")
    monkeypatch.setenv("HEIMDALL_WORKDIRS", str(tmp_path / "workdirs.toml"))
    from runner import workdirs
    workdirs.record(study)
    env = {**os.environ}
    sif = tmp_path / "Himinbjorg" / "images" / "core.sif"
    done = subprocess.run([str(REPO / "launch.sh"), "--image", "core", "heimdall", "where"], cwd=tmp_path, env=env,
                          capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    done = subprocess.run([str(REPO / "launch.sh"), "--gjallarhorn", "--image", "core", "--dev", "Demo"], cwd=tmp_path,
                          env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    first, second = (fake / "calls.txt").read_text(encoding="utf-8").splitlines()
    assert first == f"exec --cleanenv --bind {tmp_path} --pwd {tmp_path} {sif} /opt/heimdall/launch.sh heimdall where"   # passed on as typed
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


def test_shim_install_names_its_image_and_refuses_outside_one(scratch):
    shims = scratch / "shims"
    assert subprocess.run([str(REPO / "launch.sh"), "--install-shim", str(shims)], capture_output=True, text=True,
                          env={k: v for k, v in os.environ.items() if not k.endswith("_CONTAINER")}).returncode == 2
    done = subprocess.run([str(REPO / "launch.sh"), "--install-shim", str(shims)], capture_output=True, text=True,
                          env={**os.environ, "APPTAINER_CONTAINER": str(scratch / "x.sif")})
    assert done.returncode == 0 and os.access(shims / "heimdall", os.X_OK)
    text = (shims / "heimdall").read_text(encoding="utf-8")
    assert f"sif=${{HEIMDALL_IMAGE:-{scratch / 'x.sif'}}}" in text and "@SIF@" not in text


def test_shim_runs_on_bash_4_2_no_bare_expansion_of_an_array_that_may_be_empty():
    """param's bash is 4.2 (CentOS 7): under `set -u` an empty array's "${a[@]}" is an unbound variable there (bash 4.4
    allows it, so nothing run here sees it). The shim stopped at once with HEIMDALL_BINDS unset (round 46 P12.6)."""
    import re
    text = (REPO / "recipes" / "platforms" / "container" / "shim.sh").read_text(encoding="utf-8")
    assert "set -uo pipefail" in text
    always = {"argv", "binds", "inner"}                  # each given an element before it is expanded
    bare = [m.group(1) for m in re.finditer(r'(?<![+-])"\$\{(\w+)\[@\]\}"', text) if m.group(1) not in always]
    assert bare == [], bare


def test_shim_binds_by_one_rule_and_passes_a_clean_environment(shimmed):
    work, path, runtime, sif = shimmed
    done = shim(work, path, "where")
    assert done.returncode == 0, done.stdout + done.stderr
    call = (runtime / "calls.txt").read_text(encoding="utf-8").splitlines()[-1].split()
    binds = [call[i + 1] for i, word in enumerate(call) if word == "--bind"]
    state = os.environ["HIMINBJORG"]
    assert call[:2] == ["exec", "--cleanenv"] and binds[:2] == [state, str(work.root)]       # the work dir is $PWD here
    assert Path(binds[2]).name.startswith("heimdall-relay.") and not Path(binds[2]).exists()   # gone with the command
    assert call[-4:] == [str(sif), "/opt/heimdall/launch.sh", "heimdall", "where"]
    passed = dict(line.split("=", 1) for line in (runtime / "env.txt").read_text(encoding="utf-8").splitlines())
    assert passed["HIMINBJORG"] == state and passed["HEIMDALL_IMAGE"] == str(sif) and passed["HEIMDALL_SHIM"] == str(path)
    assert passed["SLURM_JOB_ID"] == "7" and passed["HEIMDALL_TEST_PASSED"] == "yes"
    assert passed["HEIMDALL_WORK"] == str(work.root) and "PATH" not in passed and "HEIMDALL_INSTALL" not in passed


def test_shim_relay_runs_slurms_commands_on_the_host_and_nothing_else(shimmed):
    work, path, _, _ = shimmed
    asked = ("from runner import paths; import json; print(json.dumps([paths.host_which('sbatch'), "
             "paths.host_run(['sbatch', '--parsable', 'x.sbatch']).stdout.strip(), "
             "(lambda d: (d.returncode, d.stderr.strip()))(paths.host_run(['rm', '-rf', 'x'])), "
             "__import__('shutil').which('sbatch')]))")
    done = shim(work, path, "--raw", "env", f"PYTHONPATH={REPO / 'framework'}", "python3", "-c", asked)
    assert done.returncode == 0, done.stderr
    which, job, refused, inside = json.loads(done.stdout.strip().splitlines()[-1])
    assert which.endswith("/bin/sbatch") and job == "101" and inside is None             # no Slurm in the image
    assert refused == [126, "the relay runs Slurm's commands only, not 'rm'"]
    assert work.calls() == ["sbatch --parsable x.sbatch"]


def test_submit_inside_an_image_sbatch_on_the_host_and_jobs_through_the_shim(shimmed):
    work, path, _, sif = shimmed
    done = shim(work, path, "run", "--with", "slurm", "P/c")
    assert done.returncode == 0, done.stdout + done.stderr
    assert [c.split()[0] for c in work.calls()].count("sbatch") >= 2                  # every job, by the host's sbatch
    folder = work.submissions()[-1]
    for script in folder.glob("*.sbatch"):
        text = script.read_text(encoding="utf-8")
        assert "source " not in text and f"export HEIMDALL_IMAGE={sif}" in text, script.name
        assert text.rstrip().splitlines()[-1].startswith(f"exec {path} run "), script.name
    status = shim(work, path, "runs", "P/c/01_three")
    assert status.returncode == 0 and any(c.startswith("squeue") for c in work.calls()), status.stderr


def test_build_the_work_dirs_code_is_the_images_own_by_its_revision(shimmed):
    work, path, runtime, sif = shimmed
    assert shim(work, path, "where").returncode == 0
    binds = [w for line in (runtime / "calls.txt").read_text(encoding="utf-8").splitlines()
             for i, w in enumerate(line.split()) if i and line.split()[i - 1] == "--bind"]
    assert binds[-1] == f"{work.root}/build-images/unknown:{work.root}/build"          # this test's image has no labels
    other = sif.with_name("other.sif")
    other.write_text("x", encoding="utf-8")
    assert shim(work, path, "where", ).returncode == 0
    done = subprocess.run([str(path), "where"], cwd=work.root, env={**work.env, "HEIMDALL_IMAGE": str(other)},
                          capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert done.returncode == 0, done.stderr
    calls = (runtime / "calls.txt").read_text(encoding="utf-8").splitlines()
    assert calls[-2] == f"inspect --labels {other}" and f"--bind {work.root}/build-images/0abc12:{work.root}/build" in calls[-1]
    assert (work.root / "build-images" / "0abc12").is_dir() and (work.root / "build").is_dir()


def test_revision_a_record_in_an_image_names_the_images_revision(scratch, monkeypatch):
    from runner import record
    copy = scratch / "opt-heimdall"                                    # a copied tree: no git
    copy.mkdir()
    monkeypatch.setattr(record, "heimdall_root", lambda: copy)
    assert record.git_state(copy) == {}
    monkeypatch.setattr(record, "inside", lambda: {"path": "/i/core.sif", "labels": {"heimdall.revision": "0abc12"}})
    assert record.git_state(copy) == {"revision": "0abc12", "dirty": False, "image": "/i/core.sif"}
    assert record.git_state(scratch) == {}                             # another folder: no image's revision


# ── a checkout over the image (round 48 P0) ─────────────────────────────────────────────────────────────────────

def test_shim_binds_a_checkout_over_the_images_heimdall_and_passes_its_revision(shimmed):
    """HEIMDALL_DEV (or --install-shim's --dev): that checkout runs as /opt/heimdall, on the image's stack and apps; the
    image has no git, so the shim reads the checkout's revision on the host for the record."""
    work, path, runtime, _ = shimmed
    done = subprocess.run([str(path), "where"], cwd=work.root, env={**work.env, "HEIMDALL_DEV": str(REPO)},
                          capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert done.returncode == 0, done.stderr
    call = (runtime / "calls.txt").read_text(encoding="utf-8").splitlines()[-1].split()
    assert f"{REPO}:/opt/heimdall" in [call[i + 1] for i, word in enumerate(call) if word == "--bind"]
    passed = dict(line.split("=", 1) for line in (runtime / "env.txt").read_text(encoding="utf-8").splitlines())
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    assert passed["HEIMDALL_DEV"] == str(REPO) and passed["HEIMDALL_DEV_REVISION"].split("+")[0] == head
    refused = subprocess.run([str(path), "where"], cwd=work.root, env={**work.env, "HEIMDALL_DEV": str(work.root)},
                             capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert refused.returncode == 1 and "no Heimdall checkout" in refused.stderr
    baked = path.parent.parent / "baked"                     # the checkout written in by --install-shim's --dev (param's)
    assert subprocess.run([str(REPO / "launch.sh"), "--install-shim", str(baked), "--dev", str(REPO)], capture_output=True,
                          env={**os.environ, "APPTAINER_CONTAINER": str(path.parent.parent / "core.sif")}).returncode == 0
    done = subprocess.run([str(baked / "heimdall"), "where"], cwd=work.root, env=work.env, capture_output=True, text=True,
                          encoding="utf-8", timeout=300)
    assert done.returncode == 0, done.stderr
    assert f"--bind {REPO}:/opt/heimdall" in (runtime / "calls.txt").read_text(encoding="utf-8").splitlines()[-1]


def test_shim_install_bakes_in_a_checkout(scratch):
    shims = scratch / "shims"
    env = {**os.environ, "APPTAINER_CONTAINER": str(scratch / "x.sif")}
    done = subprocess.run([str(REPO / "launch.sh"), "--install-shim", str(shims), "--dev", str(REPO)], capture_output=True,
                          text=True, env=env)
    assert done.returncode == 0, done.stderr
    assert f"dev=${{HEIMDALL_DEV-{REPO}}}" in (shims / "heimdall").read_text(encoding="utf-8")
    bad = subprocess.run([str(REPO / "launch.sh"), "--install-shim", str(shims), "--dev", str(scratch)], capture_output=True,
                         text=True, env=env)
    assert bad.returncode == 2 and "no Heimdall checkout" in bad.stderr


def test_revision_a_record_in_an_image_over_a_checkout_names_the_checkouts(scratch, monkeypatch):
    from runner import record
    copy = scratch / "opt-heimdall"
    copy.mkdir()
    monkeypatch.setattr(record, "heimdall_root", lambda: copy)
    monkeypatch.setattr(record, "inside", lambda: {"path": "/i/core.sif", "labels": {"heimdall.revision": "0abc12"}})
    monkeypatch.setenv("HEIMDALL_DEV", "/home/u/Heimdall")
    monkeypatch.setenv("HEIMDALL_DEV_REVISION", "f00d+dirty")
    assert record.git_state(copy) == {"revision": "f00d", "dirty": True, "image": "/i/core.sif", "checkout": "/home/u/Heimdall"}
    monkeypatch.setenv("HEIMDALL_DEV_REVISION", "f00d")
    assert record.git_state(copy)["dirty"] is False
