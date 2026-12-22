"""`heimdall utils setup` and `heimdall u-env where` (doc:layout): a work dir from the template, never
overwriting; which Heimdall and work dir a shell sees; the [framework] expects warning."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from core.primitives import paths
from core.offices import setup
from core.primitives.errors import HeimdallError
from support import HEIMDALL, REPO, WORK, apps, needs_env

NEEDS_ENV = needs_env()

PLACEHOLDERS = {"name", "revision", "date", "A", "a"}


@pytest.fixture
def quiet():
    lines: list[str] = []
    return lines.append, lines


@pytest.fixture
def git_identity(monkeypatch):
    for var in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(var, "Heimdall tests")
    for var in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(var, "tests@heimdall.invalid")


def test_the_template_names_only_known_placeholders():
    for path in setup.TEMPLATE.rglob("*"):
        if path.is_file():
            names = set(re.findall(r"\{\{(\w+)\}\}", path.read_text(encoding="utf-8")))
            assert names <= PLACEHOLDERS, f"{path.relative_to(REPO)}: {sorted(names - PLACEHOLDERS)}"


def test_a_new_folder_gets_the_template_and_the_key_folders(scratch, quiet):
    out, lines = quiet
    target = scratch / "Top-Quark"
    added = setup.setup(target, out=out)
    for name in ("heimdall.toml", "Makefile", ".gitignore", "README.md", "CLAUDE.md", ".vscode/settings.json"):
        assert name in added and (target / name).is_file()
    for folder in setup.FOLDERS:
        assert (target / folder).is_dir() and f"{folder}/" in added
    assert lines == [f"added {a}" for a in added] + ["recognised as Top-Quark (recorded): gjallarhorn Top-Quark goes here"]
    assert not (target / "configs" / "Starter").exists()            # no starter without --assignment
    marker = tomllib.loads((target / "heimdall.toml").read_text(encoding="utf-8"))
    assert marker["work"]["name"] == "Top-Quark" and marker["framework"]["expects"] == setup.revision()
    assert paths.is_work(target) and "{{" not in (target / "README.md").read_text(encoding="utf-8")


def test_an_assignment_gets_the_starter(scratch, quiet):
    target = scratch / "w"
    setup.setup(target, assignment="Jets", name="My study", out=quiet[0])
    toml = (target / "configs" / "Jets" / "jets.toml").read_text(encoding="utf-8")
    assert 'assignment = "Jets"' in toml and 'card   = "jets.cmnd"' in toml          # the v3 starter (doc:errand-file)
    assert (target / "configs" / "Jets" / "jets.cmnd").is_file() and (target / "modules" / "Jets").is_dir()
    assert paths.work_meta(target)["name"] == "My study"


def test_the_retired_commands_and_project_are_argparses_unknowns(scratch, capsys):
    """score, deck and setup's --project are no part of the parser: argparse refuses each, and nothing is made."""
    from core.cli import parse as cli_parse
    for argv in (["score"], ["deck"], ["setup", str(scratch / "w"), "--project", "p"]):
        with pytest.raises(SystemExit):
            cli_parse.parser().parse_args(argv)
        assert "retired" not in capsys.readouterr().err
    assert not (scratch / "w").exists()


@pytest.mark.skipif(not (apps() / "App_Pythia.exe").exists(), reason="heimdall utils build --framework")
def test_the_starter_passes_heimdall_check(scratch, quiet):
    target = scratch / "w"
    setup.setup(target, assignment="Starter", out=quiet[0])
    done = subprocess.run([str(HEIMDALL), "utils", "check", "Starter/starter"], cwd=target, capture_output=True, text=True,
                          env={**os.environ, "HEIMDALL_WORK": str(target)}, encoding="utf-8")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "ok    Starter/starter: 2 configuration(s), 3 point(s)" in done.stdout


