# Round 09: implementation notes

## P1.1 Every key's new home (2026-11-25, at `e509c2a`; ⏸ for the developer's word)

The table holds one row per key as the code holds it: the 32 entries of `[plot]` in `framework/schema/run.toml`, the 55 leaves of `src/Apps/Paint/base.toml` (old path `plot.style.<leaf>`), and the 36 keys a figure takes (`schema.keys("figure")`, old path `figure.<key>`; a figure's page keys go where `[plot]`'s do). New paths are under `[plot]`, or under a figure as `figure.<path>`. It follows [the draft tree](00_Plan.md#the-draft-tree-p1-makes-it-exact). Checked by `forge/scratch/09/tree.py`, which reads the schema and `base.toml` itself and prints each key missing, placed twice, or not the code's. It prints nothing; its seams (a row deleted, a row doubled, a stale `plot.logy` row) each printed their line first. No two keys share a new path.

**For the developer, before the word:**
- **Rechecked 2026-11-29, at `b173eec`, with rounds 02–07 built.** `statistics` and `make_report` left `[plot]` in round 04: their two rows are gone (`tree.py` named them, then printed nothing). Round 07's `framework/schema/figure_classes.toml` names three `[plot]` keys, all in `metric`'s `refuses`: `band`, `ratio`, `normalise`. They follow the keys (the table below, "Figure classes"). The plan's "Blocked by: round 08's close" still stands open: round 08 is built, not reviewed or closed.
- **Not in the draft, placed by the object they describe:** round 08's `curves.lines`, `curves.x_bars`, `curves.alpha`, `data.alpha`, `axes.frame_width` (each into its own table), and a figure's `x_label`, `y_label` → `axes.x.label`, `axes.y.label` (the axis they title; `[plot]` has none, the `.plot`'s are the default).
- **Kept though they read like axes:** a figure's `x` and `y` are a scan figure's quantity and number, not axes.
- **`[plot.data]`** holds both the reference (`file`, `legend`, `map`) and the data's look (`colour`, `marker`, `marker_size`, `alpha`, `x_bars`) and `use`: one object, as the draft has it.
- **`[plot.ratio]`**: `show` (today's `[plot] ratio`) beside the style's `ratio.*`.

| Old path | New path | Type | Change | Note |
|---|---|---|---|---|
| `plot.backend` | `plot.backend` | str|list of str | kept |  |
| `plot.formats` | `plot.output.formats` | list of str | moved |  |
| `plot.band` | `plot.curves.band` | list of str | moved |  |
| `plot.fill_between` | `plot.curves.between` | list of table | renamed |  |
| `plot.objects` | `plot.objects` | list of str | kept |  |
| `plot.ratio` | `plot.ratio.show` | bool | renamed |  |
| `plot.y_gutter` | `plot.axes.y.gutter` | float | renamed |  |
| `plot.x_gutter` | `plot.axes.x.gutter` | float | renamed |  |
| `plot.x_range` | `plot.axes.x.range` | list of float|str | renamed |  |
| `plot.y_range` | `plot.axes.y.range` | list of float|str | renamed |  |
| `plot.auto_range` | `plot.axes.auto_range` | bool | moved |  |
| `plot.normalise` | `plot.curves.normalise` | str|bool | moved |  |
| `plot.void_empty` | `plot.curves.void_empty` | bool | moved |  |
| `plot.use_data` | `plot.data.use` | bool | renamed |  |
| `plot.min_entries` | `plot.curves.min_entries` | int | moved |  |
| `plot.range_pad` | `plot.axes.range_pad` | int | moved |  |
| `plot.sets` | `plot.sets` | list|table of int|str|list|table | kept |  |
| `plot.looks` | `plot.looks` | table | kept |  |
| `plot.derived` | `plot.derived` | table | kept |  |
| `plot.across` | `plot.across` | table | kept |  |
| `plot.across_from` | `plot.across_from` | table | kept |  |
| `plot.draw` | `plot.draw` | list of str | kept |  |
| `plot.split` | `plot.split` | int | kept |  |
| `plot.legend_metric` | `plot.legend.metric` | str | renamed |  |
| `plot.root_style` | `plot.style_file` | str | renamed |  |
| `plot.titles` | `plot.titles` | table | kept |  |
| `plot.legend_header` | `plot.legend.header` | str | renamed |  |
| `plot.data` | `plot.data` | table | kept | the reference's file and map, beside the data's look |
| `plot.style` | — | table | moved | gone: its tables are [plot]'s (the rows below) |
| `plot.figures` | `plot.figures` | table | kept |  |
| `plot.style.page.size` | `plot.output.size` | list | moved |  |
| `plot.style.page.aspect` | `plot.output.aspect` | str | moved |  |
| `plot.style.page.background` | `plot.output.background` | str | moved |  |
| `plot.style.page.dpi` | `plot.output.dpi` | int | moved |  |
| `plot.style.page.font` | `plot.output.font` | str | moved |  |
| `plot.style.page.margins.left` | `plot.output.margins.left` | float | moved |  |
| `plot.style.page.margins.right` | `plot.output.margins.right` | float | moved |  |
| `plot.style.page.margins.top` | `plot.output.margins.top` | float | moved |  |
| `plot.style.page.margins.bottom` | `plot.output.margins.bottom` | float | moved |  |
| `plot.style.text.title` | `plot.text.title` | float | moved |  |
| `plot.style.text.labels` | `plot.text.labels` | float | moved |  |
| `plot.style.text.legend` | `plot.text.legend` | float | moved |  |
| `plot.style.text.header` | `plot.text.header` | float | moved |  |
| `plot.style.text.page_title` | `plot.text.page_title` | float | moved |  |
| `plot.style.text.corner` | `plot.text.corner` | float | moved |  |
| `plot.style.text.side` | `plot.text.side` | float | moved |  |
| `plot.style.curves.palette` | `plot.curves.palette` | str | moved |  |
| `plot.style.curves.width` | `plot.curves.width` | float | moved |  |
| `plot.style.curves.lines` | `plot.curves.lines` | list | moved | not in the draft: round 08's (P1.2); the object it describes |
| `plot.style.curves.x_bars` | `plot.curves.x_bars` | bool | moved | not in the draft: round 08's (P1.2); the object it describes |
| `plot.style.curves.errors` | `plot.curves.errors` | str | moved |  |
| `plot.style.curves.fill` | `plot.curves.fill` | str | moved |  |
| `plot.style.curves.alpha` | `plot.curves.alpha` | float | moved | not in the draft: round 08's (P2.6); the object it describes |
| `plot.style.curves.band_alpha` | `plot.curves.band_alpha` | float | moved |  |
| `plot.style.curves.fill_alpha` | `plot.curves.fill_alpha` | float | moved |  |
| `plot.style.data.colour` | `plot.data.colour` | str | moved |  |
| `plot.style.data.marker` | `plot.data.marker` | str | moved |  |
| `plot.style.data.marker_size` | `plot.data.marker_size` | float | moved |  |
| `plot.style.data.alpha` | `plot.data.alpha` | float | moved | not in the draft: round 08's (P2.6); the object it describes |
| `plot.style.data.x_bars` | `plot.data.x_bars` | bool | moved |  |
| `plot.style.axes.tick_length` | `plot.axes.tick_length` | float | moved |  |
| `plot.style.axes.ticks_all_sides` | `plot.axes.ticks_all_sides` | bool | moved |  |
| `plot.style.axes.grid` | `plot.axes.grid` | str | moved |  |
| `plot.style.axes.titles_at_ends` | `plot.axes.titles_at_ends` | bool | moved |  |
| `plot.style.axes.title_offset` | `plot.axes.title_offset` | list | moved |  |
| `plot.style.axes.label_offset` | `plot.axes.label_offset` | float | moved |  |
| `plot.style.axes.frame_width` | `plot.axes.frame_width` | float | moved | not in the draft: round 08's (P2.2); the object it describes |
| `plot.style.axes.symlog_linear` | `plot.axes.symlog_linear` | float | moved |  |
| `plot.style.axes.scale.x` | `plot.axes.x.scale` | str | renamed |  |
| `plot.style.axes.scale.y` | `plot.axes.y.scale` | str | renamed |  |
| `plot.style.axes.scale.z` | `plot.axes.z.scale` | str | renamed |  |
| `plot.style.axes.ticks.x` | `plot.axes.x.ticks` | str | renamed |  |
| `plot.style.axes.ticks.y` | `plot.axes.y.ticks` | str | renamed |  |
| `plot.style.legend.position` | `plot.legend.position` | str | moved |  |
| `plot.style.legend.inset` | `plot.legend.inset` | list | moved |  |
| `plot.style.legend.spacing` | `plot.legend.spacing` | float | moved |  |
| `plot.style.legend.symbol` | `plot.legend.symbol` | float | moved |  |
| `plot.style.legend.gap` | `plot.legend.gap` | float | moved |  |
| `plot.style.ratio.heights` | `plot.ratio.heights` | list | moved |  |
| `plot.style.ratio.range` | `plot.ratio.range` | list | moved |  |
| `plot.style.ratio.limits` | `plot.ratio.limits` | list | moved |  |
| `plot.style.ratio.divisions` | `plot.ratio.divisions` | int | moved |  |
| `plot.style.ratio.decimals` | `plot.ratio.decimals` | bool | moved |  |
| `plot.style.ratio.gap` | `plot.ratio.gap` | float | moved |  |
| `plot.style.heat.map` | `plot.heat.map` | str | moved |  |
| `figure.band` | `figure.curves.band` | list of str | moved | a page key: as [plot]'s |
| `figure.fill_between` | `figure.curves.between` | list of table | renamed | a page key: as [plot]'s |
| `figure.ratio` | `figure.ratio.show` | bool | renamed | a page key: as [plot]'s |
| `figure.y_gutter` | `figure.axes.y.gutter` | float | renamed | a page key: as [plot]'s |
| `figure.x_gutter` | `figure.axes.x.gutter` | float | renamed | a page key: as [plot]'s |
| `figure.x_range` | `figure.axes.x.range` | list of float|str | renamed | a page key: as [plot]'s |
| `figure.y_range` | `figure.axes.y.range` | list of float|str | renamed | a page key: as [plot]'s |
| `figure.auto_range` | `figure.axes.auto_range` | bool | moved | a page key: as [plot]'s |
| `figure.normalise` | `figure.curves.normalise` | str|bool | moved | a page key: as [plot]'s |
| `figure.void_empty` | `figure.curves.void_empty` | bool | moved | a page key: as [plot]'s |
| `figure.use_data` | `figure.data.use` | bool | renamed | a page key: as [plot]'s |
| `figure.min_entries` | `figure.curves.min_entries` | int | moved | a page key: as [plot]'s |
| `figure.range_pad` | `figure.axes.range_pad` | int | moved | a page key: as [plot]'s |
| `figure.sets` | `figure.sets` | list|table of int|str|list|table | kept | a page key: as [plot]'s |
| `figure.split` | `figure.split` | int | kept | a page key: as [plot]'s |
| `figure.legend_metric` | `figure.legend.metric` | str | renamed | a page key: as [plot]'s |
| `figure.titles` | `figure.titles` | table | kept | a page key: as [plot]'s |
| `figure.legend_header` | `figure.legend.header` | str | renamed | a page key: as [plot]'s |
| `figure.class` | `figure.class` | str | kept |  |
| `figure.type` | `figure.type` | str | kept |  |
| `figure.name` | `figure.name` | str | kept |  |
| `figure.objects` | `figure.objects` | list of str | kept |  |
| `figure.metric` | `figure.metric` | str | kept |  |
| `figure.weight` | `figure.weight` | float | kept |  |
| `figure.sort` | `figure.sort` | bool | kept |  |
| `figure.op` | `figure.op` | str | kept |  |
| `figure.x` | `figure.x` | str | kept | a scan figure's quantity, not an axis |
| `figure.y` | `figure.y` | str | kept | a scan figure's number, not an axis |
| `figure.pages` | `figure.pages` | list of str | kept |  |
| `figure.columns` | `figure.columns` | int | kept |  |
| `figure.over` | `figure.over` | list of str | kept |  |
| `figure.configurations` | `figure.configurations` | list of str | kept |  |
| `figure.labels` | `figure.labels` | list of str | kept |  |
| `figure.x_label` | `figure.axes.x.label` | str | renamed | not in the draft; the object it describes is the x axis |
| `figure.y_label` | `figure.axes.y.label` | str | renamed | not in the draft; as `x_label` |
| `figure.style` | — | table | moved | gone: its tables are the figure's, the same tree as [plot]'s |

### Figure classes (framework/schema/figure_classes.toml), the rules that name a [plot] key

| Rule | Key now | Key after | Note |
|---|---|---|---|
| `metric.refuses` | `band` | `curves.band` | its message names the key as written: `a metric figure takes no curves.band` |
| `metric.refuses` | `ratio` | `ratio.show` | a figure's `[ratio]` table refused whole (a metric's page has no ratio) |
| `metric.refuses` | `normalise` | `curves.normalise` | as `band` |
