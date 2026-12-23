"""A long action as a job of its own (rank 4, round 67.1 P4): `heimdall draw`, `report`, `build` and the library's long
actions run in a process no terminal holds, so the console or the terminal that started one may close.

A job is a folder, `<work>/.cache/jobs/<command>-<n>/`: `job.json` (what was asked, by which process), `output.log` (all it
says), `steps.jsonl` (its stages' counts, `Bus`) and, once it has ended, `end.json`. Whoever follows it reads these files;
nothing listens to it. A Run is no job: its staff have a design of their own (doc:live-runs)."""

from __future__ import annotations

import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from core.primitives import fileio, paths, processes
from core.primitives.errors import HeimdallError

#: The variable that tells a job its folder; read and removed as it begins, so nothing it starts takes itself for the job.
JOB_VAR = "HEIMDALL_JOB"
#: The ended jobs kept, the newest: an older one's folder goes as another starts.
KEPT = 20
#: The seconds after which a job of another machine that wrote nothing is taken for lost.
SILENT = 86400.0
#: Least seconds between two counts written of one step.
EVERY = 0.2
#: The actions run as a job when they are watched, each with the flag without which it only says what it would do.
LONG: dict[str, str | None] = {"draw": None, "report": None, "build": None, "reproduce": None, "verify": None,
                               "adopt": "--yes", "archive": "--yes", "reinstate": "--yes"}
#: What makes a long action a short one: it writes nothing, or one small file.
SHORT = ("--plan", "--init", "--help", "-h")


def command_of(argv: list[str]) -> str:
    """The action a command line names: `library verify`'s is `verify`."""
    words = argv[1:2] if argv[:1] == ["library"] else argv[:1]
    return words[0] if words else ""


def is_long(argv: list[str]) -> bool:
    command = command_of(argv)
    needs = LONG.get(command, "")
    return command in LONG and not any(word in SHORT or word.startswith("--init=") for word in argv) and \
        (needs is None or needs in argv)


def root(work: Path | None = None) -> Path:
    """Where a work dir's jobs are: this one's, or `work`'s."""
    if work is None or Path(work).resolve() == paths.find_work():
        return paths.cache_root() / "jobs"
    return Path(work) / ".cache" / "jobs"


