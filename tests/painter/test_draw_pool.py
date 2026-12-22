"""draw.pool (round 41 P1.2, P1.3; V542, V543): the budget, the command's one pool, the same bytes at any width; a
job that raises, a worker that dies, a stop."""

from __future__ import annotations

import os
import signal
import sys
import threading
import time
from pathlib import Path

import pytest

from painter.draw import pool
from painter.draw.graph import Call, Graph, Job

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="the affinity and the forkserver are Linux's")


def py(id, function, *args, needs=(), writes=(), group="g", cost=1.0, after=None):
    return Job(id, "py", Call("draw_jobs", function, args), needs=tuple(needs), writes=tuple(map(Path, writes)),
               group=group, cost=cost, after=after)


def cmd(id, *argvs, writes=(), group="g", needs=()):
    return Job(id, "cmd", tuple((tuple(a), None) for a in argvs), writes=tuple(map(Path, writes)), group=group, needs=tuple(needs))


def most_at_once(spans) -> int:
    events = sorted([(s, 1) for s, _ in spans] + [(e, -1) for _, e in spans])
    now = peak = 0
    for _, step in events:
        now += step
        peak = max(peak, now)
    return peak


@pytest.fixture
def six(monkeypatch):
    monkeypatch.setattr(pool.os, "sched_getaffinity", lambda pid: set(range(6)), raising=False)


# ── the budget, the pool, the bytes (P1.2) ─────────────────────────────────────────────────────────

def test_budget_sixty_jobs_never_run_more_than_the_slots_at_once(scratch, six):
    jobs = [py(f"j{i}", "record", f"j{i}", 0.05, writes=[scratch / f"j{i}.txt"]) for i in range(60)]
    outcome = pool.run(Graph(jobs), workers=4)
    assert len(outcome.done) == 60 and not outcome.failed
    spans = [tuple(map(int, (scratch / f"j{i}.txt").read_text(encoding="utf-8").split()[1:])) for i in range(60)]
    assert most_at_once(spans) <= 4
    assert not list(scratch.glob("*.part.*"))
    assert outcome.whole == {"g"} and not outcome.incomplete


def test_budget_a_mixed_graph_holds_the_bound_for_py_and_cmd_alike(scratch, six):
    """Twelve sleeping commands that log their span and twelve py jobs, at three slots: never more than three at once."""
    log = scratch / "spans"
    log.mkdir()
    shell = 'echo "$(date +%s%N) $(sleep 0.1; date +%s%N)" > {}'
    jobs = [cmd(f"c{i}", ["sh", "-c", shell.format(log / f"c{i}")]) for i in range(12)]
    jobs += [py(f"p{i}", "record", f"p{i}", 0.1, writes=[log / f"p{i}.py"]) for i in range(12)]
    outcome = pool.run(Graph(jobs), workers=3)
    assert len(outcome.done) == 24
    import time
    offset = time.time_ns() - time.monotonic_ns()               # the py jobs' monotonic clock, as the shell's
    spans = []
    for path in log.iterdir():
        words = path.read_text(encoding="utf-8").split()
        spans.append((int(words[-2]) + offset, int(words[-1]) + offset) if path.suffix == ".py" else (int(words[0]), int(words[1])))
    assert most_at_once(spans) <= 3


def test_bytes_are_the_same_at_one_worker_and_at_six(scratch, six):
    def files(workers, where):
        jobs = [py(f"t{i}", "content", f"page {i}\n" * (i + 1), writes=[where / f"t{i}.txt"]) for i in range(20)]
        pool.run(Graph(jobs), workers=workers)
        return {p.name: p.read_bytes() for p in where.iterdir()}
    assert files(1, scratch / "one") == files(6, scratch / "six") and len(files(6, scratch / "again")) == 20


def test_reuse_a_second_pass_runs_on_the_same_pool(scratch, six):
    first = pool.run(Graph([py(f"a{i}", "pid", 0.05) for i in range(8)]), workers=2)
    second = pool.run(Graph([py(f"b{i}", "pid", 0.05) for i in range(8)]), workers=2)
    assert set(second.done.values()) & set(first.done.values())
    assert os.getpid() not in set(first.done.values())


def test_reuse_one_slot_runs_in_this_process(scratch, six):
    outcome = pool.run(Graph([py("a", "pid"), py("b", "pid")]), workers=1)
    assert set(outcome.done.values()) == {os.getpid()}


