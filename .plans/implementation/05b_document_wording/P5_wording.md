# Phase 5 · Wording and formulas

Verified when: every "Today" string of [Wording](../../design_plans/05_documents/Wording.md) is gone from the code, its "Proposed" string is in its owner (R2), every formula is display maths in the PDF and plain in the HTML, and the record's test passes.

The common check, for 5.2–5.7: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_stats_ranking.py tests/runner/test_rank_cli.py tests/runner/test_report.py tests/runner/test_statstable.py tests/runner/test_summary_layout.py tests/runner/test_stats_registry.py`. Each step's test asserts its own "Proposed" strings, and that `grep -rn` of its "Today" strings in `framework/` is empty.

### Step 5.1 · `formula` in the record (S)
- **Acceptance:** R1. The choices of Wording §4 with a formula carry it; each formula is checked against its code first (the log names the line); the summary's and the report's `.tex` hold `\[ … \]` for each; `summary.html` holds each plain form on its own line.
- **Files:** `framework/stats/ranking.py`, `framework/plot/figures/typeset.py`, `webpage.py`; `tests/runner/test_stats_ranking.py`, `test_report_build.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_stats_ranking.py tests/runner/test_report_build.py`
- **Blocked by:** 0.1.

### Step 5.2 · Wording §1, the front matter (S)
- **Files:** `framework/plot/figures/bars.py` (`_front`, `_facts`, `_worked`), `framework/runner/report.py` (the method section's title).
- **Blocked by:** 5.1.

### Step 5.3 · Wording §2, the reading key (XS)
- **Files:** `bars.py` (`LEGEND`, `SHADING`), `framework/stats/ranking.py` (the sources' line).
- **Blocked by:** 5.2.

### Step 5.4 · Wording §3, the headers (S)
- **Acceptance:** also R3, for `heimdall rank`'s terminal.
- **Files:** `bars.py` (`MARGINAL_HEADERS`, the leaderboard's headers), `framework/runner/rankcmd.py`.
- **Blocked by:** 5.3.

### Step 5.5 · Wording §4, the method record (M)
- **Files:** `framework/stats/ranking.py` (each stage's `Choice` notes).
- **Blocked by:** 5.4.

### Step 5.6 · Wording §5, the marginal's line (XS)
- **Files:** `bars.py` (`_marginals`).
- **Blocked by:** 5.5.

### Step 5.7 · Wording §6, the metric lines (S)
- **Acceptance:** also `docs/live/documents.md` gains the wording's rule (each term defined at first use, the order of Wording's preamble) and the one title "How the numbers are made".
- **Files:** `framework/stats/metrics.py` (`note`, `why`, `describe`), `bars.py` (`_category_sections`), `docs/live/documents.md`.
- **Blocked by:** 5.6.

## Log
