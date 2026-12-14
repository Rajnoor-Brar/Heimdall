"""Run queues: a run queued to another waits for it (queued, held), a queue's order, how `heimdall runs` shows them,
dispatch and cancel, and sweeps as chains."""

from __future__ import annotations

import os
import signal
import time

from runner import house_status, jobqueue, paths, record_snapshot, runs


def entry(run_id: str, **fields) -> runs.RunEntry:
    """A registry entry as a run's worker writes it: this process's pid, so it reads as alive."""
    return runs.RunEntry.parse({**runs.here(), "id": run_id, "kind": "run", "started": fields.pop("started", 1.0),
                                "config": "/w/configs/P/a.toml", "work": "/w", "configurations": ["c"], **fields})


def test_a_waiting_run_is_queued_and_held_when_its_predecessor_was_stopped():
    assert runs.state(entry("20261108-1200-pp-aaaa", queued=True, queued_to="x")) == "queued"
    assert runs.state(entry("20261108-1200-pp-aaaa", queued=True, held=True, queued_to="x")) == "held"
    assert runs.state(entry("20261108-1200-pp-aaaa", queued=False, queued_to="x")) == "running"    # its turn came
    gone = entry("20261108-1200-pp-aaaa", queued=True, pid=2 ** 22 + 7, pstart="1")
    assert runs.state(gone) == "lost"                                  # its waiting worker died: not queued


def test_a_queue_is_in_its_chain_order_and_a_split_heads_its_own():
    a = entry("q-a", queue="q-a", started=1.0)
    c = entry("q-c", queue="q-a", queued_to="q-b", queued=True, started=2.0)
    b = entry("q-b", queue="q-a", queued_to="q-a", queued=True, started=3.0)        # queued after C was, but before it
    other = entry("q-z", started=0.5)
    assert [e.id for e in runs.queue_of([c, other, b, a], "q-a")] == ["q-a", "q-b", "q-c"]
    b_split = entry("q-b", queue="q-b", queued_to="q-a", queued=False, dispatched_from="q-a", started=3.0)
    c_split = entry("q-c", queue="q-b", queued_to="q-b", queued=True, started=2.0)
    assert [e.id for e in runs.queue_of([a, b_split, c_split], "q-a")] == ["q-a"]
    assert [e.id for e in runs.queue_of([a, b_split, c_split], "q-b")] == ["q-b", "q-c"]


def test_runs_lists_a_queue_with_its_places_and_what_each_waits_for():
    a = entry("20261108-120000-pp-aaaa", queue="20261108-120000-pp-aaaa", started=1.0)
    b = entry("20261108-120001-pp-bbbb", queue=a.id, queued_to=a.id, queued=True, started=2.0)
    c = entry("20261108-120002-pp-cccc", queue=a.id, queued_to=b.id, queued=True, held=True, started=3.0)
    lines = house_status.runs_listing([a, b, c], [], {}, now=time.time())
    blocks = "\n".join(lines).split("\n\n")
    assert len(blocks) == 3
    for n, (block, state) in enumerate(zip(blocks, ("running · NULL/NULL", "queued · behind [1] …aaaa · NULL/NULL",
                                                    "held · behind [2] …bbbb · NULL/NULL")), 1):
        first = next(line for line in block.splitlines() if line.startswith("["))       # its [N] line, under "current"
        assert f" | queue …aaaa {n} of 3 | P/a" in first, first             # the place on the first line, before the config
        assert f"    {state}" in block.splitlines() and "queue …aaaa" not in block.split(first, 1)[1], block
    width = max(len(line) for line in lines if line.startswith("[")) - 1          # one short: the config's end goes
    cut = [line for line in house_status.runs_listing([a, b, c], [], {}, now=time.time(), width=width) if line.startswith("[")]
    assert all(line.endswith(" | P…") and " | queue …aaaa " in line for line in cut), cut     # the config is cut first
    assert f"pid {os.getpid()} : heimdall runs --dispatch 2 · heimdall runs --cancel 2" in blocks[1]
    assert house_status.live_entries([a, b, c], []) and len(house_status.live_entries([a, b, c], [])) == 3
    tinted = "\n".join(house_status.runs_listing([a, b, c], [], {}, now=time.time(), color=True))
    assert "\x1b[34mqueued\x1b[0m" in tinted and "\x1b[93mheld\x1b[0m" in tinted


import subprocess
import threading
from pathlib import Path

import pytest


from runner import cli, session, session_queue


@pytest.fixture
def quick(monkeypatch):
    """A waiter that looks every 20 ms."""
    monkeypatch.setattr(runs, "QUEUE_POLL", 0.02)


def waiting(run_id: str, queued_to: str) -> tuple[threading.Thread, dict]:
    """wait_turn in a thread, as a queued worker runs it: what it returns lands in `got`."""
    got: dict = {}
    thread = threading.Thread(target=lambda: got.update(jobqueue.wait_turn(run_id, queued_to, {"config": "/w/configs/P/a.toml"})),
                              daemon=True)
    thread.start()
    deadline = time.time() + 5
    while not (runs.entry(run_id) or runs.RunEntry()).queued and time.time() < deadline:
        time.sleep(0.01)
    return thread, got


def settled(thread: threading.Thread) -> None:
    thread.join(5)
    assert not thread.is_alive()


