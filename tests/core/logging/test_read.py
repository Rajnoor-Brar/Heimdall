"""Reading logstreams (round 61 P4c; design 31 03 § Readers): one file of each format, many merged in 03's order, a
point's logs found packed or not."""

from __future__ import annotations

import zstandard

from core.logging import pack, read, stream


def _stream(path, codes, packaging="normal", level=5, staff="w_00_001"):
    with stream.Stream(path, staff=staff, level=level, packaging=packaging) as s:
        for code in codes:
            s.log(0, code)
            s.flush(wait=True)


def test_avro_of_every_codec(scratch):
    for packaging in ("throughput", "normal"):
        path = scratch / f"{packaging}.avro"
        _stream(path, ["beat", "task.started"], packaging)
        assert [r["code"] for r in read.records(path)] == ["beat", "task.started"]


def test_min_crit_and_since(scratch):
    path = scratch / "f.avro"
    with stream.Stream(path, staff="f00", level=5) as s:
        s.log(0, "beat")
        s.log(3, "disk.low", path="/x", free="1G", floor="5G")
    assert [r["code"] for r in read.records(path, min_crit=3)] == ["disk.low"]
    last = list(read.records(path))[-1]["ts_us"]
    assert [r["code"] for r in read.records(path, since=last)] == ["disk.low"]


def test_plain_and_zst(scratch):
    (scratch / "sherpa.2.log").write_text("one\ntwo\n", encoding="utf-8")
    compressor = zstandard.ZstdCompressor(level=3)
    (scratch / "sherpa.3.log.zst").write_bytes(compressor.compress(b"one\n") + compressor.compress(b"two\n"))
    for name, fence in (("sherpa.2.log", 2), ("sherpa.3.log.zst", 3)):
        got = list(read.records(scratch / name))
        assert [(r["args"]["line"], r["fence"], r["args"]["tool"]) for r in got] == [("one", fence, "sherpa"),
                                                                                      ("two", fence, "sherpa")]


def test_merge_orders_by_time_then_file_then_mono(scratch):
    a, b = scratch / "a.avro", scratch / "b.avro"
    with stream.Stream(a, staff="f01", level=5) as one, stream.Stream(b, staff="f02", level=5) as two:
        for n in range(5):
            one.log(0, "beat")
            two.log(0, "beat")
    merged, said = read.merge([a, b])
    assert len(merged) == 10 and not said
    keys = [(r["ts_us"], r["staff"], r["mono_us"]) for r in merged]
    order = {"f01": 0, "f02": 1}
    assert [(t, order[s], m) for t, s, m in keys] == sorted((t, order[s], m) for t, s, m in keys)


def test_a_points_logs_found_packed_or_not(scratch):
    attempt = scratch / "logs" / "001"
    point = attempt / "points" / "p1"
    _stream(point / "shards" / "s01" / "pythia.1.avro", ["task.started", "task.done"])
    _stream(point / "shards" / "s02" / "pythia.1.avro", ["task.started"])
    (point / "shards" / "s01" / "pythia.1.log").write_text("tail\n", encoding="utf-8")
    before = read.point_logs(attempt, "p1")
    assert sorted(p.suffix for p in before) == [".avro", ".avro", ".log"]
    rows = read.merge(before)[0]
    pack.pack_point(attempt, "p1")
    after = read.point_logs(attempt, "p1")
    assert sorted(p.suffix for p in after) == [".log", ".parquet"]
    packed = read.merge(after)[0]
    strip = lambda r: (r["code"], r["ts_us"], r["mono_us"])                        # noqa: E731
    assert sorted(map(strip, packed)) == sorted(map(strip, rows))
    assert {r.get("shard") for r in packed if r["code"] != "tool.line"} == {"s01", "s02"}
