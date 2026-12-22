"""Packing a point's logs under ARCHIVE (design 31 03 § Packaging, "The pack"), its four steps:

1. read every `.avro` of the point (shards, tools, tries), each record gaining its file's columns (`shard`, `tool`,
   `source`, and `fence` where the record has none);
2. write `<point>.parquet.<pid>.tmp`: zstd at the level's `pack_level`, rows sorted by (shard, tool, fence, `ts_us`),
   dictionary encoding on `code`, `staff`, `tool`, one row group a shard; fsync, rename;
3. read it back and compare each source file's row count with its rows in the Parquet: equal, the `.avro` files go;
   unequal, they stay, the Parquet goes, and an Error `pack.mismatch` is logged (the logs stay readable either way);
4. recompress each whole-stream `.log.zst` at `repack_level`, the same way (write, fsync, rename).

`python -m core.logging.pack <records> --attempt N --point P` runs it (`heimdall stage pack` wraps it in round 62)."""

from __future__ import annotations

import argparse
import collections
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from core.logging import catalogue, read

COLUMNS = ("ts_us", "mono_us", "crit", "code", "staff", "task", "fence", "args", "exc", "observed_by",
           "shard", "tool", "source")


@dataclass
class Packed:
    parquet: Path | None                               # None: nothing to pack, or a mismatch
    rows: int = 0
    sources: int = 0
    mismatched: dict[str, tuple[int, int]] = field(default_factory=dict)    # source → (its rows, the Parquet's)
    unread: list[str] = field(default_factory=list)
    recompressed: list[Path] = field(default_factory=list)


def pack_point(attempt: Path, point: str, *, packaging: str = "archive", settings: dict | None = None,
               log=None) -> Packed:
    """The four steps over `logs/<attempt>/points/<point>/`. `log`: a Stream (or anything with its `log`), for
    `pack.mismatch`."""
    level = catalogue.packaging(packaging, settings)
    folder = Path(attempt) / "points" / point
    sources = sorted(folder.rglob("*.avro")) if folder.is_dir() else []
    out = Packed(None, sources=len(sources))
    if sources:
        rows, counted = [], {}
        for path in sources:                                       # 1.
            got = read.read_avro(path)
            if got.unread:
                out.unread.append(got.said)
            shard, tool, fence = _columns(folder, path)
            source = path.relative_to(folder).as_posix()
            counted[source] = len(got.records)
            for record in got.records:
                rows.append({**record, "args": json.dumps(record["args"], sort_keys=True), "shard": shard,
                             "tool": tool, "source": source,
                             "fence": record["fence"] if record["fence"] is not None else fence})
        rows.sort(key=lambda r: (r["shard"], r["tool"], r["fence"] if r["fence"] is not None else -1, r["ts_us"]))
        target = Path(attempt) / "points" / f"{point}.parquet"
        _write(rows, target, int(level.get("pack_level", 19)))      # 2.
        back = count_back(target)                                  # 3.
        out.rows = sum(back.values())
        out.mismatched = {s: (n, back.get(s, 0)) for s, n in counted.items() if back.get(s, 0) != n}
        out.mismatched |= {s: (0, n) for s, n in back.items() if s not in counted}
        if out.mismatched:
            target.unlink()
            if log is not None:
                for source, (rows_in, packed) in sorted(out.mismatched.items()):
                    log.log(3, "pack.mismatch", point=point, file=source, rows=rows_in, packed=packed)
        else:
            for path in sources:
                path.unlink()
            out.parquet = target
    for path in sorted(folder.rglob("*.log.zst")) if folder.is_dir() else []:   # 4.
        recompress(path, int(level.get("repack_level", 19)))
        out.recompressed.append(path)
    return out


def _columns(folder: Path, path: Path) -> tuple[str, str, int | None]:
    """A file's own columns from its place: `points/<p>/[<shard>/]<tool>.<fence>.avro` (a shard below `shards/` too)."""
    parts = path.relative_to(folder).parts
    shard = parts[-2] if len(parts) > 1 else ""
    tool, _, rest = parts[-1].partition(".")
    fence = rest.split(".", 1)[0]
    return shard, tool, int(fence) if fence.isdigit() else None


def _write(rows: list[dict], target: Path, level: int) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq
    schema = pa.schema([("ts_us", pa.int64()), ("mono_us", pa.int64()), ("crit", pa.int32()), ("code", pa.string()),
                        ("staff", pa.string()), ("task", pa.string()), ("fence", pa.int64()), ("args", pa.string()),
                        ("exc", pa.string()), ("observed_by", pa.string()), ("shard", pa.string()),
                        ("tool", pa.string()), ("source", pa.string())])
    tmp = target.with_name(f"{target.name}.{os.getpid()}.tmp")
    shards = collections.defaultdict(list)
    for row in rows:
        shards[row["shard"]].append(row)
    with pq.ParquetWriter(tmp, schema, compression="zstd", compression_level=level,
                          use_dictionary=["code", "staff", "tool", "shard", "source"]) as writer:
        for shard in sorted(shards):                               # one row group a shard
            writer.write_table(pa.Table.from_pylist(shards[shard], schema=schema), row_group_size=len(shards[shard]))
    _fsync(tmp)
    os.replace(tmp, target)
    _fsync(target.parent)


def count_back(path: Path) -> collections.Counter:
    """The rows a written Parquet holds, by source file."""
    import pyarrow.parquet as pq
    return collections.Counter(pq.read_table(path, columns=["source"]).column("source").to_pylist())


def recompress(path: Path, level: int) -> None:
    """A whole stream's `.log.zst` again at `level`, as one frame: written, fsynced, renamed over it."""
    import zstandard
    text = read.plain_text(path).encode("utf-8")
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_bytes(zstandard.ZstdCompressor(level=level).compress(text))
    _fsync(tmp)
    os.replace(tmp, path)


def _fsync(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m core.logging.pack", description="pack a point's logs (ARCHIVE)")
    parser.add_argument("records", type=Path, help="the Run's records/<A>/<E>/<R>")
    parser.add_argument("--attempt", type=int, required=True)
    parser.add_argument("--point", required=True)
    given = parser.parse_args(argv)
    done = pack_point(given.records / "logs" / f"{given.attempt:03d}", given.point)
    print(f"{given.point}: {done.rows} rows from {done.sources} file(s)"
          + (f", {len(done.mismatched)} mismatched: the .avro kept" if done.mismatched else ""))
    return 1 if done.mismatched else 0


if __name__ == "__main__":
    raise SystemExit(main())
