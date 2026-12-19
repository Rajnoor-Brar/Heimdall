"""A logstream's writer (round 61 P4a; design 31 03 § Writers): intensity filters before anything, the file is made at
the first kept record, blocks are written on time, at once for an Error, and at close; a writer killed mid-stream
leaves a file read to its last whole block, saying how many it could not read."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import textwrap
import time

import fastavro
import pytest

from conftest import REPO
from core.logging import read, stream


def _blocks(path) -> list[int]:
    with open(path, "rb") as handle:
        return [block.num_records for block in fastavro.block_reader(handle)]


def test_below_the_intensity_nothing_is_written(scratch):
    path = scratch / "f.avro"
    with stream.Stream(path, staff="w_00_001", level=2) as s:     # STANDARD: Error and above
        assert not s.log(0, "task.started", task="p1")
        assert not s.log(2, "task.retry", task="p1", tries=1, max_tries=2, cause="failed")
    assert not path.exists()


def test_the_file_is_made_at_the_first_kept_record(scratch):
    path = scratch / "f.avro"
    s = stream.Stream(path, staff="w_00_001", level=5, flush_every=60)
    assert not path.exists()
    s.log(0, "beat")
    s._executor.submit(lambda: None).result()
    assert path.exists() and _blocks(path) == []                 # the header only: no block before its time
    s.close()
    assert _blocks(path) == [1]


def test_an_error_is_flushed_at_once_and_the_rest_on_time(scratch):
    path = scratch / "f.avro"
    s = stream.Stream(path, staff="w_00_001", level=5, flush_every=0.2)
    s.log(0, "beat")
    s.log(0, "beat")
    s.log(3, "task.failed", task="p1", tool="pythia", cause="failed", exit=2)
    s._executor.submit(lambda: None).result()
    assert _blocks(path) == [3]
    s.log(0, "beat")
    deadline = time.monotonic() + 5
    while _blocks(path) != [3, 1] and time.monotonic() < deadline:
        time.sleep(0.05)
    assert _blocks(path) == [3, 1]                               # the timer's block, without a record after it
    s.close()
    got = list(read.records(path))
    assert [r["code"] for r in got] == ["beat", "beat", "task.failed", "beat"]
    assert got[2]["args"] == {"tool": "pythia", "cause": "failed", "exit": 2}


def test_the_header_holds_the_static_facts(scratch):
    path = scratch / "f.avro"
    with stream.Stream(path, staff="overseer", level=2, metadata={"run": "u", "attempt": 3}) as s:
        s.log(4, "slurm.submit", job="foreman-8", stderr="denied")
    with open(path, "rb") as handle:
        meta = fastavro.reader(handle).metadata
    assert meta["avro.codec"] == "zstandard"
    assert {k: meta[k] for k in ("heimdall.format", "heimdall.staff", "heimdall.intensity", "heimdall.run",
                                 "heimdall.attempt")} == {"heimdall.format": "1", "heimdall.staff": "overseer",
                                                          "heimdall.intensity": "2", "heimdall.run": "u",
                                                          "heimdall.attempt": "3"}


@pytest.mark.parametrize("packaging, codec", [("throughput", "null"), ("normal", "zstandard"), ("archive", "zstandard")])
def test_each_packaging_level_writes_its_codec(scratch, packaging, codec):
    path = scratch / f"{packaging}.avro"
    with stream.Stream(path, staff="f00", level=5, packaging=packaging) as s:
        s.log(0, "beat")
    with open(path, "rb") as handle:
        assert fastavro.reader(handle).metadata["avro.codec"] == codec


def test_names():
    assert stream.tool_file(REPO, "pythia", 3).name == "pythia.3.avro"
    assert stream.overseer_file(REPO, 2).name == "overseer.2.avro"


WRITER = textwrap.dedent("""
    import sys, time
    sys.path.insert(0, sys.argv[2])
    from core.logging import stream
    s = stream.Stream(sys.argv[1], staff="w_00_001", level=5, flush_every=0.005)
    n = 0
    while True:
        s.log(0, "tool.line", tool="pythia", line=f"line {n:08d} " + "x" * 200)
        n += 1
        if n % 50 == 0:
            time.sleep(0.001)
""")


def test_a_writer_killed_mid_stream_leaves_its_whole_blocks(scratch):
    path = scratch / "killed.avro"
    writer = subprocess.Popen([sys.executable, "-c", WRITER, str(path), str(REPO / "framework3")])
    deadline = time.monotonic() + 30
    while (not path.exists() or path.stat().st_size < 200_000) and time.monotonic() < deadline:
        time.sleep(0.02)
    os.kill(writer.pid, signal.SIGKILL)
    writer.wait()
    got = read.read_avro(path)
    lines = [r["args"]["line"][:13] for r in got.records]
    assert len(lines) > 100
    assert lines == [f"line {n:08d}" for n in range(len(lines))]          # in order, none lost before the tear
    assert got.unread in (0, 1)


def test_a_torn_last_block_is_said(scratch):
    path = scratch / "torn.avro"
    with stream.Stream(path, staff="f00", level=5, packaging="throughput") as s:
        for n in range(3):
            s.log(0, "beat")
            s.flush(wait=True)
    whole = path.read_bytes()
    path.write_bytes(whole[:-20])
    got = read.read_avro(path)
    assert len(got.records) == 2 and got.unread == 1
    assert got.said == f"(1 block of {path} not read)"
    path.write_bytes(whole[:-20] + b"\0" * 40 + whole[-16:])              # a block of garbage ending on a marker
    assert read.read_avro(path).unread == 1
