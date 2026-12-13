"""The run registry (V182): an entry per run in $HEIMDALL_RUNS, its state, pruning, a read-only root, and `heimdall runs`."""

from __future__ import annotations

import json
import os
import subprocess
import time
from dataclasses import replace
from pathlib import Path

import pytest


from runner import cli, cli_parse, cli_runs, house_status, runs, runs_recorder, session_jobs, session_queue
from runner.events import Hub


def test_an_entry_says_who_where_and_how_it_ended():
    run_id = runs.new_id()
    assert runs.begin(run_id, {"config": "/w/configs/P/a.toml", "configurations": ["one"], "work": "/w"}) == run_id
    entry = runs.entry(run_id)
    assert (entry.pid, entry.uid, entry.host, entry.kind) == (os.getpid(), os.getuid(), runs.host(), "run")
    assert entry.pstart == runs.started_at(os.getpid()) and runs.state(entry) == "running"
    assert runs.update(run_id, records=["/r/a"]) and runs.finish(run_id, 6)
    entry = runs.entry(run_id)
    assert (entry.code, entry.verdict, entry.records) == (6, "stopped", ["/r/a"]) and runs.state(entry) == "stopped"
    assert not list(runs.folder().glob("*.tmp")) and [e.id for e in runs.entries()] == [run_id]


def test_ids_are_unique_and_a_log_is_reserved_once():
    ids = {runs.new_id(0) for _ in range(50)}
    assert len(ids) > 40 and all(i.startswith(time.strftime("%Y%m%d-%H%M%S", time.localtime(0))) for i in ids)
    run_id = runs.new_id()
    assert runs.reserve(run_id, ".log") == runs.folder() / f"{run_id}.log" and runs.reserve(run_id, ".log") is None


def test_a_read_only_registry_writes_nothing(tmp_path, monkeypatch):
    """An Apptainer image's Himinbjorg: every write a no-op, and a worker's log in <tmp>/heimdall-runs-<uid>/."""
    locked = tmp_path / "runs"
    locked.mkdir()
    locked.chmod(0o555)
    monkeypatch.setenv(runs.DIR_VAR, str(locked))
    try:
        run_id = runs.new_id()
        assert runs.begin(run_id, {}) is None and not runs.finish(run_id, 0) and runs.entries() == []
        log = runs.log_file(run_id)
        assert log.parent.name == f"heimdall-runs-{os.getuid()}" and not log.is_relative_to(locked)
        log.touch()                                    # as spawn opens it: the worker then names this one
        assert runs.log_of(run_id) == log
        log.unlink()
    finally:
        locked.chmod(0o755)
    assert list(locked.iterdir()) == []


def test_old_entries_and_their_logs_leave_after_thirty_days():
    now = time.time()
    old, unfinished, fresh = runs.new_id(), runs.new_id(), runs.new_id()
    for run_id in (old, unfinished, fresh):
        runs.begin(run_id, {})
        (runs.folder() / f"{run_id}.log").write_text("log\n", encoding="utf-8")
        runs.ask_queue(run_id, "dispatch")                     # a dispatch or forget asked of it while it was queued
        runs.control_file(run_id).write_text("{}", encoding="utf-8")
    runs.finish(old, 0)
    for run_id, fields in ((old, {"finished": now - 31 * 86400}), (unfinished, {"started": now - 31 * 86400})):
        runs.update(run_id, **fields)
    for orphan in ("lonely.log", "lonely.queue.json", "lonely.control.json"):    # no entry beside them
        (runs.folder() / orphan).write_text("x\n", encoding="utf-8")
        os.utime(runs.folder() / orphan, (now - 40 * 86400,) * 2)
    assert [e.id for e in runs.entries(now)] == [fresh]
    assert sorted(p.name for p in runs.folder().iterdir()) == sorted(
        [f"{fresh}.json", f"{fresh}.log", f"{fresh}.queue.json", f"{fresh}.control.json"])


def test_an_entry_never_names_what_is_deleted():
    """V191: an entry whose id names another path (`../x`) is not read, and pruning deletes only `<id>.log`
    beside an entry it read: never a path an entry's content gives."""
    outside = runs.folder().parent / "x.log"
    outside.parent.mkdir(parents=True, exist_ok=True)
    outside.write_text("keep me\n", encoding="utf-8")
    forged = runs.new_id()
    runs.folder().mkdir(parents=True, exist_ok=True)
    (runs.folder() / f"{forged}.json").write_text(json.dumps({"id": "../x", "uid": os.getuid(), "finished": 1.0}),
                                                  encoding="utf-8")
    (runs.folder() / "not-an-id.json").write_text(json.dumps({"id": "not-an-id", "uid": os.getuid()}), encoding="utf-8")
    try:
        assert runs.entries() == []
        assert outside.read_text(encoding="utf-8") == "keep me\n" and (runs.folder() / f"{forged}.json").exists()
    finally:
        outside.unlink()


def test_another_users_entries_are_neither_listed_nor_pruned():
    """V191 (task L: own runs only): an entry of another uid is not listed, not pruned, and not stopped."""
    theirs = runs.new_id()
    runs.folder().mkdir(parents=True, exist_ok=True)
    (runs.folder() / f"{theirs}.json").write_text(json.dumps({"id": theirs, "uid": os.getuid() + 1, "kind": "run",
                                                              "started": 1.0, "finished": 2.0}), encoding="utf-8")
    mine = runs.new_id()
    runs.begin(mine, {})
    assert [e.id for e in runs.entries()] == [mine]
    assert {e.id for e in runs.entries(mine=False)} == {mine, theirs}
    assert (runs.folder() / f"{theirs}.json").exists()           # 30 days old and more, but not ours to prune


def test_state_tells_lost_from_unknowable():
    """A process gone (or its pid reused, or the machine restarted) is "lost"; another host's or another PID
    namespace's is not guessed at."""
    child = subprocess.Popen(["true"])
    child.wait()
    base = {**runs.here(), "id": "x", "started": time.time()}
    assert runs.state(runs.RunEntry.parse({**base, "pid": child.pid})) == "lost"
    assert runs.state(runs.RunEntry.parse({**base, "pstart": "1"})) == "lost"                          # this pid, another process
    assert runs.state(runs.RunEntry.parse({**base, "boot": "another-boot"})) == "lost"
    assert runs.state(runs.RunEntry.parse({**base, "host": "elsewhere"})) == "on elsewhere"
    assert runs.state(runs.RunEntry.parse({**base, "pidns": "pid:[1]"})) == "in another PID namespace"
    assert runs.state(runs.RunEntry.parse({**base, "netns": "net:[1]"}), live={}) == "running (not reachable from here)"
    assert runs.state(runs.RunEntry.parse({**base, "kind": "cluster"})) == "submitted"


@pytest.mark.skipif(os.getuid() == 0 or not runs.started_at(1) or os.stat("/proc/1").st_uid == os.getuid(),
                    reason="needs another user's process, readable in /proc")
def test_a_pid_reused_by_another_users_process_is_lost():
    """A pid now another user's (init's, here) is this user's run only if it started when the run did: a reused
    pid is "lost", never "in another PID namespace" and listed as running."""
    base = {**runs.here(), "id": "x", "started": time.time(), "pid": 1}
    assert runs.state(runs.RunEntry.parse({**base, "pstart": "1"})) == "lost"
    assert runs.state(runs.RunEntry.parse({**base, "pstart": ""})) == "lost"
    assert runs.state(runs.RunEntry.parse({**base, "pstart": runs.started_at(1)})) == "running"


def test_a_cluster_job_records_nothing_its_submission_does(monkeypatch):
    monkeypatch.setenv(runs.CLUSTER_VAR, "20261023-0000")
    assert runs.begin(runs.new_id(), {}) is None
    assert runs.begin(runs.new_id(), {"kind": "cluster"}) is not None


def test_the_recorder_keeps_the_record_folders_and_verdicts():
    recorder = runs_recorder.Recorder()
    for event in ({"k": "run", "state": "started", "record": "/r/01_a", "run": "a"},
                  {"k": "point", "state": "done"},
                  {"k": "run", "state": "finished", "verdict": "done", "run": "a"},
                  {"k": "run", "state": "started", "record": "/r/01_a"}):
        recorder.event(event)
    assert recorder.records == ["/r/01_a"] and recorder.verdicts == {"a": "done"}


def test_heimdall_runs_defaults_to_live_only_and_separates_entries(capsys, monkeypatch):
    """An unrecorded live socket (a run from inside an image) is shown in the current list; a completed entry is not
    in it, only in the section of what ended in the last RECENT_HOURS, before it (V489)."""
    done = runs.new_id(time.time() - 3600)
    runs.begin(done, {"config": "/w/configs/P/a.toml", "configurations": ["one"], "work": "/w", "log": "/l/x.log"})
    runs.finish(done, 0)
    hub = Hub({"config": "/w/configs/P/b.toml", "configurations": ["two"], "work": "/w"}, name=f"heimdall-watch-{os.getpid()}-9")
    monkeypatch.setattr(runs, "entries", lambda: [runs.entry(done)])
    monkeypatch.setattr(house_status, "live_runs", lambda: [(hub.name, hub.greeting)])
    try:
        assert cli.main(["runs"]) == 0
    finally:
        hub.close()
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"ended in the last {house_status.RECENT_HOURS:g} hours"
    out = lines[lines.index("current"):]                                      # the current list last
    assert out[0] == "current" and out[1].startswith("[1] ") and out[1].endswith("| P/b")
    assert out[3].endswith("P/b · two")                                        # no serial: no NN_
    assert out[4].startswith("    running (unrecorded)")
    assert "heimdall runs -w pid:" in out[5] and " · heimdall runs -s pid:" in out[5]
    assert done not in "\n".join(out) and "P/a · one" not in "\n".join(out)
    assert done in "\n".join(lines[:lines.index("current")])


