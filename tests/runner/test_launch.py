"""A launch (design 29 P2.1): a local run's `launches/<stamp>/launch.json`, one a run; a run started inside a launch
joins it; an older Heimdall's `cluster/<stamp>/jobs.toml` read as it is."""

from __future__ import annotations

from pathlib import Path

from runner import cluster, launch

from test_cluster import RUN, work  # noqa: F401  (work: the fixture)


def _run(work):  # noqa: F811
    return work.root / "records" / "P" / "c" / RUN


def test_a_local_run_begins_its_own_launch(work):  # noqa: F811
    assert work.heimdall("run", "P/c", "--points", "a", "--stages", "points", "--plain").returncode == 0
    [folder] = launch.of_run(_run(work))
    made = launch.read(folder)
    assert folder.parent.name == "launches" and made["stamp"] == folder.name and made["format"] == launch.FORMAT
    assert made["scheduler"] == "local" and made["configuration"] == "three" and made["points"] == ["a"]
    assert made["phases"] == ["points"] and made["expected"] == {"points": {"local": 1}} and made["complete"] == []
    assert made["units"] == {"a": 10} and made["asks"] == {} and made["pid"] > 0
    assert cluster.submissions_of(_run(work)) == []                    # not a Slurm submission
    assert work.heimdall("run", "P/c", "--stages", "points", "--plain").returncode == 0
    second = launch.read(launch.of_run(_run(work))[-1])
    assert len(launch.of_run(_run(work))) == 2 and second["complete"] == ["a"] and second["points"] == ["b", "c"]


def test_a_run_inside_a_launch_joins_it(work):  # noqa: F811
    assert work.heimdall("run", "P/c", "--points", "a", "--stages", "points", "--plain").returncode == 0
    [folder] = launch.of_run(_run(work))
    again = work.heimdall("run", "P/c", "--points", "b", "--stages", "points", "--plain", **{launch.VAR: str(folder)})
    assert again.returncode == 0 and launch.of_run(_run(work)) == [folder]


def test_an_older_submission_is_read_as_it_is(scratch):
    run = scratch / "R"
    old = run / launch.OLD_FOLDER / "20261206-120000"
    old.mkdir(parents=True)
    (old / launch.SLURM).write_text('stamp = "20261206-120000"\nconfiguration = "one"\npoints = ["a"]\njobs = { finish = "7" }\n',
                                    encoding="utf-8")
    new = launch.begin(run, {"scheduler": "slurm", "points": ["b"]}, run / launch.FOLDER / "20261207-120000")
    (new / launch.SLURM).write_text('jobs = { finish = "8" }\n', encoding="utf-8")
    plain = launch.begin(run, {"scheduler": "local"})
    assert launch.of_run(run) == [old, new, plain] and cluster.submissions_of(run) == [old, new]
    assert launch.recorded(old) == {"stamp": "20261206-120000", "configuration": "one", "points": ["a"], "jobs": {"finish": "7"}}
    assert launch.recorded(new)["jobs"] == {"finish": "8"} and launch.recorded(new)["points"] == ["b"]
    launch.note(new, asks={"stop": True})
    assert launch.read(new)["asks"] == {"stop": True} and launch.read(new)["points"] == ["b"]
    assert not (old / launch.LAUNCH).exists()                         # never rewritten


def test_runs_watch_names_one_point(work):  # noqa: F811
    """`heimdall runs -w <A>/<E>/<R>/<point>` (design 29 P3.2): that point, from its records."""
    assert work.heimdall("run", "P/c", "--points", "a", "--stages", "points", "--plain").returncode == 0
    done = work.heimdall("runs", "-w", f"P/c/{RUN}/a")
    assert done.returncode == 0 and done.stdout.strip() == "a is not running; its last attempt: ok", done.stdout + done.stderr


