# 05 · Functional spec

## 1 · The summary, set by LaTeX · closed 2.3

What is in `statistics/<set>/`:

| File | Today | After |
|---|---|---|
| `summary.pdf` | A4 pages drawn by matplotlib, page numbers in the contents | typeset by pdflatex in the report's fonts; display equations; **the contents and every "see …" are links** |
| `summary/summary_01.png`, … | one PNG a page, from matplotlib | one PNG a page, from the PDF (`pdftoppm`), same names |
| `summary/summary_01.svg`, … (when `svg` is a format) | from matplotlib | from the PDF (`pdftocairo -svg`) |
| `summary.html` | as today | as today, with the new wording |

**Without `pdflatex`** (G5): `summary.html` is written, no PDF, PNG or SVG is, and one line says so: `stats: summary.pdf not made: pdflatex is not on PATH (summary.html is)`. The drawing does not fail.

**A failing pdflatex** (a TeX error in a label, say): the same as a failed page. One line names the set and the first TeX error line, the `.log` is kept beside the `.tex`, and the drawing's exit code is 1.

## 2 · Display maths · closed 05b 5.1

The method sections show each formula on a line of its own, centred, with space above and below, e.g.:

> **Cost of a metric.** Each metric has two thresholds, *good* and *bad*. A value at *good* or better costs 0, a value at *bad* costs 1, and beyond *bad* the cost grows more slowly:
>
> z = max(0, (q − q_good) / (q_bad − q_good)),   c = log₂(1 + z)

In `summary.html` the same formula is shown in its plain form, on its own line.

## 3 · Density · closed 3.1

```toml
[stats.summary]
density = "compact"      # the summary's look

[report]
density = "roomy"        # the report's look; size and columns, when given, win over it
```

| Level | Body | Figure columns (report) | Line spacing and gaps |
|---|---|---|---|
| `compact` | 8 pt | 3 | 1.25×, tight |
| `dense` | 9 pt | 3 | 1.35× |
| `normal` (the default) | 9.5 pt | 2 | 1.42×, as today |
| `roomy` | 10.5 pt | 2 | 1.5× |
| `spacious` | 11.5 pt | 1 | 1.6×, wide |

The numbers are a first guess, to be tuned by eye in the round. The summary has no figure columns; there the level sets the body, the table text and the gaps. An explicit `[report] size` or `columns` beside `density` wins for that one key.

## 4 · The wording

Every header can be read without the reading key, every term is defined where it is first used, and the method sections read as paragraphs. The text is in [Wording](Wording.md).

## 5 · The report's rendering bugs

The round reads every page of three reports built into scratch: the fixture Run's, and two of a real study's Runs, copied. For each defect it finds: the page, a crop before, the cause with its `file:line`, the fix, a crop after. They are listed in this folder's `Bugs.md` as they are fixed.

## 6 · A figure no backend drew

| Case | What happens |
|---|---|
| Paint read the page (its `.ranges.json` exists) but failed to draw it | the report draws it with mpl. The panel is marked `drawn by mpl: Paint failed on this page`, on the front page and in `--list` |
| no `.ranges.json` for the page (Paint never read it) | the panel is left out and named on the front page: `<page>: not drawn (Paint did not read it; heimdall plot … draws it)` |
| a heat map | Paint's alone: left out and named, as today |

**Done when.** The fixture Run's summary builds as LaTeX, with linked contents and display formulas. Each density level builds both documents. With `PATH` stripped of `pdflatex`, the HTML is written and the line is printed. Every defect in `Bugs.md` has its before and after. The two fallback cases hold.