@dataclass
class Job:
    folder: Path
    asked: dict

    @property
    def name(self) -> str:
        return self.folder.name

    @property
    def argv(self) -> list[str]:
        return list(self.asked["argv"])

    @property
    def line(self) -> str:
        """Its command line, as it was asked."""
        import shlex
        return shlex.join(["heimdall", *self.argv])

    @property
    def begun(self) -> float:
        return float(self.asked["begun"])

    @property
    def output(self) -> Path:
        return self.folder / "output.log"

    @property
    def end(self) -> dict | None:
        try:
            return json.loads((self.folder / "end.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    @property
    def here(self) -> bool:
        return self.asked.get("host") == socket.gethostname()

    @property
    def state(self) -> str:
        """`running`; `done`, `failed` or `stopped` as it ended; `lost`: its process is gone and wrote no end. The process
        of one on another machine cannot be looked at from here: it is `running` until it has written nothing for SILENT."""
        if (process := _CHILDREN.get(self.folder)) is not None:
            process.poll()                             # ours: an ended one is reaped, not taken for alive
        end = self.end
        if end is None and (processes.alive(self.asked["pid"], self.asked["started"]) if self.here else self._heard()):
            return "running"
        end = end or self.end                          # it may have ended between the two looks
        return end["verdict"] if end else "lost"

    def _heard(self) -> bool:
        written = [path.stat().st_mtime for path in self.folder.iterdir()]
        return time.time() - max(written, default=0.0) < SILENT

    @property
    def live(self) -> bool:
        return self.state == "running"

    @property
    def code(self) -> int | None:
        end = self.end
        return end["code"] if end else None

    @property
    def took(self) -> float:
        end = self.end
        return (end["at"] if end else time.time()) - self.begun

    def said(self) -> list[str]:
        try:
            return self.output.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return []

    def stop(self, kill: bool = False) -> None:
        """Ends it, as Ctrl-C ends the command in a terminal; `kill`: at once, and what it runs."""
        if not self.live:
            raise HeimdallError(f"{self.name} is not running: {self.state}", hint=f"heimdall log {self.name} says how it went")
        if not self.here:
            raise HeimdallError(f"{self.name} runs on {self.asked.get('host')}, and this is {socket.gethostname()}",
                                hint="stop it there")
        try:
            os.killpg(self.asked["pid"], signal.SIGKILL if kill else signal.SIGINT)
        except ProcessLookupError:
            pass


def start(argv: list[str], *, work: Path | None = None, command: list[str] | None = None, env: dict | None = None,
          cwd: Path | None = None) -> Job:
    """`heimdall argv` begun as a job of `work` (this work dir by default). `command`: the process to run in its place."""
    home = root(work)
    home.mkdir(parents=True, exist_ok=True)
    _tidy(home)
    folder = _new(home, command_of(argv))
    command = command or [sys.executable, "-X", "utf8", str(paths.heimdall_root() / "framework" / "bin" / "run"), "--plain", *argv]
    env = {**(os.environ if env is None else env), JOB_VAR: str(folder), "PYTHONUNBUFFERED": "1", "NO_COLOR": "1"}
    with open(folder / "output.log", "wb") as output:
        process = subprocess.Popen(command, cwd=cwd or Path.cwd(), env=env, stdin=subprocess.DEVNULL, stdout=output,
                                   stderr=subprocess.STDOUT, start_new_session=True)
    asked = {"argv": list(argv), "begun": time.time(), "host": socket.gethostname(), "pid": process.pid,
             "started": processes.started(process.pid)}
    fileio.write_atomic(folder / "job.json", json.dumps(asked) + "\n")
    _CHILDREN[folder] = process
    return Job(folder, asked)


#: The jobs this process started, for `Job.state` to reap.
_CHILDREN: dict[Path, subprocess.Popen] = {}


def _new(home: Path, command: str) -> Path:
    number = max([int(n) for p in home.glob(f"{command}-*") if (n := p.name.rpartition("-")[2]).isdigit()], default=0)
    while True:
        number += 1
        try:
            (home / f"{command}-{number}").mkdir()
            return home / f"{command}-{number}"
        except FileExistsError:                        # another began at the same moment
            continue


def _tidy(home: Path) -> None:
    ended = [job for job in every(home=home) if not job.live]
    for job in ended[KEPT - 1:]:
        shutil.rmtree(job.folder, ignore_errors=True)


def every(work: Path | None = None, *, home: Path | None = None) -> list[Job]:
    """The work dir's jobs, the newest first."""
    found = []
    home = home or root(work)
    for folder in home.iterdir() if home.is_dir() else ():
        if (job := read(folder)) is not None:
            found.append(job)
    return sorted(found, key=lambda job: job.begun, reverse=True)


def read(folder: Path) -> Job | None:
    """The job of `folder`; None while it is being made, or for a folder that is none."""
    try:
        asked = json.loads((folder / "job.json").read_text(encoding="utf-8"))
        return Job(folder, asked) if {"argv", "begun", "pid", "started"} <= set(asked) else None
    except (OSError, ValueError, TypeError):
        return None


def named(name: str | None, work: Path | None = None) -> Job | None:
    """The job a word names (`draw-3`), or None: a Run's address, with its slashes, never is one."""
    if not name or "/" in name or name.startswith(".") or (work is None and paths.find_work() is None):
        return None
    return read(root(work) / name)


def live(work: Path | None = None) -> list[Job]:
    """The jobs at work in the work dir, but the one this process is."""
    if work is None and paths.find_work() is None:
        return []
    return [job for job in every(work) if job.live and job.folder != MINE]


# ── in the job's own process ───────────────────────────────────────────────────────────────────────────────────

#: This process's own folder, when it is a job.
MINE: Path | None = None


class Bus:
    """What a job's stages emit (plots.progress.Reporter): each step a line of `steps.jsonl`, its last line said too."""

    def __init__(self, path: Path, say=print):
        self.path, self.say = path, say
        self._at: dict[tuple, float] = {}

    def emit(self, of: str, name: str, step: dict) -> None:
        now, key = time.time(), (step.get("stage"), name)
        whole = step.get("done") is not None and step.get("done") == step.get("total")
        if step["state"] == "counted" and not whole and now - self._at.get(key, 0.0) < EVERY:
            return
        self._at[key] = now
        with open(self.path, "a", encoding="utf-8") as out:
            out.write(json.dumps({"t": round(now, 2), **{k: v for k, v in step.items() if k != "k"}}) + "\n")
        if name and step["state"] == "ended" and step.get("line"):
            self.say(step["line"])


def begin() -> Bus | None:
    """This process is the job its environment names: its bus; None when it is none. Ctrl-C's signal, and a polite
    kill, stop it as they stop the command in a terminal, whatever its parent ignored."""
    global MINE
    folder = os.environ.pop(JOB_VAR, "")
    if not folder or not Path(folder).is_dir():
        return None
    MINE = Path(folder)
    signal.signal(signal.SIGINT, signal.default_int_handler)
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    return Bus(MINE / "steps.jsonl")


def finish(code: int) -> None:
    """The job's end, written last: 6 is what a stopped command returns."""
    if MINE is not None:
        sys.stdout.flush()
        verdict = {0: "done", 6: "stopped"}.get(code, "failed")
        fileio.write_atomic(MINE / "end.json", json.dumps({"code": code, "verdict": verdict, "at": time.time()}) + "\n")


# ── for whoever follows one ────────────────────────────────────────────────────────────────────────────────────

@dataclass
class Step:
    """A step of a stage as last counted. `total` None: it has no known end."""
    stage: str
    name: str
    of: str = ""
    done: int = 0
    total: int | None = None
    unit: str = ""
    note: str = ""
    state: str = "running"
    since: float = 0.0
    until: float | None = None


@dataclass
class Steps:
    """A job's steps, read on from where the last look ended."""
    path: Path
    rows: dict[tuple, Step] = field(default_factory=dict)
    verdicts: dict[tuple, str] = field(default_factory=dict)     # (of, stage) → how it ended
    _at: int = 0

    def look(self) -> list[Step]:
        """The steps so far, but one that ended with nothing to do."""
        self._read()
        return [row for row in self.rows.values() if not (row.state == "ended" and row.total and not row.done)]

    def _read(self) -> None:
        try:
            with open(self.path, "rb") as lines:
                lines.seek(self._at)
                read = lines.read()
        except OSError:
            return
        whole = read.rfind(b"\n") + 1                  # a line half written waits
        self._at += whole
        for line in read[:whole].splitlines():
            try:
                self._take(json.loads(line))
            except ValueError:
                continue

    def _take(self, step: dict) -> None:
        of, stage, name = step.get("of", ""), step.get("stage", ""), step.get("name", "")
        if not name:
            self.verdicts[of, stage] = step.get("line", "")
            return
        row = self.rows.setdefault((of, stage, name), Step(stage, name, of, since=step["t"]))
        if step["state"] == "started":                 # the same step again: another set's
            row.done, row.state, row.until, row.note = 0, "running", None, ""
        for key in ("done", "total", "unit"):
            if step.get(key) is not None:
                setattr(row, key, step[key])
        row.note = (step.get("extra") or {}).get("note", row.note)
        if step["state"] == "ended":
            row.state, row.until = "ended", step["t"]


class Tail:
    """A growing file's new whole lines, each look."""

    def __init__(self, path: Path):
        self.path, self._at = path, 0

    def look(self, last: bool = False) -> list[str]:
        """`last`: the file has ended, so an unfinished line counts."""
        try:
            with open(self.path, "rb") as file:
                file.seek(self._at)
                read = file.read()
        except OSError:
            return []
        whole = len(read) if last else read.rfind(b"\n") + 1
        self._at += whole
        return read[:whole].decode("utf-8", "replace").splitlines()