def test_asks_are_counted_and_heeded_once(scratch):
    """design 29 P5.1: a run's asks in launch.json, a job's in its ask.json; a job heeds each new one as its signal."""
    from runner.stopping import Stopper
    folder = launch.begin(scratch / "R", {"scheduler": "local"})
    launch.ask(folder, "pause")
    launch.ask(folder, "jobs", count=3, force=False)
    asks = launch.asks_of(folder, "w")
    assert asks["pause"]["count"] == 1 and asks["jobs"]["count"] == 3 and launch.read(folder)["scheduler"] == "local"
    stopper, seen = Stopper(), {}
    assert stopper.heed(asks, seen) == ["pause 1", "jobs 3"] and stopper.paused and stopper.pausing and not stopper.requested
    assert stopper.heed(launch.asks_of(folder, "w"), seen) == [] and stopper.parallelism == 3   # each once
    launch.ask(folder, "stop", job="w")                                 # this job's alone
    assert stopper.heed(launch.asks_of(folder, "w"), seen) == ["stop 1"] and stopper.requested and not stopper.hard
    assert launch.asks_of(folder, "other").get("stop") is None
    launch.ask(folder, "stop", job="w")
    assert stopper.heed(launch.asks_of(folder, "w"), seen) == ["stop 2"] and stopper.hard and not stopper.paused


def test_a_stop_asked_and_rung_is_one_stop_whichever_is_heard_first(scratch):
    """`runs -s` writes the ask, then signals: the job that hears both, in either order, stops once (cleanly), not
    twice (hard); a signal with no ask (a Ctrl-C) still counts, and the next ask after it is the second."""
    import os
    import signal
    from runner.session_signals import catch_signals
    from runner.stopping import Stopper
    folder = launch.begin(scratch / "R", {"scheduler": "local"})
    for heed_first in (True, False):
        stopper = Stopper()
        previous = catch_signals(stopper)
        try:
            launch.ask(folder, "stop", job=f"w{heed_first}")
            if heed_first:
                assert stopper.heed(launch.asks_of(folder, f"w{heed_first}"), {}) == ["stop 1"]
            os.kill(os.getpid(), signal.SIGINT)                          # the bell, heard by this process's handler
            assert stopper.heed(launch.asks_of(folder, f"w{heed_first}"), {}) == []
            assert stopper.requested and not stopper.hard, heed_first
        finally:
            for signum, handler in previous.items():
                signal.signal(signum, handler)
    stopper = Stopper()
    previous = catch_signals(stopper)
    try:
        os.kill(os.getpid(), signal.SIGINT)                              # a Ctrl-C: no ask
        assert stopper.requested and not stopper.hard
        launch.ask(folder, "stop", job="c")
        launch.ask(folder, "stop", job="c")
        assert stopper.heed(launch.asks_of(folder, "c"), {}) == ["stop 2"] and stopper.hard
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)


def test_ring_asks_the_entry_s_launch_then_signals(scratch, monkeypatch):
    """`heimdall runs -s / --pause / --jobs` on a local run: the ask in its launch (the one expecting its id), then the
    signal, at once."""
    import signal
    from types import SimpleNamespace
    from runner import runs
    run = scratch / "R"
    other = launch.begin(run, {"expected": {"points": {"x-2": 1}}}, run / launch.FOLDER / "1")
    mine = launch.begin(run, {"expected": {"points": {"x-1": 1}, "finish": {"x-1": 1}}}, run / launch.FOLDER / "0")
    monkeypatch.setattr(runs, "entries", lambda: [SimpleNamespace(id="x-1", pid=4242, records=[str(run)])])
    sent = []
    monkeypatch.setattr(launch.os, "kill", lambda pid, sig: sent.append((pid, sig)))
    launch.ring(4242, "stop")
    launch.ring("4242", "jobs", count=2, force=True)
    assert sent == [(4242, signal.SIGINT), (4242, signal.SIGUSR2)]
    assert launch.read(mine)["asks"]["stop"]["count"] == 1 and launch.read(mine)["asks"]["jobs"]["count"] == 2
    assert "asks" not in launch.read(other)                             # another launch of the Run: untouched
    launch.ring(999, "pause")                                          # no entry of that pid: the bell alone
    assert sent[-1] == (999, signal.SIGUSR1)


