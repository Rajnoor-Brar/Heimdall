# Round 64 · P10 · Plots moved, the late stages, the readers

Design 07 P10a–c, re-cut; round 61's F3 (the plot checks) and round 63's Postponed (A18: `stats`, `plot`, `report`, `sync` as internal stages). Names (`T3` …) are [00_Plan § How a step is done](00_Plan.md#how-a-step-is-done)'s.

What the new tree holds already (read 2026-12-20 at `overhaul` `b40c0201`): `framework3/stats/` (40 modules) and `documents/` (24), copied whole by round 61 (V625); `framework3/runner/` the shim (V626); `painter/`, `plots/`, `reports/`, `utilities/` and `standard/` each an empty package. Of `framework/runner/`'s 107 modules, 42 are copied; the 65 left are the CLI and its readers, plot, report, the old execution and the machine's (`site`, `workdirs`, `setup`, `shellrc`, `bifrost`), 26,138 lines.

### P10c · Painter and plots moved (M)

- **Acceptance:**
  - Today's `framework/runner/plot*.py`, `cli_plot.py` and `plotdoc.py`, `framework/plot/` (`engine/`, `mpl/`, `figures/`, `style/`, `scale.py`, the palette and colormap TOMLs) and `framework/draw/` (`graph`, `pool`, `stamps`) copied by 05's split: `painter/` draws (matplotlib, `engine/`, `mpl/`, `draw/`), `plots/` reads the plot TOML, checks it and lays its pages. Each in `COPIED.toml`, their tests into `tests3/plots/` and `tests3/painter/`. `palettes.py` and `colormaps.py` are copied already (`framework3/runner/`).
  - Each figure the copied tests draw is equal to `main`'s, compared as the old tests compare them (the image tolerance they use, never loosened).
  - `lint-imports`: `painter/` imports no `core.execution` and no `plots/`; `plots/` no `core.execution`.
- **Check:** `$T3 tests3/painter tests3/plots tests3/test_copies.py`; `lint-imports`.
- **Files:** `framework3/painter/`, `framework3/plots/`, `COPIED.toml`, the tests.
- **Seam:** today's plot tests, copied.
- **Blocked by:** P0d (a green baseline for the plot tests on `main`).
- **Log:** 2026-12-20 done, `7b5ebed7`. `tests3/painter tests3/plots tests3/stats test_palettes test_copies` 1341 passed, then the 34 that failed fixed and rerun: 140 passed (`test_views`, `test_plot_inputs`, `test_plot_stage`); 101 skipped are the slow-marked, run at the End. `lint-imports` 3 kept. Each figure is compared as the copied tests compare it, no tolerance touched. Off the plan: 05's placement bent to the ranks, `look_of(layout_of=)`, `cli_plot` and the 44 tests that drive today's CLI to round 65, a drawing's logs keep `logs/plot/`, a string `Call("runner.measure_job")` the rewrite missed, which left every set unmeasured until fixed (Implementation_Notes, Postponed).

### P10s · `stats`, `plot`, `report` and `sync` as internal stages; the plot checks (M)

- **Acceptance:**
  - `heimdall stage stats|plot|report|sync <AER> --attempt N` runs today's stage (`stages.run_stats`, `run_plot`, `run_report`; `sync` as today's sync job) over the Run's products, its progress through `HEIMDALL_STATUS_FD`; `core/cli/stage.py`'s `LATER` is empty and its refusal goes.
  - The graph (`core/tools/graph.py`) adds them as today's `DEFAULT` stages say (`report` only when asked, `--stages`), each a run-level task after `combine` and `post`, `place` as design 01 says (`overseer` direct; on Slurm a stage foreman by `[slurm.finish]`, `sync` by `[slurm] sync`).
  - The plot checks made before planning (`plot_checks.validate`, `check_texts`, `check_plot_from`, `check_figures`) are called by `run` before `planning.build_plans`, as `session_plan.build_plans` calls them; `planning.py`'s docstring loses its exception.
  - `test_plans` (golden) green: no identity, seed or argv moves.
  - End to end: `env/heimdall3 run Demo/jets single -D errand.events=2000 --wait` ends `done` with today's pages written, equal to `main`'s run of the same (`tests3/products.py` extended to pages and the stats table).
