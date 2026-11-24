---
id: live-test-report-marker
summary: test_plot_stage.py leaves a set's report out unless a test is marked report: the file runs in about 2½ minutes, not 9.
affects: testing
---

# The plot stage's tests without the report (live)

## Now holds

- In `tests/integration/test_plot_stage.py` the autouse fixture `no_report` replaces `bars.draw` (the bar graphs and the summary: pdflatex, then pdftoppm a call a page) with one that draws nothing, for every test not marked `report`. The numbers are measured and written as before. Measured on the lab PC: the report was about 10 s of every ~13 s test there, and the file took 518 s; it now takes 155 s, and the suite (`-m "not slow"`) 5 min 49 s instead of 11 min 54 s.
- The marker `report` (`pytest.ini`) draws the real report. The tests that read it carry it: the bar graphs and summary PNGs, `summary.html`, the summary scored by category, pdflatex failing, a set kept when its inputs are unchanged.
- An unreported test stamps its sets with another code hash (`statstable.code_hash`), so a later reported test never keeps a set that was drawn without its report: the scratch `results/` is shared across a session.
- `plugins.load` caches a plugin once a process, so the fixture patches that one module per test, through `monkeypatch`, never the module for good.

## Stable pages need

- testing: the `report` marker beside `slow`, and that test_plot_stage.py leaves the report out by default.
