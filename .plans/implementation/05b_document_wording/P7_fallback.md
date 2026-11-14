# Phase 7 · The narrowed fallback

Verified when: G6's two cases hold, and the round's suite matches its baseline.

### Step 7.1 · mpl for a page Paint read; a name for one it did not (S)
- **Acceptance:** R5, R6. A fixture page with a `.ranges.json` and no Paint output is drawn by mpl and marked `drawn by mpl: Paint failed on this page` on the front page and in `heimdall report --list`; a page with neither is left out and named there; the report builds in both cases. A statistics part with no CSV still refuses.
- **Files:** `framework/runner/report.py` (`build` `:2419`, `_draw_for` `:2339`, the front page, `listing`), `framework/runner/plot.py` (mpl for one page, if `_draw_for` cannot already ask for it); `docs/live/documents.md`; `tests/integration/test_report_draw.py`.
- **Test seam:** a real report build over a scratch Run whose one page has a ranges file and no drawn file, and another with neither.
- **Check:** alone: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_report_draw.py -k fallback`
- **Blocked by:** 0.1.

### Step 7.2 · The live doc, the full suite, the report (XS)
- **Acceptance:** `docs/live/documents.md` holds 05b's decisions (R1, R3, R5); the fast suite, then the slow suite alone, against 0.1; Progress current; items marked; the report.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Blocked by:** 5.7, 6.2…, 7.1.

## Log
