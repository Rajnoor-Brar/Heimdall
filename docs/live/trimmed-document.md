---
id: live-trimmed-document
summary: a Run's plot.toml keeps only the looks and sets its points use ([plot] only_import_used, default true); a kept document gains new values' looks and never changes one written
affects: plot-stage, plots, plots-curves
issue: I-201
---

# A plot document with only what its points use (live)

## Now holds

- **`[plot] only_import_used`** (a bool, default `true`) trims the config's `[plot]` as a Run's `plot.toml` takes it (`plotdoc.trim`), at every write:
  - `[plot.looks.<q>]` keeps the tags the Run's points use (their choice and their fixed values); a table for a quantity the document has not goes, and a derived axis's stays;
  - a set goes when one of its filters (`where`, `pages`, `curves`, `reference`) selects none of the Run's points, or when it or its `merge` names a quantity the document has not; `totality` is never trimmed;
  - a `curves` filter's value look (`{ tag = …, colour = … }`) of a tag no point uses goes; a `{ tags = […], colours = […] }` list keeps its order and stays.
  - `[quantities]` is not trimmed: its values are what the Run knows, and kept sets resolve against them.
- **A set `draw` names that is trimmed** leaves `draw` too, and the run says so once: `plot: <sets> in draw select(s) none of this Run's points: left out`.
- **A kept document** (its `[plot]` written by an earlier run of the folder) gains, from the trimmed config, the looks of used values it has none for (`plotdoc.gained`), and the run says `plot: <n> new value(s) take their look from the config: <tags>`. A look already kept is never changed, the user's edits included.
- The kept `[plot]` is compared with the config's trimmed against trimmed, so the "config's [plot] differs" note speaks only of a real difference.
- `--keep style` (`plotdoc.write_chosen`) trims the `[plot]` it writes too.
- `only_import_used = false` writes the config's whole `[plot]`, as before.

## No longer holds

- A Run's document holding every look and set of the shared `[plot]`, used or not.

## Decisions

- **V456** A document's `[plot]` holds the looks and sets its points use; a look written is never changed. A value new to a kept document takes its look from the config, said (the design's Q4, form A).

## Stable pages need

- `plot-stage`: the document section (what the first write takes, and the trim at each write).
- `plots`: `[plot] only_import_used`, and what a set left out means for `draw`.
