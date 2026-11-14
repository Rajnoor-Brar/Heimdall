# Phase 6 · The report's rendering bugs

Verified when: `Bugs.md` in this folder lists every defect found in three reports, and each listed defect has its before and after.

### Step 6.1 · Read three reports; list the defects (S, no code) ⏸
- **Acceptance:** `Bugs.md` lists each defect: the report (fixture, or "a real study's Run 1/2"), the page, the crop's path (R4), the cause with its `file:line`, and the fix proposed. The classes of Design P6 are each looked for and said found or not.
- **Procedure:** build the fixture Run's report into `forge/scratch/05b/fixture/`, and the reports of A2's two Runs, copied with `cp -rL` into `forge/scratch/05b/run1/`, `run2/` (never built in a work dir); `pdftoppm -r 80` every page and read every page; then `index.html` at 600 px and 1600 px wide (Playwright, `deviceScaleFactor: 1`), every section.
- **Blocked by:** 0.1.
- **⏸ Milestone:** the list reported; then 6.2…

### Step 6.2… · One fix a defect (XS–S each)
- **Acceptance:** each defect of `Bugs.md` in its own commit, with its after crop in `Bugs.md` and a test where the defect is in the `.tex` or HTML text (a defect seen only in a picture says so, and its after crop is the evidence). Assumption 3 bounds each.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_report_build.py tests/runner/test_report.py`, and the defect's own test.
- **Blocked by:** 6.1.

## Log
