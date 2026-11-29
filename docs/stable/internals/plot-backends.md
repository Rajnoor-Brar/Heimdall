---
id: plot-backends
summary: how the backends beside Paint draw the same pages from one look, with Paint's ranges
code: framework/plot/mpl/backend.py, framework/plot/mpl/transforms.py
---

# Plot backends

Which to choose: [`backend`](../../reference/settings/plot.md#backend). Every backend draws the same page documents with the ranges and voided bins Paint computed, so all show one window.

`[plot] backend` is `"root"`, `"mpl"` or a list of them. Any other value is refused by the schema's choices.

Both backends draw one look: `src/Apps/Paint/base.toml` with the layers over it (the machine's and the work dir's `style.toml`, `[plot].style_file`, `[plot]`'s look keys, a set's, a figure's), and a key means the same in each (`tests/integration/test_one_meaning.py`). A page's merged look is what `Paint.exe PAGE --dump-style` prints, and what mpl draws from.

**`mpl`** draws the page document and that look with matplotlib's own calls: `output.size`, `output.dpi`, `output.font` and `output.margins`, `text.*`, `curves.*`, `data.*`, `axes.*` with each axis's `scale` and `ticks`, `legend.*`, `ratio.*`. The axes' ranges, the voided bins and the legend's `auto` and `best` places are Paint's, read from its `<PAGE>.ranges.json`; the ratio pad lays the curves on the reference's bins as Paint does. `mpl/transforms.py` holds the voided bins, area normalisation, band envelopes, the reference cut and the ratio window. The YODA Python library reads every file. A difference left between the two is a tool's signature, not a meaning; the look stays a thing the developer verifies. The YODA Python library stays, as YODA files are read everywhere.

Writing one: [extending](extending.md).
