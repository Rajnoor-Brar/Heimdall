---
id: decisions-drawing
summary: why pages are drawn as they are: the backends there were, Paint and its retirement, one drawer and one style, the engine's port
---

# Decisions: drawing

The full account of each before V400 is at tag `docs/pre-rebuild`, in `docs/07_Record.md`. What a page holds and how sets choose it: [decisions-plots](plots.md).

- **V10** YODA plotting was `rivet-mkhtml`. Superseded for new pages by V71; the backend is gone (V260).
- **V27** Paint looks like rivet-mkhtml by default, and its style is TOML.
- **V28** (gone, V260) `backend = "both"`: one run draws both backends from the same page configs.
- **V48** The yoda backend's ratio window is Paint's.
- **V50** The yoda legend title follows `text.header`.
- **V64** Paint draws many pages in one process, starting ROOT once per batch. Superseded by V474.
- **V70** Paint's pages get an index: a section per cell.
- **V71** The mpl backend draws mkhtml's pages in-process, from mkhtml's own library.
- **V220** Overflow marks past an explicit `y_range`; the yoda backend labelled deprecated.
- **V260** The yoda backend and `both` are gone: a file naming them is refused and `migrate` rewrites it. mpl owns the transforms it borrowed; the YODA library stays. Supersedes V28 and V220's label.
- **V364** One opacity for every band, `curves.band_alpha`, 0.25 in both backends: the two had drawn the same band three ways.
- **V385** Both backends draw one style, `base.toml` with the layers over it, and a key means the same in each (`test_one_meaning.py`). A difference left is a tool's signature, not a meaning. Superseded by V474.
- **V386** mkhtml's look is the default in both backends (the developer, 2026-11-23); `heimdall:root` gives back Paint's look before it.
- **V387** A colour is `#rrggbb`, or `#rrggbbaa` with an alpha, in every key and in both backends; an explicit alpha key wins over a colour's alpha, which wins over `base.toml`'s default. ROOT's names and numbers are gone.
- **V388** A marker is a name from `src/Apps/Paint/markers.toml`, which gives each backend its own form; a ROOT marker number is gone. Superseded by V474.
- **V389** Every colour drawn is data in `framework/schemas/style/palettes.toml`, read by one loader: the curves' palettes (`distinct` the default, scored for contrast and colour-blindness by `test_palettes.py`), the grid's, the report's and the terminal's. A palette served past its end says so.
- **V390** An axis's scale is `axes.<a>.scale` (linear, log, symlog, logit, or `auto`: the `.plot`'s own flag); `[plot] logx`, `logy` and `logz` are gone. Paint draws the axes ROOT cannot itself.
- **V391** A width is in points in every format of both backends.
- **V392** The ratio pad lays a curve on the reference's bins by the mean weighted by each bin's inverse relative variance, in both backends; the statistics keep their width-weighted integral.
- **V469** mpl's pool is bounded by the process's affinity, not the machine's cores, and by `[plot] workers` (default 4), so a drawing started light stays light. Gave up: idle cores outside the affinity.
- **V470** The engine ports Paint, numbers and all; a number that changes is a later choice, never a porting slip. Its sums stay sequential, so its answers equal Paint's, not within a tolerance. Gave up: numpy's vectorised sums.
- **V471** A non-finite number in `ranges.json` is `null`, where Paint printed `-nan`, which no JSON reader takes.
- **V472** mpl's ratio window is Paint's: each curve's ratio over the reference on the reference's bins (weighted), not the reference over itself nor matching edges only, which could cut a curve off.
- **V473** mpl became the default drawer, and nothing was converted to ROOT unless Paint drew. Superseded by V474.
- **V474** One drawer: `[plot] backend` is retired as an ordinary unknown key, not a warning or a migration, and Paint is deleted; ROOT stays in the stack, read by uproot where a file is ROOT's. Gave up: Paint's look, but for `heimdall:root`'s values.
- **V475** The backend level leaves the page tree (`plots/<set>/…`); an older drawing's `root/` and `mpl/` stay, listed by `clean`, never moved or removed by a drawing.
- **V476** A page's document is the engine's and mpl's alone: YODA names and LaTeX labels, written as held; a reader of an older one may find Paint's `object`. Gave up: the ROOT names an older tool read.
- **V490** A page and a bar graph are drawn on a fresh `Figure` of their own (round 25 P4.3): making it and its axes is about 3 % of a page's 1.1 s (measured on the copy's `best` set). Gave up: one reused canvas per worker.
- **V491** Round 25's open questions at their defaults: `legend.data_marker = "special"`, fonts embedded as `fonttype` 42, the native title from `Title`, else `LegendTitle`. Gave up: Type 3 fonts, which avoid poppler's warning and 37 s of the stats stage.
- **V497** Axes' choices: `"centred"` edge labels are matplotlib's centring, `"drop"` cuts only a joined pad's joint; `categories` re-indexes bins to i ± ½; a `.plot`'s LogX on a categorical page is drawn linear with a warning; grid looks are sub-tables. Gave up: refusing an analysis's own LogX.
- **V498** Legend choices: the header's gap set on matplotlib's own packer (a private attribute), so the legend stays one Legend; `legend.scale` scales all but the inset; a stack with a band refused; the page's fixed quantities are the swept ones with one value on it. Gave up: a packer of our own.
- **V499** Rivet's reference file is found by searching `RIVET_DATA_PATH`, then Rivet's data folders, in Rivet's order, never by `rivet.findAnalysisRefFile`, which would load Rivet into Heimdall; the document records Rivet's version. Gave up: importing the rivet module.
- **V500** Pads: a `[[plot.pads]]` pad is linear; a difference's window symmetric about 0, a pull's at least ±3; with pads, `ratio.show` draws none of its own; fills and `"drop"` act on the main frame and ratio pad alone; a figure's list replaces [plot]'s. Gave up: a log pad among linear ones.
- **V501** Fits: iminuit's MIGRAD on Heimdall's own χ², not `LeastSquares`; starting values from the bins; an unknown curve refused at its page; `fits.csv` a row per parameter; a set's fits in its stamp. Gave up: checking the curve at plan time.
- **V502** Canonical page choices: data's stat part in the main frame alone; the label block's `{summary}`, `{experiment}`, `{year}`, `{energy}`; `exponent = "label"` folds a power of ten only; flows from a Histo1D on a linear x; `Creator` names no commit. Gave up: refusing at `check`; a commit in every page.
- **V503** Sweep colours: three look keys in `[curves]`; `plot_pages.sweep_of` decides at paging; on a coloured page every curve takes the map's colour; any matplotlib map; the bar titled by the quantity; `colour_by = "auto"` past 8 curves. Gave up: `false` as the default.
- **V505** Working-twin choices: `PageNumbers.to_csv` in the engine; `output.numbers` and `output.working` are `[plot.output]` keys, so no document changes; the engine records factors only where normalised; dropped data bins named, not marked; colours from palettes.toml. Gave up: a look key; marking each bin.
- **V530** One registry for colour maps and heat maps, their keys and defaults apart: a heat map fills areas with its whole map; a sweep's curves are thin lines on white, where a map's light end vanishes, hence `colormap_range` (the developer's question, 2026-12-03).
- **V531** Maps and their names in TOML, never in Python (the developer's word); matplotlib's names generated, Crameri's tables copied once, so a map does not move with a package (as `petroff10` was copied). A test greps the drawing code for a map's name.
- **V532** Crameri's continuous maps, all 39 not in matplotlib (the categorical `*S` left out), from cmcrameri 2.0.2 on conda-forge (PyPI does not answer from the lab PC; the developer's yes to the download).
- **V533** Stops as colours and `{"<position>" = colour}` (the developer's form); `colormap_range` defaults to the whole map, so no page changes (the developer's word).
- **V534** The defaults (the developer's word, 2026-12-03, after trying `magma_r` and `RdPu_r`): `heat.map` and `curves.colormap` `viridis`; `[stats] landscape_map` `viridis`, so the best is the dark end; since round 59 the look's `[landscape] map` (`viridis_r`), the key's default `default`.
- **V535** A layer's own map name is checked against the merged style, not the layer alone; a run's kept document is not checked again until `--keep style` takes the config's.
- **V536** The report's ratio is one diverging map read from its middle, sampled exactly between stops (not matplotlib's 256-entry table), so the summary's shades are byte-identical.
- **V537** `legend.names` is a page key, not a look, layered by `plot_style.chosen` and applied where plot_points and sets' batches both pass; it changes only text, a curve's look keeping its groups. `[]` gives blank entries, never the Run's name.
- **V538** A hidden quantity's key is drawn only for a set's look roles (`Batch.roles`): a title, the label, an entry per value. `legend.key` and `legend.key_colour` are looks; the document carries the key only when `legend.key` is true.
- **V542** Compute, then draw: what a pass draws is a graph of jobs, run through one pool a command. The order is the groups' as listed (a set finishes before the next starts), the costliest job first within one, so the long pages do not finish last.
- **V543** A drawing job's failure is its own: what needs it is skipped, the rest drawn; a dead worker's jobs rerun alone, so only the killer fails. A stop starts nothing, gives running drawings `stop_grace`, ends commands at once, and keeps whole groups whole, finished work stamped.
- **V544** One vocabulary of looks, `look.toml`: a key's name, kind, choices and range written once, one kind a leaf name. Each owner's values are its own (plot's `base.toml`, stats' `stats/style.toml`), neither reading the other's; a drawing takes its owner's resolved look.
- **V554** A fill, a shading between curves and a band share one style grammar and one drawing helper, with a hatch's colour, alpha and width its own keys, each falling back to what was drawn before. Gave up: a hatch look table (`hatch = { colour, alpha, width }`), unlike the flat `fill_*` keys beside it.
- **V605** The landscape's colour map has one default, the look's `[landscape] map`; `[stats] landscape_map` says `default`, as `[stats] formats` does. Gave up: a schema default no landscape reached.
