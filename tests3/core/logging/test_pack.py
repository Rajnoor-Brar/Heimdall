"""The pack (round 61 P4c; design 31 03 § Packaging): a point's `.avro` files into one Parquet, rows equal, the
sources then deleted; a mismatch keeps them and says `pack.mismatch`; each whole stream recompressed at level 19."""

from __future__ import annotations

import collections
import subprocess
import sys

import pyarrow.parquet as pq
import zstandard

from conftest import REPO
from core.logging import pack, read, stream


def _point(attempt, shards=("s01", "s02", "s03"), records=40):
    point = attempt / "points" / "p1"
    for shard in shards:
        for tool, fence in (("pythia", 1), ("rivet", 1), ("rivet", 2)):
            with stream.Stream(point / "shards" / shard / f"{tool}.{fence}.avro", staff="w_00_001", level=5,
                               flush_every=0) as s:
                for n in range(records):
                    s.log(0, "tool.line", task=f"p1/shards/{shard}", tool=tool, line=f"{shard} {tool} {n}")
    return point


def test_a_point_packed(scratch):
    attempt = scratch / "001"
    point = _point(attempt)
    sources = sorted(point.rglob("*.avro"))
    counts = {p.relative_to(point).as_posix(): len(list(read.records(p))) for p in sources}
    done = pack.pack_point(attempt, "p1")
    assert done.parquet == attempt / "points" / "p1.parquet" and not done.mismatched
    assert done.rows == sum(counts.values()) == 9 * 40
    assert not list(point.rglob("*.avro")) and not list(attempt.rglob("*.tmp"))
    table = pq.read_table(done.parquet)
    assert collections.Counter(table.column("source").to_pylist()) == counts
    meta = pq.ParquetFile(done.parquet).metadata
    assert meta.num_row_groups == 3                                               # one a shard
    assert meta.row_group(0).column(0).compression == "ZSTD"
    rows = table.to_pylist()
    keys = [(r["shard"], r["tool"], r["fence"], r["ts_us"]) for r in rows]
    assert keys == sorted(keys)


class Said:
    def __init__(self):
        self.records = []

    def log(self, crit, code, **fields):
        self.records.append((crit, code, fields))


def test_a_mismatch_keeps_the_sources(scratch, monkeypatch):
    attempt = scratch / "001"
    point = _point(attempt, shards=("s01",))
    real = pack.count_back
    monkeypatch.setattr(pack, "count_back", lambda path: real(path) - collections.Counter({"shards/s01/rivet.2.avro": 1}))
    said = Said()
    done = pack.pack_point(attempt, "p1", log=said)
    assert done.parquet is None and done.mismatched == {"shards/s01/rivet.2.avro": (40, 39)}
    assert len(list(point.rglob("*.avro"))) == 3 and not (attempt / "points" / "p1.parquet").exists()
    assert said.records == [(3, "pack.mismatch", {"point": "p1", "file": "shards/s01/rivet.2.avro", "rows": 40,
                                                  "packed": 39})]
    assert [p.suffix for p in read.point_logs(attempt, "p1")] == [".avro"] * 3


def test_whole_streams_recompressed(scratch):
    attempt = scratch / "001"
    point = attempt / "points" / "p1"
    point.mkdir(parents=True)
    text = b"".join(f"line {n} of a tool that talks\n".encode() for n in range(5000))
    fast = zstandard.ZstdCompressor(level=1)
    frames = b"".join(fast.compress(text[i:i + 4096]) for i in range(0, len(text), 4096))
    (point / "sherpa.1.log.zst").write_bytes(frames)
    done = pack.pack_point(attempt, "p1")
    assert done.parquet is None and done.recompressed == [point / "sherpa.1.log.zst"]
    assert read.plain_text(point / "sherpa.1.log.zst") == text.decode()
    assert (point / "sherpa.1.log.zst").stat().st_size < len(frames)


def test_the_command(scratch):
    records = scratch / "records"
    _point(records / "logs" / "002", shards=("s01",), records=5)
    done = subprocess.run([sys.executable, "-m", "core.logging.pack", str(records), "--attempt", "2", "--point", "p1"],
                          capture_output=True, text=True, cwd=REPO / "framework3")
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "p1: 15 rows from 3 file(s)"
    assert (records / "logs" / "002" / "points" / "p1.parquet").is_file()
