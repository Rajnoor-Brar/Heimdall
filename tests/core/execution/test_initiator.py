"""The initiator, steps 1–6 (round 61 P3c; design 01 § The initiator, 02 § The tree, § attempts.jsonl): a launch writes
the Run's `configs/`, `live/work.db`, its attempt's folder and `begin` line, and on Slurm its keys; any one of the three
signs of a live launch refuses it; a launch killed between any two steps leaves no half-written Run; a second launch adds
to `work.db` and keeps its history."""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import socket
import stat
import subprocess
from pathlib import Path

import msgspec
import pytest

from core.execution import initiator, workdb
from core.primitives import paths
from core.primitives.errors import HeimdallError
from core.tools.request import RunRequest
from helpers import trees  # noqa: F401  (a fixture)

pytestmark = pytest.mark.usefixtures("trees")          # records/, results/ and .cache/ in scratch

SHARDED = ("Demo/seed_sweep", "default")
BEGIN = {"format", "kind", "attempt", "at", "scheduler", "argv", "intensity", "packaging", "id_widths", "heimdall",
         "work", "host", "user", "tasks", "configs_sha256"}


class Killed(Exception):
    pass


def _launch(scheduler: str = "direct", **kw) -> initiator.Run:
    paths.forget_work()
    config, key = SHARDED
    kw.setdefault("sleep", lambda seconds: None)
    if scheduler == "slurm":                            # a Slurm launch needs its jobs' time (round 63 P7a)
        kw["slurm"] = {"time": "01:00:00", **kw.get("slurm", {})}
    return initiator.initiate(RunRequest(config=config, configuration=key), key, argv=["run", config, key],
                              scheduler=scheduler, **kw)


@pytest.fixture
def no_squeue(monkeypatch):
    """The stack's PATH without any folder holding a squeue: a direct site."""
    kept = [d for d in os.environ["PATH"].split(os.pathsep) if not (Path(d) / "squeue").exists()]
    monkeypatch.setenv("PATH", os.pathsep.join(kept))


def _squeue(monkeypatch, scratch, body: str) -> None:
    """A fake `squeue` first on PATH, running `body` (a shell script's lines)."""
    folder = scratch / "bin"
    folder.mkdir(exist_ok=True)
    (folder / "squeue").write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    (folder / "squeue").chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")


def _db(run: initiator.Run):
    return workdb.read_only(run.record / "live" / "work.db")


