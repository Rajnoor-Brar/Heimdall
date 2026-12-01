---
id: plot-backends
summary: how matplotlib, the one drawer, draws every page from the engine's numbers and one style; its pool, same bytes for the same page, its failures
code: framework/plot/mpl/backend.py, framework/runner/plot_figures.py, framework/runner/plot_style.py
---

# Drawing

matplotlib draws every page: a Run's, a figure's, a report's and `heimdall u-res overlay`'s. No program draws or reads a page, and there is nothing to choose (a document naming `[plot] backend` meets the unknown-key error). `plot_figures.mpl()` gives the drawer, imported when first drawn.

**What it draws.** A page's document (labels, titles, log axes, ratio, legend header; YODA names, labels as LaTeX), its style, and its numbers from [the engine](engine.md): the curves, data and bands as the engine made them, the axes' ranges, the ratio pad's window, and `auto`'s legend place. Each style key and what mpl does with it is in `framework/plot/mpl/backend.py`'s docstring; the keys and their defaults are `framework/plot/style/base.toml` ([plots-style](../guide/plots-style.md)). The style is base.toml with the layers over it (the machine's and the work dir's `style.toml`, `[plot].style_file`, `[plot]`'s look keys, a set's, a figure's), `plot_style.style_of`. A value of the right kind that no drawing can use (a frame width, dpi or size at or below 0, a ratio height at or below 0, a negative ratio gap) is refused at `check`, naming the key (`plot_style.BOUNDS`).

**The pool.** `draw` draws `min(pages, cores of the process's affinity, [plot] workers)` pages at once (`_cores`), so under `taskset -c 0-5` at most six; `os.cpu_count()` stands in where there is no affinity (macOS). One worker draws in-process.

**Same page, same bytes.** A PDF is saved with no creation date and an SVG with no date and its ids from a fixed salt (`save`), so a page's hash changes only when its drawing does.

**Failures.** One page's failure is that page's: the others are drawn, `draw` returns how many failed, and each is said with mpl's error. While a drawing is under way its traceback is logged in `records/<A>/<E>/<R>/logs/plot/<page>.log`, digested as a tool's output is, and the line names that log.

**The tests.** `tests/runner/test_mpl_drawing.py` reads the saved pages back (colours, alphas, scales, fills, titles, the legend); `test_style_read.py` changes every base.toml key and sees the page change, or lists it as read by nothing; `test_line_width.py` measures the widths drawn.

Adding a figure class or a metric: [extending](extending.md).
