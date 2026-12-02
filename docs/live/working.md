---
id: live-working
summary: each page's numbers beside it as a csv, and a working file marking what the engine did to them
affects: plots-style, plot-backends, commands
issue: none
---

# The page's numbers and its working layer (live)

## Now holds

- **`<page>.numbers.csv`** (round 35 P7d.1, H6): `[plot.output] numbers = true` (the default) writes the numbers each page drew, beside it.
  - First, `#` lines from the method record: the page, the normalisation, the voids, the statistics' span, the data's alignment and the x rule.
  - Then a row for each bin of the data and of each curve: `curve`, `lo`, `hi`, `value`, `err_lo`, `err_hi`. On a page with a ratio pad, each curve's row adds `ratio`, `ratio_err_lo` and `ratio_err_hi` on that bin. The data's ratio columns are empty.
  - The values are those after every engine step, written by `PageNumbers.to_csv` from the numbers the page drew; nothing is computed again. Numbers are written to 10 digits, and one that is not finite is left empty.
  - Heat maps write none.
- **`<page>.working.<fmt>`** (P7d.2, F5): `heimdall plot --working`, or `[plot.output] working = true`, draws each page a second time in each format, marked from its numbers and method record (`framework/plot/mpl/working.py`):
  - the voided bins hatched;
  - the x gutters shaded;
  - the statistics' span between dashed lines, bracketed over the frame;
  - a box naming the data's alignment, the normalisation and each curve's factor, the voids and the span.
  The page itself is unchanged, byte for byte. A report's pages (`report_sources.pages`) leave a working file out: it is a page marked up, not a page of the set. Its colours are palettes.toml's `[working]`: `shade` (hatching and gutters), `span`, and `box` (translucent).
- **The flag** sets `plot_figures.WORKING` for the command alone. `drawing_settings` passes it to the drawing processes as `settings["working"]`. A detached plot runs its argv again, so the flag travels with it. It is a mode, not a `[heimdall]` preference.
- **The factors:** a page with `curves.normalise` set records each curve's factor in its method, `method["factors"]` (its values after over before, on its first bin both hold). A page without a rule keeps its method.

## Decisions

- **V505** Round 35's choices: `PageNumbers.to_csv` lives in `engine/page.py`; `output.numbers` (default on) and `output.working` are `[plot.output]` keys, read from the drawing's settings, so no page document changes; `--working` is a context variable listed in `NOT_PREFERENCES`; the engine records `method["factors"]` only where `curves.normalise` is set; the data's dropped bins are named, not marked one by one; the working file is a second figure, the page saved first; its colours are palettes.toml's `[working]`. Gave up: a look key; marking each dropped bin.

## Stable pages need

- `plots-style` / the output keys: `[plot.output] numbers` and `working`.
- `plot-backends`: `_page`'s csv and working file, and `working.annotate`.
- `commands`: `heimdall plot --working`.
