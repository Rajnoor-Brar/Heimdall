# Implementation Issues

Each finding left open: its output, its step, and what it blocks.

- **2026-12-01, P3.1 on (all steps), open: stable pages name what this round moves or deletes.** `tests/runner/test_docs.py::test_the_code_a_page_names_exists` reads each stable page's `code:`, and stable pages are not edited unordered (mpl_common § Never). It failed first at round 23 P2.2 (`stable/internals/plot-backends.md` names `framework/plot/mpl/transforms.py`), and after P3.1 also `stable/guide/plots-style.md` (`src/Apps/Paint/base.toml`); P3.6's deletions add every stable page naming Paint's files. Each is said in a live doc's **Stable pages need**, which wins until crystallised (work.md), but the test does not read live docs. Blocks no step; blocks the round's "both suites pass" until the developer orders a crystallise, or says how the test should treat a page a live doc `affects`.
```
FAILED tests/runner/test_docs.py::test_the_code_a_page_names_exists[stable/guide/plots-statistics.md]   (P3.6: src/Apps/Paint/Transform.hh)
FAILED tests/runner/test_docs.py::test_the_code_a_page_names_exists[stable/guide/plots-style.md]
FAILED tests/runner/test_docs.py::test_the_code_a_page_names_exists[stable/internals/paint.md]   (P3.6: Paint's five sources)
FAILED tests/runner/test_docs.py::test_the_code_a_page_names_exists[stable/internals/plot-backends.md]
FAILED tests/runner/test_docs.py::test_every_relative_link_resolves[docs/stable/internals/plot-backends.md]   (P3.2: its link to settings-plot's #backend)
```
- **2026-12-01, P3.4, open: a drawing's log folder (V204) has no writer.** `plot_data.failure_log` wrote a failed program's output (Paint's batch, App_yd2rt's conversion and merge) into `records/<A>/<E>/<R>/logs/plot/`; no program runs since P3.4, and mpl's failures are said with their why, not logged. `_LOGS`, `logs_of`, `failure_log` and the report's "the drawing's log: …" hints stay. Your call: mpl writes a failed page's traceback there, or V204 is retired with them. Blocks nothing.
- **2026-12-01, P3.4, open: `framework/schema/latex.toml`'s `[tlatex]` table is read by nothing.** It held the LaTeX → TLatex commands `labels.tlatex` used. A work dir's `latex.toml` may set entries under it (`labels._latex` refuses a table the shipped file lacks), so removing it would break such a file: left until you say. Blocks nothing.

- **2026-12-01, P3.8, open: I-148 does not close.** The plan (P3.8) says Paint's totals are gone and `stats/` is the one source. The code: `stats/table.statistics_of` reads `area`, `ref_area`, `cmp_area`, `abs_area`, `chi2` and the ratio sums from the engine's `stats.json`, which is Paint's arithmetic ported (round 23), and `stats/metrics` computes the same from the measured bins. The duplication outlived Paint. I-148 is reworded and left open for the developer.
