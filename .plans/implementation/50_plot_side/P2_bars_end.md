# P2 · The per-page bar graphs end

Design: [R42](../../design_plans/20_stats/R42_stats.md) A12, F12, § Where they are used (the report) (S-23). Live docs: `docs/live/views.md`, `docs/live/report.md` (read at pickup for the report's live doc's name).

## Steps

**P2.1 `[stats] bars` and `--no-stat-bars` refused** (S, A12).
- **Today:** `statstable.bars()` (`runner/statstable.py:98`), `bars_off` (`:158`) and `bars_wanted` (`:166`) draw each page's bar graph into `statistics/<set>/bars/`. `cli.py:520` turns them off for `--no-stat-bars`, which `cli_parse.py` gives plot, stats and report (`:195`, `:219`, `:275`). `plot/figures/bars.py` and `bars_page.py` draw them.
- **After:** the three functions, the two figure modules and the flag go. `[stats.bars]` leaves `schema/run.toml`, so the key is unknown and refused; its refusal names the change: `[stats] bars is gone (round 50): a set's spread over its strata is the strata view, statistics/<set>/views/strata/`. The flag, refused by argparse, gets the same line by the parser's retired-flag table if `cli_parse` keeps one (read at pickup; round 47 left argparse's bare error, I-from-P0.2).
- **A Run's old `statistics/<set>/bars/`** is removed by the stats stage, saying one line, as P0.3 of round 44 removed format-3 folders; `--plan` says it would.
- **The summary's bars in TeX** (round 41) stay: they are the summary's, drawn from its tables.
- Acceptance:
  - `[stats] bars = false` and `--no-stat-bars` are refused, each naming `strata`;
  - a stats pass draws no `bars/` and removes an old one, saying so;
  - the summary's TeX bars are byte-equal before and after on the copy.
- Check: `python -m pytest -q tests/runner/test_views_stage.py tests/runner/test_stats_stage.py tests/runner/test_flags.py tests/runner/test_one_cli.py tests/runner/test_summary_layout.py`.
- Files: `framework/runner/statstable.py`, `framework/runner/cli.py`, `framework/runner/cli_parse.py`, `framework/runner/complete.py`, `framework/runner/measure.py`, `framework/plot/figures/bars.py` and `bars_page.py` (removed), `framework/schema/run.toml` + generated (the developer's hunks held out), their tests.
- Blocked by: P1.2.

**P2.2 The report's sections read stat sets** (S, F12).
- **Today:** a `bars` section places a set's per-page bar graphs (`report_plan._section`, `runner/report_plan.py:622`, bars at `:639`).
- **After:**
  - a `bars` section shows the `strata` view of its stat set;
  - a section's `stats = [...]` names views and tables by id, from `stat_set` (default `all`), checked at plan time against the set's views and its tables (`did_you_mean`);
  - a section naming a plot set (`pages`, `compare`) is unchanged.
- **The default preset** (`framework/presets/default.toml`): its Leaderboard section shows `leaderboard`, `duet` and `strata`; a new Marginals section shows `marginals` and its tables.
- **"Where it goes wrong"** linked the bar graphs (round 44's open item, filed at P0.2): it links `strata`, and that issue closes here.
- Acceptance:
  - the default preset's report on the copy has the two sections with those views, each figure there;
  - a `stats` id the set lacks is refused naming the set's;
  - a `bars` section shows `strata`.
- Check: `python -m pytest -q tests/runner/test_report.py tests/runner/test_report_build.py tests/runner/test_views_stage.py`; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_report_draw.py`.
- Files: `framework/runner/report_plan.py`, `framework/runner/report_place.py`, `framework/runner/report_sources.py`, `framework/presets/default.toml`, `framework/plot/figures/summary_model.py` (the link), `framework/schema/run.toml` + generated, tests.
- Blocked by: P2.1.

**P2.3 Live docs** (XS). The views' and the report's live docs say what replaced the bar graphs. **V593:** a set's spread over its strata is drawn once, as the `strata` view; no per-page bar graph is drawn, and the report's `bars` sections show `strata`.
- Check: `python -m pytest -q tests/runner/test_docs.py`.
- Blocked by: P2.2.
