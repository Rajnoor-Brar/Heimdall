"""install.sh (round 58 P5.1; recipes/bootstrap.sh's before it): a Python found that runs recipes/engine/install.py, here or
as a Slurm job.

Each test runs the script by dash, a POSIX sh, with a PATH of its own: stub Pythons (each says its version and
whether tomli imports, and prints what it was asked to run) beside the few programs the script uses, and no real
Python, so the search sees only the stubs."""

from __future__ import annotations

import hashlib
import io
import os
import re
import shutil
import subprocess
import tarfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "install.sh"
TOOLS = ("sed", "head", "cut", "cat", "dirname", "mkdir", "mv", "rm", "chmod", "tar", "gzip", "uname", "date",
         "sha256sum", "curl", "printf")


def stub_python(version: str, tomli: bool = False) -> str:
    """A Python that answers the script's three questions as `version` would, and prints what it runs."""
    major, minor = (int(n) for n in version.split(".")[:2])
    ok39 = 0 if (major, minor) >= (3, 9) else 1
    ok_toml = 0 if (major, minor) >= (3, 11) or tomli else 1
    return f"""#!/bin/sh
if [ "$1" = -c ]; then
    case "$2" in
        *print*) echo {version}; exit 0 ;;
        *'(3, 9)'*) exit {ok39} ;;
        *tomli*) exit {ok_toml} ;;
    esac
fi
echo "RAN $0 $*"
"""


class Site:
    """A PATH of the script's programs and the stubs given; Himinbjorg in the test's scratch."""

    def __init__(self, root: Path):
        self.root, self.bin, self.tools = root, root / "bin", root / "tools"
        self.machine = root / "Himinbjorg"
        self.bin.mkdir()
        self.tools.mkdir()
        for name in TOOLS:
            if found := shutil.which(name):
                (self.tools / name).symlink_to(found)
        self.env = {"PATH": f"{self.bin}{os.pathsep}{self.tools}", "HOME": str(root), "HIMINBJORG": str(self.machine)}

    def put(self, name: str, text: str, where: Path | None = None) -> Path:
        path = (where or self.bin) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        path.chmod(0o755)
        return path

    def run(self, *args: str, script: Path = SCRIPT, **env) -> subprocess.CompletedProcess:
        return subprocess.run(["/usr/bin/dash", str(script), *args], cwd=self.root, env={**self.env, **env},
                              capture_output=True, text=True, encoding="utf-8", timeout=60)


@pytest.fixture
def site(scratch):
    return Site(scratch)


# ── finding a Python ────────────────────────────────────────────────────────────────────────────

def test_finding_the_first_python_of_39_or_more(site):
    site.put("python3", stub_python("3.6.8"))
    site.put("python3.10", stub_python("3.10.4"))
    good = site.put("python3.11", stub_python("3.11.9"))
    done = site.run("--", "--dry-run")
    assert done.returncode == 0, done.stderr
    assert f"using {good}: python3.11 on PATH (3.11.9)" in done.stderr
    assert done.stdout.strip() == f"RAN {good} recipes/engine/install.py --dry-run"


def test_finding_passes_over_a_310_without_tomli_and_says_why(site):
    site.put("python3", stub_python("3.6.8"))
    site.put("python3.10", stub_python("3.10.4"))
    done = site.run("--", "--dry-run", HEIMDALL_BOOTSTRAP_PIXI_URL="file:///nowhere")
    assert "python3.10: 3.10.4, below 3.11 and no tomli" in done.stderr
    assert "python3: 3.6.8, below 3.9" in done.stderr
    with_tomli = site.put("python3.10", stub_python("3.10.4", tomli=True))
    done = site.run("--", "--dry-run")
    assert done.returncode == 0 and f"using {with_tomli}: python3.10 on PATH (3.10.4)" in done.stderr


def test_finding_heimdall_python_first(site):
    site.put("python3.12", stub_python("3.12.1"))
    mine = site.put("mine", stub_python("3.13.0"), where=site.root / "elsewhere")
    done = site.run(HEIMDALL_PYTHON=str(mine))
    assert done.returncode == 0 and f"using {mine}: $HEIMDALL_PYTHON (3.13.0)" in done.stderr, done.stderr