def test_setup_never_overwrites_and_completes_a_work_dir(scratch, quiet):
    target = scratch / "w"
    setup.setup(target, out=quiet[0])
    (target / "README.md").write_text("mine\n", encoding="utf-8")
    shutil.rmtree(target / "datasets")
    added = setup.setup(target, out=quiet[0])
    assert added == ["datasets/"]                                     # what a fresh clone lacks
    assert (target / "README.md").read_text(encoding="utf-8") == "mine\n"


def test_a_folder_with_files_is_adopted_only_when_asked(scratch, quiet):
    out, lines = quiet
    target = scratch / "old"
    target.mkdir()
    (target / ".gitignore").write_text("build/\n", encoding="utf-8")
    with pytest.raises(HeimdallError, match="is not empty and not a work dir") as caught:
        setup.setup(target, out=out)
    assert "--adopt" in caught.value.hint
    setup.setup(target, adopt=True, out=out)
    ignore = (target / ".gitignore").read_text(encoding="utf-8")
    assert ignore.startswith("build/\n") and setup.BLOCK in ignore             # kept, and what it lacks added
    assert any(line.startswith("merged .gitignore: records/ .cache/ results/") for line in lines)


@pytest.mark.parametrize("assignment", ["", "a/b", "_parked", ".hidden"])
def test_an_assignment_must_be_a_folder_name(scratch, quiet, assignment):
    with pytest.raises(HeimdallError, match="is not an assignment name"):
        setup.setup(scratch / "w", assignment=assignment, out=quiet[0])


def test_a_file_is_not_a_work_dir(scratch, quiet):
    (scratch / "f").write_text("", encoding="utf-8")
    with pytest.raises(HeimdallError, match="is a file"):
        setup.setup(scratch / "f", out=quiet[0])


@pytest.mark.skipif(not shutil.which("git"), reason="git")
def test_git_commits_what_was_added_once(scratch, quiet, git_identity):
    target = scratch / "w"
    setup.setup(target, assignment="Starter", git=True, out=quiet[0])
    log = subprocess.run(["git", "log", "--format=%s"], cwd=target, capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    assert len(log) == 1 and log[0].startswith("heimdall utils setup: the work dir w (Heimdall ")
    tracked = subprocess.run(["git", "ls-files"], cwd=target, capture_output=True, text=True, encoding="utf-8").stdout.split()
    assert "heimdall.toml" in tracked and "configs/Starter/starter.toml" in tracked


# ── heimdall u-env where ───────────────────────────────────────────────────────────────────────────────────

def test_where_names_heimdall_and_the_work_dir(quiet):
    out, lines = quiet
    assert setup.where(out=out, err=lambda line: None) == 0
    assert lines[0].startswith(f"heimdall={REPO} ") and lines[1] == f"work={WORK}"



def test_where_in_an_image_names_its_revision_or_its_checkouts(monkeypatch, scratch, quiet):
    """An image's Heimdall has no git: its revision is the image's label, or the checkout's over it (round 48); never
    "(uncommitted changes)", which param's `where` said of both."""
    from core.tools import record
    out, lines = quiet
    copy = scratch / "opt-heimdall"
    copy.mkdir()
    monkeypatch.setattr(setup, "heimdall_root", lambda: copy)
    monkeypatch.setattr(record, "heimdall_root", lambda: copy)
    monkeypatch.setattr(record, "inside", lambda: {"path": "/i/lab.sif", "labels": {"heimdall.revision": "1a4ff54d8e4c"}})
    assert setup.where(out=out, err=lambda line: None) == 0
    assert lines[0] == f"heimdall={copy} 1a4ff54d8e4c (image /i/lab.sif)"
    monkeypatch.setenv("HEIMDALL_DEV", "/h/Heimdall")
    monkeypatch.setenv("HEIMDALL_DEV_REVISION", "86b39960000000+dirty")
    assert setup.where(out=out, err=lambda line: None) == 0
    assert [l for l in lines if l.startswith("heimdall=")][-1] == f"heimdall={copy} 86b399600000 (uncommitted changes) (the checkout /h/Heimdall over the image /i/lab.sif)"

def test_where_work_outside_a_work_dir_is_exit_2(monkeypatch, scratch, quiet):
    errors: list[str] = []
    monkeypatch.delenv("HEIMDALL_WORK")
    monkeypatch.chdir(scratch)
    paths.reset()
    try:
        assert setup.where("work", out=quiet[0], err=errors.append) == 2
    finally:
        paths.reset()
    assert errors == ["not inside a work dir (heimdall utils setup <dir> makes one)"]


def test_where_heimdall_is_one_line(quiet):
    out, lines = quiet
    assert setup.where("heimdall", out=out) == 0 and lines == [str(REPO)]


# ── [framework] expects ─────────────────────────────────────────────────────────────────────────

def expecting(folder: Path, revision: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "heimdall.toml").write_text(f'[work]\n[framework]\nexpects = "{revision}"\n', encoding="utf-8")
    return folder


def test_no_revision_is_no_warning(scratch):
    assert setup.expects_warning(expecting(scratch / "w", "")) == ""


@pytest.mark.skipif(not (REPO / ".git").exists(), reason="Heimdall is not a git checkout")
def test_a_revision_heimdall_contains_is_no_warning(scratch):
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, encoding="utf-8").stdout.strip()
    assert setup.expects_warning(expecting(scratch / "w", head)) == ""


