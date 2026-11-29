# P2: plot never measures

Verified when:
- a plot stage writes nothing under `statistics/`;
- the stats stage measures what the plot stage drew, its numbers byte for byte as before;
- `heimdall stats AE|AER…` is a command.

## P2.1 `measure.py`, and the plot stage without numbers · M
- **Acceptance:**
  - the statistics code leaves `plot.py` for new `framework/runner/measure.py` (rank 4): `own_stats`, `measures_nothing`, `NOTHING_MEASURED`, `_tables`, `_summary_work`, `STATS_PAGE_KEYS`, `measured`, `measure`, `_measure` and `_metric_figures` (`plot.py:1849-1862`, `2108-2272`). `plot` does not import `measure`;
  - `plot._draw_stage` loses its three branches on `stats` (`plot.py:1903-1911`) and its `stats` and `force` parameters. `_draw(..., table=…)` is called with `table=False`. `plot.draw`'s signature loses `stats` and `force`;
  - `stages.run_plot` draws, and `stages.run_stats` calls `measure.measure(errand, configuration, plans, say, picked=…, force=ctx.force)`;
  - the plot-then-stats pair costs one more Paint pass (`--ranges-only`). Its time on the fixture Run is said in the log, before and after, from the `plot` and `stats` steps' own timings in `run.jsonl`;
  - **the numbers do not move:** on the fixture work dir, `statistics/*/statistics.csv` and `statistics.json` after `run --stages plot,stats` are byte for byte as `plot` wrote them before this step. The page images are too: the sha256 of every file under `plots/`.
- **Files:** `framework/runner/plot.py`, new `framework/runner/measure.py`, `framework/runner/__init__.py`, `framework/runner/stages.py`, `framework/runner/cli.py` (`draw_document`, `cmd_stats`), `framework/runner/report.py` (its `plotting.measure` calls, `:2339-2340`, become `measure.measure`), and the tests that patch a moved name (`grep -rln "plot\.\(measure\|_tables\|_measure\|_metric_figures\|measured\|own_stats\|measures_nothing\)" tests/`).
- **Check:**
  - `grep -n "def measure\|def _tables\|def _metric_figures\|table=True" framework/runner/plot.py` prints nothing;
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py tests/runner/test_statstable.py tests/runner/test_report.py tests/runner/test_stages.py tests/runner/test_imports.py`, then `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow tests/integration/test_plot_stage.py tests/integration/test_heimdall_plot.py tests/integration/test_report_draw.py` alone;
  - the byte comparison: a script under `forge/scratch/04/` hashes `results/` of the fixture Run before (at the round's start commit, in a `git worktree`) and after, and prints `0 differ`.
- **Seam:** `tests/integration/test_plot_stage.py`, which draws the fixture Run. Its assertion that statistics appear after a plot stage becomes: after `plot` alone, no `statistics/`; after `plot` then `stats`, the same files as before.
- **Blocked by:** P1.2.
- **Log:**
  - 2026-11-28: `measure.py` (rank 4) holds the statistics pass, moved whole from `plot.py`; `plot` does not import
    it. `plot.draw` and `_draw` lose `stats`, `force` and `table`, and the plot stage no longer draws the metric
    figures (they are statistics' outputs). `stages.on_document` runs a plot document's stages of a set of names under
    its drawing lock, each a progress section: `plotting`, `measuring` (a new registry word, coloured as plotting),
    `reporting`. `run_plot`, `run_stats` and `run_report` are adapters; the Run's document is written once a job
    (`Context.document`). `run`'s default stages are `DEFAULT`, and `[plot] make_report` adds `report` until P3.1
    deletes the key. `heimdall plot` runs plot and stats (not with `--no-stats`) and the report.
  - **Found:** `plots/index.html` links a set's statistics only if `summary.html` exists when it is written, so with
    stats after plot the link went. The stats stage now rewrites that index once it has measured.
  - **The byte check:** a throwaway test (`forge/scratch/04/test_zz_bytes.py`, copied in and out) drew and measured the
    fixture Run in a worktree at 833e99a (before this step) and in this tree, and hashed `statistics/` and `plots/`:
    89 files each, **0 differ**. Test time 20.29 s before and 20.65 s after, the extra Paint pass included.
  - The pause verdicts name `stats` among the stages a pause leaves (`not run: plot, stats`): six expected strings in
    `test_pause.py`. The slow tests that used `draw_run` to draw and measure have a helper of their own (`staged`, and
    `painted` in `test_plot_stage.py`). `test_detached_runs.py`'s errand was still v2, which round 03's slow suite
    would have found: it is v3 now. New seam: `test_the_plot_stage_measures_nothing_and_the_stats_stage_touches_no_page`.
  - Check: the fast files of the step, 1022 passed; `test_plot_stage.py` and `test_heimdall_plot.py` 64 and the slow
    `test_report_draw.py` and `test_detached_runs.py` 18 passed after the fixes.

## P2.2 `heimdall stats` · S
- **Acceptance:**
  - `heimdall stats AE|AER… [--sets S] [--restat] [--plan] [--detach]`. Each is an AER, or an AE meaning each of its Runs (G3). It runs the stats stage on each Run's document and draws nothing;
  - `--plan` says each set's pages and whether its stamp is unchanged ("kept" or "measured");
  - `--detach` makes it a job, as `plot --detach` does (`plot_job`, `plot_worker`), with `stats` as the job's kind in `runs`;
  - `plot --stats-only` is gone (P3.2 removes the flag; this step re-points `cmd_stats`'s caller);
  - `heimdall stats --help` shows one positional form.
- **Files:** `framework/runner/cli.py` (the parser, `cmd_stats` at `:2478`, `plot_targets`' `--stats-only` branch at `:2231-2238`), `framework/runner/complete.py`, `docs/reference/commands.md` (regenerated), new tests in `tests/runner/test_stages.py`, and `tests/runner/test_plot.py` (its `--stats-only` tests rewritten onto `stats`).
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_stages.py tests/runner/test_plot.py tests/runner/test_complete.py tests/runner/test_docs.py`.
- **Seam:** `cli.parse(["stats", "Demo/jets/01_pdf"])` (any AER string: parsing reads no folder) dispatches to `cmd_stats` with that target. On the fixture Run (slow test), `stats` writes `statistics/` and touches no file under `plots/`.
- **Blocked by:** P2.1.
- **Log:**
  - 2026-11-28: `heimdall stats AE|AER… [--sets] [--restat] [--plan] [--detach]`. Its targets come from
    `cli.plot_documents`, the one resolver P4.1 names, written now so that `stats` never takes a CONFIG: an AER, an AE
    (each Run, in serial order: the union of results/<A>/<E>/*/plot.toml and the records with a snapshot), `<A>/<E>/across`,
    or a folder. `--plan` is `measure.plan_lines`: each set, kept (its stamp newer than the document and the complete
    points' YODA files) or measured; it builds no page and runs no Paint, so it says less than the measuring's own full
    stamp, and its docstring says so. A job of `stats` has kind `stats` and stage `measuring`; `RunEntry.drawing` (kind
    in `runs.DRAWINGS`) replaces the seven `kind == "plot"` tests, so a stats job is a drawing wherever a plot job was.
    `plot --stats-only` calls `stats_here` with `force` until P3.2 removes the flag.
  - Tests: `test_stages.py` has the parse seam and the resolver's forms and refusals; the slow `--stats-only` test is
    `test_heimdall_stats_measures_a_runs_document` (plan, measure, plan kept, measure kept); round 03's two tests that
    `stats` is no command now say it is one. 8, 46 and 2 passed; test_docs after regenerating.
