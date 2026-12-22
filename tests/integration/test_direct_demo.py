"""The Demo, direct, end to end (round 62 P6d; design 31 · 01, 02): `framework/bin/heimdall run … --wait` as a user types it,
against today's `heimdall run` of the same.

- `Demo/seed_sweep default` (a point of five shards a PDF) and `Demo/jets single` end `done`: every point's identity
  and seed are today's, its products equal today's (P5b's comparison), and so do its pages and statistics (round 64
  P10s: the stats and plot stages run by default, as today's);
- the overseer `kill -9`ed mid-run, then the same `run` again: nothing complete runs twice, every point ends complete;
- under `--packaging archive` each point's logs are one Parquet, no `.avro` is left, and they read back;
- each launch's staff are gone at its end (its session holds no process), and no rundir is left."""

from __future__ import annotations

import contextlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from conftest import REPO, WORK
from support import LEGACY_HEIMDALL, LEGACY_REPO
from core.execution import initiator, workdb
from core.logging import read as logread
from helpers import trees  # noqa: F401  (a fixture)
from staff import differing, page_differs, pages, products, read_root, read_yoda

pytestmark = [pytest.mark.slow, pytest.mark.usefixtures("trees")]

RUNS = {"beat_min": 0.1, "beat_max": 0.5, "state_every": 0.5, "publish_every": 1.0, "lost_after": 5.0,
        "kill_grace": 2.0}
#: Each Demo, the key that makes its points 2,000 events (seed_sweep's configuration sets its own `events`), and the
#: arguments that keep it short: seed_sweep's first PDF alone, five shards and their merge.
DEMOS = [("Demo/seed_sweep", "default", ("-D", "cfgs.default.events=2000", "--points", "MSTW08lo")),
         ("Demo/jets", "single", ("-D", "errand.events=2000"))]
_today: dict[tuple, Path] = {}


@pytest.fixture(autouse=True)
def no_staff_left(scratch):
    """A failed test's launches stopped after it: their overseers' sessions killed (the staff are detached)."""
    yield
    for path in (scratch / "records").rglob("attempts.jsonl") if (scratch / "records").is_dir() else []:
        for line in initiator.attempts(path):
            if line["kind"] == "submitted":
                subprocess.run(["pkill", "-KILL", "-s", str(line["overseer"]["pid"])], capture_output=True)


def heimdall3(*args: str, events: tuple[str, ...], wait: bool = True, timeout: float = 900) -> subprocess.CompletedProcess | subprocess.Popen:
    argv = [str(REPO / "framework" / "bin" / "heimdall"), *args, *events, "--runs", json.dumps(RUNS)]
    env = dict(os.environ, PY3=sys.executable)
    if not wait:
        return subprocess.Popen(argv, cwd=WORK, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                encoding="utf-8", errors="replace")
    done = subprocess.run(argv, cwd=WORK, env=env, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)
    return done


def today_of(config: str, key: str, events: tuple[str, ...], tmp_path_factory) -> Path:
    """Today's `heimdall run` of the same, once a session, into its own scratch."""
    if (config, key, events) not in _today:                     # the same errand with other -D keys is another run
        where = tmp_path_factory.mktemp("today")
        env = dict(os.environ, HEIMDALL=str(LEGACY_REPO), HEIMDALL_RECORDS=str(where / "records"), HEIMDALL_CACHE=str(where / "cache"),
                   HEIMDALL_RESULTS=str(where / "results"))
        done = subprocess.run([str(LEGACY_HEIMDALL), "run", config, key, *events,
                               "--plain"], cwd=WORK, env=env, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=900)
        assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
        _today[(config, key, events)] = where
    return _today[(config, key, events)]


def the_record(root: Path, config: str) -> Path:
    """The Run's records folder under `root`'s records/: the one whose live/work.db names `config`'s errand."""
    name = config.split("/")[1]
    found = [p.parent.parent for p in (root / "records").rglob("live/work.db") if f"/{name}/" in str(p)]
    assert len(found) == 1, found
    return found[0]


