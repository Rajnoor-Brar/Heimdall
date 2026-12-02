# P7a · the canonical nine, C1–C9

From [design plan 16's catalogue](../../design_plans/16_mpl_only/P7_catalogue.md), picked by the developer's Q18 (2026-11-30); written 2026-11-30 against `909c126`. Shared rules: [mpl_common.md](../mpl_common.md). New look keys go into `framework/plot/style/base.toml`, what-is-drawn keys into `framework/schema/run.toml`, each with its explain page and a line in `tests/runner/test_style_read.py`.

### P7a.1 Data's errors in two parts, C1 (M)
- **Acceptance:**
  - `data.errors = "split" | "total"`, default `split`: where the data's `Estimate1D` carries a `stat` source (`errDownUp("stat")`), an inner bar of the statistical error is drawn, capped, inside the total; without a `stat` source one bar, as today.
  - The engine's `Series` gains `stat_lo`, `stat_hi` (NaN where absent); the statistics still take the total (Q20).
- **Check:** `PYT tests/runner/test_engine_load.py -k stat_source tests/runner/test_mpl_drawing.py -k split`
- **Files:** `engine/load.py`, `engine/series.py`, `mpl/backend.py` (`_points`), `run.toml`
- **Seam:** a fixture reference YODA with `stat` and `sys` sources → two error containers on its page
- **Blocked by:** round 31
- **Log:** 2026-12-02, 6bf28e7: `-k stat` passes; the data's stat part drawn as an inner capped bar, seen on a copy page.

### P7a.2 Asymmetric errors drawn, C2 (S)
- **Acceptance:**
  - Data, curves' bars, bands and the ratio draw `err_lo`, `err_hi` as they are (`yerr=[lo, hi]`); a symmetric object draws as today, byte for byte.
  - The metrics keep Paint's average (Q20); the method record says so.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k asymmetric`
- **Files:** `mpl/backend.py` (`_points`, `_band`, the ratio)
- **Seam:** a fixture with lo ≠ hi → the bars' segments
- **Blocked by:** P7a.1
- **Log:** 2026-12-02, 6bf28e7: `-k asymmetric` passes; each side's error as the input has it.

### P7a.3 An analysis label block, C3 (S)
- **Acceptance:**
  - `[plot.label] show = false, text = "", place = "top-left"`: `text` may use `{analysis}`, `{energy}`, `{run}`, `{inspire}`, filled from Rivet's `AnalysisLoader.getAnalysis(name)` (`summary`, `inspireId`, `allowedEnergies`) and the Run's name.
  - Drawn as an `AnchoredText` inside the frame; refused with the legend's place in the same corner.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k label_block tests/runner/test_config.py -k label`
- **Files:** `mpl/backend.py`, `run.toml`, `plot_checks.py`, a new `framework/plot/mpl/meta.py` (Rivet's metadata, cached a process)
- **Seam:** the block's text and extent on a fixture page
- **Blocked by:** P7a.2
- **Log:** 2026-12-02, 6bf28e7: `-k label_block` passes; ':' in page texts is a space (labels.mathtext), so the test text uses ', '.

### P7a.4 The exponent folded or placed, C4 (S)
- **Acceptance:**
  - `axes.y.exponent = "label" | "corner" | "off"`, default `label`: a y axis whose labels share a power of ten has it moved into its title ("… [×10³]") and the tick labels drawn without it; `corner` keeps matplotlib's offset text in the page's font, above the axis.
  - A page whose labels share no power is byte-identical.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k exponent`
- **Files:** `mpl/backend.py` (`_axes`, `_titles`), `base.toml`
- **Seam:** the y title's text and the offset text's visibility
- **Blocked by:** P7a.3
- **Log:** 2026-12-02, 6bf28e7: `-k exponent` passes, at values of 4e6 (matplotlib's offset starts at 10⁶).

### P7a.5 Y titles aligned always, C5 (XS)
- **Acceptance:**
  - `fig.align_ylabels((ax, rax))` on every page with a ratio pad (today only with a fixed `axes.title_offset`, `backend.py:398-399`); with round 30's pads, every pad's.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k align`: the titles' x positions equal
- **Files:** `mpl/backend.py` (`_figure`)
- **Seam:** the titles' window extents
- **Blocked by:** P7a.4
- **Log:** 2026-12-02, 6bf28e7: `-k align` passes; the titles' anchors compared.

### P7a.6 Normalisation as a choice, C6 (M)
- **Acceptance:**
  - `curves.normalise = false | "area" | "data" | "reference" | "first"`: unit area; the data's integral over the bins drawn; the page's reference curve's; the first drawn bin at 1. The engine's step 4, one rule a name, each written into the method record.
  - `[stats] normalise` takes `false`, `"area"`, `"data"` (assumption 3).
  - `"data"` on a page without data is refused by `check`, naming the page.
- **Check:** `PYT tests/runner/test_engine_transform.py -k normalise tests/runner/test_config.py -k normalise`
- **Files:** `engine/transform.py`, `run.toml` (`[curves.normalise]` `:1015`, `[stats.normalise]` `:1103`), `plot_checks.py`, `stats/metrics.py`'s caller
- **Seam:** the engine's arrays for each rule on a fixture
- **Blocked by:** P7a.5
- **Log:** 2026-12-02, 6bf28e7: `-k normalise` passes; "data" without data refused; test_house's choices updated.

### P7a.7 Under- and overflow shown, C7 (M)
- **Acceptance:**
  - `axes.x.flow = "none" | "arrows" | "bins"`, default `none` (assumption 2). `arrows`: past each end with a non-zero flow, a small arrow in the curve's colour and its content (one line for each curve, at most `axes.x.flow_max = 4`, then "+n more"). `bins`: an extra half-width bin each side, hatched, its tick "≤ a" or "≥ b".
  - Flow comes from `bins(True)` of a `BinnedHisto1D` (P2.6 reads YODA directly); an Estimate has none. The statistics never take flow.
- **Check:** `PYT tests/runner/test_engine_load.py -k flow tests/runner/test_mpl_drawing.py -k flow`
- **Files:** `engine/load.py`, `engine/series.py` (`flow_lo`, `flow_hi`), `mpl/backend.py`, `base.toml`
- **Seam:** a fixture histogram with flow → its arrows' texts
- **Blocked by:** P7a.6
- **Log:** 2026-12-02, 6bf28e7: `-k flow` passes (arrows, flow_max, bins).

### P7a.8 The colour-blind palettes, C8 (XS)
- **Acceptance:**
  - `palettes.toml` gains `petroff10` and `petroff8` (matplotlib 3.10's colours, copied as hex so the palette does not move with matplotlib). The default stays `distinct` (assumption 4).
- **Check:** `PYT tests/runner/test_palettes.py`
- **Files:** `framework/plot/palettes.toml`, `docs/` explain page
- **Seam:** the loaded palette
- **Blocked by:** P7a.7
- **Log:** 2026-12-02, 6bf28e7: petroff10 and petroff8 in palettes.toml; `test_style_read` rows pass.

### P7a.9 Files that say what made them, C9 (S)
- **Acceptance:**
  - Every page's PDF, SVG and PNG carries `Creator = Heimdall <version>`, `Title` = the page's path, `Subject` = the Run's name, `Keywords` = `doc:<sha256 of the page document, 12 hex>`; the PDF's dates are fixed (P0.5), the SVG's `svg.hashsalt` is the page's path.
  - Two draws of an unchanged page are byte-identical in every format.
  - Every page's bytes change once; `changed.txt` says so in one line, not a line a page.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k metadata`: the metadata read back (pypdf is not in the stack: read the PDF's Info by `re` on its trailer; PNG by Pillow's `info`)
- **Files:** `mpl/backend.py` (`_page`)
- **Seam:** the files' metadata and two draws' hashes
- **Blocked by:** P7a.8
- **Log:** 2026-12-02, 6bf28e7: `-k told` passes; the copy (changed32.txt) lists every page drawn: 492 PDFs and 492 PNGs of 492 pages, their metadata alone as C9 says.
