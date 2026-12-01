"""The grand queue (V486): an opt-in queue whose waiters each wait for one of K slots, first in, first out
(`heimdall run … --queue`, `heimdall runs --queue-slots K`); a waiter takes its slot under the queue lock, so two never
take one; `--merge` moves a queue's waiting runs into another, the grand queue too; `--prioritise` puts a member first."""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from runner import cli, cli_runs, house_status, jobqueue, runs, session_jobs

FRAMEWORK = Path(__file__).resolve().parents[2] / "framework"
POLL = 0.05


@pytest.fixture
def quick(monkeypatch):
    monkeypatch.setattr(runs, "QUEUE_POLL", POLL)


def member(run_id: str, held: list, hold: float = 0.3) -> threading.Thread:
    """A grand member's worker in a thread: it waits for its slot, runs for `hold` s, then ends; `held` gets its id
    when its slot comes."""
    def work():
        got = jobqueue.wait_slot(run_id, {"config": "/w/configs/P/a.toml"})
        if got.get("verdict"):
            return
        runs.update(run_id, **got)
        held.append(run_id)
        time.sleep(hold)
        runs.finish(run_id, 0)

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    deadline = time.time() + 5
    while (runs.entry(run_id) is None or runs.entry(run_id).queue.joined is None) and time.time() < deadline:
        time.sleep(0.01)
    return thread


def test_the_registry_keeps_slots_and_orders_members_by_when_they_joined():
    assert jobqueue.grand_slots() == 1                                  # no file: one slot
    assert jobqueue.set_grand_slots(3) == 1 and jobqueue.grand_slots() == 3
    jobqueue.grand_file().write_text('{"slots": 0}', encoding="utf-8")
    assert jobqueue.grand_slots() == 1                                  # a bad count: one
    a, b = runs.new_id(), runs.new_id()
    now = time.time()
    runs.begin(a, {"queue": runs.GRAND, "queued": True, "joined": now + 20})
    runs.begin(b, {"queue": runs.GRAND, "queued": True, "joined": now + 10})
    assert [e.id for e in runs.queue_of(runs.entries(), runs.GRAND)] == [b, a]
    assert jobqueue.grand(runs.entries()) == ([], [runs.entry(b), runs.entry(a)])
    assert {p.stem for p in runs.folder().glob("*.json")} >= {"grand"} and runs.GRAND not in {e.id for e in runs.entries()}


def test_three_waiters_at_one_slot_start_in_the_order_they_joined_one_at_a_time(quick):
    started: list[str] = []
    ids = [runs.new_id() for _ in range(3)]
    threads = [member(run_id, started) for run_id in ids]
    for thread in threads:
        thread.join(10)
    assert started == ids
    attempts = [runs.entry(i) for i in ids]
    for one, two in zip(attempts, attempts[1:]):
        assert two.queue.began >= one.finished                     # never two at once with one slot


def test_raising_the_slots_starts_the_next_waiters(quick):
    jobqueue.set_grand_slots(1)
    started: list[str] = []
    ids = [runs.new_id() for _ in range(3)]
    threads = [member(run_id, started, hold=1.0) for run_id in ids]
    time.sleep(0.3)
    assert started == ids[:1]
    assert cli_runs.queue_slots(3) == 0
    time.sleep(0.4)
    assert sorted(started) == sorted(ids)                           # two more within a poll or two
    for thread in threads:
        thread.join(10)


CHILD = """
import sys, time
sys.path.insert(0, {framework!r})
from runner import jobqueue, runs
runs.QUEUE_POLL = {poll}
got = jobqueue.wait_slot(sys.argv[1], {{"config": "/w/configs/P/a.toml"}})
runs.update(sys.argv[1], **got)
time.sleep(0.4)
runs.finish(sys.argv[1], 0)
"""


def test_ten_waiter_processes_at_three_slots_never_hold_more_than_three():
    """Real processes, so the queue lock is the flock between them, not a thread's."""
    jobqueue.set_grand_slots(3)
    code = CHILD.format(framework=str(FRAMEWORK), poll=POLL)
    ids = [runs.new_id() for _ in range(10)]
    procs = [subprocess.Popen([sys.executable, "-c", code, run_id], env=os.environ.copy()) for run_id in ids]
    most, deadline = 0, time.time() + 60
    while any(p.poll() is None for p in procs) and time.time() < deadline:
        running, _ = jobqueue.grand(runs.entries())
        most = max(most, len(running))
        assert len(running) <= 3
        time.sleep(0.02)
    assert all(p.wait(5) == 0 for p in procs)
    assert most == 3 and all(runs.entry(i).verdict == "done" for i in ids)


