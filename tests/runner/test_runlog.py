"""A run's own account (V202): records/…/run.jsonl, always written and appended (every event but a
tool's latest line, its progress once a minute); `heimdall log` printing a record, a point and a tool; `heimdall
watch --file` from an appended file's last run; the worker's pace; the registry's counts."""

from __future__ import annotations

import json

import pytest

from runner import cli, house_status, paths, runs, runs_recorder
from runner.events import Bus, Journal, RunLog, last_run
from runner.paths import records_root


@pytest.fixture
def trees(scratch, monkeypatch):
    for var, name in (("HEIMDALL_RECORDS", "records"), ("HEIMDALL_CACHE", "cache"), ("HEIMDALL_RESULTS", "results")):
        monkeypatch.setenv(var, str(scratch / name))
    return scratch


def lines_of(path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_the_run_log_keeps_every_event_but_lines_and_progress_once_a_minute(scratch):
    path = scratch / "run.jsonl"
    log = RunLog(path)
    for event in ({"k": "line", "point": "p", "tool": "pythia", "msg": "x", "t": 0.0},
                  {"k": "progress", "point": "p", "tool": "pythia", "done": 1, "t": 0.0},
                  {"k": "progress", "point": "p", "tool": "pythia", "done": 2, "t": 30.0},
                  {"k": "progress", "point": "p", "tool": "rivet", "done": 2, "t": 30.0},
                  {"k": "progress", "point": "p", "tool": "pythia", "done": 3, "t": 61.0},
                  {"k": "say", "msg": "hello", "t": 62.0}):
        log.event(event)
    log.close()
    kept = lines_of(path)
    assert [(e["k"], e.get("tool"), e.get("done")) for e in kept] == [
        ("progress", "pythia", 1), ("progress", "rivet", 2), ("progress", "pythia", 3), ("say", None, None)]
    again = RunLog(path, run="b")                                     # the next run: its own file; a sweep's run, its own
    again.event({"k": "say", "msg": "other run", "run": "a"})
    again.event({"k": "say", "msg": "mine", "run": "b"})
    again.close()
    assert [e.get("msg") for e in lines_of(path)] == ["mine"]
    assert [e.get("msg") for e in lines_of(next((scratch / "log").glob("*.jsonl")))][-1] == "hello"


def test_the_journal_holds_one_run_and_log_keeps_the_runs_before_it(scratch):
    """I-184: status.jsonl is one file a run; the run before is moved to log/status-<t>.jsonl, apart from run.jsonl's."""
    path, began = scratch / "status.jsonl", 1_800_000_000.0
    RunLog(scratch / "run.jsonl").close()
    (scratch / "run.jsonl").write_text(json.dumps({"k": "run", "state": "started", "t": began}) + "\n", encoding="utf-8")
    RunLog(scratch / "run.jsonl", runs=3).close()                       # one run.jsonl run kept in log/
    for number in range(1, 6):
        journal = Journal(path, runs=3)
        journal.event({"k": "run", "state": "started", "title": f"run {number}", "t": began + number})
        journal.event({"k": "run", "state": "finished", "verdict": "done", "t": began + number})
        journal.close()
    assert [e.get("title") for e in lines_of(path)] == ["run 5", None]
    from runner.events import kept_runs
    kept = kept_runs(path, prefix="status-")
    assert [f.name.startswith("status-") for f in kept] == [True, True]
    assert [lines_of(f)[0]["title"] for f in kept] == ["run 3", "run 4"]
    assert len(kept_runs(scratch / "run.jsonl")) == 1                     # each its own: neither cuts the other's
    assert last_run(path)[0] == 0


def test_the_recorder_counts_a_runs_points(scratch):
    recorder, bus = runs_recorder.Recorder(), Bus()
    bus.subscribe(recorder)
    bus.emit("a", "rivet", {"k": "log", "level": "warn", "msg": "w"})
    for point, state in (("a", "done"), ("b", "done"), ("c", "failed"), ("d", "stopped")):
        bus.emit(point, "", {"k": "point", "state": state})
    assert recorder.counts() == {"done": 2, "failed": 1, "stopped": 1, "warned": 1}


def test_runs_lists_an_entrys_counts():
    entry = runs.RunEntry.parse({"id": "20261026-120000-pp-abcd", "kind": "run", "started": 0.0, "finished": 10.0, "code": 1,
                                 "verdict": "failed", "config": "/w/configs/Demo/jets.toml", "configurations": ["generator_pdf"],
                                 "counts": {"done": 14, "failed": 2, "stopped": 0, "warned": 5}})
    lines = house_status.runs_listing([entry], [], {}, now=20.0, limit=5)
    assert "done" not in lines[3]                                       # the counts are on the state line
    assert lines[4] == "    failed · NULL/NULL · 14 done (5 with warnings), 2 failed"


def test_the_run_log_keeps_a_running_cross_section_once_a_minute_and_every_final_one(scratch):
    path = scratch / "run.jsonl"
    log = RunLog(path)
    for i in range(10_000):                                            # Pythia's rate: one every 0.2 s
        log.event({"k": "xsec", "point": "p", "tool": "pythia", "value": float(i), "t": i * 0.2})
    log.event({"k": "xsec", "point": "p", "tool": "pythia", "value": 1.5, "final": True, "t": 2000.0})
    log.event({"k": "exit", "point": "p", "tool": "pythia", "code": 0, "t": 2000.1})
    for value, at in ((7.0, 3000.0), (8.0, 3010.0)):                  # a rule-made one: no final, its last held
        log.event({"k": "xsec", "point": "q", "tool": "sherpa", "value": value, "t": at})
    log.event({"k": "exit", "point": "q", "tool": "sherpa", "code": 0, "t": 3011.0})
    log.close()
    kept = lines_of(path)
    running = [e for e in kept if e["k"] == "xsec" and e["point"] == "p" and not e.get("final")]
    assert len(running) == 34 and [e["k"] for e in kept if e["point"] == "p"][-2:] == ["xsec", "exit"]
    assert [(e["k"], e.get("value")) for e in kept if e["point"] == "q"] == [("xsec", 7.0), ("xsec", 8.0), ("exit", None)]


def test_a_worker_logs_progress_every_minute_unless_told_otherwise(trees, monkeypatch):
    assert paths.LOG_DEFAULTS["worker_every"] == 60 == paths.log_settings()["worker_every"] == RunLog.PROGRESS
    work = trees / "work"
    (work / "configs").mkdir(parents=True)
    (work / "heimdall.toml").write_text('[work]\nname = "w"\n\n[run]\nlog = { worker_every = 600 }\n', encoding="utf-8")
    monkeypatch.setenv("HEIMDALL_WORK", str(work))
    paths.forget_work()
    try:
        assert paths.log_settings()["worker_every"] == 600                      # a work dir's own value kept
    finally:
        paths.forget_work()


def record_with(scratch) -> str:
    """A record by hand: its run.jsonl, a point's attempts and digests, an earlier attempt's in history/."""
    record = records_root() / "Demo" / "jets" / "01_single"
    events = [{"k": "run", "state": "started", "points": 1, "title": "jets · 01  ·  single"},
              {"k": "point", "point": "p1", "state": "started", "index": 1},
              {"k": "log", "point": "p1", "tool": "pythia", "level": "warn", "msg": "careful"},
              {"k": "point", "point": "p1", "state": "failed", "cause": "pythia", "msg": "pythia exited with exit code 3"},
              {"k": "say", "msg": "0 done, 1 failed, 0 skipped"}, {"k": "run", "state": "finished", "verdict": "x"}]
    (record).mkdir(parents=True)
    (record / "run.jsonl").write_text("".join(json.dumps({"v": 1, "t": 1.0, "point": "", "tool": "", **e}) + "\n"
                                              for e in events), encoding="utf-8")
    logs, points = record / "logs" / "p1", record / "points" / "p1"
    (logs / "history" / "1").mkdir(parents=True)
    points.mkdir(parents=True)
    (logs / "pythia.log").write_text("# tag pythia · attempt 2\nnow\n", encoding="utf-8")
    (logs / "pythia.full.log").write_text("all of it\n", encoding="utf-8")
    (logs / "history" / "1" / "pythia.log").write_text("# tag pythia · attempt 1\nthen\n", encoding="utf-8")
    attempts = [{"v": 1, "n": n, "finished": "2026-10-26T10:00:00+00:00", "verdict": "failed", "cause": "failed",
                 "blamed": "pythia", "tools": {"pythia": {"exit": 3}}} for n in (1, 2)]
    (points / "attempts.jsonl").write_text("".join(json.dumps(a) + "\n" for a in attempts), encoding="utf-8")
    return "Demo/jets/01_single"


def test_heimdall_log_prints_a_record_a_point_and_a_tool(trees, capsys):
    name = record_with(trees)
    assert cli.main(["log", name]) == 0
    out = capsys.readouterr().out
    assert "jets · 01  ·  single" in out and "── point 1/1: p1 ── FAILED [pythia]" in out
    assert "   warnings: 1 (pythia 1): careful" in out and "0 done, 1 failed, 0 skipped" in out
    assert cli.main(["log", f"{name}/p1"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "p1: 2 attempt(s) recorded" and out[1].split()[:2] == ["1", "2026-10-26"]
    assert out[1].endswith("pythia failed (exit code 3)") and "── logs/p1/pythia.log" in out and "now" in out
    assert cli.main(["log", f"{name}/p1/pythia", "--attempt", "1"]) == 0
    assert capsys.readouterr().out.splitlines() == ["# tag pythia · attempt 1", "then"]
    assert cli.main(["log", f"{name}/p1/pythia", "--full"]) == 0
    assert capsys.readouterr().out == "all of it\n"
    assert cli.main(["log", str(records_root() / name / "logs" / "p1" / "pythia.log")]) == 0         # by its path
    assert capsys.readouterr().out.startswith("# tag pythia · attempt 2")
    assert cli.main(["log", str(records_root() / name / "logs" / "p1" / "pythia.full.log")]) == 0
    assert capsys.readouterr().out == "all of it\n"
    assert cli.main(["log", f"{name}/p1/pythia", "--attempt", "7"]) == 2
    assert "no logs of attempt 7 kept" in capsys.readouterr().err



def test_a_run_log_holds_its_last_run_and_log_keeps_the_runs_before_it(trees, capsys):
    record = records_root() / "Demo" / "jets" / "01_single"
    path = record / "run.jsonl"
    began = 1_800_000_000.0
    for number in range(1, 8):
        log = RunLog(path, runs=5)
        log.event({"k": "run", "state": "started", "points": 0, "title": f"run {number}", "t": began + number,
                   "v": 1, "point": "", "tool": ""})
        log.event({"k": "run", "state": "finished", "verdict": "done", "t": began + number, "v": 1, "point": "", "tool": ""})
        log.close()
    assert [e.get("title") for e in lines_of(path)] == ["run 7", None]
    from runner.events import kept_runs
    assert [lines_of(f)[0]["title"] for f in kept_runs(path)] == ["run 3", "run 4", "run 5", "run 6"]
    assert cli.main(["log", "Demo/jets/01_single", "--run", "1"]) == 0
    out = capsys.readouterr().out
    assert "run 6" in out and "run 7" not in out
    assert cli.main(["log", "Demo/jets/01_single", "--run", "5"]) != 0
    said = capsys.readouterr().err
    assert "no run 5 before the last: 4 kept" in said and "[run] log.runs keeps 5" in said


def test_a_run_log_of_many_runs_written_before_moves_whole(scratch):
    path = scratch / "run.jsonl"
    path.write_text("".join(json.dumps({"k": "run", "state": "started", "t": float(t)}) + "\n" for t in (1, 2, 3)),
                    encoding="utf-8")
    RunLog(path, runs=5).close()
    moved = list((scratch / "log").glob("*.jsonl"))
    assert len(moved) == 1 and len(lines_of(moved[0])) == 3 and path.read_text(encoding="utf-8") == ""


def a_run(fail: bool = False, finished: bool = True) -> list[dict]:
    """A run of 3 points as the bus says it: phases, progress, notes, exits; the second fails if `fail`."""
    out = [{"k": "run", "state": "started", "points": 3, "title": "jets", "t": 0.0}]
    for index, name in enumerate(("a", "b", "c"), start=1):
        at = 10.0 * index
        out += [{"k": "point", "state": "started", "point": name, "index": index, "t": at},
                {"k": "phase", "point": name, "tool": "pythia", "phase": "generating", "t": at},
                {"k": "progress", "point": name, "tool": "pythia", "done": 5, "total": 10, "t": at + 1},
                {"k": "note", "point": name, "msg": "a note", "t": at + 2},
                {"k": "exit", "point": name, "tool": "pythia", "code": 0, "seconds": 3.0, "t": at + 3},
                {"k": "exit", "point": name, "tool": "rivet", "code": 1 if fail and name == "b" else 0, "seconds": 4.0, "t": at + 4},
                {"k": "point", "state": "failed" if fail and name == "b" else "done", "point": name, "t": at + 5,
                 "res": f"results/{name}"}]
    return out + ([{"k": "run", "state": "finished", "verdict": "3 done", "t": 50.0}] if finished else [])


@pytest.mark.parametrize("fail, finished, compact, lines", [
    (False, True, True, 5), (True, True, True, None), (False, False, True, None), (False, True, False, None)])
def test_a_clean_runs_log_is_compacted_to_a_line_a_point(scratch, fail, finished, compact, lines):
    path = scratch / "run.jsonl"
    log = RunLog(path, compact=compact)
    events = a_run(fail, finished)
    for event in events:
        log.event(event)
    log.close()
    kept = lines_of(path)
    if lines is not None:
        assert len(kept) == lines and [e.get("point") for e in kept[1:4]] == ["a", "b", "c"]
        assert kept[1]["tools"] == [{"tool": "pythia", "code": 0, "seconds": 3.0}, {"tool": "rivet", "code": 0, "seconds": 4.0}]
        assert kept[1]["started"] == 10.0 and kept[1]["index"] == 1 and kept[-1]["state"] == "finished"
    else:
        assert len(kept) == len(events)                                  # every event kept: none is a line or late progress


def test_heimdall_log_prints_a_compacted_run_a_line_a_point(trees, capsys):
    record = records_root() / "Demo" / "jets" / "01_single"
    log = RunLog(record / "run.jsonl", compact=True)
    for event in a_run():
        log.event({"v": 1, "point": "", "tool": "", **event})
    log.close()
    assert cli.main(["log", "Demo/jets/01_single"]) == 0
    out = capsys.readouterr().out
    assert "   a: done after 5.0s (pythia 0 · rivet 0)" in out and out.rstrip().endswith("3 done")


def test_the_run_logs_compact_is_true_or_false(scratch):
    assert paths.LOG_DEFAULTS["compact"] is True
    assert paths.log_values({"compact": False}, "w") == {"compact": False}
    with pytest.raises(paths.HeimdallError, match="compact is true or false"):
        paths.log_values({"compact": 1}, "w")


def test_a_newer_stream_is_shown_as_far_as_it_is_understood_and_said_once(trees, capsys):
    from runner.watch import NEWER, follow_file
    record = records_root() / "Demo" / "jets" / "02_newer"
    record.mkdir(parents=True)
    events = [{"v": 1, "k": "run", "state": "started", "points": 1, "title": "newer"},
              {"v": 2, "k": "say", "msg": "from a newer Heimdall"}, {"v": 2, "k": "say", "msg": "again"},
              {"v": 1, "k": "run", "state": "finished", "verdict": "done"}]
    (record / "run.jsonl").write_text("".join(json.dumps({"t": 1.0, "point": "", "tool": "", **e}) + "\n" for e in events),
                                      encoding="utf-8")
    assert cli.main(["log", "Demo/jets/02_newer"]) == 0
    out = capsys.readouterr().out
    assert out.count(NEWER) == 1 and "from a newer Heimdall" in out and "again" in out
    assert follow_file(record / "run.jsonl", plain=True) == 0
    out = capsys.readouterr().out
    assert out.count(NEWER) == 1 and "again" in out


def test_a_path_in_an_event_reaches_the_journal_the_run_log_and_a_watcher_as_text(scratch):
    import os
    from pathlib import Path
    from runner.events import Hub, connect
    bus = Bus()
    journal, log = Journal(scratch / "status.jsonl"), RunLog(scratch / "run.jsonl")
    hub = Hub({}, name=f"heimdall-watch-test-{os.getpid()}-paths")
    for listener in (journal, log, hub):
        bus.subscribe(listener)
    try:
        stream = connect(hub.name)
        next(stream)                                                   # the greeting
        bus.emit("p", "", {"k": "note", "msg": "here", "at": Path("/x/y")})
        assert next(stream)["at"] == "/x/y"
        bus.say("the run goes on")
    finally:
        hub.close()
        journal.close()
        log.close()
    for path in (scratch / "status.jsonl", scratch / "run.jsonl"):
        assert [e.get("at") for e in lines_of(path)][:1] == ["/x/y"] and lines_of(path)[-1]["msg"] == "the run goes on"
