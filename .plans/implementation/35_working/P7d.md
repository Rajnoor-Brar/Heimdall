# P7d · the working layer, F5, and the page's numbers, H6

From [design plan 16's catalogue](../../design_plans/16_mpl_only/P7_catalogue.md), picked by the developer's Q18 (2026-11-30); written 2026-11-30 against `909c126`. Shared rules: [mpl_common.md](../mpl_common.md). New look keys go into `framework/plot/style/base.toml`, what-is-drawn keys into `framework/schema/run.toml`, each with its explain page and a line in `tests/runner/test_style_read.py`.

### P7d.1 Each page's numbers beside it, H6 (S)
- **Acceptance:**
  - `output.numbers = true`: beside each page, `<page>.numbers.csv`: one row a bin and curve: the curve's label, `lo`, `hi`, value, `err_lo`, `err_hi`, the ratio and its errors where a pad is drawn, after every engine step; a header of `#` lines from the method record (normalisation, voids, the span, alignment).
  - Written from the `PageNumbers` the page drew from: never recomputed.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k numbers_csv`: the csv's values equal the drawn artists' data
- **Files:** `mpl/backend.py` (`_page`), `engine/numbers.py` (`to_csv`), `run.toml`
- **Seam:** a fixture page's csv against its artists
- **Blocked by:** round 32
- **Log:** 2026-12-02, 440140f: `-k numbers_csv` passes: the data's and each curve's rows, their values those of the drawn steps (to the 7 digits the drawing holds; the csv writes the engine's 10), the curves' ratios those of `PageNumbers.ratios`, the method's lines; `output.numbers = false` writes none. Fails on the old code.

### P7d.2 The working layer, F5 (M)
- **Acceptance:**
  - `heimdall plot --working`, or `output.working = true`: beside each page, `<page>.working.<fmt>`, the same page with the voided bins hatched, the x gutters shaded, the statistics' span bracketed, the data bins aligned or dropped marked, and a box naming the normalisation and its factor per curve, all from `PageNumbers.method`.
  - The page itself is unchanged, byte for byte.
  - `--working` reruns no stage: a detached worker passes it on (`cli_plot.py`'s argv).
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k working tests/runner/test_one_cli.py -k working`
- **Files:** `mpl/backend.py`, a new `framework/plot/mpl/working.py`, `cli_parse.py`, `complete.py`, `run.toml`
- **Seam:** a fixture page with a void and a span → the working file's artists
- **Blocked by:** P7d.1
- **Log:** 2026-12-02, 440140f: `-k working` passes in both files: the page's PNG byte for byte with and without `working`, the working file beside it with the void hatched and the box (normalise, each factor, the voids); `output.working` alike; `plot --working` sets it for its command alone. Fails on the old code. Drawn and seen: a page with a void, gutters and "first"; the box called the voided bins "curves", fixed to "bin 2, from 1".
