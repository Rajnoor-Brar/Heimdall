# 15 Records, logs and channels

Stage 2, for the developer. Source: the audit [records](../../audits/records/00_Index.md), at `5867e92`. Issues: I-203, I-197 and I-184 (the last two are in round 15 until the gate says otherwise).
**Status:** approved 2026-11-30, by the developer's order to write its round (A–C and E–I took the recommendation; D stands as assumed; J asked while writing the round). Its round: [21_records](../../implementation/21_records/00_Plan.md).

## What it does

The audit found Heimdall's choices sound. Records are files, the registry is a file per run, asks go through an inbox, locks are flocks, the status protocol is JSON lines on a non-blocking fd, and the logs keep digests. This plan therefore changes conventions, not architecture:
- a work dir's records stop depending on where the work dir sits (R1, R12);
- every record names its Run's folder (R2, I-203);
- one writer and one reader for every file (R13, R14, R6, R3, I-197);
- one contract and one encoder for events (R9, R11, I-184);
- the registry's one-writer rule, enforced rather than kept by convention (R5);
- the status reader recovers a cut line (R8);
- the rules written down once, in a live doc (R11, R15, R4).

Rejected, with the reasons in [06_alternatives](../../audits/records/06_alternatives.md): SQLite for records or for the registry, a daemon, a binary wire format, Python's `logging`, a dataclass for each event kind.

## Context, read from the code

- **R17, R18 (measured, [07_volume](../../audits/records/07_volume.md)):** 99.5 % of a run log is App_Pythia's unthrottled `xsec` (one every 100 events a thread). At 10,000 points × 50M events and 1 thread, the run log reaches 1 TB while the run lives, and the hub holds about 10.5 GB on 64 cores.
- **R1:** `record.points_manifest` writes `products`, `results`, `output` and `config_file` absolute (`record.py:542-543`, `:551`), and `plot_data.py:198` draws from them. `provenance.json` is already portable (`:480`, `:496`).
- **R2:** the folder is `config_model.name_of(configuration, serial)`. The `run started` event carries `record`, the whole path (`stages.py:250`). `house_status.py:317-318` builds `NN_<key>`.
- **Writers:** `record.write_atomic` (`record.py:519`, 29 call sites) is the writer. `runs._write`, `workdirs.save`, `plotdoc`'s five `.partial` sites, `report_sources:441`, `events.RunLog._compacted` and `tools_check:142` write by hand.
- **Ranks:** `runs`, `events`, `workdirs` and `runs_recorder` are rank 1, and `record` is rank 3. So one writer that all of them call lives at rank 0 (`framework/runner/__init__.py` RANKS).
- **Versions:** `record.FORMAT` = 2 is one number for `points.json`, `provenance.json`, `identity.json`, `plot.toml [source]` and `mark`, and `check_format` refuses a newer one. Bumping it makes an older checkout refuse every record a newer one writes. That is the policy round 06 chose for format 2.
- **Inherited claims re-verified:**
  - I-203 is wider than filed (R2).
  - I-197 holds as written (R7).
  - I-184 holds.
  - `provenance.md` and `record_snapshot.py:222` say `mark` is `format = 1`; it is 2.
  - `outputs.md` names a `tag` file; it is `mark` (R4).

## Options and recommendations

| Question | Options | Recommended |
|---|---|---|
| **A. Paths in `points.json`** | (a) relative to the Run's own folder in its tree: `points/<p>/x.yoda` under `results/<A>/<E>/<R>`; (b) portable tokens (`{work}/…`); (c) new relative keys beside the absolute ones | **(a).** It survives a copy, a move and a root set elsewhere (I-75's roots), where (b) breaks when a root is not under a known token. A library point's path goes through its `points/<p>` link, so (a) holds for it too. (c) keeps R1's trap open for every old reader. |
| **B. The format** | (a) `record.FORMAT` 3 for every record file; (b) a format of `points.json`'s own | **(a).** An old checkout reading a relative path would resolve it against its working directory and draw nothing without a word, and refusing is the policy. One number stays one number. |
| **C. Where it goes in the order** | (a) round 21, built next, before round 14; (b) after round 20 | **(a).** R1 is the one high finding, and you asked for this now. Rounds 14–20 touch none of the same lines but I-197's and I-184's, which move here. |
| **D. I-197 and I-184** | (a) into this round, out of round 15; (b) left in round 15 | **(a).** Both are this plan's subject, and I-197's writer is R13's. |
| **E. The status protocol** | (a) a reader-only fix now, and `Status.hh` cut to fit PIPE_BUF with `dropped` reported, filed for the next rebuild made for another reason; (b) `Status.hh` fixed now; (c) neither | **(a).** (b) rebuilds App_Pythia and App_yd2rt, so every point that ran them reruns. |

## Phases

Each phase is one vertical slice with its own test, built test-first, and states its live doc in `docs/live/records.md` (new, written by P1) or the live doc it changes. Sizes are by files touched.