@pytest.mark.parametrize(("flag", "count"), [("--5", 5), ("--10", 10), ("--20", 20), ("--50", 50)])
def test_heimdall_runs_count_flags_show_latest_entries_oldest_first(capsys, monkeypatch, flag, count):
    now = time.time()
    ids = []
    for i in range(12):
        started = now - (12 - i) * 60
        run_id = runs.new_id(started)
        runs.begin(run_id, {"config": f"/w/configs/P/run{i}.toml", "work": "/w", "started": started})
        if i < 11:
            runs.finish(run_id, 0)
        ids.append(run_id)
    monkeypatch.setattr(runs, "entries", lambda: [runs.entry(run_id) for run_id in ids])
    monkeypatch.setattr(house_status, "live_runs", lambda: [])

    try:
        assert cli.main(["runs", flag]) == 0
        out = capsys.readouterr().out.splitlines()
    finally:
        runs.finish(ids[-1], 0)
    listed = [line.split()[1 if line.startswith("[") else 0] for line in out
              if line and not line.startswith(" ") and line.split()[1 if line.startswith("[") else 0] in ids]
    expected_count = min(count, len(ids))
    assert out[0] == f"latest {count} runs"
    assert listed == ids[-expected_count:]
    assert any(line.startswith("    running · ") for line in out)
    assert any(line.startswith("    done · ") for line in out)
    assert out.count("") == expected_count - 1


def test_heimdall_runs_uses_title_and_configuration_serial_columns():
    pid = os.getpid()
    entry = runs.RunEntry.parse({
        **runs.here(),
        "id": "20261030-084424-pp-exphep-e17e",
        "kind": "run",
        "started": time.mktime((2026, 10, 30, 8, 44, 0, 0, 0, -1)),
        "config": "/w/configs/Demo/jets.toml",
        "configurations": ["generator_pdf"],
        "configuration_serials": {"generator_pdf": 12},
        "records": ["/w/records/Demo/jets_more/12_generator_pdf"],
        "work": "/w",
        "pid": pid,
        "pstart": runs.started_at(pid),
        "points_completed": 3,
        "points_total": 7,
        "active_parallel_points": 2,
        "parallelism": 4,
        "log": "/runs/20261030-084424-pp-exphep-e17e.log",
    })
    lines = house_status.runs_listing([entry], [], {"/w": "A study"}, now=entry.started + 5101)
    entry_host = entry.host
    assert lines[1:] == [f"[1] {entry_host} | A study | Demo/jets",          # the config as run, no [configurations]
                         f"    {time.strftime('%m-%d %H:%M', time.localtime(entry.started))} · 1h 25m",
                         "    Demo/jets_more · 12_generator_pdf",           # its records' <A>/<E>, not the config's name
                         "    running · 2 ongoing · 3/7",
                         f"    pid {pid} : heimdall runs -w pid:{pid} · heimdall runs -s pid:{pid}",
                         f"    log {entry.log}"]


def test_runs_recorder_persists_live_point_progress(monkeypatch):
    monkeypatch.setattr(runs_recorder.Recorder, "EVERY", 0.0)
    run_id = runs.new_id()
    runs.begin(run_id, {"points_completed": 0, "points_total": None, "active_parallel_points": 0})
    recorder = runs_recorder.Recorder(run_id)
    events = [
        {"k": "run", "state": "started", "points": 3},
        {"k": "point", "point": "a", "state": "started"},
        {"k": "point", "point": "b", "state": "started"},
        {"k": "point", "point": "a", "state": "done"},
        {"k": "point", "point": "c", "state": "started"},
    ]
    for event in events:
        recorder.event(event)
    entry = runs.entry(run_id)
    assert (entry.points_completed, entry.points_total, entry.active_parallel_points) == (1, 3, 2)


def test_the_recorder_counts_configuration_points_not_stages():
    """Pre, post and combined stages carry `stage`: only configuration points count, so a run's progress never
    ends above its total (7/3)."""
    recorder = runs_recorder.Recorder()
    recorder.plan({"": 3})
    stage = lambda name, state, **e: {"k": "point", "point": name, "state": state, **e}
    for event in (stage("pre", "started", index=-1, stage="pre"), stage("pre", "done", stage="pre"),
                  stage("a", "started", index=1), stage("a", "done"), stage("b", "skipped", index=2),
                  stage("c", "started", index=3), stage("c", "failed"), stage("c", "done"),       # ended once
                  stage("combined", "started", index=1, stage="combined"), stage("combined", "done", stage="combined"),
                  stage("post", "started", index=0, stage="post"), stage("post", "done", stage="post")):
        recorder.event(event)
    assert recorder.progress()["points_completed"] == 3 and recorder.progress()["points_total"] == 3
    assert recorder.progress()["active_parallel_points"] == 0


def test_the_pre_and_post_stages_are_planned_as_stages(scratch):
    from helpers import plan, raw
    from runner import post
    from runner.quantities import load_master
    errand, configuration, point = plan(raw(errand__cfgs__one__pre=[["pythia"]], errand__cfgs__one__post=[["pythia"]]), scratch)
    master = load_master(errand.assignment, errand.master_toml)
    pre = post.plan_pre(errand, configuration, master, [point.point])
    after = post.plan(errand, configuration, master, [point])
    assert (pre.point.index, pre.point.stage, after.point.index, after.point.stage) == (-1, "pre", 0, "post")
    assert point.point.stage == ""


def test_the_total_is_planned_up_front():
    """The whole command's points from the start, not only the runs begun so far; a run planned again at its
    turn (its TOML edited) brings its own count; a run with no points to end (--stages post) stays at none."""
    run_id = runs.new_id()
    runs.begin(run_id, {"points_completed": 0, "points_total": None})
    recorder = runs_recorder.Recorder(run_id)
    recorder.plan({"a": 2, "b": 3, "c": 0})
    assert runs.entry(run_id).points_total == 5
    recorder.event({"k": "run", "state": "started", "points": 2, "run": "a"})
    recorder.event({"k": "run", "state": "started", "points": 4, "run": "b"})              # planned again
    recorder.event({"k": "run", "state": "started", "points": 7, "run": "c"})
    assert runs.entry(run_id).points_total == 6
    assert runs_recorder.Recorder().progress()["points_total"] is None                               # nothing planned yet


def test_the_recorder_writes_at_most_every_few_seconds(monkeypatch):
    """The entry is written at a run's start and end at once, and between them at most every EVERY seconds (a
    timer writes what was left); after close, never: the run's finish writes the last state."""
    monkeypatch.setattr(runs_recorder.Recorder, "EVERY", 0.5)
    written = []
    real = runs._write
    monkeypatch.setattr(runs_recorder, "_write", lambda path, data: written.append(dict(data)) or real(path, data))
    run_id = runs.new_id()
    runs.begin(run_id, {})
    written.clear()
    recorder = runs_recorder.Recorder(run_id)
    recorder.event({"k": "run", "state": "started", "points": 3})
    assert len(written) == 1
    for name in "abc":
        recorder.event({"k": "point", "point": name, "state": "started", "index": 1})
    assert len(written) == 1 and runs.entry(run_id).active_parallel_points == 0
    time.sleep(2.0)
    assert len(written) == 2 and runs.entry(run_id).active_parallel_points == 3
    recorder.event({"k": "point", "point": "a", "state": "done"})
    recorder.event({"k": "run", "state": "finished", "verdict": "1 done"})
    assert runs.entry(run_id).points_completed == 1
    count = len(written)
    recorder.event({"k": "point", "point": "b", "state": "done"})
    assert recorder.close() == {"points_completed": 2, "points_total": 3, "active_parallel_points": 1, "points_failed": 0,
                                "configuration_serials": {}}
    time.sleep(2.0)
    assert len(written) == count and runs.entry(run_id).points_completed == 1        # the timer was cancelled


def test_a_sequential_sweep_keys_each_configuration(scratch, monkeypatch):
    """--stages runs a sweep's configurations one after another, each on its own RunBus: two configurations'
    points of the same name are two points, and their pre and post stages are none. The total is the whole
    sweep's from the start, before the first run begins."""
    from helpers import file_text, raw
    config = scratch / "configs" / "Demo"
    config.mkdir(parents=True)
    check = {"tool": "exec", "executable": "/bin/true"}
    data = raw(errand__sweep_runs=["a", "b"], errand__configuration=None, errand__cfgs__one=None, prelim=None, quantities=None,
               static=None, tools={"check": check},
               errand__cfgs__a={"tools": ["check"], "pre": ["check"], "post": ["check"]}, errand__cfgs__b={"tools": ["check"]})
    (config / "two.toml").write_text(file_text(data), encoding="utf-8")
    seen = []
    event = runs_recorder.Recorder.event

    def probe(self, message):
        if message.get("k") == "run" and message.get("state") == "started" and message.get("run") == "a":
            seen.append(runs.entry(self.run_id).points_total)
        return event(self, message)

    monkeypatch.setattr(runs_recorder.Recorder, "event", probe)
    os.environ["HEIMDALL_CONFIGS"] = str(scratch / "configs")
    try:
        code = cli.main(["run", str(config / "two.toml"), "--plain", "--rerun", "--stages", "pre,points,post"])
    finally:
        os.environ.pop("HEIMDALL_CONFIGS", None)
    (entry,) = runs.entries()
    assert code == 0 and set(entry.verdicts) == {"a", "b"}
    assert (entry.points_completed, entry.points_total, entry.active_parallel_points) == (2, 2, 0)
    assert seen == [2]                                                    # planned up front, not as runs start