def test_a_queued_run_starts_when_its_predecessor_ends_done_or_failed(quick):
    for verdict in (0, 1):
        before, me = runs.new_id(), runs.new_id()
        runs.begin(before, {})                                     # running: this process
        thread, got = waiting(me, before)
        assert runs.state(runs.entry(me)) == "queued" and runs.entry(me).queue_id == before
        time.sleep(0.1)
        assert thread.is_alive()                                   # it waits while the one before runs
        runs.finish(before, verdict)
        settled(thread)
        assert got["queued"] is False and got["queue"] == before and got["queued_to"] == before and "began" in got


def test_a_stopped_predecessor_gives_its_turn(quick):
    before, me = runs.new_id(), runs.new_id()
    runs.begin(before, {})
    thread, got = waiting(me, before)
    runs.finish(before, 6)                                         # stopped
    settled(thread)
    assert got["queued"] is False and got["queued_to"] == before and "began" in got and not got["held"]


def test_a_hold_ask_holds_it_until_it_is_dispatched_and_then_it_heads_its_own_queue(quick):
    before, me = runs.new_id(), runs.new_id()
    runs.begin(before, {})
    thread, got = waiting(me, before)
    assert runs.ask_queue(me, "hold")
    deadline = time.time() + 5
    while not runs.entry(me).held and time.time() < deadline:
        time.sleep(0.01)
    runs.finish(before, 6)                                         # stopped after the hold: it is not its turn
    time.sleep(0.1)
    assert runs.state(runs.entry(me)) == "held" and thread.is_alive()
    assert runs.ask_queue(me, "dispatch")
    settled(thread)
    assert (got["queue"], got["queued_to"], got["dispatched_from"], got["held"]) == (me, None, before, False)


def test_a_waiter_follows_a_resume_and_a_forgotten_predecessor(quick):
    first, second, me = runs.new_id(), runs.new_id(), runs.new_id()
    runs.begin(first, {})
    runs.begin(second, {"queue": first, "queued_to": first, "queued": True})
    thread, got = waiting(me, second)
    assert runs.entry(me).queue_id == first                        # the queue is its predecessor's
    runs.finish(first, 6, state="paused")
    resumed = runs.new_id()
    runs.begin(resumed, {"queue": first})
    runs.update(first, resumed_by=resumed)                         # not its predecessor: second still waits for first
    runs.finish(second, 2, "forgotten", left_queue=True, queued=False)     # second leaves: me now waits for first
    deadline = time.time() + 5
    while runs.entry(me).queued_to != resumed and time.time() < deadline:
        time.sleep(0.01)
    assert runs.entry(me).queued_to == resumed and thread.is_alive()   # first resumed: it waits for the resumed run
    runs.finish(resumed, 0)
    settled(thread)
    assert got["queued_to"] == resumed


def test_cancel_ends_a_queued_run_unrun(quick):
    before, me = runs.new_id(), runs.new_id()
    runs.begin(before, {})
    thread, got = waiting(me, before)
    runs.ask_queue(me, "cancel")
    settled(thread)
    assert got == {"verdict": "cancelled", "code": 2}
    ended = runs.entry(me)
    assert ended.left_queue and ended.verdict == "cancelled" and ended.queued_to == before


def test_a_cancelled_runs_follower_moves_up_to_its_predecessor(quick):
    before, me, after = runs.new_id(), runs.new_id(), runs.new_id()
    runs.begin(before, {})
    mine, got = waiting(me, before)
    theirs, follower = waiting(after, me)
    runs.ask_queue(me, "cancel")
    settled(mine)
    runs.finish(before, 0)
    settled(theirs)
    assert got["verdict"] == "cancelled" and follower["queued_to"] == before and "verdict" not in follower


def test_an_interrupt_on_a_waiting_worker_cancels_it_and_holds_no_one(quick, monkeypatch):
    before, me = runs.new_id(), runs.new_id()
    runs.begin(before, {})

    def interrupted(_run_id):
        raise KeyboardInterrupt                                    # a SIGINT while it looks at its asks
    monkeypatch.setattr(runs, "queue_asked", interrupted)
    got = jobqueue.wait_turn(me, before, {})
    ended = runs.entry(me)
    assert got == {"verdict": "cancelled", "code": 2}
    assert ended.verdict == "cancelled" and ended.left_queue and not ended.held


def test_queued_to_checks_the_run_now_and_starts_a_waiting_worker(monkeypatch, capsys):
    before = runs.new_id()
    runs.begin(before, {})
    spawned = []

    def spawn(argv: list[str], run_id: str, log: Path) -> subprocess.Popen:
        spawned.append(argv)
        return taken(run_id, subprocess.Popen(["sleep", "1"]), {"queued": True, "queued_to": before, "queue": before})

    monkeypatch.setattr(runs, "spawn", spawn)
    assert cli.main(["run", "Demo/jets", "single", "--queued-to", "id:" + before[-4:], "--detach"]) == 0
    assert queued_to(spawned[-1]) == before and "--detach" not in spawned[-1]
    out = capsys.readouterr().out
    assert f"{before}\n" in out and ", behind [" in out and str(runs.folder()) in out
    runs.finish(before, 0)
    assert cli.main(["run", "Demo/jets", "single", "--queued-to", before]) == 2
    assert "has ended (done)" in capsys.readouterr().err


