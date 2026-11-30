# P7 · A catalogue of what matplotlib could add

**Stage:** 2, ideas for the developer to pick from. Nothing here is decided. Drawn from `.plans/Matplotlib.pdf` (its taxonomy of plot types; styling and colour; scales, ticks and legends; layout; annotations and path effects; publishing; performance) and `.plans/RootVmpl.md`, held against what Heimdall draws today.

**What exists already, and is not repeated here:**
- page titles in seven slots, axis labels from the analysis's `.plot`, log, symlog and logit scales;
- `axes.grid`, bands, `fill_between`, overflow marks, heat maps;
- the figure classes `overlay`, `compare`, `derived`, `scan`, `sheet` and `metric`;
- legend `metric`, legends outside the frame.

The twelve items of the request are in [P5](P5_expansion.md) and [P6](P6_statistics.md); they are placed in the categories below by id only.

**Categories**
- **Canonical:** should have been there all along; a physicist expects it without asking.
- **Crucial when required:** rare, but when a study needs it nothing else will do.
- **Handy:** convenient in situations that are not improbable.
- **Polish:** not needed, but makes the pages look premium.
- **Frontier:** bold; new kinds of figure that matplotlib makes possible and few HEP tools have.
- **Under the hood:** not seen on a page, but it changes speed, trust or how intuitive the tool is.
- **Not recommended:** read and declined, with the reason.

Size: S (a key and a function), M (an engine step and drawing), L (a figure class or a new seam).

## Canonical