def test_a_job_started_after_a_stop_begins_nothing(work):  # noqa: F811
    """design 29 P5.2: a Slurm task pending when its launch was asked to stop heeds it as it starts."""
    run = _run(work)
    folder = launch.begin(run, {"scheduler": "slurm"}, run / launch.FOLDER / "20261214-000000")
    launch.ask(folder, "stop", by="test")
    done = work.heimdall("run", "P/c", "--stages", "points", "--plain", **{launch.VAR: str(folder), "SLURM_JOB_ID": "7"})
    assert "asked: stop 1 (heimdall runs)" in done.stdout, done.stdout + done.stderr
    assert not any((run / "points" / p / ".complete").is_file() for p in "abc")


def test_a_run_s_account_is_its_job_s_and_its_runs_are_its_launches(work, capsys):  # noqa: F811
    """No run.jsonl: each run's account is its job's events.jsonl in its launch; heimdall log prints the latest under
    its job's name, --run 1 the launch before; [run] log runs keeps that many local launches, a live one and a Slurm
    one whatever their age."""
    work.heimdall_toml('[work]\nname = "t"\n\n[run]\nlog = { runs = 2 }\n')
    for point in ("a", "b", "c"):
        assert work.heimdall("run", "P/c", "--points", point, "--stages", "points", "--plain").returncode == 0
    run = _run(work)
    folders = launch.of_run(run)
    assert len(folders) == 2 and not (run / "run.jsonl").exists() and launch.accounts(run) == folders
    [account] = launch.events_of(folders[-1])
    assert account == folders[-1] / "jobs" / "local" / launch.EVENTS
    assert '"point": "c"' in account.read_text(encoding="utf-8")
    shown = work.heimdall("log", "P/c/" + RUN)
    assert shown.returncode == 0 and "── local ──" in shown.stdout and "   c: done" in shown.stdout and "   b:" not in shown.stdout
    before = work.heimdall("log", "P/c/" + RUN, "--run", "1")
    assert before.returncode == 0 and "   b: done" in before.stdout and "no run 2" in work.heimdall("log", "P/c/" + RUN, "--run", "2").stderr
    live = folders[0] / "jobs" / "local"
    (live / "state.json").write_text('{"state": "running"}', encoding="utf-8")         # a job heard just now: kept
    slurm = launch.begin(run, {"scheduler": "slurm"}, run / launch.FOLDER / "20000101-000000")
    (slurm / launch.SLURM).write_text("", encoding="utf-8")
    assert launch.prune(run, 0) == [folders[1]] and launch.of_run(run) == [slurm, folders[0]]


def test_a_detached_run_s_phases_are_processes_of_its_manager_heard_as_one_run(work):  # noqa: F811
    """design 29 P4.2: a worker is its run's manager: its pre, points and finish each a child of its own (a job each in
    the launch, each with its account and its state), whose events it relays: its log says one run, one verdict."""
    import json
    import time
    from runner import runs
    work.config(pre=True)
    started = work.heimdall("run", "P/c", "--detach")
    assert started.returncode == 0, started.stdout + started.stderr
    deadline = time.time() + 120
    while time.time() < deadline and not any(e.finished for e in runs.entries() if e.records):
        time.sleep(0.2)
    (entry,) = [e for e in runs.entries() if e.records]
    assert entry.finished and entry.code == 0, (entry.verdict, Path(entry.log).read_text(encoding="utf-8"))
    folder = launch.of_run(_run(work))[-1]
    made = launch.read(folder)
    assert made["entry"] == entry.id and made["phases"] == ["pre", "points", "finish"]
    jobs = {p.name: json.loads((p / "state.json").read_text(encoding="utf-8")) for p in (folder / "jobs").iterdir()}
    assert sorted(jobs) == sorted(f"{phase}-{entry.id}" for phase in ("pre", "points", "finish"))
    assert len({job["pid"] for job in jobs.values()} | {entry.pid}) == 4          # three children and their manager
    assert jobs[f"points-{entry.id}"]["done"] == ["a", "b", "c"] and all(j["state"] == "ended" for j in jobs.values())
    assert [f.parent.name for f in launch.events_of(folder)] == [f"{p}-{entry.id}" for p in ("pre", "points", "finish")]
    log = Path(entry.log).read_text(encoding="utf-8")
    assert log.count("3 done, 0 failed, 0 skipped") == 1, log
    assert entry.verdict == "done" and entry.verdicts[""] == "3 done, 0 failed, 0 skipped" and entry.counts["done"] == 4   # pre's, as one process counts it


