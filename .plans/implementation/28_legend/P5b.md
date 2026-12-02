# P5b · Legend: items 2, 9, 10

From [design plan 16's P5](../../design_plans/16_mpl_only/P5_expansion.md), moved here 2026-11-30 (this file owns these steps now). Shared rules: [mpl_common.md](../mpl_common.md). New keys go into `framework/plot/style/base.toml` (a look key) or `framework/schema/run.toml` (what is drawn), the explain pages, and `tests/runner/test_style_read.py`.


### P5b.1 The header as its own box, item 10 (S)
- **Acceptance:**
  - The legend header is a `TextArea` packed above the entries with `VPacker(sep=legend.header_gap)` in one `AnchoredOffsetbox`, not matplotlib's legend title. matplotlib's title sits at `labelspacing`, and its packer is private.
  - `legend.header_gap` is in points; its default keeps today's spacing.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k header_gap`: the gap between the header's and the first entry's extents equals the key, ±0.5 pt.
- **Files:** `backend.py:597-628`, `base.toml`.
- **Seam:** the drawn extents.
- **Blocked by:** P4.
- **Log:** 2026-12-02: done in `56df070`. `test_mpl_drawing -k header_gap`: 5 passed (2 pt and 12 pt, in the frame and out-right, "auto"); 3 fail on the old code, the 2 pt in-frame case and "auto" being within today's gap.

### P5b.2 Scaling, item 2 (S, Q14)
- **Acceptance:**
  - `legend.scale` (default 1) multiplies the legend's font sizes (`text.legend`, `text.header`, which exist and stay the sizes at scale 1) and its spacings (`legend.spacing`, `legend.header_gap`), with the symbol and its gap kept in proportion (answered 2026-11-30: font size and spacing).
  - A test shows scale 2 doubles each.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k legend_scale`.
- **Files:** `backend.py:597-628`, `base.toml`.
- **Seam:** the legend's drawn extents at scale 1 and 2.
- **Blocked by:** P5b.1.
- **Log:** 2026-12-02: done in `56df070`. `test_mpl_drawing -k legend_scale`: passed; fails on the old code.

### P5b.3 Fill types, item 2 (M, Q14)
- **Acceptance:**
  - `curves.fill_style = "solid" | "hatch:<pattern>" | "outline"`, per curve as `fill_style` in a curve's look, with hatches from matplotlib's set (`/`, `\\`, `x`, `.`, `o`, `-`, `|`, `+`, `*`), colour from the curve, with 3.11's `hatchcolor`.
  - `curves.stack = true`: the engine sums the curves in order (a stack, its total kept for the ratio), and mpl draws `stairs(baseline=…)` from the bottom up.
  - Legend symbols match (P7's P1).
- **Check:** `PYT tests/runner/test_engine_page.py -k stack tests/runner/test_mpl_drawing.py -k fill_style`.
- **Files:** `engine/page.py`, `backend.py:800-813`, `base.toml`, `run.toml`.
- **Seam:** a stacked page's numbers and artists.
- **Blocked by:** P5b.1.
- **Log:** 2026-12-02: done in `56df070`. `test_engine_page -k stack`, `test_mpl_drawing -k 'fill_style or stack'`: 6 passed; all fail on the old code.

### P5b.4 The fixed quantities shown, item 9 (S)
- **Acceptance:**
  - `legend.quantities = "header" | "corner" | "none"` (default `none`, so no page changes until it is asked for).
  - The lines are the page's fixed quantities: its page axes' values and the set's fixed values, each `label = value` through the quantities' own labels (`{q:…}`), in the set's quantity order.
  - With `header`, they follow `legend.header`'s line; with `corner`, an `AnchoredText` at `legend.quantities_at` (a corner).
- **Check:** `PYT tests/integration/test_plot_stage.py -k quantities` (a set with a page axis shows its value per page).
- **Files:** `framework/runner/plot_pages.py` (the lines, into the page document), `backend.py`, `base.toml`.
- **Seam:** a page document's `quantities` and its drawn text.
- **Blocked by:** P5b.1.
- **Log:** 2026-12-02: done in `56df070`. `test_plot_stage -k quantities`: 2 passed (header, corner; none writes nothing); fail on the old code.
