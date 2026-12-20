# Round 64 · Plots moved, the late stages, the readers, the cluster (design 31, round 4)

Stage 3, from [design 31](../../design_plans/31_overhaul/00_Plan.md) ([07](../../design_plans/31_overhaul/07_Phases.md) P7d, P10a–c) and round 63's review (its defects first: RQ5 a). It builds on `overhaul` at round 63's end (`b40c0201`) in the worktree `~/Github/Heimdall-3`:
- round 63's review defects, and `main`'s own failing tests, so the moves have a green baseline;
- painter and plots moved; `stats`, `plot`, `report` and `sync` as internal stages; the plot checks before planning;
- the readers (`status`, `show`, `log`, `--why`, `runs`; `u-rec`, `results`, `u-lib`, `archive`, the sites' reading) on the new records;
- the drills on the emulated Slurm; the drills on `hpc` are the whole port's last phase (Q6, your word), in round 66.

If Q1 is answered (a), the rest of 07's P10 (documents, reports, offices, schemas, standard, `make`; the switch) is round 65's, and migration and the merge round 66's.

**Status: written 2026-12-20; its gate answered the same day (Q1–Q5 (a); Q6 your own answer). Nothing built.** It runs on the developer's order.

The phase files hold each step: [P0 the review's defects](P0_review.md), [P10 plots, stages, readers](P10_readers.md), [P7d the drills](P7_drills.md), [the round's end](PM_end.md).

## The gate

**Binding, from round 61's gate** (in git at round 61's close commit's parent): rounds 61–65 run with implementation autonomy (RQ4 a), each reviewed by a fresh session before the next (RQ5 a). L1 a (rt2yd's script stays byte for byte, a two-module `runner/` kept for it), L2 a (`from runner import results` kept), L3 a (`overhaul` pushed as a branch for the drills, `venv3` made on `hpc`, the partition your `[slurm]` names, two nodes, about ten jobs of at most 8 cores and 30 minutes). From design 31: D1–D7 and the invariants. No identity or seed changes. Nothing is rebuilt. No work dir is written but scratch copies. Nothing is pushed but L3's branch. `tests/reference/` stays untouched. The machine goes light, every test run memory-capped (round 63's note), and runs at most 5k events.

**Answered 2026-12-20:** "yes", so Q1–Q5 (a); Q6 replaced by your word: "have real hpc tests be on last phase of whole port". The questions as asked:

- **Q1 · Round 64 split in two.** 07's P10 moves 65 modules of `framework/runner/` (26,138 lines: the CLI and its readers, plot, report, the old execution, the machine's), `framework/plot/`, `draw/`, `schema/`, `templates/` and `tools/`, and about 200 old test files, then switches. With the drills and round 63's defects that is twice round 63.
  - (a) **Recommended.** Round 64 as written here (defects, plots, late stages, readers, drills); round 65 the rest of P10 and the switch (ends with both suites green on the new tree); round 66 migration and merge (L4–L9 as answered). Rounds 61–65's autonomy (RQ4 a) covers 66.
  - (b) One round 64 holding all of P10 and the drills.
