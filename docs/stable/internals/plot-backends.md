---
id: plot-backends
summary: how matplotlib draws every page from the engine's numbers and one style: its figures and layers, pads, sweeps, fits, the working twin; jobs, same bytes for the same page, failures
code: framework/painter/mpl/backend.py, framework/painter/mpl/working.py, framework/painter/draw/pool.py, framework/plots/plot_figures.py, framework/plots/plot_style.py
---

# Drawing

matplotlib draws every page: a Run's, a figure's, a report's and `heimdall u-res overlay`'s. No program draws or reads a page, and there is nothing to choose (a document naming `[plot] backend` meets the unknown-key error). `plot_figures.mpl()` gives the drawer, imported when first drawn.

**What it draws.** A page's document (labels, titles, log axes, ratio, legend header; YODA names, labels as LaTeX), its style, and its numbers from [the engine](engine.md): the curves, data and bands as the engine made them, the axes' ranges, the ratio pad's window, and `auto`'s legend place.

Each style key and what mpl does with it is in `framework/painter/mpl/backend.py`'s docstring; the keys and their defaults are `framework/schemas/style/base.toml` ([plots-style](../guide/plots-style.md)). The style is base.toml with the layers over it (the machine's and the work dir's `style.toml`, `[plot].style_file`, `[plot]`'s look keys, a set's, a figure's), `plot_style.style_of`.

A value of the right kind that no drawing can use (a frame width, dpi or size at or below 0, a ratio height at or below 0, a negative ratio gap) is refused at `check`, naming the key (its bound in `schema/look.toml`, by `look.check`).

**Its own figures.** The drawer makes each page's `Figure` on its own Agg canvas, never through pyplot, so nothing global is left to close. Its artists stack by `LAYER`, bottom to top: cells, grid, fills, bands between curves, curves, data, the frame, the legend. The y titles of the main and lower frames are aligned.

**Its parts** (each in `backend.py`'s docstring, a key at a time):

- **Pads** (`_pad`, `_pad_window`): each frame under the main one (`_axes`' `below`), a ratio, a difference or a pull, its window from the engine's numbers. Where a ratio is joined to the main frame with no gap, `_below_joint` leaves out the main frame's lowest y label beside it, only under `axes.edge_labels = "drop"`.
- **Statistics and flows** (`_stat`, `_flow_arrows`, `_flow_bins`): a curve's error as a band or bars; a bin out of range marked by an arrow at the frame's edge.
- **Labels on the frame** (`_label_block`, `_exponent`): a block of text placed as the style says; the axis's power of ten moved to its title.
- **Sweeps** (`_sweep_of`, `_sweep_scale`, `_pens`, `_colour_bar`): a quantity's values coloured along a map, its colour bar beside the frame (`_right`'s `beside`).
- **Fits** (`_fits`, `_fit_box`): the engine's fits drawn and named in a box. A fit other than a polynomial needs iminuit, a package of the environment's default list.
- **The legend:** matplotlib's packer, with the header's gap.
- **The working twin** (`working.annotate`): with `output.working`, a page's `<page>.working.<fmt>` beside it, from the engine's method record: voided bins hatched, the gutters shaded, the statistics' span bracketed, a box naming the alignment and normalisation. `_page` writes each page's CSV beside it.

**As jobs.** Each page is a job of the command's one pool ([plot-stage](plot-stage.md)): at most `min(jobs, usable cores, [plot] workers)` at once (`draw.pool.cores`), so under `taskset -c 0-5` at most six. At one slot everything is drawn in-process.

**Same page, same bytes.** A PDF is saved with no creation date, fonts embedded as TrueType (`fonttype` 42), and an SVG with no date and its ids from a fixed salt (`save`), a view's too, so a page's hash changes only when its drawing does.

**Failures.** One page's failure is that page's: the others are drawn, `draw` returns how many failed, and each is said with mpl's error. While a drawing is under way its traceback is logged in `records/<A>/<E>/<R>/logs/plot/<page>.log`, digested as a tool's output is, and the line names that log.

**The tests.** `tests/painter/test_mpl_drawing.py` reads the saved pages back (colours, alphas, scales, fills, titles, the legend); `test_style_read.py` changes every base.toml key and sees the page change, or lists it as read by nothing; `test_line_width.py` measures the widths drawn.

Adding a figure class or a metric: [extending](extending.md).
