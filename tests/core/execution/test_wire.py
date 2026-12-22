"""The wire (round 62 P6b; design 31 · 01 § The wire): every message of 01's tables a tagged msgspec struct in an
envelope (`run`, `sender`, `seq` from 1, `sent_ms`, `to`); every staff socket with `LINGER` 1000 ms, a beat's PUSH
with `SNDHWM` 100."""

from __future__ import annotations

import msgspec
import pytest
import zmq

from core.execution import wire
from core.primitives.spec import Outcome, TaskSpec

SPEC = TaskSpec(kind="internal", name="post", stage="post")
DONE = Outcome(verdict="done")
EVERY = [
    wire.Hello(who="f03", job="4812345+1", host="n1", pid=7, cores=64, slots=16, running=[("pth08", 4)]),
    wire.Want(), wire.Started(task="t", fence=1), wire.Busy(task="t", fence=1, key="ab12"),
    wire.Commit(task="t", fence=1, outcome=DONE), wire.Committed(task="t", fence=1),
    wire.Failed(task="t", fence=1, outcome=Outcome(verdict="failed", cause="oom")), wire.Cancelled(task="t", fence=1),
    wire.Bye(reason="drained"), wire.Leaving(why="walltime"), wire.Requeue(task="t", fence=2),
    wire.Welcome(who="f03", settings={"lease": 120.0}, keep=["a"], abandon=["b"]),
    wire.Assign(task="t", fence=2, spec=SPEC, attempt=3), wire.NoWork(retry_after_s=5.0), wire.Ack(),
    wire.CommitOk(task="t", fence=1), wire.CommitDenied(task="t", fence=1, why="stale"),
    wire.Cancel(task="t", fence=1, why="a spare"), wire.Drain(why="walltime"), wire.Pause(), wire.Resume(), wire.Quit(),
    wire.WorkerBeat(who="w_03_017", task="t", fence=1, phase="compute", group=1, groups=2,
                    tools=[wire.ToolBeat(tag="pythia", count=500, total=1000, line="500 events", line_ms=9)]),
    wire.ForemanBeat(who="f03", slots=16, busy=3, workers=[wire.WorkerBeat(who="w_03_001")]),
]


def test_every_message_is_in_the_union():
    assert {type(m) for m in EVERY} == set(wire.Body.__args__)


@pytest.mark.parametrize("body", EVERY, ids=lambda m: type(m).__name__)
def test_each_round_trips_in_its_envelope(body):
    sender = wire.Sender("run-uuid", "w_03_017")
    first, second = wire.decode(sender.wrap(body)), wire.decode(sender.wrap(body, to="f03"))
    assert first.body == body and type(first.body) is type(body)
    assert (first.run, first.sender, first.seq, second.seq, first.to, second.to) == (
        "run-uuid", "w_03_017", 1, 2, "", "f03")
    assert first.sent_ms > 0 and first.format == wire.FORMAT


def test_another_shape_is_refused():
    with pytest.raises(msgspec.ValidationError):
        wire.decode(msgspec.msgpack.encode({"run": "r", "sender": "s", "seq": 1, "sent_ms": 0, "body": {"type": "Teleport"}}))


def test_every_staff_socket_lingers_and_a_beats_push_is_bounded():
    context = zmq.Context()
    try:
        for kind in (zmq.ROUTER, zmq.DEALER, zmq.PULL, zmq.PUSH):
            sock = wire.socket(context, kind, identity="w_03_017" if kind == zmq.DEALER else None)
            assert sock.getsockopt(zmq.LINGER) == 1000
            if kind == zmq.PUSH:
                assert sock.getsockopt(zmq.SNDHWM) == 100
            if kind == zmq.DEALER:
                assert sock.getsockopt(zmq.IDENTITY) == b"w_03_017"
            sock.close()
    finally:
        context.term()
