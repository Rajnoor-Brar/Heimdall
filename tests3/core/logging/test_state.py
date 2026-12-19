"""`.state` files (round 62 P6c; design 31 · 02 § `.state` snapshots): written whole, read back as written, and only
when they moved, their `seq` one more each time."""

from __future__ import annotations

from core.logging import state
from core.logging.progress import Fraction
from core.logging.rate import Rate


def _overseer(**kw) -> state.OverseerState:
    return state.OverseerState(
        run="r", attempt=1, phase="running",
        stages=[state.StageRow(stage="points", weight=0.85, progress=Fraction(value=0.5, method="events-weighted"),
                               state="running", count=state.Count(done=1, running=1, total=2))],
        progress=Fraction(value=0.5, method="events-weighted; stages points 1.000"),
        rate=Rate(value=12.5, method="Σ over 1 running tasks"),
        points=[state.PointRow(point="p1", state="open", progress=Fraction(value=0.5, method="running"),
                               events=state.Events(done=5, total=10), shards=state.Shards())],
        alerts=[state.LogRow(ts_ms=1, crit=2, code="ask.refused", staff="overseer", args={"why": "not yours"})],
        **kw)


def test_a_state_reads_back_as_written(scratch):
    path = scratch / "live" / "overseer.state"
    writer = state.StateFile(path)
    assert writer.write(_overseer())
    back = state.read(path, state.OverseerState)
    assert back.seq == 1 and back.written_ms > 0
    assert back == _overseer(seq=1, written_ms=back.written_ms)
    assert [p.name for p in path.parent.iterdir()] == ["overseer.state"]           # no tmp left behind


def test_an_unchanged_state_is_not_written_and_a_changed_one_is_with_its_seq_one_more(scratch):
    path = scratch / "f00.state"
    writer = state.StateFile(path)
    first = state.ForemanState(foreman="f00", cores=4, slots=4, workers=[state.WorkerRow(worker="w_00_001")])
    assert writer.write(first)
    stamp = path.stat().st_mtime_ns
    assert not writer.write(first)
    assert path.stat().st_mtime_ns == stamp and state.read(path, state.ForemanState).seq == 1
    assert writer.write(state.ForemanState(foreman="f00", cores=4, slots=4, state="draining"))
    assert state.read(path, state.ForemanState).seq == 2