def test_dispatch_starts_a_member_outside_the_slots_and_cancel_ends_one(quick):
    jobqueue.set_grand_slots(1)
    started: list[str] = []
    first, second, third = (runs.new_id() for _ in range(3))
    threads = [member(first, started, hold=1.0), member(second, started), member(third, started)]
    time.sleep(0.2)
    assert session_jobs.dispatch_run(second) == 0
    assert session_jobs.cancel_run(third) == 0
    for thread in threads:
        thread.join(10)
    assert started == [first, second]
    assert runs.entry(second).queue_id == second and runs.entry(second).queue.dispatched_from == runs.GRAND
    assert runs.entry(third).verdict == "cancelled"


def test_prioritise_puts_a_member_before_the_first_waiter(quick):
    jobqueue.set_grand_slots(1)
    started: list[str] = []
    ids = [runs.new_id() for _ in range(3)]
    threads = [member(ids[0], started, hold=0.6), member(ids[1], started), member(ids[2], started)]
    time.sleep(0.15)
    assert session_jobs.prioritise_run(ids[2]) == 0
    for thread in threads:
        thread.join(10)
    assert started == [ids[0], ids[2], ids[1]]


def test_merge_moves_a_queue_s_waiters_into_the_grand_queue_and_out_again(quick):
    jobqueue.set_grand_slots(1)
    head = runs.new_id()
    runs.begin(head, {"config": "/w/configs/P/h.toml", "configurations": ["c"]})         # running: this process
    got: dict = {}
    waiter = runs.new_id()
    thread = threading.Thread(target=lambda: got.update(jobqueue.wait_turn(waiter, head, {"config": "/w/configs/P/w.toml"})),
                              daemon=True)
    thread.start()
    time.sleep(0.15)
    blocker: list[str] = []
    busy = member(runs.new_id(), blocker, hold=0.8)                  # the grand queue's slot taken
    assert cli_runs.merge_queues(head, "grand") == 0
    time.sleep(0.3)
    entry = runs.entry(waiter)
    assert entry.queue_id == runs.GRAND and entry.queued and entry.queue.joined is not None and entry.queued_to is None
    thread.join(10)
    assert got["queue"] == runs.GRAND and got["began"] >= runs.entry(blocker[0]).finished
    busy.join(5)
    with pytest.raises(cli.HeimdallError, match="one queue"):
        cli_runs.merge_queues("grand", "grand")
    with pytest.raises(cli.HeimdallError, match="no waiting run"):
        cli_runs.merge_queues(head, "grand")


def test_merge_appends_one_queue_s_waiters_after_another_s_last(quick):
    a, b = runs.new_id(), runs.new_id()
    for head in (a, b):
        runs.begin(head, {"config": "/w/configs/P/h.toml", "configurations": ["c"]})
    got: dict = {}
    w1, w2, x = runs.new_id(), runs.new_id(), runs.new_id()
    threads = []
    for me, to in ((w1, a), (w2, w1), (x, b)):
        threads.append(threading.Thread(target=lambda me=me, to=to: got.update({me: jobqueue.wait_turn(me, to, {})}), daemon=True))
        threads[-1].start()
        deadline = time.time() + 5
        while not (runs.entry(me) or runs.RunEntry()).queued and time.time() < deadline:
            time.sleep(0.01)
    assert cli_runs.merge_queues(a, b) == 0
    time.sleep(0.3)
    assert runs.entry(w1).queued_to == x and runs.entry(w2).queued_to == w1
    assert [e.id for e in runs.queue_of(runs.entries(), b)] == [b, x, w1, w2]
    for run_id in (a, b, x, w1, w2):
        runs.finish(run_id, 0)
    for thread in threads:
        thread.join(5)


def test_the_current_list_says_the_grand_queue_and_members_name_it():
    jobqueue.set_grand_slots(2)
    a, b = runs.new_id(), runs.new_id()
    now = time.time()
    runs.begin(a, {"config": "/w/configs/P/a.toml", "configurations": ["c"], "queue": runs.GRAND, "queued": False,
                   "joined": now - 3, "began": now - 2})
    runs.begin(b, {"config": "/w/configs/P/b.toml", "configurations": ["c"], "queue": runs.GRAND, "queued": True,
                   "joined": now - 1})
    lines = house_status.runs_listing(runs.entries(), [], {}, now=time.time())
    assert lines[0] == "current · grand queue: 1 running of 2 slot(s), 1 waiting"
    assert any("| queue grand 2 of 2 |" in line for line in lines)