def test_heimdall_runs_takes_no_abbreviated_count():
    """--1 is no --10: the counts are four options, never abbreviated."""
    with pytest.raises(SystemExit) as stopped:
        cli.main(["runs", "--1"])
    assert stopped.value.code == 2


def test_runs_recorder_captures_runner_assigned_output_serial():
    run_id = runs.new_id()
    initial_serials = {"generator_pdf": None}
    runs.begin(run_id, {"configuration_serials": initial_serials})
    recorder = runs_recorder.Recorder(run_id, initial_serials, {"generator_pdf": "generator_pdf"})
    recorder.event({"k": "run", "state": "started",
                    "record": "/work/records/eic/zeus/03_generator_pdf"})
    assert runs.entry(run_id).configuration_serials == {"generator_pdf": 3}


def test_the_recorder_reads_the_events_serial_before_the_folders_digits():
    """A `run started` names its serial; an older one, without it, is read from its record folder's digits."""
    run_id = runs.new_id()
    initial_serials = {"generator_pdf": None, "pdf": None}
    runs.begin(run_id, {"configuration_serials": initial_serials})
    recorder = runs_recorder.Recorder(run_id, initial_serials, {"generator_pdf": "generator_pdf", "pdf": "pdf"})
    recorder.event({"k": "run", "state": "started", "run": "generator_pdf", "serial": 7,
                    "record": "/work/records/eic/zeus/generator_pdf_07"})
    recorder.event({"k": "run", "state": "started", "record": "/work/records/eic/zeus/04_pdf"})
    assert runs.entry(run_id).configuration_serials == {"generator_pdf": 7, "pdf": 4}


def test_the_recorder_keeps_each_configuration_s_folder_from_the_event_or_its_record():
    """A `run started` names its folder; an older one, without it, is read from its record's last part."""
    run_id = runs.new_id()
    initial_serials = {"pdf": None, "mpi": None}
    runs.begin(run_id, {"configuration_serials": initial_serials})
    recorder = runs_recorder.Recorder(run_id, initial_serials, {"pdf": "pdf", "mpi": "mpi"})
    recorder.event({"k": "run", "state": "started", "run": "pdf", "serial": 1, "folder": "pdf_01",
                    "record": "/work/records/eic/zeus/pdf_01"})
    recorder.event({"k": "run", "state": "started", "record": "/work/records/eic/zeus/04_mpi"})
    assert runs.entry(run_id).configuration_folders == {"pdf": "pdf_01", "mpi": "04_mpi"}


def test_status_names_a_configuration_by_its_folder_and_an_older_entry_as_before():
    named = {"id": "20261031-1200-ab", "config": "/w/configs/Demo/t.toml", "work": "/w", "configurations": ["pdf"],
             "configuration_serials": {"pdf": 1}, "started": 1.0, "finished": 2.0, "code": 0, "pid": 1, "host": runs.host()}
    before = {**named, "configuration_serials": {"pdf": 3}}
    lines = house_status.runs_listing([runs.RunEntry.parse({**named, "configuration_folders": {"pdf": "pdf_01"}}),
                                       runs.RunEntry.parse(before)], [], {}, now=3.0, limit=5)
    assert "    Demo/t · pdf_01" in lines and "    Demo/t · 03_pdf" in lines


def test_heimdall_runs_historical_entry_uses_null_counts_without_active_count():
    entry = runs.RunEntry.parse({"id": "20261026-120000-pp-abcd", "kind": "run", "started": 0.0, "finished": 10.0,
                                 "verdict": "done", "config": "/w/configs/eic/zeus.toml", "configurations": ["generator_pdf"]})
    lines = house_status.runs_listing([entry], [], {}, now=20.0, limit=5)
    when = time.strftime("%m-%d %H:%M", time.localtime(0))
    assert lines[2] == f"    {when} · 0m · done {time.strftime('%H:%M', time.localtime(10))}"   # how and when it ended
    assert lines[4] == "    done · NULL/NULL"                          # nothing recorded: no "at once"
    assert all("active_parallel_points" not in line for line in lines)


def test_a_listed_config_is_relative_to_here_and_cut_from_its_start(tmp_path, monkeypatch):
    """A config outside the work dir's configs/ (a record's snapshot, as --again runs) is named relative to the current
    folder, and a long one keeps its end; the record line holds each Errand's Runs, a library's entries counted."""
    monkeypatch.chdir(tmp_path)
    snapshot = tmp_path / "records" / "Demo" / "jets" / "01_a" / "config" / "Demo" / "jets.toml"
    entry = runs.RunEntry.parse({"id": "20261026-120000-pp-abcd", "kind": "run", "started": 0.0, "finished": 10.0, "verdict": "done",
                                 "config": str(snapshot), "work": "/elsewhere",
                                 "records": [str(tmp_path / "records/Demo/jets/01_a"), str(tmp_path / "records/Demo/jets/02_b"),
                                             str(tmp_path / "records/Demo/library/0123456789abcdef")]})
    lines = house_status.runs_listing([entry], [], {}, now=20.0, limit=5)
    shown = lines[1].rsplit(" | ", 1)[1]
    assert len(shown) == house_status.CONFIG_WIDTH and shown.startswith("…") and shown.endswith("config/Demo/jets.toml")
    assert "records/Demo/jets/01_a/config/Demo/jets.toml".endswith(shown[1:])
    assert lines[3] == "    Demo/jets · 01_a, 02_b; Demo/library · 1 entry"
    entry = replace(entry, records=None)                       # none recorded: the snapshot's record names it
    assert house_status.runs_listing([entry], [], {}, now=20.0, limit=5)[3] == "    Demo/jets · 01_a"


@pytest.mark.parametrize(("flag", "days", "expected"), [
    ("--week", 7, {"day1", "day6", "day7"}),
    ("--month", 28, {"day1", "day6", "day7", "day8", "day27", "day28"}),
])
def test_heimdall_runs_period_flags_show_all_states_in_the_period(capsys, monkeypatch, flag, days, expected):
    now = time.time()
    entries = []
    for label, age in (("day1", 1), ("day6", 6), ("day7", 7), ("day8", 8),
                       ("day27", 27), ("day28", 28), ("day29", 29)):
        started = now - age * 86400 + 1
        entries.append(runs.RunEntry.parse({"id": label, "kind": "run", "started": started, "finished": started + 10,
                                            "verdict": "failed" if label == "day6" else "done", "config": f"/w/configs/P/{label}.toml",
                                            "work": "/w"}))
    monkeypatch.setattr(runs, "entries", lambda: entries)
    monkeypatch.setattr(house_status, "live_runs", lambda: [])

    assert cli.main(["runs", flag]) == 0
    out = capsys.readouterr().out.splitlines()
    listed = [line.split()[0] for line in out if line and not line.startswith(" ") and line.split()[0] in {e.id for e in entries}]
    assert out[0] == f"runs from the last {days} days"
    assert set(listed) == expected
    assert listed == sorted(expected, key=lambda run_id: int(run_id.removeprefix("day")), reverse=True)
    assert out.count("") == len(expected) - 1


def test_heimdall_runs_period_and_count_flags_are_mutually_exclusive(capsys):
    with pytest.raises(SystemExit) as error:
        cli.main(["runs", "--week", "--10"])
    assert error.value.code == 2
    assert "not allowed with argument" in capsys.readouterr().err


def test_clean_waits_only_for_a_run_of_its_own_work_dir(monkeypatch):
    """V182: another work dir's run (the user's study, going for hours) does not hold clean back."""
    from runner.paths import work_root
    monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: [("x", {"pid": 1, "work": "/elsewhere", "config": "/elsewhere/c.toml"}),
                                                               ("y", {"pid": 2, "config": "/old/run/c.toml"})])
    assert house_status.runs_here(work_root()) == []
    monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: [("z", {"pid": 3, "config": str(work_root() / "configs/P/c.toml")})])
    assert [h["pid"] for h in house_status.runs_here(work_root())] == [3]


def test_a_run_records_itself(scratch):
    """cmd_run writes its entry: begun with its config and command line, finished with its code, verdict and
    record folders."""
    from helpers import file_text, raw
    config = scratch / "configs" / "Demo"
    config.mkdir(parents=True)
    data = raw(errand__cfgs__one__tools=[["true"]], tools={"true": {"tool": "exec", "executable": "/bin/true"}},
               prelim={}, quantities={})
    (config / "rec.toml").write_text(file_text(data), encoding="utf-8")
    os.environ["HEIMDALL_CONFIGS"] = str(scratch / "configs")
    try:
        code = cli.main(["run", str(config / "rec.toml"), "--plain", "--rerun"])        # its point runs, however it last ran
    finally:
        os.environ.pop("HEIMDALL_CONFIGS", None)
    (entry,) = runs.entries()
    assert entry.config.endswith("rec.toml") and entry.argv[:2] == ["run", str(config / "rec.toml")]
    assert (entry.code, entry.verdict) == (code, runs.VERDICTS[code]) and entry.records
    assert entry.detached is False and entry.log is None
    assert entry.counts == {"done": 1, "failed": 0, "stopped": 0, "warned": 0}          # its points (V202)
    told = (Path(entry.records[0]) / "run.jsonl").read_text(encoding="utf-8").splitlines()   # the run's own log
    assert json.loads(told[0])["state"] == "started" and json.loads(told[-1])["state"] == "finished"


