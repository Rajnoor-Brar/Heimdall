# Phase 1 · `heimdall plot --no-stats`

Verified when: after `heimdall plot <Run> --no-stats`, every file under the Run's `statistics/` has its sha256 of before, and the age line is printed.

### Step 1.1 · The flag, the age line, metric figures kept (XS)
- **Acceptance:**
  - The plot parser gains `--no-stats` (`dest="no_stats"`) beside `--stats-only` (`cli.py:124`); R1's refusal; `cmd_plot` passes `stats=False` to `plot.draw` when it is set, and `style_sync --replot` does too.
  - On A2's yes: `_draw_stage` (`plot.py:1701-1702`) already skips `_metric_figures` when `stats` is false; one line is added there: `plot: metric figures kept as drawn (--no-stats): <names>` when the document has any.
  - R6's age line. `[heimdall.plot] no_stats` stays refused: `NOT_PREFERENCES["no_stats"]` (`cli.py:3223`) already names `[errand] stats = false`, and the test asserts it for `plot`.
  - `docs/live/plot-command.md` begun: Now holds `--no-stats`; Decisions R1, R6, A2 (metric figures not drawn under `--no-stats`).
- **Files:** `framework/runner/cli.py`, `framework/runner/plot.py` (the one line), `docs/live/plot-command.md`; `tests/integration/test_plot_stage.py` (or `test_heimdall_plot.py`, whichever already draws a fixture Run with Paint and measures it: the implementer picks the one that does, and says which).
- **Test seam:** a real drawing of the fixture Run with Paint, twice: once measuring, then `--no-stats`; sha256 of every file under `statistics/` before and after the second. A `legend_metric` page's legend still holds its number (read from its page document).
- **Check:** alone: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_plot_stage.py -k no_stats`
- **Blocked by:** 0.1.

## Log
- **1.1 done.** The plot parser has `--no-stats` (`dest="no_stats"`) beside `--stats-only`; R1's refusal is the first thing `cmd_plot` does. `cmd_plot` and `style_sync --replot` pass `stats=not no_stats` to `plot.draw`, then `cli.stats_age(run, say)` prints R6's line a set. On A2's yes, `plot._draw_stage` says `plot: metric figures kept as drawn (--no-stats): <names>` when the document has metric figures and does not measure. `[heimdall.plot] no-stats` refused, a `test_flags.py` case. Live doc `docs/live/plot-command.md` begun (V311–V313); `reference/commands.md`, `MAP.md` regenerated. The test is in `tests/integration/test_plot_stage.py` (its `stage` fixture already draws a fixture Run with Paint and measures it): `test_plot_no_stats_draws_every_page_and_leaves_statistics_byte_for_byte`, sha256 of every file under `statistics/` before and after, the PNGs redrawn, the `legend_metric` label still in the page document. On the old code `cmd_plot` measures again (`plot: statistics of …` printed, no age line) and it fails. Check alone: `-k no_stats`, 1 passed (27 s).
