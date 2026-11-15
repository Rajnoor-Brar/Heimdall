# Implementation notes

Each decision made off the plan: its date, step, why and where.
- **2026-11-15 · 1.1 · The palette, the page's geometry and the text sizes moved with the model** (`INK`, `MUTED`, `GRID`, `SURFACE`, `BAND`, `SERIES`, `A4`, `SIDE`, `EDGE`, `WIDTH`, `BODY`, `SMALL`, `TITLE`, `SUB`), beyond R1's list. The model's defaults need the palette, `width` and `wrap` take the sizes, and the bar graphs (`bars.page`) are laid out on `A4`, `SIDE`, `EDGE` and `WIDTH`, which must outlive `paper.py` (4.1).
- **2026-11-15 · 1.1 · `summary_of`'s local `document` is now `model`:** `bars.document` is the module.
