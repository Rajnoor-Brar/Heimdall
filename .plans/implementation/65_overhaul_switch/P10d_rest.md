# Round 65 · P10d · The rest moved

Design 07 P10d, re-cut by what round 64 leaves (00 F1, F2). Names are 00 § How a step is done's. Each step: today's module copied by design 05's table (§ Where today's modules go), recorded in `COPIED.toml`, its tests copied into `tests3/` along the tree, the old tree untouched.

### P10d1 · Stats' and documents' tests; `reports/` (M)

- **Acceptance:**
  - The old tests of `stats/` and `documents/` (F2: `test_stats_*`, `test_stat_*`, `test_rankstats`, `test_cube`, `test_analyses*`, `test_chain`, `test_documents_*`, …) copied into `tests3/stats/` and `tests3/documents/`, green on the copies round 61 made.
  - `statstable`, `rankcmd`, `measure`, `measure_job`, `measures` into `stats/`; `report`, `report_fill`, `report_plan`, `report_sources` into `reports/`, with their tests (`test_report*`, `test_rank_cli`, `test_ranking_settings`, `test_stats_stage` …). `measures` is not `core/execution/measures.py` (round 62's): the copy is renamed if they clash, recorded.
  - A report and a stats table drawn by the copies equal `main`'s on the old tests' fixtures.
  - `lint-imports`: `stats/` imports `core.primitives` only (05 § Import ranks); `reports/` nothing above rank 6.
- **Check:** `$T3 tests3/stats tests3/documents tests3/reports tests3/test_copies.py`; `lint-imports`.
- **Files:** `framework3/stats/`, `framework3/reports/`, `COPIED.toml`, the tests.
- **Seam:** the old tests, copied.
- **Blocked by:** P0.
- **Log:** 2026-12-21 done, `90da8d27`. Re-cut at the pickup (00 § Found at the pickup): `statstable`, `measure*` and `report*` were moved by round 64. 20 old test files copied by `copy65.py` (round 64's copier made general: a split source's names go to the copy that defines each, `import runner.x` and `"runner.x"` strings mapped): 12 into `tests3/stats/`, 6 and `documents_fixture.py` into `tests3/documents/`, `test_report_build` into `tests3/reports/`, `test_measure` into `tests3/painter/` (it tests the engine's measure, beside `paint_goldens`). Three tests named today's paths and were moved to the new tree's (`framework3/plots`, `painter/draw`, `schemas`; a point's cards in `points/<p>/`, G14 a). `$T3 tests3/stats tests3/documents tests3/reports tests3/painter/test_measure.py tests3/test_copies.py` 647 passed, 4 skipped; `lint-imports` 3 kept. `test_report` and `test_rank_cli` drive today's CLI (`cli_parse`, `cli_plot`, `rankcmd`): P10d3, with `rankcmd` and round 64's 44 (I-296).

### P10d2 · `core/offices/` (M)

- **Acceptance:**
  - `site`, `workdirs`, `setup`, `house`, `house_clean`, `house_explain`, `house_render`, `house_status`, `doctor` into `core/offices/`, each placed by its imports (05: a module importing the runs listing, the cluster or plots goes to the rank its imports allow, recorded); `shellrc` to `core/offices/shell.py`, standard library only, held by a test that imports it in `python3 -I` with no path but its own (A28).
  - Tool folders are found in the same order: work dir, Himinbjorg, Heimdall (V125); a test names a tool in each.
  - Each command's output on its old tests' fixtures equals `main`'s.
- **Check:** `$T3 tests3/core/offices tests3/test_copies.py`; `lint-imports`.
- **Files:** `framework3/core/offices/`, `COPIED.toml`, the tests (`test_site`, `test_sites`, `test_workdirs`, `test_workdir_repo`, `test_setup`, `test_doctor`, `test_shellrc`, `test_roots`, `test_shadow_root`, `test_why`, …).
- **Seam:** the old tests, copied.
- **Blocked by:** P10d1.
- **Log:** 2026-12-21 done, `f3423ecd`. Into `core/offices/`: `site` (split: without `utilities/fetched`'s part and `run --on`'s registry entries), `workdirs`, `setup`, `doctor`, `shellrc` as `shell.py`, `house`'s config listing as `configs.py`; `house_render` as `core/primitives/render.py`; `framework/templates/` as `standard/templates/` (pulled from P10d4: `setup` reads it). Five old tests copied (`test_workdir_repo`, `test_shellrc`, `test_roots`, and the copier's two path fixes), `test_shell_stdlib.py` new (A28). `$T3 tests3/core/offices tests3/core/cli tests3/utilities tests3/test_copies.py tests3/test_isolation.py` 107 passed; `lint-imports` 3 kept. Off the plan: `house_explain` with `knowledge` in P10d3; the tool-search order (V125) is `core.tools`' already, tested there; six old tests wait for P10d3, two for the ledger; the rc block incident (Implementation_Notes, Implementation_Issues).

