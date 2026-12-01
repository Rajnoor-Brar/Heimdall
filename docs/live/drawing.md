---
id: live-drawing
summary: how mpl, the one drawer, draws a Run's pages at plots/<set>/: no [plot] backend; a pool bounded by the process's cores and [plot] workers; a redraw is the same bytes
affects: paint, plot-backends, settings-plot, plots-style, outputs, plots, plots-figures, plot-stage, first-run, housekeeping, reports, overlay, runner, plots-statistics, errand-file
issue: none
---

# Drawing (live)

## Now holds

- **matplotlib draws every page** (round 24 P3.2, V474). `[plot] backend` is gone from the schema, so a document that names it meets the unknown-key error, as any retired form does; `plot_figures.mpl()` is the drawer (imported when first drawn). An old Run's `plot.toml` written with `backend = …` is refused until rewritten (P3.7).
- **mpl's pool** draws `min(pages, cores of the process's affinity, [plot] workers)` pages at once (`mpl/backend.draw`, `_cores`): under `taskset -c 0-5` at most six, whatever the machine has. `os.cpu_count()` stands in where there is no affinity (macOS). One worker draws in-process.
- **Same numbers, same bytes:** mpl saves a PDF with no creation date and an SVG with no date and its ids from a fixed salt (`mpl/backend.save`), so a page's hash changes only when its drawing does.
- **The style's home is `framework/plot/style/`** (round 24 P3.1): `base.toml`, every look key and its default, and `markers.toml`, `data.marker`'s names as matplotlib draws them (no ROOT column). The runner, the docs and mpl read them there; `framework/plot/palettes.toml` stays where it is.
- **A set's pages are at `plots/<set>/`** (round 24 P3.3, V475): `plots/<set>/[<cell>/][<figure>/]<object>.<fmt>` with `index.html`, its sheets at `plots/<set>/sheets/`, a compare figure's at `compare/<name>/[<cell>/]…`, a metric's at `statistics/<set>/figures/<cell>/<name>/…`; `plots/index.html` links each set's `index.html` (`plot_pages._located`, `plot._draw`). A drawing clears its set's folder but for `root/`, `mpl/` and `yoda/` (`sweep_sets.OLDER_DRAWINGS`): an older drawing's pages, read by nothing now and kept.
- **`heimdall clean` lists an older drawing's folders** (`house_clean.older_drawings`): `plots/<set>/{root,mpl,yoda}/`, and the same under `compare/<name>/` and `statistics/<set>/figures/`, each as `kept … (an older drawing's pages, read by nothing since round 24: remove by hand)`; it removes none of them.
- **A report reads a set's pages from `plots/<set>/`** (`report_sources.sets`, `pages`): a set is a plot folder with an `index.html`; `sheets/` and the older drawings' folders are skipped. The report's `backend` section is gone from `report.toml`, so a report document naming it meets the unknown-key error.
- **`heimdall overlay` draws as a Run does** (round 24 P3.5): the engine's numbers (`plot._computed`), then mpl (`plot_figures.mpl().draw`); no program is run. A YODA file is read as it is (its `/RAW` twins void by min_entries). A `.root` file is read with uproot (`overlay._root_curves`): a TH1's bins (edges, contents, errors) and a TGraph's points (its four errors, when it has them) are written as Scatter2Ds into `.cache/overlay/<key>/root/f<i>-<point>.yoda`, a curve per point of an App_yd2rt merged sweep, else one; a ROOT file gives no raw entries. `--style FILE` lies over `framework/plot/style/base.toml`, after the machine's and the work dir's `style.toml`.
- **No program draws or reads a page** (round 24 P3.4, V476): Paint's path is gone from the runner (`plot._paint`, its batches, `PAINT_BATCH`, the `Paint.exe` checks; `plot_data.merge`, `convert`, `root_name`; `plot_style.for_root`; `labels.tlatex`, `root_text`). No sweep is merged into a `.root` and no data converted, so `App_yd2rt` is run by nothing in the plot stage.
- **A page's document holds YODA's names and labels as written** (V476): a curve is `yoda`, `path`, `point`, `raw` (its `/RAW` twin's path) and `label`, a band member `yoda`, `path`, `point`; the data `yoda`, `path`, `label`; no `file`, `object` or `root_raw`. Its labels and titles are LaTeX, as the layers wrote them (a TLatex label read as LaTeX, V65); the file on disk is the document as held. A statistics row's `point` is the curve's `point`; a report's figure CSV reads `point` and `path` (an older document's `object` is read for its point).
- **A report's drawing has no rescue** (G6 retired with Paint): a page the engine refuses is said failed and left out, as in a Run's drawing; `fallen.json`, a figure's `fallback` and the plan's `missing` are gone. A drawing's stamp (`drawn.key`) holds the plot code's hashes and no program's.
- **Paint's sources and tests are deleted** (round 24 P3.6): `src/Apps/Paint/` (so `make` builds no Paint), `tests/cxx/test_paint_*.cc`, `test_paint.py`, `test_paint_bins.py`, `test_one_meaning.py`. Their drawing checks run against mpl in `tests/runner/test_mpl_drawing.py` (read back from the saved page), every `base.toml` key's effect in `tests/runner/test_style_read.py`, the line widths in `tests/runner/test_line_width.py`; their arithmetic is the engine's tests' (round 23 P1). A built `Paint.exe` is left in the apps folder, run by nothing here.
- **A page mpl cannot draw leaves its traceback in the drawing's log folder** (V204): `records/<A>/<E>/<R>/logs/plot/<page>.log`, digested as a tool's output is, and the line saying it failed names it (`(log: …)`). With no drawing under way (`heimdall overlay`) nothing is logged.
- **`latex.toml` has no `[tlatex]`**: no label becomes TLatex, so the LaTeX → TLatex commands are gone; a work dir's `latex.toml` naming `[tlatex]` meets "has no table", as any table the shipped file lacks.
- **A style value no drawing can use is refused at `check`** (I-195), naming its key: `axes.frame_width` and `output.dpi` at or below 0, a side of `output.size` at or below 0, a `ratio.heights` entry at or below 0, `ratio.gap` below 0 (`plot_style.BOUNDS`). Paint refused them at its drawing; matplotlib would take them.
- **`--plan` says `plot: N page(s) per object in totality …`**, with no backend (it called the retired `backends()` from P3.2 to P3.4).
- **`[plot] workers`** (int, at least 1, default 4) caps it; 0 is refused at `check`, naming the key.

## Decisions

- **V476** A page's document is the engine's and mpl's alone: YODA names and LaTeX labels, written as held; a reader of an older document may find Paint's `object` (design 16, Q3 and Q10: ROOT stays in the stack, read by uproot where a file is ROOT's).
- **V475** The backend level leaves the page tree (`plots/<set>/…`), and an older drawing's `root/` and `mpl/` stay where they are, kept and listed by `clean`, never moved or removed by a drawing (design 16 Q5, assumption 1).
- **V474** `[plot] backend` is retired as an ordinary unknown key, not a warning or a migration: one drawer leaves nothing to choose (design 16 Q5).
- **V469** mpl's pool is bounded by the process's affinity, not the machine's core count, and by `[plot] workers` (default 4), so a drawing started light stays light (design 16 Q25).

## Stable pages need

- `paint`: Paint is gone, its sources deleted; the engine and mpl hold its rules (its `code:` names the deleted files, so `test_docs` fails on it until crystallised; `plots-statistics` likewise names `Transform.hh`).
- `plot-backends`: one drawer, no `[plot] backend` (its link to the settings' `#backend` breaks `test_docs` until crystallised); the pool's size. `settings-plot`: generated. `plots-style`: the style is `framework/plot/style/base.toml` (its `code:` names `src/Apps/Paint/base.toml`, so `test_docs` fails on it until it is crystallised).
- `outputs`, `plots`, `plots-figures`, `plot-stage`, `first-run`: the page tree has no `<backend>` level (`plots/<set>/…`, `compare/<name>/…`, `statistics/<set>/figures/…`). `housekeeping`: `clean` lists an older drawing's folders and keeps them. `reports`: no `backend` section.
- `overlay`, `runner`: overlay runs no program; a ROOT file is read with uproot, its objects as Scatter2Ds, with no raw entries.
- `plots-statistics`, `reports`, `plot-stage`: a page's document has no ROOT keys; no rescue drawing in a report. `runner`, `plots`, `errand-file`: a label is written as LaTeX, never converted to TLatex; `latex.toml` has no `[tlatex]`.