#: What `runs.state` printed for each entry below, before the state became a value: the text is the screen's, unchanged.
TEXTS = [
    ({"finished": 2.0, "code": 0, "verdict": "done"}, "done", "done"),
    ({"finished": 2.0, "code": 1, "verdict": "failed"}, "failed", "failed"),
    ({"finished": 2.0, "code": 3, "verdict": "exit 3"}, "exit 3", "exit"),
    ({"finished": 2.0, "code": 2, "verdict": "not run: no such file"}, "not run: no such file", "not run"),
    ({"finished": 2.0, "code": 2, "verdict": "the runner failed: KeyError: 'a'"}, "the runner failed: KeyError: 'a'", "not run"),
    ({"finished": 2.0, "code": 137, "verdict": "killed by signal 9"}, "killed by signal 9", "exit"),
    ({"finished": 2.0, "code": 6, "verdict": "stopped"}, "stopped", "stopped"),
    ({"finished": 2.0, "code": 0}, "done", "done"),
    ({"finished": 2.0, "code": 9}, "ended", "ended"),
    ({"finished": 2.0, "code": 6, "state": "paused", "verdict": "paused"}, "paused", "paused"),
    ({"finished": 2.0, "code": 6, "state": "paused", "verdict": "paused", "resumed_by": "y"}, "paused, resumed", "paused"),
    ({"finished": 2.0, "code": 6, "state": "paused", "verdict": "paused", "forgotten": 3.0}, "paused, forgotten", "paused"),
    ({"finished": 2.0, "code": 2, "verdict": "forgotten"}, "forgotten", "forgotten"),
    ({"queued": True, "queued_to": "x"}, "queued", "queued"),
    ({"queued": True, "held": True, "queued_to": "x"}, "held", "held"),
    ({"pstart": "1"}, "lost", "lost"),
    ({"host": "elsewhere"}, "on elsewhere", "unknown"),
    ({"pidns": "pid:[1]"}, "in another PID namespace", "unknown"),
    ({"kind": "cluster"}, "submitted", "submitted"),
    ({"kind": "cluster", "verdict": "cancelled", "finished": 2.0}, "cancelled", "cancelled"),
    ({}, "running", "live"),
    ({"stage": "plotting"}, "plotting", "live"),
    ({"stage": "reporting"}, "reporting", "live"),
]


@pytest.mark.parametrize("fields, text, word", TEXTS, ids=[t for _, t, _ in TEXTS])
def test_a_state_prints_as_it_always_did_and_has_a_word_of_its_own(fields, text, word):
    entry = runs.RunEntry.parse({**runs.here(), "id": "x", "started": 1.0, **fields})
    got = runs.state_of(entry)
    assert (got.text, str(got), runs.state(entry)) == (text, text, text)
    assert got.word == word and word in runs.STATES
    assert got.stage == (fields.get("stage", "running") if word == "live" else "")       # a live run's, and only its


def test_a_running_run_this_process_cannot_reach_says_so_and_is_still_running():
    got = runs.state_of(runs.RunEntry.parse({**runs.here(), "id": "x", "netns": "net:[1]"}), live={})
    assert (got.word, got.reachable, got.text) == ("live", False, "running (not reachable from here)")


def test_an_entrys_word_never_comes_from_its_display_text(monkeypatch):
    monkeypatch.setattr(runs.RunState, "text", property(lambda self: "something else entirely"))
    entry = runs.RunEntry.parse({**runs.here(), "id": "x", "finished": 2.0, "code": 6, "state": "paused", "verdict": "paused",
                                 "forgotten": 3.0})
    got = runs.state_of(entry)
    assert (got.word, got.forgotten, got.holds, got.gives_turn) == ("paused", True, True, False)


def test_runs_state_takes_forgotten_and_a_verdict_that_is_more_than_a_word(capsys):
    a, b, c = runs.new_id(), runs.new_id(), runs.new_id()
    for run_id in (a, b, c):
        runs.begin(run_id, {"config": "/w/configs/P/a.toml", "configurations": ["one"], "work": "/w"})
    runs.finish(a, 2, "forgotten", left_queue=True, queued=False)
    runs.finish(b, 2, "not run: no such file")
    runs.finish(c, 0)
    for wanted, ids in (("forgotten", [a]), ("not run", [b]), ("done", [c])):
        assert cli.main(["runs", "--10", "--state", wanted]) == 0
        out = capsys.readouterr().out
        assert [run_id in out for run_id in (a, b, c)] == [run_id in ids for run_id in (a, b, c)], wanted


def test_an_entry_parses_and_gives_back_the_dict_it_was_read_from(monkeypatch):
    """Every kind of entry a run writes (begun, finished, paused, queued, split out of a queue, a cluster submission, one of
    a newer Heimdall with a key this one does not know) reads as a `RunEntry` and writes back key for key."""
    monkeypatch.setattr(runs_recorder.Recorder, "EVERY", 0.0)
    ids = [runs.new_id() for _ in range(7)]
    runs.begin(ids[0], {"config": "/w/configs/P/a.toml", "configurations": ["one"], "work": "/w", "argv": ["run", "P/a"]})
    recorder = runs_recorder.Recorder(ids[0], {"one": 1})
    recorder.plan({"": 2})
    runs.finish(ids[0], 0, **{**recorder.close(), "records": ["/r/a"], "verdicts": {"": "done"}, "counts": {"done": 2}})
    runs.begin(ids[1], {})
    runs.finish(ids[1], 6, state="paused")
    runs.update(ids[1], resumed_by=ids[2], resumed=5.0)
    runs.begin(ids[2], {"queue": ids[0], "queued_to": ids[0], "queued": True})
    runs.begin(ids[3], {"queue": ids[3], "queued_to": None, "queued": False, "held": False, "began": 3.0,
                        "dispatched_from": ids[0]})
    runs.begin(ids[4], {"kind": "cluster", "config": "/w/configs/P/a.toml", "configuration": "one", "jobs": ["7", "8"],
                        "submission": "/w/s", "points": 4})
    runs.begin(ids[5], {"v": 3, "a_key_from_later": {"x": [1, 2]}})
    runs.finish(ids[6], 1)                                         # nothing begun: no file
    assert runs.entry(ids[6]) is None
    for run_id in ids[:6]:
        written = json.loads((runs.folder() / f"{run_id}.json").read_text(encoding="utf-8"))
        got = runs.entry(run_id)
        assert isinstance(got, runs.RunEntry) and got.as_dict() == written and got.id == run_id
    assert runs.entry(ids[5]).extra == {"a_key_from_later": {"x": [1, 2]}} and runs.entry(ids[5]).newer
    assert not runs.entry(ids[0]).newer and runs.entry(ids[0]).v == runs.VERSION
    split = runs.entry(ids[3])
    assert (split.queue_id, split.queued_to, split.queued, split.began, split.dispatched_from) == (ids[3], None, False, 3.0, ids[0])
    assert runs.entry(ids[0]).queue is None and runs.entry(ids[2]).queued
    built = runs.RunEntry(id="x", finished=2.0, code=0)                 # one made by hand gives its non-default fields
    assert built.as_dict() == {"id": "x", "finished": 2.0, "code": 0}


def test_a_plot_jobs_entry_keeps_its_kind_and_its_stage():
    """A plot job's entry (`kind = "plot"`, `stage = "plotting"`) reads back key for key, and an update or its end
    keeps its stage: what an older reader keeps in `extra`, this one does not lose."""
    run_id = runs.new_id()
    runs.begin(run_id, {"kind": "plot", "stage": "plotting", "config": "A/E/R", "argv": ["plot", "A/E/R"]})
    runs.update(run_id, points_completed=0)
    runs.finish(run_id, 0, verdict="done", state="done")
    written = json.loads((runs.folder() / f"{run_id}.json").read_text(encoding="utf-8"))
    got = runs.entry(run_id)
    assert got.as_dict() == written and got.kind == "plot" and written["stage"] == "plotting"
    assert runs.state_of(got).word == "done"


def test_a_plot_jobs_command_is_drawn_again_whole():
    """`runs.again` of a plot job: its argv as typed, without its worker's `--worker <id>` and a `--detach`, then
    `--detach`; a drawing has no `--rerun` to carry."""
    entry = runs.RunEntry(id="x", kind="plot", argv=["plot", "A/E/R", "--sets", "s", "--detach", "--worker", "x"])
    assert runs.again(entry) == ["plot", "A/E/R", "--sets", "s", "--detach"]


def test_an_entry_of_a_newer_heimdall_is_listed_and_never_acted_on(capsys, monkeypatch):
    """Written with version 3, read by a Heimdall that knows version 2: it is in the listing, marked, and every action on it
    (stop, resume, again, dispatch, forget, jobs, the prompt's keys) is refused with the same words."""
    monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: [])      # no real job of the machine's is numbered or signalled
    run_id = runs.new_id()
    runs.begin(run_id, {"v": 3, "config": "/w/configs/P/a.toml", "configurations": ["c"], "work": "/w", "argv": ["run", "P/a"],
                        "queued": True, "queue": run_id, "queued_to": "x", "checkout": "/c", "records": ["/r"]})
    old = runs.new_id()
    runs.begin(old, {"v": 1, "config": "/w/configs/P/b.toml", "configurations": ["c"], "work": "/w"})
    runs.update(old, finished=2.0, code=1, verdict="failed")
    assert runs.entry(run_id).newer and not runs.entry(old).newer and runs.entry(run_id).v == 3
    assert cli.main(["runs", "--10"]) == 0
    out = capsys.readouterr().out
    assert "queued (newer Heimdall)" in out and "failed (newer Heimdall)" not in out
    for argv in (["runs", "--resume", "1"], ["runs", "--again", run_id], ["runs", "--dispatch", run_id],
                 ["runs", "--forget", run_id], ["runs", "--jobs", "1", "2"], ["runs", "-i", run_id],
                 ["stop", "1"], ["runs", "-s", "1"]):
        assert cli.main(argv) == 2, argv
        err = capsys.readouterr().err
        assert "this entry is from a newer Heimdall" in err and "act on it from the checkout that started it" in err, argv
    assert not runs.queue_file(run_id).exists()                    # nothing was asked of it
    assert cli.main(["runs", "--again", old]) in (0, 2)             # an old entry is acted on as before: its own errors only
    assert "newer Heimdall" not in capsys.readouterr().err