| Phase | File | Closes | Size | Blocked by | Verified when |
|---|---|---|---|---|---|
| P1 | [P1_folder_names.md](P1_folder_names.md) | R2, I-203 | S | none | `heimdall status` names a suffix-serial Run's folder; an old entry reads as `NN_<key>` |
| P2 | [P2_portable_manifest.md](P2_portable_manifest.md) | R1, R12 | M | none | a copied Run draws its own YODAs; an old manifest draws in place; an old checkout's `check_format` refuses format 3 |
| P3 | [P3_one_writer.md](P3_one_writer.md) | R13, R6, R14, R3, I-197 | M | none | every hand writer goes through `fileio`; a write failed half-way leaves no temporary file; two saves of `workdirs.toml` keep both |
| P4 | [P4_registry_writer.md](P4_registry_writer.md) | R5 | S | P3 | a field written from outside while a Recorder runs survives its next tick |
| P5 | [P5_event_contract.md](P5_event_contract.md) | R9, R11 (events), R10, I-184 | M | P3 | each emit site's event meets the kinds table; one encoder; `watch` says when a stream is newer; `status.jsonl` is one file a run |
| P6 | [P6_status_resync.md](P6_status_resync.md) | R8 | S | none | a cut line followed by a whole one: the whole one is read, the loss counted in the tool's result |
| P8 | [P8_bounded_streams.md](P8_bounded_streams.md) | R17–R21 | M | none | a 1M-event point at 1 thread leaves a few dozen `xsec` lines; the hub's backlog stays under 100 events for a point that sent 100,000; one warning repeated 10,000 times is one event and a count |
| P7 | [P7_rules_written.md](P7_rules_written.md) | R11 (rest), R15, R4 | S | P2–P6, P8 | `docs/live/records.md` states each rule; the attempts' and the library index's `v` are read by the rule; `mark`'s docstring is corrected |

Order: P1 first (your item), then P8 and P2 (the three high findings), then P3. P4 to P6 follow, with P6 able to run at any point, and P7 last. The tree is green between phases; the fast suite runs at P3's and P5's ends, and both suites run at the round's end.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| Records stay files | JSON, JSONL and TOML | They move with a work dir and are read by hand; the defects are in conventions (06). |
| The registry stays a file a run | as V182 | An older checkout reads it; the asks are already an inbox; SQLite is unsafe on a network home directory. |
| Events stay dicts | a kinds table, checked by a test | The contract lives in code at low cost; dataclasses would be a large change to a stream that works. |
| Times keep their three forms | the rule written, one helper for each direction | Each form fits its use (R15); changing a stored form would cost a format bump for nothing. |
| One writer at rank 0 | `framework/runner/fileio.py`: `write_atomic`, `append_line`, `read_lines` | `runs`, `events` and `workdirs` are rank 1, so the writer must sit below them. |

| A. Paths in `points.json` | relative to the Run's folder in its tree | the developer, 2026-11-30 |
| B. The format | `record.FORMAT` 3 for every record file | the developer, 2026-11-30 |
| C. The order | round 21, built next, before round 14 | the developer, 2026-11-30 |
| D. I-197 and I-184 | into round 21, out of round 15 | not asked separately; assumed with C, stands unless corrected |
| E. The status protocol | the reader's fix now; `Status.hh` filed for the next rebuild made for another reason | the developer, 2026-11-30 |
| F. σ in the run log | the latest each minute for each point and tool, and every final value | the developer, 2026-11-30 (gate 2) |
| G. Repeated messages | said once, then counted; the count in the point's ending event and its attempt | the developer, 2026-11-30 (gate 2) |
| H. The size | `--plan` states the expected size of records and logs; nothing is refused | the developer, 2026-11-30 (gate 2) |
| I. `--journal` | every event but heartbeats; its rate stated in its help | the developer, 2026-11-30 (gate 2) |
| J. `{points}` for post tools | `points.json` gains `roots` (the absolute Run folders as written), which Heimdall never reads; `{points}` keeps its path, so no post stage's identity moves | the developer, 2026-11-30, asked while writing round 21 |

## Not yet specified

- P2: whether `heimdall plot` on a format-2 Run rewrites its `points.json` as format 3, or leaves it until the next run. Assumed: left alone (a record is never rewritten, V459).
- P5: the kinds table's form, a dict of required field sets or a `TypedDict` for each kind. Settled at the round's writing: it is a code choice with no effect on behaviour.
- Fog: whether `plotdoc`'s `.partial` writes rely on the drawing lock for their fixed names. Researched at P3's pickup. If they do, the per-process name is harmless.

## Always / Never

- **Always:** each phase test-first, its live doc in its commit; staged by named path; light (`taskset -c 0-5 nice -n 10`); old records read in place, never rewritten.
- **Never:** a change to an identity or a seed (no `identity_parts`, `seed_basis` or tool-folder part changes); a rebuild of App_Pythia, App_yd2rt, a module program or a Rivet plugin; a write into a work dir; a change to `tests/reference/`; a stable doc edited; a push.

## The gate

Asked 2026-11-30 as A–E above, each with its recommendation.

**Assumptions I'm making:** correct any, or they stand.
1. The records stay files and the registry stays a file a run (06).
2. Events get a kinds table, not dataclasses; the wire stays JSON lines.
3. No stored time changes form; the rule is written down.
4. `docs/live/records.md` owns the rules until crystallised, which happens only on your order; `outputs.md`'s `tag` is corrected through it, and the stable page is not touched.
5. An old `points.json` (format 2, absolute paths) is read in place and never rewritten; the next run writes format 3.
6. The round runs with implementation autonomy and stops at its end for a review by a fresh session (the wrap-up's Q2).
7. The `Status.hh` fix is filed as an issue that waits for the next rebuild of App_Pythia (E).

**Out of scope:** SQLite, a daemon, a new wire format, Python's `logging`; any identity, seed or rebuild; a stable-doc edit; the wrap-up's rounds 14–20, apart from I-197 and I-184 if D is (a).

## Progress

| Phase | Status |
|---|---|
| gate | answered 2026-11-30 |
| gate 2 (F–I) | answered 2026-11-30 |
| round 21 | written 2026-11-30, not started |