def test_again_does_not_queue_a_relaunch():
    assert runs.again(runs.RunEntry.parse({"argv": ["run", "P/b", "--queued-to", "x", "--worker", "y"]})) == ["run", "P/b", "--detach"]


def test_resume_queue_relaunches_what_a_reboot_lost_each_queued_to_the_one_before(monkeypatch, capsys, scratch):
    monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: [])
    monkeypatch.delenv(runs.RESUMES_VAR, raising=False)
    work = scratch / "work"
    work.mkdir()
    gone = {"pid": 2 ** 22 + 7, "pstart": "1", "work": str(work), "checkout": str(paths.heimdall_root())}
    first, second, third = runs.new_id(), runs.new_id(), runs.new_id()
    runs.begin(first, {**gone, "queue": first, "argv": ["run", "P/z", "a", "--worker", first]})
    runs.finish(first, 0)
    folder = paths.records_root() / "P" / second / "01_saved"                       # the second began: its record has a snapshot
    (folder / "config").mkdir(parents=True)
    (folder / "config" / "P").mkdir()
    (folder / "config" / "P" / "z.toml").write_text("[errand]\n", encoding="utf-8")
    (folder / "config" / record_snapshot.SNAPSHOT).write_text('[snapshot]\nconfig = "P/z"\nconfiguration = "b"\n', encoding="utf-8")
    runs.begin(second, {**gone, "queue": first, "queued_to": first, "argv": ["run", "P/z", "b", "--worker", second, "--queued-to", first],
                        "records": [str(folder)]})
    runs.begin(third, {**gone, "queue": first, "queued_to": second, "queued": True,           # the third: no config/ recorded
                       "argv": ["run", "P/z", "c", "--worker", third, "--queued-to", second],
                       "records": [str(paths.records_root() / "P" / third / "01_unrecorded")]})
    assert [runs.state(runs.entry(i)) for i in (first, second, third)] == ["done", "lost", "lost"]
    kept = runs.entry(first)
    launched = []

    def relaunch(command, cwd, env):
        launched.append((command, env))
        after = command[command.index("--queued-to") + 1] if "--queued-to" in command else None
        runs.begin(env[runs.ID_VAR], {"queued": bool(after), "queued_to": after, "queue": after or env[runs.ID_VAR]})
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(runs, "relaunch", relaunch)
    assert cli.main(["runs", "--resume-queue", "id:" + third[-4:]]) == 0
    (one, env_one), (two, env_two) = launched
    new_one, new_two = env_one[runs.ID_VAR], env_two[runs.ID_VAR]
    assert one[1:4] == ["run", "P/z", "b"] and "--queued-to" not in one and env_one[paths.CONFIGS_VAR].endswith("01_saved/config")
    assert two[1:4] == ["run", "P/z", "c"] and two[-2:] == ["--queued-to", new_one] and paths.CONFIGS_VAR not in env_two
    out = capsys.readouterr().out
    assert f"requeued …{second[-4:]} → {new_one}, after at once\n" in out
    assert f"requeued …{third[-4:]} → {new_two}, after {new_one} (no config/ recorded" in out
    assert f"…{first[-4:]} done" in out and runs.entry(first) == kept
    assert runs.entry(second).resumed_by == new_one and runs.entry(third).resumed_by == new_two
    assert cli.main(["runs", "--resume-queue", "id:" + third[-4:]]) == 2
    assert "nothing in this queue was lost" in capsys.readouterr().err and len(launched) == 2


def test_dispatch_and_cancel_ask_the_waiter_and_refuse_what_is_not_queued(capsys):
    before, me = runs.new_id(), runs.new_id()
    runs.begin(before, {})
    runs.begin(me, {"queue": before, "queued_to": before, "queued": True})
    assert cli.main(["runs", "--dispatch", me]) == 0
    assert runs.queue_asked(me)["ask"] == "dispatch" and "starts now" in capsys.readouterr().out
    assert cli.main(["runs", "--forget", me]) == 2
    assert f"hint:  heimdall runs --cancel {me}" in capsys.readouterr().err
    assert cli.main(["runs", "--cancel", me]) == 2                    # the dispatch not yet applied: never replaced
    assert "still taking an ask (dispatch)" in capsys.readouterr().err
    runs.used_up(me, runs.queue_asked(me))                            # its worker applies it
    assert cli.main(["runs", "--cancel", me]) == 0
    assert runs.queue_asked(me)["ask"] == "cancel" and f"is now behind {before}" in capsys.readouterr().out
    assert cli.main(["runs", "--dispatch", before]) == 2
    assert "is running, not queued" in capsys.readouterr().err
    assert cli.main(["runs", "--cancel", before]) == 2
    assert "only a queued or held job is cancelled" in capsys.readouterr().err


def sweep_of(monkeypatch, keys: list[str]) -> None:
    """Demo/jets with a sweep of `keys` (as [errand].sweep_runs would give)."""
    from runner import config_model
    monkeypatch.setattr(config_model.Errand, "runs", lambda self, name: list(keys))


def taken(run_id: str, proc: subprocess.Popen, fields: dict) -> subprocess.Popen:
    """A fake worker's start as a real one's: the entry its command began at acceptance, its pid and `fields` over it."""
    runs.update(run_id, **runs.here(proc.pid), **fields)
    return proc


def queued_to(argv: list[str]) -> str:
    return argv[argv.index("--queued-to") + 1]


