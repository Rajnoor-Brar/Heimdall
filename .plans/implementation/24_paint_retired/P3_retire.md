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
- **Log:**

### P3.2 `[plot] backend` retired (S)
- **Acceptance:**
  - The key is out of `run.toml`, so reading it is an ordinary unknown-key error, the house's rule for a retired form (`tests/runner/test_config.py:300`, which already holds `backend yoda`). The explain page for `[plot]` says that matplotlib draws every page.
  - `plot_figures.BACKENDS`, `backends()` and `backend()` are removed; mpl is imported directly. `sweep_sets.RESERVED_SETS` keeps `root` and `mpl`, since old Runs have those folders.
- **Check:** `PYT tests/runner/test_config.py -k retired tests/runner/test_plot.py` (a `backend root` case added to `test_a_retired_form_is_an_ordinary_error`).
- **Files:** `framework/schema/run.toml:676-685`, regenerated schema; `framework/runner/plot_figures.py:18`, `:186-200`; `plot_checks.py:27`; `config_check.py`.
- **Seam:** `heimdall check` on a document holding the key.
- **Blocked by:** P3.1.
- **Log:**

### P3.3 Pages at `plots/<set>/…` (M)
- **Acceptance:**
  - Pages go to `plots/[<set>/]<rel>` and `compare/<name>/…`, with no `root/` or `mpl/` level.
  - `index.html` sits beside them. Readers follow: `report_sources.BACKENDS`, the sheet class (`plot.py:442-486`), `write_index`, `write_sets_index`, `house_render`, `heimdall open`.
  - An old Run's `root/` and `mpl/` folders are left alone and listed by `heimdall clean` as removable.
- **Check:** `PYT tests/integration/test_plot_stage.py tests/integration/test_report_draw.py tests/runner/test_plot_tree.py`.
- **Files:** `framework/runner/plot.py` (`for_backend`, `_draw`, `sheet`), `plot_pages.py:528`, `report_sources.py:38`, `house_render.py`, `clean`'s module.
- **Seam:** the fixture work dir's `results/` tree.
- **Blocked by:** P3.2.
- **Log:**

### P3.4 Paint's path deleted from the runner (S)
- **Acceptance:**
  - Removed: `plot._paint`, `_paint_batch`, `_why`, `PAINT_BATCH`; the `fallback` argument and G6's rescue (`draw`, `_draw`, `report`'s caller); `plot_data.merge`, `convert`, `root_name`; `plot_style.for_root` and `root_text`; `house_status`'s Paint rows; the `Paint.exe` checks (`plot.py:287-289`, `:318-320`).
  - The ROOT keys go from the page document.
- **Check:** `PYT tests/runner -m 'not slow'`; `python -X importtime framework/bin/run where` shows nothing new.
- **Files:** `framework/runner/plot.py`, `plot_data.py`, `plot_style.py`, `house_status.py`, `report_*.py` (the fallback's callers), `measure.py`.
- **Seam:** the fast suite.
- **Blocked by:** P3.3.
- **Log:**

### P3.5 `overlay` without ROOT (S)
- **Acceptance:**
  - `overlay` draws through the engine and mpl. A `.root` input is read with uproot: a TH1 or TGraph as a curve, a merged sweep's folders as a curve per point (Q3). `overlay._root_curves` is rewritten on uproot.
  - `--style FILE` lies over `framework/plot/style/base.toml`.
- **Check:** `PYT tests/runner/test_plot.py -k overlay` (cases added: a YODA overlay, a `.root` TH1 overlay through uproot, a merged sweep's `.root`).
- **Files:** `framework/runner/overlay.py`, `cli_parse.py:213-219` (help words).
- **Seam:** `heimdall overlay` on the fixtures.
- **Blocked by:** P3.4.
- **Log:**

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
- **Log:**

### P3.7 Your work dirs (S, only with Q6's yes)
- **Acceptance:**
  - `forge/rewrites/mpl_only.py` (work.md § Rewriting a work dir) removes `backend = …` lines and renames ROOT keys (P4's, if P4 runs in the same round; otherwise P4 does its own).
  - It runs as a dry run first, then for real on the developer's word, with backups.
- **Check:** its `--verify` on each work dir; `heimdall check` there.
- **Files:** `forge/rewrites/mpl_only.py` (outside the repo).
- **Seam:** the work dirs' documents.
- **Blocked by:** P3.2.
- **Log:**

### P3.8 Docs (M)
- **Acceptance:**
  - New live docs `docs/live/plot-engine.md` (the engine, its order, `PageNumbers`, the method record) and `docs/live/drawing.md` (one drawer, the page tree, the pool once P4 lands), each `affects:` the stable pages they replace: `internals/paint.md`, `plot-backends.md`, `extending.md` § A plot backend, `guide/overlay.md`, `guide/plots-style.md`, `layout.md`, `plot-stage.md`, `decisions/plots.md` § backends.
  - `MAP.md` regenerated.
  - Issues closed or reworded: I-162 moot; I-185 and I-195 mpl only; I-148 closes (Paint's totals are gone, `stats/` is the one source); I-200's Paint parts moot. Round 17's line in the implementation index is rewritten accordingly (Q23).
- **Check:** `PYT tests/runner/test_docs.py`; `heimdall docs --drift`.
- **Files:** `docs/live/*.md`, `docs/MAP.md`, `.plans/Issues.md`, `.plans/implementation/00_Index.md`.
- **Seam:** the docs tests.
- **Blocked by:** P3.6.
- **Log:**
