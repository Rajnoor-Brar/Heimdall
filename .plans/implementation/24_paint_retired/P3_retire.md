# P3 · Paint retired

From [design plan 16's P3](../../design_plans/16_mpl_only/P3_retire.md), its steps moved here 2026-11-30 (this file owns them now). Shared rules: [mpl_common.md](../mpl_common.md).

**Verified when:**
- The fast suite, then the slow suite, pass at the last commit (work.md § The suites).
- `grep -rniE "paint|THist|TGaxis|yd2rt" framework/runner/plot* framework/plot framework/stats` names only history lines.
- `heimdall check` on the fixture work dir passes, and refuses a document holding `[plot] backend` as an unknown key.

## Steps

### P3.1 The style leaves `src/Apps/Paint` (S)
- **Acceptance:**
  - `base.toml` and `markers.toml` move with `git mv` to `framework/plot/style/`; `markers.toml` loses its `root` column.
  - The header comments no longer name Paint.
  - Every reader is changed: `plot_style.py:41-42` and `:67-69`, `mpl/backend.py:66-69`, docs generation.
- **Check:** `PYT tests/runner/test_layers.py tests/runner/test_plot.py`; `heimdall docs` regenerates with no diff but the paths.
- **Files:** the two TOMLs; `framework/runner/plot_style.py`, `framework/plot/mpl/backend.py`, `framework/runner/docs.py`.
- **Seam:** a style dump (`heimdall plot --style`) before and after, the same.
- **Blocked by:** ⏸.
- **Log:** 2026-12-01: the marker and parse-once tests failed on the old layout (`names['circle']` held `root`; no `framework/plot/style/base.toml`), pass after. The step's check: 908 passed, 2 failed (`test_docs`, the stable pages: Implementation_Issues). The style dump is the same.

### P3.2 `[plot] backend` retired (S)
- **Acceptance:**
  - The key is out of `run.toml`, so reading it is an ordinary unknown-key error, the house's rule for a retired form (`tests/runner/test_config.py:300`, which already holds `backend yoda`). The explain page for `[plot]` says that matplotlib draws every page.
  - `plot_figures.BACKENDS`, `backends()` and `backend()` are removed; mpl is imported directly. `sweep_sets.RESERVED_SETS` keeps `root` and `mpl`, since old Runs have those folders.
- **Check:** `PYT tests/runner/test_config.py -k retired tests/runner/test_plot.py` (a `backend root` case added to `test_a_retired_form_is_an_ordinary_error`).
- **Files:** `framework/schema/run.toml:676-685`, regenerated schema; `framework/runner/plot_figures.py:18`, `:186-200`; `plot_checks.py:27`; `config_check.py`.
- **Seam:** `heimdall check` on a document holding the key.
- **Blocked by:** P3.1.
- **Log:** 2026-12-01: the three `backend` cases of `test_a_retired_form_is_an_ordinary_error` failed on the old schema (the key was known), pass after. The step's check: 292 passed (test_config, test_plot, test_palettes, test_layers_of_a_study); `heimdall check` on a fixture copy holding `backend = "root"` says `unknown key 'backend'` with the known keys. The integration tests that drew with Paint (`test_plot_stage`, 30 of them, and test_report_draw) are rewritten for one drawer in P3.3, whose check they are.

### P3.3 Pages at `plots/<set>/…` (M)
- **Acceptance:**
  - Pages go to `plots/[<set>/]<rel>` and `compare/<name>/…`, with no `root/` or `mpl/` level.
  - `index.html` sits beside them. Readers follow: `report_sources.BACKENDS`, the sheet class (`plot.py:442-486`), `write_index`, `write_sets_index`, `house_render`, `heimdall open`.
  - An old Run's `root/` and `mpl/` folders are left alone and listed by `heimdall clean` as removable.
- **Check:** `PYT tests/integration/test_plot_stage.py tests/integration/test_report_draw.py tests/runner/test_plot_tree.py`.
- **Files:** `framework/runner/plot.py` (`for_backend`, `_draw`, `sheet`), `plot_pages.py:528`, `report_sources.py:38`, `house_render.py`, `clean`'s module.
- **Seam:** the fixture work dir's `results/` tree.
- **Blocked by:** P3.2.
- **Log:** 2026-12-01: `test_draw_writes_every_page` failed on the old tree (pages under `mpl/`), and the report table's retired `backend` case on the old schema; both pass after. The step's check: 161 passed (test_plot_stage 66 fast and its slow, test_report_draw, test_plot_tree); report and house tests 54 and 31. `test_report_draw`'s bus test failed every other session: its fixture now clears the reports root's copy (Implementation_Notes). `house_render` and `heimdall open` read no page path, so nothing there changed.

### P3.4 Paint's path deleted from the runner (S)
- **Acceptance:**
  - Removed: `plot._paint`, `_paint_batch`, `_why`, `PAINT_BATCH`; the `fallback` argument and G6's rescue (`draw`, `_draw`, `report`'s caller); `plot_data.merge`, `convert`, `root_name`; `plot_style.for_root` and `root_text`; `house_status`'s Paint rows; the `Paint.exe` checks (`plot.py:287-289`, `:318-320`).
  - The ROOT keys go from the page document.