def test_finding_by_a_module(site):
    site.put("python3", stub_python("3.6.8"))
    loaded = site.put("python3.11", stub_python("3.11.2"), where=site.root / "module-bin")
    site.put("sh", f'module() {{ [ "$1" = load ] && [ "$2" = python/3.11 ] || return 1; '
                   f'PATH="{loaded.parent}:$PATH"; export PATH; }}\n', where=site.root / "modules" / "init")
    done = site.run("--module", "nothing/1", "--module", "python/3.11", "--", "--list",
                    MODULESHOME=str(site.root / "modules"))
    assert done.returncode == 0, done.stderr
    assert "module load nothing/1: failed" in done.stderr
    assert f"using {loaded}: python3.11 on PATH after module load python/3.11 (3.11.2)" in done.stderr
    assert done.stdout.strip() == f"RAN {loaded} recipes/engine/install.py --list"


# ── pixi's Python ───────────────────────────────────────────────────────────────────────────────

def pixi_archive(path: Path, python: Path) -> str:
    """A pixi release's archive whose `pixi exec --spec python=3.12 -- python ARGS` runs `python` with ARGS."""
    text = f'#!/bin/sh\n[ "$1 $2 $3 $4 $5" = "exec --spec python=3.12 -- python" ] || exit 9\nshift 5\nexec {python} "$@"\n'
    with tarfile.open(path, "w:gz") as tar:
        info = tarfile.TarInfo("pixi")
        info.size, info.mode = len(text), 0o755
        tar.addfile(info, io.BytesIO(text.encode()))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def a_repo(site, sha: str, url: str) -> Path:
    """A copy of the files the script reads, its [pixi] pin this archive's: the script finds its repo by its place."""
    recipes = site.root / "repo" / "recipes"
    (recipes / "config").mkdir(parents=True)
    (recipes / "engine").mkdir()
    shutil.copy(SCRIPT, recipes.parent / "install.sh")
    target = {("Linux", "x86_64"): "x86_64-unknown-linux-musl", ("Linux", "aarch64"): "aarch64-unknown-linux-musl"}[
        (os.uname().sysname, os.uname().machine)]
    (recipes / "config" / "base.toml").write_text(f'[pixi]\nrelease = "0.85.0"\nurl     = "{url}"\n\n[pixi.sha256]\n'
                                       f'{target} = "{sha}"\n', encoding="utf-8")
    shutil.copy(REPO / "recipes" / "engine" / "build_stack.py", recipes / "engine" / "build_stack.py")   # its PIXI_TARGETS
    return recipes.parent / "install.sh"


def test_finding_none_fetches_a_throwaway_pixi_into_dot_pixi_and_takes_its_python(site):
    site.put("python3", stub_python("3.6.8"))
    python = site.put("py312", stub_python("3.12.7"), where=site.root / "conda")
    sha = pixi_archive(site.root / "pixi.tar.gz", python)
    script = a_repo(site, sha, f"file://{site.root}/pixi.tar.gz")
    done = site.run("--", "--dry-run", script=script)
    assert done.returncode == 0, done.stderr
    home = site.root / ".pixi"                                  # the fixture's HOME
    wrapper = home / "bin" / "heimdall-python"
    assert f"using {wrapper}: pixi 0.85.0's Python 3.12, a throwaway in {home} (3.12.7)" in done.stderr
    assert done.stdout.strip() == f"RAN {python} recipes/engine/install.py --dry-run"
    assert (home / ".heimdall-bootstrap").is_file() and (home / "bin" / ".release").read_text(encoding="utf-8") == "0.85.0\n"
    archive = next((home / "downloads").glob("pixi-0.85.0-*.tar.gz"))
    text = wrapper.read_text(encoding="utf-8")
    assert f"PIXI_HOME='{home}'" in text and f"PIXI_CACHE_DIR='{home}/cache'" in text
    assert f"HEIMDALL_BOOTSTRAP_PIXI='{home}' HEIMDALL_BOOTSTRAP_ARCHIVE='{archive}'" in text
    assert not (site.machine / "forge").exists()                # Himinbjorg's is the build's to set up
    (site.root / "pixi.tar.gz").unlink()                       # a second time: pixi is there, nothing fetched
    assert site.run("--", "--dry-run", script=script).returncode == 0


