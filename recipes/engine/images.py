"""recipes/engine/images.py — one job: an Apptainer image of Heimdall and a Himinbjorg built inside it, made from
recipes/platforms/container/heimdall.def; and an image taken from a path or another host, checked and put in place.
install.py asks; this preflights, builds, checks and copies (doc:images). framework/runner/image.py lists the
images and runs in them.

Standard library only, Python 3.9 as build_stack.py: it runs before any stack exists.
"""

from __future__ import annotations

import datetime
import hashlib
import os
import platform
import re
import shlex
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
DEFINITION = REPO / "recipes" / "platforms" / "container" / "heimdall.def"
#: The system's runtimes, in order: Apptainer, else SingularityCE (an admin's, never Himinbjorg's).
RUNTIMES = ("apptainer", "singularity")
#: The free space a build wants under the image's folder and the temp folder, in GB.
FREE_GB = 25
#: A source that names a registry: never taken (doc:images).
REGISTRY = re.compile(r"^(\w+://|docker:|oras:|library:|shub:)")


class Refused(Exception):
    """A step that cannot go on: what is wrong, and what to do."""

    def __init__(self, message: str, todo: str = ""):
        super().__init__(message)
        self.todo = todo


def runtime() -> str:
    """The system's Apptainer (or SingularityCE); "" when neither is on PATH."""
    return next((found for name in RUNTIMES if (found := shutil.which(name))), "")


def arch() -> str:
    """This machine's architecture as `uname -m` says it: what an image must match."""
    return platform.machine()


# ── building ────────────────────────────────────────────────────────────────────────────────────

def render(values: dict, text: str | None = None) -> str:
    """heimdall.def with its {{ NAME }}s filled (what Apptainer 1.2's --build-arg does, for every version)."""
    text = DEFINITION.read_text(encoding="utf-8") if text is None else text
    for name, value in values.items():
        text = text.replace("{{ %s }}" % name, value)
    body = "\n".join(line for line in text.splitlines() if not line.startswith("#"))
    left = sorted(set(re.findall(r"\{\{ (\w+) \}\}", body)))
    if left:
        raise Refused(f"heimdall.def's {', '.join(left)} not given ({DEFINITION})")
    return text


def git(repo: Path, *argv: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *argv], capture_output=True, text=True, encoding="utf-8")


def dirty(repo: Path = REPO) -> bool:
    """Tracked changes in the checkout: an image of it would not say what it holds."""
    done = git(repo, "status", "--porcelain", "--untracked-files=no")
    return done.returncode != 0 or bool(done.stdout.strip())


def revision(repo: Path = REPO) -> str:
    done = git(repo, "rev-parse", "HEAD")
    return done.stdout.strip()[:12] if done.returncode == 0 else "unknown"


def copy_checkout(target: Path, repo: Path = REPO) -> None:
    """The checkout's tracked files, as they are in the working tree, into `target` (no ignored trees)."""
    listed = subprocess.run(["git", "-C", str(repo), "ls-files", "-z"], capture_output=True, check=True)
    for name in filter(None, listed.stdout.decode("utf-8").split("\0")):
        source = repo / name
        if source.is_file():
            (target / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target / name)


