"""The watcher's recorded `.state` fixtures (round 63 P9a), written by the staff: an overseer over a synthetic
`work.db` (round 62's seam) writes `overseer.state` by its own `snapshot`; a foreman's file is its `ForemanState` as a
foreman writes it. Three Runs:

- `direct`: f00 with two workers, one running a tool with a total and one with none (a spinner), a worker's RSS
  unfilled (0), one point left out by `--points`;
- `slurm_lost`: a Slurm launch whose `f02` is lost, its foreman file unmoved;
- `finished`: no `live/endpoint` and no live `.state`, the last view in `logs/001/state/` and the `end` line.

`HEIMDALL_WRITE_FIXTURES=1 pytest tests3/core/watcher` writes them into `fixtures/`, kept, and read by a person
before they are committed; every other run reads them."""

from __future__ import annotations

import json
import os
import shutil
from unittest import mock
from pathlib import Path

import zmq.asyncio

from core.execution import workdb
from core.execution.overseer import Overseer
from core.logging import state as statemod
from core.logging.progress import Fraction
from core.logging.rate import Eta, Rate
from graphs import made, point, task

FIXTURES = Path(__file__).parent / "fixtures"
CASES = ("direct", "slurm_lost", "finished")
T0 = 1_800_000_000_000


def _overseer_state(record: Path, plant) -> None:
    """`live/overseer.state` from the overseer's own snapshot of the planted `work.db`."""
    conn = made(record, [task("pa"), task("pb"), task("pc")], [point("pa"), point("pb"), point("pc"), point("pz")])
    plant(conn)
    conn.close()
    ctx = zmq.asyncio.Context()
    with mock.patch("socket.gethostname", return_value="login1"), \
            mock.patch.dict(os.environ, {"SLURM_JOB_ID": "5000"}):           # no machine's name in a fixture
        _write_overseer(record, ctx)
    ctx.term()


def _write_overseer(record: Path, ctx) -> None:
    ov = Overseer(record, 1, desk="inproc://desk", beats="inproc://beats", context=ctx, settings={},
                  workdir=record / "work", complete=lambda spec: None, clock=lambda: T0 + 90_000)
    ov.start()
    ov.write_state()
    ov.close()


def _foreman_state(record: Path, who: str, *, workers: list[statemod.WorkerRow], folder: str = "live") -> None:
    state = statemod.ForemanState(foreman=who, host="node7", pid=4242, cores=4, slots=len(workers), state="working",
                                  totals=statemod.Count(done=3, running=len(workers), total=5),
                                  rate=Rate(value=812.0, method="sum of 2 workers' Bema rates"),
                                  progress=Fraction(value=0.6, method="3 of 5 tasks by events"), workers=workers)
    statemod.StateFile(record / folder / "foremen" / f"{who}.state").write(state)


def _workers() -> list[statemod.WorkerRow]:
    return [
        statemod.WorkerRow(worker="w_00_001", pid=11, rss_mb=0.0, state="compute", task="pa", point="pa", fence=1,
                           elapsed_s=42.0, progress=Fraction(value=0.4, method="2000 of 5000 events (pythia)"),
                           rate=Rate(value=48.0, method="Bema over 30 s"),
                           eta=Eta(seconds=62.0, method="3000 events at 48 ev/s", basis="tail"),
                           tools=[statemod.ToolRow(tag="pythia", state="running", count=2000, total=5000,
                                                   rate=Rate(value=48.0, method="Bema over 30 s"), eta_s=62.0)]),
        statemod.WorkerRow(worker="w_00_002", pid=12, rss_mb=812.5, state="compute", task="pb", point="pb", fence=1,
                           elapsed_s=12.0, progress=Fraction(value=0.0, method="no total: rivet counts no events"),
                           tools=[statemod.ToolRow(tag="rivet", state="running", count=380, total=None)]),
    ]


def _attempts(record: Path, *, end: str | None = None, scheduler: str = "direct") -> None:
    lines = [{"format": 1, "kind": "begin", "attempt": 1, "at": "2027-01-15T10:00:00Z", "scheduler": scheduler}]
    if end:
        lines.append({"format": 1, "kind": "end", "attempt": 1, "at": "2027-01-15T10:20:00Z", "verdict": end,
                      "by": "overseer"})
    (record / "logs").mkdir(parents=True, exist_ok=True)
    (record / "logs" / "attempts.jsonl").write_text("".join(json.dumps(l) + "\n" for l in lines), encoding="utf-8")


