"""The block Heimdall keeps in ~/.bashrc and ~/.zshrc (runner/shellrc.py, V143): `gjallarhorn [title]` and
`bifrost`. Every rc file here is in the test's own folder; HOME is never the user's."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from core.primitives import plugins
from core.offices import shell as shellrc
from core.offices import workdirs
from support import needs_env

from conftest import REPO  # noqa: E402  (the worktree)
NEEDS_ENV = needs_env()


def test_the_block_goes_in_once_and_comes_out_leaving_the_rest(tmp_path):
    rc = tmp_path / ".bashrc"
    mine = "# my settings\nexport A=1\nalias ll='ls -l'"                    # no final newline
    rc.write_text(mine, encoding="utf-8")
    text = shellrc.block("bash", REPO, Path("~/Himinbjorg").expanduser())
    assert shellrc.status(rc, text) == "absent"
    assert shellrc.install(rc, text) == "written" and shellrc.install(rc, text) == "unchanged"
    written = rc.read_text(encoding="utf-8")
    assert written.startswith(mine + "\n\n") and written.count(shellrc.BEGIN) == 1 and written.endswith(shellrc.END + "\n")
    assert shellrc.status(rc, text) == "installed"
    assert shellrc.remove(rc) and rc.read_text(encoding="utf-8") == mine + "\n"
    assert not shellrc.remove(rc)


def test_another_root_s_block_is_left_unless_replaced(tmp_path):
    rc = tmp_path / ".bashrc"
    here = shellrc.block("bash", REPO, tmp_path / "Himinbjorg")
    other = shellrc.block("bash", REPO, tmp_path / "Elsewhere")
    shellrc.install(rc, other)
    rc.write_text(rc.read_text(encoding="utf-8") + "export AFTER=1\n", encoding="utf-8")
    assert shellrc.install(rc, here, replace=False) == "another" and shellrc.status(rc, here) == "another"
    assert shellrc.install(rc, here) == "replaced"
    assert shellrc.status(rc, here) == "installed" and rc.read_text(encoding="utf-8").endswith("export AFTER=1\n")
    assert f"export HIMINBJORG={tmp_path / 'Himinbjorg'}" in here                  # not the default: named
    assert "HIMINBJORG" not in shellrc.block("bash", REPO, Path("~/Himinbjorg").expanduser())


def test_a_linked_rc_keeps_its_link(tmp_path):
    dotfiles = tmp_path / "dotfiles"
    dotfiles.mkdir()
    (dotfiles / "bashrc").write_text("export A=1\n", encoding="utf-8")
    rc = tmp_path / ".bashrc"
    rc.symlink_to(dotfiles / "bashrc")
    shellrc.install(rc, shellrc.block("bash", REPO, tmp_path))
    assert rc.is_symlink() and shellrc.BEGIN in (dotfiles / "bashrc").read_text(encoding="utf-8")


def test_the_files_follow_the_login_shell_and_what_is_there(tmp_path):
    assert shellrc.rc_files(tmp_path, "/bin/bash") == [("bash", tmp_path / ".bashrc")]
    assert shellrc.rc_files(tmp_path, "/usr/bin/zsh") == [("zsh", tmp_path / ".zshrc")]
    (tmp_path / ".bashrc").write_text("", encoding="utf-8")
    assert shellrc.rc_files(tmp_path, "/bin/zsh") == [("bash", tmp_path / ".bashrc"), ("zsh", tmp_path / ".zshrc")]


def test_both_blocks_define_gjallarhorn_and_bifrost(tmp_path):
    bash = shellrc.block("bash", REPO, tmp_path)
    assert subprocess.run(["bash", "-n"], input=bash, text=True, encoding="utf-8").returncode == 0
    assert f"source {REPO}/gjallarhorn.sh \"$@\"" in bash and f"{REPO}/framework/bin/bifrost \"$@\"" in bash
    zsh = shellrc.block("zsh", REPO, tmp_path)
    assert f"{REPO}/launch.sh --gjallarhorn \"$@\"" in zsh and "compdef _gjallarhorn gjallarhorn" in zsh
    with pytest.raises(ValueError):
        shellrc.block("fish", REPO, tmp_path)


def test_a_build_writes_the_block_once_and_leaves_another(tmp_path, monkeypatch, capsys):
    bs = plugins.load(REPO / "recipes" / "engine" / "build_stack.py", "build_stack")
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("SHELL", "/bin/bash")
    bs.shell_block(tmp_path / "Himinbjorg")
    assert "gjallarhorn [title] and bifrost written in" in capsys.readouterr().err
    assert shellrc.status(home / ".bashrc", shellrc.block("bash", REPO, tmp_path / "Himinbjorg")) == "installed"
    bs.shell_block(tmp_path / "Scratch")                                      # a scratch root's build
    assert "another checkout's or Himinbjorg's" in capsys.readouterr().err
    assert shellrc.status(home / ".bashrc", shellrc.block("bash", REPO, tmp_path / "Himinbjorg")) == "installed"


@NEEDS_ENV
def test_gjallarhorn_loads_the_environment_and_goes_to_the_work_dir(tmp_path, monkeypatch):
    study = tmp_path / "Study"
    study.mkdir()
    (study / "heimdall.toml").write_text('[work]\nname = "Demo"\n', encoding="utf-8")
    monkeypatch.setenv("HEIMDALL_WORKDIRS", str(tmp_path / "workdirs.toml"))
    workdirs.record(study)
    machine = Path(os.environ["HIMINBJORG"]).expanduser()
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))                                       # the block's ~ is this one's
    shellrc.install(home / ".bashrc", shellrc.block("bash", REPO, machine))
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "HEIMDALL_WORKDIRS": str(tmp_path / "workdirs.toml")}
    done = subprocess.run(["bash", "-c", """source ~/.bashrc
        gjallarhorn Demo >/dev/null; pwd; echo "$HEIMDALL_ENV_LOADED"
        gjallarhorn Demi; echo "rc=$?"; pwd; type -t bifrost"""], env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert done.stdout.splitlines() == [str(study), str(machine / "stack"), "rc=1", str(study), "function"], done.stderr   # the block's machine's stack
    assert "no work dir titled 'Demi'" in done.stderr and "did you mean 'Demo'" in done.stderr


@NEEDS_ENV
def test_launch_runs_a_command_whose_words_are_not_a_title(tmp_path):
    env = {"HOME": str(tmp_path), "PATH": "/usr/bin:/bin", "HIMINBJORG": os.environ["HIMINBJORG"]}
    done = subprocess.run([str(REPO / "launch.sh"), "heimdall", "u-env", "where", "--heimdall"], env=env, capture_output=True,
                          text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0 and done.stdout.strip() == str(REPO), done.stderr


# ── an image host (round 48 P1) ────────────────────────────────────────────────────────────────────────────────

def test_an_image_hosts_gjallarhorn_opens_the_images_shell_through_its_shim_in_the_titles_work_dir(tmp_path):
    """A host whose stack is an image's (param): `gjallarhorn [title]` is the shim's `--raw --gjallarhorn`, run in the
    title's work dir (workdirs.toml) and leaving this shell where it was; no bifrost (the image is read-only)."""
    study = tmp_path / "Study"
    study.mkdir()
    machine = tmp_path / "Himinbjorg"
    machine.mkdir()
    (machine / "workdirs.toml").write_text(f'["Demo"]\npath = "{study}"\nrecognised = "2026-12-07"\n', encoding="utf-8")
    shim = tmp_path / "bin" / "heimdall"
    shim.parent.mkdir()
    shim.write_text('#!/bin/bash\necho "shim $PWD $*"\n', encoding="utf-8")
    shim.chmod(0o755)
    for shell in ("bash", "zsh"):
        block = shellrc.block(shell, REPO, machine, shim=shim)
        assert "bifrost" not in block.replace("bifrost --shell", "")
        if shell == "zsh" and not any((Path(d) / "zsh").exists() for d in os.environ["PATH"].split(os.pathsep)):
            continue
        rc = tmp_path / f"rc.{shell}"
        rc.write_text(block, encoding="utf-8")
        done = subprocess.run([shell, "-c", f"""cd {tmp_path}; source {rc}
            gjallarhorn Demo; gjallarhorn; pwd; gjallarhorn Demi; echo "rc=$?"; typeset -f bifrost >/dev/null || echo none"""],
            capture_output=True, text=True, encoding="utf-8", timeout=60, env={"PATH": os.environ["PATH"], "HOME": str(tmp_path)})
        assert done.stdout.splitlines() == [f"shim {study} --raw --gjallarhorn", f"shim {tmp_path} --raw --gjallarhorn",
                                            str(tmp_path), "rc=1", "none"], (shell, done.stdout, done.stderr)
        assert "no work dir titled 'Demi'" in done.stderr


def test_an_image_hosts_block_is_written_by_the_shims_install(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    env = {"PATH": os.environ["PATH"], "HOME": str(home), "SHELL": "/bin/bash", "APPTAINER_CONTAINER": str(tmp_path / "x.sif")}
    done = subprocess.run([str(REPO / "launch.sh"), "--install-shim", str(tmp_path / "bin"), "--shell"], env=env,
                          capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    shim = tmp_path / "bin" / "heimdall"
    assert shellrc.status(home / ".bashrc", shellrc.block("bash", REPO, home / "Himinbjorg", shim=shim)) == "installed"
