---
id: live-documents-web
summary: the one shell's other pages (round 57): a set's gallery, the sets' index and a stat set's explorer, which weighs its categories and observables again live
affects: outputs, plots-statistics, reports
issue: none
code: framework/documents/html.py, framework/documents/explorer.py, framework/runner/stats_pages.py, framework/documents/web/shell.html.j2, framework/documents/web/style.css.j2, framework/documents/web/heimdall.js, framework/runner/plot.py
---

# Documents: the shell's other pages (live)

The engine and its document page: [documents](documents.md).

## Now holds

- **A set's gallery** (`plots/<set>/index.html`, V70) is written by `documents/html.py`'s `gallery`, in the one shell (kind `gallery`): the run and the set as breadcrumbs; links to the sets' index (`all sets`) and to the set's `summary.html` and `explorer.html` when there at drawing; Heimdall's revision and the date under it; light and dark with the toggle.
- **Its pages are as before:** a section a batch, in the drawing's order, each page its SVG or PNG (an embedded PDF when it has neither) linked to its PDF, with its PDF, SVG, PNG and EPS under it. The batches are the sidebar's contents; ← → move between them (`data-keys`); a batch's caption, clicked, sets its pages S, M or L (`data-figure`, remembered per page). Plot's own CSS is gone.
- **The sets' index** (`plots/index.html`, V164) is the same shell: each set drawn there, its `pages` and its `statistics` (its `summary.html`), as before.
- A set's gallery written before its set was measured does not link its summary until it is drawn again; the sets' index, written again after measuring, does.
- **The explorer's chain is in `heimdall.js`** (round 57 P6): `overCategories`, `overObjects` (the power means by their registry names: `linear`, `rms`, `cubic`, `geometric`, `harmonic`, `min`, `max`, `power`), `reweigh` (a set's losses again from its `costs.csv` and `explorer.json`, under new category and observable weights) and `rank` (the recorded order's rule and ties, vetoes as recorded). `tests/js/explorer.test.js` holds them to the chain: fixtures made by `test_documents_js` from chains ranked now (each mean, category and observable weights, a veto), the same order, ranks and losses to 1e-12 relative.

## The explorer

- **`statistics/<set>/explorer.html`** (D9), beside the summary, in the shell (kind `explorer`), written by the stats stage once the set's views have settled (`stats_pages.write_explorer`, in the stage's process, each time the set is drawn); its data (`documents/explorer.payload`) embedded in `<script type="application/json">` with no `</` in it (D16) and written beside it, `explorer.data.json`. The set's pages link each other: pages ↔ summary ↔ explorer (`stats_pages.set_links`).
- **Live:** a slider a category (its weight), a group (a factor on its members) and an observable in no group (its own weight in the set, before its groups split it); on a change the page ranks again (P6's chain), says whether the order is the recorded one and how many places its first 10 moved, and draws as SVG the leaderboard (bars split by each category's share of the squared loss, ★ the leader, the vetoed last as recorded), parallel coordinates (a line a point over each varied quantity and its loss, brushed by dragging along an axis), the duets (a grid each pair of quantities, each cell its best loss) and one observable's board, chosen.
- **The snippet** (`data-copy`): `[stats.sets.<name>]`'s `objects` (every observable by name, when any moved) and `[stats.sets.<name>.ranking]`'s `category_weights` (when any moved), which a set reads as it is and ranks as the page does (`test_documents_js`).
- **Recorded** (U3), the reasons said at the top, no sliders: when `explorer.json` says the chain cannot be followed, or the costs pass `[web] explorer_max_kb` (2000; `[stats.summary.web]`). Every view the set drew is shown below as its image, marked recorded.

## No longer holds

- `plot.py` writes its two indexes as HTML strings with CSS of their own.

## Decisions

- **V602** The explorer re-weighs categories and observables over the recorded category costs by the chain's own means, held to Python by a parity test; a chain it cannot follow is shown as recorded. Gave up: a page re-running the chain from its metrics, and a page re-gating its points.
- **V601** Every page Heimdall writes is the one shell (D21): documents, galleries, the explorer. Gave up: each writer's own HTML and CSS.

## Stable pages need

- outputs: `plots/<set>/index.html` and `plots/index.html` in the one shell, the set's links over them; `statistics/<set>/explorer.html` and `explorer.data.json`.
- plots-statistics: the explorer, its sliders, its snippet, its recorded mode.
- glossary: gallery (a set's pages in the shell, `plots/<set>/index.html`), explorer (a stat set's page that weighs its categories and observables again, `explorer.html`), recorded mode (the explorer showing the set as recorded, saying why).