- **Check:** `$T3 tests3/core/cli/test_stage.py tests3/core/tools tests3/golden`; `$T3 -m slow tests3/integration/test_direct_demo.py`.
- **Files:** `framework3/core/cli/stage.py`, `core/tools/graph.py`, `core/tools/planning.py`, `core/cli/run.py`, the tests.
- **Seam:** planning (golden); the Demo end to end.
- **Blocked by:** P10c.
- **Log:** 2026-12-20 done, `773c11c7`. `tests3/core/cli/test_stage.py test_entry.py test_plan.py tests3/core/tools tests3/golden test_copies test_isolation` 184 passed (the launch test's Run ran `stats` and `plot` tasks to `done`); `-m slow tests3/integration/test_direct_demo.py` 4 passed, the Demo's pages and statistics equal to `main`'s. `lint-imports` 3 kept. Off the plan: the checks handed in as `checks`, `late.py` copied, the lock's holder by pid and Run, `sync` refused until round 66, `--plan`'s plot line, the reports modules moved now (a rank above plots), and a finding: a stats stamp hashes the code's text (Implementation_Notes).

### P10a · Reading a Run, part 1 (M)

- **Acceptance:**
  - `env/heimdall3 status`, `show`, `log` and `run --why` read the new records (`records/<AER>/configs/`, `live/work.db` or its last published copy, `logs/attempts.jsonl` and `logs/<attempt>/`, through `core.logging.read` and the catalogue). `runs` lists Runs as P9c's scan finds them (A17), with `--5/--10/--week` as today.
  - Each one's output on P10s' Demo Run says what `main`'s says on the same study, line for line where the facts are the same (one test a command); where the new records hold more (a task's tries and requeues, a foreman's), it is added after today's lines.
  - Today's printers copied into `core/ui/printers/` (`COPIED.toml`), their record readers replaced.
- **Check:** `$T3 tests3/core/cli/test_readers_a.py`.
- **Files:** `framework3/core/cli/`, `framework3/core/ui/printers/`, `COPIED.toml`, the tests.
- **Seam:** the commands as subprocesses on a recorded Run (a fixture written by the staff in a test, then kept).
- **Blocked by:** P10s.
- **Log:** 2026-12-20 done, `442f1257` (the overseer writes points.json), `a704412b` (σ in the outcome), `9bb655e7` (the readers). `tests3/core/cli/test_readers_a.py` 7 passed: `show` (Run, point), `status`, `log` (point, Run), `run --why` and `runs --5/--week`, each against `main`'s on the same study; `tests3/core tests3/golden test_copies test_isolation` 972 passed and 1 failed (the watcher's no-arithmetic rule on a name, `ended`), fixed and rerun: 1 passed. `lint-imports` 3 kept. Off the plan: two findings fixed (points.json never written, σ never carried), the readers' shape (Implementation_Notes).

### P10b · Reading a Run, part 2 (M)

- **Acceptance:**
  - `u-rec` (compare, mark, reproduce, clean), the `results` API (`framework3/runner/results.py` and its new module), `u-lib` and `archive`, and `site`/`retrieve`/`unify`'s reading of a fetched Run, each on the new records, tested as P10a's.
  - `from runner import results` keeps working through the shim (L2 a).
- **Check:** `$T3 tests3/core/cli/test_readers_b.py tests3/utilities`.
- **Files:** `framework3/core/primitives/results.py`, `framework3/utilities/`, `framework3/core/cli/`, `COPIED.toml`, the tests.
- **Seam:** as P10a's.
- **Blocked by:** P10a.
- **Log:** 2026-12-20 done, `90afe9bf`. `tests3/core/cli/test_readers_b.py` 8 passed: `u-rec mark`, `diff`, `clean --plan`, `u-lib list` and `verify` say `main`'s lines on `main`'s Runs; `results` (`from runner import results`) reads as `main`'s; `reproduce` compares the products `main` compares; a fetched Run is shown in place and unified; an archive reinstated in another work dir is shown and listed as before. `tests3/utilities` 36 passed (today's `test_diff`, `test_archive` and `test_house`'s clean, results and reproduce cases, over the new records). Whole `tests3`: 2369 passed, 2 failed: `reproduce` (its verdicts vary, on `main` too: the test compares what is stable, then 53 passed) and `test_foreman`'s respawn (a 30 s wait under load; 6 passed alone): Implementation_Issues. `lint-imports` 3 kept. Off the plan: `results` stays in `core/tools`; four rules the new records change; `retrieve` and `site` wait for the offices (Implementation_Notes).

**Phase end:** `$T3 tests3` whole (with `-m slow` once, alone); `lint-imports`; the old tree untouched but by merges.