- **Check:** `PYT tests/runner -m 'not slow'`; `python -X importtime framework/bin/run where` shows nothing new.
- **Files:** `framework/runner/plot.py`, `plot_data.py`, `plot_style.py`, `house_status.py`, `report_*.py` (the fallback's callers), `measure.py`.
- **Seam:** the fast suite.
- **Blocked by:** P3.3.
- **Log:** 2026-12-01: tests that failed on the old code and pass after: the report's figure CSV read from a round-24 document (`point`, `path`; test_report_build), `test_a_drawing_merges_and_converts_nothing` (no `merge`, `convert`, `root_name`; no ROOT key in a document), the documents' `point` and LaTeX labels (test_plot_stage, 12 cases rewritten from Paint's keys and TLatex). `python -X importtime framework/bin/run where`: the same modules before and after (`report_plan` no longer imports `plot`). Fast suite: tests/runner all pass but the three stable-docs cases (Implementation_Issues); tests/integration not slow: test_plot_stage 66 passed, and test_paint.py's 110 fail as since P3.1 (deleted or moved in P3.6). test_report_draw and test_heimdall_plot (slow): 11 passed. `house_status` had no Paint rows (searched: none in house_*.py, doctor.py).

### P3.5 `overlay` without ROOT (S)
- **Acceptance:**
  - `overlay` draws through the engine and mpl. A `.root` input is read with uproot: a TH1 or TGraph as a curve, a merged sweep's folders as a curve per point (Q3). `overlay._root_curves` is rewritten on uproot.
  - `--style FILE` lies over `framework/plot/style/base.toml`.
- **Check:** `PYT tests/runner/test_plot.py -k overlay` (cases added: a YODA overlay, a `.root` TH1 overlay through uproot, a merged sweep's `.root`).
- **Files:** `framework/runner/overlay.py`, `cli_parse.py:213-219` (help words).
- **Seam:** `heimdall overlay` on the fixtures.
- **Blocked by:** P3.4.
- **Log:** 2026-12-01: the overlay tests (tests/integration/test_heimdall_plot.py, where `heimdall overlay`'s are; test_plot.py has none) failed on the old code (4 of 5; Paint cannot draw since P3.1), pass after: two YODA files, a TH1 written with uproot, a TGraphAsymmErrors made with PyROOT, App_yd2rt's merged sweep, `--style` over the base (50 dpi), the CLI. 7 passed. Committed before P3.4, which deletes `_paint` and `merge` that the old overlay called (Implementation_Notes).

### P3.6 Paint's files and tests deleted (S)
- **Acceptance:**
  - Deleted: `src/Apps/Paint/` (now only C++), `tests/cxx/test_paint_*.cc`, `tests/integration/test_paint_bins.py`, and `test_paint.py`'s arithmetic tests (P1 holds them).
  - `test_paint.py`'s drawing tests (overflow marks read from the SVG, formats, exit codes) become `tests/runner/test_mpl_drawing.py` against mpl.
  - `test_one_meaning.py` becomes `test_style_read.py`: every `base.toml` key is read by mpl, and changing it changes a drawn page.
  - `$HEIMDALL_APPS/Paint.exe` is **left** in Himinbjorg's `apps/`. `apps/` is live, read by every checkout (invariants § Never), and an older checkout still draws with it. The round's report names it for the developer to delete when no checkout needs it.
- **Check:** `make -n` lists no Paint; `PYT tests/runner -m 'not slow'`.
- **Files:** as listed; `Makefile` needs nothing (it globs `src/Apps/*/main.cc`).
- **Seam:** the fast suite.
- **Blocked by:** P3.5.
- **Log:** 2026-12-01: deleted `src/Apps/Paint/` (so `src/Apps/` is gone), `tests/cxx/test_paint_scale.cc`, `test_paint_statistics.cc`, `tests/integration/test_paint.py`, `test_paint_bins.py`, `test_one_meaning.py`. New `tests/runner/test_mpl_drawing.py` (24: formats, a failed page counted, heat-map colours, band alpha, background, palette, aspect, symlog and logit, a voided gap's fill, the titles, the right ratio, the legend out right; each read back from the saved PNG, SVG or PDF), `tests/runner/test_style_read.py` (slow, 57: every `base.toml` key changes a drawn page, or is listed as read by nothing), `test_line_width.py` moved to tests/runner on mpl alone (3). They fail on the old code by import (`test_style_read`'s `draw` and the mpl-only line widths need P3.2's one drawer; `test_mpl_drawing`'s pages need P3.4's documents). `test_plot_stage.BUILT` now needs App_yd2rt.exe alone (it needed Paint.exe, so these tests would skip once Paint.exe is removed); `test_detached_runs` expects `plot (mpl)` and drops its Paint pgrep. Comments citing Paint's sources say they are deleted. `make -n` (sourced): nothing to be done, no Paint line. Fast suite (`tests -m 'not slow'`, test_docs aside): 2987 passed, 3 skipped. test_docs: the five stable-page failures (Implementation_Issues; P3.6 adds `paint.md` and `plots-statistics.md`). ruff, mypy clean; `make -s docs` regenerates MAP. test_detached_runs' three drawing tests (slow): 3 passed. Committed f549f18.

### P3.7 Your work dirs (S, only with Q6's yes)
- **Acceptance:**
  - `forge/rewrites/mpl_only.py` (work.md § Rewriting a work dir) removes `backend = …` lines and renames ROOT keys (P4's, if P4 runs in the same round; otherwise P4 does its own).
  - It runs as a dry run first, then for real on the developer's word, with backups.
- **Check:** its `--verify` on each work dir; `heimdall check` there.
- **Files:** `forge/rewrites/mpl_only.py` (outside the repo).
- **Seam:** the work dirs' documents.
- **Blocked by:** P3.2.
- **Log:** 2026-12-01, dry run only; **the real write waits for the developer's word.** `forge/rewrites/mpl_only.py` (records and backups in `forge/rewrites/mpl_only/`, `forge/backups/mpl_only/`) deletes `[plot] backend` lines in configs/, Runs' snapshot configs (their snapshot.toml digests recomputed) and results' `plot.toml`; it lists any other TOML naming `backend` and leaves it (Heimdall reads no deck). Seam (a work dir in forge/scratch): a by-hand file blocks the write; a `backend =` inside a multi-line string is kept; written with a backup of exactly the four files; `--verify` passes. Dry run, record `20261201-124551`: the first work dir has 355 files (9 configs, 212 snapshot configs, 134 plot documents; 138 snapshot digest files), none by hand, its deck left; the second has none, its archived deck left. Today's code refuses 146 of the first's 163 errands and plot documents for `backend`; 13 errands are refused for older reasons (`[prelim]`, `exclude`, imports), which the rewrite does not touch. No identity hashes `[plot]` (identity_parts), so no point reruns.

### P3.8 Docs (M)
- **Acceptance:**
  - New live docs `docs/live/plot-engine.md` (the engine, its order, `PageNumbers`, the method record) and `docs/live/drawing.md` (one drawer, the page tree, the pool once P4 lands), each `affects:` the stable pages they replace: `internals/paint.md`, `plot-backends.md`, `extending.md` § A plot backend, `guide/overlay.md`, `guide/plots-style.md`, `layout.md`, `plot-stage.md`, `decisions/plots.md` § backends.
  - `MAP.md` regenerated.
  - Issues closed or reworded: I-162 moot; I-185 and I-195 mpl only; I-148 closes (Paint's totals are gone, `stats/` is the one source); I-200's Paint parts moot. Round 17's line in the implementation index is rewritten accordingly (Q23).
- **Check:** `PYT tests/runner/test_docs.py`; `heimdall docs --drift`.
- **Files:** `docs/live/*.md`, `docs/MAP.md`, `.plans/Issues.md`, `.plans/implementation/00_Index.md`.
- **Seam:** the docs tests.
- **Blocked by:** P3.6.
- **Log:** 2026-12-01: `docs/live/engine.md` (round 23's `live-engine`, the plan's `plot-engine.md`: one owner) brought to round 24 (YODA names alone, no merge or conversion, Paint's sources deleted); `drawing.md` holds P3.2–P3.6. Issues: I-162 deleted (moot); I-185 mpl only; I-195 reworded (nothing refuses those values since Paint went); I-200's Paint parts removed; **I-148 reworded, not closed**: the plan said `stats/` is the one source, but `stats/table.statistics_of` reads the five totals from the engine's `stats.json` (Paint's arithmetic, ported), so they are still made twice (Implementation_Issues). Round 17's index line rewritten (Q23). Comments and the schema's texts no longer say Paint draws, reads or writes (`run.toml`'s "both backends", "a folder per backend", "Paint's and mpl's pages"; `report.toml`'s font); citations of Paint's rules stay, in the past tense. `make -s schema`, `make -s docs` regenerate the settings references and MAP. `heimdall docs --drift`: lists the stable pages whose code moved, as expected before a crystallise. test_docs: the five stable-page failures. Fast suite: 2987 passed, 3 skipped. ruff, mypy clean.