@pytest.mark.skipif(not (REPO / ".git").exists(), reason="Heimdall is not a git checkout")
def test_a_revision_heimdall_lacks_is_warned_about(scratch):
    warning = setup.expects_warning(expecting(scratch / "w", "0123456789abcdef0123456789abcdef01234567"))
    assert warning.startswith("warning: w was made by Heimdall 0123456789ab, which ") and "git pull" in warning


def shell(script: str, *, machine: bool = True) -> subprocess.CompletedProcess:
    """A clean bash, as a user's: a scratch HOME, a plain PATH and the shadow Himinbjorg unless testing its absence."""
    env = {"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin", "HIMINBJORG": os.environ["HIMINBJORG"]}
    if not machine:
        env.pop("HIMINBJORG")
    return subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True, timeout=120, encoding="utf-8")


@NEEDS_ENV
def test_heimdall_refresh_reloads_the_shell_in_place():
    out = shell(f"""set -e
        source {REPO}/gjallarhorn.sh >/dev/null
        before=$_HEIMDALL_ADDED
        export PATH=/nowhere:$PATH                       # the user's own, not the environment's: kept
        heimdall refresh >/dev/null
        type -t heimdall
        echo "$HEIMDALL_ENV_LOADED"
        [ "$_HEIMDALL_ADDED" = "$before" ] && echo same-additions
        tr ':' '\\n' <<< "$PATH" | grep -c '^{REPO}/framework/bin$'
        tr ':' '\\n' <<< "$PATH" | grep -c '^/nowhere$'
        heimdall u-env where --heimdall""")
    assert out.returncode == 0, out.stderr
    assert out.stdout.split("\n")[:5] == ["function", str(Path(os.environ["HIMINBJORG"]) / "stack"), "same-additions", "1", "1"]
    assert str(REPO) in out.stdout.split("\n")[5]


@NEEDS_ENV
def test_a_job_scripts_own_options_are_no_title():
    """`source` without arguments hands on the script's: a Slurm job's are `--who f01`."""
    out = shell(f'set -- --who f01; source {REPO}/gjallarhorn.sh >/dev/null; echo "rc=$?"; pwd')
    assert (out.stdout.split(), out.stderr) == (["rc=0", os.getcwd()], "")


@pytest.mark.parametrize("verb", ["refresh", "quit", "cd"])
def test_the_shell_verbs_without_the_shell_function_say_to_source_setup(verb):
    out = shell(f"{HEIMDALL} {verb}")
    assert out.returncode == 2
    assert "gjallarhorn.sh's shell function" in out.stderr and f"source {REPO}/gjallarhorn.sh" in out.stderr