def digest(text: str) -> str:
    """The answers' sha256, 12 characters: the image's heimdall.answers label."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def fakeroot(command: str, scratch: Path) -> str:
    """"" when `build --fakeroot` works here (a definition of nothing, built to a scratch file), else what it said."""
    recipe, target = scratch / "probe.def", scratch / "probe.sif"
    recipe.write_text("Bootstrap: scratch\n", encoding="utf-8")
    try:
        done = subprocess.run([command, "build", "--fakeroot", "--force", str(target), str(recipe)],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    except (OSError, subprocess.SubprocessError) as error:
        return str(error)
    if done.returncode == 0:
        return ""
    said = (done.stderr or done.stdout).strip().splitlines()
    return said[-1] if said else f"exit {done.returncode}"


def preflight(target: Path, allow_dirty: bool, repo: Path = REPO) -> list[Refused]:
    """Each reason a build cannot start, with what to do; [] when it can. Asked before anything is made."""
    problems = []
    command = runtime()
    if not command:
        problems.append(Refused("no apptainer (or singularity) on PATH",
                                "the system's: `sudo apt install apptainer`, or a cluster's `module load apptainer`"))
    else:
        with tempfile.TemporaryDirectory(prefix="heimdall-probe-") as scratch:
            said = fakeroot(command, Path(scratch))
        if said:
            problems.append(Refused(f"{Path(command).name} build --fakeroot is refused here ({said})",
                                    f"your user needs a range in /etc/subuid and /etc/subgid (an admin's: "
                                    f"`sudo usermod --add-subuids 100000-165535 --add-subgids 100000-165535 "
                                    f"{os.environ.get('USER', 'you')}`); or install natively here"))
    for folder in dict.fromkeys([existing(target.parent), Path(tempfile.gettempdir())]):
        free = shutil.disk_usage(folder).free / 2**30
        if free < FREE_GB:
            problems.append(Refused(f"{free:.0f} GB free in {folder}; a build wants {FREE_GB}",
                                    "free some, or put the image elsewhere"
                                    + ("; APPTAINER_TMPDIR moves the build's temp folder" if folder != target.parent else "")))
    if not allow_dirty and dirty(repo):
        problems.append(Refused("Heimdall has uncommitted changes: an image of them would not say what it holds",
                                "commit them first, or --dirty to take the working tree as it is"))
    return problems


def existing(path: Path) -> Path:
    """`path`, or the nearest folder above it that exists (what a folder yet to be made is on)."""
    while not path.exists() and path != path.parent:
        path = path.parent
    return path


def values(stage: Path, answers: Path, packages: str, words: list[str], allow_dirty: bool, repo: Path = REPO) -> dict:
    """heimdall.def's {{ … }}s: the copy of the checkout, the answers, what the labels say."""
    return {"HEIMDALL": str(stage / "heimdall"), "ANSWERS": str(answers), "PACKAGES": packages,
            "SETTINGS": " ".join(shlex.quote(w) for w in words),    # build_stack.py's key=value, over the answers
            "REVISION": revision(repo) + ("-dirty" if allow_dirty and dirty(repo) else ""),
            "ANSWERS_SHA": digest(answers.read_text(encoding="utf-8")) if answers.is_file() else "",
            "BUILT": datetime.date.today().isoformat()}


def argv(command: str, target: Path, recipe: Path, stash: Path | None) -> list[str]:
    """The build's command: --fakeroot, the host's downloads bound at /mnt (heimdall.def reads them there)."""
    bind = ["--bind", f"{stash}:/mnt"] if stash and stash.is_dir() else []
    return [command or "apptainer", "build", "--fakeroot", *bind, str(target), str(recipe)]


def plan(answers_text: str, packages: str, words: list[str], target: Path, stash: Path | None,
         allow_dirty: bool, repo: Path = REPO) -> tuple[str, list[str]]:
    """A dry run's: the definition as it would be filled and the build's command (the stage named, not made)."""
    stage = Path(tempfile.gettempdir()) / "heimdall-image-STAGE"
    shown = values(stage, stage / "answers.toml", packages, words, allow_dirty, repo)
    shown["ANSWERS_SHA"] = digest(answers_text)
    return render(shown), argv(runtime(), target, stage / "heimdall.def", stash)


def build(answers_text: str, packages: str, words: list[str], target: Path, stash: Path | None,
          allow_dirty: bool, board=None, repo: Path = REPO, out=print) -> None:
    """The image, from a clean copy of the checkout and the answers, into `target`; its output to `<target>.log`, the
    stack's progress lines (the native build's, printed plain inside) drawn as they come."""
    command = runtime()
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="heimdall-image-") as stage_name:
        stage = Path(stage_name)
        copy_checkout(stage / "heimdall", repo)
        answers = stage / "answers.toml"
        answers.write_text(answers_text, encoding="utf-8")
        recipe = stage / "heimdall.def"
        recipe.write_text(render(values(stage, answers, packages, words, allow_dirty, repo)), encoding="utf-8")
        line = argv(command, target, recipe, stash)
        out("  " + " ".join(shlex.quote(w) for w in line))
        log = target.with_name(target.name + ".log")
        if follow(line, log, board) != 0:
            raise Refused(f"{Path(command).name} build failed: its output is in {log}",
                          "--fakeroot needs your user in /etc/subuid and /etc/subgid; else build with sudo: "
                          f"sudo {' '.join(line[:2] + line[3:])}")