def direct(record: Path) -> None:
    def plant(conn):
        conn.execute("DELETE FROM tasks WHERE name = 'pc'")            # pz and pc: no task in this launch
        conn.execute(f"UPDATE tasks SET state = 'running', holder = 'w_00_001', fence = 1, lease_until = {T0 + 120_000} WHERE name = 'pa'")
        conn.execute(f"UPDATE tasks SET state = 'running', holder = 'w_00_002', fence = 1, lease_until = {T0 + 120_000} WHERE name = 'pb'")
        conn.execute("INSERT INTO staff(staff, launch, kind, slots, state, host) VALUES ('f00', 1, 'foreman', 2, 'up', "
                     "'pc7')")
    _overseer_state(record, plant)
    _foreman_state(record, "f00", workers=_workers())
    (record / "live" / "endpoint").write_text('format = 1\ndesk = "ipc:///tmp/x"\n', encoding="utf-8")
    _attempts(record)


def slurm_lost(record: Path) -> None:
    def plant(conn):
        conn.execute("UPDATE launches SET scheduler = 'slurm'")
        workdb.set_meta(conn, workers=json.dumps({"4": 2}))           # what the Submitter reads; it is never tended
        conn.execute(f"UPDATE tasks SET state = 'running', holder = 'w_01_001', fence = 1, lease_until = {T0 + 120_000} WHERE name = 'pa'")
        conn.execute("UPDATE tasks SET state = 'ready', fence = 2 WHERE name = 'pb'")
        conn.execute("INSERT INTO staff(staff, launch, kind, size, slots, state, host, job) VALUES "
                     "('f01', 1, 'foreman', 4, 2, 'up', 'node7', '5001'), "
                     "('f02', 1, 'foreman', 4, 2, 'lost', 'node9', '5002')")
        conn.execute("UPDATE staff SET slurm = 'NODE_FAIL' WHERE staff = 'f02'")
    (record / "run").mkdir(parents=True, exist_ok=True)
    (record / "run" / "slurm.json").write_text("{}", encoding="utf-8")
    _overseer_state(record, plant)
    _foreman_state(record, "f01", workers=_workers()[:1])
    _foreman_state(record, "f02", workers=[])
    (record / "live" / "endpoint").write_text('format = 1\ndesk = "tcp://10.0.0.1:7400"\n', encoding="utf-8")
    _attempts(record, scheduler="slurm")


def finished(record: Path) -> None:
    def plant(conn):
        conn.execute("UPDATE tasks SET state = 'done'")
        conn.execute("UPDATE points SET state = 'complete'")
        conn.execute("INSERT INTO staff(staff, launch, kind, slots, state) VALUES ('f00', 1, 'foreman', 2, 'gone')")
    _overseer_state(record, plant)
    _foreman_state(record, "f00", workers=[])
    kept = record / "logs" / "001" / "state"
    kept.mkdir(parents=True)
    shutil.move(str(record / "live" / "overseer.state"), kept / "overseer.state")
    shutil.move(str(record / "live" / "foremen"), kept / "foremen")
    (record / "live" / "endpoint").unlink(missing_ok=True)
    _attempts(record, end="done")


def write(folder: Path) -> None:
    """Each case's record tree into `folder/<case>/`, but its `work.db`, logs and lock (the watcher reads none)."""
    for case in CASES:
        target = folder / case
        shutil.rmtree(target, ignore_errors=True)
        globals()[case](target)
        for db in target.rglob("work.db*"):
            db.unlink()
        for left in [*target.rglob("*.avro"), *target.rglob("*.lock")]:      # the writing overseer's, never read
            left.unlink()
        shutil.rmtree(target / "work", ignore_errors=True)


def copy(case: str, into: Path) -> Path:
    """A kept fixture copied into a test's scratch (the watcher's tests read, never write, a fixture)."""
    target = into / case
    shutil.copytree(FIXTURES / case, target)
    return target


def plant_task_logs(record: Path, point: str = "pa", attempt: int = 1) -> None:
    """A task's tools' logs in `logs/<attempt>/points/<point>/`, as a worker leaves them (round 64 P0c): a capture's
    `.avro` (two tool lines and a warning) and a tool's plain `.log`. Written by a test into its copy, never kept."""
    from core.logging.stream import Stream
    folder = Path(record) / "logs" / f"{attempt:03d}" / "points" / point
    folder.mkdir(parents=True, exist_ok=True)
    stream = Stream(folder / "pythia.1.avro", staff="w_00_001", level=5)
    stream.log(0, "tool.line", task=point, fence=1, tool="pythia", line=" PYTHIA Process Initialization")
    stream.log(0, "tool.line", task=point, fence=1, tool="pythia", line=" Event 1000 of 2000")
    stream.log(2, "tool.warning", task=point, fence=1, tool="pythia", count=3, line="PDF out of range")
    stream.close()
    (folder / "rivet.1.log").write_text("Rivet.AnalysisHandler: Using analysis ZEUS_2010_I875006\n", encoding="utf-8")
