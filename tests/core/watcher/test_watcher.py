"""The watcher's view (round 63 P9a; design 31 · 06 § The watcher), over recorded `.state` fixtures (`recorded.py`):
a direct run, a Slurm run with a lost foreman, a finished run. Files on disk, no process; the watcher's clock a
test's own.

- every number as written, with its method; an unfilled RSS not shown; a tool without a total a spinner;
- a point with no task in this launch shown as such and in no total;
- a file re-read only when its stat changed; its age by the watcher's own clock since its seq moved, never by
  `written_ms`; `unheard <age>` past `lost_after`;
- the end read from `logs/<attempt>/state/` and the `end` line;
- the staff's logs at Warning and above, worded by the catalogue;
- no arithmetic on a state's field in `core/watcher/`'s source (07)."""

from __future__ import annotations

import io
import os
import time
import tokenize
from pathlib import Path

import msgspec
import pytest

from core.logging import state as statemod
from core.logging.stream import Stream
from core.watcher import find, logs, view
from recorded import CASES, FIXTURES, copy, write

WATCHER = Path(view.__file__).resolve().parent


@pytest.fixture(scope="module", autouse=True)
def fixtures(tmp_path_factory):
    if os.environ.get("HEIMDALL_WRITE_FIXTURES") == "1":
        write(FIXTURES)
    assert all((FIXTURES / case).is_dir() for case in CASES), "no fixtures: HEIMDALL_WRITE_FIXTURES=1 writes them"


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self) -> float:
        return self.t


def test_a_direct_run_as_written(scratch):
    record = copy("direct", scratch)
    run = view.watch(record, find.Reader(Clock()))
    assert run is not None and not run.ended and run.scheduler == "direct" and run.attempt == 1
    assert run.method["progress"] == run.progress.method                 # every number with its method
    (f00,) = run.foremen
    assert f00.foreman == "f00" and len(f00.workers) == 2 and f00.unheard == ""
    first, second = f00.workers
    assert first.rss_mb is None                                          # left 0 by the staff: not shown
    assert second.rss_mb == 812.5
    assert not first.tools[0].spinner and (first.tools[0].count, first.tools[0].total) == (2000, 5000)
    assert second.tools[0].spinner                                       # no total
    assert first.eta.method == "3000 events at 48 ev/s"


def test_a_point_left_out_of_the_launch_is_not_pending_and_in_no_total(scratch):
    record = copy("direct", scratch)
    run = view.watch(record, find.Reader(Clock()))
    outside = {p.point: p for p in run.points if not p.in_launch}
    assert set(outside) == {"pc", "pz"}
    assert all(p.state == "not in this launch" for p in outside.values())
    assert run.totals.points.total == 2                                  # pa and pb


def test_a_slurm_run_with_a_lost_foreman(scratch):
    record = copy("slurm_lost", scratch)
    run = view.watch(record, find.Reader(Clock()))
    assert (run.scheduler, run.job, run.host) == ("slurm", "5000", "login1")    # the overseer's own word on its launch
    by = {f.foreman: f for f in run.foremen}
    assert set(by) == {"f01", "f02"}
    assert by["f02"].state == "lost" and by["f02"].health == "lost" and by["f02"].job == "5002"
    assert by["f01"].job == "5001" and by["f01"].host == "node7"


def test_a_finished_run_is_read_from_its_attempts_state(scratch):
    record = copy("finished", scratch)
    assert not (record / "live" / "overseer.state").exists()
    run = view.watch(record, find.Reader(Clock()))
    assert run.ended and run.end["verdict"] == "done" and run.unheard == ""
    assert [f.foreman for f in run.foremen] == ["f00"]
    assert (run.foremen[0].state, run.foremen[0].health) == ("gone", "")          # it left: the overseer judges it not


def test_a_file_is_reread_only_when_its_stat_changes_and_aged_by_the_watchers_clock(scratch):
    record = copy("direct", scratch)
    clock = Clock()
    reader = find.Reader(clock)
    path = record / "live" / "overseer.state"
    first, age = reader.read(path, statemod.OverseerState)
    assert age == 0.0
    clock.t += 30
    again, age = reader.read(path, statemod.OverseerState)
    assert again is first and age == 30.0                                # same stat: not read again
    moved = msgspec.structs.replace(first, seq=first.seq + 1, written_ms=1)   # written "long ago" by another clock
    path.write_bytes(msgspec.msgpack.encode(moved))
    clock.t += 5
    now, age = reader.read(path, statemod.OverseerState)
    assert now.seq == first.seq + 1 and age == 0.0                       # its seq moved: age from now, not written_ms


