# Round 21: records, logs and channels

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 15](../../design_plans/15_records/00_Plan.md) and the [records audit](../../audits/records/00_Index.md), against `aed8c0e`. **Built only on the developer's order.** It runs before round 14 (gate C). No identity, seed or rebuild is in it, so no step pauses.

## The gate

The design plan's answers, all of them the recommendation (2026-11-30):

- **A.** `points.json` names `products`, `results` and `output` relative to the Run's folder in their own tree.
- **B.** `record.FORMAT` becomes 3 for every record file.
- **C.** This round runs next, before round 14.
- **D** (assumed, not corrected): I-197 and I-184 move here from round 15.
- **E.** The status reader resynchronises a cut line. `Status.hh` is filed for the next App_Pythia rebuild made for another reason.
- **F.** The run log keeps a running σ as the latest once a minute for each point and tool, plus every final value.
- **G.** A repeated message is said once, then counted. The count goes in the point's ending event and its attempt.
- **H.** `--plan` states the expected size of the records and logs. Nothing is refused.
- **I.** `--journal` keeps every event but heartbeats, and its help states its rate.
- **J** (asked while writing this round): `points.json` gains `roots`, the absolute records and results Run folders as written, for post tools. Heimdall's own readers ignore it. `{points}` keeps its path, so no post stage's identity moves.

**Assumptions written for this round:**
1. An old `points.json` (format 2, absolute paths, no `folder`, no `roots`) is read in place and never rewritten. The next run writes format 3. `heimdall library adopt` rewrites a Run's manifest today (`library.py:521`), and from P3.3 it writes format 3.
2. The one writer is `framework/runner/fileio.py`, rank 0. It imports nothing of the runner.
3. The kinds table is `events.KINDS: dict[str, frozenset[str]]`, each kind's required fields beyond the envelope (`v`, `point`, `tool`, `t`, `k`). `Bus.emit` checks against it only when `HEIMDALL_CHECK_EVENTS` is set; `tests/conftest.py` sets it, so every emit in the suites is checked.
4. Nothing refuses a foreign write to a live entry: `runs.take_over` writes the worker's pid over an entry whose pid is its live client (found while planning). R5 is closed by the Recorder merging into a fresh read alone.
5. A repeated message's key is its text with each run of digits written as `#`, so "event 1234 failed" and "event 1235 failed" are one message. Past `status.SIGNALS` distinct keys a level's messages are counted, not said.
6. The size `--plan` states uses two constants in `record.py`, `RECORD_BYTES` (records and digests a point: 40,000) and `RECORD_FILES` (15), both from the audit's measurement (07 §2). A test holds them within a factor of two of a fixture run's.

## Found while planning (at `aed8c0e`)

