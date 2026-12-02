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
  - 2026-12-02: `[[plot.pads]]` (`run.toml`, `plot_checks.check_pads`, `page_settings`); the engine's `Pad` and `_pads` (`PageNumbers.pads`, `method["pads"]`); `ratio.difference_of`, `pull_of`, `symmetric_window`; the backend's grid of frames, `_pad`, `_pad_window`, `_pad_label`, and `_axes`' `below`. The ratio pad of `ratio.show` keeps its own path (Notes).
  - Check: `test_engine_page.py -k pads` (2) and `test_mpl_drawing.py -k pads` (three pads: data, a curve, a pull) pass, and fail on the old code (stashed).

### P5d.2 Edge labels and overflow marks per pad (S)
- **Acceptance:**
  - Each joint between pads gets P5a.1's alignment, and each pad's numeric range gets overflow marks as the main pad's.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k pads_edges`.
- **Files:** `backend.py:847-905`.
- **Seam:** drawn extents and marks.
- **Blocked by:** P5d.1.
- **Log:**
  - 2026-12-02: `_inside` on every frame's y, x on the lowest; `_overflow_marks` per pad with its own `range`, its room above bounded by the frame above (`over`).
  - Check: `test_mpl_drawing.py -k pads_edges` passes, and fails on the old code.
