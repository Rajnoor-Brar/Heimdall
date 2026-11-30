# P0 · Paint's answers, recorded

From [design plan 16's P0](../../design_plans/16_mpl_only/P0_goldens.md), its steps moved here 2026-11-30 (this file owns them now). Shared rules: [mpl_common.md](../mpl_common.md).

**Why:** after P3 there is no Paint to ask. Its answers are the port's specification, and they must be captured before anything changes.

**Verified when:** every branch of `Transform.hh` and of `main.cc`'s `one()` has at least one golden, the coverage table below is filled, and the real Run's copy has its answers and its mpl pages' hashes in scratch.

**What Paint gives that can be recorded:**
- `--dump-ranges`: `x`, `y`, `largest`, `voided`, `data_bins`, `data_x`, `x_tool`, `y_tool`, `legend`.
- `--dump-ratio`: each curve's ratio values and errors.
- `<page>.stats.json`: written by `--ranges-only`, with the `measured` rows.
- `--dump-style`: the merged style.
- Each curve as Paint loaded it: read here with uproot (in the stack) from the yd2rt file Paint read. Paint has no dump of its own for this.

## Steps

### P0.1 A script that asks Paint everything (S)
- **Acceptance:**
  - `forge/scratch/mpl-only/goldens.py PAGE.toml…` writes one JSON per page: `{ranges, ratio, stats, style, loaded}`. `loaded` is each curve's and the data's `lo`, `hi`, `y`, `err`, `raw`, read with uproot from the very objects the page document names.
  - The script records the page document and its inputs' sha256.
  - It writes nothing outside `forge/scratch/`.
- **Check:** run it on one fixture page; `python -m json.tool` reads its output.
- **Files:** `forge/scratch/mpl-only/goldens.py` (outside the repo's package, so not committed).
- **Seam:** Paint's command line.
- **Blocked by:** the gate.
- **Log:** 2026-12-01: `goldens.py` written; one page's JSON read by `json.tool`. Paint's `nan`/`-nan`/`inf` read as NaN/±Infinity, its text kept as `raw`. Writes `forge/scratch/` only.

### P0.2 Pages that cover every branch (M)
- **Acceptance:**
  - A fixture errand (`tests/fixtures/work/…`, one new file, `paint_coverage.toml`) whose sets give at least one page for each row of the coverage table.
  - Its YODA inputs are made by the existing test helpers (`v1_curve`, `small_page`'s inputs in `test_paint.py`), moved to `tests/support.py` so both the old and new tests use them.
- **Check:** `PYT tests/integration/test_plot_stage.py -k coverage` draws every page.
- **Files:** `tests/fixtures/work/…/paint_coverage.toml`, `tests/support.py`, `tests/integration/test_paint.py` (imports moved).
- **Seam:** the plot stage on the fixture work dir.
- **Blocked by:** P0.1.

| Branch | Where in Paint | Page |
|---|---|---|
| void_empty, min_entries (with /RAW) | `voidMask`, `applyVoid` | |
| curves of different binning: nothing voided, warned | `main.cc` void | |
| data aligned to a run of MC edges; data dropped | `alignTo` | |
| normalise = area, with bands | `normalise`, `envelope` | |
| band members of another binning: no band, warned | `envelope` | |
| auto_range with range_pad; full range | `autoRange`, `fullRange` | |
| x_gutter, linear and log | `xWithGutter` | |
| y_gutter: number, 0, "default" (ROOT's choice), log | `yRange`, `rootRange` | |
| explicit x_range, y_range ends; refused ends | `limited` | |
| symlog and logit on x and y; logit's open ends | `Scale`, `insideLogit` | |
| legend auto; best with ratio, header, between labels | `autoLegend`, `bestLegend` | |
| ratio against data; against the first curve; partial bin cover | `ratioOf`, `weighted` | |
| statistics: log x, a reference with zero bins, NaN bins | `statistics`, `rebinned` | |
| data as TGraphAsymmErrors (asymmetric errors averaged) | `load` | |
| a heat map (ranges `{heatmap: true}`, its refusal) | `heatmapRefusal` | |
| a metric page (`/statistic/…`, converted) | `plot.metric_pages` | |
| an overlay figure, a merged figure, a scan figure | `plot_pages` | |
- **Log:** 2026-12-01: 88 pages by a scratch generator (Implementation_Notes); every row of the table covered (the README lists them). The overlay, merged and scan figures come from `repo:tests/reference/` inputs.

### P0.3 The fixtures' goldens committed (S)
- **Acceptance:**
  - `tests/golden/paint/<set>__<page>.json` for each page of P0.2 (about 60 files, about 100 KB), with a `README.md`: they are Paint's answers of commit X, never regenerated (Q24).
  - Each golden holds the page document *as the engine will receive it*: YODA files and paths (from `Page.sources` and `variants`), not the ROOT names.
- **Check:** `git diff --stat` lists only `tests/golden/paint/`.
- **Files:** `tests/golden/paint/`.
- **Seam:** none (data).
- **Blocked by:** P0.2.
- **Log:** 2026-12-01: `c090626`; `git diff --stat` listed only `tests/golden/paint/`.

### P0.4 The real Run's copy (S)
- **Acceptance:**
  - I-168's copy (`~/Himinbjorg/forge/scratch/stats-profile/work/`, a real study's work dir copied whole, 783 MB) is copied again to `~/Himinbjorg/forge/scratch/mpl-only/copy/`, never touching the original or any real work dir. Its environment is the `HEIMDALL_*` root variables `tests/conftest.py` sets, each pointed into the copy, in a script `mpl-only/env.sh` (I-168's own `prof_env.sh` is lost). The Run is the one `stats-profile/measure.sh` names by `$REL`, the Run with the most pages if `$REL` cannot be recovered. It is drawn with `backend = ["root", "mpl"]` given by `-D` (never by editing the copy's errand).
  - `goldens.py` runs on every page, writing `answers/`.
  - Every drawn file's sha256 goes to `hashes.txt`, with PDF date metadata fixed. The time of a full drawing and a full stats stage goes to `times.txt`, with the load average.
- **Check:** `wc -l hashes.txt` equals the page count × formats.
- **Files:** scratch only.
- **Seam:** the plot and stats stages, run on the copy.
- **Blocked by:** P0.1.
- **Log:** 2026-12-01: copy made (778 MB), `env.sh` written; 492 pages answered on cores 6–7 in 3m40s. Drawing with both backends and the stats restat: see `times.txt` (in progress at this writing).

### P0.5 Determinism, so hashes compare (XS)
- **Acceptance:**
  - Today's mpl backend saves with `metadata={"CreationDate": None}` for PDF and `svg.hashsalt` fixed, so a redraw of an unchanged page is byte-identical. This changes nothing but the metadata.
- **Check:** draw the fixture work dir twice; `sha256sum` matches across the two.
- **Files:** `framework/plot/mpl/backend.py`.
- **Seam:** `tests/runner/test_plot.py` (a new test: two draws, same bytes).
- **Blocked by:** none (before P0.4, so the copy's hashes are stable).
- **Log:** 2026-12-01: `16d44d7`. A PDF's `CreationDate` and an SVG's `Date` dropped, SVG ids salted; the new test fails on the old backend (`CreationDate` present) and passes now.
