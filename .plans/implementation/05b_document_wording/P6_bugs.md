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

### 6.1 · 2026-11-15 ⏸
- **Done:** three reports read (the fixture; a real study's Run 1 and Run 2, built in `forge/scratch/05b/`); [Bugs](Bugs.md) lists 14 defects, D1–D14, each with its page, crop, cause at `file:line`, and fix; every class of Design P6 is said found or not. Notes: the Runs chosen, Run 2 built without its tools section and read by part, four fixes taken in scope. Issues: the registry's carets, D11.
- **Checked:** Overfull boxes over 5 pt, by `report.log` typeset again: fixture 0, Run 1 605, Run 2 577 (576 of them D8); the HTML at 600 px: Run 1 772 px wide, Run 2 783 (D9); at 1600 px: no overflow, 288 images, none broken.
- **Milestone state:** 6.1 done. Next: 6.2…, one commit a defect, D1 first, in Bugs.md's order; D11 is left to Issues. Then 7.1, 7.2.
