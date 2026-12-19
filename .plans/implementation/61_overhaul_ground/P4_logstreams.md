# Round 61 · P4 · Logstreams

Design 03, without its staff: the record, the writer, the capture of a tool's streams, the readers, packaging and the costs.

### P4a · Streams, the catalogue, intensity (M)

- **Acceptance:**
  - `framework3/schemas/logs/record.avsc` is 03's schema, without the comments. `framework3/schemas/logs.toml` is the catalogue with every code design 01–03 names. `framework3/schemas/defaults/logs.toml` holds the three packaging levels' settings and `[logs]`'s defaults (design 04's key table).
  - `framework3/core/logging/stream.py`'s `Stream`:
    - drops a record below the intensity before encoding;
    - creates its file at the first kept record;
    - flushes a block every `flush_every`, at once at criticality ≥ 3, and at exit;
    - encodes and writes in a one-thread executor;
    - names per-try files `<tool>.<fence>.avro` and the overseer's `overseer.<seq>.avro` (Q2).
  - A test checks every code the new tree emits is in the catalogue with each arg its text names. A writer process killed by `SIGKILL` mid-stream leaves a file that reads to its last whole block and says how many blocks it could not read.
- **Check:** `$T3 tests3/core/logging/test_stream.py tests3/core/logging/test_catalogue.py`.
- **Files:** `framework3/core/logging/stream.py`, `catalogue.py`; `framework3/schemas/logs.toml`, `logs/record.avsc`, `defaults/logs.toml`; `tests3/core/logging/`.
- **Seam:** a real writer process.
- **Blocked by:** P0d.
- **Log:** done 2026-12-19, dd90456e: `workdb.corrupt` kept as an alias (Issues).

### P4b · Capture (M)

- **Acceptance:**
  - `framework3/core/logging/capture.py` turns bytes into lines, keeping a split line and a split escape sequence across reads, and reads a `\r` line as a frame. It strips CSI, OSC and C1, then classifies each line by the status protocol, by `filters.toml`'s patterns, or as plain. It emits 03's records, and keeps the tail ring (`tool_tail`).
  - Unit cases pass: an escape split across reads, `\r` frames, invalid UTF-8, a line longer than a read. `tests/fixtures/logs/`' three Sherpa logs are replayed in chunks of every size from 1 to 64 bytes, and give the same lines as whole.
  - The tail is written to `<tool>.<fence>.log` on failure. At VERBOSE and above, the whole stream is written, plain under THROUGHPUT and as `.log.zst` under NORMAL, one frame a flush. A writer killed mid-stream leaves a `.log.zst` that `zstdcat` reads to its last frame.
- **Check:** `$T3 tests3/core/logging/test_capture.py`.
- **Files:** `framework3/core/logging/capture.py`, `ring.py`, `tests3/core/logging/test_capture.py`.
- **Seam:** recorded tool output; `zstdcat` itself.
- **Blocked by:** P4a.
- **Log:** done 2026-12-19, 7aad5ec5: the three Sherpa logs equal at every chunk size 1–64.

### P4c · Readers, the pack, the costs (M)

- **Acceptance:**
  - `framework3/core/logging/read.py` reads one file of any of 03's formats (`.avro` with any codec, `.parquet`, `.log`, `.log.zst`) and merges many in 03's order. A point's logs are found whether packed or not.
  - `framework3/core/logging/pack.py` (run as `python -m core.logging.pack <records> --attempt N --point P`; the `heimdall stage pack` wrapper is round 62's) does 03 § Packaging's four steps on a point's files.
    - The row counts are equal, and the `.avro` files are deleted only after the Parquet is read back.
    - A test that forces a mismatch keeps them and logs `pack.mismatch`.
  - `framework3/core/logging/costs.py` holds what each packaging level costs, in bytes and in µs a record. They are measured on a synthetic TRACES stream (100,000 records drawn from the catalogue's codes) and on the Sherpa logs replayed as tool lines. A test holds them within a factor of two. The measured numbers go in Implementation_Notes, beside 03's starting values (zstd 6 and 19).
- **Check:** `$T3 tests3/core/logging/test_read.py tests3/core/logging/test_pack.py tests3/core/logging/test_costs.py`.
- **Files:** `framework3/core/logging/read.py`, `pack.py`, `costs.py`, `tests3/core/logging/`.
- **Seam:** real files in the test's scratch.
- **Blocked by:** P4b.
- **Log:** done 2026-12-19, eef7241c: the costs in Notes. Phase end: tests3 704 passed, lint-imports 3 contracts kept, old tree untouched.

**Phase end:** `$T3 tests3` whole; `lint-imports`; `git diff --stat <P0a> -- framework tests` empty.
