"""Reading logstreams (design 31 03 § Readers): `records(path)` over one file, whatever its format, `merge(paths)` over
many in 03's order (by `ts_us`, ties by file then `mono_us`). An Avro file is read block by block up to its first
block that fails (a writer killed mid-block), and how many blocks were not read is said, as today's `read_lines`."""

from __future__ import annotations

import io
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

import fastavro

SYNC = 16                                              # an Avro sync marker's bytes


@dataclass
class Read:
    """One file's records and what of it could not be read."""
    path: Path
    records: list[dict] = field(default_factory=list)
    unread: int = 0                                    # blocks (frames) not read: a torn tail, or worse

    @property
    def said(self) -> str:
        return f"({self.unread} block{'s' * (self.unread != 1)} of {self.path} not read)" if self.unread else ""


def read_avro(path: Path, *, min_crit: int = 0, since: int | None = None) -> Read:
    """An Avro file's records, whole blocks only; a block that fails stops the read, and the blocks after it are
    counted by their sync markers (a block torn short has none: it counts one)."""
    data = Path(path).read_bytes()
    out = Read(Path(path))
    handle = io.BytesIO(data)
    try:
        reader = fastavro.block_reader(handle)
    except Exception:                                  # not even a whole header: nothing to read
        out.unread = 1 if data else 0
        return out
    marker = data[handle.tell() - SYNC:handle.tell()]
    good = handle.tell()
    try:
        for block in reader:
            for record in block:
                if record["crit"] >= min_crit and (since is None or record["ts_us"] >= since):
                    out.records.append(record)
            good = handle.tell()
    except Exception:
        pass
    rest = data[good:]
    if rest:
        out.unread = rest.count(marker) + (0 if rest.endswith(marker) else 1)
    return out


def read_parquet(path: Path, *, min_crit: int = 0, since: int | None = None) -> Read:
    """A pack's records (`core.logging.pack`): each a record as its `.avro` held it, `args` back from its JSON, and the
    file's own columns (`shard`, `tool`, `source`)."""
    import pyarrow.parquet as pq
    out = Read(Path(path))
    for row in pq.read_table(path).to_pylist():
        if row["crit"] >= min_crit and (since is None or row["ts_us"] >= since):
            row["args"] = json.loads(row["args"]) if row.get("args") else {}
            out.records.append(row)
    return out


def read_plain(path: Path, *, min_crit: int = 0, since: int | None = None) -> Read:
    """A plain log (`<tool>.<fence>.log[.zst]`) as records: one `tool.line` a line, at the file's time, in order."""
    out = Read(Path(path))
    if min_crit > 0:
        return out
    tool, _, rest = Path(path).name.partition(".")
    fence = rest.split(".", 1)[0]
    ts = Path(path).stat().st_mtime_ns // 1000
    if since is not None and ts < since:
        return out
    for n, line in enumerate(plain_text(path).splitlines()):
        out.records.append({"ts_us": ts, "mono_us": n, "crit": 0, "code": "tool.line", "staff": "", "task": None,
                            "fence": int(fence) if fence.isdigit() else None,
                            "args": {"tool": tool, "line": line}, "exc": None, "observed_by": None})
    return out


def read(path: Path, *, min_crit: int = 0, since: int | None = None) -> Read:
    """One file, whatever its format (03 § Readers)."""
    name = Path(path).name
    if name.endswith(".avro"):
        return read_avro(path, min_crit=min_crit, since=since)
    if name.endswith(".parquet"):
        return read_parquet(path, min_crit=min_crit, since=since)
    if name.endswith((".log", ".log.zst")):
        return read_plain(path, min_crit=min_crit, since=since)
    raise ValueError(f"{path}: not a logstream (.avro, .parquet, .log, .log.zst)")


def records(path: Path, *, min_crit: int = 0, since: int | None = None) -> Iterator[dict]:
    """One file's records, oldest first."""
    yield from read(path, min_crit=min_crit, since=since).records


def merge(paths, *, min_crit: int = 0, since: int | None = None) -> tuple[list[dict], list[str]]:
    """Many files' records in 03's order (by `ts_us`, ties by file, then `mono_us`), and what each could not read."""
    rows, said = [], []
    for index, path in enumerate(paths):
        got = read(path, min_crit=min_crit, since=since)
        rows += [(r["ts_us"], index, r["mono_us"], n, r) for n, r in enumerate(got.records)]
        if got.unread:
            said.append(got.said)
    rows.sort(key=lambda row: row[:4])
    return [row[4] for row in rows], said


def point_logs(attempt: Path, point: str) -> list[Path]:
    """A point's logs in an attempt (`logs/<attempt>/`): its pack, `points/<point>.parquet`, when there is one, else its
    `.avro` files (a pack that did not match leaves no Parquet); and its plain logs either way."""
    folder = Path(attempt) / "points" / point
    packed = Path(attempt) / "points" / f"{point}.parquet"
    found = sorted(folder.rglob("*")) if folder.is_dir() else []
    plain = [p for p in found if p.name.endswith((".log", ".log.zst"))]
    return [packed, *plain] if packed.is_file() else [*(p for p in found if p.suffix == ".avro"), *plain]


def plain_text(path: Path) -> str:
    """A plain log's text: `.log` as it is, `.log.zst` decompressed across its frames, up to its last whole one."""
    path = Path(path)
    data = path.read_bytes()
    if not path.name.endswith(".zst"):
        return data.decode("utf-8", "replace")
    import zstandard
    out = bytearray()
    reader = zstandard.ZstdDecompressor().stream_reader(io.BytesIO(data), read_across_frames=True)
    try:
        while chunk := reader.read(1 << 16):
            out += chunk
    except zstandard.ZstdError:                         # a frame torn by a kill: what came before it stands
        pass
    return out.decode("utf-8", "replace")
