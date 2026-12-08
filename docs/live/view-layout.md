---
id: live-view-layout
summary: the stats views' sizes, spacing and text as look keys, [stats.layout] in a house style.toml; being built by round 52
affects: plots-style, stats-views
issue: none
code: framework/stats/style.toml, framework/plot/figures/forms/compose.py, framework/plot/figures/views.py
---

# The views' layout (live)

## Now holds

- **`[layout]` in stats' look** (`framework/stats/style.toml`), overridden by a house style.toml's `[stats.layout]`, each key checked by `schema/look.toml [keys.stats]`:

| key | default | what it moves |
|---|---|---|
| `figure_width` | 7.2 in | a figure's width |
| `panel` | 2.4 in | a panel's height in a composition |
| `row` | 0.17 in | a labelled row's height (bars, intervals, dots, grid, table) |
| `frame` | 1.4 in | a labelled form's room above and below its rows |
| `words` | 1.0 in | a text-only figure's height |
| `side_ratio` | 3.0 | a `sides` composition's main panel against each side |
| `print_most` | 12 | the most rows or columns a grid prints its numbers in |
| `cell_room` | [18, 8] pt | the least width and height a grid cell needs to print its number |
| `line_width`, `marker_size` | 1.2, 3.0 pt | the lines', steps' and dots' strokes |
| `bar_pad` | 0.05 | the space between a colour bar and its panel, a share of the axes |
| `text.cell`, `text.mark` | 6, 7 pt | a grid cell's number, a bar's mark |

- **A key redraws only its views:** `[layout]` is in every view's stamp (`views.WHOLE`), so a change to it redraws them all; the defaults draw what the constants drew, byte for byte.

- **Strata** names a slice by its value's own label (`[quantities.<q>].points[].label`), the quantity's label before it unless the value's says `x = v`; a rule between quantities; a metric's column by its symbol (`stats.metrics.symbol`: `SYMBOLS`, else its id's tokens by `TOKENS`); category names above, each on the lowest level it overlaps none on, measured when drawn.
- **Parallel** by default (`[parallel]`): `paths = "field"`, `box = false` (no frame), `nodes = "table"` (a marker each value on its axis, the values a height holds in a table left of the axes, a column an axis; the figure widens by it). `nodes = "axes"` names each value beside its axis, as before.

## Decisions

- **D1 The layout is look** (round 52, design 26): sizes and spacing are keys of stats' look, not constants in the forms.
