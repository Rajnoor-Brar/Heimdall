# P5 · What matplotlib adds (goal 3)

Written after P0–P4, from the code and the two research files (`.plans/RootVmpl.md`, `.plans/Matplotlib.pdf`). The stack has matplotlib 3.11.2 and numpy 2.5; it has no scipy, mplhep or iminuit (checked with `import`, 2026-11-30). It has uproot (`recipes/settings.toml:35`), Rivet 4.1.4's Python module with `findAnalysisRefFile`, and YODA 2.5.4, whose `BinnedHisto1D` takes a string axis (`BinnedHisto<s>`) or an integer axis (`BinnedHisto<i>`) (probed 2026-11-30).

Each item goes through the engine (numbers) and then mpl (drawing), so every one also gets the ratio pad, statistics and a method record, as a figure class gets them for free (`extending.md`).

## From the research, what changes the plan

- **No pyplot in workers.** Use `Figure()` with `FigureCanvasAgg` directly. pyplot keeps a reference to every figure until closed: 63 MB retained for 100 unclosed figures against 3.8 MB for the object-oriented API (RootVmpl §5). P4's pool is built this way.
- **A reused figure** is about 14 % faster per PNG and holds a fifth of the memory (270 ms against 313 ms; 2.6 MB against 13.7 MB, §5). This confirms I-168's "one figure a layout".
- **`pdf.fonttype = 42`** (TrueType, editable in Illustrator and Inkscape, subset without gs). This replaces Paint's gs renaming (Q9). Note it would change a PDF's bytes; P4 makes that change on purpose, with the developer reading the result.
- **Heat maps:** a vector PDF of 100×100 bins takes 1.2 s; rasterizing the mesh alone at 300 dpi takes 0.23 s and gives a file a quarter of the size, with the axes and text kept as vectors (§5). Recommended as `heat.rasterize = true`.
- **Fixed legend places:** `loc="best"` is costly on dense pages (§3). Paint's `auto` and `best` are ported as rules that compute a fixed `loc` (Q7), so this is already avoided.
- **No `bbox_inches="tight"`** for pages of a set: it changes each page's size, so pages of one set stop lining up (Matplotlib.pdf, publishing). Today's mpl backend sizes pages itself; that stays.
- **No `TH1` round trip:** never route YODA through yoda2root only to plot (§7), which is what P2 ends. YODA 2 also carries asymmetric and named error sources, which a `TH1` cannot (§2, §6). The engine's `Series` keeps `err_lo` and `err_hi` from the start, so item 6 can use them.
- **Layout:** `layout="constrained"` and `subplot_mosaic` are matplotlib's tools for several pads (§3). Item 6's pads are laid out by them rather than by hand.

## ROOT's place in the stack (from RootVmpl §6–7)

ROOT keeps the jobs it does best: storing results in `.root` files, Delphes (detector simulation, `framework/tools/delphes/tool.toml:27`), and yd2rt and plotmerge as tools that make `.root` deliverables. It leaves every drawing.

