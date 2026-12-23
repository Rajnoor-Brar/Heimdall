"""The drills of the new staff on a Slurm (round 64 P7d1; design 31 · 07 P7d): each a Run of the fixture work's
`Demo/jets single` at 2,000 events a point, launched as a user launches it (`framework/bin/heimdall run … --with slurm
--wait`), disturbed as a cluster disturbs a run, then read back from its `work.db`, its `attempts.jsonl` and its
points' records. Each drill has its own serial, so its own Run.

    stop_cont      SIGSTOP a foreman's job past its lease, then SIGCONT: no task committed twice
    scancel        `scancel` a foreman's job: its tasks requeued at no try, a replacement submitted, the Run done
    requeue        `scontrol requeue` the overseer's job: the requeued overseer reconciles, the Run done
    shards         a point of two shards, seen on at once (their tries overlap in time): one merge
    watcher        `runs -w --plain` killed and started again: it reads the same Run
    singleton      a second overseer job of the Run: Slurm holds it until the first has ended, then it finds nothing
    oversize       a foreman size larger than any node: Slurm refuses it, the smaller size does the work
    successor      a Run several times as long as its jobs' time limit: each overseer hands over to the next, no task
                   done twice, no try spent
    late           (emulated alone) a foreman stopped past `lost_after` on a node Slurm has given up on, then let go on:
                   its commit is denied, and the task is done once, by another foreman's worker

`run(site, names, report)` runs them in order and appends a line a drill to `report`: what was done, what was seen,
pass or fail, the Run's AER. It runs where `sbatch` is: on a site's login node (`run.sh <site>`), or here over
`tests/fake_slurm.py` (`run.sh emulated`, and `tests/integration/test_drills_emulated.py`)."""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "framework"))
os.environ.setdefault("PY3", sys.executable)              # what a job's framework/bin/heimdall runs

from core.execution import workdb  # noqa: E402
from core.primitives import paths  # noqa: E402

CONFIG, KEY = "Demo/jets", "single"
#: One thread: the Demo's point asks 6 cores (pythia and its Rivets), so a foreman of 6 holds one point.
EVENTS = ("-D", "errand.events=2000", "-D", "errand.threads=1")
#: A site's own [slurm] is under these: what it copies elsewhere, how it places and when it stops are not a drill's.
SLURM = ["-D", 'slurm.time="00:30:00"', "-D", "slurm.sizes=[6]", "-D", "slurm.max_jobs=2", "-D", "slurm.sync=[]",
         "-D", 'slurm.stop_before="2m"', "-D", "slurm.spread=false", "-D", "slurm.cores=0"]
#: Short beats and a short lease, so a stopped foreman is past its lease in seconds and not yet lost.
RUNS = {"beat_min": 0.1, "beat_max": 0.5, "state_every": 0.5, "publish_every": 1.0, "lease": 4.0,
        "lost_after": 60.0, "kill_grace": 2.0}
#: Each drill's serial: its own Run.
SERIALS = {"stop_cont": 21, "scancel": 22, "requeue": 23, "shards": 24, "watcher": 25, "singleton": 26, "late": 27, "oversize": 28,
           "successor": 29}
#: What needs the emulation: no cluster loses a node on demand.
EMULATED = ("late",)
WAIT = 900.0


@dataclass
class Seen:
    drill: str
    done: str
    seen: str
    passed: bool
    aer: str

    def line(self) -> str:
        return f"| {self.drill} | {self.done} | {self.seen} | {'pass' if self.passed else 'FAIL'} | `{self.aer}` |"