# ── the shell ──────────────────────────────────────────────



def a_machine(root: Path, machine_sh: str = "") -> Path:
    """A Himinbjorg of the test's: the real Python environment, linked (the conda base's folder);
    stack folders that are empty but there; an isolated toolkit's stack, kit, with the gjallarhorn.sh the build writes."""
    machine = Path(os.environ["HIMINBJORG"]).expanduser()
    for base in (root, root / "stacks" / "kit"):
        for sub in ("root/bin", "root/lib"):
            (base / "stack" / sub).mkdir(parents=True)
        (base / "base").symlink_to((machine / "base").resolve(), target_is_directory=True)
    (root / "stacks" / "kit" / "gjallarhorn.sh").write_text(
        f'export HIMINBJORG="{root}" HEIMDALL_STACK_REQUEST=kit\nsource "{REPO}/gjallarhorn.sh"\n', encoding="utf-8")
    if machine_sh:
        (root / "machine.sh").write_text(machine_sh, encoding="utf-8")
    return root


@pytest.mark.parametrize("other", ["dash", "zsh", "ksh"])
def test_a_shell_that_is_not_bash_is_turned_away_untouched(other):
    if not shutil.which(other):
        pytest.skip(f"no {other} here")
    out = subprocess.run([other, "-c", f". {REPO}/gjallarhorn.sh; echo rc=$?; env"], capture_output=True, text=True,
                         env={"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin"}, timeout=60, encoding="utf-8")
    assert out.stderr.count("\n") == 1 and "launch.sh" in out.stderr
    assert "rc=1" in out.stdout and not re.search(r"^(HEIMDALL|VIRTUAL_ENV|LD_LIBRARY_PATH)\w*=", out.stdout, re.M)
    assert re.search(r"^PATH=/usr/bin:/bin$", out.stdout, re.M)


@NEEDS_ENV
def test_heimdall_runs_without_the_environment_or_home():
    """bin/heimdall runs the base's Python by path: cron, scripts and Slurm need no `source gjallarhorn.sh`."""
    out = subprocess.run([str(HEIMDALL), "u-env", "where"], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"},
                         timeout=60, cwd="/", encoding="utf-8")
    assert out.returncode == 0, out.stderr
    assert out.stdout.startswith(f"heimdall={REPO}") and "\nmachine=" in out.stdout


@NEEDS_ENV
def test_an_old_rc_blocks_heimdall_machine_alone_is_refused_by_the_loader_and_the_command(scratch):
    """Design 30: a shell that sets only the old name is not loaded, and a command run with only it is refused: neither
    guesses a Himinbjorg."""
    root = a_machine(scratch / "machine")
    out = shell(f"""export HEIMDALL_MACHINE={root}
        source {REPO}/gjallarhorn.sh >/dev/null
        echo "loaded=${{HEIMDALL_ENV_LOADED-no}}" """, machine=False)
    assert "HEIMDALL_MACHINE is now HIMINBJORG" in out.stderr and "loaded=no" in out.stdout
    alone = subprocess.run([str(HEIMDALL), "u-env", "where"], capture_output=True, text=True, timeout=60, encoding="utf-8",
                           env={"PATH": "/usr/bin:/bin", "HOME": os.environ["HOME"], "HEIMDALL_MACHINE": str(root)})
    assert alone.returncode == 2 and "HEIMDALL_MACHINE is now HIMINBJORG" in alone.stderr