def test_run_with_queue_is_refused_beside_queued_to_and_a_look(capsys):
    assert cli.main(["run", "Demo/jets", "--queue", "--queued-to", "1"]) != 0
    assert "give one" in capsys.readouterr().err
    assert cli.main(["run", "Demo/jets", "--queue", "--plan"]) != 0
    assert "--queue queues a run" in capsys.readouterr().err
    with pytest.raises(cli.HeimdallError, match="a number from 1"):
        cli_runs.queue_slots(0)


def _spawned(monkeypatch) -> list[tuple[list[str], str]]:
    """runs.spawn faked: each worker's entry taken over as a real one would (a grand member waiting, or a run queued to the
    one its --queued-to names)."""
    spawned: list[tuple[list[str], str]] = []

    def spawn(argv: list[str], run_id: str, log: Path) -> subprocess.Popen:
        spawned.append((argv, run_id))
        proc = subprocess.Popen(["sleep", "0.5"])
        to = argv[argv.index("--queued-to") + 1] if "--queued-to" in argv else None
        fields = {"queue": runs.GRAND, "queued": True, "joined": time.time()} if "--queue" in argv else \
            {"queue": runs.entry(to).queue_id or to, "queued_to": to, "queued": True} if to else {}
        runs.update(run_id, **runs.here(proc.pid), **fields)
        return proc

    monkeypatch.setattr(runs, "spawn", spawn)
    return spawned


def test_run_with_queue_starts_a_worker_waiting_in_the_grand_queue(monkeypatch, capsys):
    spawned = _spawned(monkeypatch)
    assert cli.main(["run", "Demo/jets", "single", "--queue", "--detach"]) == 0
    (argv, run_id), = spawned
    assert "--queue" in argv and "--detach" not in argv and "--queued-to" not in argv
    assert runs.entry(run_id).queue_id == runs.GRAND and runs.entry(run_id).queued
    assert "in the grand queue: 0 running of 1 slot(s), 1 waiting" in capsys.readouterr().out
    assert runs.again(runs.entry(run_id))[-1] == "--detach" and "--queue" not in runs.again(runs.entry(run_id))


def test_a_sweep_with_queue_is_one_chain_its_head_a_grand_member(monkeypatch, capsys):
    from runner import config_model
    monkeypatch.setattr(config_model.Errand, "runs", lambda self, name: ["single", "pdf"])
    spawned = _spawned(monkeypatch)
    assert cli.main(["run", "Demo/jets", "--queue"]) == 0
    (head, head_id), (second, second_id) = spawned
    assert "--queue" in head and "--queued-to" not in head
    assert "--queue" not in second and second[second.index("--queued-to") + 1] == head_id
    running, waiting = jobqueue.grand(runs.entries())
    assert [e.id for e in waiting] == [head_id]                    # only the head takes a slot; the rest follow it


def test_resume_queue_relaunches_lost_grand_members_at_their_places(monkeypatch, capsys):
    lost = []
    for joined in (100.0, 50.0):
        run_id = runs.new_id()
        runs.begin(run_id, {"config": "/w/configs/P/a.toml", "configurations": ["c"], "queue": runs.GRAND, "queued": True,
                            "joined": time.time() - joined, "pid": 2 ** 22 + 7, "argv": ["run", "P/a", "c", "--queue"]})
        lost.append(run_id)
    calls = []
    monkeypatch.setattr(cli_runs, "relaunch_entry", lambda e, ref, resuming, **kw: calls.append((e.id, kw)) or 0)
    assert cli_runs.resume_queue(lost[0]) == 0
    assert [(i, kw["grand"]) for i, kw in calls] == [(i, runs.entry(i).queue.joined) for i in lost]
    assert "in the grand queue at its place" in capsys.readouterr().out


def test_a_waiter_takes_a_kept_place_once(monkeypatch, quick):
    monkeypatch.setenv(runs.GRAND_PLACE_VAR, "12.5")
    jobqueue.set_grand_slots(1)
    blocker = runs.new_id()
    runs.begin(blocker, {"queue": runs.GRAND, "queued": False, "joined": 1.0, "began": time.time()})   # the slot taken
    me = runs.new_id()
    thread = threading.Thread(target=lambda: jobqueue.wait_slot(me, {}), daemon=True)
    thread.start()
    time.sleep(0.2)
    assert runs.entry(me).queue.joined == 12.5 and runs.GRAND_PLACE_VAR not in os.environ
    runs.finish(blocker, 0)
    thread.join(5)