def test_finding_takes_himinbjorgs_own_pixi_when_a_build_set_it_up(site):
    site.put("python3", stub_python("3.6.8"))
    python = site.put("py312", stub_python("3.12.7"), where=site.root / "conda")
    pixi_archive(site.root / "pixi.tar.gz", python)
    script = a_repo(site, "0" * 64, "file:///nowhere")         # nothing may be fetched
    own = site.machine / "forge" / "pixi" / "bin"
    own.mkdir(parents=True)
    with tarfile.open(site.root / "pixi.tar.gz") as tar:
        (own / "pixi").write_bytes(tar.extractfile("pixi").read())
    (own / "pixi").chmod(0o755)
    (own / ".release").write_text("0.85.0\n", encoding="utf-8")
    done = site.run("--", "--dry-run", script=script)
    assert done.returncode == 0, done.stderr
    assert f"using {own / 'bootstrap-python'}: pixi 0.85.0's Python 3.12, in {site.machine} (3.12.7)" in done.stderr
    assert f"PIXI_HOME='{site.machine}/forge/pixi'" in (own / "bootstrap-python").read_text(encoding="utf-8")
    assert not (site.root / ".pixi").exists()


def test_finding_uses_someones_own_dot_pixi_and_adds_only_its_wrapper(site):
    site.put("python3", stub_python("3.6.8"))
    python = site.put("py312", stub_python("3.12.7"), where=site.root / "conda")
    pixi_archive(site.root / "pixi.tar.gz", python)
    script = a_repo(site, "0" * 64, "file:///nowhere")
    home = site.root / ".pixi"
    (home / "bin").mkdir(parents=True)
    with tarfile.open(site.root / "pixi.tar.gz") as tar:
        (home / "bin" / "pixi").write_bytes(tar.extractfile("pixi").read())
    (home / "bin" / "pixi").chmod(0o755)
    done = site.run("--", "--dry-run", script=script)
    assert done.returncode == 0, done.stderr
    assert f"{home}'s own pixi's Python 3.12" in done.stderr
    text = (home / "bin" / "heimdall-python").read_text(encoding="utf-8")
    assert "PIXI_HOME" not in text and f"HEIMDALL_BOOTSTRAP_PIXI='{home}'" in text and "ARCHIVE" not in text
    assert sorted(p.name for p in home.rglob("*")) == ["bin", "heimdall-python", "pixi"]


def test_finding_refuses_a_pixi_of_the_wrong_sha256(site):
    site.put("python3", stub_python("3.6.8"))
    pixi_archive(site.root / "pixi.tar.gz", site.root / "nothing")
    done = site.run("--", "--dry-run", HEIMDALL_BOOTSTRAP_PIXI_URL=f"file://{site.root}/pixi.tar.gz")  # the real pin
    assert done.returncode == 2 and "not recipes/config/base.toml's" in done.stderr, done.stderr
    assert not list((site.root / ".pixi" / "downloads").glob("pixi-*"))
    assert not (site.root / ".pixi" / "bin" / "pixi").exists()


# ── the build, here or in a job ─────────────────────────────────────────────────────────────────

def test_the_build_line_passes_its_arguments_as_given(site):
    good = site.put("python3", stub_python("3.12.0"))
    done = site.run("packages=core", "cores=4")
    assert done.stdout.strip() == f"RAN {good} recipes/engine/install.py packages=core cores=4", done.stderr


def test_slurm_writes_the_job_and_submits_it(site):
    good = site.put("python3", stub_python("3.12.0"))
    site.put("sbatch", f'#!/bin/sh\necho "$@" > {site.root}/sbatch.args\necho "4242;cluster"\n')
    saved = site.machine / "machine.toml"
    saved.parent.mkdir()
    saved.write_text("[install]\ntoolkit = \"primary\"\n", encoding="utf-8")
    done = site.run("--slurm", "--partition", "day", "--time", "23:00:00", "--account", "gen",
                    "--sbatch", "--exclude=n76 --qos=low", "--", "packages=it's")
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "4242" and f"its log: {site.machine}/forge/logs/install-4242.log" in done.stderr
    [job] = (site.machine / "forge").glob("install-*.sbatch")
    assert (site.root / "sbatch.args").read_text(encoding="utf-8").split() == ["--parsable", "--exclude=n76",
                                                                              "--qos=low", str(job)]
    text = job.read_text(encoding="utf-8")
    for line in ("#SBATCH --cpus-per-task=8", "#SBATCH --time=23:00:00", "#SBATCH --partition=day",
                 "#SBATCH --account=gen", f"#SBATCH --output={site.machine}/forge/logs/install-%j.log",
                 f"export HIMINBJORG='{site.machine}' HEIMDALL_INSTALL_SH=1", f"cd '{REPO}'",
                 f"exec '{good}' recipes/engine/install.py --yes '--answers' '{saved}' 'packages=it'\\''s'"):
        assert line in text.splitlines(), line
    assert "--mem" not in text and "module" not in text
    quoted = subprocess.run(["/usr/bin/dash", "-c", text.splitlines()[-1].replace("exec ", "printf '%s\\n' ", 1)],
                            capture_output=True, text=True)
    assert quoted.stdout.splitlines()[-1] == "packages=it's"     # the quoting survives a shell