class Drill:
    """One drill's Run: its launch, its record, its jobs."""

    def __init__(self, name: str, extra: tuple = (), advertise: str | None = None, **runs):
        self.name, self.serial, self.runs = name, SERIALS[name], {**RUNS, **runs}
        self.extra = (*extra, *(("-D", f'slurm.advertise="{advertise}"') if advertise else ()))
        self.aer = f"{CONFIG}/{self.serial:02d}_{KEY}"
        self.record = paths.records_root() / self.aer
        self.process: subprocess.Popen | None = None

    def launch(self) -> None:
        argv = [str(REPO / "framework" / "bin" / "heimdall"), "run", CONFIG, KEY, *EVENTS, *SLURM, "-D",
                f"cfgs.{KEY}.serial={self.serial}", *self.extra, "--with", "slurm", "--wait", "--runs", json.dumps(self.runs)]
        self.process = subprocess.Popen(argv, env=dict(os.environ), stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")

    def ended(self) -> tuple[int, str]:
        """The launch's exit and its output's tail."""
        try:
            out, _ = self.process.communicate(timeout=WAIT)
        except subprocess.TimeoutExpired:
            self.process.kill()
            out, _ = self.process.communicate()
            return -1, (out or "")[-2000:]
        return self.process.returncode, (out or "")[-2000:]

    def rows(self, sql: str, args: tuple = ()) -> list[tuple]:
        path = self.record / "live" / "work.db"
        if not path.is_file():
            return []
        conn = workdb.read_only(path)
        try:
            return conn.execute(sql, args).fetchall()
        finally:
            conn.close()

    def lines(self) -> list[dict]:
        try:
            text = (self.record / "logs" / "attempts.jsonl").read_text(encoding="utf-8")
        except OSError:
            return []
        out = []
        for line in text.splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
        return out

    def overseer_job(self) -> str | None:
        found = [l for l in self.lines() if l.get("kind") == "submitted" and isinstance(l.get("overseer"), dict)]
        return str(found[-1]["overseer"]["job"]) if found else None

    def verdict(self) -> str | None:
        ends = [l for l in self.lines() if l.get("kind") == "end"]
        return ends[-1].get("verdict") if ends else None

    def busy_foreman(self) -> tuple[str, str] | None:
        """(a foreman, its job) holding a running task, once one does (a holder is a worker, `w_<foreman>_<n>`)."""
        end = time.monotonic() + WAIT
        while time.monotonic() < end:
            if self.process.poll() is not None:
                return None
            found = self.rows("SELECT staff.staff, staff.job FROM staff JOIN tasks ON tasks.state = 'running' "
                              "AND tasks.holder LIKE 'w_' || substr(staff.staff, 2) || '_%' WHERE staff.kind = 'foreman' "
                              "AND staff.state = 'up' AND staff.job IS NOT NULL")
            if found:
                return found[0][0], found[0][1].split("+")[0]
            time.sleep(0.3)
        return None

    def done_once(self) -> tuple[bool, str]:
        """No task committed twice: each task at most one `done` try, each complete point one `.complete`."""
        twice = self.rows("SELECT tasks.name, count(*) FROM tries JOIN tasks ON tasks.task = tries.task "
                          "WHERE tries.verdict = 'done' GROUP BY tries.task HAVING count(*) > 1")
        points = [r[0] for r in self.rows("SELECT point FROM points WHERE state = 'complete'")]
        missing = [p for p in points if not (self.record / "points" / p / ".complete").is_file()]
        return not twice and not missing and bool(points), f"done twice: {twice or 'none'}; .complete missing: {missing or 'none'}"


def _slurm(*argv: str) -> subprocess.CompletedProcess:
    """A Slurm command, in the environment a launch has; inside an image, on the host."""
    return paths.host_run(list(argv))


def _state(job: str) -> str:
    done = _slurm("squeue", "-h", "-j", job, "-o", "%T")
    if done.stdout.strip():
        return done.stdout.strip().splitlines()[0]
    done = _slurm("sacct", "-n", "-P", "-X", "-j", job, "-o", "State")
    return done.stdout.strip().splitlines()[0].split("|")[0] if done.stdout.strip() else ""


def stop_cont(advertise=None) -> Seen:
    d = Drill("stop_cont", advertise=advertise)
    d.launch()
    busy = d.busy_foreman()
    if busy is None:
        code, tail = d.ended()
        return Seen(d.name, "no foreman held a task", tail[-200:], False, d.aer)
    staff, job = busy
    _slurm("scancel", "--signal=STOP", "--full", job)
    time.sleep(RUNS["lease"] * 2 + 2)
    _slurm("scancel", "--signal=CONT", "--full", job)
    code, tail = d.ended()
    once, said = d.done_once()
    suspect = d.rows("SELECT count(*) FROM tries WHERE holder LIKE ? AND verdict IS NOT 'done'", (f"w_{staff[1:]}_%",))
    return Seen(d.name, f"SIGSTOP {staff} (job {job}) for {RUNS['lease'] * 2 + 2:g} s past its {RUNS['lease']:g} s lease, then SIGCONT",
                f"exit {code}, verdict {d.verdict()}; {said}; its tries not done: {suspect[0][0] if suspect else '?'}",
                code == 0 and d.verdict() == "done" and once, d.aer)


def scancel(advertise=None) -> Seen:
    d = Drill("scancel", ("-D", "errand.events=5000"), advertise=advertise)
    d.launch()
    busy = d.busy_foreman()
    if busy is None:
        code, tail = d.ended()
        return Seen(d.name, "no foreman held a task", tail[-200:], False, d.aer)
    staff, job = busy
    _slurm("scancel", job)
    code, tail = d.ended()
    requeued = d.rows("SELECT count(*) FROM tries WHERE verdict = 'requeued'")[0][0]
    tries = d.rows("SELECT max(tries) FROM tasks WHERE stage = 'points'")[0][0]
    foremen = d.rows("SELECT count(*) FROM staff WHERE kind = 'foreman' AND staff != 'f00'")[0][0]
    passed = code == 0 and d.verdict() == "done" and requeued >= 1 and tries == 0 and foremen >= 2
    return Seen(d.name, f"scancel {staff}'s job {job} while it held a task",
                f"exit {code}, verdict {d.verdict()}; requeued tries {requeued}, the tasks' tries {tries}, foremen {foremen}",
                passed, d.aer)


def requeue(advertise=None) -> Seen:
    d = Drill("requeue", ("-D", "errand.events=5000"), advertise=advertise)
    d.launch()
    busy = d.busy_foreman()
    job = d.overseer_job()
    if busy is None or job is None:
        code, tail = d.ended()
        return Seen(d.name, "no task ran, or no overseer job", tail[-200:], False, d.aer)
    asked = _slurm("scontrol", "requeue", job)
    code, tail = d.ended()
    once, said = d.done_once()
    overseers = d.rows("SELECT count(*) FROM staff WHERE kind = 'overseer'")
    passed = asked.returncode == 0 and code == 0 and d.verdict() == "done" and once
    return Seen(d.name, f"scontrol requeue of the overseer's job {job} while a task ran",
                f"requeue exit {asked.returncode}; run exit {code}, verdict {d.verdict()}; {said}; "
                f"overseer rows {overseers[0][0] if overseers else '?'}", passed, d.aer)


def shards(advertise=None) -> Seen:
    d = Drill("shards", ("-D", "errand.events=5000", "-D", f"cfgs.{KEY}.shards=2"), advertise=advertise)
    d.launch()
    code, tail = d.ended()
    merges = d.rows("SELECT count(*) FROM tries JOIN tasks ON tasks.task = tries.task WHERE tasks.stage = 'combine'")
    done = d.rows("SELECT count(*) FROM tries JOIN tasks ON tasks.task = tries.task WHERE tasks.stage = 'combine' "
                  "AND tries.verdict = 'done'")
    shards_ = d.rows("SELECT tasks.shard, tries.holder, tries.began, tries.ended FROM tries JOIN tasks ON tasks.task = tries.task "
                     "WHERE tasks.shard IS NOT NULL AND tries.verdict = 'done' ORDER BY began")
    overlap = len(shards_) == 2 and shards_[1][2] < shards_[0][3]
    once, said = d.done_once()
    passed = code == 0 and d.verdict() == "done" and merges and merges[0][0] == 1 and done[0][0] == 1 and once and overlap
    return Seen(d.name, "a point of two shards on two foremen",
                f"exit {code}, verdict {d.verdict()}; merge tries {merges[0][0] if merges else '?'}; the shards "
                f"{'overlapped' if overlap else 'did not overlap'} ({', '.join(s[1] for s in shards_)}); {said}",
                bool(passed), d.aer)


def watcher(advertise=None) -> Seen:
    d = Drill("watcher", advertise=advertise)
    d.launch()
    end = time.monotonic() + WAIT
    while not (d.record / "logs" / "attempts.jsonl").is_file() and time.monotonic() < end:
        time.sleep(0.3)
    argv = [str(REPO / "framework" / "bin" / "heimdall"), "--plain", "runs", d.aer, "-w"]
    env = dict(os.environ)
    first = subprocess.Popen(argv, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             encoding="utf-8", errors="replace", start_new_session=True)
    head = [first.stdout.readline() for _ in range(2)]
    os.killpg(first.pid, signal.SIGKILL)
    first.wait()
    second = subprocess.run(argv, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                            timeout=WAIT)
    code, tail = d.ended()
    named = all(d.aer in line for line in head if line.strip()) and any(line.strip() for line in head)
    again = d.aer in second.stdout and " done" in second.stdout.rstrip().splitlines()[-1] if second.stdout.strip() else False
    return Seen(d.name, "runs -w --plain killed (SIGKILL) after its first lines, then started again",
                f"first said {head[0].strip()[:80]!r}; again exit {second.returncode}, its last line "
                f"{(second.stdout.strip().splitlines() or [''])[-1][:80]!r}; run exit {code}",
                code == 0 and named and bool(again) and second.returncode == 0, d.aer)


def singleton(advertise=None) -> Seen:
    d = Drill("singleton", advertise=advertise)
    d.launch()
    end = time.monotonic() + WAIT
    while d.overseer_job() is None and time.monotonic() < end and d.process.poll() is None:
        time.sleep(0.3)
    script = d.record / "run" / "overseer.sbatch"
    sent = _slurm("sbatch", "--parsable", str(script))
    second = sent.stdout.strip().split(";")[0]
    held = _state(second) if second else ""
    code, tail = d.ended()
    end = time.monotonic() + WAIT
    while second and _state(second) in ("PENDING", "RUNNING") and time.monotonic() < end:
        time.sleep(1)
    after = _state(second) if second else ""
    left = d.rows("SELECT count(*) FROM tasks WHERE state != 'done'")
    passed = held == "PENDING" and code == 0 and after == "COMPLETED" and bool(left) and left[0][0] == 0
    return Seen(d.name, f"a second overseer job ({second or 'not submitted'}) of the Run while the first ran",
                f"it was {held or '?'}; the first's run exit {code}; then it was {after or '?'}, tasks not done "
                f"{left[0][0] if left else '?'}", passed, d.aer)


def oversize(advertise=None) -> Seen:
    d = Drill("oversize", ("-D", "slurm.sizes=[1024, 6]"), advertise=advertise)
    if "FAKE_SLURM" in os.environ:
        (Path(os.environ["FAKE_SLURM"]) / "largest").write_text("64", encoding="utf-8")
    began = time.monotonic()
    d.launch()
    code, tail = d.ended()
    took = time.monotonic() - began
    once, said = d.done_once()
    rows = d.rows("SELECT size, state, reason FROM staff WHERE kind = 'foreman' AND staff != 'f00' ORDER BY staff")
    refused = [r for r in rows if r[0] == 1024]
    passed = (code == 0 and d.verdict() == "done" and once and len(refused) == 1 and refused[0][1] in ("failed", "gone")
              and any(r[0] == 6 for r in rows))
    return Seen(d.name, "foremen of 1024 and 6 CPUs allowed, the larger one asked for first",
                f"exit {code}, verdict {d.verdict()} in {took:.0f} s; the larger: "
                f"{f'{refused[0][1]}, {(refused[0][2] or str())[-90:]}' if refused else 'never asked for'}; foremen of 6: "
                f"{sum(r[0] == 6 for r in rows)}; {said}", passed, d.aer)


def successor(advertise=None) -> Seen:
    """One foreman at a time, so the Run is long. A cluster's time limits are whole minutes, its signal up to one early.
    Planning wants two minutes above `stop_before`: the emulated jobs end those two minutes sooner."""
    limit, before = (150, 15) if "FAKE_SLURM" in os.environ else (240, 90)
    if "FAKE_SLURM" in os.environ:
        os.environ["FAKE_SLURM_SOONER"] = "120"
    d = Drill("successor", ("-D", f"cfgs.{KEY}.shards=12", "-D", "errand.events=5000", "-D", "slurm.max_jobs=1",
                            "-D", f'slurm.time="00:{limit // 60:02d}:{limit % 60:02d}"', "-D", f'slurm.stop_before="{before}s"',
                            "-D", f'slurm.overseer.stop_before="{before}s"'), advertise=advertise)
    began = time.monotonic()
    try:
        d.launch()
        code, tail = d.ended()
    finally:
        os.environ.pop("FAKE_SLURM_SOONER", None)
    took = time.monotonic() - began
    once, said = d.done_once()
    jobs = [str(l["overseer"]["job"]) for l in d.lines() if l.get("kind") == "submitted" and (l.get("overseer") or {}).get("job")]
    tries, requeues = (d.rows("SELECT max(tries), sum(requeues) FROM tasks") or [("?", "?")])[0]
    attempts = sum(l.get("kind") == "begin" for l in d.lines())
    passed = code == 0 and d.verdict() == "done" and once and len(set(jobs)) >= 2 and tries == 0 and attempts == 1
    return Seen(d.name, f"a Run of {took:.0f} s whose jobs, the overseer's too, may take {limit} s",
                f"exit {code}, verdict {d.verdict()}; overseers {len(jobs)} ({', '.join(jobs)}) in {attempts} attempt; {said}; "
                f"tries spent {tries}, requeues {requeues}", passed, d.aer)


def late(advertise=None) -> Seen:
    """Slurm is asked about a job at most once a minute, so this one takes about three."""
    from core.logging import read
    d = Drill("late", ("--intensity", "verbose"), advertise=advertise, lost_after=8.0)      # a denial is a Notice
    d.launch()
    busy = d.busy_foreman()
    if busy is None:
        code, tail = d.ended()
        return Seen(d.name, "no foreman held a task", tail[-200:], False, d.aer)
    staff, job = busy
    task, fence = d.rows("SELECT name, fence FROM tasks WHERE state = 'running' AND holder LIKE ?", (f"w_{staff[1:]}_%",))[0]
    (Path(os.environ["FAKE_SLURM"]) / f"cut_off.{job}").touch()          # fake_slurm.cut_off
    _slurm("scancel", "--signal=STOP", "--full", job)
    end = time.monotonic() + 300
    while time.monotonic() < end and d.process.poll() is None and not d.rows(
            "SELECT 1 FROM tasks WHERE name = ? AND fence > ?", (task, fence)):
        time.sleep(0.2)
    _slurm("scancel", "--signal=CONT", "--full", job)
    code, tail = d.ended()
    once, said = d.done_once()
    staff_logs, _ = read.merge(sorted((d.record / "logs").glob("*/staff/**/*.avro")))
    denied = [r for r in staff_logs if r["code"] == "task.duplicate" and (r.get("task") or r["args"].get("task")) == task
              and (r.get("fence") or r["args"].get("fence")) == fence]
    winner = d.rows("SELECT tries.holder FROM tries JOIN tasks ON tasks.task = tries.task WHERE tasks.name = ? AND "
                    "tries.verdict = 'done'", (task,))
    other = len(winner) == 1 and not winner[0][0].startswith(f"w_{staff[1:]}_")
    return Seen(d.name, f"SIGSTOP {staff} (job {job}, its node cut off) until its task was taken from it, then SIGCONT",
                f"exit {code}, verdict {d.verdict()}; its late commits denied: {len(denied)}; the task done by "
                f"{winner[0][0] if winner else 'nobody'}; {said}",
                code == 0 and d.verdict() == "done" and once and bool(denied) and other, d.aer)


DRILLS = {"stop_cont": stop_cont, "scancel": scancel, "requeue": requeue, "shards": shards, "watcher": watcher,
          "singleton": singleton, "oversize": oversize, "successor": successor, "late": late}


def run(site: str, names: list[str], report: Path, advertise: str | None = None) -> list[Seen]:
    """The drills named, in order, each line appended to `report` as it ends."""
    report.parent.mkdir(parents=True, exist_ok=True)
    if not report.is_file():
        report.write_text("| drill | done | seen | verdict | Run |\n|---|---|---|---|---|\n", encoding="utf-8")
    with report.open("a", encoding="utf-8") as out:
        out.write(f"| **{site}** | {datetime.now(timezone.utc).isoformat(timespec='seconds')} | | | |\n")
    found = []
    for name in names:
        try:
            seen = DRILLS[name](advertise)
        except Exception as error:                   # a drill that breaks is a failed drill, said, and the next runs
            seen = Seen(name, "the drill itself raised", f"{type(error).__name__}: {error}", False, "")
        found.append(seen)
        with report.open("a", encoding="utf-8") as out:
            out.write(seen.line() + "\n")
        print(seen.line(), flush=True)
    return found


def main(argv: list[str] | None = None) -> int:
    global WAIT
    given = argparse.ArgumentParser(prog="drills.py", description=__doc__.split("\n\n")[0])
    given.add_argument("site", help="the site's name, for the report (emulated: this PC's fake Slurm)")
    given.add_argument("drills", nargs="*", help=f"which: {', '.join(DRILLS)} (default: all; on a cluster, all but "
                       f"{', '.join(EMULATED)})")
    given.add_argument("--roots", type=Path, help="a folder: each drill's records, results and cache in one of its own "
                                                  "there, so none finds its point in another's library; all run at once")
    given.add_argument("--spread", action="store_true", help="for a site that ends a user's jobs on a node together: one "
                                                             "foreman a node ([slurm] spread), and the drills in turn")
    given.add_argument("--report", default=str(REPO / "forge" / "drills" / "report.md"))
    given.add_argument("--wait", type=float, default=WAIT, help="the longest a drill's Run may take, its time in Slurm's "
                                                                "queue included, in seconds (default: %(default)g)")
    given.add_argument("--advertise", help="the overseer's address for its foremen ([slurm] advertise)")
    args = given.parse_args(argv)
    WAIT = args.wait
    names = args.drills or [n for n in DRILLS if args.site == "emulated" or n not in EMULATED]
    if args.spread:
        SLURM[SLURM.index("slurm.spread=false")] = "slurm.spread=true"
    if args.roots is not None and len(names) > 1:            # a process a drill: the roots are the environment's
        told = ["--roots", str(args.roots), "--report", args.report, "--wait", str(args.wait),
                *(["--advertise", args.advertise] if args.advertise else [])]
        each = [[sys.executable, str(HERE), args.site, name, *told, *(["--spread"] if args.spread else [])] for name in names]
        if args.spread:
            return max([subprocess.run(argv).returncode for argv in each])
        return max([one.wait() for one in [subprocess.Popen(argv) for argv in each]])
    if args.roots is not None:
        for root in ("records", "results", "cache"):
            os.environ[f"HEIMDALL_{root.upper()}"] = str(args.roots / names[0] / root)
    found = run(args.site, names, Path(args.report), args.advertise)
    return 0 if all(s.passed for s in found) else 1


if __name__ == "__main__":
    raise SystemExit(main())
