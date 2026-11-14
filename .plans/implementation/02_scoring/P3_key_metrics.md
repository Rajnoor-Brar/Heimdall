# Phase 3 · The key-metrics table

Verified when: under each marginal, the table shows in the summary's PDF and HTML, in the report and in `heimdall rank --detail`, with its "Made by"; and the round's suite and probe are reported.

### Step 3.1 · The table as a summary item (S)
- **Acceptance:**
  - `bars._marginals` (`:734`) adds, after each marginal's items, a `paper.Table` keyed `key-metrics-<quantity>`: a row a value, a column a metric of R7, cells by R9, shaded with `_fraction(n, st, "cost", …)` and `_shade` as "Metric values" is; then `_made(table, ranked.method.made_by("key_metrics", names, quantity))` (R6).
  - `heimdall rank --detail` prints it (R8), and `rank --json` holds `key_metrics`.
  - The HTML page and the LaTeX typesetter draw it with no new code. If either needs a field the item lacks, that is fixed here and said in the log.
- **Files:** `framework/plot/figures/bars.py`, `framework/stats/ranking.py` (`made_by`'s kind, the marginals stage's sentence), `framework/runner/rankcmd.py`; `tests/runner/test_statstable.py`, `test_rank_cli.py`, `test_summary_layout.py`.
- **Test seam:** `bars.summary_model` on rows built in the test: three points over two pages, two values of one quantity, each cell's median worked by hand in the test. `rankcmd.lines_of` with `detail` for the terminal.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_statstable.py tests/runner/test_rank_cli.py tests/runner/test_summary_layout.py tests/runner/test_report_build.py`
- **Blocked by:** 2.1.

### Step 3.2 · The live doc, the full suite, the probe, the report (XS)
- **Acceptance:**
  - `docs/live/grand-ranking-choices.md` gains R6–R9.
  - The fast suite, then the slow suite alone, compared with 0.1.
  - **The probe.** One Run of a real study's work dir, copied with `cp -rL` into `forge/scratch/02_scoring/`, re-ranked with `heimdall rank` at `e6c695a` (a `git worktree` of it, in `forge/scratch/`) and at this round's head. The report gives how many points change rank, the largest move, and how many marginals changed `g`. The work dir is not written. The report names the Run as "a real study's Run", never by its study.
  - The round's report: commits, what now holds, open Implementation_Issues.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Files:** `docs/live/grand-ranking-choices.md`; this round's files.
- **Blocked by:** 3.1.

## Log
- **3.1 done.** `ranking.key_metrics(result, values, marginal, names)`: per value (in the marginal's order) per metric, the median over the value's points of `Point.values` (each point's median over its pages, R9). `bars._key_metrics` draws it after each marginal's "Made by" as `key-metrics-<q>` ("Key metrics by <q>"), the columns the leaderboard's "Metric values" (R7), shaded by `_fraction(…, "cost")` and `_shade`, then its "Made by" from `made_by("key_metrics", names, q)` (R6): the metric lines and the marginals stage's new Choice `key metrics` (the fixed sentence), which the marginal's own "Made by" leaves out. `rank --json` holds each marginal's `key_metrics` (null for no number) and `key_metrics_made_by`; `rank --detail` prints "Key metrics by <q>:" with `_grid` (R8). HTML and LaTeX needed nothing new (`test_report_build.py`, `test_report.py` pass). Off the plan: `Point.values` now holds the scored metrics too, not only the default and shown ones (Implementation_Notes); `test_stats_ranking.py:90-94` changed with it. Two item-key lists in `test_summary_layout.py` (`:575`, `:596`) gained the `key-metrics-*` items. New tests: `test_summary_layout.py::test_under_each_marginal_its_key_metrics_…` (three points, two pages, two values, worked by hand) and `test_rank_cli.py::test_key_metrics_under_each_marginal_in_json_and_with_detail`; on the old code both fail (no `key-metrics-pdf` item; no `key_metrics` key). Check: `test_statstable.py test_rank_cli.py test_summary_layout.py test_report_build.py test_report.py test_stats_ranking.py`, all pass.
- **3.2 done.** Live doc V309–V310 (`01957fe`). Fast suite at `01957fe`: **2364 passed, 2 failed, 11 skipped** (200 s), the 2 baseline failures. The +9 against 0.1, by collected ids: 3 new tests, 3 new `test_a_bad_ranking_is_refused_with_a_hint` cases and 1 test for `trim_min`, `test_no_setting_moves_a_number…[trim_min]`, and `test_the_small_n_marks_and_trims[4-0-]`; `[3-1-]` became `[3-0-]`, two tests renamed. Slow suite alone: **50 passed, 2 xfailed** (1645 s), as round 01's. The developer's live runs went on throughout.
- **The probe.** A real study's Run (11 sets, 98 points; its `plot.toml` and `statistics/*/statistics.{csv,json}`, 928 KB) copied with `cp -L` into `forge/scratch/02_scoring/results/`, ranked by `heimdall rank … --json` from a `git worktree` at `e6c695a` (with `HEIMDALL` set to it) and from this round's head, `HEIMDALL_RESULTS` on the copy. **No point changed rank; 23 losses changed, the largest by 0.02 % (relative); 4 of 76 marginal rows changed `g`** (sets with 3 or 4 strata, now untrimmed). 13 points had a negative median `pull_autocorr`, all inside its good threshold, so Target Zero barely moved them. The work dir was only read; the worktree was removed after.

## The round's report

Commits: `2501963` (1.1), `553575a` (1.2), `8acf91f` (2.1), `94f8f02` (3.1), `01957fe` (3.2's live doc), and this one.
Now holds: Target Zero (`pull_autocorr`), a lower metric's floor and its two forms, the polarity's names from the metric; one orientation; `[ranking].trim_min = 5`, said in the record; the key metrics under each marginal in the summary, the report, `rank --detail` and `--json`; a point's values hold its scored metrics. Live doc: `docs/live/grand-ranking-choices.md` V305–V310. Off-plan decisions: 4, in Implementation_Notes. Open Implementation_Issues: none.