def test_a_file_unmoved_past_lost_after_is_unheard(scratch):
    record = copy("direct", scratch)
    clock = Clock()
    reader = find.Reader(clock)
    first = view.watch(record, reader, lost_after=60)
    clock.t += 74
    run = view.watch(record, reader, lost_after=60)
    assert run.unheard == "unheard 74 s"
    assert run.foremen[0].unheard == "unheard 74 s" and run.foremen[0].workers[0].unheard == "unheard 74 s"
    assert first.foremen[0].unheard == ""
    # health is the overseer's word, read from its file (it heard no beat from f00), never the watcher's clock
    assert run.foremen[0].health == first.foremen[0].health == "unheard"


def test_the_staffs_logs_at_warning_and_above_worded_by_the_catalogue(scratch):
    staff = scratch / "logs" / "001" / "staff"
    stream = Stream(staff / "overseer.1.avro", staff="overseer", level=5)
    stream.log(1, "slurm.submitted", job="5001", what="a foreman of 4 CPUs")
    stream.log(2, "wire.refused", peer="10.0.0.9")
    stream.close()
    lines, said = logs.staff_logs(scratch, 1)
    assert said == [] and [line.code for line in lines] == ["wire.refused"]
    assert lines[0].text == "a connection from 10.0.0.9 refused: it has no client key"
    lines, _ = logs.staff_logs(scratch, 1, min_crit=0)
    assert [line.code for line in lines] == ["slurm.submitted", "wire.refused"]


def test_a_tasks_plain_tool_log_is_read(scratch):
    folder = scratch / "logs" / "001" / "points" / "pa"
    folder.mkdir(parents=True)
    (folder / "pythia.1.log").write_text("line one\nline two\n", encoding="utf-8")
    lines, _ = logs.task_logs(scratch, 1, "pa")
    assert [line.text for line in lines] == ["line one", "line two"]


def _state_fields() -> set[str]:
    out = set()
    for kind in (statemod.OverseerState, statemod.ForemanState, statemod.WorkerRow, statemod.ToolRow,
                 statemod.PointRow, statemod.ForemanRow, statemod.Count, statemod.Events, statemod.Shards,
                 statemod.StageRow, statemod.Totals, statemod.SlurmRow, statemod.LogRow, statemod.AskRow):
        out |= set(kind.__struct_fields__)
    return out | {"value", "seconds", "finish_ms"}


def test_no_arithmetic_on_a_state_field_in_the_watcher():
    fields = _state_fields()
    found = []
    for path in sorted(WATCHER.rglob("*.py")):
        tokens = [t for t in tokenize.generate_tokens(io.StringIO(path.read_text(encoding="utf-8")).readline)
                  if t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT, tokenize.INDENT,
                                    tokenize.DEDENT)]
        for i, token in enumerate(tokens):
            if token.type != tokenize.OP or token.string not in ("+", "-", "*", "/", "+=", "-=", "*=", "/="):
                continue
            before = tokens[i - 1] if i else None
            after = tokens[i + 1] if i + 1 < len(tokens) else None
            if before is None or before.type not in (tokenize.NAME, tokenize.NUMBER, tokenize.OP) or \
                    before.string in ("(", "[", ",", "=", "**"):
                continue                                                 # a unary sign or a star-arg
            for side in (before, after):
                if side is not None and side.type == tokenize.NAME and side.string in fields:
                    found.append(f"{path.name}:{token.start[0]}: {side.string} {token.string}")
    assert not found, "arithmetic on a state's field:\n" + "\n".join(found)
def test_a_line_written_after_a_later_one_of_another_file_is_read(scratch, monkeypatch):
    """Each of the staff writes its own file, held a moment: the log read on from its newest line lost such a line."""
    staff = scratch / "logs" / "001" / "staff"
    held, prompt = (Stream(staff / f"{name}.1.avro", staff=name, level=5) for name in ("f00", "overseer"))
    held.log(2, "wire.refused", peer="first")
    time.sleep(.002)
    prompt.log(2, "wire.refused", peer="second")
    prompt.close()
    log = logs.StaffLog(scratch, 1)
    log.look()
    assert [line.staff for line in log.lines] == ["overseer"]
    held.close()
    log.look()
    assert [line.staff for line in log.lines] == ["f00", "overseer"]      # in the order they happened, each once
    monkeypatch.setattr(logs.read, "read", lambda *a, **k: pytest.fail("a file that has not changed was read again"))
    log.look()
    assert len(log.lines) == 2
