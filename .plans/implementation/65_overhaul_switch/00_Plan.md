# Round 65 · The rest moved, and the switch (design 31, round 5)

Stage 3, from [design 31](../../design_plans/31_overhaul/00_Plan.md) ([07](../../design_plans/31_overhaul/07_Phases.md) P10d, P10e) and round 64's Q1 (a). It builds on `overhaul` at round 64's end, in the worktree `~/Github/Heimdall-3`:
- round 64's review defects first (its P0, filled at the pickup);
- what of `framework/` round 64 leaves: stats' and documents' tests, `reports/`, `core/offices/`, the whole CLI as one parser tree, `utilities/`, `standard/`, `make/`, `bin/`;
- every old test file accounted for: ported, carried or retired;
- the switch: `framework3/` becomes `framework/`, `tests3/` goes into `tests/`, `runner/` is deleted but L1's two modules and L2's `results`; `parallelism` refused.

**Status: written 2026-12-20 beside round 64; its gate answered 2026-12-21 (Q1–Q4 (a)); picked up and started on the developer's order the same day, after round 64's close.** Re-verified at the pickup (§ Found at the pickup).

Phase files: [P0 round 64's defects](P0_review.md), [P10d the rest moved](P10d_rest.md), [P10e the switch](P10e_switch.md), [the round's end](PM_end.md).

## The gate

**Binding:** round 61's gate (RQ4 a autonomy for the overhaul's rounds, RQ5 a a fresh review before the next round; L1 a rt2yd byte for byte with a two-module `runner/`; L2 a `from runner import results` kept); round 63's L2 a (`parallelism` read with a Notice until the switch, then refused); round 64's gate (Q1 a: this round is P10d–e; Q6: the `hpc` drills are round 66's last phase). From design 31: D1–D7 and the invariants. No identity or seed changes, nothing rebuilt, no work dir written, nothing pushed, `tests/reference/` and `tests/golden/` untouched, light and memory-capped, at most 5k events.

**Answered 2026-12-21:** Q1 (a), Q2 (a), Q3 (a), Q4 (a), each the recommendation. The questions as asked:

- **Q1 · The old tests whose subject is replaced.** Of `tests/`' 207 test files, 24 are copied already; about 37 test today's execution (`session*`, `launch*`, `jobqueue`, `watch*`, `events`, `stages` …) and most of the 24 integration files drive `heimdall run` end to end, which the new staff replace.
  - (a) **Recommended.** A ledger, `tests3/LEDGER.toml` (P10d5; `tests/` after the switch): each old file **ported** (copied, imports rewritten, passing on the new tree), **carried** (named `tests3` cases test the same behaviour), or **retired** (its subject gone, naming the design decision that removed it). A test fails on any old file the ledger misses. The retired files and the behaviours they held are listed in the round's report for your reading.
  - (b) Every old test ported to the new CLI and staff, retiring none.
- **Q2 · The Python after the switch.** The new packages are in `venv3`, not your base; round 66 installs them into the base (L4).
  - (a) **Recommended.** From the switch until round 66's base install, `framework/bin/heimdall` and `bin/run` start `<Himinbjorg>/venv3/bin/python` (it sees the base's packages) and, when it is missing, stop with a line naming `env/overhaul.sh`; the suites run on it. Round 66 removes those lines with the install. `main` is untouched.
  - (b) The base install (L4 a: the dry solve, at most 400 MB) moves to this round, before the switch.
