# Implementation notes

Each decision made off the plan: its date, step, why and where.

- **2026-11-15 · 1.2 · Paint checks the alphas' range.** `Style.hh` refuses `band_alpha` or `fill_alpha` outside [0, 1] (`[style].curves.band_alpha must be from 0 to 1`), as R3 asks of a look's `fill_alpha`; the plan named no check for the style keys.
- **2026-11-15 · 1.2 · Where the mpl test is.** It builds a `plot.Page` by hand and calls the backend's `_page` in-process, recording `_figure`'s figure, since `draw` forks a worker per page. It reads the `PolyCollection` alphas in both panels: the envelope's `fill_between` at `backend.py` (the frame and the ratio pad).
- **2026-11-15 · 1.2 · The old-code check for Paint.** The worktree's `main.cc` was built into the scratchpad (`oldPaint.exe`, by `make -n`'s own command line with its `-o` changed), never over `apps/`. The tests were run against it through a pytest plugin that sets `test_paint.PAINT`.
- **2026-11-15 · 1.2 · `test_plot.py`'s call of `_curves`** passes `band_alpha` (0.25): the function takes it now.
- **2026-11-15 · 2.1 · The list form of a filter's looks** (`{ tags, colours, lines, widths }`) gains no `fills`: the plan names the keys on a look, and a styled value (`{ tag, fill, … }`) carries them.
- **2026-11-15 · 2.1 · The style's alphas are range-checked in Python too** (`plot.STYLE_RANGES`), so a config is refused at plan time, not when Paint draws.
- **2026-11-15 · 2.1 · R4's check is where a page document is written** (`plot._check_fills`, in `pages`' `written`): it is where the page's `logy` and each curve's look meet the merged style. The refusal's message is R4's; `where` names the curve.
- **2026-11-15 · 2.2 · R6, read for this round.** "Fills, then `fill_between`, then bands, then lines": every curve's fill is drawn first, in curve order, before the data too; then each curve as before, its band then its line. Drawing all bands before all lines would have changed every page with two bands (R1's envelope pages), which the Always ("a page that sets none of the new keys is the same") forbids.
- **2026-11-15 · 2.2 · A fill on a log axis** fills from the frame's bottom up to each bin, and a bin below the frame's bottom fills nothing, in both backends (`axis` is the only fill there).
- **2026-11-15 · 2.2 · mpl's colour check** skips a look's `"default"` (which means the palette's colour), for `colour` and the new `fill_colour`; it had refused `colour = "default"` under `backend = "mpl"`.
- **2026-11-15 · 2.2 · The comparison test** builds its mpl page by hand from Paint's `--ranges-only` (as 1.2's does) and finds each PNG's frame by its grey or black lines; it samples a patch a third of the way across each bin, since Paint's ticks and error bars are at the bin centres.
- **2026-11-15 · 2.2, after · `backend.py` imported `runner.schema`** for `DEFAULT`, which a plugin may not (`test_imports.py`; 2.2's check ran without it). Fixed in a commit of its own: `_fill_of` drops a look's `"default"` as `transforms.py` does, by the word.