@NEEDS_ENV
def test_switching_to_an_isolated_stack_takes_the_other_out_and_refresh_keeps_it(scratch):
    root = a_machine(scratch / "machine")
    out = shell(f"""set -e
        export HIMINBJORG={root}
        source {REPO}/gjallarhorn.sh >/dev/null
        echo "$HEIMDALL_ENV_LOADED"
        source {root}/stacks/kit/gjallarhorn.sh >/dev/null       # no quit first
        echo "$HEIMDALL_STACK $HEIMDALL_ENV_LOADED"
        tr ':' '\n' <<< "$PATH" | grep -c '^{root}/stack/root/bin$' || true
        heimdall refresh >/dev/null
        echo "$HEIMDALL_STACK $HEIMDALL_INSTALL"
        tr ':' '\n' <<< "$PATH" | grep -c '^{root}/stacks/kit/stack/root/bin$'
        heimdall u-env where | tail -n 1""")
    assert out.returncode == 0, out.stderr
    assert out.stdout.split("\n")[:6] == [
        f"{root}/stack", f"kit {root}/stacks/kit/stack", "0", f"kit {root}/stacks/kit/stack", "1",
        f"machine={root} (stack: {root}/stacks/kit)"]


@NEEDS_ENV
def test_quit_undoes_machine_sh_and_refresh_never_piles_it_up(scratch):
    """The Mac's machine.sh (DYLD_LIBRARY_PATH, the GNU tools first), a scalar it changes, one it adds, one it
    unsets: after gjallarhorn and quit, the environment is as it was."""
    root = a_machine(scratch / "machine", "export DYLD_LIBRARY_PATH=$LD_LIBRARY_PATH\n"
                                           "PATH=/opt/gnubin:$PATH; export PATH\n"
                                           "export FOO=machine KEPT=changed\nunset GONE\n")
    # (PS1 is the venv's: its deactivate leaves "(HEIMDALL) " when the prompt was empty, as only a script's is)
    keep = "grep -v -e '^_=' -e '^HEIMDALL=' -e '^SHLVL=' -e '^PWD=' -e '^OLDPWD=' -e '^PS1=' | sort"
    out = shell(f"""set -e
        export HIMINBJORG={root} PATH=/opt/gnubin:/usr/bin:/bin KEPT=orig GONE=here
        before=$(env | {keep})
        source {REPO}/gjallarhorn.sh >/dev/null
        echo "$FOO $KEPT ${{GONE-gone}}"
        tr ':' '\n' <<< "$DYLD_LIBRARY_PATH" | grep -c '^{root}/stack/root/lib$'
        heimdall refresh >/dev/null
        heimdall refresh >/dev/null
        tr ':' '\n' <<< "$PATH" | grep -c '^/opt/gnubin$'
        heimdall quit
        after=$(env | {keep})
        [ "$before" = "$after" ] && echo as-before || diff <(echo "$before") <(echo "$after")""")
    assert out.returncode == 0, out.stderr
    assert out.stdout.split("\n")[:4] == ["machine changed gone", "1", "2", "as-before"], out.stdout


def a_base_machine(root: Path) -> Path:
    """A Himinbjorg on a conda base, for the test: the real environment's Python dressed as the base's prefix
    (bin/python and lib/ linked), an activate.d script as a compiler's, and the
    activate.sh the build writes (recipes/engine/build_stack.py)."""
    from core.primitives import plugins
    bs = plugins.load(REPO / "recipes" / "engine" / "build_stack.py", "build_stack")
    env = root / "base" / ".pixi" / "envs" / "default"
    (env / "bin").mkdir(parents=True)
    venv = Path(os.environ["HEIMDALL_VENV"])                # the real base's env
    (env / "bin" / "python").symlink_to(venv / "bin" / "python")
    (env / "lib").symlink_to(venv / "lib", target_is_directory=True)
    (env / "etc" / "conda" / "activate.d").mkdir(parents=True)
    (env / "etc" / "conda" / "activate.d" / "activate-gxx.sh").write_text(
        "export CXX=x86_64-conda-linux-gnu-c++ CXXFLAGS='-march=nocona' CMAKE_ARGS=-DX=1\n", encoding="utf-8")
    (root / "base" / "activate.sh").write_text(bs.activate_text({"base": str(env), "base_dir": str(root / "base")}),
                                               encoding="utf-8")
    for sub in ("root/bin", "root/lib"):
        (root / "stack" / sub).mkdir(parents=True)
    return root