def test_a_pids_start_time_falls_back_to_ps_where_proc_cannot_be_read(monkeypatch):
    """Without /proc (macOS) the start text is `ps -o lstart=`'s; a pid reused by another process has another text and is
    not alive; a `ps` that fails, is missing or prints nothing gives ""."""
    monkeypatch.setattr(runs, "_read", lambda path: "")
    asked = []

    def ps(says, code=0):
        def run(argv, **kw):
            asked.append(argv)
            return subprocess.CompletedProcess(argv, code, stdout=says, stderr="")
        return run

    monkeypatch.setattr(runs.subprocess, "run", ps("Mon Nov  9 10:00:00 2026\n"))
    assert runs.started_at(os.getpid()) == "Mon Nov  9 10:00:00 2026" and asked[0][:3] == ["ps", "-o", "lstart="]
    mine = runs.RunEntry.parse({**runs.here(), "id": "x"})
    assert mine.pstart == "Mon Nov  9 10:00:00 2026" and runs.alive(mine) is True
    other = runs.RunEntry.parse({**runs.here(), "id": "x", "pstart": "Tue Nov 10 11:00:00 2026"})
    assert runs.alive(other) is False and runs.state(other) == "lost"            # the pid is another process's now
    monkeypatch.setattr(runs.subprocess, "run", ps("", code=1))
    assert runs.started_at(os.getpid()) == ""
    monkeypatch.setattr(runs.subprocess, "run", ps("\n"))
    assert runs.started_at(os.getpid()) == ""

    def missing(argv, **kw):
        raise FileNotFoundError("ps")

    monkeypatch.setattr(runs.subprocess, "run", missing)
    assert runs.started_at(os.getpid()) == ""


def test_a_history_list_is_ordered_by_when_each_run_ended_and_a_lost_one_by_its_log(tmp_path):
    day = time.mktime((2026, 11, 9, 8, 0, 0, 0, 0, -1))
    base = {"kind": "run", "config": "/w/configs/P/a.toml", "configurations": ["c"]}
    long_one = runs.RunEntry.parse({**base, "id": "20261109-080000-pp-aaaa", "started": day, "finished": day + 6 * 3600,
                                    "verdict": "done"})
    short_one = runs.RunEntry.parse({**base, "id": "20261109-090000-pp-bbbb", "started": day + 3600,
                                     "finished": day + 2 * 3600, "verdict": "failed"})
    log = tmp_path / "lost.log"
    log.write_text("x\n", encoding="utf-8")
    os.utime(log, (day + 4 * 3600, day + 4 * 3600))
    lost = runs.RunEntry.parse({**base, **runs.here(), "id": "20261109-100000-pp-cccc", "started": day + 2 * 3600, "pid": 2 ** 22 + 7,
                                "pstart": 1.0, "log": str(log)})
    lines = house_status.runs_listing([long_one, short_one, lost], [], {}, now=day + 7 * 3600, limit=5)
    heads = [line.split()[0] for line in lines if line.startswith("20261109-")]
    assert heads == [short_one.id, lost.id, long_one.id]                   # by their ends: 10:00, ~12:00, 14:00
    times = [line for line in lines if line.startswith("    11-09 ")]
    assert times == ["    11-09 09:00 · 1h 00m · failed 10:00", "    11-09 10:00 · 2h 00m · lost ~12:00",
                     "    11-09 08:00 · 6h 00m · done 14:00"]
    latest = house_status.runs_listing([long_one, short_one, lost], [], {}, now=day + 7 * 3600, limit=1)
    assert [line.split()[0] for line in latest if line.startswith("20261109-")] == [long_one.id]   # the latest to end


def test_a_lost_run_without_a_log_ends_at_its_entrys_last_write_never_now(tmp_path):
    when = time.localtime(time.time() - 2 * 86400)         # two days ago at 08:00: inside KEEP_DAYS whatever today is (I-248)
    day = time.mktime((when.tm_year, when.tm_mon, when.tm_mday, 8, 0, 0, 0, 0, -1))
    stamp, md = time.strftime("%Y%m%d", time.localtime(day)), time.strftime("%m-%d", time.localtime(day))
    base = {"kind": "run", "config": "/w/configs/P/a.toml", "configurations": ["c"], **runs.here()}
    run_id = runs.new_id(day)
    runs.begin(run_id, {**base, "started": day, "pid": 2 ** 22 + 7, "pstart": 1.0})
    os.utime(runs.folder() / f"{run_id}.json", (day + 3600, day + 3600))      # its last progress, an hour in
    lost = runs.entry(run_id)
    done = runs.RunEntry.parse({**base, "id": f"{stamp}-090000-pp-bbbb", "started": day + 1800, "finished": day + 2 * 3600,
                                "verdict": "done"})
    lines = house_status.runs_listing([lost, done], [], {}, now=day + 2 * 86400, limit=5)
    assert [line.split()[0] for line in lines if line.startswith(f"{stamp}-")] == [run_id, done.id]   # not last: not now
    assert f"    {md} 08:00 · 1h 00m · lost ~09:00" in lines
    (runs.folder() / f"{run_id}.json").unlink()
    assert house_status.ended_at(lost, runs.RunState("lost")) == (day, True)        # nothing left of it: its start


def test_a_run_is_named_by_its_form_alone(monkeypatch):
    """Digits are the live [N], never an id's tail nor a guess from the size; `pid:`/`p:` a live worker; `id:` or text
    with a letter or a dash an id, whole or its tail, never a substring; any other text is refused with the forms."""
    now = time.time()
    workers = [("h1", {"pid": 2 ** 22 + 11, "started": now + 5}), ("h2", {"pid": 2 ** 22 + 12, "started": now + 6})]
    monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: list(workers))
    first = "20261114-093000-lab-5322"
    runs.begin(first, {"config": "/w/configs/P/a.toml", "configurations": ["c"], "work": "/w", "started": now + 1})
    paused = "20261114-093100-lab-e17e"
    runs.begin(paused, {"config": "/w/configs/P/b.toml", "configurations": ["c"], "work": "/w", "started": now + 2,
                        "pid": 2 ** 22 + 13})
    runs.update(paused, finished=now + 3, state="paused", verdict="paused")
    for twin in ("20261114-093200-lab-0e17", "20261114-093300-lab-1e17"):
        runs.begin(twin, {"config": "/w/configs/P/c.toml", "work": "/w", "pid": 2 ** 22 + 14})
        runs.update(twin, finished=now + 4, code=0, verdict="done")
    listed = [e.id for e, _ in house_status.live_entries(runs.entries(), house_status.live_runs())]
    assert len(listed) == 4 and listed[0] == first
    for typed in ("1", " 1 ", "id:5322", "lab-5322", first, "id:" + first):
        assert session_jobs.run_ref(typed)[0].id == first, typed
    assert session_jobs.run_ref("2")[0].id == paused and session_jobs.run_ref("2")[2] == 2
    assert session_jobs.run_ref("e17e")[0].id == paused and session_jobs.run_ref("e17e")[2] == 2
    entry, state, number = session_jobs.run_ref(f"pid:{2 ** 22 + 12}")
    assert entry.pid == 2 ** 22 + 12 and number == 4 and state.word == "live"
    assert session_jobs.run_ref(f"p:{2 ** 22 + 11}")[2] == 3
    with pytest.raises(cli.HeimdallError) as refused:
        session_jobs.run_ref("5322")                                     # past the current list: refused, the id hinted
    assert refused.value.message.startswith("no run [5322] in the current list") and refused.value.hint.startswith(f"id:5322 is the run {first}; the current list: [1] {first}")
    with pytest.raises(cli.HeimdallError) as refused:
        session_jobs.run_ref("1114")                                     # only a date holds it: no id ends in it
    assert refused.value.message.startswith("no run [1114] in the current list") and "id:" not in refused.value.hint
    with pytest.raises(cli.HeimdallError, match="no run '0930'"):
        session_jobs.run_ref("id:0930")                                  # a substring, not a tail
    with pytest.raises(cli.HeimdallError) as refused:
        session_jobs.run_ref("e17")                                      # two ids end in it: listed
    assert "2 runs match 'e17'" in refused.value.message and refused.value.hint == "name more of it"
    with pytest.raises(cli.HeimdallError, match="a paused run has no worker"):
        session_jobs.run_ref(f"pid:{2 ** 22 + 13}")
    with pytest.raises(cli.HeimdallError, match="no run of pid 7 in the current list"):
        session_jobs.run_ref("pid:7")
    for typed in ("p12", "pid12", "pid:", "p:", "id:", "", "pid:x1"):
        with pytest.raises(cli.HeimdallError, match="a job is N, pid:N or id:<tail>"):
            session_jobs.run_ref(typed)


@pytest.mark.parametrize("option", ["--resume", "--forget", "--dispatch", "--again", "--resume-queue", "-i", "-w", "-s",
                                    "--jobs", "--queued-to"])
