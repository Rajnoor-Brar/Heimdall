# Implementation notes

Each decision made off the plan: its date, step, why and where.
- **2026-11-15 · 1.1 · The palette, the page's geometry and the text sizes moved with the model** (`INK`, `MUTED`, `GRID`, `SURFACE`, `BAND`, `SERIES`, `A4`, `SIDE`, `EDGE`, `WIDTH`, `BODY`, `SMALL`, `TITLE`, `SUB`), beyond R1's list. The model's defaults need the palette, `width` and `wrap` take the sizes, and the bar graphs (`bars.page`) are laid out on `A4`, `SIDE`, `EDGE` and `WIDTH`, which must outlive `paper.py` (4.1).
- **2026-11-15 · 1.1 · `summary_of`'s local `document` is now `model`:** `bars.document` is the module.
- **2026-11-15 · 2.1 · `hidelinks` stays in the shared preamble,** where R3 moved it to the report's own `\hypersetup`: 2.1's acceptance is a report `.tex` unchanged to the byte, and the preamble loads `hyperref` with `[hidelinks,bookmarksdepth=2]`. The summary sets `\hypersetup{colorlinks, …}` after the preamble (2.2), which hyperref takes in a preamble; the report adds nothing.
- **2026-11-15 · 2.2 · `typeset.summary(doc, numbers, scale, tex, width, look)` takes `scale` too:** `typeset.document`, which sets the body, needs the bar module's scale, as the report passes it.
- **2026-11-15 · 2.2 · The contents are the preamble's `\hdContents`, not `\tableofcontents`:** the report's own contents macro, so both documents list their sections alike; `\hdStatSection` is wrapped to start a page, add its contents line and mark the header.
- **2026-11-15 · 2.2 · The working folder is `summary/` in the common folder of the set's page configs** (`plot._summary_work`), under the cache's `plots/`: R4's "the set's working folder", which no code named.
- **2026-11-15 · 2.2 · pdflatex runs three times, not two:** with two the footer said "page 1 of 29" in a 30-page PDF, the contents having moved the pages after the first run's count.
- **2026-11-15 · 2.2 · `SAFE`, `MATH` and `_unicode` moved from `report.py` to `typeset.py`** (`typeset.unicode`), and `MATH` gains ↑ ↓ ⌈ ⌉ ⌊ ⌋ ○: pdflatex refused the summary's minus sign, and showed these as `?`. The report sets them the same way, now as math.
- **2026-11-15 · 2.2 · The PDF is copied to `target.pdf` only when `pdf` is a format,** as the matplotlib summary wrote it, R5's PNG and SVG pages made from the PDF in the working folder either way.
- **2026-11-15 · 2.2 · A set whose numbers fill no section is still typeset, its facts alone,** as `paper.write` drew its front page; `summary.html` still only with sections (`test_a_sets_numbers_are_its_csv_bar_graphs_and_summary`).
- **2026-11-15 · 2.2 · The links check reads the PDF's inflated streams** (`streams` in `test_plot_stage.py`): pdflatex packs its link annotations into compressed object streams, and qpdf is not on the machine.
