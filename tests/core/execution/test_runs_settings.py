"""`[runs]` read over machine.toml (round 63 P0b; A14): its defaults under machine.toml's own `[runs]`, under a
launch's. A key of today's `[runs]` is ignored with a Notice `settings.retired`; a typo is refused, naming the
nearest."""

from __future__ import annotations

import pytest
import zmq.asyncio

from core.execution import settings
from core.execution.overseer import Overseer
from core.logging import read
from core.primitives.errors import HeimdallError
from graphs import made, point, task


@pytest.fixture
def machine(scratch, monkeypatch):
    """A machine of the test's own, its machine.toml written by `write`."""
    root = scratch / "machine"
    root.mkdir()
    monkeypatch.setenv("HIMINBJORG", str(root))

    def write(text: str):
        (root / "machine.toml").write_text(text, encoding="utf-8")
    return write


def test_machine_runs_reach_the_overseer_under_a_launchs(scratch, machine):
    machine("[runs]\nlease = 30.0\nbusy_wait = 5.0\n")
    assert settings.runs()["lease"] == 30.0
    assert settings.runs({"busy_wait": 1.0})["busy_wait"] == 1.0
    made(scratch / "rec", [task("pa")], [point("pa")]).close()
    ctx = zmq.asyncio.Context()
    ov = Overseer(scratch / "rec", 1, desk="inproc://d", beats="inproc://b", context=ctx, workdir=scratch / "w",
                  complete=lambda spec: None)
    try:
        assert (ov.settings["lease"], ov.settings["busy_wait"]) == (30.0, 5.0)
    finally:
        ctx.term()


def test_a_retired_key_gives_its_notice_and_changes_nothing(scratch, machine):
    machine("[runs]\nheartbeat = 10\nlive_every = 5\nlost_after = 90.0\n")
    base = settings.defaults()
    assert settings.runs() == {**base, "lost_after": 90.0}
    assert settings.retired() == ["heartbeat", "live_every"]
    made(scratch / "rec", [task("pa")], [point("pa")]).close()
    ctx = zmq.asyncio.Context()
    ov = Overseer(scratch / "rec", 1, desk="inproc://d2", beats="inproc://b2", context=ctx, workdir=scratch / "w",
                  complete=lambda spec: None, level=4)                 # intensity 4 keeps a Notice
    ov.start()
    ov.close()
    ctx.term()
    (stream,) = (scratch / "rec" / "logs" / "001" / "staff").glob("overseer.*.avro")
    notices = [r for r in read.records(stream) if r["code"] == "settings.retired"]
    assert [r["crit"] for r in notices] == [1, 1]
    assert ["heartbeat" in str(r["args"]) for r in notices] == [True, False]


@pytest.mark.parametrize("text, words", [
    ("[runs]\nleese = 30.0\n", ["no 'leese'", "did you mean 'lease'"]),
    ("[runs]\nlease = \"long\"\n", ["lease must be a number"]),
    ("[runs]\nrespawn = 1.5\n", ["respawn must be a whole number"]),
    ("[runs]\nspares = \"first\"\n", ["spares", "last, on_failure"]),
    ("[runs]\norder = \"file\"\n", ["'order' is no key of [runs] now", "task_order", "[slurm]"]),
])
def test_a_wrong_key_is_refused(machine, text, words):
    machine(text)
    with pytest.raises(HeimdallError) as error:
        settings.runs()
    assert all(w in error.value.render() for w in words), error.value.render()


def test_a_launchs_typo_is_refused(machine):
    machine("")
    with pytest.raises(HeimdallError, match="no 'orphan'"):
        settings.runs({"orphan": 1.0})
