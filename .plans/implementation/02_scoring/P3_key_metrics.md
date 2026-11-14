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
