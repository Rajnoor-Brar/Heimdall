# 31 · 03 · Logstreams

Heimdall's own logs are records, not text: a code and typed fields. The watcher (and `heimdall log`) turns them into sentences from a catalogue, so wording, grammar and colour live in one place and change without touching a writer. Written for G10 a, G11 a, G12 a, G13 a, and D3 (§ Packaging).

## Criticality

| n | Name | Means (G12 a) | Written by | Example codes |
|---|---|---|---|---|
| 0 | Info | business as usual | anyone | `task.started`, `task.done`, `staff.joined`, `stage.done`, `beat` (TRACES only) |
| 1 | Notice | Heimdall chose differently from the literal input, by design; the result is what was meant | anyone | `shard.spared`, `tool.no_count`, `beat.throttled`, `key.newer_passed`, `task.found_done`, `task.commit_denied`, `task.busy`, `ask.capped`, `launch.shares_cores` (R13) |
| 2 | Warning | unexpected; may cost time or quality; results stay valid | anyone | `task.retry`, `foreman.unheard`, `foreman.requeued_tasks`, `tool.warning`, `disk.near_floor`, `wire.refused`, `task.unmarked` |
| 3 | Error | a result is missing or wrong | anyone | `task.failed` (cause `oom`, `requeues` among the rest), `point.failed`, `merge.count_mismatch`, `foreman.lost`, `disk.low`, `pack.mismatch` |
| 4 | Failure | a staff process stops itself, cleanly | the process itself, before it exits | `foreman.orphaned`, `overseer.workdb_corrupt`, `slurm.submit`, `worker.slot_closed` |
| 5 | Crash | a staff process died uncleanly | whoever saw it die: the foreman for a worker, the overseer for a foreman, the successor for an overseer; and `sys.excepthook` / `asyncio` exception handler in the dying process, when it gets the chance | `worker.died`, `foreman.died`, `overseer.died`, `staff.unhandled` (with the traceback) |

A process cannot log its own `SIGKILL`; Crash is therefore defined by the observer, and a Crash record names `observed_by`.

Configuration problems are not logs: the initiator refuses them before anything is written, as today (`HeimdallError`, exit 1).

## Intensity (G11 a)

| n | Name | Keeps criticality |
|---|---|---|
| 0 | SILENCE | 5 |
| 1 | EMERGENCIES | 4–5 |
| 2 | STANDARD (default) | 3–5 |
| 3 | DEBUG | 2–5 |
| 4 | VERBOSE | 1–5 |
| 5 | TRACES | 0–5 |

