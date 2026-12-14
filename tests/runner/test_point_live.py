"""A point's present (design 29 P1.2): `live.json` in its records while it runs, its tools' phase, count, total and
rate, the point's own its slowest tool's; gone when it ends, its attempt recorded as before."""

from __future__ import annotations

import json
import threading
import time
from dataclasses import replace

import pytest

from runner import point_live, record
from runner.status import ToolState

from test_attempts import fake, run, trees  # noqa: F401  (trees: the fixture)

PROGRESS = [{"match": r"event (?P<done>\d+) of (?P<total>\d+)", "emit": "progress", "phase": "generating"}]


def _watched(plan, every=0.05):
    """The point's live.json as a thread reads it every `every` seconds while the point runs."""
    seen, stop = [], threading.Event()

    def look():
        while not stop.is_set():
            try:
                seen.append(json.loads(point_live.live_file(plan).read_text(encoding="utf-8")))
            except (OSError, ValueError):
                pass
            time.sleep(every)

    reader = threading.Thread(target=look, daemon=True)
    reader.start()
    return seen, stop, reader


@pytest.mark.usefixtures("trees")
def test_a_running_point_keeps_its_live_file_and_none_after(monkeypatch):
    monkeypatch.setattr(point_live.launch, "runs_settings", lambda: {"live_every": 0.1})
    p, plan, tag = fake("for i in 1 2 3 4 5 6; do echo \"event $((i*10)) of 100\"; sleep 0.15; done")
    plan.groups[0][0] = replace(plan.groups[0][0], filters=PROGRESS)
    seen, stop, reader = _watched(plan)
    result, _ = run(p, plan)
    stop.set()
    reader.join()
    assert result.ok
    assert not point_live.live_file(plan).exists()                      # gone at its end
    assert seen, "no live.json was seen while the point ran"
    last = seen[-1]
    assert last["point"] == plan.point.name and last["attempt"] == 1 and last["pid"] > 0 and last["since"]
    assert last["tool"] == tag and last["phase"] == "generating" and last["total"] == 100
    assert 10 <= last["done"] <= 60 and [t["tag"] for t in last["tools"]] == [tag]
    counts = [s["done"] for s in seen if s["done"] is not None]
    assert max(counts) > min(counts)                                    # rewritten as it went
    (attempt,) = record.attempts(plan)                                   # the attempt as before
    assert attempt["verdict"] == "ok"


@pytest.mark.usefixtures("trees")
def test_a_failed_point_leaves_no_live_file():
    p, plan, _ = fake("sleep 0.2; exit 3")
    result, _ = run(p, plan)
    assert not result.ok and not point_live.live_file(plan).exists()
    assert record.attempts(plan)[-1]["verdict"] == "failed"


def test_the_point_s_own_progress_is_its_slowest_tool_s():
    plan = type("Plan", (), {"point": type("Point", (), {"name": "p", "stage": ""})()})()
    fast, slow, phase_only = ToolState("p", "a"), ToolState("p", "b"), ToolState("p", "c", phase="merging")
    fast.done, fast.total, fast.rate = 90, 100, 10.0           # 1 s left
    slow.done, slow.total, slow.rate = 10, 100, 1.0            # 90 s left
    got = point_live.snapshot(plan, [fast, slow, phase_only], 2, "2026-12-14T10:00:00")
    assert got["tool"] == "b" and got["done"] == 10 and got["eta"] == pytest.approx(90.0)
    assert [t["eta"] for t in got["tools"]] == [pytest.approx(1.0), pytest.approx(90.0), None]
    only = point_live.snapshot(plan, [phase_only], 1, "")
    assert only["tool"] == "c" and only["phase"] == "merging" and only["done"] is None


def test_the_runs_keys_are_checked(monkeypatch):
    from runner import launch, paths
    from runner.errors import HeimdallError
    monkeypatch.setattr(paths, "machine_settings", lambda: {"runs": {"live_every": 2.5}})
    assert launch.runs_settings() == {**launch.RUNS_DEFAULTS, "live_every": 2.5}
    for bad in ({"live_every": 0}, {"stalled_after": 1.5}, {"heartbeet": 10}, {"lost_after": True}):
        monkeypatch.setattr(paths, "machine_settings", lambda bad=bad: {"runs": bad})
        with pytest.raises(HeimdallError):
            launch.runs_settings()
