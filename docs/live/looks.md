---
id: live-looks
summary: the looks' vocabulary: look.toml's kinds and keys for every owner, the grammars in code, one checker of a style layer
affects: plots-style, plots-statistics, plots-summary, errand-file
issue: none
---

# The looks' vocabulary (live)

## Now holds

- **`framework/schema/look.toml`** (round 41 P3.1): names and rules, no values. `[kinds.<kind>]` says what a value of the kind is: its `type` (number, int, bool, str, list shaped as the owner's default, pair, any) and the `check`, a grammar kept in code. `[keys.<owner>]` gives every look key of an owner, dotted, its kind and any `choices`, `auto`, `above`/`min`/`max` (a number, or each number of a list), `says` (a bound's own words) and `range` ("must be from … to …"). `[keys.plot]` is base.toml's 94 keys, the reverse held by `tests/runner/test_look.py`.
- **`runner/look.py`** (rank 4) reads it once (`vocabulary`, which refuses a kind whose `check` is no grammar), and holds the grammars (`CHECKS`: ticks, minor, legend_position, output_size, title_pad, unit_range, fill_style, colour_by, colormap, palette, colour, colours, background, marker, lines), `kind_of`, `choices`, `ranges`, `of_kind`, `check_value` and `check(owner, layer, where, defaults)`, a layer walked against an owner's defaults.
- **`plot_style.check_style`** is `look.check("plot", …)`; its refusals keep their words. `plot_figures.STYLE_CHOICES` and `STYLE_RANGES`, `plot_style.TICKS` and `MINOR` are views of the vocabulary; `plot_style.BOUNDS` is gone into it (`says`). `plot_style.ticks_ok` and `markers` are `look`'s. `LEGENDS`, `AXIS_SCALES`, `CURVE_FILLS` and `CURVE_LINES` stay constants for their other readers, held equal to the vocabulary's by a test.
- **`look.resolve(owner, *layers)`** (P3.2) is the owner's defaults (`look.defaults`, its file read once), each layer checked by `check` and merged over them, the last winning. A palette's name and a colour map's name stay names. `plot_style.style_of` and `merge_style` are `look`'s for `plot`, their results as before.
- **`framework/stats/style.toml`** holds stats' values: `[colours]` (ink, muted, gridline, surface, series, accent, the bars' colours), `[page]` (size, body, small, dpis), `[landscape] map`, `[summary]` (density, map, ratio_map), its keys `look.toml`'s `[keys.stats]`.
- **A `style.toml`'s `[stats]` table is stats' layer** (P3.2): `house_style()` is the rest, plot's, as before; `house_stats()` is the `[stats]` tables, checked as stats'. `plot_style.stats_look(stats)` resolves stats' look: its defaults, the house's `[stats]`, then the errand's `[stats.landscape_map]` and `[stats.summary] density`, which keep their names.
- **`[stats] formats`** (P3.2): the formats of stats' drawings (the views; the bar graphs and landscapes until rounds 50 and 44), `default` meaning `[plot]`'s output formats; `measure` reads it through `plot_style.stats_formats(errand)`.
- **Stats' drawings take their look** (P3.3): `statstable.write_set(…, stats=)` resolves it once a set (`stats_look`) and passes it to the views and `summary_of` (`bars.draw`, `bars_page.page` and `landscape.draw` until rounds 50 and 44) (`look=`), which read every colour, the page's size, the text's sizes and the resolutions from it. The summary's model names a colour by its role, a `document.Paint` (`ink`, `surface`, a place on `[summary] map` or `ratio_map`); a `document.Scale(look)` paints them in `webpage` and `typeset`, and draws the bar graphs and landscapes. No module under `framework/plot/figures/` reads `palettes.toml` (`test_look.py`).
- **The report keeps `[report]`** (W8): its summaries and bars are painted by `report_place._scale`, stats' defaults with `palettes.toml [report]`'s colours and maps.
- **An errand without `[stats] landscape_map`** draws the look's `[landscape] map` (`stats/style.toml`'s, or a house's `[stats.landscape]`), no longer the schema's default.

## Decisions

- **V544** One vocabulary of looks for every owner: a key's name, kind, choices and range are written once, in `look.toml`, and a leaf name two owners use has one kind (S1: one name, one meaning). Each owner's values are its own: plot's in `base.toml`, stats' in `framework/stats/style.toml`; a style file's `[stats]` table is stats', the rest plot's; neither reads the other's. A drawing takes its owner's resolved look as an argument and reads every colour, size and resolution from it.

## Stable pages need

- `plots-style`: the vocabulary, where a key's kind and choices are written; `check_style` by it; `resolve`; a style file's `[stats]` table.
- `plots-statistics`, `plots-summary`: stats' look (`stats/style.toml`, a house's `[stats]`), what it colours and sizes; the report's in `[report]`; the landscape's map from the look.
- `errand-file`: `[stats] formats`.
