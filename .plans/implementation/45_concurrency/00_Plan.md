# Round 45 · Concurrency: K1, K7, K2, K3, `core_weight`, K4

Stage 3, with stage 2's gate asked while writing it (the source is an audit, work.md § The pipeline). Written 2026-12-05 against `914af20`, from the audit [concurrency](../../audits/concurrency/00_Index.md) and the developer's core-counting asks of 2026-12-05. **Not ordered built:** the developer's order starts it. Design 22's P4 (shards as the unit that runs) needs this round's P1, or builds K1 itself.

## The gate (answered 2026-12-05, every item as recommended)

- **G1 Scope:** K1, K7, K2, K3, `core_weight` and K4. K5 (a host in temporary names) is not built: [Postponed](Postponed.md).
- **G2 `threads = 0`** stays the machine's count (`os.cpu_count()`), so no identity depends on `taskset`. `--plan` says when the usable cores are fewer.
- **G3 `core_weight`** is a tool folder's `[tool] core_weight` (default 1). A chain table may set its own, as it may set `cores`. Shipped: Rivet 0.5, `yd2rt` 0.25, `merge` 0.25; generators 1 (the default).
- **The rule** (the developer's, "ceiling instead of floor"): a tool's cores are ⌈instances × per-instance cores × weight⌉, summed over the tools.

Assumptions standing (correct any):
- `core_weight` sizes scheduling only (`parallelism = "auto"`, `--plan`'s note and warning, a cluster job's CPUs, the registry's `point_cores`). It is in no identity. P4.1 proves the golden identity file unchanged.
- A `--here` run beside a live submission is refused, and `heimdall run` gains `--force` to go past it (it has none today; `cluster` has its own).
- The bus's file writers (K4) may lag the events by at most one queue drain; the run's end drains them before its finish reads the Recorder.

## Found while planning (at `914af20`)

- **K1.** `run_points` filters by `stale(plan, rerun)` once (`execute.py:131-138`). `run_point` (`:486-510`) checks `is_complete` again only under `wait` (`:500`) and takes no `rerun`.
- **K7.** `cli._to_slurm` (`cli.py:108-131`) returns False on `--here` before any check. `cluster.refusals` (`cluster.py:275-293`) holds the check to reuse: `latest(planned)` (`:194`), `active(ids)` (`:221`), `FORCE_HINT` (`:218`). `run` has no `--force` (`cli_parse.py:141` is `--here`; `--force` is only at `:373`, `runs`, and `:463`, `cluster`).
- **K2.** `_prepare_lock` (`execute.py:223-236`) takes a blocking `flock`. `PointLock.acquire` (`record.py:399-415`) is the polled form to copy.
- **K3.** `os.cpu_count()` is counted at:
  - `execute.py:216` (`auto_parallelism`);
  - `session_plan.py:228`, `:236`, `:238` (the note and warning);
  - `cli_runs.py:646-647` (`runs --jobs`' note);
  - `cli.py:324` (`utils build -j`);
  - `config_chain.py:342` and `tools.py:133` (`threads = 0`, G2: unchanged).

  `draw/pool.py:57-59` counts affinity already, and `site.login_cores` is at `site.py:58`.
- **Cores.** `cores_parts` (`execute.py:183-203`) gives the busiest group's steps as (tag, count, why). `cores` (`:206`) sums them. `cluster.cpus` (`cluster.py:234-247`) uses both. `[tool.cores]` is at `schema/run.toml:667`.
  - Today's `shards = K` (`tools._shard`, `tools.py:137`) makes K steps of one table, so a table's instances are its copies' steps, counted by table.
  - The Recorder keeps `point_cores` (`runs_recorder.py:31`).
- **K4.** `Bus.emit` calls subscribers under its lock (`events.py:141-149`). `Journal.event` writes and flushes inline (`:191-195`). The Recorder writes its entry at most every `EVERY = 2.0` s (`runs_recorder.py:24`) and at each run's start and end.
- **Live files of other sessions:** `framework/schema/run.toml` and `run.schema.json` have uncommitted changes of another session at the time of writing. A step that edits them stages only its own hunks (`git apply --cached` of its own diff), or waits until they are committed.
- **Decision numbers:** round 42 holds V547–V553. This round takes the next free numbers at its first live doc, read from `docs/` then.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P1](P1_k1.md) | K1: completeness re-read under the lock | `python -m pytest -q tests/runner/test_lifecycle.py tests/runner/test_library.py tests/runner/test_parallel.py` | — | S |
| [P2](P2_refusals_locks.md) | K7: `--here` beside a live submission refused, `run --force`; K2: the prepare lock polled | `python -m pytest -q tests/runner/test_site.py tests/runner/test_cluster.py tests/runner/test_sherpa_prepare.py tests/runner/test_force_jobs.py` | — | S |
| [P3](P3_cores.md) | K3: `site.usable_cores()`; `core_weight` and the ceiling rule | `python -m pytest -q tests/runner/test_parallel.py tests/runner/test_cluster.py tests/runner/test_identity_golden.py`; the golden identity file unchanged | — | M |
| [P4](P4_bus.md) | K4: the Journal and the Recorder on a writer thread of their own | `python -m pytest -q tests/runner/test_live.py tests/runner/test_runs.py tests/runner/test_runlog.py tests/runner/test_logging.py` | — | S |
| [P5](P5_close.md) | the live doc, generated references, the fast suite, then the slow suite | `tests/runner/test_docs.py`; both suites | P1–P4 | S |

A new test goes in the first file its check names, or a new file it adds to the check. No milestone pauses: the round stops at its end for review.

## How a step is done

1. Read the code at the lines given.
2. Write the test that fails on today's code, and see it fail.
3. Build.
4. Run the step's check under `taskset -c 0-5 nice -n 10`, with the stack loaded (`source gjallarhorn.sh`), pytest directly, one pytest session at a time.

One concern a commit, staged by path, with the step's live-doc lines in `docs/live/concurrency.md` (new; `affects: scale, run-queue, cluster`). Never `git add -A` or `commit -a`; never pushed.

**Stop rule:**
- A check that fails outside the step's scope goes to `Implementation_Issues.md` with its output. The step is marked `blocked`, and the work goes on.
- If the golden identity file would change (P3), P3 stops: the issue names what in a folder's `tool.toml` reaches an identity.
- A fixture changes only with the test that needs it.

## Decision log

- 2026-12-05: G1–G3, the developer's.
- 2026-12-05, made in writing, open to correction:
  - the usable count lives in `site.py` (`usable_cores()`, beside `login_cores`), not `paths.py` as the audit sketched: it is a fact of the machine, as `role()` is;
  - `run --force` is accepted only with `--here` on a login node, and refused elsewhere naming that;
  - `auto` parallelism takes the largest P whose weighted demand fits, not cores ÷ a point's cores.

## Always / Never

- **Always** a point skipped as completed elsewhere says so, with the holder if it is known.
- **Always** each count of cores in `--plan` says how it was made: a tool's instances, its per-instance count and why, its weight, the ceiling.
- **Never** change what an identity or seed hashes: `threads = 0` stays `os.cpu_count()`; `core_weight` stays out of `identity_parts`.
- **Never** touch `hpc`, a work dir, or Himinbjorg's live state. Tests use stubs (`squeue`, `sbatch`) first on PATH, as in `test_site.py`.

## The ledger

| Source item | Home |
|---|---|
| K1 | P1.1 |
| K7 | P2.1 |
| K2 | P2.2 |
| K3 (rows 1–3; `threads = 0` by G2) | P3.1 |
| `core_weight`, the ceiling rule | P3.2, P3.3 |
| K4 | P4.1 |
| K5 | [Postponed](Postponed.md) |
| The audit's "not read" (tools' threads, BLAS/OpenMP in the draw pool, the dealer's throughput) | [Postponed](Postponed.md) |

## Progress

- 2026-12-05: written; gate answered. Not ordered built.
- 2026-12-06: built, the developer's order ("Implement … 45, 46 rounds"): P1.1 `f9d026ab` (with its caller `c48cb63d`), P2.1 `5d3565d5`, P2.2 `664b3688`, P3.1–P3.3 `2e91e514`, P4.1 `de22adf9`, P5.1 `5807d311` (V562–V567); after it `0c40c625` (test_attempts under K1) and `3e8e455f` (execute.py under the file rule). Decisions off the plan in Implementation_Notes; Implementation_Issues empty. The live doc was crystallised by round 50 P8.3 (`b64d9aac`) into `docs/stable/design/decisions/run.md`.
- 2026-12-13: P5.2. **Suites at `1c884bdf`** (2026-12-13, alone, light; one run for every open round): fast 8 failed, 5108 passed, 7 skipped, 24:51 (`~/Himinbjorg/forge/logs/suite-fast-1c884bdf.log`); slow 173 passed, 17:45 (`suite-slow-1c884bdf.log`). The 8 were all failing before: `test_palettes` ×4, `test_mpl_drawing`'s twelve colours, `test_plot`'s mkhtml line styles (I-207's palettes), `test_docs`' tool-folder page (round 51's rt2yd, I4), `test_runs`' date-pinned lost run (round 56's note: it ages out). The audit's findings marked closed (K5 postponed); its three files ripe to clear. **Round 45 done; waiting for review.**
