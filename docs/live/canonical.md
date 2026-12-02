---
id: live-canonical
summary: round 32's canonical nine: split data errors, asymmetric errors, a label block, the y exponent, aligned titles, normalise rules, flow, Petroff palettes, file metadata
affects: plots-style, plot-backends, plots-curves, plots-data
issue: none
---

# The canonical nine (live)

## Now holds

- **C1, data's errors in two parts:** `data.errors = "split" | "total"`, default `"split"`. Where the data's Estimate carries a `stat` source, its part is drawn as an inner capped bar inside the total, in the main frame. Without a `stat` source, one bar, as before. The engine's `Series.stat_lo` and `stat_hi` hold it, and the statistics take the total (Q20).
- **C2, asymmetric errors:** the data, the curves' bars and bands, and the ratio pad draw the parts below and above as the input has them. The statistics take their mean (Q20), and the page's method record says so (`errors`).
- **C3, an analysis label block:** `[plot.label] show = false, text = "", place = "top-left"`. The text may cite `{analysis}`, `{summary}`, `{experiment}`, `{year}`, `{energy}` ("√s = 7 TeV") and `{inspire}`, all from Rivet's AnalysisLoader (`plot/mpl/meta.py`, once a process), and `{run}`, the Run's name. Any other field is refused. It is drawn without a frame in its corner of the main frame, and refused in the corner `legend.position` names.
- **C4, the y exponent:** `axes.y.exponent = "label" | "corner" | "off"`, default `"label"`. Labels sharing a power of ten have it in the y title ("y [×10³]"), and the offset text is hidden. `"corner"` keeps matplotlib's offset text; `"off"` writes the numbers whole. An additive offset stays matplotlib's.
- **C5, aligned y titles:** the main frame's and every pad's y titles share one column on every page with a ratio pad or pads.
- **C6, normalisation:** `curves.normalise = false | "area" | "data" | "reference" | "first"`:
  - `"area"`: unit area.
  - `"data"`: each curve at the data's area over the data's bins. Refused on a page without data, naming it.
  - `"reference"`: the same at the reference's area (the data, else the first curve).
  - `"first"`: each series divided by its first drawn bin.
  - `[stats] normalise` takes false, `"area"` or `"data"`, and the method record names the rule.
- **C7, under- and overflow:** `axes.x.flow = "none" | "arrows" | "bins"`, default `"none"`, and `axes.x.flow_max = 4`. The flow comes from a `Histo1D`'s `bins(True)` and is never measured.
  - `"arrows"`: each curve's count past each end, "◀ n" and "n ▶", in its colour, at most `flow_max` lines, then "+n more".
  - `"bins"`: a hatched half-width bin past each end, the x range grown to hold it, its tick "≤ a" or "≥ b".
- **C8, palettes:** `petroff10` and `petroff8` (matplotlib 3.10's, copied as hex). The default stays `distinct`.
- **C9, metadata:** every PDF, SVG and PNG carries `Creator` "Heimdall, matplotlib <version>", `Title` the page's path, `Subject` the Run's name, and `Keywords` "doc:" plus 12 hex of the page document's sha256. A PDF carries no dates, and an SVG's ids are salted with the page's path. Two draws of an unchanged page are the same bytes.

## Decisions

- **V502** Round 32's choices: the data's stat part is drawn in the main frame alone; the label block adds `{summary}`, `{experiment}`, `{year}`, and `{energy}` is "√s = … TeV"; `axes.y.exponent = "label"` folds only a power of ten, an additive offset staying matplotlib's; y titles are aligned on every page with a pad; `curves.normalise = "data"` on a page without data is refused at that page; under- and overflow come from a `Histo1D`'s flow bins and are drawn on a linear, non-categorical x only; a file's `Creator` is "Heimdall, matplotlib <version>", no commit. Gave up: refusing at `check`; the commit in every page's bytes.

## Stable pages need

- `plots-style`: `data.errors`, `axes.y.exponent`, `axes.x.flow`, `axes.x.flow_max`, the palettes (keys.md is generated).
- `plots-curves`: `[plot.label]`, the normalise rules, the flow.
- `plot-backends`: `_stat`, `_exponent`, `_label_block`, `_flow_arrows`, `_flow_bins`, `told_of`; the y titles always aligned.
- `plots-data`: `[stats] normalise`'s choices.
