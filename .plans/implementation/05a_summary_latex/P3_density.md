# Phase 3 · Density

Verified when: each of the five levels builds the summary and the report, and an explicit `[report] size` beside `density` wins.

### Step 3.1 · The table, the two keys, tuned by eye (S)
- **Acceptance:**
  - R6–R8. `[report] density` in `framework/schema/report.toml` (the five levels, default `normal`); `[stats.summary]` in `run.toml`; the density table (R7); the reference regenerated.
  - For each level, the `.tex` of the summary and of the report holds that level's lengths; `size = 10` beside `density = "compact"` gives a 10 pt body.
  - **By eye:** a real study's Run's report, copied with `cp -rL` into `forge/scratch/05a/`, built at each level, its first three pages rendered (`pdftoppm -r 60`) and read; the numbers tuned. The chosen numbers go in the commit message and the live doc. The Run is chosen as round 04's A2 chose (the largest with statistics), and is named nowhere in the repo.
- **Files:** `framework/schema/report.toml`, `framework/schema/run.toml`, `framework/schema/latex.toml` (or `typeset.py`), `framework/plot/figures/typeset.py`, `framework/runner/report.py`, `framework/runner/config.py` (the `[stats.summary]` check), `docs/reference/`, `docs/live/documents.md`; `tests/runner/test_report_build.py`, `test_statstable.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_report_build.py tests/runner/test_statstable.py tests/runner/test_config.py tests/runner/test_docs.py`
- **Blocked by:** 2.3.

## Log
