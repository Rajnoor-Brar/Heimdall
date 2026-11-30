# P5d · Pads: item 6 (Q12)

From [design plan 16's P5](../../design_plans/16_mpl_only/P5_expansion.md), moved here 2026-11-30 (this file owns these steps now). Shared rules: [mpl_common.md](../mpl_common.md). New keys go into `framework/plot/style/base.toml` (a look key) or `framework/schema/run.toml` (what is drawn), the explain pages, and `tests/runner/test_style_read.py`.


### P5d.1 Pads as a list, each against its own reference (M, Q12)
- **Acceptance:**
  - `[[plot.pads]]` entries `{reference = "data" | "<curve label>" | "fit:<label>" (once P5e lands), curves = [...], kind = "ratio" | "difference" | "pull", range, height, label}`, `kind` defaulting to `ratio`. Each pad divides by (or compares with) its own reference (answered 2026-11-30: pads against different references, with the kinds as well). The old `ratio = true` is one ratio pad against the page's reference.
  - The engine computes each pad's series. A pull is (curve − reference) / √(σc² + σr²), its window symmetric.
  - Pads are laid out by `GridSpec` with `ratio.heights` extended per pad, sharing x, joined or apart by `ratio.gap`. Each pad's y label names its reference by default ("MC / data", "/ Tune A").
- **Check:** `PYT tests/runner/test_engine_page.py -k pads tests/runner/test_mpl_drawing.py -k pads`: three pads, against data, against a curve, and a pull.
- **Files:** `engine/ratio.py` (difference, pull), `engine/page.py`, `backend.py:343-420`, `run.toml`, `plot_checks.py`.
- **Seam:** a page with three pads: its numbers and its axes.
- **Blocked by:** P5a.1 (edge labels per pad).
- **Log:**

### P5d.2 Edge labels and overflow marks per pad (S)
- **Acceptance:**
  - Each joint between pads gets P5a.1's alignment, and each pad's numeric range gets overflow marks as the main pad's.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k pads_edges`.
- **Files:** `backend.py:847-905`.
- **Seam:** drawn extents and marks.
- **Blocked by:** P5d.1.
- **Log:**
