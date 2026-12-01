---
id: live-mpl-native
summary: matplotlib in its own terms: no pyplot, a figure of its own per page; one tick grammar for every axis; the ROOT-worded keys renamed
affects: plot-backends, plots-summary, plots-style
issue: none
---

# matplotlib's own terms (live)

## Now holds

- **No pyplot** (round 25 P4.2): a page is drawn on a `matplotlib.figure.Figure` with its own Agg canvas (`mpl/backend.new_figure`), its rcParams set inside an `rc_context` from defaults; a statistics bar page likewise (`bars._page_figure`). Nothing global is made or closed, and `tests/runner/test_mpl_drawing.py` refuses a `matplotlib.pyplot` import in `plot/mpl/` or `bars.py`. The pages' bytes are as before (the copy: 984 pages, the bar graphs' 492 PNGs).
- **The pool's bound is tested** (P4.1, built in round 24, V469): under an affinity of two cores and `[plot] workers` 4, three pages start two workers.
- **One tick grammar for every axis** (P4.4): `axes.x`, `axes.y` and the ratio pad each take `ticks` and `minor`.
  - `ticks`: `"auto"` (matplotlib's own choice), a number N (at most N steps across the range, the step rounded to 1, 2 or 5 times a power of ten), or a list of the values to mark. A log axis keeps its decades under a number.
  - `minor`: the gaps a step is cut into; `0` or `1` none, `"auto"` 5 under a number and matplotlib's own choice otherwise.
  - `ratio.divisions` (ROOT's 512) is gone: `ratio.ticks = 12`, `ratio.minor = 5` draw the same.
- **Renamed in matplotlib's terms** (P4.4): `axes.title_offset` → `axes.title_pad = [x, y]`, points between the tick labels and the title, either `"auto"` (default `[2.0, "auto"]`; the ROOT preset `[2.0, 7.5]`). The old keys are refused as unknown keys.
- **Opt-in looks** (P4.4), defaults drawing as before: `axes.y.margin` (default 0.1, the share of the y range left above the highest point, and below the lowest on a log axis) and `heat.whole_bins` (default true: the map's range widened to whole bins; false: exactly the range given, recorded in the method record).
- The copy's pages are byte-identical to before (984 pages).
- **Fonts embedded, not Type 3** (P4.5): `pdf.fonttype` and `ps.fonttype` 42 for a page and a bar graph. Pagella is OpenType with CFF outlines, so `pdffonts` names it `CID Type 0C (OT)` and poppler warns of a mismatch; every reader tried draws it. Every PDF's bytes changed once; PNGs did not.
- **A bar graph's PDF and SVG are undated** (P4.5): no `CreationDate`, an SVG's ids from a fixed salt, so a bar graph drawn twice from the same rows is the same bytes, as a page is.

## Stable pages need

- `plot-backends`: the drawer makes its own figures; no pyplot. Fonts embedded under `fonttype` 42; the bar graphs undated too.
- `plots-style`: the tick grammar (`ticks`, `minor` for x, y and the ratio), `title_pad`, `axes.y.margin`, `heat.whole_bins`; no `divisions`, no `title_offset`.
