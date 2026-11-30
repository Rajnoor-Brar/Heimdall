# What gets logged, where, at what cost; and the 10,000-point edge

Added 2026-11-30 at the developer's ask: "behavioural configurations, and defaults: what gets logged, and where it's kept. Edge cases like 10000 points at 50M events each: how much the log stream occupies by default, and with various options and flags."

**Measured** on a fixture run the stats profile left at `~/Himinbjorg/forge/scratch/stats-profile/work/records/eic/zeus_pythia/01_pdf_ptref_qed_lepton/`: 96 points, 1M events each, 1 thread, parallelism 4, Pythia → Rivet → yd2rt. **Read** from the code at `5867e92`. **Scaled** by the code's own rates, each rate cited.

## 1. The knobs, their defaults, and where each is set

| Knob | Default | Set in | What it governs |
|---|---|---|---|
| `[run] keep` · `--keep W`, `--logs`, `--journal` | nothing | `heimdall.toml`, `machine.toml`, the command line (`paths.KEEP_WORDS`) | `logs`: each tool's whole output, `<tag>.full.log`. `journal`: every event, `status.jsonl`. `work`: a finished point's whole working folder. `cache`: card checks, converted data, the plot stage's working files. |
| `[run] log.head`, `log.tail` | 100, 200 | `heimdall.toml`, `machine.toml` (`paths.LOG_DEFAULTS`) | A tool's digest: its first and last lines |
| `log.digests` | 9 | the same | earlier attempts kept in `history/<n>/`, with their digests and cards |
| `log.full` | 3 | the same | earlier attempts whose whole logs are kept (with `logs`) |
| `log.runs` | 5 | the same | `run.jsonl` and 4 earlier runs in `log/` |
| `log.compact` | true | the same | a clean run's `run.jsonl` rewritten to a line a point, at its end |
| `log.worker_every` | 60 s | the same | a detached worker's progress line in `runs/<id>.log` |
| `[disk] free_gb` | 1 | `machine.toml` (`paths.DISK_DEFAULTS`) | the free space a run needs, **checked once, at acceptance** (V443) |
| `[watch] columns` | 5 | `machine.toml` | the grid view |
| *not configurable* | | code constants | `status.MATCHED` 500 matched lines in a digest; `SIGNALS` 50 distinct warnings kept for an attempt; `FACTS` 20; `REASONS` 5; `LINE_EVERY` 0.5 s between a tool's `line` events; `RunLog.PROGRESS` 60 s; `Recorder.EVERY` 2 s; `Hub` depth 10,000 events a watcher, `SAYS` 50; `runs.KEEP_DAYS` 30; `QUEUE_POLL` 5 s |
| *in the tools* | | `src/Status.hh`, `src/PythiaRun.hh` | `progress` at most 4/s (`Status.hh` 0.25 s); a `heartbeat` after 0.5 s of silence; App_Pythia sends one `xsec` **every chunk, unthrottled** (`App_Pythia.cc:306-309`), and a chunk is `100 × threads` events (`PythiaRun.hh:133`) |

## 2. What one point costs on disk by default (measured)

| Place | Files | Bytes |
|---|---|---|
| `records/…/points/<p>/` (`.complete`, `identity.json`, `provenance.json`, `attempts.jsonl`) | 4 | 11 KB (the measured folder also holds 9 KB of round-06 migration copies, `.bak` and `.format1`) |
| `records/…/logs/<p>/` (cards, `context.toml`, `commands.sh`, three digests) | 9 | 24 KB; the digests run 75, 306 and 1 lines, and none can pass ~800 lines a tool |
| `points.json`, a point's share | | 1.85 KB (177 KB for 96) |
| `run.jsonl`, a point's share | | **2.04 MB per million events at 1 thread** |

The `run.jsonl` measured is 591 MB, holding 2,880,288 `xsec` lines of 204 B mean. That is three runs' worth, appended before one-file-a-run; one run is 960,000 lines, which is 96 points × 1M events ÷ 100. The next most common kind is `progress`, at 11,968 lines. **Of the run log, 99.5 % is `xsec`.** That is roughly 100 times the rest of a point's records.

## 3. The edge: 10,000 points × 50M events

Rates from §1: App_Pythia sends `50M ÷ (100 × threads)` `xsec` events a point, and `RunLog` writes every one; only `progress` and a step's count are throttled (`events.py:187-191`). The Hub keeps every one of a running point's events but `progress` and `line` (`events.py:346-366`), at 328 B each (measured with `tracemalloc`, strings shared as the bus passes them).