def chained_spawn(monkeypatch, *, held_at: int | None = None, slow_at: int | None = None,
                  slow: list | None = None) -> list[tuple[list[str], str]]:
    """runs.spawn faked: each worker takes its entry over as its real one would (the head running, the rest queued to the one
    named by --queued-to); `held_at`: that one (1-based) is held, its worker waiting on; `slow_at`: that one's worker
    never begins. Those two sleep, their processes put in `slow`."""
    spawned: list[tuple[list[str], str]] = []
    slow = [] if slow is None else slow

    def spawn(argv: list[str], run_id: str, log: Path) -> subprocess.Popen:
        spawned.append((argv, run_id))
        if slow_at == len(spawned):
            slow.append(subprocess.Popen(["sleep", "30"]))
            return slow[-1]
        to = argv[argv.index("--queued-to") + 1] if "--queued-to" in argv else None
        fields = {"queue": ((runs.entry(to) or runs.RunEntry()).queue_id or to), "queued_to": to, "queued": True} if to else {}
        if held_at == len(spawned):
            fields["held"] = True
        if held_at == len(spawned):                                # a held waiter waits on, as a real one does
            slow.append(subprocess.Popen(["sleep", "30"]))
            return taken(run_id, slow[-1], fields)
        return taken(run_id, subprocess.Popen(["sleep", "0.2"]), fields)

    monkeypatch.setattr(runs, "spawn", spawn)
    return spawned


def test_a_detached_sweep_is_a_chain_one_worker_a_configuration(monkeypatch, capsys):
    sweep_of(monkeypatch, ["single", "pdf", "energies"])
    spawned = chained_spawn(monkeypatch)
    assert cli.main(["run", "Demo/jets", "--detach"]) == 0
    assert [a[a.index("--sweep-member") + 1] for a, _ in spawned] == ["single", "pdf", "energies"]
    assert all("--detach" not in a for a, _ in spawned)
    ids = [i for _, i in spawned]
    assert "--queued-to" not in spawned[0][0]
    assert [a[a.index("--queued-to") + 1] for a, _ in spawned[1:]] == ids[:2]          # each queued to the one before
    assert [e.id for e in runs.queue_of(runs.entries(), ids[0])] == ids
    out = capsys.readouterr().out
    assert "a sweep of 3 runs" in out and f"1. single: {ids[0]}" in out and "3. energies" in out


def test_a_sweep_member_runs_knowing_its_sweep_so_its_last_draws_the_compare_figures(monkeypatch):
    from runner import config as configmod
    from runner import stopping
    from runner.request import RunRequest
    sweep_of(monkeypatch, ["single", "pdf", "energies"])
    seen = []
    monkeypatch.setattr(session, "build_plans", lambda request, key: None)
    monkeypatch.setattr(session, "run_one", lambda request, key, stopper, **kw: seen.append((key, kw.get("sweep"))) or 0)
    errand = configmod.load("Demo/jets")
    request = RunRequest(config="Demo/jets", sweep_member="pdf")
    assert session._runs(request, errand, ["pdf"], stopping.Stopper(), None) == 0
    assert session._runs(RunRequest(config="Demo/jets"), errand, ["pdf"], stopping.Stopper(), None) == 0
    assert seen == [("pdf", ("single", "pdf", "energies")), ("pdf", ())]   # a run alone: no sweep, its figures its own


def test_a_sweep_refuses_points_and_a_config_error_anywhere_starts_nothing(monkeypatch, capsys):
    sweep_of(monkeypatch, ["single", "nowhere"])
    spawned = chained_spawn(monkeypatch)
    assert cli.main(["run", "Demo/jets", "--detach"]) == 2
    assert not spawned and "nowhere" in capsys.readouterr().err
    sweep_of(monkeypatch, ["single", "pdf"])
    assert cli.main(["run", "Demo/jets", "--detach", "--points", "1"]) == 2
    assert not spawned and "this sweep runs several" in capsys.readouterr().err


def test_a_sweep_queued_to_a_run_heads_on_it(monkeypatch, capsys):
    before = runs.new_id()
    runs.begin(before, {})
    sweep_of(monkeypatch, ["single", "pdf"])
    spawned = chained_spawn(monkeypatch)
    assert cli.main(["run", "Demo/jets", "--queued-to", before]) == 0
    assert [a[a.index("--queued-to") + 1] for a, _ in spawned] == [before, spawned[0][1]]
    assert [e.id for e in runs.queue_of(runs.entries(), before)] == [before, *(i for _, i in spawned)]


def test_an_attached_sweep_follows_each_run_in_turn_and_stops_at_a_held_one(monkeypatch, capsys):
    sweep_of(monkeypatch, ["single", "pdf", "energies"])
    monkeypatch.setattr(session, "live", lambda args: True)
    monkeypatch.setattr(session_queue, "live", lambda args: True)
    followed = []

    def follow_worker(proc, run_id, log, what, plain):
        followed.append(what)
        proc.wait()
        runs.finish(run_id, 0)
        return "ended", 0

    monkeypatch.setattr(session_queue, "follow_worker", follow_worker)
    chained_spawn(monkeypatch)                                     # a queued one's worker ends: its turn is over
    assert cli.main(["run", "Demo/jets"]) == 0
    assert [w.rsplit(" · ", 1)[1] for w in followed] == ["single", "pdf", "energies"]
    followed.clear()
    slow: list[subprocess.Popen] = []
    chained_spawn(monkeypatch, held_at=2, slow=slow)
    try:
        assert cli.main(["run", "Demo/jets"]) == 6
        assert len(followed) == 1 and "queue held: pdf" in capsys.readouterr().out
    finally:
        for proc in slow:
            proc.kill()


