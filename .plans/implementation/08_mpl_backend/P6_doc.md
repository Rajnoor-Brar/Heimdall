# P6: the live doc, the suites

## P6.1 The live doc's last state · XS
- **Acceptance:** `docs/live/mpl-backend.md`:
  - **Now holds:**
    - mpl drawn from the page and the style;
    - one style for both and its new keys (`page.background`, `page.aspect`, `axes.ticks`, `axes.grid`, `axes.scale`, `axes.symlog_linear`, `heat.map`);
    - colours `#rrggbb` or `#rrggbbaa`, the alpha rule (an explicit alpha key wins over a colour's alpha, which wins over `base.toml`'s default), and markers by name;
    - the palettes, and `heimdall:mkhtml`;
  - **No longer holds:** each stable page saying mpl keeps mkhtml's look, refuses style keys, or naming `logx`, `logy`, `backend.toml`, ROOT colour names or marker numbers (`grep -rln "mkhtml's look\|cannot be honoured\|logy\|backend.toml\|kBlack\|marker = 20" docs/stable/`);
  - **Decisions:** new V ids (the next free ones).

  The fast and slow suites are green, each alone.
- **Files:** `docs/live/mpl-backend.md`, and the regenerated `docs/MAP.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`, then `-m slow`.
- **Seam:** `tests/runner/test_docs.py`, as [a live-doc step's seam](../00_Index.md#a-live-doc-steps-seam) names it.
- **Blocked by:** P5.1.
- **Log:** 2026-11-25. `docs/live/mpl-backend.md`'s Decisions V385–V392 (the next free; V384 was the last); its Now holds was already whole, split with `plot-style-keys.md`. Adapted: `heimdall:mkhtml` is not there, since the 2026-11-23 amendment made mkhtml's look the default and `heimdall:root` the way back (V386). The stable grep still finds plot-backends, plots-curves, plots-figures and plots-style, each under "Stable pages need" (stable pages are the developer's). Suites, each alone: `-m "not slow"` 2791 passed, 11 skipped; `-m slow` 179 passed, 2 xfailed (16 min 54 s).