Kept when `criticality ≥ 5 − intensity`. Set by `[logs] intensity` (machine.toml, then heimdall.toml, then the errand file's `[errand.logs]`), `-D logs.intensity=…`, or `--intensity NAME|n` on `heimdall run`; recorded in `launches.intensity` and the `begin` line. The filter runs in the writer, before encoding: a dropped record costs one integer compare.

The `.state` snapshots are not logs and ignore intensity: the watcher always has its numbers.

## The record (Avro schema, `schemas/logs/record.avsc`; annotated here, the file has no comments)

```json
{"type":"record","name":"Log","namespace":"heimdall.v1","fields":[
  {"name":"ts_us","type":"long"},                                   // epoch µs, the writer's clock
  {"name":"mono_us","type":"long"},                                 // monotonic µs since the writer began: orders records of one file
  {"name":"crit","type":"int"},
  {"name":"code","type":"string"},                                  // stable: 'task.failed'
  {"name":"staff","type":"string"},                                 // 'overseer', 'f03', 'w_03_017' (01 § Names)
  {"name":"task","type":["null","string"],"default":null},
  {"name":"fence","type":["null","long"],"default":null},
  {"name":"args","type":{"type":"map","values":["null","boolean","long","double","string",
                                               {"type":"array","items":"string"}]},"default":{}},
  {"name":"exc","type":["null","string"],"default":null},          // a traceback, Crash and Failure only
  {"name":"observed_by","type":["null","string"],"default":null}
]}
```

File header metadata (Avro's own): `heimdall.run`, `heimdall.attempt`, `heimdall.staff`, `heimdall.host`, `heimdall.pid`, `heimdall.job`, `heimdall.intensity`, `heimdall.format` = 1. Static facts go here once, not on every record.

**Codes are stable.** A code is never renamed without its old name kept in the catalogue as an alias. Variable text never goes into `code`.

## The catalogue (`schemas/logs.toml`)

One table a code: its criticality, its sentence and the args it needs. The watcher, `heimdall log` and the app's log panel render from it; a test checks every code a writer emits is in the catalogue with every arg its template names.

```toml
[codes."task.failed"]
crit = 3
text = "{task} failed: {tool} {cause}{exit_part}"   # {exit_part} is a renderer's helper: " (exit 2)"
args = ["tool", "cause", "exit"]

[codes."foreman.lost"]
crit = 3
text = "{staff} lost on {host}: {slurm}; {tasks} task(s) requeued"
args = ["host", "slurm", "tasks", "last_line"]
```

An unknown code (a newer Heimdall's) renders as `<code> {args}` and is said once, as today's `record.newer_lines`.

## Writers

`core/logging/stream.py`, one `Stream` an output file:

- **Where**: a staff process's own file (`staff/overseer.<seq>.avro`, `staff/f<NN>/foreman.avro`, `staff/f<NN>/w_<NN>_<MMM>.avro`, a respawned worker's `w_<NN>_<MMM>.<k>.avro`); a tool's records into `points/<p>/[<shard>/]<tool>.<fence>.avro` of the attempt (Q2: one file a try, so a later try never appends after a block a `SIGKILL` tore).
- **One writer a file**, the process that owns it; never `O_APPEND` from two.
- **Created lazily**: no file until the first kept record (at STANDARD, most tool `.avro` files never exist).
- **Blocks**: a block is flushed every `[logs] flush_every` (1 s), at once after a record of criticality ≥ 3, and at exit (`atexit` and the signal handlers); `sync_interval` 64 KiB caps a block's size. The codec and its level come from `[logs] packaging` (§ Packaging). No `fsync` per block (page cache survives a process crash); `fsync` at close.
- **Blocking I/O off the loop**: encoding and the flush run in a one-thread executor a process, so a slow filesystem never stalls a beat.
- **Torn tail**: a reader reads whole blocks and stops at the first that fails its sync marker or decompression, saying `(1 block of <file> not read)` as today's `read_lines` does.

## Capture: a tool's streams

In the worker, each tool's stdout and stderr (and its status pipe) feed one parser a stream, `core/logging/capture.py`:

1. **Bytes to lines, statefully**: keeps an incomplete line and an incomplete escape sequence across reads; splits on `\n` and on `\r` (a `\r`-line is a *frame*: it replaces the frame before it, never appended).
2. **Strips** ECMA-48 CSI and OSC sequences and C1 bytes.
3. **Classifies** each line by the tool's rules: the status protocol's messages (count, total, phase, σ; unchanged from today's `Status.hh`), else `filters.toml`'s patterns (progress, warning, error, summary), else plain.
4. **Emits**:
   - progress → the worker's state only (a `ToolRow`), never a log record;
   - a warning line → `tool.warning` (2), its first occurrence with the line, then a count (as today's provenance: "each once with count and first line");
   - an error line → `tool.error` (3), the same way;
   - a plain line → `tool.line` (0, TRACES only);
   - every line, frames folded, → the tail ring (`[logs] tool_tail`, 100 lines).
5. **The plain log** (G13 a): on the task's failure, the ring is written to `<tool>.<fence>.log` (absent otherwise); at intensity ≥ VERBOSE every line goes to it as it comes, frames folded, so it reads like the terminal would have. Under NORMAL and ARCHIVE that whole-stream file is `<tool>.<fence>.log.zst` (§ Packaging).

Buffering: a tool's stdout on a pipe is block-buffered by glibc; standard-status tools are unaffected (the status pipe is out of band). A tool folder may set `[command] pty = true` to give stdout a PTY (the research's tier 3: stdout only, `ECHO` and `ONLCR` off, 512 columns, `EIO` read as end); default off, as PTYs are a node's finite resource.

## Packaging (D3)

`[logs] packaging` = `"throughput"`, `"normal"` (default) or `"archive"`, set like intensity (machine.toml, heimdall.toml, `[errand.logs]`, `-D`, `--packaging`) and recorded in `launches.packaging` and the `begin` line. It decides how files are written and kept, never what is kept: that is intensity's. The levels' numbers live in `schemas/defaults/logs.toml`, one table a level, so each is a key with a default (no constant in code):

| | THROUGHPUT | NORMAL (default) | ARCHIVE |
|---|---|---|---|
| Means | raw speed; disk is cheap | compressed only as far as reading and writing stay as fast; every file opens in its usual tools without unpacking | least disk; each file is packed once its writer is done |
| `.avro` while written | codec `null` | codec `zstandard`, level 6 | as NORMAL |
| A failure's tail `<tool>.<fence>.log` (≤ 100 lines) | plain | plain (a few KB; compressing it gains nothing) | plain, then into the point's pack |
| A whole stream `<tool>.<fence>.log` (VERBOSE, TRACES) | plain | `.log.zst`, level 3, one frame a flush | as NORMAL, then recompressed at level 19 by the pack |
| After a point's last task | nothing | nothing | a `pack` task: the point's `.avro` files into `logs/<attempt>/points/<point>.parquet` |
| At the launch's end | nothing | nothing | the staff's `.avro` files into `logs/<attempt>/staff.parquet` |

Why these are the "open without unzipping" formats: Avro's zstandard codec is inside the format, so fastavro, `avro-tools`, DuckDB and Spark read the file as it is. A `.zst` of independent frames reads with `zstdcat`, `zstdless` and `zstdgrep`, and the stream is valid up to its last whole frame. Parquet's own zstd is read by pyarrow, polars and DuckDB, and by `heimdall log`.

**The pack** (ARCHIVE): an `internal` task (R6) of stage `pack`, progress weight 0, made ready when its point's last task ends (done, failed or spared). It runs `heimdall stage pack <AER> --attempt N --point P`:

1. read every `.avro` of the point (shards, tools, tries), each record gaining the file's own columns (`shard`, `tool`, `fence`);
2. write `<point>.parquet.<pid>.tmp` with pyarrow: zstd level 19, rows sorted by (shard, tool, fence, `ts_us`), dictionary encoding on `code`, `staff`, `tool`, one row group a shard; `fsync`, rename;
3. read it back, and compare the row count of each source file with its rows in the Parquet. Equal: delete the `.avro` files. Unequal: keep them and log Error `pack.mismatch` (the point's logs stay readable either way);
4. recompress each whole-stream `.log.zst` at level 19, the same way (write, `fsync`, rename).

The staff's pack is the overseer's last act before `end`, the same four steps over `staff/`. A launch that ends without it (a crash) leaves the `.avro` files, which the next launch's pack or `heimdall log` reads as they are.

**Measured, not guessed**: P4 measures, on a recorded TRACES run, each level's bytes and its write cost a record, and `--plan` states them (§ Cost). The level-6 and level-19 figures above are the research's starting values, kept only if P4's numbers bear them out.

**If fastavro has no level setting** for `zstandard` (to be checked at P0; 00 § Not yet specified), NORMAL's Avro uses the codec's default level (3), and ARCHIVE's ratio comes from its Parquet pass. No other change.

## Readers

`core/logging/read.py`: `records(path, since=None, min_crit=0)` over one file, whatever its format (`.avro` with any codec, `.parquet`, `.log`, `.log.zst`), `merge(paths)` over many (ordered by `ts_us`, ties by file then `mono_us`), both yielding dicts; a point's logs are found as `.avro` files or its `.parquet`, whichever is there; `heimdall log <AER> [--attempt N] [--staff F] [--task T] [--crit NAME]` prints them rendered by the catalogue with Rich; the app's log panel tails the same files by re-reading from the last whole block's offset (no inotify: it fails on NFS; a 1 s poll of the files the panel shows).

## Cost, said at `--plan`

As today (`session_plan.writes_line`), from measured constants in `core/logging/costs.py`: a staff stream's bytes a task at STANDARD (a few records) and at TRACES; a tool's `.avro` and `.log` at each intensity and each packaging level. Measured at P4 and held within a factor of two by a test, as `test_record_volume.py` holds today's.
