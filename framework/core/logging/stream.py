"""A logstream, one Avro file and its one writer (design 31 03 § Writers): records below the intensity dropped before
anything else; the file made at the first kept record; a block written every `flush_every`, at once after a record of
criticality >= 3, and at close; encoding and writing in a one-thread executor, so the caller never waits on a disk.

A block is written whole and pushed to the OS at once, so a process killed after a flush loses nothing before it; a
file's last block torn by a kill is read up to (`core.logging.read`)."""

from __future__ import annotations

import atexit
import json
import os
import threading
import time
import weakref
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fastavro
from fastavro.write import Writer

from core.logging import catalogue

FORMAT = "1"
URGENT = 3                                             # Error and above: flushed at once


def tool_file(folder: Path, tool: str, fence: int) -> Path:
    """A try's records of a tool: `points/<p>/[<shard>/]<tool>.<fence>.avro` (Q2: one file a try)."""
    return Path(folder) / f"{tool}.{fence}.avro"


def overseer_file(staff: Path, seq: int) -> Path:
    """The overseer's own: `staff/overseer.<seq>.avro`, a successor never writing its predecessor's file."""
    return Path(staff) / f"overseer.{seq}.avro"


def schema() -> dict:
    return fastavro.parse_schema(json.loads(catalogue.RECORD.read_text(encoding="utf-8")))


class Stream:
    """One file's records. `staff`: the writer's id; `level`: the intensity (0-5); `packaging`: the level's name;
    `metadata`: the file's header facts (`run`, `attempt`, `host`, `pid`, `job` …, each as `heimdall.<key>`)."""

    def __init__(self, path: Path, *, staff: str, level: int = 2, packaging: str = "normal",
                 metadata: dict | None = None, flush_every: float | None = None, sync_interval: int | None = None,
                 settings: dict | None = None):
        given = catalogue.defaults()
        self.path, self.staff, self.level = Path(path), staff, catalogue.intensity(level)
        self.pack = catalogue.packaging(packaging, settings)
        self.flush_every = float(flush_every if flush_every is not None else given["flush_every"])
        self.sync_interval = int(sync_interval if sync_interval is not None else given["sync_interval"])
        self.metadata = {"heimdall.format": FORMAT, "heimdall.staff": staff, "heimdall.intensity": str(self.level),
                         **{f"heimdall.{k}": str(v) for k, v in (metadata or {}).items()}}
        self._lock = threading.Lock()
        self._pending: list[dict] = []
        self._pending_bytes = 0
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix=f"log-{staff}")
        self._handle = None
        self._writer: Writer | None = None
        self._mono0 = time.monotonic_ns()
        self._last_flush = time.monotonic()
        self._closed = False
        self._wake = threading.Event()
        self._timer: threading.Thread | None = None
        self.written = 0                               # records written to the file
        _OPEN.add(self)

    # ── writing ──────────────────────────────────────────────────────────────────────────────────────────────

    def log(self, crit: int, code: str, *, task: str | None = None, fence: int | None = None, exc: str | None = None,
            observed_by: str | None = None, **args) -> bool:
        """A record, kept when the intensity keeps its criticality; whether it was."""
        if crit < 5 - self.level:                      # one compare: a dropped record costs nothing more
            return False
        record = {"ts_us": time.time_ns() // 1000, "mono_us": (time.monotonic_ns() - self._mono0) // 1000,
                  "crit": crit, "code": code, "staff": self.staff, "task": task, "fence": fence,
                  "args": {k: _value(v) for k, v in args.items()}, "exc": exc, "observed_by": observed_by}
        with self._lock:
            if self._closed:
                return False
            first = self._handle is None and not self._pending and self.written == 0
            self._pending.append(record)
            self._pending_bytes += 64 + sum(len(str(v)) for v in args.values())
            due = (crit >= URGENT or self._pending_bytes >= self.sync_interval
                   or time.monotonic() - self._last_flush >= self.flush_every)
        if first:                                      # the file made now, in the executor, before any block
            self._executor.submit(self._open)
            self._start_timer()
        if due:
            self.flush()
        return True

    def flush(self, wait: bool = False) -> None:
        """The records so far written as one block, in the executor; `wait`: until it is on the OS's side."""
        with self._lock:
            batch, self._pending, self._pending_bytes = self._pending, [], 0
            self._last_flush = time.monotonic()
        if batch or wait:
            done = self._executor.submit(self._write, batch)
            if wait:
                done.result()

    def close(self) -> None:
        """The last block written, the file fsynced and closed; the stream takes no record after."""
        if self._closed:
            return
        self.flush(wait=True)
        with self._lock:
            self._closed = True
        self._wake.set()
        self._executor.submit(self._close).result()
        self._executor.shutdown(wait=True)
        _OPEN.discard(self)

    def __enter__(self) -> Stream:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # ── in the executor ──────────────────────────────────────────────────────────────────────────────────────

    def _open(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = open(self.path, "xb")
        codec = self.pack["avro_codec"]
        level = int(self.pack.get("avro_level") or 0) or None
        self._writer = Writer(self._handle, schema(), codec=codec, sync_interval=1 << 30, metadata=self.metadata,
                              compression_level=level if codec != "null" else None)
        self._handle.flush()

    def _write(self, batch: list[dict]) -> None:
        if self._writer is None:
            return
        for record in batch:
            self._writer.write(record)
        self._writer.flush()
        self._handle.flush()
        self.written += len(batch)

    def _close(self) -> None:
        if self._handle is not None:
            self._writer.flush()
            self._handle.flush()
            os.fsync(self._handle.fileno())
            self._handle.close()
            self._handle = None

    def _start_timer(self) -> None:
        def tick(ref=weakref.ref(self)):
            while True:
                stream = ref()
                if stream is None or stream._closed:
                    return
                wake, every = stream._wake, stream.flush_every
                del stream
                if wake.wait(every):
                    return
                stream = ref()
                if stream is None or stream._closed:
                    return
                if time.monotonic() - stream._last_flush >= stream.flush_every:
                    stream.flush()
                del stream

        self._timer = threading.Thread(target=tick, name=f"log-{self.staff}-timer", daemon=True)
        self._timer.start()


def _value(value):
    """An arg as the record's map holds it: None, bool, int, float, text, or a list of texts."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple, set, frozenset)):
        return [str(v) for v in value]
    return str(value)


_OPEN: weakref.WeakSet = weakref.WeakSet()


@atexit.register
def _close_all() -> None:
    """At exit, every stream still open written and closed (03: "at exit")."""
    for stream in list(_OPEN):
        try:
            stream.close()
        except Exception:                              # an exit's best effort: one stream's failure stops no other
            pass