@NEEDS_ENV
def test_a_conda_base_is_loaded_kept_off_ld_library_path_and_quit_takes_it_out(scratch):
    """doc:base: gjallarhorn.sh sources base/activate.sh (the compilers, not their flags), the base is
    the Python environment, its lib/ never joins LD_LIBRARY_PATH, and quit leaves the shell as it was."""
    root = a_base_machine(scratch / "machine")
    env = root / "base" / ".pixi" / "envs" / "default"
    keep = "grep -v -e '^_=' -e '^HEIMDALL=' -e '^SHLVL=' -e '^PWD=' -e '^OLDPWD=' -e '^PS1=' | sort"
    out = shell(f"""set -e
        export HIMINBJORG={root} CXXFLAGS=-O1
        before=$(env | {keep})
        source {REPO}/gjallarhorn.sh >/dev/null
        echo "$HEIMDALL_BASE|$HEIMDALL_VENV|$CONDA_PREFIX|$CXX|${{CXXFLAGS-unset}}|$CMAKE_ARGS"
        tr ':' '\n' <<< "$PATH" | grep -c '^{env}/bin$'
        tr ':' '\n' <<< "${{LD_LIBRARY_PATH-}}" | grep -c '^{env}' || true
        tr ':' '\n' <<< "$LD_LIBRARY_PATH" | grep -c '^{root}/stack/root/lib$'
        heimdall refresh >/dev/null
        tr ':' '\n' <<< "$PATH" | grep -c '^{env}/bin$'
        heimdall quit
        after=$(env | {keep})
        [ "$before" = "$after" ] && echo as-before || diff <(echo "$before") <(echo "$after")""")
    assert out.returncode == 0, out.stderr
    assert out.stdout.split("\n")[:6] == [f"{env}|{env}|{env}|x86_64-conda-linux-gnu-c++|unset|-DX=1",
                                           "1", "0", "1", "1", "as-before"], out.stdout


def test_heimdall_cd_goes_to_an_assignment_folder_of_the_work_dir():
    out = shell(f"""set -e
        source {REPO}/gjallarhorn.sh >/dev/null
        export HEIMDALL_WORK={WORK}
        heimdall cd Demo
        pwd
        heimdall cd Demo modules >/dev/null 2>&1 || echo no-modules""")
    assert out.returncode == 0, out.stderr
    assert out.stdout.split("\n")[0] == str(WORK / "configs" / "Demo")


def test_heimdall_runs_on_the_base_s_python_by_path(scratch):
    """Without $PY3 and without the environment loaded (cron, Slurm): the base's Python; none there, or one without
    Heimdall's packages (a base made before them), is said with the command that makes it."""
    def help_on(machine, **more):
        kept = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME")}
        return subprocess.run([str(HEIMDALL), "help"], capture_output=True, text=True, encoding="utf-8",
                              env={**kept, "HIMINBJORG": str(machine), **more}, timeout=60)
    found = help_on(Path(os.environ["HIMINBJORG"]).expanduser())
    assert found.returncode == 0 and found.stdout.startswith("usage: heimdall"), found.stderr
    none = help_on(scratch / "missing-machine")
    assert none.returncode == 2 and "build_stack.py --base" in none.stderr, none.stderr
    bare = scratch / "bare-python"
    bare.write_text(f'#!/bin/sh\nexec "{sys.executable}" -S "$@"\n', encoding="utf-8")       # -S: no site-packages
    bare.chmod(0o755)
    old = help_on(scratch, PY3=str(bare))
    assert old.returncode == 2 and "build_stack.py --base" in old.stderr and "Traceback" not in old.stderr, old.stderr
