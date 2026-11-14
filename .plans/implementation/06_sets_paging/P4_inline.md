# Phase 4 · Short figures inline; the round's end

### Step 4.1 · The writer keeps a short figure inline (XS)
- **Acceptance:** R9. A figure written inline in a config stays inline in the Run's plot document when it fits; a longer one gets its own block; `plotdoc` read, write, read gives equal tables, and a second write equal text.
- **Files:** `framework/runner/plotdoc.py` (the writer beside `HEADERS` `:168`); `docs/live/derived-axes.md`; `tests/runner/test_plot.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py -k inline`
- **Blocked by:** 0.1.

### Step 4.2 · The probe, the full suite, the report (XS)
- **Acceptance:** R10's probe reported; `docs/live/derived-axes.md` complete (Now holds · Decisions R1–R9 · Stable pages need: `plots-sets`, `settings-plot`); the fast suite, then the slow suite alone, against 0.1; Progress current; items marked; the report.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Blocked by:** 3.3, 4.1.

## Log
