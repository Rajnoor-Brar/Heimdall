# P6 · A plot document with only what its points use (suggestion 2)

## Wanted

`[plot] only_import_used = true` (the default). A Run's `plot.toml` takes from the errand file only the looks and sets that name values its points use.

## Context

- **A real Run's document** (work dir 1, read only) lists 8 looks for `ptref` while its points use 4, and 9 for `pthatmin` while they use 5. The extras come from the shared `[plot.looks]`, kept for every Run.
- **What is copied:** `plotdoc.chosen_of` (`:388`) copies the errand's `[plot]`: looks, sets, figures, and the style file laid under it.
- **`[plot]` is written once, then kept** (`plotdoc.write`, `:466-475`). A later run of the folder keeps it, and notes when the config's differs (`:468`).
- **`[quantities]`** in the document already holds only the quantities the points name (`known`, `:412`), but each with all its values. A set resolves its tags against those values (`sweep_sets.resolve`), so a set naming a tag no point uses still resolves.

## The catch, and its answer (Q4)

If a run trims the `[plot]` it keeps, two things break:

1. A later run of the same folder that adds a value (`pt05`) finds no look for it, because the kept `[plot]` is never written again from the config.
2. The differs note fires on every run, because the trimmed document never equals the whole config.

| | Form | For | Against |
|---|---|---|---|
| A | **trimmed at each write.** The comparison is trimmed against trimmed. A value new to the kept `[plot]` takes its look from the config, and the run says so. A look already written is never changed (recommended) | what was asked; the user's edits stay; new points get their looks | one merge rule to state and test |
| B | trimmed only at the first write | simple | breaks 1 and 2 above |
| C | the document kept whole, trimmed only when shown (`--show-config`, `plot --plan`) | no change on disk | not what was asked |

## What is trimmed

- `[plot.looks.<q>]`: the entries whose tag no point uses, and whole tables for quantities the document has not.
- `[plot.sets.<s>]`: a set that names a quantity the document has not, or whose filter matches no point. `totality` is never trimmed. A set that `draw` names but is trimmed is said once.
- A set's value looks inside `curves` (`{ tag = …, colour = … }`) for unused tags.
- `[quantities]`: its values are **not** trimmed. They are what the run knows, and kept sets resolve against them.

## Not yet specified

- What a set naming a quantity the Run holds, but none of whose values it uses, does today when drawn (`check_set`). Probed at the phase. It decides whether the trim also prevents a refusal, or only clutter.

## Check

`tests/runner/test_plotdoc*.py`.

- A config whose looks name 8 tags, with a Run using 4, writes 4.
- A second run adding a fifth value writes its look and keeps a hand edit to another.
- No differs note appears when the config has not changed.
- `only_import_used = false` writes everything, as today.
