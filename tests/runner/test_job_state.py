"""A job's present (design 29 P2.2): `launches/<stamp>/jobs/<id>/state.json`, written by its job at each change of its
points and every heartbeat; its running points a line each, from their live.json's writers; `ended` with its verdict."""

from __future__ import annotations

import json
import threading
import time
from dataclasses import replace

import pytest

from runner import execute, job_state, launch, point_live, stopping
from runner.events import Bus

from test_attempts import fake, trees  # noqa: F401  (trees: the fixture)
from test_cluster import RUN, work  # noqa: F401  (work: the fixture)
from test_point_live import PROGRESS


def test_a_job_s_state_follows_its_points_and_beats(scratch):
    job = job_state.JobState(scratch / "L", "local", ["points"], every=0.05).start()
    path = job_state.state_file(scratch / "L", "local")
    first = json.loads(path.read_text(encoding="utf-8"))
    assert first["state"] == "running" and first["attempt"] == 1 and first["stages"] == ["points"] and first["running"] == []
    for point, state in (("a", "started"), ("b", "started"), ("a", "done"), ("b", "failed"), ("c", "skipped"),
                         ("d", "started"), ("d", "requeued")):
        job.event({"k": "point", "point": point, "state": state})
    job.event({"k": "tool", "point": "e", "state": "started"})               # not a point's: nothing
    seen = json.loads(path.read_text(encoding="utf-8"))
    assert (seen["done"], seen["failed"], seen["skipped"], seen["stopped"], seen["running"]) == (["a"], ["b"], ["c"], ["d"], [])
    beat = seen["heartbeat"]
    time.sleep(1.2)                                                          # the heartbeat's stamp is to the second
    assert json.loads(path.read_text(encoding="utf-8"))["heartbeat"] > beat
    job.event({"k": "run", "state": "finished", "verdict": "1 done, 1 failed"})
    job.close()
    end = json.loads(path.read_text(encoding="utf-8"))
    assert end["state"] == "ended" and end["verdict"] == "1 done, 1 failed"
    again = job_state.JobState(scratch / "L", "local", ["points"]).start()   # a requeued job: its id, one more attempt
    again.close("done")
    assert json.loads(path.read_text(encoding="utf-8"))["attempt"] == 2


@pytest.mark.usefixtures("trees")
def test_a_running_point_is_a_line_of_its_job_s_state(scratch, monkeypatch):
    monkeypatch.setattr(point_live.launch, "runs_settings", lambda: {"live_every": 0.05})
    p, plan, tag = fake("for i in 1 2 3 4 5; do echo \"event $((i*10)) of 100\"; sleep 0.15; done")
    plan.groups[0][0] = replace(plan.groups[0][0], filters=PROGRESS)
    job = job_state.JobState(scratch / "L", "local", ["points"], every=0.05).start()
    path, lines, stop = job_state.state_file(scratch / "L", "local"), [], threading.Event()

    def look():
        while not stop.is_set():
            lines.extend(json.loads(path.read_text(encoding="utf-8"))["running"])
            time.sleep(0.05)

    reader = threading.Thread(target=look, daemon=True)
    reader.start()
    bus = Bus()
    bus.subscribe(job)
    result = execute.run_point(plan, p.errand, p.configuration, bus=bus, stopper=stopping.Stopper(), rerun=True)
    stop.set()
    reader.join()
    job.close()
    assert result.ok and lines and all(line["point"] == plan.point.name for line in lines)
    counted = [line for line in lines if line.get("done") is not None]
    assert counted and counted[-1]["tool"] == tag and counted[-1]["total"] == 100 and counted[-1]["attempt"] == 1
    end = json.loads(path.read_text(encoding="utf-8"))
    assert end["done"] == [plan.point.name] and end["running"] == []


def test_a_local_run_writes_its_job_s_state_in_its_launch(work):  # noqa: F811
    assert work.heimdall("run", "P/c", "--stages", "points", "--plain").returncode == 0
    [folder] = launch.of_run(work.root / "records" / "P" / "c" / RUN)
    state = json.loads(job_state.state_file(folder, "local").read_text(encoding="utf-8"))
    assert state["state"] == "ended" and state["stages"] == ["points"] and sorted(state["done"]) == ["a", "b", "c"]
    assert state["failed"] == [] and state["running"] == [] and state["verdict"] and state["pid"] > 0
    assert launch.read(folder)["expected"] == {"points": {"local": 1}}
