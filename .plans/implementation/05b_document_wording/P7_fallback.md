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
- **2026-11-15 · 7.1 · done.** A report that draws for itself asks `plot.draw` for the fallback (`fallback=` a list): Paint runs with `--ranges` even when root is the only backend, and on its failure a page with a ranges file (and no heat map) is drawn by mpl in one more pass, `plot (mpl)`; every other page is named with why. `report._fell` marks the mpl figures `fallback = "mpl"` and fills `Plan.missing`; the front page, `index.html`'s front and `--list` show both lists. The test (`test_report_draw.py`, `…_drawn_by_mpl_and_one_it_did_not_read_is_named_and_left_out`) fails Paint on two pages of a real build, one with its ranges file and one without: the first drawn by mpl and marked, the second left out of its grid and named in the PDF, the web page and the listing, its neighbour page still drawn. On the old code it fails at `FileNotFoundError: …/work/totality/ep/d01-x01-y01.to…` (no ranges written with root alone). `test_report_draw.py` 5 passed (208 s); `test_report_build.py` + `test_report.py` 52 passed; `test_docs.py` at its two baseline failures. `docs/live/documents.md`: "A figure Paint failed on", V378.
- **2026-11-15 · 7.1 · Deviations from R5:** the fallback is inside the plot stage (a keyword of `plot.draw`), not a second `_draw_for`: the stage knows which page failed and has its ranges in hand, and a second pass would draw Paint's pages again. The list is also written as the drawing's `fallen.json`, so `--list`, which does not draw, shows the last build's.