@pytest.mark.parametrize("form", ["number", "pid", "id"])
def test_every_option_that_names_a_run_takes_every_form(monkeypatch, capsys, option, form):
    """`runs --resume/--forget/--dispatch/--again/--resume-queue/-i/-w/-s/--jobs` and `run --queued-to` reach the same
    run by its [N], its worker's pid and its id's tail, through the one resolver."""
    monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: [])
    target = runs.new_id()
    runs.begin(target, {"config": "/w/configs/P/a.toml", "configurations": ["c"], "work": "/w"})
    reached = []
    real = session_jobs.run_ref

    def recorded(ref, live=None):
        got = real(ref, live)
        reached.append(got[0].id)
        return got

    monkeypatch.setattr(session_jobs, "run_ref", recorded)
    monkeypatch.setattr(session_queue, "run_ref", recorded)
    monkeypatch.setattr(cli_runs, "relaunch_entry", lambda entry, ref, resuming, *a, **k: 0)
    monkeypatch.setattr(runs, "spawn", lambda argv, run_id, log: subprocess.Popen(["true"]))
    typed = {"number": "1", "pid": f"pid:{os.getpid()}", "id": "id:" + target[-4:]}[form]
    argv = (["run", "Demo/jets", "single", "--queued-to", typed] if option == "--queued-to" else
            ["runs", "--jobs", typed, "2"] if option == "--jobs" else ["runs", option, typed])
    import signal
    kept = signal.signal(signal.SIGUSR2, signal.SIG_IGN)                # --jobs signals this test's own process
    try:
        cli.main(argv)
    finally:
        signal.signal(signal.SIGUSR2, kept)
    capsys.readouterr()
    assert reached and reached[0] == target, (argv, reached)


def _in_state(state: str) -> str:
    """A scratch registry entry in one of the prompt's states, as the registry writes it (read back by RunEntry.parse)."""
    head = runs.new_id()
    runs.begin(head, {"config": "/w/configs/P/h.toml", "configurations": ["c"]})
    if state == "running":
        return head
    run_id = runs.new_id()
    if state in ("queued", "held"):
        runs.begin(run_id, {"config": "/w/configs/P/q.toml", "queue": head, "queued_to": head, "queued": True,
                            "held": state == "held"})
        return run_id
    runs.begin(run_id, {"config": "/w/configs/P/e.toml", "configurations": ["c"]})
    if state == "paused":
        runs.finish(run_id, 6, state="paused")
    else:
        runs.finish(run_id, *{"failed": (1,), "stopped": (6,), "cancelled": (2, "cancelled")}[state])
    return run_id


#: The audit's 3.7 table, as round 01 decided it: each (state, verb) either offered by the prompt (its key), or refused
#: by the command with its way on (the hint's words). A cell the table leaves empty is neither offered nor tested.
OFFERED = {"running": "wsjp", "queued": "cdp", "held": "cdp", "paused": "rf", "failed": "a", "stopped": "a",
           "cancelled": ""}
REFUSED = [("running", "cancel", "heimdall runs -s pid:"), ("running", "forget", "heimdall runs shows the current list"),
           ("running", "dispatch", "heimdall runs lists the queues"), ("running", "prioritise", None),
           ("running", "again", None),
           ("queued", "stop", "heimdall runs --cancel"), ("queued", "forget", "heimdall runs --cancel"),
           ("queued", "watch", "heimdall runs --dispatch"), ("held", "stop", "heimdall runs --cancel"),
           ("paused", "stop", "heimdall runs --resume"), ("paused", "watch", "heimdall runs --resume"),
           ("queued", "pause", "heimdall runs --cancel"), ("paused", "pause", "heimdall runs --resume"),
           ("failed", "pause", "heimdall runs lists what runs")]


def _command(verb: str):
    """The command a verb is, called as `heimdall runs` calls it (`-s` and `-w` resolve their job by job_at)."""
    return {"cancel": session_jobs.cancel_run, "forget": session_jobs.forget_run, "dispatch": session_jobs.dispatch_run,
            "prioritise": session_jobs.prioritise_run, "again": cli_runs.again_run, "pause": cli_runs.pause_run,
            "stop": lambda ref: cli_runs.job_at(ref, "stopped"), "watch": lambda ref: cli_runs.job_at(ref, "watched")}[verb]


@pytest.mark.parametrize("state", list(OFFERED))
def test_the_prompt_offers_each_states_verbs_from_one_table_and_each_key_calls_its_command(state, monkeypatch):
    run_id = _in_state(state)
    entry, shown, number = session_jobs.run_ref(run_id)
    keys = cli_runs.offered(entry, shown, number)
    assert keys == [*OFFERED[state], "q"]
    called = []
    for name in ("watch_job", "stop_job", "set_jobs", "cancel_run", "dispatch_run", "prioritise_run", "resume_run",
                 "forget_run", "again_run", "pause_run"):
        monkeypatch.setattr(session_jobs if hasattr(session_jobs, name) else cli_runs, name,
                            lambda *a, name=name, **k: called.append(name) or 0)
    monkeypatch.setattr(cli_runs, "_found", lambda *a: (entry, ("heimdall-watch-x", {})))     # the job and its socket
    want = {"watch": "watch_job", "stop": "stop_job", "set jobs": "set_jobs", "cancel": "cancel_run",
            "dispatch": "dispatch_run", "prioritise": "prioritise_run", "pause": "pause_run", "resume": "resume_run",
            "forget": "forget_run", "run again": "again_run"}
    for key, verb, word, handler in cli_runs.VERBS[cli_runs.prompt_state(entry, shown, number)]:
        called.clear()
        assert handler(entry, number, True, lambda text: "2") == 0
        assert called[-1] == want[verb], (state, key)


@pytest.mark.parametrize("state, verb, hint", REFUSED)
def test_a_verb_the_table_refuses_is_refused_with_its_way_on(state, verb, hint):
    run_id = _in_state(state)
    entry, shown, number = session_jobs.run_ref(run_id)
    offered = {v for _, v, _, _ in cli_runs.VERBS[cli_runs.prompt_state(entry, shown, number)]}
    assert {"again": "run again", "stop": "stop"}.get(verb, verb) not in offered      # by verb: p is pause or prioritise
    with pytest.raises(cli.HeimdallError) as refused:
        _command(verb)(run_id)
    if hint:
        assert hint in f"{refused.value.message} {refused.value.hint}"


@pytest.mark.parametrize("alias, form", [
    (["watch", "3", "--plain"], ["runs", "-w", "3", "--plain"]), (["watch"], ["runs", "-w"]),
    (["watch", "--file", "status.jsonl"], ["runs", "-w", "--file", "status.jsonl"]),
    (["stop", "pid:7", "--hold", "--no-wait"], ["runs", "-s", "pid:7", "--hold", "--no-wait"]), (["stop"], ["runs", "-s"]),
])
def test_the_alias_watch_and_stop_call_what_runs_w_and_runs_s_call(monkeypatch, alias, form):
    calls = []
    monkeypatch.setattr(cli_runs, "watch_named", lambda *a: calls.append(("watch_named", a)) or 0)
    monkeypatch.setattr(cli_runs, "stop_named", lambda *a: calls.append(("stop_named", a)) or 0)
    assert cli.main(alias) == 0 and cli.main(form) == 0
    assert len(calls) == 2 and calls[0] == calls[1], calls
    commands = cli_parse.parser()._subparsers._group_actions[0]
    said = commands.helps                                  # watch and stop are out of the listing (V487)
    assert said[alias[0]].startswith(f"heimdall runs -{alias[0][0]} [JOB]: ")


@pytest.mark.parametrize("unreachable, said", [
    ("cluster", "is a cluster submission: its jobs are on Slurm's nodes"),
    ("namespace", "is another PID namespace's (a container's): a signal from here could reach another process"),
    ("newer", "this entry is from a newer Heimdall"),
])
def test_stop_job_refuses_what_is_unreachable_each_in_its_one_text_and_signals_nothing(monkeypatch, unreachable, said):
    run_id = runs.new_id()
    runs.begin(run_id, {"config": "/w/configs/P/a.toml", "configurations": ["c"],
                        **{"cluster": {"kind": "cluster"}, "namespace": {"pidns": "pid:[another]"}, "newer": {"v": 99}}[unreachable]})
    entry = runs.entry(run_id)
    assert (entry.cluster, entry.newer, entry.pidns == "pid:[another]") == (unreachable == "cluster", unreachable == "newer",
                                                                           unreachable == "namespace")
    hello = {"k": "hello", "pid": os.getpid(), "id": run_id, "pidns": entry.pidns}
    signalled = []
    monkeypatch.setattr(cli.os, "kill", lambda pid, sig: signalled.append(sig))
    with pytest.raises(cli.HeimdallError) as refused:
        cli_runs.stop_job(entry, ("heimdall-watch-x", hello), False, False)
    assert said in refused.value.message and signalled == []