def test_a_queued_run_starts_when_its_predecessor_is_lost(quick):
    before, me = runs.new_id(), runs.new_id()
    runs.begin(before, {"pid": 2 ** 22 + 7, "pstart": "1"})        # its process gone (killed), its entry never finished
    thread, got = waiting(me, before)
    settled(thread)
    assert got["queued"] is False and got["queued_to"] == before and "began" in got


def test_a_sweep_worker_that_never_begins_is_ended_and_the_queue_forgotten(monkeypatch, capsys, quick):
    """Audit 2026-11-08 O-1: a worker slow to begin was left alive, to run later as a run no one asked for."""
    monkeypatch.setattr(runs, "BEGIN_WAIT", 0.3)
    sweep_of(monkeypatch, ["single", "pdf", "energies"])
    slow: list[subprocess.Popen] = []
    spawned = chained_spawn(monkeypatch, slow_at=3, slow=slow)
    assert cli.main(["run", "Demo/jets", "--detach"]) == 1
    assert slow[0].poll() is not None                                 # ended, not left to begin later
    ids = [i for _, i in spawned]
    assert runs.entry(ids[2]).verdict == "its worker never began" and runs.queue_asked(ids[1])["ask"] == "cancel"
    err = capsys.readouterr().err
    assert "had not begun after 0.3 s" in err and "heimdall runs -s pid:" in err and ids[0] in err


def test_a_queued_worker_that_never_begins_is_ended(monkeypatch, capsys, quick):
    monkeypatch.setattr(runs, "BEGIN_WAIT", 0.3)
    before = runs.new_id()
    runs.begin(before, {})
    sweep_of(monkeypatch, ["single"])
    slow: list[subprocess.Popen] = []
    chained_spawn(monkeypatch, slow_at=1, slow=slow)
    assert cli.main(["run", "Demo/jets", "single", "--queued-to", before]) == 1
    assert slow[0].poll() is not None and "had not begun" in capsys.readouterr().err


def test_the_queue_decides_on_the_state_word_and_not_on_how_it_is_written(quick, monkeypatch):
    """The waiter starts, holds and gives the turn as it does when the text is the usual one, whatever the text says."""
    monkeypatch.setattr(runs.RunState, "text", property(lambda self: "worded some other way"))
    before, me = runs.new_id(), runs.new_id()
    runs.begin(before, {})
    thread, got = waiting(me, before)
    time.sleep(0.1)
    assert thread.is_alive()                                       # it waits while the one before runs
    runs.finish(before, 1)
    settled(thread)
    assert got["queued"] is False and got["queued_to"] == before and "began" in got

    stopped, after_it = runs.new_id(), runs.new_id()
    runs.begin(stopped, {})
    thread, got = waiting(after_it, stopped)
    runs.finish(stopped, 6)
    settled(thread)
    assert not got["held"] and "began" in got                            # a stopped predecessor gives its turn

    paused, behind = runs.new_id(), runs.new_id()
    runs.begin(paused, {})
    thread, got = waiting(behind, paused)
    runs.finish(paused, 6, state="paused")
    time.sleep(0.1)
    assert thread.is_alive() and not runs.entry(behind).held         # a pause is waited for
    runs.update(paused, forgotten=1.0)
    deadline = time.time() + 5
    while not runs.entry(behind).held and time.time() < deadline:
        time.sleep(0.01)
    assert runs.entry(behind).held is True                               # a forgotten one holds
    assert runs.ask_queue(behind, "cancel")
    settled(thread)


@pytest.fixture
def queued_file():
    """Demo/jetsq: Demo/jets with `[heimdall.run] queued_to` (its value written by the test), removed after."""
    path = paths.work_root() / "configs" / "Demo" / "jetsq.toml"
    jets = (paths.work_root() / "configs" / "Demo" / "jets.toml").read_text(encoding="utf-8")

    def write(value: str) -> str:
        path.write_text(jets + f"\n[heimdall.run]\nqueued_to = {value}\n", encoding="utf-8")
        return "Demo/jetsq"

    yield write
    path.unlink(missing_ok=True)


def test_queued_to_in_the_file_queues_and_one_naming_no_live_run_is_refused(monkeypatch, capsys, queued_file):
    monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: [])
    before = runs.new_id()
    runs.begin(before, {})
    spawned, ids = [], []

    def spawn(argv: list[str], run_id: str, log: Path) -> subprocess.Popen:
        spawned.append(argv)
        ids.append(run_id)
        return taken(run_id, subprocess.Popen(["sleep", "1"]), {"queued": True, "queued_to": queued_to(argv), "queue": before})

    monkeypatch.setattr(runs, "spawn", spawn)
    name = queued_file("1")
    assert cli.main(["run", name, "single"]) == 0
    assert queued_to(spawned[-1]) == before and ", behind [1] " in capsys.readouterr().out
    name = queued_file("3")                         # [1] and the run queued to it, [2], are live
    assert cli.main(["run", name, "single"]) == 2
    err = capsys.readouterr().err
    assert "[heimdall.run] queued_to = 3 names no live run: no run [3] in the current list" in err
    assert "-D heimdall.run.queued_to=false runs it now" in err and len(spawned) == 1
    assert cli.main(["run", name, "single", "--queued-to", "1"]) == 0 and len(spawned) == 2      # the command line wins
    assert queued_to(spawned[-1]) == ids[0]         # last in [1]'s queue: behind the run queued to it first (Q3.1)
    ran = []
    monkeypatch.setattr(session, "run_command", lambda request: ran.append(request.queued_to) or 0)
    assert cli.main(["run", name, "single", "-D", "heimdall.run.queued_to=false"]) == 0 and ran == [False]


