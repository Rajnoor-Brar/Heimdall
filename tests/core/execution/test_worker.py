"""The worker (round 62 P5b; design 31 · 01 § The worker), under a fake foreman: a real ROUTER and PULL on `ipc://` in
the test's scratch, the worker as a process or inline. One fixture point, `Demo/jets` `single` at 2000 events, launched
by round 61's initiator: its products, provenance and counts equal today's `heimdall run` of the same point (run once
a session, as a subprocess); a denied commit writes no `.complete`; a held lock gives `Busy`; a `pack` task runs its
`heimdall stage` and reports its progress; a `Cancel` kills the tools; an identity other than the plan's fails
`changed`."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import msgspec
import pytest

from conftest import REPO, WORK
from core.execution import wire
from core.execution import worker as workermod
from core.logging.stream import Stream
from core.primitives import paths
from core.primitives.spec import TaskSpec
from core.tools import record
from helpers import trees  # noqa: F401  (a fixture)
from fake_foreman import FAST, Foreman, inline, kinds, launch, spec_of
from staff import differing, products, provenance_of, read_root, read_yoda, today, worker_process  # noqa: F401

pytestmark = pytest.mark.usefixtures("trees", "work_built")

def test_a_point_as_a_process_equals_todays_run(scratch, today):
    run = launch()
    name, spec = spec_of(run)

    async def go():
        foreman = Foreman(scratch, run.uuid)
        process = worker_process(foreman, run)
        beats = asyncio.ensure_future(foreman.watch_beats())
        try:
            heard = await asyncio.wait_for(foreman.drive(wire.Assign(task=name, fence=1, spec=spec)), timeout=900)
        finally:
            beats.cancel()
            foreman.close()
        assert await asyncio.to_thread(process.wait, 60) == 0
        return heard, foreman.beat_log

    heard, beats = asyncio.run(go())
    assert kinds(heard) == ["Want", "Started", "Commit", "Committed", "Want", "Bye"], heard
    outcome = heard[2].outcome
    assert outcome.verdict == "done" and outcome.tools, outcome
    assert {"prep", "compute", "wrap", "commit"} <= {b.phase for b in beats}
    said = {(t.tag, t.phase) for b in beats for t in b.tools}
    assert all(phase for _, phase in said), said       # `[tool] doing`, or what the tool says itself (App_Pythia: init)
    assert {phase for tag, phase in said if tag == "pythia"} <= {"init", "generating"}, said
    assert {phase for tag, phase in said if tag.startswith("rivet.") and tag != "rivet.merge"} == {"analysing"}, said
    assert {phase for tag, phase in said if tag == "rivet.merge"} <= {"merging"}, said     # over within a beat, or not
    plan = workermod.planned_run(run.record).every[0]
    assert record.is_complete(plan)
    assert json.loads(record.identity_record(plan).read_text())["format"] == record.FORMAT
    # its products, by value
    ours, theirs = products(scratch / "results"), products(today / "results")
    assert ours.keys() == theirs.keys() and ours
    for product in ours:
        read = read_yoda if product.endswith(".yoda") else read_root
        assert not differing(read(ours[product]), read(theirs[product])), product
    # its provenance, but its times and paths
    old = next(p.parent for p in (today / "records").rglob("provenance.json"))
    mine = provenance_of(record.provenance_file(plan).parent, [scratch / "records", scratch / "results"],
                       run.record / "configs")
    want = provenance_of(old, [today / "records", today / "results"], WORK / "configs")
    # The implementations now run from different checkouts; their recorded source roots must say so.
    from support import LEGACY_REPO
    assert mine.pop("heimdall") == str(REPO)
    assert want.pop("heimdall") == str(LEGACY_REPO)
    for provenance in (mine, want):
        source = provenance["git"].pop("heimdall")
        assert len(source["revision"]) == 40 and isinstance(source["dirty"], bool)
        for tool in provenance["tools"]:           # each checkout's own word on its recipes; the versions are compared
            tool.pop("packages", None)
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
    run = launch()
    name, spec = spec_of(run)
    heard = inline(scratch, run, wire.Assign(task=name, fence=1, spec=spec), deny=True)
    assert kinds(heard) == ["Want", "Started", "Commit", "Want", "Bye"]
    plan = workermod.planned_run(run.record).every[0]
    assert record.provenance_file(plan).exists()
    assert not record.complete_marker(plan).exists() and not record.identity_record(plan).exists()


def test_a_held_lock_gives_busy(scratch):
    run = launch()
    name, spec = spec_of(run)
    plan = workermod.planned_run(run.record).every[0]
    held = record.PointLock(plan)
    assert held.acquire()
    try:
        heard = inline(scratch, run, wire.Assign(task=name, fence=3, spec=spec))
    finally:
        held.release()
    assert kinds(heard) == ["Want", "Started", "Busy", "Want", "Bye"]
    assert (heard[2].task, heard[2].fence, heard[2].key) == (name, 3, plan.library or plan.point.name)
    assert not record.provenance_file(plan).exists()


def test_an_identity_not_the_plans_fails_changed(scratch):
    run = launch()
    name, spec = spec_of(run)
    other = msgspec.structs.replace(spec, identity="0" * 64)
    heard = inline(scratch, run, wire.Assign(task=name, fence=1, spec=other))
    assert kinds(heard) == ["Want", "Started", "Failed", "Want", "Bye"]
    assert (heard[2].outcome.verdict, heard[2].outcome.cause) == ("failed", "changed")


def test_a_pack_task_runs_its_stage_and_reports_progress(scratch):
    run = launch()
    point = spec_of(run)[1].point
    folder = run.record / "logs" / f"{run.attempt:03d}" / "points" / point
    folder.mkdir(parents=True)
    stream = Stream(folder / "pythia.1.avro", staff="w_01_001")
    assert stream.log(3, "tool.error", task=point, fence=1, tool="pythia", count=1, line="an error")
    stream.close()
    aer = run.record.relative_to(paths.records_root()).as_posix()
    spec = TaskSpec(kind="internal", name=f"{point}/pack", stage="pack", argv=["heimdall", "stage", "pack", aer,
                                                                               "--point", point])
    heard = inline(scratch, run, wire.Assign(task=f"{point}/pack", fence=1, spec=spec, attempt=run.attempt))
    assert kinds(heard) == ["Want", "Started", "Commit", "Committed", "Want", "Bye"], heard
    assert heard[2].outcome.tools["pack"].count == 1                 # its status pipe's done of total
    assert (folder.parent / f"{point}.parquet").exists() and not list(folder.glob("*.avro"))


def test_a_cancel_mid_compute_kills_the_tools(scratch):
    run = launch()
    pidfile = scratch / "pid"
    spec = TaskSpec(kind="internal", name="sleeper", stage="pack",
                    argv=["/bin/sh", "-c", f"echo $$ > {pidfile}; exec sleep 600"])

    async def cancel(foreman, beat):
        if beat.phase == "compute" and pidfile.exists() and pidfile.read_text().strip():
            who = beat.who.encode()
            await foreman.send(who, wire.Cancel(task="sleeper", fence=1, why="a spare"))
            return True
        return False

    heard = inline(scratch, run, wire.Assign(task="sleeper", fence=1, spec=spec), until=cancel)
    assert kinds(heard) == ["Want", "Started", "Cancelled", "Want", "Bye"]
    assert not Path(f"/proc/{int(pidfile.read_text())}").exists()


def test_a_worker_whose_foreman_is_gone_quits_without_waiting(scratch):
    """Its foreman's process dead (an overseer hosting `f00` killed with it): the worker's `Want` is never answered,
    yet it quits within a beat or two and says no `Bye` (a send with no peer would wait for ever)."""
    import subprocess
    gone = subprocess.Popen(["true"])
    gone.wait()                                            # a pid that no longer runs

    async def go():
        foreman = Foreman(scratch, "00000000-0000-4000-8000-0000000000b2")
        worker = workermod.Worker("w_01_001", desk=foreman.desk_at, beats=foreman.beats_at, run="00000000-0000-4000-8000-0000000000b2",
                                  record=scratch, context=foreman.context, settings=FAST, foreman_pid=gone.pid)
        try:
            code = await asyncio.wait_for(worker.serve(), timeout=10)
            heard = []
            while await foreman.desk.poll(0):
                heard.append(wire.decode((await foreman.desk.recv_multipart())[1]).body)
            return code, heard, worker.orphaned
        finally:
            foreman.close()

    code, heard, orphaned = asyncio.run(go())
    assert code == 0 and orphaned and kinds(heard) == ["Want"]


def test_a_worker_plans_the_run_once_and_reads_no_work_db_for_it(scratch, monkeypatch):
    """What its overseer gave it is not read again from the shared disk: neither by a try, nor by the next task."""
    run = launch()
    read = []
    monkeypatch.setattr(workermod.runs_settings, "run_options", lambda record: read.append("work.db") or {})
    real = workermod.planning.build_plans
    monkeypatch.setattr(workermod.planning, "build_plans", lambda *a, **kw: read.append("plan") or real(*a, **kw))
    workermod._PLANNED.clear()
    worker = workermod.Worker("w_01_001", desk="", beats="", run=run.uuid, record=run.record,
                              settings={"run_options": {"keep": [], "rerun_since": 12.5}})
    first = worker._planned(1)
    assert worker._planned(1) is first and worker._rerun_since() == 12.5 and read == ["plan"]
    alone = workermod.Worker("w_01_002", desk="", beats="", run=run.uuid, record=run.record)      # none given: read
    assert alone._rerun_since() == 0 and read == ["plan", "work.db"]