- **`{points}` is a public contract.** `tools.py:282` puts the manifest's path in a post or pre stage's context, its docstring (`post.py:9`) promises "product paths", and the path is in the stage's argv, so it is in its identity. Readers of the paths: `results.load` (`results.py:79-80`), `plot_data.recorded` (`plot_data.py:198`), the integration test's script (`tests/integration/test_post.py:30-33`). plotmerge's `App_yd2rt --points` only embeds the file (`App_yd2rt.cc:327-331`). Neither work dir names `{points}` (read only). Hence J.
- **The entry's folder names exist before the event:** `configure.entry_fields` holds each accepted configuration's Run (`chosen[key].run`, `configure.py:50`); a cluster entry holds its record path (`cluster.py:152-153`).
- **Every writer of a live entry:** `take_over` (worker over its client's entry), `jobqueue.wait_turn` (the worker itself), `Recorder` (the worker), `set_parallelism` (through the Recorder). Every other writer acts on a finished or paused entry: `resumed_by` (`cli_runs.py:228`, `cli.py:94`), `forgotten` (`session_jobs.py:142`, paused only), a client finishing a worker killed by a signal (`session_queue.py:325`), a cluster cancel (`cluster.py:435`).
- **App_Pythia sends a final σ** (`App_Pythia.cc:347`, `final: true`). A rule-made σ (Sherpa's `XS` in its progress line, `status.py:302`) has none, so the run log writes a held σ when its tool exits.
- **The attempt already counts repeats:** `status.Reader._keep` counts each distinct message (`status.py:229-236`), and its tools' records carry the counts. Only the bus hears every repeat.
- **Heartbeats:** `status.apply` sets `last_activity` on any message (`status.py:365`), and the reader sets it on any read (`:159`). The stall detector needs no `heartbeat` event.
- **The journal's readers:** `tests/support.py` and ten test files (`grep -rln "status.jsonl\|journal" tests`). `session.py:296` and `:422` open it, and `session_plan.journal_path` names it.
- **`--plan`'s count line** is in `session_plan.print_plan` (`session_plan.py:255`).
- **The last ids:** V462 (`grep -rhoE '\bV[0-9]{3}\b' docs framework .plans | sort -u | tail -1`), I-203.

## The execution map

| Phase | Design phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|---|
| [P1](P1_folder_names.md) | P1 | every record names its Run's folder | `heimdall status` names a suffix-serial Run's folder; an old entry reads `NN_<key>` | none | S |
| [P2](P2_bounded_streams.md) | P8 | the streams grow with points, not events | a 1M-event point at 1 thread leaves few `xsec` lines; the hub's backlog stays under 100 events for a point that sent 100,000; one warning 10,000 times is one event and a count | none | M |
| [P3](P3_relative_manifest.md) | P2 | `points.json` relative, format 3 | a copied Run draws its own YODAs; an old manifest draws in place; a newer format is refused | none | M |
| [P4](P4_one_writer.md) | P3 | one writer and one reader for files; I-197 | every hand writer goes through `fileio`; a failed write leaves no temporary file; two saves of `workdirs.toml` keep both | none | M |
| [P5](P5_registry_writer.md) | P4 | the Recorder merges into a fresh read | a field written from outside while a Recorder runs survives its next tick | P4 | XS |
| [P6](P6_event_contract.md) | P5 | one contract and one encoder for events; I-184 | every emit in the fast suite meets `KINDS`; a `Path` in an event reaches every listener as text; `status.jsonl` is one file a run | P2, P4 | M |
| [P7](P7_status_resync.md) | P6 | the status reader recovers a cut line | a cut line then a whole one: the whole one read, the loss counted | P2 | S |
| [P8](P8_rules_written.md) | P7 | the rules written once | `docs/live/records.md` states each; the attempts' and the index's `v` read by the rule | P1–P7 | S |

The fast suite runs at the ends of P2, P4 and P6, and both suites at the round's end.

## How a step is done

1. Re-read the step's files at their current lines.
2. Write the test at its seam and see it fail on the old code. Say how it failed in the step's log.
3. Change the code, then run the step's check: the exact command in its file, from the repo's root.
4. Write or update the live doc in the same commit, in `work.md`'s format. `docs/live/records.md` (`id: live-records`, `affects: outputs, provenance, events, live-runs, run-flow`, `issue: I-203`) is made at P1.1, and every later phase adds to it. A decision note takes the next free V id, V463 first.
5. A key's type, default or text changes only in `framework/schema/`, and `heimdall build --framework docs` regenerates `reference/`. This round adds no key, so it is not expected.
6. One concern a commit, staged by path, with the trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Never push.
7. Write the step's log line: its date, its commit, what the check printed, and what was found.

Every pytest runs with the stack loaded and light, one session at a time:

```
source gjallarhorn.sh >/dev/null 2>&1; taskset -c 0-5 nice -n 10 python -m pytest -q -p no:cacheprovider …
```

Before each run, `pgrep -af pytest` must be empty. Lint and types run at each phase's end: `~/Himinbjorg/devtools/bin/ruff check framework` and `~/Himinbjorg/devtools/bin/mypy`.

**The round's end:**
- the fast suite, `python -m pytest -q -m 'not slow'`;
- then the slow suite, `-m slow`, alone;
- both counts in Progress, and the round's one report.

I-202 (a slow test timing out under load) is older than this round and is not a stop.

## The stop rule

When a check fails outside its step's scope, or a step cannot meet its acceptance:
- write an entry in `Implementation_Issues.md`: the output, the step, and what it blocks;
- mark the step `blocked` in its log and in Progress;
- go on with the next step that does not depend on it.

Restore nothing after a failed or interrupted test run. Never weaken a test to pass. A decision the plan did not foresee is made by the assumptions where they reach. Where they do not, it goes in `Implementation_Notes.md` with its reason, if it changes nothing a reader relies on; otherwise the step is blocked.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| the round's order | P1, then the streams, then the manifest | the developer's item first, then the two measured high findings, then the third |
| `roots` in `points.json` | written, never read by Heimdall | J: post tools keep working, and a copy still reads its own files |
| no guard on a foreign write | the Recorder's fresh read alone | `take_over` writes over a live client's entry by design (assumption 4) |
| the kinds' check | `Bus.emit` under `HEIMDALL_CHECK_EVENTS` | every emit of both suites is checked at no cost in a run |
| a repeated message's key | digits as `#` | a per-event message names its event |
| the journal | every event but heartbeats | I |

## Always / Never

- **Always:**
  - a test that fails on the old code first;
  - the live doc in the same commit;
  - stage by path;
  - one pytest at a time;
  - an old record read as before.
- **Never:**
  - change what an identity or a seed hashes (`identity_parts`, `seed_basis`, a tool folder's parts, a stage's argv);
  - rebuild App_Pythia, App_yd2rt, a module program or a Rivet plugin, or touch `src/`;
  - rewrite a record, `runs/` or a live Himinbjorg file;
  - write a work dir;
  - change `tests/reference/`;
  - edit a stable doc;
  - push, `git add -A`, `git commit -a`, or `make test`.

## The ledger

| Source item | Home |
|---|---|
| audit 00: `heimdall status`'s names; P2.5's `cards.md`; I-135 | P1.1–P1.2; closed at the audit (nothing to do); closed at the audit (nothing to do) |
| R1, R12 | P3.1–P3.3 |
| R2, I-203 | P1.1–P1.2 |
| R3 | P4.3 |
| R4 | P8.1 (the live doc's Stable pages need) |
| R5 | P5.1 |
| R6 | P4.2 |
| R7, I-197 | P4.4 |
| R8 | P7.1; `Status.hh` in a new issue (P7.2) |
| R9 | P6.2 |
| R10, I-184 | P6.4 |
| R11 | P6.3 (events), P8.2 (attempts, index), P8.1 (the rule, `mark`'s docstring) |
| R13 | P4.1–P4.2 |
| R14 | P4.3 |
| R15 | P8.1 |
| R16 | closed at the audit (by design) |
| R17 | P2.1 |
| R18 | P2.2 |
| R19 | P2.3 |
| R20 | P2.4 |
| R21 | P2.5 |
| the source of App_Pythia's unthrottled σ (07, Not findings) | P7.2's issue |
| 06's alternatives | closed: rejected at the design plan |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-11-30: ordered; building. P1 done (b71f6f4, 3415609). P2 done (d24b0ac, 002ef90, 55e9e04, f6ed6f6, c3b0936, 566f796); fast suite 3285 passed, 3 skipped after the docs fix.
- 2026-11-30: P3 done (cdef609, f032a64, 24c7924). **P4.1 blocked** (Implementation_Issues): `fileio.py` needs a row in `docs/stable/internals/runner.md`, a stable page at its size cap. Done meanwhile: P6.3 (139dd4a), P7.1 (4ccfcd0), P7.2 (68ed853). Blocked behind P4.1: P4.2–P4.4, P5, P6.1, P6.2, P6.4, P8. In the tree, uncommitted: `framework/runner/fileio.py`, `tests/runner/test_fileio.py`, `fileio` in `RANKS`. Waiting for the developer's word on the runner page.
- 2026-11-30: the developer ordered runner.md's row (with trims). P4 done (8fa3a62, 36acca4, 844aea7, 15bf0f7), fast suite 3298 passed, 3 skipped, 1 failure (MAP stale, regenerated in 3f1a2be). P5 done (3f1a2be). P6 done (98bab9f, 8274ec6, 669bc2a), ruff and mypy clean; fast suite 3301 passed, 3 skipped, 2 failures, both test_docs (an issue id in two test docstrings, MAP stale), fixed in the next commit; test_docs 639 passed.
- 2026-11-30: P8 done (c749c2a, 62f074e). **Round built.** At its end: ruff and mypy clean; the fast suite 3306 passed, 3 skipped, no failure; the slow suite, alone, 185 passed, 1 failed: `test_p_at_a_live_drawing_pauses_nothing_and_says_so`, I-202 (timed out, as before this round; not a stop). Ready for review by another session.