### P10d3 · The CLI as one tree; `utilities/` (M)

- **Acceptance:**
  - `cli`, `cli_parse`, `cli_runs`, `cli_house`, `groups` into `core/cli/` as one parser tree beside round 62–64's commands; `complete` into `core/ui/completion.py`; `bifrost` into `core/cli/bifrost.py`. `env/heimdall3 help` lists every command `main`'s `heimdall help` lists, or the inventory says why not.
  - **The inventory** (`core/cli/INVENTORY.toml`, written first, from `cli_parse` at the pickup): every command and flag of today's CLI, each `carried`, `renamed` (its new spelling, refused with it as design 30 refused old names) or `refused` (its reason: G25's plan for the queue and the registry, Q4 a). A test fails on a command or flag the inventory misses. One not settled by Q4 comes back as a question before this step's code.
  - `overlay`, `diffcmd` (if round 64 left it), `docs`, `knowledge` (with `knowledge_site.html`) into `utilities/<name>/`.
  - A direct launch while another overseer is live on this machine writes a Warning naming it (Q4 a).
  - The old CLI tests (`test_cli_errors`, `test_groups`, `test_complete`, `test_flags`, `test_bifrost`, `test_docs`' CLI parts, …) copied and green.
- **Check:** `$T3 tests3/core/cli tests3/core/ui tests3/utilities tests3/test_copies.py`; `lint-imports`.
- **Files:** `framework3/core/cli/`, `framework3/core/ui/completion.py`, `framework3/utilities/`, `COPIED.toml`, the tests.
- **Seam:** the commands as subprocesses of `env/heimdall3`.
- **Blocked by:** P10d2.
- **Log:** 2026-12-21 done, `a0b31009`, `acce087a`, `40037ff3`, `a4b6ce92`. The inventory first (`INVENTORY.toml`, 48 tables, 200 flags walked from `cli_parse.parser()`; V696), then one tree (`parse.adopt`), `commands.py`, `drawing.py`, `knowledge`, `overlay`, `rank` (V699); `run` carries the mark and today's flags (V698), goes to Slurm on a login node (V700), and names a direct Run live beside it (V701). Off the plan: `docs` and `complete` stay in `core/cli/` (they read the tree; the layers), errors before anything runs exit 2 as today. Copied: `test_cli_errors`, `test_groups`, `test_complete`, `test_flags`, `test_bifrost`, `test_one_cli`, `test_why`, the offices' `test_site`, `test_workdirs`, `test_setup`, `test_doctor`, `test_report`, `test_rank_cli`, `test_context`; round 64's 41 plot cases ported (I-296). Two defects found by them (Implementation_Notes). `$T3 tests3/core/cli tests3/core/ui tests3/core/offices tests3/utilities tests3/reports tests3/painter tests3/plots tests3/stats tests3/test_copies.py` 2322 passed, 105 skipped; after the last commit `tests3/core/logging tests3/core/cli` and the initiator's 358 passed; `lint-imports` 3 kept; `test_docs` 768. Removed, for P10d5's ledger: `test_groups::test_again_reads_a_stored_stats_job_in_either_form`, `test_complete::test_runs_complete_by_id_and_by_pid_and_never_prune_the_registry`, `test_complete::test_the_run_states_complete_after_the_last_comma_too`, `test_flags`' `queued_to` and `priority` preference cases, `test_plot::test_the_lock_names_a_live_runs_number`, `test_shards_views::test_status_the_registry_counts_shards_apart_from_points` (G25); `test_one_cli::test_run_s_help_says_a_sweep_is_a_queue_on_a_terminal_and_one_process_without` (I-297); `test_draw_stamps`' `run` case (V697).

### P10d4 · `standard/`, `make/`, `bin/` (M)

- **Acceptance:**
  - `framework/tools/<tool>/` into `standard/tools/`, `framework/templates/` into `standard/templates/`; Pythia's `diagnose` and Sherpa's `prepare` argv name their new paths (F3). The tool search's Heimdall root is `standard/tools/`.
  - `rules.mk`, `work.mk` into `make/`; after the switch a one-line `framework/work.mk` includes `make/work.mk` (A29); a work dir from `standard/templates/work/` builds its C++ plugin with the copied rules (`tests/cxx`' case, on scratch).
  - `bin/heimdall` and `bin/run` written for the new tree (`core.cli`), on `venv3` (Q2 a), ready for the switch; `bin/rt2yd` and `heimdallkit.py` untouched.
  - The identity golden and the plan recorder green: no identity, seed or argv moves but the two `prepare`/`diagnose` paths (F3).
- **Check:** `$T3 tests3/golden tests3/core/tools`; the C++ build case.
- **Files:** `framework3/standard/`, `framework3/make/`, `framework3/bin/` (or the switch's), `COPIED.toml`.
- **Seam:** the golden; a work dir's build.
- **Blocked by:** P10d3.
- **Log:** 2026-12-21 done, `2ec6ed40` (and `689b51ad`, a test's race). `framework/tools/` → `standard/tools/` (34 files), `rules.mk`, `work.mk` → `make/`, `bin/rt2yd` byte for byte, 37 COPIED entries, five `edited`; `bin/heimdall`, `run`, `bifrost` written on venv3; the tool search and the markers on `paths.tree()` (V702). F3 held: the identity golden and the plan recorder green, and rt2yd's converter digest pinned by a new test, since the golden has no rt2yd point. The C++ case is `tests3/make/test_work_build.py`: a scratch work dir builds through `make/work.mk` directly and through a one-line wrapper. Its first draft linked every library (no `// requires:`) and failed on Delphes' and siscone's `local_ranlux_state`; it now uses `// requires: none`. `$T3 tests3/golden tests3/core tests3/utilities tests3/make tests3/test_copies.py` gave 1 failed, 1310 passed, 1 skipped. The failure was `test_foreman`'s overseer signalled mid-publish (I-298); it passed 5 times alone, the race is fixed, and the file then gave 6 passed. `lint-imports` 3 kept; ruff clean on the step's files; `test_docs` 768.

### P10d5 · The old tests' ledger (M)

- **Acceptance:**
  - `tests3/LEDGER.toml` (Q1 a): each of `tests/`' test files `ported` (its copy's path), `carried` (the `tests3` tests that hold its cases, by node id) or `retired` (the design decision that removed its subject: 01–06's section or a V number), with one line of what it held.
  - A test fails on an old file not in the ledger, on a `ported` path or `carried` node id that does not exist.
  - Every old file of today's execution (`test_run_phases`, `test_launch_*`, `test_slurm_*`, `test_progress`, `test_execute_prelim`, the 24 integration files …) read case by case: a case whose behaviour the new staff keep and no `tests3` test holds is written as a new `tests3` test here.
- **Check:** `$T3 tests3/test_ledger.py`; then `$T3 tests3` whole and `-m slow` once.
- **Files:** `tests3/LEDGER.toml`, `tests3/test_ledger.py`, new tests.
- **Seam:** the ledger's test.
- **Blocked by:** P10d4.
- **Log:** 2026-12-21, in progress (uncommitted in the worktree; state for a next session). Batch A copied (47 files) and fixed; five defects the ports found, fixed: a set serial's overwrites and the stage refusals went unchecked by the new `run` (`planning.refusals`); `heimdall plot <AER>` read `config/` where the staff write `configs/` (`commands`, `drawing`, `plot_checks`); a Run of points and post without stats, plot or report wrote no plot document and said nothing (a `document` task, stage `plot`, and the launch's line); failed shards a quorum covered failed the Run (the overseer's verdict); a failed tool's message lost its reason and `[diagnose]` was never called (`point.ended`, the worker's `_group`), and `attempts` lost the message (`watcher/record`). `runs` says a Run's mark from its record. `quorum.unwanted`, `SPARE_POLL`, `SPARE` removed (dead). `tests3/test_ledger.py` and `LEDGER.toml` (source commit `6e139fb9`): the whole-file retirements written (design 31 · 01–06, G25, round 66); 13 `_run` copies of earlier copies' left-out cases (`recase.py`), 23 integration files and 10 runner files copied, not yet run; `support.heimdall` is the new tree's. Left: run and fix each new copy, the ledger's rest (integration, `test_cluster`, `test_attempts` …), the whole suite, `-m slow`, commits. For P10e1: `utilities/reproduce` runs `framework/bin/run`; `test_shadow_root` names `v3`; `test_docs` skips while `framework3/` exists.

- **Pickup after the interrupted fast check:** the developer authorised fixes and the three named path-dependent exceptions regardless of suite (00's execution gate). Completion: `d8833ac3`, 25 passed. UI: `c7399bce`, 27 passed, saved snapshots unchanged; the blank-line monochrome regression failed first, then passed, and snapshot comparisons now fix colour mode and ignore only generated SVG namespaces. [Full evidence](P10d5_fast_failures.md). Full pre-switch suites and the remaining ports' commits still pending.

- **Pickup continued:** ports committed through `85689456`; shared harness `9e47b4cd`, seed snapshot reuse `933d89c9`, record estimates `bd464824`, library modes `1d5edf50`. Interrupted-publish cleanup `62909ea7`, regression failed first; 28-check focus passed. The old import file's non-rank guards are ported rather than retired wholesale. Seven real seed/library/cost cases passed (68.71s); ledger/copies/golden/affected ports/import guards/UI 595 passed (143.41s). All pending Python ports passed Ruff at 3.12; adapted test copies carry `edited = true`. The ordinary full fast rerun is active at `85689456`; no switch yet. The pooled-shard timeout remains an intermittent finding, with ten traced repetitions passing; see Implementation_Issues.

**Phase end:** `$T3 tests3` whole, `-m slow` once, alone; `lint-imports`; the old tree untouched but by merges.

- **Continuation:** full fast at `85689456`: 2 failed, 4888 passed, 773 skipped, 161 deselected, 34:06. Approved Pythia path failure and a proven long-path truncation of Slurm submission reasons; fixed `6e608495`, long-path regression RED then all six submitter cases GREEN. Legacy-launcher coverage regression RED; retargeting in progress.

- **Complete fast continuation:** at `18a669fa`, 1 failed (approved Pythia diagnose path only), 4890 passed, 773 skipped, 161 deselected, 2952.98s. Post-exit host guard: 0 pytest/scratch processes. Complete slow started alone at the same commit, distinct basetemp `s1`; no cutover yet. The subprocess retargeting is committed, not pending.

- **Slow continuation:** `s1` interrupted after its new snapshot-temp failure (1 failed, 5 passed, 377.21s). Fixed `8e8e4343`, deterministic regression RED then 20 overseer/snapshot checks GREEN; scratch retained, guard empty. Complete slow `s2` restarted alone at the fix commit.

- **Complete slow `s2`:** 4 failed, 157 passed, 5665 deselected, 1409.76s: two approved Sherpa paths, two singleton cases sharing a false-lost waiter. Fixed `eddfba41`, regressions RED, watcher/CLI 264 passed; strengthened boundary RED then watcher 17 passed. Host guard empty; full slow `s3` restarted alone at the fix commit.

- **P10d5 complete, 2026-12-21.** Full slow at `eddfba41`: 2 failed (only the approved Sherpa missing prepare path), 159 passed, 5667 deselected, 1339.47s. Complete fast at `18a669fa` had only the approved Pythia path failure (4890 passed); focused checks cover subsequent fixes. Both singleton cases pass. Both Sherpa tool logs confirm missing canonical prepare.py. Host guard 0; import contracts 3 kept. Prior in-progress/uncommitted logs are historical pickup states. P10e1 may proceed under 00’s approved gate; final fast/slow must be entirely green.