def test_a_look_passes_over_queued_to_in_the_file_and_refuses_a_typed_one(monkeypatch, capsys, queued_file):
    monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: [])
    spawned = []
    monkeypatch.setattr(runs, "spawn", lambda argv, run_id, log: spawned.append(argv) or subprocess.Popen(["true"]))
    name = queued_file("1")
    for look in (["--plan"], ["--why"], ["--show-config"]):
        assert cli.main(["run", name, "single", *look]) == 0, look
        err = capsys.readouterr().err
        assert err.count("[heimdall.run] queued_to passed over: this command queues nothing") == 1, look
    assert not spawned and cli.main(["utils", "check", name]) == 0 and cli.main(["status", name]) in (0, 1)
    assert "queued-to" not in capsys.readouterr().err                       # check and status never read it
    assert cli.main(["run", name, "single", "--plan", "--queued-to", "1"]) == 2
    assert "--queued-to queues a run, and --plan" in capsys.readouterr().err


def test_a_switch_is_removed_alone_and_a_relaunch_keeps_its_queue():
    """`--detach --queued-to X` (a relaunch's command) loses --detach and keeps its place in the queue."""
    assert session_queue._with_option(["run", "P/z", "--detach", "--queued-to", "x"], "--detach", None) == ["run", "P/z", "--queued-to", "x"]
    assert session_queue._with_option(["run", "P/z", "--queued-to", "x", "c"], "--queued-to", None) == ["run", "P/z", "c"]


def test_queued_to_a_job_puts_the_new_one_last_in_its_queue():
    """Q3.1: `--queued-to A` waits for A's queue's last live run, not for A, so B then C queued to A run A, B, C."""
    a, b, c = runs.new_id(), runs.new_id(), runs.new_id()
    runs.begin(a, {})
    with runs.queue_lock():
        runs.begin(b, jobqueue.queued_fields(jobqueue.last_of(a)))
    with runs.queue_lock():
        runs.begin(c, jobqueue.queued_fields(jobqueue.last_of(a)))
    assert runs.entry(b).queued_to == a and runs.entry(c).queued_to == b
    assert runs.entry(c).queue_id == a
    assert [e.id for e in runs.queue_of(runs.entries(), a)] == [a, b, c]
    runs.finish(c, 0)                                              # an ended tail is passed over
    assert jobqueue.queued_fields(jobqueue.last_of(a))["queued_to"] == b


def test_the_queue_lock_holds_a_second_acceptance_until_the_first_is_written():
    order: list[str] = []
    entered = threading.Event()

    def first():
        with runs.queue_lock():
            entered.set()
            time.sleep(0.2)
            order.append("first")

    thread = threading.Thread(target=first, daemon=True)
    thread.start()
    entered.wait(5)
    with runs.queue_lock():
        order.append("second")
    thread.join(5)
    assert order == ["first", "second"]


def test_a_behind_ask_moves_a_waiter_and_is_used_up(quick):
    """`behind`: the one way another process changes a waiting run's predecessor; the waiter writes its own entry."""
    a, b, me = runs.new_id(), runs.new_id(), runs.new_id()
    runs.begin(a, {})
    runs.begin(b, {"queue": a, "queued_to": a, "queued": True})
    thread, got = waiting(me, b)
    assert runs.entry(me).queued_to == b
    assert runs.ask_queue(me, "behind", to=a)
    assert runs.queue_asked(me) == {"ask": "behind", "to": a, "by": os.getpid(), "at": runs.queue_asked(me)["at"]}
    deadline = time.time() + 5
    while runs.entry(me).queued_to != a and time.time() < deadline:
        time.sleep(0.01)
    assert runs.entry(me).queued_to == a and runs.entry(me).queue_id == a
    while runs.queue_file(me).exists() and time.time() < deadline:
        time.sleep(0.01)
    assert not runs.queue_file(me).exists() and thread.is_alive()
    runs.finish(a, 0)                                              # its new predecessor ends: its turn, before B's
    settled(thread)
    assert got["queued_to"] == a and runs.state(runs.entry(b)) == "queued"