def test_slurm_loads_the_module_the_python_came_with(site):
    loaded = site.put("python3.11", stub_python("3.11.2"), where=site.root / "module-bin")
    site.put("sh", f'module() {{ PATH="{loaded.parent}:$PATH"; export PATH; }}\n', where=site.root / "modules" / "init")
    site.put("sbatch", "#!/bin/sh\necho 7\n")
    done = site.run("--module", "python/3.11", "--slurm", "--time", "1:00:00", "--cpus", "4", "--answers", "mine.toml",
                    MODULESHOME=str(site.root / "modules"))
    assert done.returncode == 0, done.stderr
    [job] = (site.machine / "forge").glob("install-*.sbatch")
    text = job.read_text(encoding="utf-8")
    assert "module load 'python/3.11'" in text and "#SBATCH --cpus-per-task=4" in text and "--partition" not in text


@pytest.mark.parametrize("args, said", [(["--slurm"], "--slurm needs --time"), (["--time", "1:00"], "go with --slurm"),
                                        (["--sbatch", "--exclude=n1"], "go with --slurm"),
                                        (["--cpus", "many"], "--cpus takes a count")])
def test_slurm_options_are_checked(site, args, said):
    site.put("python3", stub_python("3.12.0"))
    done = site.run(*args)
    assert done.returncode == 2 and said in done.stderr, done.stderr


def test_slurm_without_saved_answers_says_to_answer_first(site):
    site.put("python3", stub_python("3.12.0"))
    site.put("sbatch", "#!/bin/sh\necho 7\n")
    done = site.run("--slurm", "--time", "1:00:00")
    assert done.returncode == 2 and "answer the questions first (./install.sh, then s)" in done.stderr, done.stderr
    assert not (site.machine / "forge").exists() or not list((site.machine / "forge").glob("install-*.sbatch"))


def test_the_installer_tells_the_engine_it_came_through_it(site):
    site.put("python3", '#!/bin/sh\n[ "$1" = -c ] && { case "$2" in *print*) echo 3.12.0 ;; esac; exit 0; }\n'
                        'echo "RAN HEIMDALL_INSTALL_SH=$HEIMDALL_INSTALL_SH"\n')
    done = site.run("--yes")
    assert done.stdout.strip() == "RAN HEIMDALL_INSTALL_SH=1", done.stderr


# ── recipes/engine/install.py: the questions, the summary, the answers saved (P5.2, P5.3) ──────────────

from core.primitives import plugins  # noqa: E402


@pytest.fixture(scope="module")
def install():
    return plugins.load(REPO / "recipes" / "engine" / "install.py", "install")


