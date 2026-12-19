"""The worker (round 62 P5b; design 31 · 01 § The worker), under a fake foreman: a real ROUTER and PULL on `ipc://` in
the test's scratch, the worker as a process or inline. One fixture point, `Demo/jets` `single` at 2000 events, launched
by round 61's initiator: its products, provenance and counts equal today's `heimdall run` of the same point (run once
a session, as a subprocess); a denied commit writes no `.complete`; a held lock gives `Busy`; a `pack` task runs its
`heimdall stage` and reports its progress; a `Cancel` kills the tools; an identity other than the plan's fails
`changed`."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

import msgspec
import pytest
import zmq
import zmq.asyncio

from conftest import REPO, WORK
from core.execution import initiator, wire, workdb
from core.execution import worker as workermod
from core.logging.stream import Stream
from core.primitives import paths
from core.primitives.spec import TaskSpec, decode_spec
from core.tools import record
from core.tools.request import RunRequest
from helpers import trees  # noqa: F401  (a fixture)

pytestmark = pytest.mark.usefixtures("trees", "work_built")

CONFIG, KEY = "Demo/jets", "single"
SETS = ("errand.events=2000",)
FAST = {"beat_min": 0.05, "beat_max": 0.2, "kill_grace": 2.0}


# ── the launch, and today's run of the same point ──────────────────────────────────────────────────────────

def _launch() -> initiator.Run:
    paths.forget_work()
    return initiator.initiate(RunRequest(config=CONFIG, configuration=KEY, overrides=SETS), KEY,
                              argv=["run", CONFIG, KEY], sleep=lambda seconds: None)


def _spec(run: initiator.Run, stage: str = "points") -> tuple[str, TaskSpec]:
    conn = workdb.read_only(run.record / "live" / "work.db")
    name, blob = conn.execute("SELECT name, spec FROM tasks WHERE stage = ? ORDER BY task", (stage,)).fetchone()
    return name, decode_spec(blob)


@pytest.fixture(scope="session")
def today(tmp_path_factory, work_built) -> Path:
    """Today's `heimdall run` of the point, once a session: the old tree as a subprocess, into its own scratch."""
    where = tmp_path_factory.mktemp("today")
    env = dict(os.environ, HEIMDALL_RECORDS=str(where / "records"), HEIMDALL_CACHE=str(where / "cache"),
               HEIMDALL_RESULTS=str(where / "results"))
    argv = [str(REPO / "framework" / "bin" / "heimdall"), "run", CONFIG, KEY, *(a for s in SETS for a in ("-D", s)),
            "--plain"]
    done = subprocess.run(argv, cwd=WORK, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=1800)
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    return where


# ── a fake foreman ─────────────────────────────────────────────────────────────────────────────────────────

class Foreman:
    """A ROUTER for the worker's desk, a PULL for its beats, on `ipc://` in `folder`."""

    def __init__(self, folder: Path, run: str):
        self.context = zmq.asyncio.Context()
        self.desk_at, self.beats_at = f"ipc://{folder}/desk", f"ipc://{folder}/beats"
        assert len(self.desk_at) < 100, self.desk_at                # ipc paths are short (sun_path)
        self.desk = self.context.socket(zmq.ROUTER)
        self.desk.bind(self.desk_at)
        self.beats = self.context.socket(zmq.PULL)
        self.beats.bind(self.beats_at)
        self.sender = wire.Sender(run, "f01")
        self.heard: list = []
        self.beat_log: list[wire.WorkerBeat] = []

    async def send(self, who: bytes, body) -> None:
        await self.desk.send_multipart([who, self.sender.wrap(body)])

    async def watch_beats(self, until=None) -> None:
        """Beats collected; `until(beat)`: a coroutine run once at the first beat it accepts."""
        while True:
            beat = wire.decode(await self.beats.recv()).body
            self.beat_log.append(beat)
            if until is not None and await until(beat):
                until = None

    async def drive(self, assign: wire.Assign, *, deny: bool = False) -> list:
        """One task given, the rest answered as an overseer would; at the next `Want`, `Quit`. Its requests."""
        given = False
        while True:
            who, data = await self.desk.recv_multipart()
            body = wire.decode(data).body
            self.heard.append(body)
            if isinstance(body, wire.Want):
                if given:
                    await self.send(who, wire.NoWork(retry_after_s=60))
                    await self.send(who, wire.Quit())
                else:
                    await self.send(who, assign)
                    given = True
            elif isinstance(body, wire.Commit):
                await self.send(who, wire.CommitDenied(task=body.task, fence=body.fence, why="stale") if deny
                                else wire.CommitOk(task=body.task, fence=body.fence))
            elif isinstance(body, wire.Bye):
                return self.heard
            else:
                await self.send(who, wire.Ack())

    def close(self) -> None:
        self.desk.close(0)
        self.beats.close(0)
        self.context.term()