def test_priority_puts_a_queued_job_next_after_its_queues_head(monkeypatch, capsys, queued_file):
    """Q3.3: A running, B and C queued behind it; D queued to C with --priority waits for A, and B is asked to wait
    for D: A, D, B, C."""
    monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: [])
    a, b, c = runs.new_id(), runs.new_id(), runs.new_id()
    runs.begin(a, {})
    runs.begin(b, {"queue": a, "queued_to": a, "queued": True})
    runs.begin(c, {"queue": a, "queued_to": b, "queued": True})
    spawned = []

    def spawn(argv: list[str], run_id: str, log: Path) -> subprocess.Popen:
        spawned.append((run_id, argv))
        return taken(run_id, subprocess.Popen(["sleep", "1"]), {"queued": True, "queued_to": queued_to(argv), "queue": a})

    monkeypatch.setattr(runs, "spawn", spawn)
    name = queued_file("false")
    assert cli.main(["run", name, "single", "--queued-to", f"id:{c}", "--priority"]) == 0
    (d, argv), = spawned
    assert queued_to(argv) == a and "--priority" not in argv
    assert runs.entry(d).queued_to == a and runs.entry(d).queue_id == a
    assert runs.queue_asked(b)["ask"] == "behind" and runs.queue_asked(b)["to"] == d
    assert runs.queue_asked(c) is None
    assert "first in" in capsys.readouterr().out
    assert cli.main(["run", name, "single", "--priority"]) == 2
    assert "--priority puts a queued run first in its queue: it needs --queued-to RUN" in capsys.readouterr().err


def test_prioritise_moves_a_waiter_next_after_its_queues_head(quick, capsys):
    """Q3.4: A running, B, C and D waiting in turn; prioritise D gives A, D, B, C, then prioritise C gives A, C, D, B,
    each move three behind asks that the waiters apply, and the turns come in that order."""
    a, b, c, d = (runs.new_id() for _ in range(4))
    runs.begin(a, {})
    threads = {b: waiting(b, a), c: waiting(c, b), d: waiting(d, c)}

    def order() -> list[str]:
        deadline = time.time() + 5
        while any(runs.queue_file(i).exists() for i in (b, c, d)) and time.time() < deadline:
            time.sleep(0.01)
        return [e.id for e in runs.queue_of(runs.entries(), a)]

    assert cli.main(["runs", "--prioritise", f"id:{d}"]) == 0
    assert f"{a} → {d} → {b} → {c}" in capsys.readouterr().out
    assert order() == [a, d, b, c]
    assert cli.main(["runs", "--prioritise", f"id:{c}"]) == 0
    assert f"{a} → {c} → {d} → {b}" in capsys.readouterr().out
    assert order() == [a, c, d, b]
    assert cli.main(["runs", "--prioritise", f"id:{c}"]) == 2
    assert "is already first, behind its head" in capsys.readouterr().err
    assert cli.main(["runs", "--prioritise", f"id:{a}"]) == 2
    assert "is running, not queued" in capsys.readouterr().err
    for ended, turn in ((a, c), (c, d), (d, b)):
        assert threads[turn][0].is_alive()
        runs.finish(ended, 0)
        settled(threads[turn][0])
        assert threads[turn][1]["queued"] is False


def test_stop_hold_asks_each_follower_to_hold_before_it_signals_and_stop_refuses_a_queued_job(capsys, monkeypatch):
    """`heimdall runs -s JOB --hold`: a `hold` ask to each run queued directly after the stopped one, written before the
    SIGINT; a run queued further back is left to its own predecessor. `stop` on a queued job: refused, with --cancel."""
    head, first, second = runs.new_id(), runs.new_id(), runs.new_id()
    runs.begin(head, {})
    runs.begin(first, {"queue": head, "queued_to": head, "queued": True})
    runs.begin(second, {"queue": head, "queued_to": first, "queued": True})
    hello = {"k": "hello", "pid": os.getpid(), "config": "/w/configs/P/a.toml", "configurations": ["c"], "id": head}
    monkeypatch.setattr(house_status, "live_runs", lambda config=None, configuration=None, pid=None: [("heimdall-watch-x", hello)])
    events: list = []
    real = os.kill                                                 # signal 0, a liveness look, goes through; no other is sent
    monkeypatch.setattr(cli.os, "kill", lambda pid, sig: events.append(("kill", pid, sig, runs.queue_asked(first)))
                        if sig else real(pid, sig))
    assert cli.main(["runs", "-s", "id:" + head, "--hold", "--no-wait"]) == 0
    (_, pid, sig, asked), = events
    assert (pid, sig) == (os.getpid(), signal.SIGINT) and asked["ask"] == "hold"       # asked before the signal
    assert runs.queue_asked(second) is None and f"held until heimdall runs --dispatch: {first}" in capsys.readouterr().out

    assert cli.main(["runs", "-s", "id:" + first, "--no-wait"]) == 2 and len(events) == 1
    err = capsys.readouterr().err
    assert "a queued job is cancelled, not stopped" in err and "hint:  heimdall runs --cancel " in err


# ── V441: an ask never replaces a pending one ───────────────────────────────────────────────────────────

def pending_cancel() -> tuple[str, str, str]:
    """A running head, `waiter` queued behind it with a cancel its worker has not yet read, and its ask file's text."""
    head, waiter = runs.new_id(), runs.new_id()
    runs.begin(head, {})
    runs.begin(waiter, {"queue": head, "queued_to": head, "queued": True})
    jobqueue.ask(waiter, "cancel")
    return head, waiter, runs.queue_file(waiter).read_text(encoding="utf-8")


def test_a_pending_cancel_refuses_each_ask_and_leaves_its_file_as_it_was():
    head, waiter, text = pending_cancel()
    for word, extra in (("dispatch", {}), ("hold", {}), ("behind", {"to": head}), ("cancel", {})):
        with pytest.raises(cli.HeimdallError, match="still taking an ask \\(cancel\\)") as e:
            jobqueue.ask(waiter, word, **extra)
        assert e.value.hint == f"try again in {runs.QUEUE_POLL:g} s" and waiter in e.value.message
        assert runs.queue_file(waiter).read_text(encoding="utf-8") == text