def test_reuse_a_job_sees_the_parents_environment_and_leaves_none_behind(scratch, six, monkeypatch):
    monkeypatch.setenv("DRAW_JOBS_SEEN", "now")
    first = pool.run(Graph([py(f"e{i}", "environ", "DRAW_JOBS_SEEN") for i in range(4)]), workers=2)
    assert set(first.done.values()) == {"now"}
    after = pool.run(Graph([py(f"l{i}", "left", cost=1) for i in range(4)]), workers=2)
    assert set(after.done.values()) == {None} and "DRAW_JOBS_LEFT" not in os.environ


def test_a_job_that_writes_nothing_it_said_fails(scratch, six):
    outcome = pool.run(Graph([py("f", "forgets", writes=[scratch / "f.png"])]), workers=1)
    assert outcome.failed["f"][0] == f"did not write {scratch / 'f.png'}"


def test_after_adds_jobs_that_run_in_the_same_pass(scratch, six):
    def more(result):
        return [py(f"page{i}", "content", f"{i}", needs=["typeset"], writes=[scratch / f"page{i}.txt"]) for i in range(3)]
    outcome = pool.run(Graph([py("typeset", "pid", after=more)]), workers=3)
    assert sorted(outcome.done) == ["page0", "page1", "page2", "typeset"]


# ── failures, a dead worker, a stop (P1.3) ──────────────────────────────────────────────────────────

def test_raises_a_job_fails_with_its_traceback_and_what_needs_it_is_skipped(scratch, six):
    jobs = [py("bad", "fails", "no axes", group="a"), py("next", "pid", needs=["bad"], group="a"),
            py("last", "pid", needs=["next"], group="a"), py("other", "pid", group="b")]
    said = []
    outcome = pool.run(Graph(jobs), workers=2, say_done=lambda job, state: said.append((job.id, state)))
    assert outcome.failed["bad"][0] == "ValueError: no axes" and "Traceback" in outcome.failed["bad"][1]
    assert outcome.skipped == {"next": "bad", "last": "bad"}
    assert outcome.whole == {"b"} and outcome.incomplete == {"a"}
    assert sorted(said) == [("bad", "failed"), ("last", "skipped"), ("next", "skipped"), ("other", "done")]


def test_raises_a_failing_command_names_its_exit(scratch, six):
    outcome = pool.run(Graph([cmd("tex", ["sh", "-c", "echo broken; exit 3"], ["true"])]), workers=1)
    assert outcome.failed["tex"][0] == "sh exited 3" and "broken" in outcome.failed["tex"][1]


def test_dies_the_job_that_kills_its_worker_is_failed_and_the_rest_are_drawn(scratch, six):
    jobs = [py("dies", "dies", 3, 0.2, cost=9)] + [py(f"ok{i}", "pid", 0.1) for i in range(8)]
    outcome = pool.run(Graph(jobs), workers=3)
    assert outcome.failed == {"dies": ("its worker died (exit 3)", "")}
    assert sorted(outcome.done) == [f"ok{i}" for i in range(8)]
    again = pool.run(Graph([py("after", "pid")] * 1), workers=3)           # the pool was made again
    assert again.done


def test_stop_starts_nothing_more_and_leaves_the_rest_stopped(scratch, six):
    settled = []
    jobs = [py(f"s{i}", "pid", 0.05, group=f"set{i // 5}") for i in range(20)]
    outcome = pool.run(Graph(jobs), workers=2, say_done=lambda job, state: settled.append(state),
                       should_stop=lambda: settled.count("done") >= 5, grace=5)
    assert 5 <= len(outcome.done) <= 7 and len(outcome.done) + len(outcome.stopped) == 20
    assert "set0" in outcome.whole and "set3" in outcome.incomplete


def test_stop_a_keyboard_interrupt_is_raised_again_with_the_outcome(scratch, six):
    count = []

    def interrupted():
        count.append(1)
        if len(count) == 3:
            raise KeyboardInterrupt
        return False
    with pytest.raises(KeyboardInterrupt) as caught:
        pool.run(Graph([py(f"k{i}", "pid", 0.2) for i in range(10)]), workers=2, should_stop=interrupted, grace=5)
    assert len(caught.value.outcome.stopped) >= 6


