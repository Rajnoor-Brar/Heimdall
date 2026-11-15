# Phase 1 · `document.py`, a pure move

Verified when: every test passes as at 0.1, with `paper.py` importing the moved names back.

### Step 1.1 · The model and its helpers move (S)
- **Acceptance:**
  - R1's names live in `framework/plot/figures/document.py`; `paper.py` imports them back, so its own callers work unchanged.
  - `bars.py` loads `document` (beside `paper`, until 4.1); `webpage.py` and `typeset.py` take `document` as their `scale`; `report.py` reaches `bars.document.note_numbers` (`:1509, :1522`) (R2). Their docstrings name `document.py`.
  - The fast suite's counts equal 0.1's.
- **Files:** `framework/plot/figures/document.py` (new), `paper.py`, `bars.py` (`:33`), `webpage.py`, `typeset.py`, `framework/runner/report.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** 0.1.

## Log
- **1.1 done.** `framework/plot/figures/document.py`: R1's model (`Cell`, `Row`, `Table`, `Ranking`, `Text`, `Section`, `Document`), the numbers' helpers (`shown`, `reach`, `absurd_from`, `any_cut`, `colour_of`, `note_numbers`, `footnote`) with their constants (`OUTLIER`, `ABSURD`, `ABOVE`, `BELOW`, `TOO_BIG`, `WILD`, `CUT`, `CUT_KEY`), and the text measure (`is_math`, `_renderers`, `width`, `_words`, `wrap`, `SAFETY`, `DPIS`). Moved with them: the palette, the page's geometry and the text sizes (Implementation_Notes). `paper.py` loads `document` by `plugins.load` and binds every moved name back, so its callers and the tests' `paper.<name>` are unchanged; the paper layout's own sizes (`HEAD`, `ROW`, `PAD` …) stay in it. `bars.py` loads `document` beside `paper` and takes every moved name from it; it uses `paper` only for `paper.write`. `webpage.render` and `typeset` take `document` as their `scale`; `report.py` reaches `bars.document` (R2). The docstrings name `document.py`. Check: `tests/runner -m 'not slow'`: **2525 passed, 2 failed (the baseline two), 11 skipped**, as at 0.1; `tests/integration -m 'not slow' -k "summary or report or statistic or rank"`: 8 passed.
