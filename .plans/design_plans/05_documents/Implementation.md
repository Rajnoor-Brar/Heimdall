# 05 · Implementation method

Two rounds: **05a** (P1–P4, the renderer) after 04's profile; **05b** (P5–P7) after 05a and 02's P1. One concern a commit, the test failing first. Live doc: `docs/live/documents.md`, affecting `plots-statistics`, `reports`, `settings-report`.

## Round 05a

### Step 1.1 · `document.py`, a pure move (S) · closed 1.1
- **Acceptance:** every test passes unchanged; `paper.py` imports the moved names back.
- **Files:** new `framework/plot/figures/document.py`; `paper.py`, `bars.py` (`:33`), `webpage.py`, `typeset.py`, `runner/report.py` (`bars.paper.note_numbers` at `:1509, :1522`).
- **Check:** `pytest tests/runner/test_summary_layout.py tests/runner/test_statstable.py tests/runner/test_report.py tests/runner/test_report_build.py -q`
- **Blocked by:** none.

### Step 2.1 · One preamble for both documents (S) · closed 2.1
- **Acceptance:** the report builds byte for byte as before, its `.tex` the same text.
- **Files:** `runner/report.py` (`PREAMBLE` at `:1821`, `_preamble` at `:1953`), `plot/figures/typeset.py`.
- **Test seam:** `tests/runner/test_report_build.py` (compare the `.tex`).
- **Check:** `pytest tests/runner/test_report_build.py -q`
- **Blocked by:** 1.1.

### Step 2.2 · `summary.pdf` through pdflatex; PNG and SVG from it (M) · closed 2.2
- **Acceptance:** [Functional](Functional.md) §1's table holds for the fixture Run. `pdftotext summary.pdf` holds every section title. The contents are links (check with `pdfinfo -struct`, or by finding `/Link` annotations in the file).
- **Files:** `plot/figures/bars.py` (`write`, `:900`), `plot/figures/typeset.py` (`summary`), `plot/figures/layout.py` (reused).
- **Test seam:** `tests/integration/test_plot_stage.py` (a real drawing with statistics).
- **Check:** `pytest tests/integration/test_plot_stage.py -q -k summary`
- **Blocked by:** 2.1, and 04 step 1.4 (the profile is taken before this change).

### Step 2.3 · Without pdflatex; on a TeX error (S) · closed 2.3
- **Acceptance:** with `PATH` stripped of TeX, the HTML is written and the line printed, exit 0. A label holding a lone `\` gives a failed set, its `.log` kept, exit 1.
- **Files:** `bars.py`, `runner/plot.py` (`_tables`' error path).
- **Test seam:** `tests/runner/test_statstable.py` with `monkeypatch.setenv("PATH", …)`.
- **Check:** `pytest tests/runner/test_statstable.py -q -k pdflatex`
- **Blocked by:** 2.2.

### Step 3.1 · Density (S) · closed 3.1
- **Acceptance:** each of the five levels builds the summary and the report; `size = 10` beside `density = "compact"` gives 10 pt.
- **Files:** `framework/schema/report.toml`, `framework/schema/run.toml` (`[stats.summary]`), `typeset.py`, `report.py`; regenerated `docs/reference/`.
- **Test seam:** `tests/runner/test_report_build.py` (the lengths in the `.tex`, for each level).
- **Check:** `pytest tests/runner/test_report_build.py tests/runner/test_docs.py -q`
- **Blocked by:** 2.2.
- **Then by eye:** build a real study's report (copied into scratch) at each level, `pdftoppm -r 60` its first pages, and tune the numbers. The chosen numbers go in the commit's message and the live doc.

### Step 4.1 · Delete the A4 layout (XS) · closed 4.1
- **Acceptance:** `paper.py` is gone; `grep -rn "paper" framework/` finds only history in docstrings, which are corrected.
- **Files:** `plot/figures/paper.py` (deleted), `tests/runner/test_summary_layout.py` (layout-only tests deleted, model tests moved).
- **Check:** `pytest -q` (the fast suite)
- **Blocked by:** 2.3.

## Round 05b

### Step 5.1 · Formulas in the record (S)
- **Acceptance:** each choice of [Wording](Wording.md) §4 with a formula sets it as display maths in the PDF and in plain form in the HTML; a test asserts that every formula has its plain form.
- **Files:** `stats/ranking.py`, `typeset.py`, `webpage.py`.
- **Check:** `pytest tests/runner/test_stats_ranking.py tests/runner/test_report_build.py -q`
- **Blocked by:** 2.2.

### Step 5.2 · The wording, table by table (M; one commit per section of [Wording](Wording.md))
- **Acceptance:** each "Today" string is gone, and its "Proposed" string is in its owner. The record's test passes.
- **Files:** `stats/metrics.py`, `stats/ranking.py`, `plot/figures/bars.py`, `runner/rankcmd.py`, `runner/report.py`.
- **Test seam:** `tests/runner/test_stats_ranking.py` (the record), `test_rank_cli.py`, `test_report.py`.
- **Check:** `pytest tests/runner/test_stats_ranking.py tests/runner/test_rank_cli.py tests/runner/test_report.py tests/runner/test_statstable.py -q`
- **Blocked by:** 5.1, 02 step 1.2.

### Step 6.1 · Read three reports; list the defects (S, no code)
- **Acceptance:** `Bugs.md` in this folder lists every defect found: page, crop, cause with `file:line`.
- **Procedure:** build the fixture Run's report, and the reports of two of a real study's Runs copied into `forge/scratch/` (never built in the work dir); `pdftoppm -r 80` every page; read every page; then the same for `index.html` at 600 px and 1600 px wide (Playwright, `deviceScaleFactor: 1`).
- **Blocked by:** 2.2.

### Step 6.2… · One fix a defect (XS–S each)
- **Acceptance:** each has its before and after crop in `Bugs.md`, and a test where the defect is in the `.tex` or HTML text.
- **Blocked by:** 6.1.

### Step 7.1 · The narrowed fallback (S)
- **Acceptance:** the two cases of [Functional](Functional.md) §6 hold.
- **Files:** `runner/report.py` (its own drawing step), `runner/plot.py` (mpl's entry for one page).
- **Test seam:** `tests/integration/test_report_draw.py`: a fixture page with a ranges file and no Paint output, and one with neither.
- **Check:** `pytest tests/integration/test_report_draw.py -q -k fallback`
- **Blocked by:** none.