def identities(root: Path) -> set[tuple[str, int]]:
    """Each point's and shard's (identity, seed), from its provenance.json."""
    out = set()
    for path in (root / "records").rglob("provenance.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        out.add((data["identity"], data["seed"]))
    return out


def completes(records: Path) -> dict[str, int]:
    """Every `.complete` under `records/` (a shard is a library point, `records/<A>/library/<key>/`), by path."""
    return {str(p.relative_to(records)): p.stat().st_mtime_ns for p in records.rglob(".complete")}


def staff_gone(record: Path) -> None:
    """The launches' overseers dead, their sessions empty, no rundir of the Run left."""
    conn = workdb.read_only(record / "live" / "work.db")
    run = workdb.meta(conn)["run"]
    conn.close()
    for line in initiator.attempts(record / "logs" / initiator.ATTEMPTS):
        if line["kind"] == "submitted":
            sid = str(line["overseer"]["pid"])
            left = subprocess.run(["pgrep", "-s", sid], capture_output=True, text=True).stdout.split()
            if left:
                shown = subprocess.run(["ps", "-o", "pid,ppid,stat,etimes,args", "-p", ",".join(left)],
                                       capture_output=True, text=True).stdout
                for pid in left:
                    proc = Path("/proc") / pid
                    with contextlib.suppress(OSError):
                        shown += (f"\n{pid}: {proc.joinpath('cmdline').read_bytes().replace(b'\0', b' ')[-300:]!r}"
                                  f" wchan {proc.joinpath('wchan').read_text()}; threads "
                                  + ", ".join(t.joinpath("wchan").read_text() for t in (proc / "task").iterdir()))
                pytest.fail(f"session {sid} still holds:\n{shown}")
    base = Path(os.environ.get("XDG_RUNTIME_DIR") or os.environ.get("TMPDIR") or "/tmp")
    assert not (base / f"heimdall-{run}").exists()
    assert sorted(p.name for p in (record / "live").iterdir()) == ["work.db"]
    from core.logging import state
    for kept in (record / "logs").glob("*/state/f*.state"):           # each foreman ended before its overseer
        assert state.read(kept, state.ForemanState).state == "ended", kept


@pytest.mark.parametrize("config, key, events", DEMOS)
def test_the_demo_runs_direct_to_todays_products(config, key, events, scratch, tmp_path_factory):
    done = heimdall3("run", config, key, "--wait", events=events)
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    assert " · done · " in done.stdout.rstrip().splitlines()[-1]          # the plain lines' (round 63 P9c)
    today = today_of(config, key, events, tmp_path_factory)
    record = the_record(scratch, config)
    staff_gone(record)
    assert identities(scratch) == identities(today) and identities(scratch)
    ours, theirs = products(scratch / "results"), products(today / "results")
    assert ours.keys() == theirs.keys() and ours
    for product in ours:
        read = read_yoda if product.endswith(".yoda") else read_root
        assert not differing(read(ours[product]), read(theirs[product])), product
    ours, theirs = pages(scratch / "results"), pages(today / "results")            # round 64 P10s: what it drew
    assert ours.keys() == theirs.keys() and any(p.endswith(".png") or p.endswith(".pdf") for p in ours)
    differ = [p for p in ours if page_differs(ours[p], theirs[p], (scratch, today))]
    assert not differ, differ


def test_an_overseer_killed_mid_run_and_the_run_again_reruns_nothing_complete(scratch):
    config, key, events = DEMOS[0]
    first = heimdall3("run", config, key, "--wait", events=events, wait=False)
    record = None
    began = time.monotonic()
    while time.monotonic() - began < 300:                  # some shards complete, the run not ended
        if record is None:
            found = list((scratch / "records").rglob("live/work.db"))
            record = found[0].parent.parent if found else None
        if record is not None and len(completes(scratch / "records")) >= 2:
            break
        assert first.poll() is None, first.stdout.read()
        time.sleep(0.2)
    else:
        pytest.fail("no two shards complete within 300 s")
    pid = next(line["overseer"]["pid"] for line in initiator.attempts(record / "logs" / initiator.ATTEMPTS)
               if line["kind"] == "submitted")
    os.kill(pid, signal.SIGKILL)
    assert first.wait(120) == 1                            # its --wait says the launch was lost
    kept = completes(scratch / "records")
    again = heimdall3("run", config, key, "--wait", events=events)
    assert again.returncode == 0, again.stdout[-3000:] + again.stderr[-3000:]
    now = completes(scratch / "records")
    assert {k: now[k] for k in kept} == kept               # nothing complete ran twice
    conn = workdb.read_only(record / "live" / "work.db")
    assert conn.execute("SELECT count(*) FROM points WHERE state != 'complete' AND point IN "
                        "(SELECT point FROM tasks)").fetchone()[0] == 0
    assert conn.execute("SELECT launch, verdict FROM launches").fetchall() == [(1, "lost"), (2, "done")]
    conn.close()
    staff_gone(record)


def test_archive_packs_each_points_logs_into_one_parquet(scratch):
    config, key, events = DEMOS[1]
    done = heimdall3("run", config, key, "--packaging", "archive", "--intensity", "5", "--wait", events=events)   # records to pack
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    record = the_record(scratch, config)
    points = record / "logs" / "001" / "points"
    assert not list(points.rglob("*.avro"))
    packed = sorted(points.glob("*.parquet"))
    conn = workdb.read_only(record / "live" / "work.db")
    names = [p for (p,) in conn.execute("SELECT point FROM points ORDER BY point")]
    conn.close()
    assert [p.stem for p in packed] == names
    for path in packed:
        assert logread.read(path).records
    staff_gone(record)
