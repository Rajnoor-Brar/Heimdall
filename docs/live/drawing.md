---
id: live-drawing
summary: how mpl, the one drawer, draws a Run's pages: [plot] has no backend, and its pages are at plots/<set>/ with no backend level; its pool takes the cores of the process's affinity, capped by [plot] workers; a redraw is the same bytes
affects: plot-backends, settings-plot, plots-style, outputs, plots, plots-figures, plot-stage, first-run, housekeeping, reports, overlay, runner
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
- **`[plot] workers`** (int, at least 1, default 4) caps it; 0 is refused at `check`, naming the key.

## Decisions

- **V475** The backend level leaves the page tree (`plots/<set>/…`), and an older drawing's `root/` and `mpl/` stay where they are, kept and listed by `clean`, never moved or removed by a drawing (design 16 Q5, assumption 1).
- **V474** `[plot] backend` is retired as an ordinary unknown key, not a warning or a migration: one drawer leaves nothing to choose (design 16 Q5).
- **V469** mpl's pool is bounded by the process's affinity, not the machine's core count, and by `[plot] workers` (default 4), so a drawing started light stays light (design 16 Q25).

## Stable pages need

- `plot-backends`: one drawer, no `[plot] backend` (its link to the settings' `#backend` breaks `test_docs` until crystallised); the pool's size. `settings-plot`: generated. `plots-style`: the style is `framework/plot/style/base.toml` (its `code:` names `src/Apps/Paint/base.toml`, so `test_docs` fails on it until it is crystallised).
- `outputs`, `plots`, `plots-figures`, `plot-stage`, `first-run`: the page tree has no `<backend>` level (`plots/<set>/…`, `compare/<name>/…`, `statistics/<set>/figures/…`). `housekeeping`: `clean` lists an older drawing's folders and keeps them. `reports`: no `backend` section.
- `overlay`, `runner`: overlay runs no program; a ROOT file is read with uproot, its objects as Scatter2Ds, with no raw entries.
