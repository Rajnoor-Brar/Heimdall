# P3: a plot document with only what its points use (design P6, suggestion 2)

Live doc: `docs/live/trimmed-document.md` (`affects: plot-stage, plots, plots-curves`, `issue: I-201`). It holds what is trimmed and when, how a kept `[plot]` gains a new value's look, and the decision note "a document's `[plot]` holds the looks and sets its points use; a look written is never changed".

## P3.1 The key (XS)
- **Acceptance:** the schema has `[plot] only_import_used`, a bool, default true, described as in the design plan.
- **Files:** `framework/schema/run.toml`; the generated `reference/`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_docs.py tests/runner/test_key_spelling.py`.
  - If `test_key_spelling` refuses the name, the step is `blocked` by the stop rule: the name is the developer's.
- **Blocked by:** P2.
- **Log:**
- 2026-11-30: **done**: `[plot.only_import_used]`, bool, default true; test_key_spelling takes the name.

## P3.2 Trimmed at each write (M)
- **Acceptance:**
  - `plotdoc.trim(plot, quantities, members) -> (plot, dropped)` removes:
    - from `[plot.looks.<q>]`, the tags no member uses, and whole tables of quantities the document lacks;
    - from `[plot.sets]`, the sets whose `where`, `pages`, `curves` or `merge`, resolved against the document's `[quantities]`, select no member, or that name a quantity the document lacks (`totality` is never trimmed);
    - from a set's `curves`, value looks (`{ tag = …, colour = … }`) for unused tags.
  - `[quantities]` is not trimmed.
  - In `plotdoc.write`, under `only_import_used`:
    - the config's `[plot]` is trimmed before it is written or compared;
    - a kept `[plot]` gains, from the trimmed config's, the looks of used tags it has no look for, and the run says "plot: <n> new value(s) take their look from the config: <tags>";
    - a look already kept is never changed;
    - a set in `draw` that was trimmed is said once.
  - With `only_import_used = false`, everything is as today.
  - `write_chosen` (`--keep style`) trims too.
- **Files:** `framework/runner/plotdoc.py`; `tests/runner/` (the plotdoc tests: `grep -ln "plotdoc.write\b\|chosen_of" tests/runner`).
- **Check:** `python -m pytest -q $(grep -ln "plotdoc" tests/runner)`.
- **Seam:** `plotdoc.write`, three times over one Run folder:
  1. a config with 8 `ptref` looks and members using 4: 4 written;
  2. a hand edit to one kept look, then a second write with a fifth value used: its look added, the edit kept;
  3. a third write with nothing changed: no "differs" note.
- **Blocked by:** P3.1.
- **Log:**
- 2026-11-30: **done**: `plotdoc.trim`, `plotdoc.gained`, in `write` (trimmed against trimmed) and `write_chosen`; `tests/runner/test_trimmed_document.py`: 8 looks, 4 used, 4 written and a set selecting none left out and said; a fifth value's look gained, a hand edit kept, no false differs note; `false` writes the whole [plot]. Its Run folders are removed first: the results root outlives a session.

## P3.3 The live doc (XS)
- **Acceptance:** `docs/live/trimmed-document.md` is complete. Its "Stable pages need" names `plot-stage.md`'s document section and `plots.md`.
- **Files:** `docs/live/trimmed-document.md`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_docs.py`.
- **Blocked by:** P3.2.
- **Log:**
- 2026-11-30: **done**: `docs/live/trimmed-document.md` (V456).
