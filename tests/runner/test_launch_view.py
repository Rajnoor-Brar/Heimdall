"""`heimdall runs -w` on a launch (design 29 P3.2): a terminal's frame fitted to it, piped the changes alone and a line a
minute, the end when every job has; one point's live.json and logs; from the state files alone."""

from __future__ import annotations

import json

from runner import job_state, launch_read, launch_view
from runner.fileio import iso

from test_launch_read import NOW, SETTINGS, _launch, _state


def _seen(folder, **kw):
    return launch_read.Reader(folder, ask=lambda r: None, clock=lambda: NOW, settings=SETTINGS).read()


def test_the_frame_is_fitted_slowest_first(scratch):
    folder = _launch(scratch)
    seen = _seen(folder)
    lines = launch_view.frame(seen, "Slurm: 1 RUNNING", height=24, width=200)
    assert lines[0] == "██████▋░░░░░░░░░ 42%  2/6 points · 250/600 events · 3/s · ETA 01:56 · jobs: 1 running, 1 lost · Slurm: 1 RUNNING"
    assert lines[1].startswith("  w-1_1  running · 2 points · 1 done, 1 failed")
    assert "heard" not in lines[1] and "2 running" not in lines[1]            # a job heard just now says nothing of it
    assert lines[2].startswith("  w-1_2  lost")
    assert lines[3] == "  running:" and lines[4].startswith("    d  w-1_1  pythia █░░░░░░░░░ 10% 10/100") and lines[4].endswith("STALLED")
    assert lines[5].startswith("    c  w-1_1  pythia ████░░░░░░ 40% 40/100")                       # slowest first: d has 90 s left
    assert lines[-3:] == ["  job w-1_2 lost on n1", "  done: a", "  failed: b (pythia failed: exit code 2)"]
    short = launch_view.frame(seen, height=7, width=30)
    assert "    … and 2 more" in short and all(len(line) <= 30 for line in short)


def test_piped_it_says_what_changed(scratch):
    folder = _launch(scratch)
    first = _seen(folder)
    said = launch_view.changes(None, first)
    assert "job w-1_1 started" in said and "job w-1_2 lost on n1" in said and "point a done (w-1_1)" in said
    assert "point b failed (w-1_1): pythia failed: exit code 2" in said and "point d stalled (w-1_1): its tools quiet" in said
    _state(folder, "w-1_1", state="ended", done=["a", "c", "d"], failed=["b"], verdict="3 done, 1 failed")
    assert launch_view.changes(first, _seen(folder)) == ["job w-1_1 ended: 3 done, 1 failed", "point c done (w-1_1)",
                                                         "point d done (w-1_1)"]
    assert launch_view.changes(first, first) == []


def test_a_piped_follow_ends_when_every_job_has(scratch):
    folder = _launch(scratch)
    _state(folder, "w-1_1", state="ended", heartbeat=iso(), done=["a", "c", "d"], failed=["b"], verdict="3 done, 1 failed")
    _state(folder, "w-1_2", state="ended", heartbeat=iso(), done=["e"], verdict="1 done")
    out = []
    assert launch_view.follow(folder, plain=True, out=out.append, sleep=lambda s: None, slurm=lambda f: ("", False)) == 0
    assert "job w-1_1 ended: 3 done, 1 failed" in out and "point e done (w-1_2)" in out
    assert out[-1].startswith("ended: 2/6 points") and not any("running" in line for line in out)


def test_one_point_followed_from_its_live_json_and_logs(scratch):
    run = scratch / "R"
    (run / "points" / "p").mkdir(parents=True)
    (run / "logs" / "p").mkdir(parents=True)
    live = run / "points" / "p" / "live.json"
    live.write_text(json.dumps({"attempt": 2, "tool": "pythia", "phase": "generating", "done": 10, "total": 100,
                                "rate": 5.0, "eta": 18.0}), encoding="utf-8")
    (run / "logs" / "p" / "pythia.log").write_text("event 10\n", encoding="utf-8")
    out, ticks = [], []

    def tick(_):                                                          # the point ends on the second look
        ticks.append(1)
        if len(ticks) == 1:
            with open(run / "logs" / "p" / "pythia.log", "a", encoding="utf-8") as handle:
                handle.write("event 100\n")
            live.unlink()
            (run / "points" / "p" / "attempts.jsonl").write_text(json.dumps({"verdict": "ok"}) + "\n", encoding="utf-8")

    assert launch_view.follow_point(run, "p", out=out.append, sleep=tick) == 0
    assert out == ["p · attempt 2 · pythia generating 10/100 5/s ETA 00:18", "  [pythia] event 10", "  [pythia] event 100",
                   "p: ok"]


def test_a_point_not_running_says_so(scratch):
    run = scratch / "R"
    (run / "points" / "p").mkdir(parents=True)
    (run / "points" / "p" / "attempts.jsonl").write_text(json.dumps({"verdict": "failed"}) + "\n", encoding="utf-8")
    out = []
    assert launch_view.follow_point(run, "p", out=out.append, sleep=lambda s: None) == 0
    assert out == ["p is not running; its last attempt: failed"]
    assert job_state.JOBS == "jobs"


def test_many_jobs_are_in_natural_order_and_the_well_ones_one_line():
    def job(n, age):
        return launch_read.JobSeen(f"w_{n}", {"state": "running", "running": [1, 2]}, age=age)
    jobs = [job(n, 3.0) for n in (10, 2, 1, 20, 3, 4, 5, 6, 7, 8)] + [job(9, 90.0)]
    shown = launch_view._jobs_shown(jobs, 20)
    assert shown[0].startswith("  w_9  running") and "quiet 01:30" in shown[0]       # the quiet one first
    assert shown[1] == "  10 more jobs running, heard · 20 points"
    few = launch_view._jobs_shown(jobs[:3], 20)
    assert [line.split()[0] for line in few] == ["w_1", "w_2", "w_10"]               # numbers, not text, order
    cut = launch_view._jobs_shown(jobs[:3], 2)
    assert cut[-1].startswith("  … and 2 more jobs (")


def test_a_bar_is_a_share_of_its_total_and_empty_without_one():
    assert launch_view.bar(0, 100, 8) == "░░░░░░░░ 0%" and launch_view.bar(100, 100, 8) == "████████ 100%"
    assert launch_view.bar(50, 100, 8) == "████░░░░ 50%" and launch_view.bar(150, 100, 8).endswith("100%")
    assert launch_view.bar(3, None) == "" and launch_view.bar(None, 5) == "" and launch_view.bar(1, 0) == ""
    assert len(launch_view.bar(37, 100, 8).split()[0]) == 8                            # a part cell still fills the width


def test_a_narrow_frame_drops_the_header_bar_and_plain_lines_have_none(scratch):
    seen = _seen(_launch(scratch))
    assert not launch_view.frame(seen, height=24, width=50)[0].startswith(("█", "░"))
    assert "█" not in launch_view.run_line(seen) and "░" not in launch_view.run_line(seen)
