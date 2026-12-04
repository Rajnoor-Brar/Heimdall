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

## Decisions

- **V544** One vocabulary of looks for every owner: a key's name, kind, choices and range are written once, in `look.toml`, and a leaf name two owners use has one kind (S1: one name, one meaning). Each owner's values are its own: plot's in `base.toml`, stats' in `framework/stats/style.toml`; neither reads the other's.

## Stable pages need

- `plots-style`: the vocabulary, where a key's kind and choices are written; `check_style` by it.
