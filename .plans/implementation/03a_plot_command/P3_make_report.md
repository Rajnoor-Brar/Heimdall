# Phase 3 · `[plot] make_report`

Verified when: with the key, `heimdall plot <A>/<E>/<R>` ends with the report's PDF named; each skip of Functional §3 prints its line; the round's suite matches the baseline.

### Step 3.1 · The key and `report_after` (S)
- **Acceptance:**
  - `[plot.make_report]` in `framework/schema/run.toml` (bool, default false, after `[plot.legend_metric]` at `:965`), with its note; the reference regenerated. The key reaches the Run's plot document through `plotdoc`, and `--style-sync` carries it: a test shows both, with no new `plotdoc` code (if one is needed, it is added and the log says why).
  - `report_after` (R7–R9) runs inside `drawing(target)` for `cmd_plot` and `draw_run`. Its lines: `report: … → <path>/report.pdf`; `make_report: skipped, a page failed`; `make_report: skipped, the drawing was narrowed (--sets)`; with `--plan`, `--stats-only`, `--style-sync` without `--replot`: nothing.
  - `--across` builds the errand's report from the across folder. `--no-plot` and `[errand] plot = false` build none.
  - The identity golden test passes unchanged.
- **Files:** `framework/schema/run.toml`, `framework/runner/cli.py`, `docs/reference/` (regenerated), `docs/live/plot-command.md`; `tests/runner/test_plot.py` (the skips, with `report.build` stubbed with its real signature), `tests/integration/test_report_draw.py` (one real report from a drawing).
- **Test seam:** the skips at `report_after` with `report.planned` and `report.build` stubbed; one real build in the integration test.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py tests/runner/test_docs.py tests/runner/test_identity_golden.py`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_report_draw.py`
- **Blocked by:** 2.1.

### Step 3.2 · The full suite and the round's report (XS)
- **Acceptance:** the fast suite, then the slow suite alone, with no other run live (I-129); counts against 0.1, differences explained; Progress current; items marked; the report lists commits, what holds, and the open Implementation_Issues.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Blocked by:** 1.1, 3.1.

## Log