def _begins(run: initiator.Run) -> list[dict]:
    lines = (run.record / "logs" / "attempts.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if json.loads(line)["kind"] == "begin"]


def _leftovers(record) -> list[str]:
    return sorted(str(p.relative_to(record)) for p in record.rglob("*")
                  if p.name.endswith((".new", ".tmp")) or ".new." in p.name or ".old." in p.name)


def test_a_launch_writes_the_run(work_built, no_squeue):
    run = _launch()
    assert (run.record / "configs" / "baseline.toml").is_file()
    assert not _leftovers(run.record)
    conn = _db(run)
    meta = workdb.meta(conn)
    assert meta["run"] == run.uuid and meta["aer"] == run.aer
    assert json.loads(meta["id_widths"])["foreman"] == 2
    assert json.loads(meta["id_widths"])["worker"] >= 2
    assert conn.execute("SELECT count(*) FROM tasks").fetchone()[0] == len(run.tasks) > 0
    assert conn.execute("SELECT launch, scheduler FROM launches").fetchall() == [(1, "direct")]
    names = {name for (name,) in conn.execute("SELECT name FROM tasks")}
    assert any(name.endswith("/merge") for name in names)
    assert (run.record / "logs" / "001").is_dir()
    begin, = _begins(run)
    assert set(begin) == BEGIN and begin["attempt"] == 1 and begin["tasks"]["enqueued"] == len(run.tasks)
    assert not (run.record / "run" / "keys").exists()


def test_a_slurm_launch_writes_its_keys_and_widths(work_built, monkeypatch, scratch):
    _squeue(monkeypatch, scratch, "exit 0")
    largest = max(8, os.cpu_count() or 1)               # threads = 0: a shard takes every core (round 63 Q2 a)
    run = _launch("slurm", slurm={"sizes": [largest, 4], "max_jobs": 120})
    keys = run.record / "run" / "keys"
    assert sorted(p.name for p in keys.iterdir()) == ["client.key", "client.key_secret", "server.key", "server.key_secret"]
    for key in keys.iterdir():
        assert stat.S_IMODE(key.stat().st_mode) == 0o600
    assert json.loads(workdb.meta(_db(run))["id_widths"])["foreman"] == 3        # 1 + 120 foremen: three digits


def test_id_widths():
    assert initiator.id_widths(None, [1, 2], workers=12) == {"foreman": 2, "worker": 2}
    assert initiator.id_widths(None, [1], workers=128) == {"foreman": 2, "worker": 3}
    assert initiator.id_widths({"sizes": [64], "max_jobs": 4}, [1, 4], workers=42) == {"foreman": 2, "worker": 2}
    assert initiator.id_widths({"sizes": [128], "max_jobs": {"128": 200}}, [1], workers=128) == {"foreman": 3, "worker": 3}
    assert initiator.id_widths({"cpus": 4}, [2] * 7, workers=2) == {"foreman": 2, "worker": 2}   # no cap: the tasks


# ── the three signs of a live launch (R1) ────────────────────────────────────────────────────────────────

def _state(live, seq: int) -> None:
    (live / "overseer.state").write_bytes(msgspec.msgpack.encode({"format": 1, "seq": seq}))


def test_an_overseer_whose_state_moves_refuses_a_launch(work_built, no_squeue):
    first = _launch()
    live = first.record / "live"
    (live / "endpoint").write_text('format = 1\nseq = 1\n', encoding="utf-8")
    _state(live, 7)
    before = (live / "work.db").read_bytes()
    with pytest.raises(HeimdallError, match="still live"):
        _launch(sleep=lambda seconds: _state(live, 8))
    assert (live / "work.db").read_bytes() == before
    again = _launch()                                          # a state that stays still is an overseer gone
    assert again.attempt == 2


def _left_live(run: initiator.Run, overseer: dict) -> None:
    """A Run whose overseer was killed: its endpoint and state still there, its `submitted` line naming it."""
    (run.record / "live" / "endpoint").write_text('format = 1\nseq = 1\n', encoding="utf-8")
    _state(run.record / "live", 7)
    with open(run.record / "logs" / "attempts.jsonl", "a", encoding="utf-8") as file:
        file.write(json.dumps({"format": 1, "kind": "submitted", "attempt": run.attempt, "at": "x",
                               "overseer": overseer}) + "\n")


def _waits(**kw) -> tuple[list, list]:
    """What a launch slept and said."""
    slept, said = [], []
    _launch(sleep=slept.append, say=said.append, lost_after=60.0, **kw)
    return slept, said


def test_a_launch_waits_for_no_overseer_slurm_has_no_job_of(work_built, monkeypatch, scratch):
    _squeue(monkeypatch, scratch, "exit 0")
    _left_live(_launch("slurm"), {"job": "4812345", "host": "elsewhere"})
    assert _waits(scheduler="slurm") == ([], [])


def test_a_launch_waits_for_no_overseer_whose_process_is_gone_here(work_built, no_squeue):
    gone = subprocess.Popen(["true"])
    gone.wait()
    _left_live(_launch(), {"pid": gone.pid, "host": socket.gethostname()})
    assert _waits() == ([], [])


@pytest.mark.parametrize("overseer", [{"pid": 1, "host": "another"}, {"pid": os.getpid(), "host": socket.gethostname()},
                                      {"job": "4812345", "host": "another"}])
def test_a_launch_that_cannot_tell_says_that_it_waits(work_built, no_squeue, overseer):
    """On another host, still a process here, or a job no `squeue` here can speak of."""
    _left_live(_launch(), overseer)
    slept, (line,) = _waits()
    assert slept == [60.0] and "60 s" in line and "overseer" in line


def test_a_job_slurm_lists_refuses_a_launch(work_built, monkeypatch, scratch):
    _squeue(monkeypatch, scratch, "exit 0")
    first = _launch()
    _squeue(monkeypatch, scratch, f'[ "$3" = "heimdall-{first.uuid[:8]}" ] && echo 4812345')
    with pytest.raises(HeimdallError, match="still live"):
        _launch()
    _squeue(monkeypatch, scratch, "echo 'slurm_load_jobs error: timed out' >&2; exit 1")
    with pytest.raises(HeimdallError, match="squeue"):              # Slurm unreadable: the guard fails closed
        _launch()


def test_a_held_overseer_lock_refuses_a_launch(work_built, no_squeue):
    first = _launch()
    fd = os.open(first.record / "live" / "overseer.lock", os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(HeimdallError, match="still live"):
            _launch()
    finally:
        os.close(fd)
    assert _launch().attempt == 2


def test_a_launch_refused_as_live_leaves_configs_whole(work_built, no_squeue):
    """Round 61's review, R2: the live check comes before anything is written, so the live launch's inputs stay."""
    first = _launch()
    configs = first.record / "configs"
    (configs / "planted").write_text("kept\n", encoding="utf-8")
    inode = configs.stat().st_ino
    fd = os.open(first.record / "live" / "overseer.lock", os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(HeimdallError, match="still live"):
            _launch()
    finally:
        os.close(fd)
    assert configs.stat().st_ino == inode and (configs / "planted").read_text(encoding="utf-8") == "kept\n"
    assert not _leftovers(first.record)


def test_a_launch_begun_between_the_checks_refuses(work_built, no_squeue):
    """Step 4 checks again: an overseer that wrote its endpoint after step 1's check refuses the launch."""
    first = _launch()
    live = first.record / "live"
    before = (live / "work.db").read_bytes()

    def hook(reached: str) -> None:
        if reached == "graph":
            (live / "endpoint").write_text("format = 1\nseq = 1\n", encoding="utf-8")
            _state(live, 1)

    with pytest.raises(HeimdallError, match="still live"):
        _launch(hook=hook)
    assert (live / "work.db").read_bytes() == before


# ── killed between steps; launched again ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("step", initiator.STEPS)
def test_a_launch_killed_after_each_step_leaves_no_half_written_run(work_built, monkeypatch, scratch, step):
    _squeue(monkeypatch, scratch, "exit 0")
    first = _launch("slurm")
    db = first.record / "live" / "work.db"
    before = db.read_bytes()

    def hook(reached: str) -> None:
        if reached == step:
            raise Killed(step)

    with pytest.raises(Killed):
        _launch("slurm", hook=hook)
    assert not _leftovers(first.record)
    assert (first.record / "configs" / "baseline.toml").is_file()
    wrote_db = initiator.STEPS.index(step) >= initiator.STEPS.index("workdb")
    assert (db.read_bytes() == before) != wrote_db
    launches = _db(first).execute("SELECT count(*) FROM launches").fetchone()[0]
    assert launches == (2 if wrote_db else 1)
    begun = initiator.STEPS.index(step) >= initiator.STEPS.index("attempt")
    assert len(_begins(first)) == (2 if begun else 1)
    after = _launch("slurm")
    assert after.attempt == launches + 1 and after.tasks == first.tasks


def test_a_first_launch_killed_before_work_db_leaves_no_run(work_built, no_squeue):
    def hook(reached: str) -> None:
        if reached == "graph":
            raise Killed(reached)

    with pytest.raises(Killed):
        _launch(hook=hook)
    records = paths.records_root()
    assert not list(records.rglob("work.db*")) and not list(records.rglob("attempts.jsonl"))
    assert not [p for p in records.rglob("*") if p.name.endswith((".new", ".tmp"))]


def test_a_second_launch_adds_and_keeps_the_history(work_built, no_squeue):
    first = _launch()
    conn = workdb.open_db(first.record / "live" / "work.db")
    task = next(iter(first.tasks.values()))
    conn.execute("INSERT INTO tries(task, fence, launch, holder, host, began, ended, verdict) "
                 "VALUES (?, 1, 1, 'w_00_001', 'h', 1, 2, 'failed')", (task,))
    conn.execute("UPDATE launches SET ended = 3, verdict = 'failed' WHERE launch = 1")
    conn.execute("PRAGMA journal_mode=DELETE")
    conn.close()
    second = _launch()
    assert second.uuid == first.uuid and second.attempt == 2 and second.tasks == first.tasks
    db = _db(second)
    assert db.execute("SELECT task, verdict FROM tries").fetchall() == [(task, "failed")]
    assert db.execute("SELECT launch, verdict FROM launches").fetchall() == [(1, "failed"), (2, None)]
    assert db.execute("SELECT count(*) FROM tasks WHERE launch = 2").fetchone()[0] == len(second.tasks)
    assert [b["attempt"] for b in _begins(second)] == [1, 2]


def test_a_launch_whose_overseer_dies_before_its_endpoint_is_closed_lost_by_the_next(work_built, no_squeue):
    import sys
    first = _launch()
    process = initiator.start(first, command=[sys.executable, "-c", "raise SystemExit(9)"])   # dead at once
    said: list[str] = []
    assert initiator.follow(first, process, wait=True, say=said.append, every=0.05) == "lost"
    assert said[-1].endswith("attempt 1 ended lost")
    assert not (first.record / "live" / "endpoint").exists()
    lines = initiator.attempts(first.record / "logs" / initiator.ATTEMPTS)
    assert [(line["kind"], line["attempt"]) for line in lines] == [("begin", 1), ("submitted", 1)]
    assert lines[1]["overseer"]["pid"] == process.pid
    second = _launch()
    lines = initiator.attempts(second.record / "logs" / initiator.ATTEMPTS)
    assert [(line["kind"], line["attempt"]) for line in lines] == [("begin", 1), ("submitted", 1), ("end", 1),
                                                                  ("begin", 2)]
    assert (lines[2]["verdict"], lines[2]["by"]) == ("lost", "initiator")
    assert _db(second).execute("SELECT launch, verdict FROM launches").fetchall() == [(1, "lost"), (2, None)]


def test_what_was_asked_of_a_killed_attempt_is_not_the_next_ones(work_built, no_squeue):
    """`runs -s`, then `runs -ss`, whose scancel took the overseer before it read either."""
    from core.execution import asks
    first = _launch()
    asks.write(first.record, "stop")
    asks.write(first.record, "kill")
    second = _launch()
    assert second.attempt == 2 and asks.waiting(second.record) == []
    assert len(list((second.record / "logs" / "001" / "asks.left").glob("*.ask"))) == 2
    asks.write(second.record, "stop")                  # its own, before its overseer began
    assert [a.verb for a in asks.waiting(second.record)] == ["stop"]


def test_a_new_launch_releases_what_the_last_ones_workers_held(work_built, no_squeue):
    first = _launch()
    conn = workdb.open_db(first.record / "live" / "work.db")
    task, fence = conn.execute("SELECT task, fence FROM tasks WHERE state = 'ready' ORDER BY task").fetchone()
    workdb.transition(conn, task, "leased", fence, holder="w_00_01", lease_until=10**15, now=1)
    conn.execute("INSERT INTO tries(task, fence, launch, holder, host, began) VALUES (?, ?, 1, 'w_00_01', 'h', 1)",
                 (task, fence + 1))
    workdb.transition(conn, task, "running", fence + 1)
    conn.execute("PRAGMA journal_mode=DELETE")
    conn.close()
    second = _launch()
    db = _db(second)
    assert db.execute("SELECT holder FROM tasks WHERE task = ?", (task,)).fetchone() == (None,)
    assert db.execute("SELECT verdict, cause FROM tries WHERE task = ?", (task,)).fetchall() == [("requeued", "lost")]


def test_fewer_shards_than_a_point_has_done_are_refused_before_anything_is_written(work_built, no_squeue):
    """Its shards done would be more than its shards. Three of five done: two of them launch no more, and four do."""
    def again(*tags):
        paths.forget_work()
        points = "cfgs.default.points={pdf = \"all\", replica = [%s]}" % ", ".join(f'"{t}"' for t in tags)
        return initiator.initiate(RunRequest(config=SHARDED[0], configuration=SHARDED[1], overrides=(points,)), SHARDED[1],
                                  argv=["run"], sleep=lambda seconds: None)
    first = _launch()
    db = first.record / "live" / "work.db"
    conn = workdb.open_db(db)
    conn.execute("UPDATE tasks SET state = 'done' WHERE name LIKE 'MSTW08lo/shards/%' AND shard IN ('s1', 's2', 's3')")
    conn.execute("PRAGMA journal_mode=DELETE")
    conn.close()
    before = db.read_bytes(), sorted((p, p.stat().st_mtime_ns) for p in (first.record / "configs").rglob("*"))
    with pytest.raises(HeimdallError, match="MSTW08lo has 3 of its 5 shards done, 1 of which") as refused:
        again("s1", "s2")
    assert "--new-serial" in refused.value.hint and "s3" in refused.value.message
    assert (db.read_bytes(), sorted((p, p.stat().st_mtime_ns) for p in (first.record / "configs").rglob("*"))) == before
    assert again("s1", "s2", "s3", "s4").attempt == 2


def test_a_complete_points_shard_may_be_left_out(work_built, no_squeue, monkeypatch):
    """Nothing of it is made again: s5 done in s1's place, and a launch of four that holds no s5."""
    from types import SimpleNamespace

    first = _launch()
    conn = workdb.open_db(first.record / "live" / "work.db")
    conn.execute("UPDATE tasks SET state = 'done' WHERE name LIKE 'MSTW08lo/shards/%' AND shard != 's1'")
    conn.close()
    plan = SimpleNamespace(point=SimpleNamespace(name="MSTW08lo"),
                           shards=[SimpleNamespace(shard=SimpleNamespace(tag=f"s{i}")) for i in range(1, 5)])
    monkeypatch.setattr(initiator.graphmod, "_tag", lambda shard: shard.shard.tag)
    for stale in (False, True):
        monkeypatch.setattr(initiator.record, "stale", lambda *_, stale=stale: stale)
        with pytest.raises(HeimdallError) if stale else contextlib.nullcontext():
            initiator.refuse_fewer(first.record / "live", SimpleNamespace(every=[plan]), False)
    conn = workdb.open_db(first.record / "live" / "work.db")            # and one made whole before it was split
    conn.execute("DELETE FROM deps")
    conn.execute("DELETE FROM tasks WHERE point = 'MSTW08lo' AND shard IS NOT 's2'")
    conn.execute("UPDATE tasks SET name = 'MSTW08lo', shard = NULL WHERE point = 'MSTW08lo'")
    conn.close()
    with pytest.raises(HeimdallError, match="MSTW08lo was made whole, and this launch makes it of 4 shards"):
        initiator.refuse_fewer(first.record / "live", SimpleNamespace(every=[plan]), False)