def test_with_no_ask_pending_each_word_is_written():
    head = runs.new_id()
    for word, extra in (("dispatch", {}), ("hold", {}), ("behind", {"to": head}), ("cancel", {})):
        waiter = runs.new_id()
        jobqueue.ask(waiter, word, **extra)
        assert runs.queue_asked(waiter)["ask"] == word and runs.queue_asked(waiter).get("to") == extra.get("to")
    with runs.queue_lock():                                        # a caller holding the lock writes with locked=True
        jobqueue.ask(runs.new_id(), "hold", locked=True)


def test_a_pending_cancel_refuses_dispatch_cancel_and_prioritise_at_the_command_line(capsys):
    head, waiter, text = pending_cancel()
    for argv in (["runs", "--dispatch", f"id:{waiter}"], ["runs", "--cancel", f"id:{waiter}"]):
        assert cli.main(argv) == 2
        assert "still taking an ask (cancel)" in capsys.readouterr().err
    other = runs.new_id()
    runs.begin(other, {"queue": head, "queued_to": waiter, "queued": True})
    assert cli.main(["runs", "--prioritise", f"id:{other}"]) == 2
    assert "still taking an ask" in capsys.readouterr().err
    assert runs.queue_file(waiter).read_text(encoding="utf-8") == text and runs.queue_asked(other) is None


def test_a_priority_queueing_behind_a_pending_cancel_is_refused_before_anything_is_configured(monkeypatch, capsys,
                                                                                               queued_file):
    """Review E's D1: head running, X queued with a cancel pending; Y --priority would ask X behind Y, over the cancel."""
    monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: [])
    head, waiter, text = pending_cancel()
    spawned = []
    monkeypatch.setattr(runs, "spawn", lambda *a: spawned.append(a))
    before = {e.id for e in runs.entries()}
    assert cli.main(["run", queued_file("false"), "single", "--queued-to", f"id:{head}", "--priority"]) == 2
    assert "still taking an ask (cancel)" in capsys.readouterr().err
    assert not spawned and {e.id for e in runs.entries()} == before
    assert runs.queue_file(waiter).read_text(encoding="utf-8") == text


def test_a_priority_sweep_behind_a_pending_cancel_is_refused_before_anything_is_configured(monkeypatch, capsys):
    monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: [])
    head, waiter, text = pending_cancel()
    sweep_of(monkeypatch, ["single", "pdf"])
    spawned = chained_spawn(monkeypatch)
    before = {e.id for e in runs.entries()}
    assert cli.main(["run", "Demo/jets", "--queued-to", f"id:{head}", "--priority"]) == 2
    assert "still taking an ask (cancel)" in capsys.readouterr().err
    assert not spawned and {e.id for e in runs.entries()} == before
    assert runs.queue_file(waiter).read_text(encoding="utf-8") == text


def test_stop_hold_over_a_pending_cancel_is_refused_and_signals_nothing(capsys, monkeypatch):
    head, waiter, text = pending_cancel()
    hello = {"k": "hello", "pid": os.getpid(), "config": "/w/configs/P/a.toml", "configurations": ["c"], "id": head}
    monkeypatch.setattr(house_status, "live_runs", lambda config=None, configuration=None, pid=None: [("heimdall-watch-x", hello)])
    sent: list = []
    real = os.kill
    monkeypatch.setattr(cli.os, "kill", lambda pid, sig: sent.append(sig) if sig else real(pid, sig))
    assert cli.main(["runs", "-s", "id:" + head, "--hold", "--no-wait"]) == 2
    assert "still taking an ask (cancel)" in capsys.readouterr().err
    assert not sent and runs.queue_file(waiter).read_text(encoding="utf-8") == text


def test_the_ask_file_has_one_writer():
    """runs.ask_queue is the file's low-level writer; only jobqueue.ask calls it, so every ask is guarded."""
    root = Path(jobqueue.__file__).resolve().parent
    callers = [p.name for p in root.rglob("*.py") for line in p.read_text(encoding="utf-8").splitlines()
               if "ask_queue(" in line and not line.lstrip().startswith("def ")]
    assert callers == ["jobqueue.py"]


# ── wait_turn's two exits that no test reached ───────────────────────────────────────────────────────────

POLL = 0.25


@pytest.mark.parametrize("how", ["entry gone", "left as head"])
def test_a_waiter_takes_its_turn_when_its_predecessor_is_gone_or_left_the_queue_as_its_head(monkeypatch, how):
    """Its predecessor's entry removed (its turn: there is no one to wait for), or the predecessor left the queue
    while it headed it (`left_queue`, no `queued_to`): the waiter's turn, within two of its looks."""
    monkeypatch.setattr(runs, "QUEUE_POLL", POLL)
    before, me = runs.new_id(), runs.new_id()
    runs.begin(before, {})
    thread, got = waiting(me, before)
    time.sleep(POLL)
    assert thread.is_alive()                                       # it waits while the one before is there
    if how == "entry gone":
        (runs.folder() / f"{before}.json").unlink()
    else:
        runs.update(before, left_queue=True)
    thread.join(2 * POLL)
    assert not thread.is_alive(), f"{how}: no turn within {2 * POLL} s"
    assert got["queued"] is False and got["queued_to"] == before and "began" in got
