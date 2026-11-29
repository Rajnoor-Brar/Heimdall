# P5: the report stage, compare figures once, sheets after pages

Verified when the `report` stage builds a Run's report from what `plot` and `stats` wrote, and a compare figure is drawn once a job, after every configuration it names has drawn.

## P5.1 The report stage · S
- **Acceptance:**
  - `stages.run_report(ctx)` does what `cli.report_after` did:
    - `report.planned(str(run_folder), [])`, then `report.build`;
    - skipped with its line when a page failed, the drawing was narrowed, or no recipe gives sections;
    - `Outcome(code=1)` when the build raises;
  - it runs outside the drawing's lock, after `plot` and `stats` have released it;
  - `heimdall report AE|AER…` is the report stage alone. `report --stages plot,stats,report` is the three in order;
  - `report._draw_for` calls `plot.draw(...)` (with `fallback=`) and `measure.measure(...)` for what a source has not drawn or measured, as today, into its own cache. It never writes the source's `results/` (the existing assertion in `tests/integration/test_report_draw.py`).
- **Files:** `framework/runner/stages.py`, `framework/runner/cli.py` (`cmd_report`, `draw_document`), `framework/runner/report.py`, `tests/runner/test_report.py`, `tests/runner/test_report_build.py`, `tests/runner/test_stages.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_report.py tests/runner/test_report_build.py tests/runner/test_stages.py`, then the slow `tests/integration/test_report_draw.py` alone.
- **Seam:** `run_stages` with `{"plot", "stats", "report"}` on the fixture Run in a slow test: `reports/<A>/<E>/<R>/report.pdf` exists after it, and `results/` holds no file the report wrote.
- **Blocked by:** P4.2.
- **Log:**
  - Done. `run_report` was already the stage (P3.1 made `report_after` unconditional); `on_document` now holds the drawing lock around plot and stats alone, and builds the report after (`stages._sectioned` is a stage's section).
  - `report --stages` (P3.2's deferred part): the sources other than a recipe resolved by `plot_documents`, their plot/stats stages run, then the report as before. `--list` with `--stages` refused.
  - Check: test_report, test_report_build, test_stages, test_plot: 285 passed. The slow test_report_draw runs at the round's close.

## P5.2 Compare figures once a job; sheets after pages · S
- **Acceptance:**
  - the compare loop leaves `plot._draw_stage` (`plot.py:1913-1933`) for `plot.draw_compares(errand, drawn: dict[str, list], say) -> int`. `drawn` maps each configuration key this job drew to its members. It is called once:
    - by `cli._runs` after the job's last configuration's `run_one`;
    - by `plot`, after its last target;
  - a compare figure whose configurations are not all complete says it waits, as today;
  - a sheet is drawn by the plot stage after its pages, as today, from one call site: `plot._draw_stage`'s loop over `kind == "sheet"` stays and is the plot stage's last step;
  - a sweep of three configurations named by one compare figure draws it once: one `step` event for it, where there are three today.
- **Files:** `framework/runner/plot.py`, `framework/runner/cli.py` (`_runs` at `:1685`, `plot_here`), `framework/runner/stages.py`, `tests/runner/test_plot.py`, `tests/integration/test_plot_stage.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py tests/runner/test_run_sweep.py`, then the slow `tests/integration/test_plot_stage.py` alone.
- **Seam:** a test that runs a scratch sweep of three configurations, each with complete fake points (the existing fixtures of `test_plot.py` for compare figures), counts `draw_compares`' `_draw` calls for one compare figure, and finds 1.
- **Blocked by:** P5.1.
- **Log:**
  - Done. `plot.draw_compares(errand, configuration, plans, say, done, others=None)` (`done`: the job's drawn figures, keyed `<A>/<E>/<name>`); `stages.draw_compares(found, say)` walks a job's documents from the last, each under its lock. Callers: `run_plot` (when `Context.compares`), `draw_run`, `cli._runs` after its last configuration (each `run_one(compares=False)`, the documents re-read by `_drawn_document`), `cli.plot_here` after its last target.
  - **Deviation:** `others=` stays on `plot.draw_compares` for an errand file's compares (the tests' path); a plot document's compares read their members from the other documents, as before.
  - The sheet loop stays the plot stage's last step, untouched.
  - Check: test_plot, test_run_sweep, test_stages, test_snapshot: 272 passed. Seam `test_a_compare_figure_three_configurations_name_is_drawn_once_a_job`. The slow test_plot_stage runs at the close.
