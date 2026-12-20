"""Detached runs end to end (V183): a real worker started by --detach or by a live terminal run, followed by
heimdall runs -w, stopped by heimdall runs -s, Ctrl-C, or left by d; the registry's entry each time (V182)."""

from __future__ import annotations

import json
import os
import pty
import select
import signal
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

from support import HEIMDALL, WORK, env
from support import account

pytestmark = pytest.mark.slow

SLEEPY = """#!/usr/bin/env python3
import sys, time, tomllib
config = tomllib.load(open(sys.argv[1], "rb"))
time.sleep(config.get("sleep", 0))
sys.exit(config.get("quantities", {}).get("fail", 0))
"""

def staged(errand, configuration, members, say, names=("plot", "stats"), narrowed=None) -> int:
    """A Run's plot document written, then its stages of `names` run on it (the plot stage draws, the stats stage
    measures), as a run's plot and stats stages do."""
    from runner import stages
    found = stages.run_document(errand, configuration, members, say)
    return stages.on_document(*found, say, set(names), narrowed=narrowed) if found else 0



def config_of(scratch: Path, sleep: float, fails=(0, 1, 0, 0)) -> Path:
    script = scratch / "sleepy.py"
    script.write_text(SLEEPY, encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    config = scratch / "det.toml"
    config.write_text(f"""\
[errand]
name          = "det"
assignment    = "Demo"
configuration = "one"
events        = 1
parallelism   = 2
library       = false                # its points differ in name only: each runs

[cfgs.one]
points = "fail"
chain = ["sleepy"]

[tools.sleepy]
uses       = "exec"
executable = "{script}"
consumes   = ["fail"]

[tools.sleepy.config]
sleep = {sleep}

[quantities.fail]
points = [{", ".join(f'{{ tag = "p{i}", value = {v} }}' for i, v in enumerate(fails))}]
""", encoding="utf-8")
    return config


@pytest.fixture
def where(scratch):
    """A registry of its own; any worker still alive at the end is killed."""
    environment = dict(env(scratch), HEIMDALL_RUNS=str(scratch / "runs"))
    yield scratch, environment
    for path in (scratch / "runs").glob("*.json"):
        pid = json.loads(path.read_text(encoding="utf-8")).get("pid") if not path.name.endswith(".control.json") else None
        try:
            os.killpg(pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError, TypeError):
            pass
    subprocess.run(["pkill", "-KILL", "-f", str(scratch / "sleepy.py")], capture_output=True)   # tools: their own sessions


def heimdall(environment, *args, timeout=120):
    return subprocess.run([str(HEIMDALL), *map(str, args)], cwd=WORK, env=environment, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def entries(scratch: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((scratch / "runs").glob("*.json"))
            if not p.name.endswith((".control.json", ".queue.json"))]   # a --jobs request, a queue ask: no entry


def wait_until(test, timeout=60.0):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        if (got := test()):
            return got
        time.sleep(0.2)
    raise AssertionError("timed out")


def test_detach_returns_once_started_and_watch_follows_it_to_its_verdict(where):
    scratch, environment = where
    started = time.monotonic()
    done = heimdall(environment, "run", config_of(scratch, 3), "--detach")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "running in the background" in done.stdout and time.monotonic() - started < 30
    assert "\nconfigured: Demo/det/" in done.stdout and "(4 to run, 0 complete)" in done.stdout
    (entry,) = entries(scratch)
    assert entry["detached"] and Path(entry["log"]).is_file() and "finished" not in entry
    worker = Path(f"/proc/{entry['pid']}/cmdline").read_bytes().split(b"\0")         # the worker took it over
    assert b"--configured" in worker and entry["id"].encode() in worker
    listed = heimdall(environment, "runs").stdout
    assert listed.startswith("current\n[1] ") and entry["log"] in listed          # the live runs, indexed
    number = next(block.split("]")[0].split("[")[-1] for block in listed.split("\n\n") if entry["log"] in block)
    watched = heimdall(environment, "runs", "-w", number, "--plain", timeout=180)   # its live [N] (a user's live runs too)
    assert watched.returncode == 0 and "3 done, 1 failed" in watched.stdout, watched.stdout
    (entry,) = entries(scratch)
    assert (entry["code"], entry["verdict"]) == (1, "failed") and entry["records"]
    assert " ── ok after " in Path(entry["log"]).read_text(encoding="utf-8")


def test_stop_ends_a_detached_run_as_ctrl_c_would(where):
    scratch, environment = where
    assert heimdall(environment, "run", config_of(scratch, 60), "--detach").returncode == 0
    (entry,) = entries(scratch)
    wait_until(lambda: "point" in Path(entry["log"]).read_text(encoding="utf-8") or True)
    done = heimdall(environment, "runs", "-s", f"pid:{entry['pid']}")
    assert done.returncode == 0 and "stopped: stopped" in done.stdout, done.stdout + done.stderr
    (entry,) = entries(scratch)
    assert entry["code"] == 6 and not list((scratch / "records").glob("Demo/det/*/points/*/.complete"))
    assert not subprocess.run(["pgrep", "-f", str(scratch / "sleepy.py")], capture_output=True).stdout


def test_jobs_changes_a_detached_runs_points_at_once_while_it_runs(where):
    """A run of six points at one at a time: `runs -i N --jobs 3` raises it; three run at once, its entry says 3."""
    scratch, environment = where
    config = config_of(scratch, 4, fails=(0,) * 6)
    config.write_text(config.read_text(encoding="utf-8").replace("parallelism   = 2", "parallelism   = 1"), encoding="utf-8")
    assert heimdall(environment, "run", config, "--detach").returncode == 0
    (entry,) = entries(scratch)
    wait_until(lambda: (entries(scratch)[0].get("active_parallel_points") or 0) == 1)
    assert entries(scratch)[0]["parallelism"] == 1
    listed = heimdall(environment, "runs", "--plain").stdout
    block = listed.split("\n\n")[0]                     # this registry's alone (V445): a user's live run is not listed
    assert block.startswith("current\n[1] ") and f"pid {entry['pid']} " in block and "[2] " not in listed, listed
    assert "running · 1 ongoing" in block
    number = "1"
    done = heimdall(environment, "runs", "--jobs", number, "3")
    assert done.returncode == 0 and "points at once 1 → 3" in done.stdout, done.stdout + done.stderr
    wait_until(lambda: entries(scratch)[0].get("parallelism") == 3)
    wait_until(lambda: (entries(scratch)[0].get("active_parallel_points") or 0) == 3, timeout=30)
    log = Path(entries(scratch)[0]["log"]).read_text(encoding="utf-8")
    assert "3 points at once now (was 1)" in log
    watched = heimdall(environment, "runs", "-w", f"pid:{entries(scratch)[0]['pid']}", "--plain", timeout=180)
    assert watched.returncode == 0, watched.stdout
    (entry,) = entries(scratch)
    assert entry["code"] == 0 and entry["parallelism"] == 3 and entry["counts"]["done"] == 6
    events = [e for record in (scratch / "records").glob("Demo/det/*") for e in account(record)]
    points = events[:8]                                 # its phases' accounts, each a job's: the points', then the finish's
    assert [e["k"] for e in events] == ["run"] + ["point"] * 6 + ["run"] * 3   # a clean run's log, compacted: the change
    assert all(e["state"] == "done" and e["tools"] for e in points[1:-1])      # is its worker's log's, above


def test_a_detached_run_that_does_not_plan_says_why(where):
    scratch, environment = where
    config = config_of(scratch, 0)
    config.write_text(config.read_text(encoding="utf-8").replace('chain = ["sleepy"]', 'chain = ["sleepless"]'),
                      encoding="utf-8")
    done = heimdall(environment, "run", config, "--detach")
    assert done.returncode == 2 and "sleepless" in done.stderr, done.stdout + done.stderr
    assert not entries(scratch)                                    # refused in configuration: no worker, no entry


def test_a_plain_run_is_recorded_too(where):
    scratch, environment = where
    done = heimdall(environment, "run", config_of(scratch, 0, fails=(0,)), "--plain")
    assert done.returncode == 0, done.stdout
    (entry,) = entries(scratch)
    assert (entry["code"], entry["detached"], entry["log"]) == (0, False, None)


def at_a_terminal(environment, *args):
    """heimdall on a pseudo-terminal: (pid, master fd, the text so far getter)."""
    pid, master = pty.fork()
    if pid == 0:
        os.chdir(WORK)
        os.execve(str(HEIMDALL), [str(HEIMDALL), *map(str, args)], {**environment, "TERM": "xterm"})   # rich draws its live view
    seen = []

    def read(wait=0.2) -> str:
        while select.select([master], [], [], wait)[0]:
            try:
                data = os.read(master, 65536)
            except OSError:
                break
            if not data:
                break
            seen.append(data.decode("utf-8", "replace"))
            wait = 0.05
        return "".join(seen)
    return pid, master, read


def test_d_leaves_a_live_run_running(where):
    scratch, environment = where
    pid, master, read = at_a_terminal(environment, "run", config_of(scratch, 30))
    entry = wait_until(lambda: entries(scratch) and entries(scratch)[0])
    wait_until(lambda: "leave it running" in read())
    os.write(master, b"d")
    _, status = os.waitpid(pid, 0)
    assert os.waitstatus_to_exitcode(status) == 0 and "left running" in read()
    os.close(master)
    worker = entries(scratch)[0]["pid"]
    os.kill(worker, 0)                                            # it goes on
    assert heimdall(environment, "runs", "-s", f"pid:{worker}").returncode == 0


def test_ctrl_c_at_a_live_run_leaves_it_running(where):
    scratch, environment = where
    pid, master, read = at_a_terminal(environment, "run", config_of(scratch, 30))
    wait_until(lambda: "leave it running" in read())
    os.write(master, b"\x03")                                     # the line discipline: SIGINT to the client
    _, status = os.waitpid(pid, 0)
    assert os.waitstatus_to_exitcode(status) == 0 and "left running" in read()
    os.close(master)
    worker = entries(scratch)[0]["pid"]
    os.kill(worker, 0)                                            # it goes on
    assert heimdall(environment, "runs", "-s", f"pid:{worker}").returncode == 0


def test_s_at_a_live_run_stops_its_worker(where):
    scratch, environment = where
    pid, master, read = at_a_terminal(environment, "run", config_of(scratch, 30))
    wait_until(lambda: "s: stop it" in read())
    os.write(master, b"s")
    _, status = os.waitpid(pid, 0)
    read()
    os.close(master)
    assert os.waitstatus_to_exitcode(status) == 6
    (entry,) = entries(scratch)
    assert entry["code"] == 6 and entry["verdict"] == "stopped"


def named(scratch: Path, name: str, sleep: float, fails=(0, 0)) -> Path:
    """config_of under another name, with a script of its own: its points are its own Run's, its binary its own."""
    config = config_of(scratch, sleep, fails)
    script = scratch / f"{name}.py"
    script.write_text(SLEEPY, encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    text = config.read_text(encoding="utf-8").replace('name          = "det"', f'name          = "{name}"')
    other = scratch / f"{name}.toml"
    other.write_text(text.replace(str(scratch / "sleepy.py"), str(script)), encoding="utf-8")
    return other


def test_a_queued_run_runs_what_was_queued_and_a_changed_input_fails_its_point(where):
    """Execution from the Run's config/: a queued run's config edited after it was queued runs as queued; a binary
    changed after configuration fails its points before they run, cause changed, named."""
    scratch, environment = where
    first = heimdall(environment, "run", named(scratch, "head", 6, fails=(0,)), "--detach")
    assert first.returncode == 0, first.stdout + first.stderr
    (head,) = entries(scratch)
    edited, rebuilt = named(scratch, "edited", 0), named(scratch, "rebuilt", 0)
    for config in (edited, rebuilt):
        done = heimdall(environment, "run", config, "--queued-to", head["id"])
        assert done.returncode == 0 and " queued behind " in done.stdout, done.stdout + done.stderr
    edited.write_text(edited.read_text(encoding="utf-8").replace("values = [0, 0]", "values = [1, 1]"), encoding="utf-8")
    script = scratch / "rebuilt.py"
    script.write_text(SLEEPY + "# rebuilt\n", encoding="utf-8")          # a scratch binary, its sha256 another
    by_name = lambda: {Path(e["config"]).stem: e for e in entries(scratch)}
    wait_until(lambda: all("finished" in e for e in by_name().values()), timeout=120)
    got = by_name()
    assert (got["edited"]["code"], got["edited"]["counts"]["done"]) == (0, 2), got["edited"]   # the values queued
    assert got["rebuilt"]["code"] == 1 and got["rebuilt"]["counts"]["done"] == 0
    log = Path(got["rebuilt"]["log"]).read_text(encoding="utf-8")
    assert "inputs changed since configuration" in log, log
    attempts = [json.loads(line) for path in (scratch / "records").glob("Demo/rebuilt/*/points/*/attempts.jsonl")
                for line in path.read_text(encoding="utf-8").splitlines()]
    assert attempts and {a["cause"] for a in attempts} == {"changed"}


def test_cancel_then_priority_refuses_the_priority_and_the_cancelled_job_never_runs(where):
    """V441 (review E's D1): a --priority ask written while a waiter's cancel is pending is refused, so the cancel is
    not lost and the cancelled job leaves unrun. The waiter is stopped (SIGSTOP) while the asks are written, so its
    poll cannot apply the cancel first: the window review E hit by chance is held open."""
    scratch, environment = where
    assert heimdall(environment, "run", named(scratch, "head", 8, fails=(0,)), "--detach").returncode == 0
    (head,) = entries(scratch)
    done = heimdall(environment, "run", named(scratch, "x", 0), "--queued-to", head["id"])
    assert done.returncode == 0, done.stdout + done.stderr
    x = next(e for e in entries(scratch) if e["id"] != head["id"])
    worker = wait_until(lambda: (got := next(e for e in entries(scratch) if e["id"] == x["id"]))["pid"] != head["pid"]
                        and got.get("queued") and got["pid"])
    os.kill(worker, signal.SIGSTOP)
    try:
        cancelled = heimdall(environment, "runs", "--cancel", "id:" + x["id"])
        assert cancelled.returncode == 0 and "leaves its queue unrun" in cancelled.stdout, cancelled.stdout + cancelled.stderr
        refused = heimdall(environment, "run", named(scratch, "y", 0), "--queued-to", head["id"], "--priority")
    finally:
        os.kill(worker, signal.SIGCONT)
    assert refused.returncode == 2 and "still taking an ask" in refused.stderr, refused.stdout + refused.stderr
    assert not any(Path(e["config"]).stem == "y" for e in entries(scratch))             # nothing configured
    got = wait_until(lambda: next((e for e in entries(scratch) if e["id"] == x["id"] and "finished" in e), None),
                     timeout=60)
    assert got["verdict"] == "cancelled" and got.get("left_queue") and got.get("counts", {}).get("done", 0) == 0, got
    assert "queue: now behind" not in Path(got["log"]).read_text(encoding="utf-8")         # never moved behind Y


def test_resume_queue_relaunches_a_lost_queued_run_from_what_was_configured(where):
    """A queued run lost before its turn (its worker and the one it waited for killed) is relaunched from its Run's
    config/: its config edited meanwhile does not reach it."""
    scratch, environment = where
    assert heimdall(environment, "run", named(scratch, "head", 4, fails=(0,)), "--detach").returncode == 0
    (head,) = entries(scratch)
    edited = named(scratch, "edited", 0)
    done = heimdall(environment, "run", edited, "--queued-to", head["id"])
    assert done.returncode == 0, done.stdout + done.stderr
    waiting = next(e for e in entries(scratch) if e["id"] != head["id"])
    wait_until(lambda: next(e for e in entries(scratch) if e["id"] == waiting["id"])["pid"] != head["pid"])
    for entry in entries(scratch):                                  # a reboot: every worker gone, no entry finished
        try:
            os.killpg(entry["pid"], signal.SIGKILL)
        except ProcessLookupError:
            pass
    subprocess.run(["pkill", "-KILL", "-f", str(scratch / "head.py")], capture_output=True)
    edited.write_text(edited.read_text(encoding="utf-8").replace("values = [0, 0]", "values = [1, 1]"), encoding="utf-8")
    wait_until(lambda: "lost" in heimdall(environment, "runs", "--plain", "--state", "lost").stdout)
    done = heimdall(environment, "runs", "--resume-queue", "id:" + waiting["id"][-4:])
    assert done.returncode == 0 and "requeued" in done.stdout and "no config/ recorded" not in done.stdout, \
        done.stdout + done.stderr
    new = next(e for e in entries(scratch) if e["id"] == waiting["id"])["resumed_by"]     # the id it was relaunched as
    assert new in done.stdout
    relaunched = wait_until(lambda: next((e for e in entries(scratch) if e["id"] == new and "finished" in e), None),
                            timeout=120)
    assert (relaunched["code"], relaunched["counts"]["done"]) == (0, 2), relaunched           # the values configured
    log = Path(relaunched["log"]).read_text(encoding="utf-8")
    assert "queue: queued behind " in log and "executing what was configured" in log           # its turn waited for


# ── heimdall plot as a job ────────────────────────────────────────────────────────────────────────────

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runner"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers import parse, raw  # noqa: E402
from test_plot_stage import BUILT, LEGACY, completed  # noqa: E402

needs_built = pytest.mark.skipif(not BUILT, reason="heimdall utils build --framework")


@pytest.fixture
def drawable(where):
    """A Run whose points are complete (test_plot_stage's legacy mini YODAs) and whose plot document is written, nothing
    drawn: (scratch, the environment with this process's roots, which the Run is under, its <A>/<E>/<R>)."""
    from runner import tools_point
    scratch, environment = where
    data = raw(errand__name="plotjob", errand__cfgs__one__sweeps=["lepton", "pdf"], errand__cfgs__one__plot_points=["lepton"],
               quantities__lepton={"key": {"pythia": "Beams:idB"}, "values": [11, -11], "tags": ["em", "ep"]},
               quantities__pdf__labels=["MSTW 2008 LO", "NNPDF 2.3 LO"],
               plot={"output": {"formats": ["png"], "dpi": 100}, "ratio": {"show": True},
                     "curves": {"min_entries": 10}, "axes": {"range_pad": 1},
                     "data": {"file": str(LEGACY / "ydmrg" / "photo_eic_data.yoda"), "legend": "legacy",
                              "map": {"d01-x01-y01": "/REF/photo_eic/d01-x01-y01"}}})
    errand = parse(data, scratch)
    configuration = errand.pick(None)
    plans = completed(errand, configuration)
    assert staged(errand, configuration, plans, lambda line: None, names=()) == 0
    roots = {k: os.environ[k] for k in ("HEIMDALL_RESULTS", "HEIMDALL_RECORDS", "HEIMDALL_CACHE", "HEIMDALL_REPORTS")
             if k in os.environ}
    return scratch, {**environment, **roots}, tools_point.run_dir(errand, configuration).as_posix()


def ended(scratch: Path, run_id: str, timeout=180.0) -> dict:
    return wait_until(lambda: next((e for e in entries(scratch) if e["id"] == run_id and "finished" in e), None), timeout)


@needs_built
def test_a_detached_drawing_is_a_plot_job_watched_to_its_end_and_drawn_again(drawable):
    """`heimdall plot RUN --detach` returns once its entry has begun: a plot job, `plotting`, followed by `heimdall
    watch` to its blocks (its section `drawing`, round 44 P0.4), `done` in its entry; out of the history lists unless
    --plots; `--resume` refused; `--again` draws it again."""
    scratch, environment, address = drawable
    started = time.monotonic()
    done = heimdall(environment, "plot", address, "--detach")
    assert done.returncode == 0 and f"drawing in the background: {address} (pid " in done.stdout, done.stdout + done.stderr
    (entry,) = entries(scratch)
    assert (entry["kind"], entry["stage"], entry["config"]) == ("plot", "plotting", address) and entry["argv"][0] == "plot"
    watched = heimdall(environment, "runs", "-w", f"pid:{entry['pid']}", "--plain", timeout=180)
    assert watched.returncode == 0 and f"── drawing · {address} ── ok" in watched.stdout, watched.stdout + watched.stderr
    entry = ended(scratch, entry["id"])
    took = time.monotonic() - started
    assert (entry["code"], entry["verdict"], entry["stage"], entry["step"]) == (0, "done", None, None), entry
    log = Path(entry["log"]).read_text(encoding="utf-8")
    assert f"── drawing · {address} ── ok" in log and "plot (mpl): 34 of 34 page(s) drawn" in log, log
    assert entry["id"] not in heimdall(environment, "runs", "--5").stdout
    assert entry["id"] in heimdall(environment, "runs", "--5", "--plots").stdout
    refused = heimdall(environment, "runs", "--resume", entry["id"])
    assert refused.returncode == 2 and f"a drawing has nothing to resume: heimdall runs --again {entry['id']}" in refused.stderr
    again = heimdall(environment, "runs", "--again", entry["id"])
    assert again.returncode == 0 and f"running again {entry['id']}: heimdall plot {address}" in again.stdout, \
        again.stdout + again.stderr
    (second,) = [e for e in entries(scratch) if e["id"] != entry["id"]]
    assert ended(scratch, second["id"])["code"] == 0 and second["kind"] == "plot"
    print(f"the drawing, detached and watched: {took:.1f} s")


@needs_built
def test_a_stopped_plot_job_names_what_it_left_half_drawn_and_a_refused_one_starts_no_worker(drawable):
    """A plot job stopped (heimdall runs -s) ends `stopped`, its log naming the command that draws it again, its sets'
    folders named when it had cleared them; a drawing its configuration refuses starts no worker and writes no entry."""
    scratch, environment, address = drawable
    refused = heimdall(environment, "plot", address, "--detach", "--sets", "nosuch")
    assert refused.returncode == 2 and not entries(scratch), refused.stdout + refused.stderr
    assert heimdall(environment, "plot", address, "--detach").returncode == 0
    (entry,) = entries(scratch)
    wait_until(lambda: (entries(scratch)[0].get("step") or {}).get("name") == "draw", timeout=60)   # the pool draws (W2)
    done = heimdall(environment, "runs", "-s", f"pid:{entry['pid']}")
    assert done.returncode == 0, done.stdout + done.stderr
    entry = ended(scratch, entry["id"])
    assert (entry["code"], entry["verdict"], entry["stage"]) == (6, "stopped", None), entry
    log = Path(entry["log"]).read_text(encoding="utf-8")
    assert f"heimdall plot {address} draws them again" in log and "half drawn, their folders cleared: " in log, log


@needs_built
def test_p_at_a_live_drawing_pauses_nothing_and_says_so(drawable):
    """On a terminal `heimdall plot` is a job followed here: `p` says a drawing has nothing to resume; it ends 0. The
    `p` is typed at once and waits in the terminal for the follower's first read: the drawing (the engine's numbers,
    matplotlib drawing only) can end within half a second of its view, before a key typed on seeing it."""
    scratch, environment, address = drawable
    pid, master, read = at_a_terminal(environment, "plot", address)
    os.write(master, b"p")
    wait_until(lambda: "leave it drawing" in read(), timeout=60)
    wait_until(lambda: "a drawing has nothing to resume" in read(), timeout=30)
    exited = []

    def gone() -> bool:                                           # read all along: its live view fills the pty
        read(0.05)
        child, status = os.waitpid(pid, os.WNOHANG)
        if child:
            exited.append(status)
        return bool(child)
    wait_until(gone, timeout=180)
    status = exited[0]
    os.close(master)
    assert os.waitstatus_to_exitcode(status) == 0
    (entry,) = entries(scratch)
    assert (entry["kind"], entry["code"]) == ("plot", 0)
