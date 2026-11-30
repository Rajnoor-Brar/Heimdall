# P2 · mpl and the statistics on the engine

From [design plan 16's P2](../../design_plans/16_mpl_only/P2_switch.md), its steps moved here 2026-11-30 (this file owns them now). Shared rules: [mpl_common.md](../mpl_common.md).

**Why in this order:** the readers switch first while Paint still runs beside them, so every step can be compared against Paint's own output on the same pages. P3 deletes only what P2 has left unused.

**Verified when:**
- `PYT tests/runner tests/integration -m 'not slow'` passes with Paint still built.
- The fixture work dir's mpl pages equal P0.5's hashes.
- The copy, redrawn and re-measured: each mpl page matches P0.4's hash (but `best` pages, listed), and `statistics.csv` and `statistics.json`'s numbers match the old to 1e-12, with the same ranks.

## Steps

### P2.1 The page document cites YODA (S)
- **Acceptance:**
  - Each page document's `curve`, `band` and `data` entries name the YODA file and the YODA path (`{"yoda": …, "path": …, "raw": …}`), beside the ROOT names Paint still reads (`file`, `object`). Both are written until P3 removes the ROOT ones.
  - The engine reads only the YODA ones.
- **Check:** `PYT tests/runner/test_plot.py -k document`.
- **Files:** `framework/runner/plot_pages.py` (`:542-546`, `:647`, `:725`), `plot.py:135`.
- **Seam:** a page document written for the fixture work dir.
- **Blocked by:** P1.7.
- **Log:** 2026-12-01: `c4bc68f`.

### P2.2 mpl reads `PageNumbers` (M)
- **Acceptance:**
  - `backend._inputs` and `_figure` take the engine's arrays: curves, data, bands, voids, normalisation, windows, legend, ratios.
  - `transforms.py` is no longer imported, and `on_bins` and `ratio_window` call the engine.
  - mpl's pages are byte-identical to P0.5's on the fixture work dir, except pages with `legend.position = "best"`. Those now use matplotlib's `loc="best"` (Q7), are listed in `changed.txt`, and are read at the ⏸.
- **Check:** `PYT tests/runner/test_plot.py tests/integration/test_one_meaning.py`, plus `sha256sum` against the recorded list.
- **Files:** `framework/plot/mpl/backend.py`.
- **Seam:** a page drawn → its bytes.
- **Blocked by:** P2.1.
- **Log:** 2026-12-01: `dbcea08`. 32 of the fixture's 34 mpl pages byte-identical; the 2 that change are the data page's ratio window (V472, Paint's own).

### P2.3 The plot stage calls the engine (M)
- **Acceptance:**
  - `plot._draw` computes `PageNumbers` for every page in-process, writing `ranges.json` and `stats.json` beside each, then Paint (while `root` is still a backend), then mpl.
  - `page.ranges` is filled from the engine, never from Paint's file.
  - `_with_statistics` (legend metric) reads the engine's statistics.
- **Check:** `PYT tests/integration/test_plot_stage.py`.
- **Files:** `framework/runner/plot.py` (`_draw`, `_with_statistics`), `plot_figures.Page` (a `numbers` field in place of `ranges`).
- **Seam:** the plot stage on the fixture work dir.
- **Blocked by:** P2.2.
- **Log:** 2026-12-01: `82b5b84`.

### P2.4 Heat maps and metric pages (S)
- **Acceptance:**
  - A heat map's ranges and refusal (`heatmapRefusal`, `SetRangeUser`'s widening to whole bins) come from `engine/heat.py`, read from the YODA Histo2D or Estimate2D.
  - Metric pages (`plot.metric_pages`) read the converted YODA, not its `.root` twin (`plot.py:121`).
- **Check:** `PYT tests/integration/test_paint.py -k heat`, `tests/runner/test_plot.py -k metric`.
- **Files:** `engine/heat.py`, `framework/runner/plot.py:91-145`.
- **Seam:** a heat map page and a metric page drawn.
- **Blocked by:** P2.3.
- **Log:** 2026-12-01: `e462fd5`.

### P2.5 The stats stage calls the engine (S)
- **Acceptance:**
  - `measure.py` gets the numbers from `engine.page.numbers` (Paint's `--ranges-only` no longer run), and writes the same `stats.json`.
  - `statstable.stamp_of` hashes those files as before. The code hash now includes `framework/plot/engine/*.py` (`CODE_FILES`), so every set is measured once more, and that is expected.
- **Check:** `PYT tests/runner/test_statstable.py tests/integration/test_plot_stage.py -k stats`.
- **Files:** `framework/runner/measure.py`, `statstable.py:28`.
- **Seam:** a set measured → `statistics.csv`.
- **Blocked by:** P2.3.
- **Log:** 2026-12-01: `a6a2ba6`.

### P2.6 No new ROOT merges (S)
- **Acceptance:**
  - `plot_pages` no longer calls `merge` or `convert`, once nothing reads a `.root` (only Paint did, and Paint is now told to skip: `backend = "mpl"` is the effective default from here, `root` refused in P3).
  - Raw entries for `min_entries` are read from YODA's `/RAW` objects (`plot_data.raws_of`).
- **Check:** `PYT tests/integration/test_plot_stage.py`; a fresh drawing writes no `*.root` under `results/`.
- **Files:** `framework/runner/plot_pages.py:81-98`, `:177`, `:604-607`; `plot_figures.backends` (default `mpl`).
- **Seam:** the plot stage's outputs.
- **Blocked by:** P2.3, P2.4.
- **Log:** 2026-12-01: `412d7cc`. Fast suite: 3764 passed, 2 failed (docs): the MAP, regenerated in the commit, and `stable/internals/plot-backends.md`, which names the deleted `mpl/transforms.py` (a stable page: left for the developer, see the ⏸).

### P2.7 The copy, end to end (S)
- **Acceptance:**
  - The copy is redrawn and re-measured with this code: mpl hashes equal to P0.4's, statistics equal.
  - Times logged against `times.txt`.
  - A note for the developer in `Notes.md`: where the copy is, and what to compare (the pages, `summary.pdf`, `heimdall rank`).
- **Check:** `forge/scratch/mpl-only/compare.py --full`.
- **Files:** scratch; `.plans/Notes.md`.
- **Seam:** the copy.
- **Blocked by:** P2.1–P2.6.
- **Log:** 2026-12-01: scratch only (`draw_new.sh`, `compare_full.py`). 984 of 984 mpl pages equal P0.4's hashes; `statistics.csv` byte-identical in all 3 sets, `statistics.json` equal; plot 146 s, restat 175 s (`times.txt`). Note in `.plans/Notes.md`.

**⏸ Here.** The developer compares; P3 waits for the word.
