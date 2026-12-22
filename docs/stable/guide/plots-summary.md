---
id: plots-summary
summary: a set's summary, summary.html and .pdf, a documents preset: its parts, its recipe in [stats.summary], typesetting by latexmk, without TeX; the explorer beside it
code: framework/documents/presets/summary.toml, framework/plots/summary/summary_engine.py, framework/plots/summary/summary_model.py, framework/plots/summary/summary_tables.py, framework/painter/figures/scale.py, framework/plots/stats_pages.py, framework/documents/explorer.py
---

# The summary

Each measured set has a summary of its [ranking](ranking.md): `statistics/[<set>/]summary.html`, one page in the shell, each table sortable by its header, nothing to fetch; and `summary.pdf`, A4 portrait. A metric's cell is shaded by its cost, so a colour means the same on every table; the shades are stats' look's `[summary] map` and `ratio_map` ([plots-style](plots-style.md)). With `png` among the formats each PDF page is also `summary/summary_NN.png`, with `svg` `summary/summary_NN.svg`, in the PDF's order.

**On this page:** [What it holds](#what-it-holds) · [Typesetting](#typesetting) · [Density](#density) · [The explorer](#the-explorer)

The summary is the documents engine's `summary` preset ([documents](../internals/documents.md)): results first, the method last, its findings the analyses' own numbers. The errand's `[stats.summary]` is a recipe laid over it (`drop`, `add`, `include`, `order`, `[stats.summary.layout]`, `density`; [documents keys](../../reference/documents.md)), checked as the errand is read; it is in no identity, and the set's stamp holds `[stats]`, so a change makes the summary again. No title page by default: the title and contents on the first page.

## What it holds

The preset's parts (`documents/presets/summary.toml`), each section a flow of views, tables and prose, a view shown only where the set drew it ([plots-statistics](plots-statistics.md#views)); a section a set rules out (its `when`), or with nothing to show, is left out and the numbers close up:

| Part | Sections and what they hold |
|---|---|
| Overview | **Who is best**: the facts as tiles, the findings, the `leaderboard` view and table, `ranks`, `distribution` |
| Marginals | **Marginals** (a quantity varied): `marginals`, `forest`, `rank_spread`, the marginal tables, `parallel`, `profile`, `duet`, `duet_matrix`, `sensitivity`, `duet_slices`, declared `metric` views; **Best by value** |
| Where it goes wrong | **Where it goes wrong**: `strata` (its first 10 in the PDF), `consensus`, `observable_bars`; **Pages**; `baseline`, when `[ranking].baseline` is set; `head-to-head`, when asked |
| Trade-offs | `pareto`, `correlations` |
| Categories | `category-<c>`, a section a category the set ranks by |
| Method | **How the numbers are made**: the [method record](ranking.md#the-method-record) |
| A: Each metric in detail | with `[ranking].detail` |

The PDF holds the views whose `where` has S, a figure at most 0.42 of the text's height (`tex.FIGURE_HEIGHT`); the web page holds them all, each linked to its CSV, a view of its own (H) loaded lazily. A `duet_matrix` past 12 panels is the web page's alone. "Made by" lines sit under their table and are skipped by the contents.

- **The leaderboard table:** rank; a column per varied quantity; `loss ↓0`; `worst page (highest loss)` and `its loss`; a column per category; `n_eff`; the gate when a point is vetoed, under a band "vetoed" with an empty rank. The label is the point's label. With `within`, a band a stratum. The PDF holds the first 25 points and every vetoed one, and says how many more the HTML and `rank --json` hold. **Metric values** follow it: a row a point in the same order, each metric's median over its observables, the `values` analysis's number.
- **A marginal table** a quantity ([marginals](ranking.md#marginals)), its headline above, `Each value against its peers: the points equal to it in every other varied quantity. Below 1 is better.` under its title, its key metrics below.

- `category-<c>`: its question, each metric's line, and one ranking by the category's cost, the vetoed last and marked. A metric's line is `<name>: <glyph> <its polarity's words>.`, its title and note, then what it costs: `Costs 0 at 2.5 or less, 1 at 6, and grows more slowly beyond`, and at the registry's thresholds `Why these: …`. With `[ranking].detail`, each metric's own section follows: its ranking, its strata against its curves, and its object table (a row a point, a column an observable; `–` for missing; a table wider than a page splits), each number the point's median over its observables, as it says.

A set whose pages have no measured bins has no default metric with a number, so its summary is the facts alone, and it has no `summary.html`; naming `chi2_ndf` in `[ranking].metrics` ranks it.

**The record's prose.** A choice a reader needs explained has a bold lead in place of its name and value (`Cost of a metric`, `Gates: off`, `Loss of a point`, `Trimming`, `Peer groups of <q>`, …), its line `<lead> (<source>). <note>`. A choice that computes something has its formula set as display maths on its own line after its sentence in the PDF, and in plain text on a line of its own in `summary.html`.

## Typesetting

The web page is written first, whatever the formats; then the TeX project in the set's working folder, `.cache/<A>/plots/<E>/<R>/stats/<set>/summary/` (`main.tex` and its files, your notes copied in from the work dir's `notes/summary/`, the figures linked), typeset by latexmk ([documents](../internals/documents.md#the-tex)), lualatex unless `[stats.summary.layout] engine` names pdflatex.

Its `.log` stays there, so a TeX error can be read. The PDF is `summary/main.pdf`, copied to `summary.pdf` when `pdf` is a format; once it is typeset the web page is written again, each section linked to its PDF page. The PNG pages come from the PDF by `pdftoppm`, the SVG by `pdftocairo`, the old pages removed first.

The typesetting is a job of the set's drawing, run once the views it sets have settled; a view that failed is said `(not drawn)` in it, and the next pass that draws the view typesets it again. Its stamp is the project's files (your notes too), the engine and the documents' code (`statstable.DOCUMENT_CODE`); each page is made again only when the PDF moved.

| Missing or failing | What happens |
|---|---|
| lualatex's TeX, the engine not named | typeset by pdflatex, said once: `stats: summary.pdf typeset by pdflatex: lualatex, the default engine, lacks its LuaTeX here …` |
| the engine's TeX | `summary.html` alone, no PDF, PNG or SVG: `stats: summary.pdf not made: its TeX is not all here (heimdall u-env stack doctor says what is missing); summary.html is`; the drawing does not fail |
| `pdftoppm` or `pdftocairo` | `stats: summary PNG pages not made: pdftoppm is not on PATH` (`SVG`, `pdftocairo`); the rest is made |
| the typesetting fails | `stats: <set>: summary.pdf failed: <the log's first error> (log: <path>)`; the set's tables, views and `summary.html` are kept, it is not stamped, so the next drawing measures it again; the drawing exits 1, as for a failed page |

## Density

`[stats.summary] density` sets the summary at one of five levels, as `[report.layout] density` sets a report: `compact`, `dense`, `normal` (the default), `roomy`, `spacious`, each level's body and table text, line stretch, paragraph gap, room around display maths and a grid's columns `framework/schemas/documents.toml`'s `[density.<level>]` ([documents keys](../../reference/documents.md)). A table's line is 10.5/8 of its text at every level; titles, headers, captions and labels keep their sizes.

## The explorer

`statistics/[<set>/]explorer.html`, beside the summary, written by the stats stage each time the set is drawn, once its views have settled (`stats_pages.write_explorer`); its data (`documents/explorer.payload`) is embedded and written beside it, `explorer.data.json`. The set's pages link each other: pages, summary, explorer.

- **Live:** a slider a category (its weight), a group (a factor on its members) and an observable in no group; on a change the page ranks again by the chain's own means, says whether the order is the recorded one and how many places its first 10 moved, and draws the leaderboard (bars split by each category's share, ★ the leader, the vetoed last as recorded), parallel coordinates (brushed by dragging along an axis), the duets (each cell its best loss) and one observable's board, chosen.
- **The snippet:** `[stats.sets.<name>]`'s `objects` and `[stats.sets.<name>.ranking]`'s `category_weights`, when any moved, which a set reads as it is and ranks as the page does.
- **Recorded**, its reasons said at the top, no sliders: when `explorer.json` says the chain cannot be followed, or the costs pass `[stats.summary.web] explorer_max_kb` (2000). Every view the set drew is shown below as its image.
