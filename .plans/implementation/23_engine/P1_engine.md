# P1 · The numpy engine

From [design plan 16's P1](../../design_plans/16_mpl_only/P1_engine.md), its steps moved here 2026-11-30 (this file owns them now). Shared rules: [mpl_common.md](../mpl_common.md).

**Where:** `framework/plot/engine/`, a package of plain functions over numpy arrays. It imports numpy, and yoda in `load.py` alone. It never imports matplotlib or the runner's drawing modules; `runner.errors` and `runner.hepfiles` are allowed, as `mpl/transforms.py` uses them today. Its rank sits below `runner/plot*.py`; the rank check (`test_imports`) gets its line.

**The port's order is Paint's** (`main.cc` `one()`, paint.md § A page): load → void → align → normalise → envelope → x range and gutter → statistics span → explicit x ends → logit x → y range → explicit y ends → logit y → legend → statistics → ratio.

**Verified when:** `PYT tests/runner/test_engine*.py` passes against every golden. On the copy, `forge/scratch/mpl-only/compare.py` finds every page's answers equal: ranges and legend exactly (floats to 1e-9 relative), ratio and statistics to 1e-12 relative, NaN for NaN.

## Steps

### P1.1 `Series` and loading (M)
- **Acceptance:**
  - `load.series(yoda_file, path, *, data=False, raw=None) -> Series`, where `Series` is a frozen dataclass of float64 arrays `lo, hi, y, err, err_lo, err_hi, raw` plus `label`.
  - A Histo1D, Estimate1D or Scatter2D gives what yd2rt + Paint gave (golden `loaded`). That includes the density convention yd2rt applies, found from the goldens, not assumed. Data's `err` is the mean of the low and high errors (Q20); `err_lo` and `err_hi` are kept.
  - Files are read once per drawing: a `Reader` caches `yoda.read` per file, keyed by path and mtime.
- **Check:** `PYT tests/runner/test_engine_load.py`.
- **Files:** `framework/plot/engine/__init__.py`, `series.py`, `load.py`; `tests/runner/test_engine_load.py`.
- **Seam:** `load.series` against golden `loaded`.
- **Blocked by:** P0.3.
- **Log:** 2026-12-01: `aeae42f`. 84 pages' `loaded` equal exactly (heat maps and refusals aside).

### P1.2 Void, align, normalise, envelope (S)
- **Acceptance:**
  - `transform.void_mask(curves, void_empty, min_entries)`, `apply_void`, `align_to(data, mc) -> Series | None`, `normalise`, `envelope(central, members) -> Series | None`, each as `Transform.hh:37-128`, including `close()`'s 1e-9 tolerance.
  - Warnings returned as strings (Paint's words), never printed.
- **Check:** `PYT tests/runner/test_engine_transform.py`.
- **Files:** `engine/transform.py`; the test file.
- **Seam:** each function on the goldens' `loaded` inputs, against `ranges.voided`, `data_bins` and `data_x`.
- **Blocked by:** P1.1.
- **Log:** 2026-12-01: `f75c3a2`; the golden comparisons in `7e77184`.

### P1.3 Ranges (S)
- **Acceptance:**
  - `ranges.auto(all, pad)`, `full`, `x_with_gutter`, `y_range` (with `root_range`, ROOT's choice ported as Paint wrote it: `Transform.hh:176-196`), `limited`, `inside_logit`.
- **Check:** `PYT tests/runner/test_engine_ranges.py`.
- **Files:** `engine/ranges.py`; the test file.
- **Seam:** golden `ranges.x`, `y`, `largest`, `x_tool`, `y_tool`.
- **Blocked by:** P1.2.
- **Log:** 2026-12-01: `0e9490c`; the golden comparisons in `7e77184`.

### P1.4 Scales (XS)
- **Acceptance:**
  - `scales.Scale(kind, linear)` with `to`, `back`, `scaled(series, sx, sy)`, symlog and logit as `Transform.hh:398-447`.
  - The tick functions (`ticksOf`, `tickLabel`) are **not** ported: matplotlib's own locators draw those axes, as mpl does today.
- **Check:** `PYT tests/runner/test_engine_scales.py`, which also takes `tests/cxx/test_paint_scale.cc`'s cases.
- **Files:** `engine/scales.py`; the test file.
- **Seam:** values against the C++ test's numbers.
- **Blocked by:** none.
- **Log:** 2026-12-01: `fc6f84e`.

### P1.5 Ratio and statistics (M)
- **Acceptance:**
  - `ratio.rebinned`, `weighted`, `ratio_of(curve, reference)` with YODA's `safeDiv` (the reference's zero gives NaN, as Paint).
  - `stats.statistics(s, ref, lo, hi, logx) -> Statistics` with `measured` rows, as `Transform.hh:352-395`. The loops become masked numpy sums over the bins inside the span. numpy sums pairwise, Paint's loop sums in sequence, so the last bits may differ: P1's 1e-12 tolerance is for that. If a golden ever needs exact equality, `np.cumsum(x)[-1]` reproduces the sequential order.
- **Check:** `PYT tests/runner/test_engine_stats.py`, which also takes `tests/cxx/test_paint_statistics.cc`'s cases.
- **Files:** `engine/ratio.py`, `engine/stats.py`; test files.
- **Seam:** golden `ratio` and `stats`, to 1e-12.
- **Blocked by:** P1.2.
- **Log:** 2026-12-01: `8dee026`; the golden comparisons in `7e77184`.

### P1.6 The `auto` legend place (XS)
- **Acceptance:**
  - `legend.auto(ref, x, y, logx, logy)` as `autoLegend` (`Transform.hh:260-318`).
  - `best` is not ported: matplotlib's own `loc="best"` places it from P2 on (Q7, answered 2026-11-30). `ranges.json`'s `legend` says `"best"` for such pages.
- **Check:** `PYT tests/runner/test_engine_legend.py`.
- **Files:** `engine/legend.py`; the test file.
- **Seam:** golden `ranges.legend` for `auto` pages.
- **Blocked by:** P1.3, P1.4.
- **Log:** 2026-12-01: `7e77184` with P1.7.

### P1.7 `PageNumbers` and `numbers(page)` (M)
- **Acceptance:**
  - `page.numbers(page: runner Page, reader) -> PageNumbers` runs the whole order.
  - `PageNumbers` is frozen, holding: `curves`, `data`, `bands`, `x`, `y`, `span`, `largest`, `voided`, `data_bins`, `data_x`, `x_tool`, `y_tool`, `legend`, `ratios`, `statistics`, `warnings`, and `method`. The `method` names each choice made: the void rule and the bins voided, the alignment, the normalisation, the gutters, ROOT's range or an explicit end, the legend's rule.
  - `to_ranges_json()` and `to_stats_json()` give Paint's files field for field, numbers written as Paint's `exact()` writes them (`main.cc:86`). A heat map gives `{"heatmap": true}`, its own ranges done in P2.4.
- **Check:** `PYT tests/runner/test_engine_page.py`: every golden's page in, its `ranges`, `ratio` and `stats` out, compared as P1's tolerances say.
- **Files:** `engine/page.py`; the test file.
- **Seam:** the page document → its JSON files, the seam stats/ and mpl read today.
- **Blocked by:** P1.1–P1.6.
- **Log:** 2026-12-01: `7e77184`. 435 engine tests pass; P1's fast suite: 3763 passed, 3 skipped (7m07s). ruff clean.

### P1.8 The copy compared, and timed (S)
- **Acceptance:**
  - `forge/scratch/mpl-only/compare.py` runs `numbers()` on every page of the copy (its Page objects rebuilt by the runner's `pages()`), comparing to P0.4's answers.
  - Zero differences, or each listed with its page and field and the step blocked.
  - The engine's time for all pages is logged beside Paint's `--ranges-only` time; it decides the "Not yet specified" line on vectorising.
- **Check:** the script's last line `0 differences in N pages`.
- **Files:** scratch.
- **Seam:** the copy.
- **Blocked by:** P1.7, P0.4.
- **Log:** 2026-12-01: `compare.py`: 0 differences in 492 pages (and 0 in the 88 goldens). Engine 0.59 s against Paint `--ranges-only` 67.33 s for the 492 (one process a page), load about 2: no vectorising needed.