class Script:
    """The answers a person would type, in order; each prompt kept. Running out is a test's mistake."""

    def __init__(self, *answers: str):
        self.answers, self.prompts = list(answers), []

    def __call__(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if not self.answers:
            raise AssertionError(f"asked more than the script says: {prompt}")
        return self.answers.pop(0)


def test_a_first_install_asks_where_what_and_how_then_saves_and_runs_the_dry_run(install, scratch, capsys, monkeypatch):
    ran, real = [], install.releases_of
    monkeypatch.setattr(install, "releases_of", lambda name, packages: [        # a release no build has proven, said
        (release, "new" if (name, release) == ("rivet", "4.1.4") else status) for release, status in real(name, packages)])
    script = Script("", str(scratch / "Himinbjorg"),                # native; a path ending Himinbjorg: its parent
                    "", "t", "rivt", "rivet", "n", "root=6.42", "rivet=4.1.4", "4", "2", "OFF", "d")
    assert install.main([f"machine={scratch / 'old' / 'Himinbjorg'}"], ask=script, run=ran.append) == 0
    out = capsys.readouterr().out
    machine = scratch / "Himinbjorg"
    assert f"that is Himinbjorg itself: put in {scratch}" in out and "no recipe 'rivt'; did you mean rivet" in out
    assert "root is not in this run" in out and "rivet 4.1.4 is new" in out
    assert "needed by those, added:" in out and "what will happen" in out and "(needed)" in out
    [words] = ran
    assert words[0] == f"machine={machine}" and "packages=rivet" in words and words[-1] == "--dry-run"
    assert {"cores=4", "root_cores=2", "graphics=OFF", "rivet.release=4.1.4"} <= set(words)
    data = install.bs.read(machine / "machine.toml")
    assert data["install"] == {"toolkit": "", "tools": ["rivet"], "from": "source"}
    assert data["settings"]["cores"] == 4 and data["settings"]["graphics"] == "OFF"
    assert data["packages"]["rivet"]["release"] == "4.1.4"
    assert (machine / "machine.toml").read_text(encoding="utf-8").startswith("# machine.toml")   # the template's


def test_a_release_is_picked_by_prefix_and_an_unlisted_one_names_the_nearest(install, scratch, capsys):
    ran = []
    script = Script("n", str(scratch), "", "t", "root", "n", "root=6.99", "root=6.42", "0", "0", "ON", "s")
    install.main([f"machine={scratch / 'Himinbjorg'}"], ask=script, run=ran.append)
    out = capsys.readouterr().out
    assert "root 6.99 is not a listed release (listed: 6.40.04, 6.42.00, 6.42.02); the nearest is 6.42.02" in out
    assert "the newest listed release it matches, 6.42.02" in out and "root 6.42.02 is new" in out
    assert not ran                                                   # s: saved only
    data = install.bs.read(scratch / "Himinbjorg" / "machine.toml")
    assert data["packages"]["root"]["release"] == "6.42.02"


def test_a_rerun_asks_nothing_and_yes_builds(install, scratch, capsys):
    machine = scratch / "Himinbjorg"
    machine.mkdir()
    (machine / "machine.toml").write_text('# mine\n[install]\ntoolkit = ""\ntools = ["fastjet"]\nfrom = "source"\n'
                                          '\n[settings]\ncores = 3   # kept\n', encoding="utf-8")
    ran = []
    assert install.main([f"machine={machine}", "--yes", "fjcontrib.release=1.104"], ask=Script(), run=ran.append) == 0
    out = capsys.readouterr().out
    assert "saved answers" in out and "nothing asked" in out
    [words] = ran
    assert "packages=fastjet" in words and "cores=3" in words and words[-1] == "fjcontrib.release=1.104"
    assert "--dry-run" not in words
    text = (machine / "machine.toml").read_text(encoding="utf-8")
    assert text.startswith("# mine") and "cores = 3   # kept" in text


def test_with_no_terminal_only_yes_runs(install, scratch, capsys, monkeypatch):
    monkeypatch.setattr(install.sys.stdin, "isatty", lambda: False)
    assert install.main([f"machine={scratch / 'Himinbjorg'}"]) == 2
    assert "no terminal to ask on: --yes builds with the saved answers" in capsys.readouterr().err
    assert install.main([f"machine={scratch / 'Himinbjorg'}", "--yes"]) == 2
    assert "has no [install]: answer the questions first" in capsys.readouterr().err
    assert not (scratch / "Himinbjorg").exists()


def test_a_missing_parent_is_asked_again_and_quit_writes_nothing(install, scratch, capsys):
    script = Script("x", "", str(scratch / "nowhere"), str(scratch), "", "a", "@standrd", "standard", "n", "", "0", "0", "ON", "q")
    install.main([f"machine={scratch / 'Himinbjorg'}"], ask=script, run=lambda words: None)
    out = capsys.readouterr().out
    assert "n, i or f" in out and f"{scratch / 'nowhere'}: no such folder" in out and "no toolkit 'standrd'; did you mean @standard?" in out
    assert "nothing written" in out and not (scratch / "Himinbjorg" / "machine.toml").exists()


def test_a_scripted_call_asks_nothing_and_keeps_the_answers(install, scratch, capsys, monkeypatch):
    """heimdall stack build packages=… and the Slurm build job: --yes with the line's set, no saved answers
    needed, none written; --dry-run alone on the saved answers writes nothing either."""
    monkeypatch.setattr(install.sys.stdin, "isatty", lambda: False)
    machine = scratch / "Himinbjorg"
    ran = []
    assert install.main([f"machine={machine}", "--yes", "packages=@standard fastjet", "--resume"], run=ran.append) == 0
    out = capsys.readouterr().out
    [words] = ran
    assert "packages=@standard fastjet" in words and "--resume" in words and "--dry-run" not in words
    assert "set  @standard + fastjet" in out and not (machine / "machine.toml").exists()
    machine.mkdir()
    (machine / "machine.toml").write_text('[install]\ntoolkit = ""\ntools = ["hepmc3"]\nfrom = "source"\n', encoding="utf-8")
    before = (machine / "machine.toml").read_text(encoding="utf-8")
    assert install.main([f"machine={machine}", "--dry-run"], run=ran.append) == 0
    assert ran[-1][-1] == "--dry-run" and "packages=hepmc3" in ran[-1]
    assert (machine / "machine.toml").read_text(encoding="utf-8") == before


# ── the modes: native, an image built, an image taken (P5b) ────────────────────────────────────

#: A fake Apptainer: each call into calls.txt. `build` keeps the definition and answers it was given, fails the
#: --fakeroot probe when FAKE_FAKEROOT=no, prints the stack's progress lines and writes the image; `inspect --labels`
#: says FAKE_ARCH (else this machine's); `run <sif> --install-shim DIR` writes the shim's line naming the image.
RUNTIME = r'''#!/bin/bash
here=$(dirname "$0")
printf "%s\n" "$*" >> "$here/calls.txt"
case $1 in
    build) n=$#; target=${@:$((n-1)):1}
           if [ "${target##*/}" = probe.sif ]; then
               [ "${FAKE_FAKEROOT:-ok}" = ok ] || { echo "FATAL: no mapping entry in /etc/subuid" >&2; exit 1; }
               exit 0
           fi
           cp "${@: -1}" "$here/seen.def"; cp "$(dirname "${@: -1}")/answers.toml" "$here/seen.toml"
           echo "==> [1/1] hepmc3 3.3.1"; echo "compiling"; echo "  ✓ hepmc3"; echo sif > "$target" ;;
    inspect) echo "heimdall.arch: ${FAKE_ARCH:-$(uname -m)}"; echo "heimdall.revision: abc"
             echo "heimdall.packages: hepmc3"; echo "heimdall.built: 2026-12-13" ;;
    run) mkdir -p "$4"; echo "sif=\${HEIMDALL_IMAGE:-$(readlink -f "$2")}" > "$4/heimdall" ;;
esac
'''


@pytest.fixture
def runtime(install, scratch, monkeypatch):
    bin_ = scratch / "runtime"
    bin_.mkdir()
    (bin_ / "apptainer").write_text(RUNTIME, encoding="utf-8")
    (bin_ / "apptainer").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setattr(install.images, "dirty", lambda repo=None: False)
    monkeypatch.setattr(install.images, "FREE_GB", 0)
    monkeypatch.setattr(install.sys.stdin, "isatty", lambda: False)
    return bin_


def calls(runtime: Path) -> list[str]:
    file = runtime / "calls.txt"
    return file.read_text(encoding="utf-8").splitlines() if file.is_file() else []


def a_throwaway(scratch: Path, marked: bool = True) -> tuple[Path, Path, dict]:
    """~/.pixi as install.sh leaves it: an archive (pixi printing its words), the mark when install.sh made it."""
    home = scratch / "home" / ".pixi"
    (home / "downloads").mkdir(parents=True)
    target = {("Linux", "x86_64"): "x86_64-unknown-linux-musl", ("Linux", "aarch64"): "aarch64-unknown-linux-musl"}[
        (os.uname().sysname, os.uname().machine)]
    archive = home / "downloads" / f"pixi-0.85.0-{target}.tar.gz"
    sha = pixi_archive(archive, Path("/bin/echo"))
    if marked:
        (home / ".heimdall-bootstrap").touch()
    (home / "bin").mkdir()
    (home / "bin" / "heimdall-python").touch()
    return home, archive, {"release": "0.85.0", "sha256": {target: sha}}


def test_the_build_sets_the_throwaway_pixi_up_in_himinbjorg_and_removes_it(install, scratch, monkeypatch, capsys):
    home, archive, pin = a_throwaway(scratch)
    monkeypatch.setenv("HEIMDALL_BOOTSTRAP_PIXI", str(home))
    monkeypatch.setenv("HEIMDALL_BOOTSTRAP_ARCHIVE", str(archive))
    machine = scratch / "chosen" / "Himinbjorg"
    held = archive.read_bytes()
    python = install.settle([f"machine={machine}"], pin)
    own = machine / "forge" / "pixi" / "bin"
    assert python == str(own / "bootstrap-python")
    assert (machine / "forge" / "downloads" / archive.name).read_bytes() == held     # the engine fetches nothing
    assert (own / "pixi").stat().st_mode & 0o111 and (own / ".release").read_text(encoding="utf-8") == "0.85.0\n"
    text = (own / "bootstrap-python").read_text(encoding="utf-8")
    assert f"PIXI_HOME='{machine}/forge/pixi'" in text and f"PIXI_CACHE_DIR='{machine}/forge/downloads/conda'" in text
    assert not home.exists()
    assert "the throwaway, removed" in capsys.readouterr().out


def test_settling_leaves_someones_own_pixi_but_its_wrapper_and_a_wrong_archive_alone(install, scratch, monkeypatch):
    home, archive, pin = a_throwaway(scratch, marked=False)
    monkeypatch.setenv("HEIMDALL_BOOTSTRAP_PIXI", str(home))
    monkeypatch.setenv("HEIMDALL_BOOTSTRAP_ARCHIVE", str(archive))
    machine = scratch / "chosen" / "Himinbjorg"
    wrong = {**pin, "sha256": {k: "0" * 64 for k in pin["sha256"]}}
    assert install.settle([f"machine={machine}"], wrong) == install.sys.executable   # the engine fetches it
    assert not (machine / "forge").exists() and (home / "bin" / "heimdall-python").exists()
    assert install.settle([f"machine={machine}"], pin).endswith("bootstrap-python")
    assert home.is_dir() and archive.is_file() and not (home / "bin" / "heimdall-python").exists()
    monkeypatch.delenv("HEIMDALL_BOOTSTRAP_PIXI")
    assert install.settle([f"machine={machine}"], pin) == install.sys.executable       # no throwaway: as it runs


def test_mode_is_asked_first_and_an_image_is_refused_on_a_mac(install, scratch, capsys, monkeypatch):
    options = install.bs.options

    def on_a_mac(argv):
        found = options(argv)
        found[1]["_host"]["os"] = "mac"
        return found
    monkeypatch.setattr(install.bs, "options", on_a_mac)
    script = Script("i", "f", "n", str(scratch), "", "t", "hepmc3", "n", "0", "0", "ON", "q")
    assert install.main([f"machine={scratch / 'Himinbjorg'}"], ask=script, run=lambda words: None) == 0
    out = capsys.readouterr().out
    assert out.count("an image runs on Linux of its own architecture; on a Mac, native") == 3   # the note, i, f
    assert script.prompts[0].startswith("  n, i or f") and "nothing written" in out
    assert install.main([f"machine={scratch / 'Himinbjorg'}", "--mode", "image", "--yes", "packages=hepmc3"]) == 2
    assert "on a Mac, native" in capsys.readouterr().err
    assert install.main([f"machine={scratch / 'Himinbjorg'}", "--mode", "imaeg"]) == 2


def test_an_image_dry_run_prints_its_definition_and_command_and_makes_nothing(install, runtime, scratch, capsys):
    out_dir = scratch / "out"
    assert install.main([f"machine={scratch / 'Himinbjorg'}", "--mode", "image", "--yes", "--dry-run",
                         "packages=hepmc3", "--to", str(out_dir), "--name", "mine"]) == 0
    out = capsys.readouterr().out
    assert f"an image  {out_dir / 'mine.sif'}" in out
    assert "install.py --answers /opt/answers.toml --yes machine=/opt/himinbjorg" in out
    assert re.search(r"heimdall\.answers [0-9a-f]{12}\n", out) and "heimdall.packages hepmc3" in out
    assert f"build --fakeroot {out_dir / 'mine.sif'}" in out and "nothing built" in out
    assert not out_dir.exists() and not (scratch / "Himinbjorg").exists() and not calls(runtime)


def test_an_image_preflight_names_what_to_do_and_builds_nothing(install, runtime, scratch, capsys, monkeypatch):
    monkeypatch.setenv("FAKE_FAKEROOT", "no")
    monkeypatch.setattr(install.images, "dirty", lambda repo=None: True)
    assert install.main([f"machine={scratch / 'Himinbjorg'}", "--mode", "image", "--yes", "packages=hepmc3",
                         "--to", str(scratch / "out")]) == 2
    out = capsys.readouterr().out
    assert "build --fakeroot is refused here (FATAL: no mapping entry in /etc/subuid)" in out
    assert "/etc/subuid and /etc/subgid" in out and "uncommitted changes" in out and "--dirty" in out
    assert "installing natively here needs none of these" in out
    assert [c.split()[-2].rsplit("/", 1)[1] for c in calls(runtime)] == ["probe.sif"]


def test_an_image_is_built_from_the_answers_and_used_here(install, runtime, scratch, capsys):
    machine, shims = scratch / "Himinbjorg", scratch / "shims"
    assert install.main([f"machine={machine}", "--mode", "image", "--yes", "packages=hepmc3", "--use-here",
                         "--shim", str(shims), "cores=3"]) == 0
    out, err = capsys.readouterr()
    sif = machine / "images" / "heimdall.sif"
    build = next(c for c in calls(runtime) if c.startswith("build") and str(sif) in c)
    assert build.startswith("build --fakeroot ") and sif.is_file() and (machine / "images" / "heimdall.sif.log").is_file()
    seen = (runtime / "seen.def").read_text(encoding="utf-8")
    assert "install.py --answers /opt/answers.toml --yes machine=/opt/himinbjorg \\\n        shell_rc=false" in seen
    answers = install.bs.read(runtime / "seen.toml")
    assert answers["install"]["tools"] == ["hepmc3"] and "mode" not in answers["install"]   # native, inside
    assert "downloads" not in answers["settings"] and "shell_rc=false cores=3" in seen       # no host's path inside
    assert f"heimdall.answers {install.images.digest((runtime / 'seen.toml').read_text(encoding='utf-8'))}" in seen
    assert "==> [1/1] hepmc3 3.3.1\n" in err and "compiling" not in err                         # settled; the rest logged
    assert f"made {sif}" in out and f"run {sif} --install-shim {shims}" in calls(runtime)[-1]
    assert install.images.shim_names(shims, sif)


def test_from_image_checks_copies_and_writes_the_shim_and_a_rerun_copies_nothing(install, runtime, scratch, capsys):
    source = scratch / "built" / "core.sif"
    source.parent.mkdir()
    source.write_text("sif", encoding="utf-8")
    machine, shims = scratch / "Himinbjorg", scratch / "shims"
    script = Script("f", str(scratch), str(source), str(shims), "n", "b")
    assert install.main([f"machine={machine}"], ask=script, run=lambda words: None) == 0
    out = capsys.readouterr().out
    sif = machine / "images" / "core.sif"
    assert sif.read_text(encoding="utf-8") == "sif" and install.images.shim_names(shims, sif)
    assert "revision abc, hepmc3, built 2026-12-13" in out
    data = install.bs.read(machine / "machine.toml")
    assert data["install"]["mode"] == "from-image" and data["install"]["source"] == str(source)
    assert data["install"]["image"] == str(sif) and data["install"]["rc"] is False
    assert (machine / "machine.toml").read_text(encoding="utf-8").startswith("# machine.toml")   # the template's
    before = len(calls(runtime))
    assert install.main([f"machine={machine}"], ask=Script("b"), run=lambda words: None) == 0
    assert "already here" in capsys.readouterr().out
    assert [c.split()[0] for c in calls(runtime)[before:]] == ["inspect"]                       # checked, not copied


def test_from_image_refuses_another_architecture_and_a_registry_before_writing(install, runtime, scratch, capsys,
                                                                             monkeypatch):
    source = scratch / "core.sif"
    source.write_text("sif", encoding="utf-8")
    monkeypatch.setenv("FAKE_ARCH", "riscv64")
    machine = scratch / "Himinbjorg"
    assert install.main([f"machine={machine}", "--mode", "from-image", "--image", str(source), "--yes",
                         "--shim", str(scratch / "shims")]) == 2
    assert f"is built for riscv64, and this machine is {install.images.arch()}" in capsys.readouterr().out
    assert install.main([f"machine={machine}", "--mode", "from-image", "--image", "docker://ubuntu", "--yes"]) == 2
    assert "docker://ubuntu: a registry" in capsys.readouterr().out
    assert not machine.exists() and not (scratch / "shims").exists()


def test_from_image_on_a_host_is_copied_by_rsync(install, runtime, scratch, capsys):
    held = scratch / "lab" / "x.sif"
    held.parent.mkdir()
    held.write_text("sif", encoding="utf-8")
    (runtime / "rsync").write_text(f'#!/bin/bash\necho "rsync $*" >> "{runtime}/calls.txt"\n'
                                   f'cp "{held}" "${{@: -1}}"\n', encoding="utf-8")
    (runtime / "rsync").chmod(0o755)
    machine = scratch / "Himinbjorg"
    assert install.main([f"machine={machine}", "--mode", "from-image", "--image", "lab:/data/x.sif", "--yes",
                         "--shim", str(scratch / "shims")]) == 0
    assert (machine / "images" / "x.sif").read_text(encoding="utf-8") == "sif"
    assert any(c.startswith("rsync --partial --progress lab:/data/x.sif ") for c in calls(runtime))
    assert "install" not in install.bs.read(machine / "machine.toml")   # the template's; a scripted call saves nothing