The research's three cases where ROOT should stay in the final rendering step are:
- true 3-D volumes;
- standalone interactive HTML (6.42's `SaveAs(".html")`);
- a collaboration that requires `.C` or `.root` canvases.

None of these is Heimdall's today. An interactive HTML page of a set through JSROOT is an idea, not a step (Gate 2, Q10).

## The groups

Each group is one round, after P4. Its keys' names below are the recommendation; the gate's answers (Q12–Q14) settle the open ones. Every new key goes into `base.toml` (a look key) or `run.toml` (what is drawn), the explain pages and `test_style_read`.

### P5a · Axes: items 1, 5, 7, 8

#### P5a.1 Edge labels inside the frame, item 1 (S)
- **Acceptance:**
  - `axes.edge_labels = "inside" | "centred" | "drop"`, default `inside`. A tick label whose tick lies on a pad's edge is aligned into its pad: the main pad's lowest y label `va="bottom"` (resting on the edge), the ratio pad's highest `va="top"`, the leftmost x label `ha="left"` where `ticks_all_sides` would crowd it.
  - `_below_joint` (`backend.py:487`), which drops the label today, is replaced.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k edge_labels`: the label's window extent lies within its pad, for a joined and an apart ratio pad.
- **Files:** `framework/plot/mpl/backend.py`, `framework/plot/style/base.toml`.
- **Seam:** the drawn label's extent.
- **Blocked by:** P4.

#### P5a.2 Grids per axis and pad, item 5 (S)
- **Acceptance:**
  - `axes.x.grid`, `axes.y.grid`, `ratio.grid` (each `none | major | both`), with `[axes.grid_look] major = {colour, alpha, width, style}` and the same for `minor`, drawn by 3.11's separate major and minor grid rcParams.
  - `axes.grid` remains, as the default of all three.
  - `ratio.unity = true` draws the line at 1.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k grid` (gridlines present per axis, with their colours).
- **Files:** `backend.py:552-578`, `base.toml`.
- **Seam:** the axes' gridline artists.
- **Blocked by:** P4.

#### P5a.3 Categorical axes, item 7 (M)
- **Acceptance:**
  - A `BinnedHisto<s>` (or an Estimate with a string axis) loads as a `Series` with `lo, hi = i − ½, i + ½` and `categories`.
  - `axes.x.categories = ["…", …]` names a numeric object's bins in order, and is refused when the count differs.
  - mpl puts a tick per category with its name (rotated past `axes.x.category_rotation`, default auto: 0, or 45 when names collide). Log x, `x_range` by number and `x_gutter` are refused on it. Ratio and statistics work per bin; data aligns by category name.
- **Check:** `PYT tests/runner/test_engine_load.py -k categor tests/runner/test_mpl_drawing.py -k categor`.
- **Files:** `engine/load.py`, `engine/series.py`, `engine/transform.py` (`align_to` by name), `backend.py`, `run.toml`, `plot_checks.py`.
- **Seam:** a fixture YODA with a string axis → its page and its statistics.
- **Blocked by:** P5a.1.

#### P5a.4 Integer axes: where a value's bin sits, item 8 (S, Q13)
- **Acceptance:**
  - A discrete integer axis (`BinnedHisto<i>`, or an Estimate with an int axis) loads with each value *n* as one bin. `axes.x.integer = "centre" | "left" | "right"` (default `centre`) says the area it fills: [n−½, n+½), [n, n+1) or (n−1, n]. Ticks sit on integers (`MaxNLocator(integer=True)`).
  - It is drawing only (answered 2026-11-30). Every bin's width is 1 under each rule, so areas, ratios and statistics are the same under all three. Sources on one page align by their integer values, never by drawn edges.
  - A numeric (continuous) object is untouched: its edges already say where its bins are.
- **Check:** `PYT tests/runner/test_engine_load.py -k integer tests/runner/test_mpl_drawing.py -k integer`. The three rules draw at the three spans, and `statistics.csv` is identical across them.
- **Files:** `engine/load.py`, `engine/series.py`, `backend.py`, `base.toml`.
- **Seam:** a fixture int-axis YODA, drawn three ways, measured once.
- **Blocked by:** P5a.3.

### P5b · Legend: items 2, 9, 10

#### P5b.1 The header as its own box, item 10 (S)
- **Acceptance:**
  - The legend header is a `TextArea` packed above the entries with `VPacker(sep=legend.header_gap)` in one `AnchoredOffsetbox`, not matplotlib's legend title. matplotlib's title sits at `labelspacing`, and its packer is private.
  - `legend.header_gap` is in points; its default keeps today's spacing.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k header_gap`: the gap between the header's and the first entry's extents equals the key, ±0.5 pt.
- **Files:** `backend.py:597-628`, `base.toml`.
- **Seam:** the drawn extents.
- **Blocked by:** P4.

#### P5b.2 Scaling, item 2 (S, Q14)
- **Acceptance:**
  - `legend.scale` (default 1) multiplies the legend's font sizes (`text.legend`, `text.header`, which exist and stay the sizes at scale 1) and its spacings (`legend.spacing`, `legend.header_gap`), with the symbol and its gap kept in proportion (answered 2026-11-30: font size and spacing).
  - A test shows scale 2 doubles each.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k legend_scale`.
- **Files:** `backend.py:597-628`, `base.toml`.
- **Seam:** the legend's drawn extents at scale 1 and 2.
- **Blocked by:** P5b.1.

#### P5b.3 Fill types, item 2 (M, Q14)
- **Acceptance:**
  - `curves.fill_style = "solid" | "hatch:<pattern>" | "outline"`, per curve as `fill_style` in a curve's look, with hatches from matplotlib's set (`/`, `\\`, `x`, `.`, `o`, `-`, `|`, `+`, `*`), colour from the curve, with 3.11's `hatchcolor`.
  - `curves.stack = true`: the engine sums the curves in order (a stack, its total kept for the ratio), and mpl draws `stairs(baseline=…)` from the bottom up.
  - Legend symbols match (P7's P1).
- **Check:** `PYT tests/runner/test_engine_page.py -k stack tests/runner/test_mpl_drawing.py -k fill_style`.
- **Files:** `engine/page.py`, `backend.py:800-813`, `base.toml`, `run.toml`.
- **Seam:** a stacked page's numbers and artists.
- **Blocked by:** P5b.1.

#### P5b.4 The fixed quantities shown, item 9 (S)
- **Acceptance:**
  - `legend.quantities = "header" | "corner" | "none"` (default `none`, so no page changes until it is asked for).
  - The lines are the page's fixed quantities: its page axes' values and the set's fixed values, each `label = value` through the quantities' own labels (`{q:…}`), in the set's quantity order.
  - With `header`, they follow `legend.header`'s line; with `corner`, an `AnchoredText` at `legend.quantities_at` (a corner).
- **Check:** `PYT tests/integration/test_plot_stage.py -k quantities` (a set with a page axis shows its value per page).
- **Files:** `framework/runner/plot_pages.py` (the lines, into the page document), `backend.py`, `base.toml`.
- **Seam:** a page document's `quantities` and its drawn text.
- **Blocked by:** P5b.1.

### P5c · Sources: item 3

#### P5c.1 Rivet's reference data in `overlay` (S)
- **Acceptance:**
  - `overlay --ref ANALYSIS[:GLOB]` finds the reference file by `rivet.findAnalysisRefFile`, and draws its objects matching the overlaid objects' paths as data (`/REF/…` matched to `/…`).
  - `--data FILE` takes any YODA as data. Not found: an error naming the analysis and the path searched.
- **Check:** `PYT tests/runner/test_plot.py -k overlay_ref` (with a fixture analysis's ref file on `RIVET_DATA_PATH`).
- **Files:** `framework/runner/overlay.py`, `cli_parse.py:213-219`.
- **Seam:** `heimdall overlay` on a fixture YODA with `--ref`.
- **Blocked by:** P3.5.

#### P5c.2 `rivet:` in `[plot.data].map` (S)
- **Acceptance:**
  - A map value `rivet:ANALYSIS` resolves as P5c.1 does, recorded in the page document as the resolved path and the Rivet version.
- **Check:** `PYT tests/runner/test_plot.py -k data_map_rivet`.
- **Files:** `framework/runner/plot_data.py:110-130` (`data_source`), `plot_checks.py:45-50`.
- **Seam:** a page document's data entry.
- **Blocked by:** P5c.1.

### P5d · Pads: item 6 (Q12)

#### P5d.1 Pads as a list, each against its own reference (M, Q12)
- **Acceptance:**
  - `[[plot.pads]]` entries `{reference = "data" | "<curve label>" | "fit:<label>" (once P5e lands), curves = [...], kind = "ratio" | "difference" | "pull", range, height, label}`, `kind` defaulting to `ratio`. Each pad divides by (or compares with) its own reference (answered 2026-11-30: pads against different references, with the kinds as well). The old `ratio = true` is one ratio pad against the page's reference.
  - The engine computes each pad's series. A pull is (curve − reference) / √(σc² + σr²), its window symmetric.
  - Pads are laid out by `GridSpec` with `ratio.heights` extended per pad, sharing x, joined or apart by `ratio.gap`. Each pad's y label names its reference by default ("MC / data", "/ Tune A").
- **Check:** `PYT tests/runner/test_engine_page.py -k pads tests/runner/test_mpl_drawing.py -k pads`: three pads, against data, against a curve, and a pull.
- **Files:** `engine/ratio.py` (difference, pull), `engine/page.py`, `backend.py:343-420`, `run.toml`, `plot_checks.py`.
- **Seam:** a page with three pads: its numbers and its axes.
- **Blocked by:** P5a.1 (edge labels per pad).

#### P5d.2 Edge labels and overflow marks per pad (S)
- **Acceptance:**
  - Each joint between pads gets P5a.1's alignment, and each pad's numeric range gets overflow marks as the main pad's.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k pads_edges`.
- **Files:** `backend.py:847-905`.
- **Seam:** drawn extents and marks.
- **Blocked by:** P5d.1.

### P5e · Fits: item 4 (Q11)

#### P5e.1 The fit engine (M)
- **Acceptance:**
  - `engine/fit.py`: models `pol0`–`pol5` (numpy's weighted least squares, no library), and `exp`, `gauss`, `power` and expressions in `x` with named parameters (parsed by `ast` into a numpy function: names and arithmetic only, never `eval`) minimised by iminuit's `LeastSquares` on the bins in `range`, errors from the bins.
  - The result holds the parameters, their errors and covariance, χ², ndf, and the fit's validity.
- **Check:** `PYT tests/runner/test_engine_fit.py`: known parameters recovered from generated bins within 1σ; an invalid fit said, not drawn.
- **Files:** `framework/plot/engine/fit.py`; the test; iminuit in `recipes/settings.toml`'s `python_packages` (the download named at the round's gate: file, source, size).
- **Seam:** `fit(series, model, range)`.
- **Blocked by:** P4; Q11.

#### P5e.2 Fits declared and drawn (M)
- **Acceptance:**
  - `[[plot.fits]] curve, model, range, draw = "line" | "band", show = "legend" | "box" | "none", label` is checked at plan time (unknown curve, bad expression).
  - The line is drawn over the range, the band ±1σ from the covariance. Parameters and χ²/ndf appear in the legend entry or an `AnchoredText` box. The ratio pad can take `reference = "fit:<label>"`.
  - `statistics/<set>/fits.csv` holds every fit's numbers, and the method record names the model and range.
- **Check:** `PYT tests/integration/test_plot_stage.py -k fits tests/runner/test_mpl_drawing.py -k fit`.
- **Files:** `run.toml`, `plot_checks.py`, `plot_pages.py`, `engine/page.py`, `backend.py`, `statstable.py`.
- **Seam:** a set with a fit: its csv and its page.
- **Blocked by:** P5e.1.
