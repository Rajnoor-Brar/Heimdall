# Phase 4 · Steps and their events

Verified when: from recorded events, `LiveView` shows a stage as a section with a row a step, and `PlainView` a block a stage when it ends; Paint's pages are counted while a batch runs; the report counts figures and then its passes.

### Step 4.1 · `Reporter`, the `step` event, the reducer (M)
- **Acceptance:**
  - R1–R4 and R8. Every `say` the plot stage is handed becomes a `Reporter`, whose `say` keeps today's lines: `plot.draw`, `plot.measure`, `_draw`, `_tables`, `_metric_figures`, the mpl loop, `statstable.write_set` (`grep -n "say(" framework/runner/plot.py framework/runner/statstable.py`).
  - A first test shows that today's `State.apply` returns `[]` for an unknown `k`.
  - Plain lines are byte for byte today's, but for the labels Functional §4 names (`plot (root): …`, `stats: …`).
- **Files:** new `framework/runner/progress.py`; `framework/runner/plot.py`, `statstable.py`, `events.py` (docstring), `watch.py` (`State.apply` `:152`), `runner/__init__.py` (`RANKS`); `cli.py` where `draw_run` and `cmd_plot` build the reporter; `tests/runner/test_live.py`, `test_plot_logs.py`, `test_plot.py`, `test_imports.py`.
- **Test seam:** a list of events fed to `State.apply`, then `LiveView._rows` and `PlainView` read; `plot.draw` with Paint stubbed (its real signature) for the plain lines.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_live.py tests/runner/test_plot_logs.py tests/runner/test_plot.py tests/runner/test_imports.py`
- **Blocked by:** 0.1.

### Step 4.2 · Paint read line by line (S)
- **Acceptance:** R5–R7. `count` events arrive while a three-page batch runs (their times are before the process's end). Outcomes and failure logs are as today. A page that writes 1 MB to stderr does not block.
- **Files:** `framework/runner/plot.py` (`_paint` `:1589-1625`); `src/Apps/Paint/` only by R7.
- **Test seam:** a real Paint on three fixture pages, the events recorded with their times.
- **Check:** alone: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_paint.py`
- **Blocked by:** 4.1.

### Step 4.3 · The report's and mpl's counts (S)
- **Acceptance:** `report` counts figures as they are placed, then `pass 1 of 2`, `pass 2 of 2` around pdflatex, in the `reporting` stage; mpl counts its pages in `plot (mpl)`.
- **Files:** `framework/runner/report.py` (`build` `:2419` and its pdflatex calls), `framework/runner/plot.py` (the mpl loop); `cli.report_after` (03a) hands the report its reporter.
- **Test seam:** a real report from a drawing, its events recorded.
- **Check:** alone: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_report_draw.py`
- **Blocked by:** 4.1.

## Log
- **4.1 done.** `framework/runner/progress.py` (rank 1): `Reporter(say, bus=, stage=, of=, prefix=)`, callable, with `step`, `count`, `end`, `close`; `progress.of(say)`. The `step` event in `doc:events`; `watch.State._step` (a section `── <stage> · <Run>`, a row a step, the stage's end one block); the Hub keeps a step's latest count, the RunLog its counts once a minute. `plot.draw`, `measure`, `_draw`, `_tables` and `statstable.write_set(counted=)` count; `draw_run` closes the stage, and a run's plot stage hands it the run's bus. Labels: `plot (root): N of M page(s) drawn; …`, `stats: statistics of …`. The first test (`test_an_unknown_kind_of_event_is_passed_over`) passes on the old code too: `State.apply` returns `[]` for an unknown `k`, as planning found. Old code: the step tests fail first with `ImportError: cannot import name 'progress' from 'runner'`. Checks: `test_live.py test_plot_logs.py test_plot.py test_imports.py` 54 + 178 passed; `tests/runner -m 'not slow'` **2438 passed, 2 failed (the baseline two), 11 skipped**; alone `tests/integration/test_plot_stage.py tests/integration/test_process_generators_p4.py` 56 passed, 1 failed (`test_both_backends_draw_both_trees[mpl]` asserted the old `plot: 34 of 34`; its label changed, and alone after 1 passed).
- **4.2 done.** `plot._paint` runs each batch through `_paint_batch`: `Popen`, stdout read line by line (a JSON line a page: `counted(before + pages)`), stderr into a temporary file; the outcomes and failure logs from the same text as before. A one-page batch is counted when it ends (R6). R7 not needed: Paint already flushes stdout after each page's line (`src/Apps/Paint/main.cc:271-273`); nothing rebuilt. Old code (4.1's, counting once a batch): `test_a_batch_is_counted_page_by_page_while_paint_runs` fails first with `assert ([3] == [1, 2, 3]`. Checks: `test_plot_logs.py` 9 passed (a 1.1 MB stderr does not block); alone `tests/integration/test_paint.py` 51 passed, its new test seeing the first page counted more than 10 ms before Paint's stdout ended, on three real pages.
- **4.3 done.** `report.build` takes a Reporter (`progress.of`): a `report` step in figures, counted as `_place` places each, then `pass 1 of 2`, `pass 2 of 2` as the count's phase around each pdflatex run (`runs=1` twice), its last line the step's end. The mpl backend counts `plot (mpl)` as each page's outcome arrives, sequential or pooled. `Reporter.stage_of(stage)` gives the report a `reporting` voice on the same bus; `close` says nothing for a stage that began no step. `draw_run` closes `plotting` before `report_after`, then `reporting`; both closed on a raise (`stopped` on Ctrl-C, else `FAILED`). Found on the way: `_paint` counted a batch's end again after its lines had counted every page, so a page could be counted twice; it now counts the end only when the lines did not (`done.counted`). Old code: `test_a_drawing_with_its_report_is_two_stages_counted_on_the_bus` fails first at its `once each` line (`Left contains 40 more items, first extra item: 38`). Checks: alone `tests/integration/test_report_draw.py` 4 passed; `tests/runner -m 'not slow'` **2440 passed, 2 failed (the baseline two), 11 skipped**, after `docs/MAP.md` regenerated (4.1's live-doc line).
