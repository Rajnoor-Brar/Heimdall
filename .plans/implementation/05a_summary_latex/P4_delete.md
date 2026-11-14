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
