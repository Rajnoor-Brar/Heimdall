# Round 67 · The landing (design 31, round 7)

Stage 3. It ends the overhaul: the last defects fixed, `overhaul` merged into `main`, the work dirs' errand files brought over (their old Runs left as they are, Q6), both clusters on the new tree, the docs true, the scaffolding gone, the open issues checked against the new code. Its decisions are answered (round 61's L4, L5, L6, L8, L9 (a); round 66's Q3 a, Q5 a; § The gate).

**Status: written in full 2026-12-22, after round 66's close. P0a, P0b and P1a done; stopped at ⏸ P0c, the merge.** It starts on your order. The merge, each write to a work dir and each step on a cluster wait for your word besides (§ Stops).

Phase files: [P0 the last defects, the merge](P0_merge.md) · [P1 the errand files](P1_workdir.md) · [P2 the clusters](P2_clusters.md) · [P3 the stable docs](P3_docs.md) · [P4 the issues, clean-up, close](P4_close.md).

## The gate

**Answered 2026-12-22:** Q1 (a) · Q2 the session commits · Q3 a zip on the removable drive · Q4 (a), the archives moved to the removable drive · Q5 (a) · Q6 the old Runs left as they are, which ends Q3 and Q4.

- **Q1 · When the work dir follows:** P1 follows the merge at once, with no Run live. From the merge until P1 ends, `main` refuses each errand file holding `parallelism`.
- **Q2 · The work dir's own git:** the session commits. Your edits of the moment first, by path, then the script's changes as a commit of their own. Not pushed.
- **Q3, Q4 · The backups, the archives:** fall away with Q6: no record is written. The archives you moved to the removable drive stay as they are.
- **Q5 · The crystallise's commits:** a commit a folder (P3's parts), the live docs deleted in the last; `docs/rules/work.md` changed to allow it.

- **Q6 · The old Runs:** "dont bother with existing results/records". None is rewritten, here or on a cluster, and none is deleted. It takes back round 61's L5 a and round 66's Q5 a for the records; the errand files are still changed.

**Proposed at round 66's close; each holds unless you say otherwise:**

- **Q7 · The issues, at the end (P4a).** Most open issues name code the overhaul replaced.
  - (a) **Recommended.** Each open issue is checked against the new tree: closed if gone, its paths corrected if not. No code is changed.
  - (b) Later, as an audit of its own.
- **Q8 · Round 68.** (a) **Recommended.** Design 33 (the launches' registry and the queue for this PC's cores), its gate answered already. (b) Another, or none for now.

**Assumptions** (correct any):
- A1. The errand files of one work dir of this PC are changed. The other real one is left out, on your word (2026-12-22); it holds no Run.
- A2. Pythia 8.319, Rivet 4.1.5 and MadGraph7 1.0.0 are not built (your word, 2026-12-22): listed in the recipes, the defaults as they are. The recipes are `madgraph5` (3.8.1) and `madgraph7` (`5f848f56`, `c83bb093` on `main`).
- A3. No Run is launched on a cluster between the merge here and that cluster's own pull: both send to this PC by `[slurm] sync` when a Run ends, and the two sides would hold two forms.
- A4. `hpc` before `param`, each only after the one before verifies.
- A5. Nothing is drawn or measured by this round in a work dir. Your first drawing of each study measures its statistics again once (V687).
- A6. The overseer's handover (P0a1) is design 31's G24 (a), as you answered it. New are its keys: `[slurm.overseer]` takes a job's own (`time`, `partition`, …) beside `cpus`, and `stop_before`, by default `"5m"`.
- A7. I-311 to I-315 are not this round's: none loses or spoils a result.

## What was found (2026-12-22, read-only)

- **F1.** The work dir's Runs are all of the old form, 33 of them. They stay (Q6).
- **F2.** 21 of its errand files hold `parallelism`; its git tree has uncommitted changes.
- **F3.** The merge has no conflict (`git merge-tree`, 2026-12-22) and changes 937 files. No C++ source differs, so it rebuilds no app. `make -n all` lists one app to build on `main` as it is, so `make all` and `make test` are not run in this round.
- **F4.** `main` is 94 commits ahead of `origin/main` (`273667c9`), where `hpc`'s checkout stands. `origin/overhaul` is at `d6744777`.
- **F5. This PC:** the packages are in the base since round 66; 69 GB free; `venv3` 270 MB, `forge/scratch/v3` 152 MB, `forge/scratch/r66` 5.1 GB.
- **F6. `hpc`** (Slurm 23.11.1, Linux 4.18; 3.0 TB free; no job of yours): two work dirs registered. The study's: 16 old Runs, 2.7 GB of records, 22 files with `parallelism`, 32 uncommitted changes. The demo's: 6 old Runs, no such file. Untracked in the checkout: two old plan folders, which `main` had and deleted, and four `landscape` and `shards` files; the four and one of the plans compared, each the same as a version in git's history. The base has not the packages; `venv3` has them.
- **F7. `param`** (Slurm 20.11.8, Linux 3.10, git 1.8): the image with the checkout bound over it, the checkout clean at `f9bad7b`. One work dir registered: 2 old Runs, 12 MB, 20 files with `parallelism`. A demo beside it, not registered: 1 old Run. The image's venv is made (`~/Himinbjorg/venv-image`); PyPI does not answer from there.
- **F8.** The stable pages to rewrite, by folder: guide 24, internals 25, tools 14, setup 10, examples 6, start 3.

## The steps