- **Q3 · Stable pages that cite moved code.** 66 stable pages list `framework/runner/…` files in their `code:` front matter (72 files in all); `test_docs` fails on every one at the switch. Stable pages change only on your order.
  - (a) **Recommended.** This is that order, for the `code:` lists alone: a script rewrites each path to its new place (by `COPIED.toml` and P10d's moves), the prose untouched. `docs --drift` then lists the pages whose prose is stale, for round 66's P12b and the crystallise (L8 a).
  - (b) That test is skipped on `overhaul` until round 66, and the pages wait.
- **Q4 · What today's CLI does that the new staff have no ground for yet.** The local queue (`run --queue`, the grand queue) and the machine's run registry are G25's, whose plan is round 66's P12c, built after the merge.
  - (a) **Recommended.** Each such command or flag is refused with a line naming G25's plan; a direct launch while another overseer is live on this machine says so in a Warning (their workers share the cores). P10d3's inventory lists them all for your reading.
  - (b) G25 is planned now and built in round 66 before the merge.

**Execution gate added 2026-12-21, approved by the developer:** run the full pre-switch fast and slow suites. P10e1 may proceed if their only failures are the three path-dependent cases named in Implementation_Notes (Pythia's diagnose and the two Sherpa cases), regardless of which suite runs them; the switch creates their `framework/standard/tools/` paths. The developer authorised diagnosis and fixes after the pickup's failed fast run. Run both full suites again after the switch, with all three named cases required to pass. Any other failure remains subject to the existing stop rule.

**Bootstrap gate added 2026-12-21, approved by the developer:** main uses a flat recipes layout and lacks `env/overhaul.sh`, `env/overhaul_probe.py` and the overhaul requirements file. The ancestry check in Implementation_Notes corrects the earlier claim that these were new main changes: overhaul’s G26 layout and bootstrap commits account for the difference. Retain the two bootstrap scripts only on `overhaul` until round 66, move their requirements to `recipes/overhaul.txt`, and update their paths. Run no install. This preserves Q2's working setup hint while the switched tree still uses `venv3`.

**Iteration gate added 2026-12-21, approved by the developer:** within P10d5, iterate on in-scope failures and rerun checks until its gate passes, preserving failed-run state. Pause for a new scope, identity, live-state or costly-action decision.

**Completion direction added 2026-12-21:** the developer ordered this round carried to its implementation exit, with routine decisions made by the implementer. Priorities, in order: main's plan and approved gates; physics, identities, seeds, live state and protected data; required behaviour and meaningful coverage; small fixes at the cause; phase checks and the three post-switch cases passing; commits by concern with live docs and decisions recorded here. End at the separate-session review handoff, without pushing or merging `overhaul` into `main`. The invariants' protected actions remain outside this order.

**Assumptions** (correct any):
- A26. After the switch, `test_copies` compares each copy's blob with `main`'s (`git rev-parse main:<from>`), so a change landing on `main` is still named for porting until the merge.
- A27. The kept `runner/` holds `__init__.py`, `errors.py`, `formats.py` and `results.py`, each re-exporting its new module (L1 a, L2 a); the shim's other eight modules go, their importers rewritten.
- A28. `launch.sh` calls the moved `core/offices/shell.py` for the image; that module stays standard library only (a test), since the image's Python has none of `venv3`'s packages. The image launch itself is round 66's (L7).
- A29. Work dirs' Makefiles keep including `$(HEIMDALL)/framework/work.mk`: a one-line file that includes `make/work.mk`.
- A30. Round 64's review findings, whatever they are, come first as this round's P0, filled at the pickup.

## Found while planning

Read 2026-12-20 at `overhaul` `99083143`.
- **F1 · Left uncopied of `framework/`:** `runner/` 65 modules (26,166 lines), `plot/` 43, `draw/` 4, `tools/` 34 files, `templates/` 8, `bin/` 4, `rules.mk`, `work.mk`, `heimdallkit.py`. Round 64 takes `plot*`, `cli_plot`, `plotdoc`, `look`, `stats_pages`, `plot/`, `draw/` and the readers (`status`, `runs`, `diffcmd`, `archive`, `site`'s reading). `schemas/` (`schema/`, `presets/`) and `stats/`, `documents/` are copied already.
- **F2 · Their tests are not:** `tests3/` has no `stats/` or `documents/` folder; 17 old test files test them (`test_stats_*`, `test_documents_*`, `test_rankstats`, `test_cube`, …).
- **F3 · Identities.** A tool's identity holds its executable's portable path and sha256 (`tools_argv.py:33-35`), its base cards and table, not its folder's path; only rt2yd's executable is under `{heimdall}` (`framework/bin/rt2yd`, kept). Pythia's `diagnose` and Sherpa's `prepare` name `{heimdall}/framework/tools/…` in argv that no identity or prepare key holds (round 61 F9). So the tool folders' move to `standard/tools/` moves no identity; the golden tests prove it.
- **F4 · `test_docs`' checks bound to the old tree:** `test_the_rank_table_is_the_runners` (the `runner` page's table against `runner`'s ranks) and `test_the_code_a_page_names_exists` (Q3).
- **F5 · Paths outside `framework/`:** `Makefile` (`runner.schema`, `runner.colormaps`, `runner.docs`, `tests/runner/test_imports.py`), `launch.sh:44` (`framework/runner/shellrc.py`), `env/heimdall3`, `pyproject.toml`'s import-linter root packages; your `~/.bashrc` block names `framework/bin/bifrost`, `gjallarhorn.sh` and `launch.sh`, which keep their paths (round 61's A10).

## Found at the pickup

Read 2026-12-21 at `overhaul` `efc49c70` (round 64's close), against F1–F5.
- **F1 corrected.** Round 64 moved more than F1 says: `report*` into `reports/`, `statstable`, `measure`, `measures`, `measure_job`, `stats_pages`, `progress`, `look`, `plot_checks` into `plots/` (V682), `diffcmd`, `archive` into `utilities/`, and seven sources as splits whose rest is still in `runner/`: `cli_house` and `house` (`core/cli/rec.py`, `lib.py`, `utilities/reproduce`), `site` (`utilities/fetched`; `init|send|do` and `retrieve` left), `house_clean` (`core/offices/clean.py`; `runs --clean` left), `house_status` (`core/ui/printers/house.py`, `core/tools/targets.py`), `status` (`core/primitives/textlog.py`), `cluster` (`core/execution/sizing.py`, `slurm.py`). `COPIED.toml` holds 305 sources. Left uncopied of `framework/`: 39 files of `runner/` (the CLI: `cli`, `cli_parse`, `cli_plot`, `cli_runs`, `groups`, `complete`, `bifrost`; today's execution: `configure`, `events`, `job_state`, `jobqueue`, `launch`, `launch_read`, `launch_view`, `point_live`, `post`, `run_phases`, `runs`, `runs_recorder`, `session`, `session_jobs`, `session_queue`, `session_signals`, `stopping`, `watch`, `watch_reducer`, `cluster_watch`; the machine's: `setup`, `shellrc`, `workdirs`, `doctor`; `house_explain`, `house_render`, `docs`, `knowledge` and its page, `overlay`, `rankcmd`, `__init__`), `tools/` (34), `templates/` (8), `bin/` (4), `heimdallkit.py`, `rules.mk`, `work.mk`.
- **F2 corrected.** `tests3/stats/` holds `test_chain.py` alone; `tests3/documents/` none.
- **P10d1 re-cut by F1:** its `statstable`, `measure*` and `report*` moves are done (round 64, V682, V683); it keeps the stats' and documents' tests, `rankcmd` (into `stats/` if its imports allow, else `utilities/rank/`), the report tests, and round 64's 44 postponed plot tests that drive today's CLI (I-296) once P10d3's CLI is in.
- **The splits' rests.** At P10e1 each split source's rest is moved or its behaviour named retired in the ledger; P10d3's inventory lists the commands they carry.
- **F3 holds** (`core/tools/tools_argv.py:33-35`: a portable exe path and its sha256, never a tool folder). **F4, F5 hold** (`launch.sh:44`, `Makefile:71,78,80,82`).
- **Round 64's review defects:** I-290, I-291, P0 (done before this section was written: P0a, P0b's commits came first, a slip of order with no effect on the plan).

## The pickup

Before P0, the implementing session reads round 64's close (Notes, Issues) and its review's defects, writes them into [P0](P0_review.md), and re-checks F1–F5 against `overhaul`'s head: a module round 64 moved or left differently is moved in this plan's lists, in one commit before any code, with a Progress line. A finding that changes a gate answer comes back to the developer as a question, before building.

## The execution map

| Phase | Steps | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P0 round 64's defects | P0a a sharded point's attempts (I-290) · P0b `clean --yes` and a `.partial` (I-291) | each defect's probe a test, failing first | round 64's close | XS, XS |
| P10d the rest moved | P10d1 stats' and documents' tests, `reports/` · P10d2 `core/offices/` · P10d3 the CLI as one tree, `utilities/` · P10d4 `standard/`, `make/`, `bin/` · P10d5 the old tests' ledger | each moved part's tests green on the new tree; golden green | P0 | M, M, M, M, M |
| P10e the switch | P10e1 the move · P10e2 the suites green | the old fast and slow suites green, alone, on the new tree; `docs --drift`'s list written | P10d, Q1–Q4 | M, M |
| End | main merged; the suites | the suite, fast then slow, each alone; no test's process left | all | S |

**Order:** pickup → P0 → P10d1 → P10d2 → P10d3 → P10d4 → P10d5 → P10e1 → P10e2 → End.

## How a step is done

As round 64's (its 00 § How a step is done), held in full here:
- **Where:** code in `~/Github/Heimdall-3` on `overhaul`, the stack loaded by its `gjallarhorn.sh`; this round's files in the main checkout's `.plans/`, committed there by path.
- **Names:** `PY3=~/Himinbjorg/venv3/bin/python`; `CAP="systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0"`; `LIGHT="$CAP taskset -c 0-5 nice -n 10"`; `T3="$LIGHT $PY3 -m pytest -q"`. From the worktree's root, once `pgrep -af pytest` is empty. After the switch `tests3` is `tests`.
- **A moved module:** `git mv` after the switch, `cp` before it; import lines rewritten, nothing else unless its place forces it; recorded in `COPIED.toml` in the same commit; its tests moved the same way.
- **New code:** its test first, failing.
- **Checks:** a step runs its own; a phase ends with the whole new suite, `lint-imports`, and the old tree untouched but by merges (until P10e1).
- **After a slow test:** `pgrep -af "forge/scratch"` finds no test's process.
- **Commits:** one concern each, by path, never `-a`/`-A`, starting `Round 65 <step>:`, ending with the attribution line. Nothing pushed.
- **The live doc:** `docs/live/overhaul.md` and its pages, updated in the commit that changes what they say.
- **After each step:** a line in its phase file's log and in Progress; a decision off the plan also in [Implementation_Notes](Implementation_Notes.md).
- **Main merged in:** at the round's start if `main` moved, before P10e1, and at its end.

## The stop rule

As round 64's: a check failing outside the step's scope is an Implementation_Issues entry and the step `blocked`; a golden difference blocks the step and its dependants, the first differing key reported, never a golden file rewritten; anything needing the developer (a download, a write to the live base or a work dir, a rebuild, an identity change, a push) is `blocked`, never done; a failed or interrupted test run restores nothing.

## Decision log

| | Decision | Why |
|---|---|---|
| RD6 | Written beside round 64, re-verified at its pickup | the developer's word, 2026-12-20; the moves are known now |
| RD7 | Old tests by a ledger: ported, carried or retired (Q1 a) | the old execution's tests have no subject left |
| RD8 | `venv3` is the switched tree's Python until round 66 (Q2 a) | the base install is round 66's |
| RD9 | The stable pages' `code:` lists rewritten at the switch, prose later (Q3 a) | the suite stays green; the prose is P12b's |
| RD10 | What has no ground until G25 is refused, naming it (Q4 a) | G25 is built after the merge |

## Not yet specified

- P0: round 64's review defects (the pickup).
- Which old CLI commands and flags are carried, renamed or refused: P10d3's inventory, from `cli_parse` at the pickup; anything not covered by Q4 comes back as a question.
- Round 66: [its outline](../66_overhaul_merge/00_Plan.md).

## Always / Never

- **Always:** golden green after every step; a moved output equal to `main`'s; every old test file in the ledger; go light and memory-capped.
- **Never:** an identity or seed changed; anything rebuilt; a live file or work dir written; anything pushed; `tests/reference/` or `tests/golden/` changed; a module of the new tree importing the kept `runner/`; `git clean -x`.

## Progress

- 2026-12-22 **Stopped at the developer’s explicit request.** Implementation is committed on overhaul at `63a9abc0`; the code worktree is clean. Final whole fast passed: **5670 passed, 6 skipped, 161 deselected in 2109.32s**. Final whole slow `ps2` was terminated with SIGTERM (exit 143), before a pytest summary; it is **unfinished**, not a passing gate. Only this session’s verified systemd test scope was stopped; the host guard then found **0 pytest/scratch processes**. Logs and scratch are preserved: `/tmp/heimdall-round65-postslow2.log`, `/home/rajnoor/Himinbjorg/forge/scratch/v3/pytest/ps2`. P10e2 and stage 3 remain incomplete; no further implementation or tests were started.

- 2026-12-22 **Final fast green at `63a9abc0`: 5670 passed, 6 skipped, 161 deselected, 24 warnings in 2109.32s (35:09)**. /tmp/heimdall-round65-postfast4.log, scratch pf4; host guard zero and code tree clean afterward. Complete slow ps2 now running alone at that same commit, /tmp/heimdall-round65-postslow2.log. Only slow and final report/commit remain; no further implementation planned.

- 2026-12-22 **Final slow-test correction verified**, `ef532d2a`, then copy metadata `71357135`. Complete ps1 at 35351975: 1 stale generator-summary assertion failed, 160 passed, 5676 deselected, 1567.97s (26:07); actual run was done. Real generator focus now **1 passed/79.59s**, retaining and strengthening the four-page/three-curve acceptance. Copies 4 passed/0.52s, guard zero. Whole fast and then slow will be rerun at the updated final checkpoint; the implementation is not yet complete.

- 2026-12-22 **Post-switch fast green at `35351975`: 5670 passed, 6 skipped, 161 deselected, 24 warnings in 2167.00s (36:06)**. Complete root suite, alone, capped/light; /tmp/heimdall-round65-postfast3.log, scratch pf3. Host guard zero afterward; code worktree clean. Complete slow ps1 now running alone at the same commit, /tmp/heimdall-round65-postslow1.log. Implementation exit still awaits slow and final report.

- 2026-12-22 **P10e2 fixes verified**, through `2a4450cb`: whole pf2 found ten cutover failures (5660 passed, 6 skipped, 35:20), all fixed in three concerns; exact affected focus 37 passed/2:21. Pythia’s named case passes. Production Ruff/protected bytes clean. Complete final fast followed by slow and drift recheck remain mandatory; no post-switch exceptions.

- 2026-12-22 **P10e2 in progress** at `ea904006`, after final main merge `92a24976` and copies 4 passed. Two stale Bash assertions fixed (29 focused passed); early pf1 retained, its third failure signal-induced. Complete post-switch fast pf2 now running alone; complete slow and drift handoff pending. No post-switch exceptions.

- 2026-12-22 **P10e1 done**, `1bdfed1b` after merge `70d9f624`. Canonical focus **1610 passed, 3 skipped in 28.44s**, import contracts 3 kept, production Ruff clean. Generated docs/schema current, inventory/help and protected bytes verified; stable prose unchanged. P10e2 starts with the last main merge and copies check, then complete fast followed by complete slow. All three path-dependent cases must pass; no post-switch exceptions.

- 2026-12-21 **P10d5 done under the approved pre-switch gate.** Complete fast at `18a669fa`: 1 approved Pythia path failure, 4890 passed, 773 skipped, 161 deselected, 2952.98s. Its two subsequent cleanup/waiter fixes have the focused evidence below. Complete slow at `eddfba41`: **2 approved Sherpa path failures, 159 passed, 5667 deselected in 1339.47s (22:19)**; both tool logs name the absent canonical prepare path, all singleton checks pass. `/tmp/heimdall-round65-slow-s3.log`, scratch `s3`; host guard **0 pytest/scratch processes**. `lint-imports`: 3 kept, 0 broken. No protected data or old implementation changed. Proceed to P10e1; both complete post-switch suites must pass at the final code commit, including all three path cases.

- 2026-12-21 P10d5: full slow `s2` at `8e8e4343` finished **4 failed, 157 passed, 5665 deselected in 1409.76s (23:29)**. Two approved Sherpa prepare-path failures, two singleton waiter failures with durable `done` but false `lost`. Fixed `eddfba41`, recorded-state regressions RED then watcher/CLI 264 passed; strengthened accounting boundary RED then watcher 17 passed. Host-visible guard empty after both suite and focus. Full slow `s3` now running alone at `eddfba41`, distinct basetemp and failure log. P10d5 gate and switch still pending.

- 2026-12-21 P10d5: complete fast rerun at `18a669fa`: **1 failed, 4890 passed, 773 skipped, 161 deselected in 2952.98s (49:12)**, `/tmp/heimdall-round65-fast-f3.log`, scratch `v3/pytest/f3`. The sole failure is the approved Pythia diagnose path exception. Host-visible guard after exit found **0 pytest/scratch processes**. The machine was loaded by other main-checkout Pythias during part of the run; their ownership was not established, and the developer cleared them before the suite ended. Full slow now running alone at the same commit, `/tmp/heimdall-round65-slow-s1.log`, distinct scratch `v3/pytest/s1`. P10d5 remains in progress until that gate finishes; no switch.

- 2026-12-21 P10d5 pickup continued: full fast at `85689456` finished **2 failed, 4888 passed, 773 skipped, 161 deselected in 2046.69s (34:06)** (`/tmp/heimdall-round65-fast-gate.log`, scratch `v3/pytest/f2`). Pythia is the approved path exception; submitter retry lost Slurm's reason because the final 200 characters included the long path and hint. Fixed `6e608495`: carry the error message separately; strengthened long-record-path regression RED then all six submitter checks GREEN (1.00s). One mistaken check named a nonexistent extra test file, ran no tests, then corrected. The prior pooled-shard timeout did not recur in this ordinary whole run, but remains a review risk. Copied subprocess launcher coverage fixed `18a669fa`: staff-help regression RED, then 103 passed/1 skipped, refusal/inventory 78 passed; intentional legacy comparisons explicit. Complete fast rerun active at this commit, `/tmp/heimdall-round65-fast-f3.log`, `v3/pytest/f3`; failure-only diagnostics under `v3/diagnostics/fast-f3.log`. P10d5 remains in progress; whole fast rerun, slow gate and switch pending.

- 2026-12-21 pickup: plans only in main, code only in `~/Github/Heimdall-3` (`overhaul`, `884bf1d2`), per the developer. Focused ledger/copies/golden/ports: 559 passed. Full fast `tests3` interrupted after 19 failed, 2093 passed, 3 skipped, 161 deselected (20:40, exit 2); [failure report](P10d5_fast_failures.md). P10d5 remains incomplete; no code commits or switch. Historical pickup state; the developer subsequently approved the gates and continuation above.

- 2026-12-20: written beside round 64, before it is built; Q1–Q4 open.
- 2026-12-21: gate answered, Q1–Q4 (a); round 64 closed (`main` `9943b1c3`); picked up on the developer's order; F1, F2 corrected, P10d1 re-cut (§ Found at the pickup).
- P0a done `f1ffff21`: a sharded point's attempts are its merge's (I-290); `test_readers_a` and `tests3/core/watcher` 23 passed.
- P0b done `b7bba001`: `clean --yes` takes a `.partial` in a point's folder (I-291); `tests3/utilities`, `test_readers_b` 45 passed.
- P10d1 done `90da8d27`: 20 old tests of stats, documents, the report's build and the engine's measure copied; 647 passed, lint 3 kept; `test_report`, `test_rank_cli` and `rankcmd` to P10d3.
- P10d2 done `f3423ecd`: the offices moved; 107 passed, lint 3 kept. A test of it ran once with the user's `HOME` and replaced their rc block; restored on their yes (Implementation_Notes, Notes).
- P10d3 done `a4b6ce92`: the CLI one tree held to today's by its inventory; the old CLI tests and round 64's 41 plot cases on it; 2322 passed, lint 3 kept. V696–V701; two defects found (Implementation_Notes).
- P10d4 done `2ec6ed40`: `standard/tools`, `make/`, `bin/` beside the tree; golden green, rt2yd's converter pinned, a work dir builds through `make/work.mk`; 1310 passed after a test race fixed (I-298). V702.

## The ledger

| Source | Item | Home |
|---|---|---|
| 07 P10d | documents, reports, offices, schemas, standard, `make` | P10d1–P10d4 (`documents/`, `schemas/` copied; their tests P10d1) |
| 07 P10e | the switch; `docs --drift` | P10e1, P10e2 |
| Round 63's L2 a | `parallelism` refused | P10e1 |
| Round 61's L1, L2 | rt2yd's two modules, `runner.results` | P10e1 (A27) |
| 07 P10c | `tests3/stats` | P10d1 (F2) |
| Round 64 | its review's defects | P0 |
| 05 | `core.offices` placed by imports | P10d2 |
| 05 | the probe's `sbatch --test-only` (G6) | done in round 63 (`core/offices/probe.py`) |