- **Q2 · A tool must die with its worker** (the review's R1, [P0a](P0_review.md)).
  - (a) **Recommended.** `PR_SET_PDEATHSIG = SIGKILL` in each tool's child before its `exec`, from the worker's loop thread; the emulated Slurm ends a job's whole session, as a cgroup does.
  - (b) The foreman sweeps: it records each tool's process group and kills the groups of a worker that died. A whole foreman killed (as the test does) still leaves them.
- **Q3 · A Slurm run whose foremen are all given up** (the review's R2, [P0b](P0_review.md)).
  - (a) **Recommended.** The overseer fails the foremen's tasks left (cause `slurm`), logs a Failure `slurm.no_foremen`, and the run ends `failed`; a relaunch takes them again.
  - (b) It waits for `runs --jobs N` or a relaunch, saying so in its `.state` and log once a minute.
- **Q4 · `main`'s checkpoint `92783284`** (`draw` unset draws `totality` only; `docs/live/draw-default-totality.md`). 16 fast tests and one slow test still expect every set drawn, so `main`'s plot tests are red, and the plot move (P10c) has no green baseline.
  - (a) **Recommended.** The checkpoint is the behaviour: those tests name their sets with `draw`, as the live doc says a user now does (P0d), on `main`, then merged.
  - (b) You finish the checkpoint yourself first; P10c waits for it.
  - (c) The checkpoint is reverted.
- **Q5 · Three stable pages name renamed commands** (`heimdall watch`, `stop`, `stats`), failing `test_groups` and `test_docs` in both suites. Stable docs change only on your order.
  - (a) **Recommended.** This is that order, for those three names alone (P0d).
  - (b) They wait for round 66's crystallising (L8), and the two tests stay red until then.
- **Q6 · `hpc` does not answer.** `ssh hpc` and `ssh hpc-2` both timed out from this PC on 2026-12-20 at 17:00 (`port 22: Connection timed out`).
  - (a) **Recommended.** The round builds everything else and proves the drills on the emulated Slurm (P7d1), then checks `ssh hpc` once; if it still fails, it stops ⏸ before P7d2 and writes the state, and you say when `hpc` answers (a network or VPN on your side).
  - (b) You run `forge/drills/run.sh hpc` on `hpc` yourself (L3 b), after the round pushes the branch.

**Assumptions** (correct any):
- A21. M2 passed: your "round 63, done" (2026-12-20) is read as M2 seen.
- A22. `stats/` and `documents/` are copied already (V625), so P10c moves painter and plots alone; `palettes.py` and `colormaps.py` are copied (`framework3/runner/`).
- A23. `sync` is an internal stage of the run's end, its own job on Slurm as today's sync job (`[slurm] sync`, `[slurm.sync_job]`).
- A24. The readers' new output says today's lines first, then what the new records add; nothing today's prints is dropped.
- A25. Round 63's note on a tool's lines nearer the view (I-288) stays an idea until the drills show a failure whose cause the staff log did not show.

## Found while planning

Read from the code on 2026-12-20, at `overhaul`'s `b40c0201`, and from round 63's review.

- **F1 · What is left of `runner/`.** 42 of its 107 modules are copied (`COPIED.toml`, 190 entries in all); the 65 left are the CLI (`cli*`, `house*`, `groups`, `complete`, `docs`, `doctor`, `knowledge`), the readers (`runs`, `status`, `look`, `diffcmd`, `rankcmd`, `overlay`, `archive`), plot and report (`plot*`, `plotdoc`, `report*`, `stats_pages`, `statstable`), today's execution (`launch*`, `session*`, `jobqueue`, `watch*`, `events`, `stages`, `post`, `progress`, `measure*`, …) and the machine's (`site`, `workdirs`, `setup`, `shellrc`, `bifrost`).
- **F2 · The new stage command runs `pack` alone** (`core/cli/stage.py:17`, `LATER = ("stats", "plot", "report")`), and `planning.py` skips the plot checks (its docstring), as round 62's Q3 a and round 61's F3 left them.
- **F3 · `hpc` timed out** (Q6).
- **F4 · The old suites at round 63's end:** fast 18 failed, slow 13, each the same on `main` (round 63's Implementation_Issues; the review's counts in its record).
- **F5 · Today's tests use round 63's memory cap** (`systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0`) since a test took the lab PC down twice; P0a's leak (4.6 GB of idle Rivets) was beside it.

## The execution map

| Phase | Steps | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P0 the review's defects, `main`'s tests | P0a tools die with their worker · P0b given-up foremen end the run · P0c a task's logs in the app · P0d `main`'s failing tests | each defect's probe a test, failing first; both old suites green on `main` | Q2–Q5 | S, S, S, M |
| P10 plots, stages, readers | P10c painter and plots · P10s the late stages and plot checks · P10a readers 1 · P10b readers 2 | figures equal `main`'s; the Demo's pages equal `main`'s; each reader says what `main`'s says | P0d | M×4 |
| P7d the drills | P7d1 the script, emulated (P7d2 on `hpc` moved to round 66's last phase) | every drill passes on the emulated Slurm | P0a, P0b | S |
| End | main merged; the suites | the four suites, each alone; no test's process left | all | S |

**Order:** P0a → P0b → P0c → P0d → P10c → P10s → P10a → P10b → P7d1 → End.

## How a step is done

Round 63's rule, held here in full:
- **Where:** code in the worktree `~/Github/Heimdall-3`, branch `overhaul`; the stack loaded by the worktree's `gjallarhorn.sh`. This round's files and design 31 are edited in the main checkout (`~/Github/Heimdall/.plans/`) and committed there by path. P0d's changes are on `main`.
- **Names:** `PY3=~/Himinbjorg/venv3/bin/python`; `CAP="systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0"`; `LIGHT="$CAP taskset -c 0-5 nice -n 10"`; `T3="$LIGHT $PY3 -m pytest -q"`. Run from the worktree's root, once `pgrep -af pytest` is empty.
- **A copied module:** `cp` the file, rewrite its import lines, change nothing else unless its new place forces it; record it in `COPIED.toml` in the same commit (`edited`, `split` as round 62 set them); its tests copied the same way into `tests3/`.
- **New code:** its test first, failing, then the code.
- **Checks:** a step runs its own check. A phase ends with `$T3 tests3` whole, `PYTHONPATH=framework3 ~/Himinbjorg/venv3/bin/lint-imports`, and the old tree untouched but by merges from `main` (`git diff --stat b40c0201 -- framework tests recipes`, read against the merges).
- **After a slow test:** `pgrep -af "forge/scratch/v3/pytest"` finds nothing (P0a); a process left is an Implementation_Issue.
- **Commits:** one concern a commit, staged by path, never `-a` or `-A`, starting `Round 64 <step>:`, ending with the attribution line. Nothing pushed.
- **The live doc:** `docs/live/overhaul.md` and its pages (`overhaul-slurm.md`, `overhaul-app.md`), in the worktree, updated in the commit that changes what they say.
- **After each step:** a line in its phase file's log and in Progress: its commit, its check's count, anything off the plan. A decision made off the plan also goes in [Implementation_Notes](Implementation_Notes.md).
- **Main merged in:** at the round's start if `main` moved, after P0d, and at its end: `git merge main` into `overhaul`; `test_copies` names each copied source that changed, and the change is ported in the merge's commit.

Particular to this round:
- **Equal to `main`.** A moved figure, page or reader's line is compared with `main`'s on the same input, as the old tests compare them. A difference is a finding, never a looser tolerance.
- **Timing.** No test sleeps to wait for a state: it waits on the event, with a timeout of at most 30 s that names what it waited for.

## The stop rule

As round 63's:
- **A check fails outside the step's scope:** an Implementation_Issues entry with its output; the step `blocked`, naming what it blocks; the round goes on.
- **A golden difference** (identity, seed, argv, a refusal, the graph, a copied script's text, a figure): the step and its dependants `blocked`, the first differing key reported. Never fixed by rewriting a golden file.
- **Anything that would need the developer** (a download, a write to the live base or to a work dir, a rebuild, an identity change, a push): `blocked`, never done.
- **A test run that fails or is interrupted:** nothing restored. The state is written here.

## Decision log

| | Decision | Why |
|---|---|---|
| RD1 | Round 64 is defects, plots, late stages, readers, emulated drills; the rest of P10 and the switch are round 65 (Q1 a) | half of P10 is twice a round's size |
| RD2 | A tool dies with its worker by `PR_SET_PDEATHSIG` (Q2 a) | the kernel ends it, whoever killed the worker |
| RD3 | Given-up foremen end a Slurm run `failed` (Q3 a) | a Failure is the staff stopping itself (03) |
| RD4 | `main`'s checkpoint is the behaviour; its tests follow it (Q4 a) | the live doc says so; P10c needs a green baseline |
| RD5 | The drills emulated here; on `hpc` as the whole port's last phase, in round 66 (Q6, your word) | the real cluster tests the finished tree once |

## Not yet specified

- Round 65: documents, reports, offices, schemas, standard and `make` moved (07 P10d); the switch (P10e): `framework3/` → `framework/`, `tests3/` into `tests/`, `runner/` deleted but L1's two modules and L2's `results`; `parallelism` refused.
- Round 66: P12 (the rewrite script, the live docs, G25's plan), the base install, P13; L4–L9.

## Always / Never

- **Always:** a test that fails first; golden green after every step that touches planning; a moved output equal to `main`'s; one writer a file; every number with its method; the app reads files and writes asks, never a socket; go light and memory-capped; at most 5k events.
- **Never:** an identity or seed changed; an app, module program or Rivet plugin rebuilt; the live base or any of Himinbjorg's live files written; a work dir written but scratch copies; `main` pushed, or anything but L3's branch; `tests/reference/` or `tests/golden/` changed; a module of the new tree importing `runner`; a sleep standing for a wait; `git clean -x`; a download but L3's.

## Progress

- 2026-12-20: written, after round 63's review; Q1–Q6 open.
- 2026-12-20: gate answered: Q1–Q5 (a); Q6 your word, the `hpc` drills in round 66's last phase (P7d2 moved there).
- 2026-12-20: started on the developer's order; `main` merged into `overhaul` (`333a8e78`, plan files only; `test_copies` 4 passed).
- P0a done `133957c5`: supervisor 12 passed, emulated Slurm 3 passed, no process left.
- P0b done `be1c22ce`: the probe a test, 149 passed.
- P0c done `9d075ba0`: 41 passed, a new snapshot read.
- P0d done on `main`: fast 5215 passed + 1 fixed (`6e67f699`: P0d's own `draw` carried into an across document), slow 173 passed.
- P10c done `7b5ebed7`: 1341 + 140 passed, lint 3 kept.
- P10s done `773c11c7`: 184 passed; the slow Demo 4 passed, its pages and statistics equal to `main`'s.
- P10a done `9bb655e7`: 7 + 972 passed (1 fixed), two findings fixed on the way.
- P10b done `90afe9bf`: 8 + 36 passed; whole `tests3` 2369 passed, 2 failed (a reproduction's verdicts vary on `main` too: test fixed, 53 passed; a respawn wait under load: 6 passed alone); `tests3 -m slow` 114 passed (with P7d1's drills).
- P7d1 done `28201c54`: the six drills pass on the emulated Slurm (3 fixed: the drill's SQL, the emulation's lost environment).
- End done `c2e2dc63`: `main` merged (`6e139fb9`), its P0d blob ported; old fast 5236 passed, 4 failed (2 docs checks of this round's own lines fixed, 760 passed; 2 pass alone: Implementation_Issues); old slow 173 passed; `tests3` 2369 passed, 2 failed (see P10b); `tests3 -m slow` 114 passed; nothing left running. Stopped for review: Implementation_Notes § State for the next session.

## The ledger

Every item of 07's P7d and P10a–c, of round 63's Postponed and Implementation_Issues, of its review, and of I-270–I-274, each homed.

| Source | Item | Home |
|---|---|---|
| Round 63 review | R1 a tool outlives its killed worker (I-283) · R2 given-up foremen never end the run (I-284) | P0a · P0b |
| Round 63 issues | the checkpoint's plot tests (I-286) · the editor schema (I-270) · stable pages' old names and old slow tests (I-287, I-273) · a task's logs not in the app (I-285) · a tool's lines nearer the view (I-288) | P0d · P0d · P0d · P0c · Postponed |
| Round 63 Postponed | the drills and the probe on `hpc` · `stats`, `plot`, `report`, `sync` as stages · the registry · `peak_rss_mb` · `parallelism` refused | P7d · P10s · round 66 · Postponed · round 65 |
| I-270, I-271, I-273 | `run.schema.json`, four generated pages, 13 slow tests | P0d |
| I-274 | the plot checks before planning · the palettes test that draws through `plot` | P10s · P10c |
| 07 P7d | the drills | P7d1; on `hpc`, round 66's last phase |
| 07 P10a, P10b | the readers | P10a, P10b |
| 07 P10c | painter, plots, stats | P10c (stats copied, A22) |
| 07 P10d, P10e | the rest moved, the switch | round 65 (Q1 a) |
