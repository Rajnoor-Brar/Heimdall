# Implementation summary: the restructure audit's rounds

Rounds 01 to 11 of the restructure audit (`.plans/audits/restructure/`) were built from 2026-11-23 to 2026-11-29. Round 08 was built between round 01's P2 and P3 (the plot-first detour); the rest ran in order. The audit came from `.plans/Prompt.md`. Every finding of the audit, and every item of the prompt, is homed in a round or carried as an issue. The index and the round folders are in git at `b0459bc` and were deleted at the close after it. The audit and the prompt stay until the reviews (stage 4), then go too. Open items are in [Implementation_Issues](Implementation_Issues.md), and decisions in [Implementation_Notes](Implementation_Notes.md).

**Status:** every round is built and verified by its own checks, and none has been reviewed by another session (stage 4).

## The rounds

| Round | What it built | Commits (from its Progress) | Live doc | Rewrite |
|---|---|---|---|---|
| 01 queue_and_jobs | `jobqueue.py`; `--queued-to` as last in JOB's queue, with a lock; `--priority` and `prioritise`; `stop`, `cancel`, `forget` as one verb per effect; `runs`' actions as flags; the queue's place on the machine line; `queued_to` | `e3a8ee6` … `cb7ef52` | `job-queue` | nothing to rewrite |
| 02 live_view | the view fitted to the terminal; statistics and pre/post counts; a late watcher's snapshot and grids; one `run.jsonl` a run, with its window and compaction; Ctrl-C leaves, `s` stops | `9d04e42` … `7e1bec7`, `c11cf9d` | `live-view` | none |
| 03 scorched_earth | v2 removed; `run` → `configuration`; no rename tables, retired names or start-up probes; stubs, `migrate`, `records`, `setup --project` gone | `3bf4995` … `e858fd3` | `scorched-earth` | 3 work dirs written (work dir 3 on the developer's word) |
| 04 stages | the stage contract (`Outcome`, `Context`, `run_stages`); `stages.py`, `measure.py`; one `stages` key and `--stages`; `plot` on a Run; compare figures as their own stage | `833e99a` … `522c350` | `stages` | dry run only: the write is held (Issues H1) |
| 05 cli_shape | one `--set` (`-D`), `--plan`/`--yes` everywhere, `--keep`, `--plain`/`--json`; AE and AER; `doctor` and `make` gone; the session out of `cli.py`; `_main`'s dispatch table | `1c8ee7b` … `54b773c` | `cli-shape` | nothing; 7 comment lines by hand |
| 06 v3_model | v3 as the one form and the model; `v3.py`, `schema/v3.toml` and `run.v3.schema.json` gone; `event_count` | `a98d698` … `fb57b73`, `de6f5e2`, `8db84ce`, `3d5a32e` | `v3-model` | nothing to rewrite |
| 07 schema_walk | one walk from the schema's root; figure classes as schema data; `figures` computed once | `3622b25`, `51a0211`, `5a897af`, `b173eec` | `schema-walk` | report: nothing refused |
| 08 mpl_backend | mpl drawn from the page document and `base.toml`; mkhtml's look the default, `heimdall:root` a preset; every key in both backends; one colour grammar with alpha; markers by name; background, aspect, ticks, grids, symlog, logit; palettes as data | `0b39f5e` … `0924450` | `mpl-backend`, `plot-style-keys` | nothing; `--plan` wrote 42 files (Issues H2) |
| 09 plot_regroup | `[plot]` as one tree by object; the key-spelling rule | `886b383`, `b3f663a`, `b9ace3b` | `plot-tree` | 426 files written and verified |
| 10 vocabulary | `tag` → `mark` and its family; the glossary lines | `1c3abf7`, `68b68f4`, `65c84b8` | `vocabulary` | none needed |
| 11 code_health | every runner file one job (families of modules); `identity.py` apart; the rank check by dotted names; the parser binds no handler; style files and options read once; the dead-code sweep | `5ea967d` … `e8d4f6b` | `code-health` | none |

## Suites at each round's end

| Round | Fast | Slow |
|---|---|---|
| 06 | 2798 passed, 11 skipped | 180 passed, 2 xfailed |
| 07 | 2981 passed, 11 skipped | 180 passed, 2 xfailed |
| 08 | 2791 passed | 179 passed |
| 11 | 3128 passed, 11 skipped | 180 passed, 2 xfailed |

Rounds 01 to 05, 09 and 10 recorded green suites in their logs without a count kept here. The golden identity file and the library key stayed green at every commit of rounds 06 to 11. The fast suite deselects `test_the_runs_together_by_their_marks` (I-178).

## What the close does to `Issues.md`

The rounds close these issues, which can be deleted from `Issues.md`:
- I-20 and I-26 (moot: there is no table of retired names);
- I-21, I-35, I-37, I-42, I-46, I-47, I-70, I-71, I-91, I-161, I-162;
- I-36 (superseded by `--plan` everywhere, N6);
- I-153 (built in round 10, for review).

These are partly closed, and their remaining lines stay: I-25, I-48 and I-50. I-28, I-167, I-168 and I-178 stay as they are. Three new issues come from the rounds: C4, C5 and C6 in Implementation_Issues.

`docs/rules/work.md` closes a round into `.plans/Issues.md` and `.plans/Notes.md`. This close writes these three `Implementation_*` files instead, on the developer's word. Neither `Issues.md` nor `Notes.md` was edited.

## Recommended next

1. **Review each round** (stage 4), in another session, against its plan at `b0459bc` (Issues R1).
2. **Decide the held items:** round 04's write (H1), `--plan` writing files (H2), the `chosen` contradiction (H3) and deleting `tests/reference/v2_configs` (H4).
3. **Fold this close into `Issues.md`:** delete the closed issues listed above, trim the partial ones, and add C4 to C6.
4. **Crystallise the twelve live docs** into their stable pages, on order (D2), with the stale stable lines (D1).
5. **The work dirs' own items** (W1 to W4), at the developer's pace. Then delete the backups under `forge/backups/`.
6. **Next rounds:** I-50's package moves one at a time; I-168 (the bar graphs), which also unblocks the cut of `bars.py`; I-167.
