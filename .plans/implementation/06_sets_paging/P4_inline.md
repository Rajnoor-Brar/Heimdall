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
- **4.2 done.** R10's probe, on a copy in `forge/scratch/06/` of a real study's Run document and its 32 points' YODAs (3.1 MB; the work dir read, not written): `--plan` of the six explicit beam sets, then of one derived set in their place, `where = { generator = "py8", pdf = ["NNPDF23lo", "MSHT20lo_as130"] }`, `pages = [{ beam1 = "all" }, { beam2 = "all" }]`, with `[plot.derived]` beam1 and beam2 (energies' parts 0 and 1): **6 cells either way**, 4 curves on each `beam1` page and 8 on each `beam2` page, the look `colour by energies, line by pdf` in both; the derived set's line `from [plot.derived] beam1 (energies, part 0) and beam2 (energies, part 1)`, its curves labelled `$E_p$ = 275 GeV` … and `$E_e$ = 18 GeV` …; the set is 6 lines of TOML (Functional §4: at most ten). Differences (Implementation_Issues): a cell's folder (`by_beam/b1_18` against `beam1_18/py8`), the cells' order, and on `b2_130` the curves' order. Found by the probe and changed: `[plot.derived]` was written inline under `[plot]` on one 158-character line; it is now a table of its own (`plotdoc.HEADERS`), an axis a line, with a test. The live doc is complete: Now holds, No longer holds, V356–V363, Stable pages need. Fast suite: **2482 passed, 2 failed, 11 skipped** (after regenerating `MAP.md`: the first run had a third failure, `test_the_generated_pages_are_current`); 0.1's two failures only, 26 tests more. Slow suite alone: **60 passed, 2 xfailed** (17 min), as before. Functional §1–5 marked closed.

## Round report
- **Holds:** `[plot.derived]` loads as quantities with each member's index, and every R4 refusal names the source's value; `[ranking].by` refuses a derived axis where a drawing ranks and in `heimdall rank`; a derived set pages and draws by the axis, its source paging nothing by itself, and draws the explicit sets' pages file for file on the fixture (2.1); `where` keeps points without paging or naming; a list of `pages` makes each filter's cells; `--plan` names the derived axes; short figures stay inline. Both suites match the baseline.
- **Off-plan** (Implementation_Notes): the module `derived` (an import cycle otherwise); `SetSpec.held` for `where`; the 2 × 2 grid in 2.1's test; `[plot.derived]` as a table of its own.
- **Open** (Implementation_Issues): with `curves` left out, a page's curves follow the points' order. **Postponed:** a drawn file-for-file comparison on the real study.
- **At the close:** an issue for marginals by a derived axis (the ledger).