def follow(line: list[str], log: Path, board=None) -> int:
    """Run the build, every line into `log`; the stack's `==>` lines and a package's settled `✓`/`✗` settle on
    `board`, the elapsed time and the last line drawn under them."""
    started = time.monotonic()
    with open(log, "w", encoding="utf-8") as kept:
        child = subprocess.Popen(line, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                 errors="replace", bufsize=1)
        for text in child.stdout:
            kept.write(text)
            text = text.rstrip("\n")
            if board is None:
                continue
            if text.startswith("==> ") or re.match(r"\s+[✓✗] ", text):
                board.settle(text)
            elif text.strip():
                board.draw([f"  image: {clock(time.monotonic() - started)}  {text.strip()[:90]}"])
        child.wait()
    if board is not None:
        board.clear()
    return child.returncode


def clock(seconds: float) -> str:
    seconds = int(seconds)
    return f"{seconds // 3600}:{seconds // 60 % 60:02d}:{seconds % 60:02d}"


# ── taking one ──────────────────────────────────────────────────────────────────────────────────

def remote(source: str) -> bool:
    """`host:path`: a Host of ~/.ssh/config and a path there (a local path with a colon is a path)."""
    return bool(re.match(r"^[\w.@-]+:", source)) and not Path(source).expanduser().exists()


def fetch(source: str, target: Path, out=print) -> None:
    """`source` (a path, or host:path) into `target`: rsync --partial --progress, else scp, for a host; a copy for a
    path. A registry is refused."""
    if REGISTRY.match(source):
        raise Refused(f"{source}: a registry", "an image comes from a file, here or on a host (host:path): doc:images")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not remote(source):
        path = Path(source).expanduser()
        if not path.is_file():
            raise Refused(f"no image {path}", "a .sif file's path, or host:path")
        shutil.copyfile(path, target)
        return
    tool = shutil.which("rsync")
    line = ([tool, "--partial", "--progress", source, str(target)] if tool else
            [shutil.which("scp") or "scp", source, str(target)])
    out("  " + " ".join(shlex.quote(w) for w in line))
    if subprocess.run(line).returncode != 0:
        raise Refused(f"could not copy {source}", "the host must be a Host of ~/.ssh/config, and the path a file there")


def labels(sif: Path) -> dict:
    """An image's labels (`inspect --labels`: "key: value" lines)."""
    done = subprocess.run([runtime(), "inspect", "--labels", str(sif)], capture_output=True, text=True, encoding="utf-8")
    return dict(line.split(": ", 1) for line in done.stdout.splitlines() if ": " in line)


def check(sif: Path) -> dict:
    """An image this machine can run: its labels, when its heimdall.arch is this machine's; else Refused."""
    if not runtime():
        raise Refused("no apptainer (or singularity) on PATH",
                      "the system's: `sudo apt install apptainer`, or a cluster's `module load apptainer`")
    held = labels(sif)
    built = held.get("heimdall.arch", "")
    if not built:
        raise Refused(f"{sif} does not say its architecture (no heimdall.arch label)",
                      "an image built before the installer's images: build it again")
    if built != arch():
        raise Refused(f"{sif} is built for {built}, and this machine is {arch()}",
                      "an image runs on Linux of its own architecture: build one here, or install natively")
    return held


def install_shim(sif: Path, folder: Path, himinbjorg: Path, rc: bool) -> None:
    """The image's shim, <folder>/heimdall (launch.sh --install-shim), and with `rc` gjallarhorn in the shell's rc."""
    line = [runtime(), "run", str(sif), "--install-shim", str(folder), *(["--shell"] if rc else [])]
    if subprocess.run(line, env={**os.environ, "HIMINBJORG": str(himinbjorg)}).returncode != 0:
        raise Refused(f"{' '.join(line)} failed", "its output above says why")


def shim_names(folder: Path, sif: Path) -> bool:
    """Whether <folder>/heimdall is a shim of this image."""
    try:
        return f"sif=${{HEIMDALL_IMAGE:-{sif.resolve()}}}" in (folder / "heimdall").read_text(encoding="utf-8")
    except OSError:
        return False
