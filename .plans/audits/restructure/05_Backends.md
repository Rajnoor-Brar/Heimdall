# 05 · The backends: mpl and Paint alike, matplotlib used fully, palettes

Source: `Prompt.md`: unification of mpl and root ("either both support a key or option, or neither does"); matplotlib's dpi, figure size, background and transparency, aspect ratios of the plot pad and the ratio pad, tick density, symlog and logit scales, secondary axes, axis label positions, grids, font sizes ("are we held back by the ghost of rivet-mkhtml"); built-in colour palettes. And the developer's word in this session (2026-11-16): **mpl mimics mkhtml's look through default values, not through a handicapped backend.** Stage 1, read at `fc70439`.

## What holds today

- **One style file for both:** `src/Apps/Paint/base.toml`, 40 keys (counted from the file), laid under `[plot.style]` and a figure's style.
- **mpl honours 11 of them** (`framework/plot/mpl/backend.toml`, `[style] honoured`, plus `OWN` in `backend.py:60`) and **refuses the other 29** for `backend = "mpl"`: `page.size`, `page.dpi`, `page.font`, `page.margins.*`, `text.title`, `text.labels`, `text.page_title`, `text.corner`, `curves.palette`, `curves.width`, `curves.errors`, `data.*`, `axes.*`, `legend.inset`, `legend.spacing`, `legend.symbol`, `legend.gap`, `ratio.heights`, `ratio.decimals`.
- **mpl draws through rivet-mkhtml's model:** a page's settings are translated into mkhtml `.plot` keys (`LegendAlign`, `LegendXPos`, `RatioPlotYMin`, `PlotSizeX`…; `transforms.py` `_plot_block`, `backend.toml`'s legend tables), read back by rivet's `get_plot_configs`, and drawn by the calls of mkhtml's generated script, under YODA's `default.mplstyle` (`backend.py:1-21`, `125-150`, `300-345`). Its own docstring: "until the user has verified them, they are mkhtml's look".
- **The palette:** Paint's is `base.toml`'s five colours; mpl's is `default.mplstyle`'s colour cycle (`backend.py:330`), whatever `curves.palette` says (refused). The report's and the bar graphs' colours are constants in `plot/figures/document.py:23-35`, `bars.py:246-247` and `typeset.py:476`.

## Findings

### 5.1 mpl is held back by mkhtml's model, not by matplotlib · high · confirmed by reading
Every key mpl refuses is one mkhtml's `.plot` format has no word for. matplotlib has each: `figsize`, `dpi`, `rcParams["font.family"]`, `subplots_adjust`, `linewidth`, `fill_between`, marker and size, `tick_params`, `legend(borderaxespad, labelspacing, handlelength, handletextpad)`, `gridspec height_ratios`, a `FormatStrFormatter`. **Proposed, on the developer's word:** mpl draws from the page document and `base.toml` directly, as Paint does, with no `.plot` block and no `get_plot_configs`; mkhtml's look becomes a **style preset** (`heimdall:mkhtml`, a `[plot.style]` of mkhtml's values: its figure size, fonts, margins, colour cycle, ratio 6:3), which a config names or not. The numbers mkhtml computes (YODA's `rebinTo`, `safeDiv`, the ratio's rebinning) are kept: they are data, not look. Then `backend.toml`'s `honoured` list and `OWN` are deleted. **Overlaps** I-162 (mpl draws no band), I-47. **Check:** `grep -n "LegendAlign\|get_plot_configs\|mkPlottingScript" plot/mpl/` finds nothing; every `base.toml` key is accepted by both backends; a page drawn with the mkhtml preset matches today's mpl page by eye (the developer's), and one without it follows `base.toml`.

### 5.2 One key, one meaning, in both backends · high · confirmed by reading
After 5.1 the rule is: a key is in `base.toml` only if both backends draw it, and a backend that cannot is a defect, not a refusal. Known differences to close: `curves.errors = "band"` (I-162), the corner titles' anchor beside an out-right legend (I-162), heat maps Paint-only (I-48), `legend.position = "best"` mpl-only (`backend.toml`'s `[legend.best]`). **Check:** a test lists `base.toml`'s keys and each backend's reader, and fails on a key one backend leaves unread.

### 5.3 matplotlib features the prompt names, against today · medium · confirmed by reading
| Wanted | Paint today | mpl today | After 5.1 |
|---|---|---|---|
| dpi | `page.dpi` | refused | one key, both |
| figure / page size | `page.size` | refused (mkhtml's `PlotSizeX`) | one key, both |
| background, transparency | none (white) | none | new: `page.background = "#fff" \| "none"` (PNG alpha, PDF no fill) |
| main pad and ratio pad aspect | `ratio.heights` | refused | one key, both; plus `page.aspect` of the main frame |
| tick density | `ratio.divisions` (ROOT's) | ratio only | `axes.ticks = { x = N, y = N }` both, `MaxNLocator` / `SetNdivisions` |
| symlog, logit | `[plot] logx`, `logy`, `logz` (log or not) | the same | `axes.scale = "linear" \| "log" \| "symlog" \| "logit"`, Paint: log and linear only (5.2 says which) |
| secondary axes | none | none | `axes.secondary = { x = "<expr>" }`: matplotlib `secondary_xaxis(functions=…)`; Paint has `TGaxis`: a design question (gate Q5.3) |
| axis label positions | `axes.titles_at_ends` | refused | one key, both |
| grids | none | none (mplstyle's) | `axes.grid = "none" \| "major" \| "both"` |
| font sizes | `text.*` | 3 of 7 | all, both |

The table's "today" column comes from `base.toml`, `backend.toml` and the schema's `[plot]` keys (`schema/run.toml:709-1074`). **Check:** each row decided at the gate, then a key in `base.toml` per row taken, with a page drawn by each backend.

### 5.4 Palettes: one list, served in order, named presets · medium · designed here
Today a palette is a list of five (`base.toml`) and mpl ignores it. The prompt's idea, taken loosely: palettes as data, `framework/presets/palettes.toml`, each a list served first to last, the most distinct first. Proposed presets: `distinct` (a qualitative set's strongest colours, then its lighter variants), `rainbow` (one shade from each hue family, red to pink, then a second shade of each), `similar` (one hue, light to dark, for an ordered scan), `mkhtml` (its cycle, for 5.1's preset), `paint` (today's five). `curves.palette = "distinct"` names one; a list stays allowed. The report's own colours (`document.py`, `bars.py`) read the same file. The colours themselves are chosen in the design plan, checked for contrast on white and for colour-blind separation; the sources the prompt lists are references, not dependencies. **Check:** `palettes.toml` exists, both backends read `curves.palette` from it, and a test draws 12 curves and finds 12 distinct colours.