def test_a_pause_reaches_the_running_phase_and_the_run_is_paused_with_what_it_leaves(work):  # noqa: F811
    """`heimdall runs --pause` on a managed run: the ask and the signal reach its points child, whose running point
    ends; no finish begins; the run is paused, its verdict one process's ("…; not run: …"), and the next phase never
    started."""
    import time
    from runner import runs
    from test_siblings import SLOW, _held_by, _until
    work.config(own="parallelism = 1")
    work.tool.write_text(SLOW, encoding="utf-8")
    started = work.heimdall("run", "P/c", "--detach", SLOW="3")
    assert started.returncode == 0, started.stdout + started.stderr
    (entry,) = [e for e in runs.entries() if e.records]
    _until(lambda: launch.of_entry(entry))                                          # its manager begins the launch
    folder = launch.of_entry(entry)
    state = folder / "jobs" / f"points-{entry.id}" / "state.json"
    _until(lambda: _held_by(work.root / "records", json_pid(state)))         # its points child runs a point
    paused = work.heimdall("runs", "--pause", f"id:{entry.id}")
    assert paused.returncode == 0, paused.stdout + paused.stderr
    deadline = time.time() + 60
    while time.time() < deadline and runs.entry(entry.id).finished is None:
        time.sleep(0.2)
    entry = runs.entry(entry.id)
    assert (entry.code, entry.state) == (6, "paused"), (entry.verdict, Path(entry.log).read_text(encoding="utf-8"))
    assert entry.verdicts[""].startswith("paused: 1 done, 2 left; not run: "), entry.verdicts
    assert not (folder / "jobs" / f"finish-{entry.id}").exists()                  # the finish never began
    assert launch.read(folder)["asks"]["pause"]["count"] == 1


def json_pid(path) -> int:
    """The pid a job's state.json names; 0 before it has one."""
    import json
    try:
        return int(json.loads(path.read_text(encoding="utf-8")).get("pid") or 0)
    except (OSError, ValueError):
        return 0


def test_a_run_whose_manager_died_resumes_its_launch_from_the_phase_it_had_reached(work):  # noqa: F811
    """design 29 P4.3: the manager killed while its points child runs; that child goes on (a session of its own) and
    ends. `heimdall runs --resume` of the lost run starts a manager in the same launch, which waits for the points job,
    then starts the finish from its carry: no point run again, the run's verdict one process's."""
    import os
    import signal
    import time
    from runner import runs
    from test_siblings import SLOW, _held_by, _until
    work.config(own="parallelism = 1")
    work.tool.write_text(SLOW, encoding="utf-8")
    assert work.heimdall("run", "P/c", "--detach", SLOW="2").returncode == 0
    (entry,) = [e for e in runs.entries() if e.records]
    _until(lambda: launch.of_entry(entry))                                          # its manager begins the launch
    folder = launch.of_entry(entry)
    state = folder / "jobs" / f"points-{entry.id}" / "state.json"
    _until(lambda: _held_by(work.root / "records", json_pid(state)))
    os.kill(entry.pid, signal.SIGKILL)                                              # the manager dies mid-points
    _until(lambda: runs.state(runs.entry(entry.id)) == "lost")
    resumed = work.heimdall("runs", "--resume", f"id:{entry.id}", SLOW="2")
    assert resumed.returncode == 0, resumed.stdout + resumed.stderr
    new = runs.entry(entry.id).resumed_by
    deadline = time.time() + 120
    while time.time() < deadline and (runs.entry(new) is None or runs.entry(new).finished is None):
        time.sleep(0.2)
    after = runs.entry(new)
    log = Path(after.log).read_text(encoding="utf-8")
    assert after.code == 0 and after.verdicts[""] == "3 done, 0 failed, 0 skipped", log
    assert launch.of_run(_run(work)) == [folder] and launch.read(folder)["entry"] == new
    jobs = sorted(p.name for p in (folder / "jobs").iterdir())
    assert jobs == sorted([f"points-{entry.id}", f"finish-{new}"]), jobs                # no points job again
    assert f"resume: waiting for points-{entry.id}" in log, log
