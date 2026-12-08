---
id: plots-summary
summary: a set's summary: summary.pdf typeset by pdflatex, summary.html, its questions and sections, its look and density, its words, and what happens without TeX
code: framework/plot/figures/summary.py, framework/plot/figures/summary_model.py, framework/plot/figures/summary_tables.py, framework/plot/figures/typeset.py, framework/plot/figures/document.py, framework/plot/figures/webpage.py, framework/schema/latex.toml
---

# The summary

Each measured set has a summary of its [ranking](ranking.md): `statistics/<set>/summary.pdf`, A4 portrait, and `summary.html`, the same facts as one page, each table scrolling alone, sortable by clicking a header, with nothing to fetch. A metric's cell is shaded by its cost, so a colour means the same on every table; the shades are stats' look's `[summary] map` and `ratio_map` ([plots-style](plots-style.md)). With `png` among the formats each PDF page is also `summary/summary_NN.png` (150 dpi), with `svg` `summary/summary_NN.svg`, numbered in the PDF's order.

## What it holds

**The front:** a title page ("Statistics" and the set's heading), the contents when more than one section has items, then the facts, the reading key (each polarity's words, the cost, the gates, the order), "How the numbers are made" (the whole [method record](ranking.md#the-method-record), with one real row worked through the cost) and the notes, each written once. "Made by" lines sit under their table and are skipped by the contents and the web page's navigation.

The facts say each term as it is first met: point, page, curve, reference, metric, threshold, cost, category, loss, peer group, marginal. They read like `9 points, each a run of the generator with one choice of settings. They are drawn on 36 pages: 12 observables (objects) in each of 3 page groups (strata).`, then what each curve is compared with and on how many pages.

**Then its questions,** each a section of views and tables, a view drawn only where the set drew it ([plots-statistics](plots-statistics.md#views)):

| Section | Holds |
|---|---|
| Who is best | the `leaderboard`, `ranks` and `distribution` views; the leaderboard table and **Metric values** |
| Marginals | the `marginals`, `forest`, `rank_spread`, `parallel`, `profile` and duet views, `sensitivity`, `duet_slices` and declared `metric` views; the marginal tables and **Best by value** |
| Where it goes wrong | the `strata` and `consensus` views, each observable's leaderboard, `observable_bars` |
| Trade-offs | the `pareto` and `correlations` views |

The PDF holds the views whose `where` has S, a figure at most 0.42 of the page's height; the web page holds them all, each linked to its CSV, a view of its own (H) loaded lazily. A `duet_matrix` past 12 panels is the web page's alone.

- **The leaderboard table:** rank; a column per varied quantity; `loss ↓0`; `worst page (highest loss)` and `its loss`; a column per category; `n_eff`; the gate when a point is vetoed, under a band "vetoed" with an empty rank. The label is the point's label. With `within`, a band a stratum. The PDF holds the first 25 points and every vetoed one, and says how many more the HTML and `rank --json` hold. **Metric values** follow it: a row a point in the same order, each metric's median over its observables, the `values` analysis's number.
- **A marginal table** a quantity ([marginals](ranking.md#marginals)), its headline above, `Each value against its peers: the points equal to it in every other varied quantity. Below 1 is better.` under its title, its key metrics below.

After the questions:

- `category-<c>`: its question, each metric's line, and one ranking by the category's cost, the vetoed last and marked. A metric's line is `<name>: <glyph> <its polarity's words>.`, its title and note, then what it costs: `Costs 0 at 2.5 or less, 1 at 6, and grows more slowly beyond`, and at the registry's thresholds `Why these: …`. With `[ranking].detail`, each metric's own section follows: its ranking, its strata against its curves, and its object table (a row a point, a column an observable; `–` for missing; a table wider than a page splits), each number the point's median over its observables, as it says.
- `baseline`, when `[ranking].baseline` is set.
- `head-to-head`, when asked.

A set whose pages have no measured bins has no default metric with a number, so its summary is the facts alone, and it has no `summary.html`; naming `chi2_ndf` in `[ranking].metrics` ranks it.

The web page has a Landscapes section, the `duet` view's images, which the PDF leaves out.

**The record's prose.** A choice a reader needs explained has a bold lead in place of its name and value (`Cost of a metric`, `Gates: off`, `Loss of a point`, `Trimming`, `Peer groups of <q>`, …), its line `<lead> (<source>). <note>`. A choice that computes something has its formula set as display maths on its own line after its sentence in the PDF, and in plain text on a line of its own in `summary.html`.

## Typesetting

The summary is typeset by pdflatex in the preamble every typeset document shares, the report's (`typeset.PREAMBLE`), so it has the report's fonts, colours and macros. `summary.tex` is run three times, so the contents' page numbers and the footer's "page N of M" are right; the PDF's title is "Statistics: <heading>", its contents linked to the sections. A character pdflatex cannot set is shown as `?`; Greek letters, the arrows and `○` are set as maths.

`summary.tex`, its `.log` and its `.pdf` stay in the set's working folder, `.cache/<A>/plots/<E>/<R>/stats/<set>/summary/`, so a TeX error can be read there. `summary.pdf` is copied beside `statistics.csv` when `pdf` is a format; the PNG pages come from the PDF by `pdftoppm`, the SVG by `pdftocairo`, the old pages removed first.

The typesetting is a job of the set's drawing, run once the views it sets have settled; a view that failed is said `(not drawn)` in it, and the next pass that draws the view typesets it again. It is typeset again only when `summary.tex`'s bytes moved, and each page made again only when the PDF's did.

| Missing or failing | What happens |
|---|---|
| `pdflatex` not on PATH | `summary.html` is written and no PDF, PNG or SVG; `stats: summary.pdf not made: pdflatex is not on PATH (summary.html is)`; the drawing does not fail |
| `pdftoppm` or `pdftocairo` not on PATH | `stats: summary PNG pages not made: pdftoppm is not on PATH` (`SVG`, `pdftocairo`); the rest is made |
| pdflatex fails | `stats: <set>: summary.pdf failed: <the log's first error> (log: <path>)`; the set's tables, views and `summary.html` are kept, it is not stamped, so the next drawing measures it again; the drawing exits 1, as for a failed page |

## Density

`[stats.summary] density` sets the summary at one of five levels, as `[report] density` sets a report ([reports](reports.md)); `[stats.summary]` takes that key alone and is in no identity. The set's stamp holds `[stats]`, so a change of density makes the summary again. Each level's lengths are `framework/schema/latex.toml`'s `[density.<level>]`:

| Level | Body (pt) | Table text (pt) | Body's line | Paragraph gap (pt) | Around display maths (pt) | Report's figure columns |
|---|---|---|---|---|---|---|
| `compact` | 8 | 7 | 1.25× | 0 | 3 | 3 |
| `dense` | 9 | 7.5 | 1.35× | 0 | 4.5 | 3 |
| `normal` (default) | 9.5 | 8 | 1.42× | 0 | 6 | 2 |
| `roomy` | 10.5 | 8 | 1.5× | 0 | 8 | 2 |
| `spacious` | 11.5 | 8.5 | 1.55× | 2 | 10 | 2 |

A table's line is 10.5/8 of its text at every level; titles, headers, captions and labels keep their sizes. On a real study's Run, its summary ran from 31 pages at compact to 40 at spacious.
