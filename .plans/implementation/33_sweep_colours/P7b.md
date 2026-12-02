# P7b · a sweep's curves coloured by its value, R1

From [design plan 16's catalogue](../../design_plans/16_mpl_only/P7_catalogue.md), picked by the developer's Q18 (2026-11-30); written 2026-11-30 against `909c126`. Shared rules: [mpl_common.md](../mpl_common.md). New look keys go into `framework/plot/style/base.toml`, what-is-drawn keys into `framework/schema/run.toml`, each with its explain page and a line in `tests/runner/test_style_read.py`.

### P7b.1 Colour by a quantity's value (M)
- **Acceptance:**
  - `curves.colour_by = "auto" | "<quantity>" | false`, default `auto`: a page whose curves are one quantity's values (the others fixed) and number more than `curves.colour_by_after = 8` takes its colours from `curves.colormap = "viridis"`, normalised over the values (`Normalize`, or `LogNorm` when the quantity's values span more than a factor 100 and are positive).
  - Named: always, for any count. `false`: the palette, as today.
  - Line styles stay one style; the data and a reference keep their own looks.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k colour_by`: the curves' colours equal the colormap at their values
- **Files:** `mpl/backend.py` (`_pens`), `run.toml`, `base.toml`
- **Seam:** the pens of a fixture page of 12 curves of one quantity
- **Blocked by:** round 32
- **Log:** 2026-12-02: `-k colour_by` passes (12 curves linear in plasma, 3 in LogNorm; the stage's "auto" past colour_by_after, a named quantity, false, an unknown name refused; the style checks). Each new test fails on the old code. The three keys' `test_style_read` rows pass.

### P7b.2 A colour bar in place of the curves' legend (S)
- **Acceptance:**
  - On a page coloured by value, a vertical colour bar at the frame's right, its label the quantity's name (its `[quantities]` title where given), ticks at the values drawn when there are at most 12, else a locator's.
  - The legend keeps the data, the reference and any band, fill or fit; the curves leave it.
  - Pages of 8 curves or fewer (and `false`) are byte-identical.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k colour_bar`
- **Files:** `mpl/backend.py` (`_legend`, `_right`)
- **Seam:** the figure's colour bar axes and the legend's labels
- **Blocked by:** P7b.1
- **Log:** 2026-12-02: `-k colour_bar` passes (the bar right of the frame, its title the quantity, a tick a value, words too; no curve in the legend). Drawn and seen: a 12-curve page with a right title, which first sat on the bar (`_right`'s `beside` fixed it).
