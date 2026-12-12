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
