# Phase 2 · The summary set by LaTeX

Verified when: the fixture Run's `summary.pdf` is made by pdflatex, its contents are links, `pdftotext` finds every section's title; the PNG and SVG pages come from it; with no TeX the HTML alone is written and said; a TeX error fails the set with its line.

### Step 2.1 · One preamble (S)
- **Acceptance:** R3. A report's `.tex` is the same text as at 0.1 (the move changes no byte of it).
- **Files:** `framework/runner/report.py` (`PREAMBLE` `:1821`, `_preamble` `:1953`), `framework/plot/figures/typeset.py`.
- **Test seam:** the `.tex` of a report built in `tests/runner/test_report_build.py`, compared with the text the same test gives at 0.1 (saved in the test's scratch by a first run on the old code).
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_report_build.py`
- **Blocked by:** 1.1.

### Step 2.2 · `typeset.summary`; `summary_of` through pdflatex (M)
- **Acceptance:**
  - `typeset.summary(document, numbers, tex, width, look) -> str`: R3's preamble, `\tableofcontents`, the body by `typeset.document`.
  - `bars.summary_of(rows, target, formats, heading, ranking, work)` writes `summary.html` as today, `summary.tex` into `work` (R4), runs `layout.pdflatex(…, runs=2)`, copies the PDF to `target.with_suffix(".pdf")`, and makes PNG and SVG pages by R5. `paper.write` is no longer called.
  - On the fixture Run: `pdftotext summary.pdf -` holds each section's title; R10's link test passes; `summary/summary_01.png` exists.
  - `docs/live/documents.md` begun: Now holds the LaTeX summary and its files; No longer holds the matplotlib A4 pages.
- **Files:** `framework/plot/figures/bars.py`, `typeset.py`, `framework/runner/statstable.py` and `plot.py` (`work` passed down from `_tables`), `docs/live/documents.md`; `tests/integration/test_plot_stage.py`.
- **Test seam:** a real drawing with statistics of the fixture Run, with Paint and pdflatex.
- **Check:** alone: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_plot_stage.py -k summary`
- **Blocked by:** 2.1.

### Step 2.3 · Without pdflatex; on a TeX error (S)
- **Acceptance:** with `PATH` holding no `pdflatex`, `summary.html` is written, Functional §1's line is printed, exit 0. A label holding a lone `\` gives R9: the set failed, its `.tex` and `.log` kept in `work`, exit 1, `summary.html` kept.
- **Files:** `framework/plot/figures/bars.py`, `framework/runner/plot.py` (`_tables`' error path); `docs/live/documents.md`; `tests/runner/test_statstable.py`.
- **Test seam:** `statstable.write_set` on rows built in the test, `monkeypatch.setenv("PATH", …)` for the first case; a real pdflatex for the second.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_statstable.py -k pdflatex`
- **Blocked by:** 2.2.

## Log
