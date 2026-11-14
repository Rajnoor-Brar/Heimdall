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
