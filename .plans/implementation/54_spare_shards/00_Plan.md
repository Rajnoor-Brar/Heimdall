# Round 54 · Spare shards: fan out N + K, merge the first N complete

Source: [design 27](../../design_plans/27_spare_shards/00_Plan.md), approved 2026-12-08, and the developer's order of
2026-12-08: "make an implementation plan; at its end, in the study work dir on hpc, write a pdf sweep with sharding the
standard way in zeus/ and h1/".

Status: **P1–P5 done** (2026-12-08, on the developer's order "Implement round 54"); P6 the suites next.

## The gate (all answered 2026-12-08, all as recommended)

Design 27's:

1. The setting is **`spares = K`**, beside `shards` or `shard_events`; `events` stays what the merged point holds.
2. Once N are complete, the rest are **stopped** (running) or passed over (not started), with cause `spare`, not a failure.
3. Scope: **a plain split only**; `combine` is untouched.
4. Identity: the merged point's holds all N + K shards and `spares = K`, **only when K > 0**; the merged set is recorded in
   `merge.json` and `provenance.json`, never hashed.

This round's:

5. zeus: **Sherpa** (`configs/zeus/sh_cfgs.toml`, run by `sh_errand`); h1: **Pythia** (`configs/h1/py_cfgs.toml`).
6. Sizes at 10M events: **Sherpa `shard_events = 500_000`, `spares = 5`** (20 merged, 25 run, ~9 h each at ~15 ev/s);
   **Pythia `shard_events = 1_000_000`, `spares = 2`** (10 merged, 12 run).
7. **Appended** to those existing files, each backed up first (sh_cfgs.toml holds the developer's uncommitted edits).
8. On hpc: **write and `--plan` only**. The developer submits.

Assumptions that stand:

- A failed or stalled shard is replaced by the quorum, not rerun.
- `stack` combines are untouched.
- h1's other quantities are fixed as its `one_point` configuration fixes them.
- Spares need shards of one size: a split whose events do not divide evenly is refused when `spares > 0`.

## Found while planning

- A merged point's merges name every shard's product in their argv (`tools._merged`, `tools.py:585-650`). The quorum
  needs them rebuilt for the merged set at merge time. The identity stays the plan's (all shards), so `stale` still
  compares like with like.
- `merge_ready` (`execute.py:238`) requires every shard complete; `run_points` (`execute.py:186-193`) fails a point
  on any shard's failure.
- On Slurm, a worker sees another's shard only by its lock and markers (`cluster.py:441-462`), so a worker running a
  spare learns it is unwanted only from the merged point's `.complete`.
- `shard_sizes` (`config_model.py:196`) gives the last shard the remainder with `shard_events`, and the first shards one
  more with `shards`: unequal sizes, so a quorum's count would depend on which shards merged (assumption 4).
- `tools.py` is 682 lines, `execute.py` 774 and `cluster.py` 773; the cap is 800 (code.md). Quorum logic that would push
  `execute.py` past the cap goes into a module of its own, `framework/runner/quorum.py`.
- The study work dir on hpc (`~/Github/<study>`, the one recognised there on 2026-12-07) holds `configs/zeus/` and
  `configs/h1/`. hpc's Heimdall is at `df5f579`, behind main. Running there now are 180500–180502 (a Sherpa seed sweep:
  workers, finish, sync) and 180295–180296 (an h1 finish and sync).

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P1 | `spares` read and checked; spare shards planned | test_config, test_tools pass | — | S |
| P2 | identity, `--plan` tree, the quorum in the plan | test_identity: K = 0 byte-equal; K > 0 differs | P1 | M |
| P3 | the quorum merge and stopping, run directly | test_execute's spare tests | P2 | M |
| P4 | the same on Slurm: workers and the finish job | test_cluster's spare tests | P3 | M |
| P5 | said: counts, records, method record; live doc | test_status, test_docs | P3 | S |
| P6 | the suites, the report; ⏸ push asked | fast, then slow, alone | P1–P5 | — |
| P7 | hpc: pull, write the two configurations, `--plan` | both plans clean on hpc | P6, the push, hpc idle | S |

⏸ **Milestones:** after P6, stop and ask the developer to push. P7 begins only after they say yes and every Heimdall
job on hpc has ended (`squeue -u $USER` shows none).

## How a step is done

- Read the step's files first. Write a test that fails on the old code, then the code, then the step's check.
- One concern per commit, staged by named paths. Each commit carries its live doc ([live/spare-shards](../../../docs/live/spare-shards.md),
  written in P1 and grown each phase). The decision is V596.
- Run with `source gjallarhorn.sh` and `taskset -c 0-5 nice -n 10`, after `pgrep -af pytest` shows no other session's run.

**Stop rule:** a check that fails outside the step's scope becomes an `Implementation_Issues.md` entry with its output.
The step is marked `blocked` and the round goes on with the steps that do not need it.

## Always / Never

- Always: no existing identity changes. The K = 0 path is byte-for-byte as before, and a test pins it.
- Always: the merged set and the dropped shards are named in `merge.json`, `provenance.json`, `heimdall runs` and the
  method record (transparent numbers).
- Never rebuild an app, never change `identity.seed_basis`.
- Never push. Never pull on hpc while a Heimdall job of the developer's runs there.
- Never write into the study work dir except P7's two appends, each after its backup. Never submit there.
- Never name the study in a commit, a doc or this round's files beyond "the study work dir".

## Decision log

- 2026-12-08: the merges rebuilt at merge time for the merged set, the identity the plan's (found while planning).
- 2026-12-08: unequal shard sizes refused when `spares > 0` (assumption 4).

## Progress

- 2026-12-08: planned.
- 2026-12-08: P1 done, 8cca4b2: `spares` read, checked, its shards planned. Its new tests failed on the old code first.
- 2026-12-08: P2–P3 done, 01aa96bd; P4–P5 done, 3c82819e. test_spares 23 passed (P3's real runs hung on the old
  execute.py until killed: they fail there). The touched modules' fast tests: 1197 passed, 4 failed. Two are
  Implementation_Issues I1 (another session's), and two were fixed (runner.md's rank row, MAP.md regenerated).
- 2026-12-08: P6, at 3c82819e with other sessions' uncommitted files in the tree. Fast suite: 37 failed, 4753 passed,
  6 skipped (27m47s); the 37 fail again alone, none in this round's code (Implementation_Issues I2). Slow suite:
  5 failed, 168 passed (30m27s); test_spares' cross-process test and test_gates_p1's sigma test pass alone (the spare
  test 6 times out of 6), the two others are I2's (I3). ⏸ The push waits for the developer.
- 2026-12-08: asked about the watch on Slurm: a spare ended `FAILED [spare]` in `heimdall runs -w` and in the failed
  group. d466788e: a point's end event kept a repeated message's counts as its state (the repeats' loop rebound
  `said`, from 55e9e04f), read as failed by every watch; 37bc601f: the watch says `spare`, its own group. test_spares
  25 fast passed; the touched modules' tests 203 passed, 1 failed (I1's sizes).

## The ledger (design 27)

| Item | Where |
|---|---|
| `spares = K`, events kept | P1 |
| spare shards seeded as shards (k in `replica`) | P1 |
| quorum: the first N complete, in shard order | P2 (plan), P3 (run) |
| the rest stopped or passed over, cause `spare` | P3 (direct), P4 (Slurm) |
| failure only when fewer than N can complete | P3, P4 |
| identity: all shards + K, only K > 0; set recorded | P2, P3 |
| `--plan`, `heimdall runs`, method record say it | P2, P5 |
| the physics caution (dropped seeds by run time) | P5, in the live doc |
| Slurm: how a worker learns (not yet specified) | P4: the merged point's `.complete`, read each poll |
| the library: a stopped spare's entry is incomplete | Postponed.md |
| lazy spares | Postponed.md |
- 2026-12-13: P6's push is done (round 54's commits are in `origin/main` at `b5d8c250`). P7 done on hpc (its log): both configurations plan clean, nothing submitted. **Round 54 done; waiting for review.**
