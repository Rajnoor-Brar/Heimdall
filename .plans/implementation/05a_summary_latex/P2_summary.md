# Phase 2 · The summary set by LaTeX

Verified when: the fixture Run's `summary.pdf` is made by pdflatex, its contents are links, `pdftotext` finds every section's title; the PNG and SVG pages come from it; with no TeX the HTML alone is written and said; a TeX error fails the set with its line.

### Step 2.1 · One preamble (S)
- **Acceptance:** R3. A report's `.tex` is the same text as at 0.1 (the move changes no byte of it).
- **Files:** `framework/runner/report.py` (`PREAMBLE` `:1821`, `_preamble` `:1953`), `framework/plot/figures/typeset.py`.
- **Test seam:** the `.tex` of a report built in `tests/runner/test_report_build.py`, compared with the text the same test gives at 0.1 (saved in the test's scratch by a first run on the old code).
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_report_build.py`
- **Blocked by:** 1.1.

### Step 2.2 · `typeset.summary`; `summary_of` through pdflatex (M)
- **Acceptance:**
  - `typeset.summary(document, numbers, tex, width, look) -> str`: R3's preamble, `\tableofcontents`, the body by `typeset.document`.
  - `bars.summary_of(rows, target, formats, heading, ranking, work)` writes `summary.html` as today, `summary.tex` into `work` (R4), runs `layout.pdflatex(…, runs=2)`, copies the PDF to `target.with_suffix(".pdf")`, and makes PNG and SVG pages by R5. `paper.write` is no longer called.
  - On the fixture Run: `pdftotext summary.pdf -` holds each section's title; R10's link test passes; `summary/summary_01.png` exists.
  - `docs/live/documents.md` begun: Now holds the LaTeX summary and its files; No longer holds the matplotlib A4 pages.
- **Files:** `framework/plot/figures/bars.py`, `typeset.py`, `framework/runner/statstable.py` and `plot.py` (`work` passed down from `_tables`), `docs/live/documents.md`; `tests/integration/test_plot_stage.py`.
- **Test seam:** a real drawing with statistics of the fixture Run, with Paint and pdflatex.
- **Check:** alone: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_plot_stage.py -k summary`
- **Blocked by:** 2.1.

### Step 2.3 · Without pdflatex; on a TeX error (S)
- **Acceptance:** with `PATH` holding no `pdflatex`, `summary.html` is written, Functional §1's line is printed, exit 0. A label holding a lone `\` gives R9: the set failed, its `.tex` and `.log` kept in `work`, exit 1, `summary.html` kept.
- **Files:** `framework/plot/figures/bars.py`, `framework/runner/plot.py` (`_tables`' error path); `docs/live/documents.md`; `tests/runner/test_statstable.py`.
- **Test seam:** `statstable.write_set` on rows built in the test, `monkeypatch.setenv("PATH", …)` for the first case; a real pdflatex for the second.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_statstable.py -k pdflatex`
- **Blocked by:** 2.2.

## Log
- **2.1 done.** `report.PREAMBLE` and `report.FONTS` moved into `typeset.py` word for word, with `typeset.preamble(font, accent, size, title)`, which fills them as `report._preamble` did; `_preamble` now calls it. The report has neither name left. The 12 `report.tex` files `test_report_build.py` builds: on the old code and on this one, the same text but the build time in the tagline (`diff` with `on <date> <time>` masked: 12 the same). New test `test_the_reports_preamble_is_the_one_every_typeset_document_shares`; on the old code: `AttributeError: module 'heimdall_typeset_figures' has no attribute 'preamble'`. `test_report_build.py`: 11 passed; `tests/runner -m 'not slow' -k "report or typeset or summary or statstable"`: 140 passed.
- **2.2 done.** `typeset.summary(doc, numbers, scale, tex, width, look)`: the shared preamble (`LOOK`: sans, 9.5 pt, the report's accent), `\hypersetup{colorlinks, linkcolor=hdaccent, pdftitle={Statistics: <heading>}}`, `\hdStatSection` wrapped to start a page, add a contents line and mark the header (`SECTIONS`), a front page (kicker, "Statistics", the heading), `\hdContents` when more than one section has items, then `typeset.document`. `SAFE`, `MATH` and `unicode` moved from the report (which calls `typeset.unicode`), `MATH` with ↑ ↓ ⌈ ⌉ ⌊ ⌋ ○. `bars.summary_of(…, work)`: `summary.html` as before (only with sections), `summary.tex` in `work`, `layout.pdflatex(…, runs=3)`, the PDF copied when `pdf` is a format, the old `summary_NN.*` removed, PNG pages by `pdftoppm -r 150 -singlefile` and SVG by `pdftocairo -svg`, one call a page (`_pages_of`); a set with facts and no sections still typeset. `paper.write` is not called. `bars.draw` and `statstable.write_set` pass `work` down; `plot._summary_work` is `summary/` in the common folder of the set's page configs. Notes: Implementation_Notes (2.2, eight). Test (`test_the_summary_is_scored_by_category`): pages and sizes by `pdfinfo` (every one A4, 595.276 × 841.89), a PNG a page, each section's title in `pdftotext -layout` (letters compared: math comes back as its glyphs), `page 1 of <count>`, `/Subtype/Link` in the PDF's inflated streams (R10; qpdf is not on the machine). On the fixture Run: 30 pages, the contents listing every section with its page. Check `-k summary`, alone: 1 passed; old code (HEAD `4aff8aa` in a worktree, the test copied in): failed, 26 pages of 595.44 × 841.68. `test_summary_layout.py`, `test_report_build.py`: 51 passed; `test_statstable.py`: 18 passed (two had failed on the facts-only set before it was typeset again); `test_docs.py`: the baseline two. `docs/live/documents.md` begun (Now holds · No longer holds); `docs/MAP.md` regenerated.
