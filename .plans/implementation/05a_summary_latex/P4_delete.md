# Phase 4 · The A4 layout deleted

Verified when: `paper.py` is gone, nothing names it, and the round's suite matches its baseline.

### Step 4.1 · Delete `paper.py` (XS)
- **Acceptance:** `framework/plot/figures/paper.py` is deleted; `grep -rn "paper" framework/ tests/` finds no import and no caller (a docstring that names it is corrected); `tests/runner/test_summary_layout.py` loses its layout-only tests, and its model tests move to the model (`document`); round 04's `statstable.CODE_FILES` drops `paper.py` (its test of existing files would fail otherwise); `report.py` no longer imports matplotlib for a text measure if nothing else needs it (`:1472`; the log says which).
- **Files:** `paper.py` (deleted), `bars.py`, `statstable.py`, `report.py`, `tests/runner/test_summary_layout.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** 3.1.

### Step 4.2 · The live doc, the full suite, the report (XS)
- **Acceptance:** `docs/live/documents.md` complete for 05a (Now holds · No longer holds · Decisions R3–R9 · Stable pages need: `plots-statistics`, `reports`, `settings-report`); the fast suite, then the slow suite alone, against 0.1; Progress current; items marked; the report.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Blocked by:** 4.1.

## Log
- **4.1 done.** `framework/plot/figures/paper.py` deleted; `bars` no longer loads it; `grep -rn paper framework/ tests/` finds only `a4paper`. Docstrings that named it (`bars`, `typeset`, `document`) say the PDF or typeset.py. `document.py` without `footnote`, `BAND`, `TITLE`, `SUB` (Implementation_Notes). `statstable.CODE_FILES`: `document.py` and `layout.py` for `paper.py`; `docs/live/stats-kept.md` names them. `report.py` keeps matplotlib for `document.width`. `test_summary_layout.py`: its eight layout-only tests deleted (A4 and margins, the footer, the wide table's blocks, whole rows and bands, small tables sharing a page, a ranking continued, a label wrapped, each page's footnote), with `texts_inside` and `wide_table`; the front-matter test kept as the model's facts and note numbers; the wild bar's ranking, the contents without asides and the PDF's 25 points checked on the typeset text; its module doc rewritten. `test_report.py`'s keep test and `test_plot_stage.py`'s table blocks read `document` and `typeset.table`. Check `tests/runner -m 'not slow'`: first 2534 passed, 4 failed (the baseline two and two tests still asking `paper`, then fixed), 11 skipped; at the end 2536 passed, the baseline two, 11 skipped; then `test_summary_layout.py`, `test_statstable.py`, `test_report.py`, `test_report_build.py`: 106 passed; `test_plot_stage.py -k "summary or pdflatex"`: 2 passed.
