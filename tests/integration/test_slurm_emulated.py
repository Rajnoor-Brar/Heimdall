"""The Demo on an emulated Slurm, end to end (round 63 P7e; design 31 · 01): `framework/bin/heimdall run … --with slurm
--wait` as a user types it, with `tests/fake_slurm.py`'s `sbatch`, `squeue`, `sacct` and `scancel` first on PATH:
each job a detached process group on this PC, `singleton` honoured.

- `Demo/jets single`, `[slurm] sizes = [2]`, `max_jobs = 2`, ends `done`: an overseer job and two foreman jobs over
  `tcp://127.0.0.1` with Curve; each point's identity and seed are today's, its products equal today's;
- a foreman job killed (`kill -9` of its group) mid-run: its tasks requeued at no try, a replacement submitted, the
  run `done`;
- a second overseer job of the Run waits (`singleton`) until the first has ended, then finds nothing to do;
- every emulated job is gone at the end, no process is left in the test's scratch, and no rundir is left."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

import fake_slurm
from conftest import REPO, WORK
from core.execution import workdb
from helpers import trees  # noqa: F401  (a fixture)
from staff import differing, products, read_root, read_yoda

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_direct_demo import identities, the_record, today_of  # noqa: E402

pytestmark = [pytest.mark.slow, pytest.mark.usefixtures("trees")]

RUNS = {"beat_min": 0.1, "beat_max": 0.5, "state_every": 0.5, "publish_every": 1.0, "lost_after": 5.0,
        "kill_grace": 2.0}
CONFIG, KEY = "Demo/jets", "single"
EVENTS = ("-D", "errand.events=2000", "-D", "errand.threads=1")    # one thread: a point needs 6 cores, sizes = [6]; today's the same
SLURM = ("-D", 'slurm.time="00:30:00"', "-D", "slurm.sizes=[6]", "-D", "slurm.max_jobs=2",
         "-D", 'slurm.advertise="127.0.0.1"')


@pytest.fixture
def slurm(scratch, monkeypatch):
    env = fake_slurm.install(scratch / "slurm")
    state = Path(env["FAKE_SLURM"])
    monkeypatch.setenv("FAKE_SLURM", env["FAKE_SLURM"])            # this process's reads of the jobs' states
    yield env, state
    end = time.monotonic() + 10
    while (left := fake_slurm.held_in(scratch)) and time.monotonic() < end:
        time.sleep(0.2)
    fake_slurm.stop_all(state)
    assert not left, f"processes left in the test's scratch after it ended: {left}"


def heimdall3(env: dict, *args: str, wait: bool = True, timeout: float = 900):
    argv = [str(REPO / "framework" / "bin" / "heimdall"), "run", CONFIG, KEY, *EVENTS, *SLURM, "--with", "slurm", *args,
            "--runs", json.dumps(RUNS)]
    full = dict(os.environ, PY3=sys.executable, **env)
    if not wait:
        return subprocess.Popen(argv, cwd=WORK, env=full, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                encoding="utf-8", errors="replace")
    return subprocess.run(argv, cwd=WORK, env=full, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def kinds(state: Path) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {"overseer": [], "foreman": [], "stage": []}
    for job in fake_slurm.jobs(state):
        script = Path(job["script"]).name
        out["overseer" if script == "overseer.sbatch" else "stage" if script.startswith("stage.") else "foreman"].append(job)
    return out


def all_ended(state: Path, seconds: float = 60) -> None:
    """Every emulated job ended, its group gone (a deadline that names what is left)."""
    end = time.monotonic() + seconds
    while True:
        left = [j["job"] for j in fake_slurm.jobs(state) if fake_slurm.state_of(j["job"])[0] in ("RUNNING", "PENDING")]
        if not left:
            return
        assert time.monotonic() < end, f"jobs still running: {left}"
        time.sleep(0.2)


def rundir_gone(record: Path) -> None:
    conn = workdb.read_only(record / "live" / "work.db")
    run = workdb.meta(conn)["run"]
    conn.close()
    base = Path(os.environ.get("XDG_RUNTIME_DIR") or os.environ.get("TMPDIR") or "/tmp")
    assert not (base / f"heimdall-{run}").exists()


def test_the_demo_on_emulated_slurm_to_todays_products(slurm, scratch, tmp_path_factory):
    env, state = slurm
    done = heimdall3(env, "--wait")
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    assert " · done · " in done.stdout.rstrip().splitlines()[-1]
    jobs = kinds(state)
    assert len(jobs["overseer"]) == 1 and 1 <= len(jobs["foreman"]) <= 2
    record = the_record(scratch, CONFIG)
    endpoint_said = [l for l in (record / "logs").rglob("*.std")]
    assert endpoint_said
    conn = workdb.read_only(record / "live" / "work.db")
    assert {r[0] for r in conn.execute("SELECT kind FROM staff WHERE staff != 'overseer' AND staff != 'f00'")} \
        <= {"foreman", "stage"}
    conn.close()
    today = today_of(CONFIG, KEY, EVENTS, tmp_path_factory)
    assert identities(scratch) == identities(today) and identities(scratch)
    ours, theirs = products(scratch / "results"), products(today / "results")
    assert ours.keys() == theirs.keys() and ours
    for product in ours:
        read = read_yoda if product.endswith(".yoda") else read_root
        assert not differing(read(ours[product]), read(theirs[product])), product
    all_ended(state)
    rundir_gone(record)


def test_a_run_whose_every_sbatch_answer_is_lost_submits_each_job_once(slurm, scratch):
    """Slurm queues each job and answers with an error."""
    env, state = slurm
    (state / "lose").write_text("99", encoding="utf-8")
    done = heimdall3(env, "--wait")
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    jobs = kinds(state)
    whos = [" ".join(j["args"]) for j in jobs["foreman"]]
    assert len(jobs["overseer"]) == 1 and whos and len(whos) == len(set(whos)), whos
    all_ended(state)
    conn = workdb.read_only(the_record(scratch, CONFIG) / "live" / "work.db")
    held = {r[0] for r in conn.execute("SELECT job FROM staff WHERE job IS NOT NULL")}
    conn.close()
    assert {j["job"] for j in jobs["foreman"]} <= held


def test_a_foreman_job_killed_mid_run_is_replaced_and_the_run_ends_done(slurm, scratch):
    env, state = slurm
    first = heimdall3(env, "-D", "errand.events=5000", "--wait", wait=False)
    began, victim = time.monotonic(), None
    while time.monotonic() - began < 300:                   # a foreman job running with a task
        assert first.poll() is None, first.stdout.read()
        running = [j for j in kinds(state)["foreman"] if fake_slurm.state_of(j["job"])[0] == "RUNNING"]
        found = list((scratch / "records").rglob("live/work.db"))
        if running and found:
            conn = workdb.read_only(found[0])
            held = conn.execute("SELECT count(*) FROM tasks WHERE state = 'running' AND holder LIKE 'w_%'"
                                ).fetchone()[0]
            conn.close()
            if held:
                victim = running[0]["job"]
                break
        time.sleep(0.2)
    assert victim, "no foreman job ran a task within 300 s"
    fake_slurm.kill_group(state, victim)
    assert first.wait(900) == 0, first.stdout.read()[-3000:]
    record = the_record(scratch, CONFIG)
    conn = workdb.read_only(record / "live" / "work.db")
    lost = conn.execute("SELECT staff, slurm FROM staff WHERE job = ?", (victim,)).fetchone()
    requeued = conn.execute("SELECT count(*) FROM tries WHERE verdict = 'requeued' AND cause = 'lost'").fetchone()[0]
    tries = conn.execute("SELECT max(tries) FROM tasks").fetchone()[0]
    conn.close()
    assert lost is not None and lost[1] == "NODE_FAIL"
    assert requeued >= 1 and tries == 0                     # requeued at no try
    assert len(kinds(state)["foreman"]) >= 2                # a replacement was submitted
    all_ended(state)
    rundir_gone(record)


def test_a_second_overseer_job_waits_for_the_first_then_finds_nothing_to_do(slurm, scratch):
    env, state = slurm
    first = heimdall3(env, "--wait", wait=False)
    began = time.monotonic()
    while not kinds(state)["overseer"]:
        assert time.monotonic() - began < 120 and first.poll() is None
        time.sleep(0.2)
    record = the_record(scratch, CONFIG)
    full = dict(os.environ, PY3=sys.executable, **env)
    second = subprocess.run(["sbatch", "--parsable", str(record / "run" / "overseer.sbatch")], env=full,
                            capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()
    assert fake_slurm.state_of(second)[0] == "PENDING"      # singleton: it waits
    assert first.wait(900) == 0, first.stdout.read()[-3000:]
    all_ended(state, seconds=300)
    assert fake_slurm.state_of(second)[0] == "COMPLETED"
    conn = workdb.read_only(record / "live" / "work.db")
    assert conn.execute("SELECT count(*) FROM tasks WHERE state != 'done'").fetchone()[0] == 0
    conn.close()
    rundir_gone(record)
