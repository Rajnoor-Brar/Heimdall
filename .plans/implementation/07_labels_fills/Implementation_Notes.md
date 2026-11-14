# Implementation notes

Each decision made off the plan: its date, step, why and where.

- **2026-11-15 · 1.2 · Paint checks the alphas' range.** `Style.hh` refuses `band_alpha` or `fill_alpha` outside [0, 1] (`[style].curves.band_alpha must be from 0 to 1`), as R3 asks of a look's `fill_alpha`; the plan named no check for the style keys.
- **2026-11-15 · 1.2 · Where the mpl test is.** It builds a `plot.Page` by hand and calls the backend's `_page` in-process, recording `_figure`'s figure, since `draw` forks a worker per page. It reads the `PolyCollection` alphas in both panels: the envelope's `fill_between` at `backend.py` (the frame and the ratio pad).
- **2026-11-15 · 1.2 · The old-code check for Paint.** The worktree's `main.cc` was built into the scratchpad (`oldPaint.exe`, by `make -n`'s own command line with its `-o` changed), never over `apps/`. The tests were run against it through a pytest plugin that sets `test_paint.PAINT`.
- **2026-11-15 · 1.2 · `test_plot.py`'s call of `_curves`** passes `band_alpha` (0.25): the function takes it now.