def _inline(scratch: Path, run: initiator.Run, assign: wire.Assign, *, deny: bool = False, until=None) -> list:
    """The worker as a coroutine beside the fake foreman (`[runs] workers = "inline"`)."""
    async def go():
        foreman = Foreman(scratch, run.uuid)
        worker = workermod.Worker("w_01_001", desk=foreman.desk_at, beats=foreman.beats_at, run=run.uuid,
                                  record=run.record, context=foreman.context, settings=FAST, cores=2)
        beats = asyncio.ensure_future(foreman.watch_beats(lambda beat: until(foreman, beat) if until else _no()))
        try:
            heard, code = await asyncio.wait_for(asyncio.gather(foreman.drive(assign, deny=deny), worker.serve()),
                                                 timeout=600)
        finally:
            beats.cancel()
            foreman.close()
        assert code == 0
        return heard
    return asyncio.run(go())


async def _no():
    return False


def _kinds(heard: list) -> list[str]:
    return [type(b).__name__ for b in heard]


# ── the point, as a process, against today's ───────────────────────────────────────────────────────────────

#: How near a finalised value of the worker's run is to today's. A deal group (`App_Pythia`'s `A+B+C`) gives each event to
#: the first copy that is free, so which copy analyses which event follows the timing, and the merged estimates' last
#: digit with it; the /RAW/ sums do not move, and are compared exactly.
NEAR = 1e-6


def _yoda(path: Path) -> dict:
    """Each object's numbers: a histogram's or counter's bins as (sumW, sumW2, entries), an estimate's as (value,
    error)."""
    import yoda
    out = {}
    for name, obj in sorted(yoda.read(str(path)).items()):
        bins = list(obj.bins()) if hasattr(obj, "bins") else [obj]
        if len(bins) and hasattr(bins[0], "sumW2"):
            out[name] = [(b.sumW(), b.sumW2(), b.numEntries()) for b in bins]
        else:
            out[name] = [(b.val(), b.totalErrAvg() if b.numErrs() else 0.0) for b in bins]
    return out


def _root(path: Path) -> dict:
    import uproot
    with uproot.open(path) as file:
        return {name: [*zip(file[name].values().tolist(), file[name].errors().tolist())]
                for name, kind in sorted(file.classnames().items()) if kind.startswith("TH")}


def _same(ours: dict, theirs: dict) -> list[str]:
    """The objects that differ: a /RAW/ one in any bit, any other past NEAR (NaN equal to NaN)."""
    import numpy as np
    if ours.keys() != theirs.keys():
        return sorted(ours.keys() ^ theirs.keys())
    wrong = []
    for name in ours:
        a, b = np.array(ours[name], dtype=float), np.array(theirs[name], dtype=float)
        exact = name.startswith("/RAW/")
        if a.shape != b.shape or not (np.array_equal(a, b, equal_nan=True) if exact
                                      else np.allclose(a, b, rtol=NEAR, atol=0.0, equal_nan=True)):
            wrong.append(name)
    return wrong


