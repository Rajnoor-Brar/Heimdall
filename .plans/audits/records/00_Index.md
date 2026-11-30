# Audit: records, logs and the channels between processes

Stage 1, 2026-11-30, at `5867e92`. Asked by the developer: the three things left for round 04's review, and "the current records keeping, logging, communication protocols and everything related: from long term records in work dirs, to state logs, live logs, in-memory data objects; encoding, parsing, and what information gets passed around, for what, and how, and better alternatives". Read from the code; the stable pages were read only as claims, and two of them are wrong (R4).

Its design plan: [15_records](../../design_plans/15_records/00_Plan.md).

## The three things left for review

| Item | State at `5867e92` | Where it goes |
|---|---|---|
| `heimdall status` names a Run `NN_<key>` | Open, I-203. Wider than filed: **no record names a Run's folder** (R2). | R2, design plan P1 |
| P2.5 named a `cards.md` page that does not exist | Settled at the close. `docs/live/inert-keys.md` affects `tool-contract`, the page that documents the card sidecar (`cards/<tag>.json`), and `Notes.md` records the call. Nothing left to do. | closed |
| I-135 recorded as done | Settled at the close. It was deleted from `Issues.md` in `5867e92`; `Notes.md` and `inert-keys.md` cite it as history. Nothing left to do. | closed |

## Files

- [01_map.md](01_map.md): every record, log and channel: what it holds, who writes and reads it, its encoding and version. This is the review the developer asked for. It holds no findings.
- [02_work_dir_records.md](02_work_dir_records.md): R1–R4
- [03_machine_state.md](03_machine_state.md): R5–R7
- [04_streams.md](04_streams.md): R8–R10
- [05_encoding.md](05_encoding.md): R11–R15
- [06_alternatives.md](06_alternatives.md): better ways to do each of these, weighed against what Heimdall needs
- [07_volume.md](07_volume.md): R17–R21: every logging setting and default, what each writes and where, measured costs, and the 10,000 points × 50M events case (added at the developer's ask, the same day)

## Findings

| Id | Severity | Verdict | Overlaps | One line |
|---|---|---|---|---|
| R1 | high | confirmed by reading | none | `points.json` stores absolute paths, and the plot stage takes each point's YODA from them. A copied work dir draws the original's YODAs. |
| R2 | medium | confirmed by reading | I-203 | No record names a Run's folder. Since V457 it is derived from the appendixes as they are now. |
| R3 | low | confirmed by reading | none | An attempt's number counts the lines that parse, so an unparseable line makes the next attempt reuse a number. |
| R4 | low (doc) | confirmed by reading | none | `outputs.md` names a `tag` file; the code writes `mark`. |
| R5 | low | confirmed by reading | none | The Recorder writes back an entry it read once, so "one writer an entry" holds only by convention. |
| R6 | low | confirmed by reading | I-197 | `workdirs.save` writes a fixed `.tmp` name, so two processes rename each other's half-written file. |
| R7 | low | confirmed by reading | I-197 | The registry's open items: a lock shared by all users, leftover `.tmp` files, the greeting's relative path. |
| R8 | low | plausible | none | A status line longer than PIPE_BUF, cut under back-pressure, takes the next line with it, and nothing reports it. |
| R9 | low | plausible | none | One event is encoded three ways; two of them fail on a value JSON cannot hold. |
| R10 | low | confirmed by reading | I-184 | `status.jsonl` is still appended run after run. |
| R11 | medium | confirmed by reading | none | Six version counters follow four policies, and three are written but never read. |
| R12 | medium | confirmed by reading | R1 | Paths are written in four forms. |
| R13 | low | confirmed by reading | I-197 | Eight hand-written atomic writes. |
| R14 | low | confirmed by reading | none | JSONL readers skip a bad line without saying so. |
| R15 | low | confirmed by reading | none | Times are kept in three forms. |
| R17 | high | measured | none | The run log writes every cross-section update: 2.04 MB a point per million events at 1 thread; 1 TB for 10,000 × 50M |
| R18 | high | read, measured per event | none | The watch hub keeps every event of a running point: about 10.5 GB on 64 cores at 10,000 × 50M |
| R19 | medium | plausible | none | A tool printing a warning per event floods the bus, the run log and the hub |
| R20 | low | measured | none | Heartbeats reach every listener and the run log |
| R21 | medium | confirmed by reading | none | Nothing says what a run will write; the free-space floor is checked once |

Closed by this audit's own reading: a point's outcome is told in five places (R16 in [01_map.md](01_map.md#one-point-five-accounts)). Each place has one owner and a reason, so it is by design. No fsync anywhere is noted in R13 and is not a defect on the lab PC's filesystem.