| | 1 thread | 4 threads | 8 threads |
|---|---|---|---|
| `xsec` events a point | 500,000 | 125,000 | 62,500 |
| `run.jsonl` a point | 102 MB | 25.5 MB | 12.8 MB |
| **`run.jsonl` for the run, while it runs** | **1.0 TB** | **255 GB** | **128 GB** |
| … after a clean run's compaction | ~6 MB | ~6 MB | ~6 MB |
| … with one failed or stopped point (no compaction) | 1.0 TB stays | 255 GB | 128 GB |
| … with `log.runs = 5`, a run repeated (`log/` keeps 4) | up to 5 TB | 1.3 TB | 640 GB |
| Hub memory a running point, at its end | 164 MB | 41 MB | 20 MB |
| … × parallelism (64 cores) | × 64 = **10.5 GB** | × 16 = 656 MB | × 8 = 164 MB |
| A late `heimdall watch`, replayed a running point | 102 MB of lines | 25.5 MB | 12.8 MB |
| `--journal`'s `status.jsonl` | ≥ 2 TB: every `xsec`, every `progress` (≤ 4/s), every `line` (≤ 2/s a tool), every `heartbeat` | ≥ 0.5 TB | ≥ 260 GB |
| Records and digests, every point | 0.35 GB, ~130,000 files | same | same |
| `--logs` | Pythia's own output is 75 lines at 1M events (PythiaParallel keeps it quiet); Rivet's grows with its `Event N` lines; plausibly 1–5 GB in all | | |
| `keep = ["work"]` | a point's whole working folder: FIFOs by default, so little; a chain that writes HepMC files keeps them, tens of GB a point | | |

The registry stays small: the entry is a few KB, written at most every 2 s. The exception is a `fill_only` run, whose entry lists every library entry it filled (`stages.py:251`): 10,000 paths, about 1 MB, rewritten at each point's end. `points.json` comes to 18.5 MB, written twice a run.

## 4. Findings

### R17 The run log writes every cross-section update · high · measured

`RunLog` throttles `progress` and a step's count to once a minute, and writes every other kind (`events.py:187-191`). App_Pythia sends an `xsec` every 100 events a thread. Measured, 2.04 MB a point per million events at 1 thread. At 10,000 × 50M, that is 1.0 TB on disk while the run lives (§3), against a free-space floor of 1 GB checked once at acceptance.
- Compaction shrinks it only at a clean end.
- A run with one failed point keeps it all, and `log/` keeps four more.
- `heimdall log`, `watch --file` and `events.last_run` scan the whole file.

**Check that closes it:**
- `RunLog` keeps a running `xsec` as it keeps `progress`: the latest once a minute, and every `final: true`.
- A test runs a point of 1M events at 1 thread and finds fewer than 100 `xsec` lines.

### R18 The watch hub keeps every event of a running point · high · confirmed by reading, measured per event

`Hub._keep` appends a running point's events to `_running[(run, point)]`, all but `progress` and `line`. `xsec`, `heartbeat`, `phase`, `log` and `summary` all grow the list (`events.py:364`), and the docstring says "what the hub keeps grows with points, not events" (`events.py:28`). At 10,000 × 50M on 64 cores at 1 thread, the worker holds about 10.5 GB by the points' ends, and a late watcher is sent it all.

**Check that closes it:**
- `xsec` and `heartbeat` are kept as the latest (`_latest`).
- A point's `log` events are kept as distinct messages with a count, at most `SIGNALS`.
- A test emits 100,000 `xsec` for one running point and finds the hub's backlog under 100 events.

### R19 A tool that prints a warning per event floods every listener · medium · plausible

A filter rule's match becomes an event each time it matches (`status.py:308-309`); only the attempt's record caps distinct messages (`SIGNALS`).
- **The tools:** Rivet's `\bWARN\b` rule, and Sherpa's `Warning` and `Error` rules (`framework/tools/*/filters.toml`).
- **Their cost:** an analysis that warns once an event puts 50M `log` events through the bus, `run.jsonl` and the hub.
- **Sherpa's progress rule** carries `XS`, so each of its progress lines is an `xsec` too (`status.py:302`).

**Check that closes it:** a point's repeats of one message are said once, then counted, with the count in the point's ending event; a test feeds the reader 10,000 identical warnings and finds one `log` event and a count of 10,000.

### R20 Heartbeats reach every listener · low · measured

A `heartbeat` tells the stall detector the tool is alive. The detector reads `last_activity`, which every read already sets (`status.py:159`). Yet the event goes onto the bus, into `run.jsonl` (2,052 lines measured) and into the hub's per-point list.

**Check that closes it:** the reader passes no `heartbeat` to the bus, and the stall tests still pass.

### R21 No one is told what a run will write · medium · confirmed by reading

`[disk] free_gb` is checked once, at acceptance (`paths.py:194-195`, called from `configure.commit`). Neither `--plan` nor the docs state the run log's rate, or `--journal`'s, so the TB of §3 is found when the disk fills. A full disk then fails points mid-write. `RunLog` passes over its own failed writes; the products do not.

**Check that closes it:** once R17–R20 are fixed, a run log's size no longer scales with events, and `--plan` states the records' and logs' expected size from the per-point costs of §2. The journal's rate is stated in its help.

### Not findings

- **The digests are bounded:** at most ~800 lines a tool, and earlier attempts at most `log.digests`.
- **The registry, `points.json`, the attempts and the worker log** grow with points, not events, and stay in MB at 10,000 points.
- **130,000 files for 10,000 points** is within a cluster's usual file quota, but worth stating in the docs on scale.
- **The source:** App_Pythia's unthrottled `xsec` (`App_Pythia.cc:308-309`) is the cause at the source. Changing it rebuilds App_Pythia (ask-first), so it joins R8's `Status.hh` issue for the next rebuild made for another reason. The runner's throttle (R17, R18) makes it harmless meanwhile.