def test_stop_ends_a_running_command_at_once(scratch, six):
    settled = []
    jobs = [cmd("long", ["sleep", "30"]), py("quick", "pid", 0.1)]
    import time
    started = time.monotonic()
    outcome = pool.run(Graph(jobs), workers=2, say_done=lambda job, state: settled.append(job.id),
                       should_stop=lambda: "quick" in settled, grace=5)
    assert time.monotonic() - started < 10 and "long" in outcome.stopped and "quick" in outcome.done


def test_stop_leaves_no_part_file(scratch, six):
    """Four py jobs still writing when the stop comes, `grace` too short for them: each is ended, and nothing of
    theirs is left half written."""
    started = time.monotonic()
    jobs = [py(f"p{i}", "scribbles", 30, writes=[scratch / f"p{i}.txt"]) for i in range(4)]
    outcome = pool.run(Graph(jobs), workers=4, should_stop=lambda: time.monotonic() - started > 1.5, grace=0.5)
    assert outcome.stopped == {"p0", "p1", "p2", "p3"}
    assert list(scratch.glob("*.part*")) == [] and list(scratch.glob("p*.txt")) == []


def test_stop_by_a_keyboard_interrupt_leaves_no_part_file(scratch, six):
    started = time.monotonic()

    def interrupted():
        if time.monotonic() - started > 1.5:
            raise KeyboardInterrupt
        return False
    jobs = [py(f"q{i}", "scribbles", 30, writes=[scratch / f"q{i}.txt"]) for i in range(4)]
    with pytest.raises(KeyboardInterrupt) as caught:
        pool.run(Graph(jobs), workers=4, should_stop=interrupted, grace=0.5)
    assert caught.value.outcome.stopped == {"q0", "q1", "q2", "q3"}
    assert list(scratch.glob("*.part*")) == []


def test_stop_at_one_slot_leaves_no_part_file(scratch, six):
    """At one slot the job runs in this process: a Ctrl-C lands inside it."""
    timer = threading.Timer(0.5, os.kill, (os.getpid(), signal.SIGINT))
    timer.start()
    with pytest.raises(KeyboardInterrupt) as caught:
        pool.run(Graph([py("r0", "scribbles", 30, writes=[scratch / "r0.txt"])]), workers=1)
    timer.join()
    assert caught.value.outcome.stopped == {"r0"} and list(scratch.glob("*.part*")) == []


def test_stop_a_worker_is_deaf_to_sigint(scratch, six):
    """The pool's workers ignore SIGINT: a Ctrl-C reaches the parent alone (W4)."""
    outcome = pool.run(Graph([py(f"w{i}", "pid", 0.05) for i in range(4)]), workers=2)
    for worker in set(outcome.done.values()):
        os.kill(worker, signal.SIGINT)
    again = pool.run(Graph([py(f"v{i}", "pid", 0.05) for i in range(4)]), workers=2)
    assert set(again.done.values()) & set(outcome.done.values())


# ── a stage's pass stopped half way (P2.2) ──────────────────────────────────────────────────────────

def test_cleared_a_stop_lets_go_only_of_the_sets_drawn_whole(scratch, six):
    """plot._draw's pass stopped after the 3rd page of two sets of three, at one worker: set A was drawn whole and is
    let go of; set B, cleared and not drawn, stays in `say.cleared` for the stop to name."""
    from types import SimpleNamespace

    from plots import plot
    from plots import progress
    from test_mpl_drawing import curve, histogram, page
    todo = []
    for set_ in ("A", "B"):
        (scratch / set_).mkdir()
        for i in range(3):
            made = page(scratch, f"{set_}/p{i}", [curve(histogram(scratch, f"{set_}{i}", [5.0, 3.0, 4.0, float(i)]))])
            made.set, made.root = set_, scratch / set_
            todo.append(made)
    said = []
    say = progress.of(said.append)
    settled = []
    say.count = lambda name, done, total=None, **_: settled.append(done)
    failed = plot._draw(SimpleNamespace(plot={"workers": 1}), todo, "t", say, should_stop=lambda: len(settled) >= 3)
    assert say.cleared == {"B"}
    assert failed == 3 and "plot (mpl): 3 of 6 page(s) drawn in 2 page set(s)" in said
    assert (scratch / "A" / "p2.png").is_file() and not (scratch / "B" / "p0.png").exists()
