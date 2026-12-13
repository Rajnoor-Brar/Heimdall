"""install.sh (round 58 P5.1; recipes/bootstrap.sh's before it): a Python found that runs recipes/install.py, here or
as a Slurm job.

Each test runs the script by dash, a POSIX sh, with a PATH of its own: stub Pythons (each says its version and
whether tomli imports, and prints what it was asked to run) beside the few programs the script uses, and no real
Python, so the search sees only the stubs."""

from __future__ import annotations

import hashlib
import io
import os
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
    assert done.stdout.strip() == f"RAN {good} recipes/install.py --dry-run"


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
    assert done.stdout.strip() == f"RAN {loaded} recipes/install.py --list"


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
    recipes.mkdir(parents=True)
    shutil.copy(SCRIPT, recipes.parent / "install.sh")
    target = {("Linux", "x86_64"): "x86_64-unknown-linux-musl", ("Linux", "aarch64"): "aarch64-unknown-linux-musl"}[
        (os.uname().sysname, os.uname().machine)]
    (recipes / "base.toml").write_text(f'[pixi]\nrelease = "0.85.0"\nurl     = "{url}"\n\n[pixi.sha256]\n'
                                       f'{target} = "{sha}"\n', encoding="utf-8")
    shutil.copy(REPO / "recipes" / "build_stack.py", recipes / "build_stack.py")       # its PIXI_TARGETS
    return recipes.parent / "install.sh"


def test_finding_none_fetches_pixi_and_takes_its_python(site):
    site.put("python3", stub_python("3.6.8"))
    python = site.put("py312", stub_python("3.12.7"), where=site.root / "conda")
    sha = pixi_archive(site.root / "pixi.tar.gz", python)
    script = a_repo(site, sha, f"file://{site.root}/pixi.tar.gz")
    done = site.run("--", "--dry-run", script=script)
    assert done.returncode == 0, done.stderr
    wrapper = site.machine / "forge" / "pixi" / "bin" / "bootstrap-python"
    assert f"using {wrapper}: pixi 0.85.0's Python 3.12 (3.12.7)" in done.stderr
    assert done.stdout.strip() == f"RAN {python} recipes/install.py --dry-run"
    assert len(list((site.machine / "forge" / "downloads").glob("pixi-0.85.0-*.tar.gz"))) == 1
    assert (site.machine / "forge" / "pixi" / "bin" / ".release").read_text(encoding="utf-8") == "0.85.0\n"
    text = wrapper.read_text(encoding="utf-8")
    assert f"PIXI_HOME='{site.machine}/forge/pixi'" in text and f"PIXI_CACHE_DIR='{site.machine}/forge/downloads/conda'" in text
    (site.root / "pixi.tar.gz").unlink()                       # a second time: pixi is there, nothing fetched
    assert site.run("--", "--dry-run", script=script).returncode == 0


def test_finding_refuses_a_pixi_of_the_wrong_sha256(site):
    site.put("python3", stub_python("3.6.8"))
    pixi_archive(site.root / "pixi.tar.gz", site.root / "nothing")
    done = site.run("--", "--dry-run", HEIMDALL_BOOTSTRAP_PIXI_URL=f"file://{site.root}/pixi.tar.gz")  # the real pin
    assert done.returncode == 2 and "not recipes/base.toml's" in done.stderr, done.stderr
    assert not list((site.machine / "forge" / "downloads").glob("pixi-*"))
    assert not (site.machine / "forge" / "pixi" / "bin" / "pixi").exists()


# ── the build, here or in a job ─────────────────────────────────────────────────────────────────

def test_the_build_line_passes_its_arguments_as_given(site):
    good = site.put("python3", stub_python("3.12.0"))
    done = site.run("packages=@core-conda", "cores=4")
    assert done.stdout.strip() == f"RAN {good} recipes/install.py packages=@core-conda cores=4", done.stderr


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
                 f"exec '{good}' recipes/install.py --yes '--answers' '{saved}' 'packages=it'\\''s'"):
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


# ── recipes/install.py: the questions, the summary, the answers saved (P5.2, P5.3) ──────────────

from runner import plugins  # noqa: E402


@pytest.fixture(scope="module")
def install():
    return plugins.load(REPO / "recipes" / "install.py", "install")


class Script:
    """The answers a person would type, in order; each prompt kept. Running out is a test's mistake."""

    def __init__(self, *answers: str):
        self.answers, self.prompts = list(answers), []

    def __call__(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if not self.answers:
            raise AssertionError(f"asked more than the script says: {prompt}")
        return self.answers.pop(0)


def test_a_first_install_asks_where_what_and_how_then_saves_and_runs_the_dry_run(install, scratch, capsys):
    ran = []
    script = Script(str(scratch / "Himinbjorg"),                    # a path ending Himinbjorg: its parent is taken
                    "", "t", "rivt", "rivet", "n", "root=6.42", "rivet=4.1", "4", "2", "OFF", "d")
    assert install.main([f"machine={scratch / 'old' / 'Himinbjorg'}"], ask=script, run=ran.append) == 0
    out = capsys.readouterr().out
    machine = scratch / "Himinbjorg"
    assert f"that is Himinbjorg itself: put in {scratch}" in out and "no recipe 'rivt'; did you mean rivet" in out
    assert "root is not in this run" in out and "rivet 4.1.5 is new" in out
    assert "needed by those, added:" in out and "what will happen" in out and "(needed)" in out
    [words] = ran
    assert words[0] == f"machine={machine}" and "packages=rivet" in words and words[-1] == "--dry-run"
    assert {"cores=4", "root_cores=2", "graphics=OFF", "rivet.release=4.1.5"} <= set(words)
    data = install.bs.read(machine / "machine.toml")
    assert data["install"] == {"toolkit": "", "tools": ["rivet"], "from": "source"}
    assert data["settings"]["cores"] == 4 and data["settings"]["graphics"] == "OFF"
    assert data["packages"]["rivet"]["release"] == "4.1.5"
    assert (machine / "machine.toml").read_text(encoding="utf-8").startswith("# machine.toml")   # the template's


def test_a_release_is_picked_by_prefix_and_an_unlisted_one_names_the_nearest(install, scratch, capsys):
    ran = []
    script = Script(str(scratch), "", "t", "root", "n", "root=6.99", "root=6.42", "0", "0", "ON", "s")
    install.main([f"machine={scratch / 'Himinbjorg'}"], ask=script, run=ran.append)
    out = capsys.readouterr().out
    assert "root 6.99 is not a listed release (listed: 6.40.04, 6.42.00); the nearest is 6.42.00" in out
    assert "the newest listed release it matches, 6.42.00" in out and "root 6.42.00 is new" in out
    assert not ran                                                   # s: saved only
    data = install.bs.read(scratch / "Himinbjorg" / "machine.toml")
    assert data["packages"]["root"]["release"] == "6.42.00"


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
    script = Script(str(scratch / "nowhere"), str(scratch), "", "a", "@standrd", "standard", "n", "", "0", "0", "ON", "q")
    install.main([f"machine={scratch / 'Himinbjorg'}"], ask=script, run=lambda words: None)
    out = capsys.readouterr().out
    assert f"{scratch / 'nowhere'}: no such folder" in out and "no toolkit 'standrd'; did you mean @standard?" in out
    assert "nothing written" in out and not (scratch / "Himinbjorg" / "machine.toml").exists()


def test_a_scripted_call_asks_nothing_and_keeps_the_answers(install, scratch, capsys, monkeypatch):
    """heimdall u-env stack build packages=… and the Slurm build job: --yes with the line's set, no saved answers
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
