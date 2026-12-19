"""Apptainer images (runner/image.py, launch.sh --image; V150). Nothing runs Apptainer here: a fake runtime on
PATH (a script, as the real one is a program) records what it was asked."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from core.primitives import image, plugins
from core.primitives.errors import HeimdallError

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


def test_the_definition_is_filled_or_refused():
    """recipes/engine/images.py fills heimdall.def: the installer runs inside on the answers it was given."""
    text = IMAGES.render(VALUES)
    assert "    /tmp/h /opt/heimdall" in text and "    /tmp/answers.toml /opt/answers.toml" in text
    assert "install.py --answers /opt/answers.toml --yes machine=/opt/himinbjorg" in text
    assert "shell_rc=false whizard.release=3.1.8" in text
    assert text.index("OMPI_ALLOW_RUN_AS_ROOT=1") < text.index("recipes/engine/install.py")      # --fakeroot builds as root
    assert "heimdall.revision abc" in text and "heimdall.answers 0123456789ab" in text and "Bootstrap: docker" in text
    assert 'echo "heimdall.arch $(uname -m)" >> "${APPTAINER_LABELS:-$SINGULARITY_LABELS}"' in text
    with pytest.raises(IMAGES.Refused, match="not given"):
        IMAGES.render({"HEIMDALL": "/tmp/h"})


def test_an_image_by_name_or_path(fake, tmp_path):
    (tmp_path / "Himinbjorg" / "images" / "core.sif").write_text("x", encoding="utf-8")
    assert image.image_path("core") == tmp_path / "Himinbjorg" / "images" / "core.sif"
    with pytest.raises(HeimdallError, match="no image") as missing:
        image.image_path("core-cond")
    assert "'core'" in missing.value.hint
    assert image.runtime() == str(fake / "apptainer")


def test_a_build_takes_a_clean_copy_with_fakeroot_and_binds_the_downloads(fake, tmp_path):
    stash = tmp_path / "Himinbjorg" / "forge" / "downloads"
    stash.mkdir(parents=True)
    target = tmp_path / "out" / "core.sif"
    IMAGES.build('[install]\ntoolkit = "core"\n', "@core", ["whizard.release=3.1.8"], target, stash,
                 allow_dirty=False, out=lambda _: None)
    [call] = (fake / "calls.txt").read_text(encoding="utf-8").splitlines()
    words = call.split()
    assert words[:5] == ["build", "--fakeroot", "--bind", f"{stash}:/mnt", str(target)]
    seen = (fake / "seen.def").read_text(encoding="utf-8")
    assert "heimdall.packages @core" in seen and "{{" not in seen.split("\nBootstrap", 1)[1]
    assert "shell_rc=false whizard.release=3.1.8" in seen and "ln -sfn /mnt /opt/himinbjorg/forge/downloads" in seen
    assert seen.index("rm /opt/himinbjorg/forge/downloads") < seen.index("rm -rf /opt/himinbjorg/forge")   # never emptied
    assert target.with_name("core.sif.log").is_file()


def test_a_point_in_an_image_records_it(tmp_path, monkeypatch):
    assert image.inside() is None or os.environ.get("APPTAINER_CONTAINER")
    labels = tmp_path / "labels.json"
    labels.write_text(json.dumps({"heimdall.revision": "abc", "org.label-schema.x": "y"}), encoding="utf-8")
    monkeypatch.setattr(image, "LABELS", labels)
    monkeypatch.setenv("APPTAINER_CONTAINER", "/images/core.sif")
    assert image.inside() == {"path": "/images/core.sif", "labels": {"heimdall.revision": "abc"}}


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










def test_revision_a_record_in_an_image_names_the_images_revision(scratch, monkeypatch):
    from core.tools import record
    copy = scratch / "opt-heimdall"                                    # a copied tree: no git
    copy.mkdir()
    monkeypatch.setattr(record, "heimdall_root", lambda: copy)
    assert record.git_state(copy) == {}
    monkeypatch.setattr(record, "inside", lambda: {"path": "/i/core.sif", "labels": {"heimdall.revision": "0abc12"}})
    assert record.git_state(copy) == {"revision": "0abc12", "dirty": False, "image": "/i/core.sif"}
    assert record.git_state(scratch) == {}                             # another folder: no image's revision


# ── a checkout over the image (round 48 P0) ─────────────────────────────────────────────────────────────────────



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
    from core.tools import record
    copy = scratch / "opt-heimdall"
    copy.mkdir()
    monkeypatch.setattr(record, "heimdall_root", lambda: copy)
    monkeypatch.setattr(record, "inside", lambda: {"path": "/i/core.sif", "labels": {"heimdall.revision": "0abc12"}})
    monkeypatch.setenv("HEIMDALL_DEV", "/home/u/Heimdall")
    monkeypatch.setenv("HEIMDALL_DEV_REVISION", "f00d+dirty")
    assert record.git_state(copy) == {"revision": "f00d", "dirty": True, "image": "/i/core.sif", "checkout": "/home/u/Heimdall"}
    monkeypatch.setenv("HEIMDALL_DEV_REVISION", "f00d")
    assert record.git_state(copy)["dirty"] is False