| Phase | Steps | Size | Blocked by |
|---|---|---|---|
| P0 | P0a1 the overseer's handover · P0a2 what a leaving foreman holds · P0a3 `squeue`'s answer, a committing task, two words · P0b suites, drills, review · P0c the merge | M, S, S, S, S | your order; P0c your word |
| P1 | P1a the errand files on a copy (before P0c) · P1b the real ones | S, S | P0b; P1b on P0c |
| P2 | P2a `hpc` pulled and installed · P2b its work dirs · P2c `param` | M, S, M | P1b |
| P3 | P3a–P3f the stable pages, by folder · P3g decisions, live docs, `CRYSTAL.toml` | M each, S | P0c |
| P4 | P4a the open issues · P4b clean-up · P4c close | M, S, S | P3g; P2c for P4b |

P3 and P4a write only docs and `.plans/`, so they may run in a session of their own beside P2.

## Stops

- **Your word, each time:** P0c (the merge, the tag, the push), P1b, P2a, P2b, P2c.
- **Stop, with the output:** an app's or a point's identity that moves; a base solve that does more than add packages, or downloads past 400 MB (L4 a); a changed host key. Nothing is repaired by hand.

## How a step is done

- **Where:** P0 in `~/Github/Heimdall-3` on `overhaul`; after the merge, `main` in `~/Github/Heimdall`. This round's files in the main checkout's `.plans/`, committed there by path.
- **Names:** `PY3=~/Himinbjorg/base/.pixi/envs/default/bin/python`; `CAP="systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0"`; `T="$CAP taskset -c 0-5 nice -n 10 $PY3 -m pytest -q"`, from the checkout's root with the stack loaded, once `pgrep -af pytest` is empty.
- **The fast suite in parts:** up to four sessions at once, each with `HEIMDALL_FORGE` a folder of its own that starts as a copy of a built `forge/scratch/v3`, `MAKEFLAGS=-j1`, all under one slice of 5.5 GB. A part whose `make -n all` has anything to build is not started: four that compiled at once ran this PC out of memory. `tests/golden` runs apart, in the default forge only.
- **The slow suite:** nothing beside it; in parts only as round 66's review ran it ([Notes](../../Notes.md)).
- **Commits:** one concern each, by path, starting `Round 67 <step>:`, ending with the attribution line. Nothing pushed but P0c's.
- **A test first,** failing, for each fix; the live doc in the commit that changes what it says.
- **After each step:** a line in its log and in Progress; a decision off the plan in `Implementation_Notes.md`, a fault outside the step in `Implementation_Issues.md`, and that step `blocked`.

## Always, never

- **Always:** dry run first; a backup before a write; no live Run and an empty `squeue` first; go light.
- **Never:** a rebuild of an app, a module or the stack; a write into `records/`, `results/` or the library of a real work dir; a work dir's name in git; `git clean`.

## Decisions

| Id | Decision | Why |
|---|---|---|
| RD1 | The old Runs stay unread rather than rewritten | your word (Q6); the script stays for a Run that is missed |
| RD2 | App hashes are taken before and after each pull | the one proof that nothing will rerun |
| RD3 | The clean-up waits for both clusters | the worktree is the fallback until then |
| RD4 | The defects are fixed before the merge, on `overhaul` | a Run longer than one job's limit would not finish on `main` (I-307) |
| RD5 | P1a runs before the merge, from the worktree | the errands are out of use for P1b alone |

## Fog

- How long a successor waits in a busy queue. Foremen leave after `orphan_after` (30 min) and their running tasks are made again; the Run still ends. Measured at P2a, once.
- The size of P3: a page's rewrite is not timed yet. P3a, the smallest part, says.

## Progress

- 2026-12-21: outlined with round 66's plan.
- 2026-12-22: Q1–Q5 asked and answered; the errand files' `parallelism` added (I-300).
- 2026-12-22: written in full at round 66's close: P0 new (I-307 to I-310, the merge from round 66's P13), the clusters read, Q6–Q8 proposed.
- 2026-12-22: Q6 answered: the old Runs are left as they are; P1 is the errand files alone, P2b and P2c likewise.
- 2026-12-22: ordered. P0a2 `b001b8ff`, P0a1 `246a0d48`, P0a3 `cfb40829`, on `overhaul`.
- 2026-12-22: P0b: the review's findings fixed in `18059494`, the suites, golden and drills pass (P0's log). P1a done on a copy. Stopped at ⏸ P0c: the merge waits for the developer's word.
- 2026-12-22: P0c merged on the developer's word, not pushed: 13 tests still look for Heimdall 2 where the merge replaced it (P0's log). Q8 is overtaken: round 68 is the app ([design 34](../../design_plans/34_app/00_Plan.md)), the queue round 69.
- 2026-12-22: P0c done. The 13 tests fixed (`e23ba6ca`), the fast suite and golden green there; `main` and `heimdall-2-final` pushed, with round 68's app on top (`b79726cb`) on the developer's word, its own full suite left out on that word too. Heimdall 2's untracked leftovers (bytecode, a mypy cache, an empty folder) removed by name. The app opened from `main`: until P1b, 26 of a real study's 33 errand files do not load, 19 of them for `parallelism`.
- 2026-12-22: P1b done (P1's log). Next: P2a–c, the clusters, each on the developer's word; P3 and P4.
- 2026-12-22: ordered: "Go on, do all that, also update pythia, rivet and put madgraph7 there". The fast suite of `main` at `3bc4566c`: 6120 passed, 3 failed (two timing tests, which pass alone; the `[ui]` table, fixed), golden 11 passed. The drill `successor` found one fault, a foreman that was leaving as the overseer changed was waited for ten minutes: fixed (`a959c1af`). P3 done. P4a done.
- 2026-12-22: Pythia 8.319, Rivet 4.1.5 and MadGraph 7 1.0.0: this PC first, then `hpc`, then an image for `param`; every point made with the old ones runs again (your word).