def test_heimdall_runs_json_has_a_key_per_column(capsys, monkeypatch):
    """`runs --json` against a scratch registry of three entries: the same runs as the listing, a row each."""
    import json
    now = time.time()
    ids = []
    for i in range(3):
        run_id = runs.new_id(now - (3 - i) * 60)
        runs.begin(run_id, {"config": f"/w/configs/P/run{i}.toml", "work": "/w", "started": now - (3 - i) * 60})
        runs.finish(run_id, 1 if i == 1 else 0)
        ids.append(run_id)
    monkeypatch.setattr(runs, "entries", lambda: [runs.entry(run_id) for run_id in ids])
    monkeypatch.setattr(house_status, "live_runs", lambda: [])
    assert cli.main(["runs", "--5", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["id"] for r in rows] == ids and all(set(r) == {k for k, _ in house_status.RUNS_COLUMNS} for r in rows)
    assert [r["state"].split()[0] for r in rows] == ["done", "failed", "done"] and rows[0]["config"] == "/w/configs/P/run0.toml"


def test_live_runs_counts_only_the_sockets_of_its_own_registry(monkeypatch, tmp_path):
    """V445: a real hub made while HEIMDALL_RUNS named another registry (a user's run, seen from a test's) is not in
    live_runs; one of this registry is; a greeting with no registry (an older Heimdall) counts only for the default."""
    from runner import events
    ours = Hub({"config": "/w/configs/P/a.toml", "configurations": ["one"]}, name=f"heimdall-watch-{os.getpid()}-31")
    monkeypatch.setenv("HEIMDALL_RUNS", str(tmp_path / "elsewhere"))
    theirs = Hub({"config": "/w/configs/P/b.toml", "configurations": ["two"]}, name=f"heimdall-watch-{os.getpid()}-32")
    monkeypatch.undo()
    try:
        assert theirs.greeting["registry"] == str(tmp_path / "elsewhere") and ours.greeting["registry"] == str(runs.folder())
        names = [name for name, _ in house_status.live_runs()]
        assert ours.name in names and theirs.name not in names
        old = dict(theirs.greeting)
        del old["registry"]
        monkeypatch.setattr(house_status, "hubs", lambda: [theirs.name])
        monkeypatch.setattr(house_status, "greeting", lambda name: old)
        assert house_status.live_runs() == []                             # this registry is a test's, not the default
        monkeypatch.setattr(house_status, "himinbjorg", lambda: runs.folder().parent)   # as if it were the default
        assert runs.folder().name == "runs" and [name for name, _ in house_status.live_runs()] == [theirs.name]
    finally:
        ours.close()
        theirs.close()


def _entries(*rows: dict) -> list[runs.RunEntry]:
    return [runs.RunEntry.parse({"kind": "run", **row}) for row in rows]


def test_a_chain_is_its_attempts_in_order_new_form_and_old():
    """A run is a chain of attempts: new entries by their `chain` and `attempt`; an old one by its
    `resumed_by` links, walked both ways; an old `--again`, which wrote no link, a chain of its own."""
    new = _entries({"id": "a1", "chain": "a1", "attempt": 1, "started": 1.0, "resumed_by": "a2"},
                   {"id": "a3", "chain": "a1", "attempt": 3, "started": 3.0},
                   {"id": "a2", "chain": "a1", "attempt": 2, "started": 2.0, "resumed_by": "a3"})
    old = _entries({"id": "b1", "started": 4.0, "resumed_by": "b2"}, {"id": "b2", "started": 5.0},
                   {"id": "c1", "started": 6.0})
    every = new + old
    by = {e.id: e for e in every}
    assert [e.id for e in runs.chain_of(every, by["a2"])] == ["a1", "a2", "a3"]
    assert [e.id for e in runs.chain_of(every, by["b2"])] == ["b1", "b2"]
    assert [e.id for e in runs.chain_of(every, by["c1"])] == ["c1"]
    assert runs.chain_id(every, by["a3"]) == "a1" and runs.chain_id(every, by["b2"]) == "b1"
    mixed = every + _entries({"id": "b3", "chain": "b1", "attempt": 3, "started": 7.0})   # an old chain resumed anew
    assert [e.id for e in runs.chain_of(mixed, by["b1"])] == ["b1", "b2", "b3"]


def test_a_given_id_carries_its_chain_into_its_entry(monkeypatch):
    """The relauncher hands a new attempt its id and its chain (HEIMDALL_CHAIN, "<chain> <attempt>"), both taken out
    of the environment; a first launch is attempt 1 of a chain of its own id."""
    first = runs.new_id()
    runs.begin(first, {})
    assert (runs.entry(first).chain, runs.entry(first).attempt) == (first, 1)
    given = runs.new_id()
    monkeypatch.setenv(runs.ID_VAR, given)
    monkeypatch.setenv(runs.CHAIN_VAR, f"{first} 2")
    assert runs.given_id() == given
    assert runs.ID_VAR not in os.environ and runs.CHAIN_VAR not in os.environ
    runs.begin(given, {})
    assert (runs.entry(given).chain, runs.entry(given).attempt) == (first, 2)
    monkeypatch.setenv(runs.CHAIN_VAR, "not a chain")              # a malformed hand-over starts a chain of its own
    other = runs.given_id()
    runs.begin(other, {})
    assert (runs.entry(other).chain, runs.entry(other).attempt) == (other, 1)


def _chain_of_three(now: float) -> tuple[str, str, str, str]:
    """A run paused, resumed (it stopped), then run again (done); and a run of one attempt."""
    first, second, third, lone = (runs.new_id(now - s) for s in (9000, 6000, 3000, 2000))
    runs.begin(first, {"config": "/w/configs/P/a.toml", "work": "/w", "started": now - 9000})
    runs.finish(first, 6, state="paused")
    runs.update(first, finished=now - 8000, resumed_by=second, resumed=now - 6000)
    runs._given_chains[second] = (first, 2)
    runs.begin(second, {"config": "/w/configs/P/a.toml", "work": "/w", "started": now - 6000})
    runs.finish(second, 6)
    runs.update(second, finished=now - 5000)
    runs._given_chains[third] = (first, 3)
    runs.begin(third, {"config": "/w/configs/P/a.toml", "work": "/w", "started": now - 3000})
    runs.finish(third, 0)
    runs.update(third, finished=now - 2500)
    runs.begin(lone, {"config": "/w/configs/P/b.toml", "work": "/w", "started": now - 2000})
    runs.finish(lone, 0)
    runs.update(lone, finished=now - 1000)
    return first, second, third, lone


def test_a_history_list_shows_a_run_once_with_its_attempts():
    """A history list is a list of runs: a chain's latest attempt, with an `attempts:` line under its time line; a run
    of one attempt has none, and `--5` counts runs."""
    now = time.time()
    first, second, third, lone = _chain_of_three(now)
    found = [runs.entry(i) for i in (first, second, third, lone)]
    lines = house_status.runs_listing(found, [], {}, now=now, limit=5)
    heads = [line.split()[0] for line in lines[1:] if line and not line.startswith(" ")]
    assert heads == [third, lone]
    stamp = lambda t: time.strftime("%m-%d %H:%M", time.localtime(t))   # noqa: E731
    attempts = [line for line in lines if line.startswith("    attempts: ")]
    assert attempts == [f"    attempts: 1 paused {stamp(now - 8000)} · 2 stopped {stamp(now - 5000)} · "
                        f"3 done {stamp(now - 2500)}"]
    assert lines.index(attempts[0]) == lines.index(next(line for line in lines if line.startswith(third))) + 2
    one = house_status.runs_listing(found, [], {}, now=now, limit=1)                # --1 counts runs, not attempts
    assert [line.split()[0] for line in one[1:] if line and not line.startswith(" ")] == [lone]
    rows = house_status.runs_rows(found, [], {}, now=now, limit=5)
    assert [(r["id"], r["chain"], r["attempt"]) for r in rows] == [(third, first, 3), (lone, lone, 1)]
    assert [(a["id"], a["state"]) for a in rows[0]["attempts"]] == [(first, "paused"), (second, "stopped"), (third, "done")]
    assert {"chain", "attempt", "attempts"} <= {key for key, _ in house_status.RUNS_COLUMNS}


def test_a_chains_id_names_its_latest_attempt_and_a_chain_is_pruned_whole():
    """`id:<t>` naming a run's id names its latest attempt; any other attempt's id names that attempt. A chain is pruned
    once its last attempt ended KEEP_DAYS ago, never in part."""
    now = time.time()
    first, second, third, lone = _chain_of_three(now)
    live = []
    assert session_jobs.run_ref(f"id:{first}", live)[0].id == third
    assert session_jobs.run_ref(first[-6:], live)[0].id == third             # its tail (a dash: never a [N])
    assert session_jobs.run_ref(f"id:{second}", live)[0].id == second
    month = runs.KEEP_DAYS * 86400
    runs.update(first, started=now - month - 9000, finished=now - month - 8000)
    runs.update(second, started=now - month - 6000, finished=now - month - 5000)
    runs.prune(now)
    assert {e.id for e in runs.entries(now)} >= {first, second, third}       # its last attempt is young: all kept
    runs.update(third, started=now - month - 3000, finished=now - month - 2500)
    runs.prune(now)
    assert {e.id for e in runs.entries(now)} & {first, second, third} == set()
    assert runs.entry(lone) is not None


def test_the_queue_lock_is_this_user_s_a_day_old_temporary_file_is_pruned_and_the_greeting_resolved(tmp_path, monkeypatch):
    import os as osmod
    with runs.queue_lock():
        pass
    assert (runs.folder() / f".queue.{osmod.getuid()}.lock").is_file()
    old, fresh = runs.folder() / "x.json.1.2.tmp", runs.folder() / "y.json.1.2.tmp"
    for left in (old, fresh):
        left.write_text("{", encoding="utf-8")
    two_days = time.time() - 2 * 86400
    osmod.utime(old, (two_days, two_days))
    runs.prune()
    assert not old.exists() and fresh.exists()
    fresh.unlink()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv(runs.RUNS_VAR, "relative-runs")
    hub = Hub({}, name=f"heimdall-watch-test-{osmod.getpid()}-resolved")
    try:
        assert hub.greeting["registry"] == str(tmp_path / "relative-runs")
    finally:
        hub.close()


def test_a_field_written_from_outside_survives_the_recorder_s_next_write():
    run_id = runs.new_id()
    runs.begin(run_id, {"configuration_serials": {}})
    recorder = runs_recorder.Recorder(run_id)
    recorder.plan({"": 3})                                            # a write of its own
    runs.update(run_id, held=True)                                    # another writer's field
    recorder.plan({"": 4})
    entry = runs.entry(run_id)
    assert entry.held and entry.points_total == 4


def test_runs_pause_sends_a_running_job_sigusr1_once(monkeypatch, capsys):
    run_id = _in_state("running")
    sent = []
    monkeypatch.setattr(cli_runs.os, "kill", lambda pid, sig: sent.append((pid, sig)))
    assert cli_runs.pause_run(run_id) == 0
    assert [s for s in sent if s[1]] == [(os.getpid(), cli_runs.signal.SIGUSR1)]           # 0: the liveness probe
    assert "pausing: no point more starts" in capsys.readouterr().out


def test_a_job_alone_is_runs_i_and_is_refused_beside_an_action(monkeypatch):
    seen = []
    monkeypatch.setattr(cli_runs, "act_on", lambda ref, titles, plain=False: seen.append(ref) or 0)
    assert cli.main(["runs", "3"]) == 0 and cli.main(["runs", "-i", "3"]) == 0 and seen == ["3", "3"]
    assert cli.main(["runs", "3", "--5"]) != 0 and seen == ["3", "3"]


@pytest.mark.parametrize("argv, said", [(["runs", "--queued-to", "2"], "--queued-to goes with --resume or --again"),
                                        (["runs", "--again", "x-1", "--priority"], "--priority goes with --queued-to")])
def test_queued_to_and_priority_on_runs_go_with_a_relaunch(argv, said, capsys):
    assert cli.main(argv) != 0 and said in capsys.readouterr().err


def test_again_and_resume_queue_the_relaunch_behind_the_named_run_never_its_own_chain(monkeypatch):
    head = _in_state("running")
    ended = _in_state("failed")
    paused = _in_state("paused")
    calls = []
    monkeypatch.setattr(cli_runs, "relaunch_entry", lambda entry, ref, resuming, **k: calls.append((entry.id, resuming, k)) or 0)
    assert cli_runs.again_run(ended, head, True) == 0
    assert calls[-1][0] == ended and calls[-1][2]["after"] == head and calls[-1][2]["priority"] is True
    assert cli_runs.resume_run(paused, "id:" + head) == 0
    assert calls[-1][:2] == (paused, True) and calls[-1][2]["after"] == head and calls[-1][2]["priority"] is False
    assert cli_runs.again_run(ended) == 0 and calls[-1][2]["after"] is None
    with pytest.raises(cli.HeimdallError, match="it would wait for itself"):
        cli_runs.resume_run(paused, paused)


def test_relaunch_entry_hands_its_queue_and_priority_to_the_command(monkeypatch, tmp_path):
    work = tmp_path / "w"
    (work / "configs").mkdir(parents=True)
    program = tmp_path / "co" / "framework" / "bin" / "heimdall"
    program.parent.mkdir(parents=True)
    program.write_text("", encoding="utf-8")
    run_id = runs.new_id()
    runs.begin(run_id, {"config": str(work / "configs/P/a.toml"), "configurations": ["c"], "work": str(work),
                        "checkout": str(tmp_path / "co"), "argv": ["run", "P/a", "c"]})
    runs.finish(run_id, 1)
    ran = []
    monkeypatch.setattr(runs, "relaunch", lambda argv, where, env: ran.append(argv) or subprocess.CompletedProcess(argv, 0))
    entry = runs.entry(run_id)
    assert cli_runs.relaunch_entry(entry, run_id, False, after="20261201-x-head", from_snapshot=False, priority=True) == 0
    assert ran[-1][-3:] == ["--queued-to", "20261201-x-head", "--priority"]


def test_the_runs_ended_in_the_last_hours_come_before_the_current_list():
    base = {"kind": "run", "config": "/w/configs/P/a.toml", "configurations": ["c"]}
    now = time.mktime((2026, 12, 1, 18, 0, 0, 0, 0, -1))
    recent = runs.RunEntry.parse({**base, "id": "20261201-120000-pp-aaaa", "started": now - 6 * 3600,
                                  "finished": now - 3 * 3600, "verdict": "done"})
    old = runs.RunEntry.parse({**base, "id": "20261201-010000-pp-bbbb", "started": now - 17 * 3600,
                               "finished": now - 9 * 3600, "verdict": "failed"})
    lines = house_status.runs_listing([recent, old], [], {}, now=now, recent=house_status.RECENT_HOURS)
    assert lines[0] == "ended in the last 8 hours" and lines[-1].startswith("nothing in the current list")
    assert any(line.startswith(recent.id) for line in lines) and not any(line.startswith(old.id) for line in lines)
    assert house_status.runs_listing([recent, old], [], {}, now=now)[0].startswith("nothing in the current list on this machine")


def _aged(run_id: str, days: float) -> str:
    """An entry whose start and end are `days` ago (its finish, if any, kept a minute after its start)."""
    entry = runs.entry(run_id)
    at = time.time() - days * 86400
    runs.update(run_id, started=at, **({"finished": at + 60} if entry.finished is not None else {}))
    return run_id


def _clean_registry() -> dict[str, list[str]]:
    """A done chain of three attempts, a paused chain, an ended run a queued run waits for, a lost run, a fresh failure."""
    ids: dict[str, list[str]] = {}
    chain = runs.new_id()
    for n in range(3):
        one = chain if n == 0 else runs.new_id()
        runs.begin(one, {"config": "/w/configs/P/a.toml", "configurations": ["c"], "chain": chain, "attempt": n + 1})
        runs.finish(one, 0 if n == 2 else 6)
        ids.setdefault("done", []).append(_aged(one, 3))
    paused = runs.new_id()
    runs.begin(paused, {"config": "/w/configs/P/p.toml", "configurations": ["c"]})
    runs.finish(paused, 6, state="paused")
    ids["paused"] = [_aged(paused, 3)]
    followed = runs.new_id()
    runs.begin(followed, {"config": "/w/configs/P/f.toml", "configurations": ["c"]})
    runs.finish(followed, 1)
    ids["followed"] = [_aged(followed, 3)]
    waiter = runs.new_id()
    runs.begin(waiter, {"config": "/w/configs/P/w.toml", "queue": followed, "queued_to": followed, "queued": True})
    ids["waiter"] = [waiter]
    lost = runs.new_id()
    runs.begin(lost, {"config": "/w/configs/P/l.toml", "configurations": ["c"], "pid": 2 ** 22 + 7})
    ids["lost"] = [_aged(lost, 3)]
    fresh = runs.new_id()
    runs.begin(fresh, {"config": "/w/configs/P/n.toml", "configurations": ["c"]})
    runs.finish(fresh, 1)
    ids["fresh"] = [fresh]
    return ids


def test_clean_removes_whole_ended_chains_and_keeps_the_going_and_the_named(capsys):
    ids = _clean_registry()
    before = sorted(p.name for p in runs.folder().glob("*.json"))          # the entries; a queue lock is none (I-235)
    assert cli.main(["runs", "--clean", "--plan"]) == 0
    out = capsys.readouterr().out
    assert sorted(p.name for p in runs.folder().glob("*.json")) == before                  # --plan removes nothing
    assert f"{ids['done'][0]} · done" in out and "3 attempts" in out and f"{ids['lost'][0]} · lost" in out
    assert f"ends heimdall runs --again {ids['lost'][0]}" in out
    assert f"kept {ids['followed'][0]} · {ids['waiter'][0]} is live and names it (queued to)" in out
    assert ids["paused"][0] not in out and ids["fresh"][0] not in out                    # going; younger than a day
    assert cli.main(["runs", "--clean", "--yes"]) == 0
    assert "removed 2 runs (4 entries)" in capsys.readouterr().out
    left = {p.stem for p in runs.folder().glob("*.json")}
    assert not left & {*ids["done"], *ids["lost"]}
    assert {*ids["paused"], *ids["followed"], *ids["waiter"], *ids["fresh"]} <= left


def test_clean_by_age_and_state_and_its_flags_alone_are_refused(capsys):
    ids = _clean_registry()
    assert cli.main(["runs", "--clean", "--all", "--state", "failed", "--plan"]) == 0
    out = capsys.readouterr().out
    assert ids["fresh"][0] in out and ids["done"][0] not in out and ids["lost"][0] not in out
    assert cli.main(["runs", "--clean", "--older", "5", "--plan"]) == 0
    assert "nothing to clean" in capsys.readouterr().out
    for flags, word in ((["--older", "2"], "--older"), (["--all"], "--all"), (["--keep-logs"], "--keep-logs"),
                        (["--plan"], "--plan"), (["--yes"], "--yes")):
        with pytest.raises(cli.HeimdallError, match=f"{word} goes with --clean"):
            cli_runs.cmd_runs(cli_parse.parse(["runs", *flags]))
    with pytest.raises(cli.HeimdallError, match="two ages"):
        cli_runs.cmd_runs(cli_parse.parse(["runs", "--clean", "--all", "--older", "2"]))


def test_clean_asks_for_its_word_and_keeps_logs_when_told(capsys):
    ids = _clean_registry()
    log = runs.log_file(ids["lost"][0])
    log.write_text("x\n", encoding="utf-8")
    assert cli_runs.clean_runs(None, False, None, True, False, False, line_reader=lambda text: "no") == 0
    assert "cancelled: nothing removed" in capsys.readouterr().out and runs.entry(ids["lost"][0]) is not None
    assert cli_runs.clean_runs(None, False, None, True, False, False, line_reader=lambda text: "clean") == 0
    assert runs.entry(ids["lost"][0]) is None and log.exists()