def _products(results: Path) -> dict[str, Path]:
    return {p.name: p for p in results.rglob("*") if p.suffix in (".yoda", ".root") and p.is_file()}


def _provenance(folder: Path, roots: list[Path], configs: Path) -> dict:
    """A point's provenance.json less its times, its Run's own paths, and what the deal group's timing decides: each
    copy's count (its note) and its first warning's line number. Today's `logs/<p>/` is the new tree's `points/<p>/`
    (P5d, as the golden maps it); its config is read from `configs` (Q1 a: the Run's own, today the work dir's)."""
    text = folder.joinpath("provenance.json").read_text(encoding="utf-8")
    text = text.replace(str(configs), "{configs}").replace("{work}/configs", "{configs}")
    for root in roots:
        text = text.replace(str(root), "{root}")
    text = text.replace("/logs/point/", "/points/point/")
    data = json.loads(text)
    times = {"started", "finished", "seconds", "since", "at", "host", "pid"}
    for tool in data.get("tools", []):
        if tool["tag"].startswith("rivet.") and tool["tag"][6:].isdigit():
            result = tool.get("result", {})
            result.pop("note", None)
            for kept in result.get("warnings", {}).values():
                kept[1] = None

    def strip(value):
        if isinstance(value, dict):
            return {k: strip(v) for k, v in value.items() if k not in times}
        if isinstance(value, list):
            return [strip(v) for v in value]
        return value
    return strip(data)


def _worker_process(foreman: Foreman, run: initiator.Run) -> subprocess.Popen:
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [str(REPO / "framework3"),
                                                                     os.environ.get("PYTHONPATH")])))
    return subprocess.Popen([sys.executable, "-m", "core.execution.worker", "w_01_001", "--desk", foreman.desk_at,
                             "--beats", foreman.beats_at, "--run", run.uuid, "--record", str(run.record),
                             "--cores", "2", "--level", "5"], env=env)          # TRACES: every line a record


def test_a_point_as_a_process_equals_todays_run(scratch, today):
    run = _launch()
    name, spec = _spec(run)

    async def go():
        foreman = Foreman(scratch, run.uuid)
        process = _worker_process(foreman, run)
        beats = asyncio.ensure_future(foreman.watch_beats())
        try:
            heard = await asyncio.wait_for(foreman.drive(wire.Assign(task=name, fence=1, spec=spec)), timeout=900)
        finally:
            beats.cancel()
            foreman.close()
        assert await asyncio.to_thread(process.wait, 60) == 0
        return heard, foreman.beat_log

    heard, beats = asyncio.run(go())
    assert _kinds(heard) == ["Want", "Started", "Commit", "Committed", "Want", "Bye"], heard
    outcome = heard[2].outcome
    assert outcome.verdict == "done" and outcome.tools, outcome
    assert {"prep", "compute", "wrap", "commit"} <= {b.phase for b in beats} | {"prep"}
    plan = workermod.planned_run(run.record).every[0]
    assert record.is_complete(plan)
    assert json.loads(record.identity_record(plan).read_text())["format"] == record.FORMAT
    # its products, by value
    ours, theirs = _products(scratch / "results"), _products(today / "results")
    assert ours.keys() == theirs.keys() and ours
    for product in ours:
        read = _yoda if product.endswith(".yoda") else _root
        assert not _same(read(ours[product]), read(theirs[product])), product
    # its provenance, but its times and paths
    old = next(p.parent for p in (today / "records").rglob("provenance.json"))
    mine = _provenance(record.provenance_file(plan).parent, [scratch / "records", scratch / "results"],
                       run.record / "configs")
    want = _provenance(old, [today / "records", today / "results"], WORK / "configs")
    assert mine == want
    # its tools' logs, one file a try
    folder = run.record / "logs" / f"{run.attempt:03d}" / "points" / spec.point
    tags = {s.tag for g in spec.chain for s in g}
    files = {p.name for p in folder.iterdir()}
    assert "pythia.1.avro" in files and "pythia.1.log.zst" in files        # NORMAL: the whole stream compressed
    assert files <= {f"{tag}.1{end}" for tag in tags for end in (".avro", ".log.zst")}, files - {
        f"{tag}.1{end}" for tag in tags for end in (".avro", ".log.zst")}


