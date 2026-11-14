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
- **4.1 done.** `plotdoc.INLINE_WIDTH = 100`; `dumps` writes a figure under `[plot.figures]` on one line, `<name> = { … }`, when that line fits, else its own block as before. Test: `test_plot.py::test_a_short_figure_stays_inline_and_a_document_reads_back_as_it_was_written` (two short ones inline, a long one a block, a styled one inline; read, write, read equal tables; a second write equal text). Old code: `assert 'd01 = { objects = ["d01-x01-y01"], y_range = [0.001, 1000.0] }' in [...]`. The live doc says the width decides, since the writer cannot see how the config wrote a figure.