| Id | Feature | matplotlib's means | Why here | Size |
|---|---|---|---|---|
| C1 | **Data's errors in two parts:** an inner bar for statistical, the full bar for total (the HEP convention) | two `errorbar` calls, or `ErrorbarContainer` with a cap on the inner | YODA 2's estimates carry named error sources (RootVmpl §6); today one bar is drawn | M |
| C2 | **Asymmetric errors** everywhere: data, curves, bands, ratio | `yerr=[lo, hi]`; the engine's `Series` keeps `err_lo`, `err_hi` (P5) | YODA 2 stores them; Paint used one `err` | S |
| C3 | **An analysis label block:** analysis name, √s, the Run's name, set in a corner | `AnchoredText` or `annotate` in axes fraction; text from the analysis's `.info` | every HEP plot carries one; today it is a hand-written title | S |
| C4 | **The exponent and offset text placed properly** (×10³ above the y axis, in the page's font), or folded into the axis label ("Events / 10³") | `ScalarFormatter(useMathText=True)`, `set_powerlimits`, or the offset moved into the label | ROOT and today's pages leave it to chance | S |
| C5 | **Y labels of the main and ratio pads aligned** on one vertical line | `fig.align_ylabels()` | today their widths decide where each sits | S |
| C6 | **Normalisation as a choice:** none, area (exists), to data, to the reference's integral, to the first bin, per bin width (density against counts), by cross section | engine step 4, one rule per name | area is the only one; a study comparing shapes and rates needs the others | M |
| C7 | **Under- and overflow shown:** an arrow and count past each end, or an extra half-width bin marked "≤" or "≥" | `annotate` with arrows; a hatched outside bin | YODA keeps the flow bins; today they are dropped silently | M |
| C8 | **Colour-blind-safe default palette,** with line styles as a second cue | 3.10/3.11's `petroff10`, `petroff8` | the default `distinct` was chosen by eye | S |
| C9 | **Reproducible files:** a page's PDF, SVG and PNG carry its metadata (Heimdall's version, the Run, the page document's hash), and are byte-identical when nothing changed | `savefig(metadata=…)`, `SOURCE_DATE_EPOCH`, `svg.hashsalt` | P0–P2's byte-for-byte checks need it; the transparent-numbers rule wants every page traceable | S |
| C10 | **Item 1** (tick labels inside the frame's edge), **item 5** (grids per axis and pad), **item 10** (header gap) | — | — | — |

## Crucial when required

| Id | Feature | matplotlib's means | Why here | Size |
|---|---|---|---|---|
| R1 | **Many curves coloured by a quantity's value,** with a colour bar in place of a legend: a sweep of 30 values of one parameter on one page | `LineCollection` with a `Normalize` and `colorbar`, or a palette sampled from a colormap; legend switched to the bar past N curves | a sweep's natural figure; past about eight curves a legend stops being readable | M |
| R2 | **Uncertainty bands from weight variations:** scale, PDF and tune variations (Rivet's multiweights, `/MUR…` objects) as an envelope or in quadrature, each source shown or combined | `fill_between` per band, stacked; the engine combines | how theory uncertainty is shown in HEP; today a band is the envelope of points only | L |
| R3 | **Stacked histograms** of contributions (processes, sub-channels), with the total's band | `stairs(baseline=…)` in a loop, or `stackplot`; the engine sums | item 2's `curves.stack`; listed here because it is a figure kind | M |
| R4 | **Efficiency and fraction ratios** with binomial intervals (Clopper–Pearson, Wilson) | numpy's beta quantiles (or scipy, Q11); drawn as asymmetric bars | a ratio of a subset to its total is not a ratio of independent curves; YODA's `safeDiv` errors are wrong for it (RootVmpl §2) | M |
| R5 | **2-D in full:** contours over a heat map, a ratio map (MC/data, centred at 1), a significance map, marginal 1-D projections on the sides | `contour` with `clabel`; `TwoSlopeNorm(vcenter=1)`; `make_axes_locatable` for the side histograms | heat maps today are one object, one colour scale | L |
| R6 | **Several pads of ratio, difference or pull** (item 6) | `subplot_mosaic` with shared x | — | L |
| R7 | **Categorical and integer axes** (items 7, 8); **fits** (item 4) | — | — | — |
| R8 | **Secondary axes** (I-185: an x axis in another unit, such as GeV above and x_F below) | `secondary_xaxis(functions=…)` | already an issue; only one backend to build it in now | S |
| R9 | **A set's pages as one PDF book,** bookmarked by page axis and object, with a contents page | `PdfPages`; pypdf's outline (pypdf would be a new dependency, so ask) | sending a set to a colleague is one file, not 492 | M |

## Handy

| Id | Feature | matplotlib's means | Why here | Size |
|---|---|---|---|---|
| H1 | **Marks on a page:** a cut, a mass, a region excluded or fitted, declared in the configuration (`[[plot.marks]] x = 91.19, label = "$m_Z$"`, or `span = [a, b]`) | `axvline`, `axvspan`, `annotate` with an arrow | today a mark needs editing a PDF afterwards | S |
| H2 | **An inset zoom** on a region: a peak, a tail, with the box and lines that link it | `inset_axes` and 3.10's `InsetIndicator` (`indicate_inset_zoom`) | the detail of a peak on a page whose scale is set by its tail | M |
| H3 | **Values printed on bars** of a categorical or few-bin page | `bar_label` | categorical pages (item 7) read better with numbers | S |
| H4 | **Small multiples in matplotlib:** a set's pages along a page axis tiled into one figure with shared axes, the legend said once | `subplot_mosaic`, `sharex`/`sharey`, `SubFigure` | the `sheet` class tiles finished pages through pdflatex; here axes are shared and ranges made common | L |
| H5 | **Journal sizes:** `output.size = ["8.6cm", "auto"]`, or a named preset (`prl-single`, `prl-double`, `jhep`, `slide-16x9`) | 3.11's figure size units; presets as style files | for a figure going into a paper or a talk as it is | S |
| H6 | **Each page's numbers beside it:** a csv or yaml of exactly what is drawn (bins, values, errors, the ratio), HEPData-shaped | the engine's `PageNumbers` written out | anyone can redo a page in another tool; it is the transparent-numbers rule extended to the picture | S |
| H7 | **`.mplstyle` files accepted** as a style layer, beside Heimdall's TOML, mapped onto its keys | `matplotlib.style` read, keys translated, an unknown key refused | a group's existing house style reused | M |
| H8 | **More output kinds:** PGF for LaTeX (text in the paper's own fonts); SVG with editable text (`svg.fonttype = "none"`); a dark variant for slides | `backend_pgf`; rcParams; a theme as a style layer | the same page into a paper, an Inkscape edit or a dark slide | S |
| H9 | **The highlighted best:** the ranking's top k points drawn strong and the rest faint grey, on any page of a set | per-curve alpha and z-order from the leaderboard | answers "where do my best tunes sit?" on every page at once; extends item 12 | S |

## Polish

| Id | Feature | matplotlib's means | Size |
|---|---|---|---|
| P1 | Legend symbols that match what is drawn: a band and its line as one symbol, data as marker plus bar, a fill as a patch, a hatched stack as its hatch | `HandlerTuple`, proxy artists, custom `HandlerBase` | S |
| P2 | A white halo behind text that crosses a curve (titles, marks, fit boxes) | `patheffects.withStroke` | S |
| P3 | Steps drawn without gaps or overlaps at bin edges in every format: butt caps, mitred joins, pixel snapping on | `solid_capstyle`, `joinstyle`, `snap` | S |
| P4 | Typography: tick labels in tabular, lining figures (from OpenType font features, 3.11); mathtext in fonts that match Pagella; real minus signs | 3.11's font feature tags; `mathtext.fontset = "custom"`; `axes.unicode_minus` | S |
| P5 | Bands with a soft edge, or a gradient towards the envelope's ends | an `agg_filter`, or stacked alpha layers | M |
| P6 | Thumbnails at 2× and lazy loading in `index.html`, filtered by page axis and object | small PNGs saved from the same figure; a little JS | M |
| P7 | Text placed so it never collides: titles, legend, marks and fit boxes moved apart when their boxes meet | boxes from `get_window_extent`, one pass of moves | M |
| P8 | Data points with a white edge, so they read over a filled band | `markeredgecolor`, `markeredgewidth` | S |

## Frontier

| Id | Feature | matplotlib's means | Why here | Size |
|---|---|---|---|---|
| F1 | **The tuning landscape:** a set's loss over two quantities as a filled contour over the points that actually ran (scattered, not on a grid), the best point starred, the leaderboard's top k ringed, with the marginals as side curves | `tricontourf` on a Delaunay `Triangulation`, `make_axes_locatable` for the sides | the picture behind the Grand Ranking: where the good region is, how wide, how it tilts. A figure class of its own, `landscape` | L |
| F2 | **Two metrics in one map:** loss and its spread, or χ² and area deviation, as one bivariate colour map over the same plane | 3.10's `BivarColormap`, `MultiNorm` (provisional) | shows where a point is good on one count and bad on the other | M |
| F3 | **A sweep animated:** a page's curves through a quantity's values as the frames of a GIF or MP4, with the value counting in a corner | `FuncAnimation` with `PillowWriter` (Pillow is in the stack); a reused figure with only the data changed between frames | how a parameter moves a distribution, in a talk or an index page | M |
| F4 | **An interactive index:** pages as SVGs whose curves carry their point's name and values; hovering shows them, clicking the legend hides a curve; no server, no kernel | `set_gid` per artist, SVG with ids, a small script in `index.html` | 288 points on a page become explorable without a notebook | L |
| F5 | **"Show your working" layer:** an optional overlay on any page showing the voided bins (hatched), the gutters, the span statistics were taken over, the data bins aligned and dropped, and the normalisation used | `axvspan` with hatches, `annotate`; from `PageNumbers.method` | every number on a page says how it was made, now visibly on the page itself | M |
| F6 | **A style specimen:** `heimdall style specimen [FILE]` draws one synthetic page using every style key, each callout naming the key that set it, for the merged style of a set or a style file | the engine on synthetic `Series`, `annotate` with arrows to each part | the style becomes something to look at rather than read (37 KB of reference today); intuitiveness goal | M |

## Under the hood

| Id | Feature | Why | Size |
|---|---|---|---|
| U1 | `Figure()` and `FigureCanvasAgg` only, no pyplot; a process pool; one figure per layout reused (P4) | memory and speed, measured in the research (63 MB against 3.8 MB for 100 figures) | M |
| U2 | A page drawn only when its digest changes: page document, inputs, merged style and the drawing code's hash | redrawing 492 pages after a change to one figure's style takes seconds | M |
| U3 | Heat maps rasterized inside vector files (`rasterized=True` on the mesh) | 5× faster, 4× smaller PDFs at 100×100 bins (research §5) | S |
| U4 | One place for the rcParams of a page (`rc_context` per page), no global state | pages can't leak looks into each other in a worker | S |
| U5 | The engine's arrays as the test surface: each feature tested on numbers, not pixels; a few image comparisons (`matplotlib.testing.compare`) for looks | tests that say which number moved | M |

## Not recommended

- **3-D (mplot3d).** The research shows it cannot draw intersecting surfaces correctly. Heimdall has no 3-D objects.
- **Datashader or mpl-scatter-density.** They are for millions of points; a page has tens to hundreds of bins.
- **seaborn, plotly, bokeh.** Each brings its own model of the data. The engine already owns the statistics, and a second renderer is what this plan removes.
- **Pickled figures.** Lossy, tied to a matplotlib version, and unsafe to open (RootVmpl §4, §7).
- **`bbox_inches="tight"`.** It breaks a set's common page size.
- **mplhep as a dependency.** Its histogram drawing duplicates the engine's, and its experiment styles imitate collaborations' house styles. Its useful ideas (C1, C3, R3, R6) are taken here without the package.

## A suggested first pick

- **Canonical C1–C9:** small, and they lift every page.
- **R1:** sweeps are Heimdall's purpose.
- **F1:** the ranking's own picture.
- **F5:** transparency on the page.
- **H6.**

The rest is to be chosen, a round each, after P4.