# ── the other ends ─────────────────────────────────────────────────────────────────────────────────────────

def test_a_denied_commit_writes_no_complete(scratch):
    run = _launch()
    name, spec = _spec(run)
    heard = _inline(scratch, run, wire.Assign(task=name, fence=1, spec=spec), deny=True)
    assert _kinds(heard) == ["Want", "Started", "Commit", "Want", "Bye"]
    plan = workermod.planned_run(run.record).every[0]
    assert record.provenance_file(plan).exists()
    assert not record.complete_marker(plan).exists() and not record.identity_record(plan).exists()


def test_a_held_lock_gives_busy(scratch):
    run = _launch()
    name, spec = _spec(run)
    plan = workermod.planned_run(run.record).every[0]
    held = record.PointLock(plan)
    assert held.acquire()
    try:
        heard = _inline(scratch, run, wire.Assign(task=name, fence=3, spec=spec))
    finally:
        held.release()
    assert _kinds(heard) == ["Want", "Started", "Busy", "Want", "Bye"]
    assert (heard[2].task, heard[2].fence, heard[2].key) == (name, 3, plan.library or plan.point.name)
    assert not record.provenance_file(plan).exists()


def test_an_identity_not_the_plans_fails_changed(scratch):
    run = _launch()
    name, spec = _spec(run)
    other = msgspec.structs.replace(spec, identity="0" * 64)
    heard = _inline(scratch, run, wire.Assign(task=name, fence=1, spec=other))
    assert _kinds(heard) == ["Want", "Started", "Failed", "Want", "Bye"]
    assert (heard[2].outcome.verdict, heard[2].outcome.cause) == ("failed", "changed")


def test_a_pack_task_runs_its_stage_and_reports_progress(scratch):
    run = _launch()
    point = _spec(run)[1].point
    folder = run.record / "logs" / f"{run.attempt:03d}" / "points" / point
    folder.mkdir(parents=True)
    stream = Stream(folder / "pythia.1.avro", staff="w_01_001")
    assert stream.log(3, "tool.error", task=point, fence=1, tool="pythia", count=1, line="an error")
    stream.close()
    aer = run.record.relative_to(paths.records_root()).as_posix()
    spec = TaskSpec(kind="internal", name=f"{point}/pack", stage="pack", argv=["heimdall", "stage", "pack", aer,
                                                                               "--point", point])
    heard = _inline(scratch, run, wire.Assign(task=f"{point}/pack", fence=1, spec=spec, attempt=run.attempt))
    assert _kinds(heard) == ["Want", "Started", "Commit", "Committed", "Want", "Bye"], heard
    assert heard[2].outcome.tools["pack"].count == 1                 # its status pipe's done of total
    assert (folder.parent / f"{point}.parquet").exists() and not list(folder.glob("*.avro"))


def test_a_cancel_mid_compute_kills_the_tools(scratch):
    run = _launch()
    pidfile = scratch / "pid"
    spec = TaskSpec(kind="internal", name="sleeper", stage="pack",
                    argv=["/bin/sh", "-c", f"echo $$ > {pidfile}; exec sleep 600"])

    async def cancel(foreman, beat):
        if beat.phase == "compute" and pidfile.exists() and pidfile.read_text().strip():
            who = beat.who.encode()
            await foreman.send(who, wire.Cancel(task="sleeper", fence=1, why="a spare"))
            return True
        return False

    heard = _inline(scratch, run, wire.Assign(task="sleeper", fence=1, spec=spec), until=cancel)
    assert _kinds(heard) == ["Want", "Started", "Cancelled", "Want", "Bye"]
    assert not Path(f"/proc/{int(pidfile.read_text())}").exists()
