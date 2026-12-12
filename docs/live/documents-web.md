---
id: live-documents-web
summary: the one shell's other pages (round 57): a set's gallery and the sets' index; the explorer joins them
affects: outputs, plots-statistics, reports
issue: none
code: framework/documents/html.py, framework/documents/web/shell.html.j2, framework/documents/web/style.css.j2, framework/documents/web/heimdall.js, framework/runner/plot.py
---

# Documents: the shell's other pages (live)

The engine and its document page: [documents](documents.md).

## Now holds

- **A set's gallery** (`plots/<set>/index.html`, V70) is written by `documents/html.py`'s `gallery`, in the one shell (kind `gallery`): the run and the set as breadcrumbs; links to the sets' index (`all sets`) and to the set's `summary.html` when it is there at drawing; Heimdall's revision and the date under it; light and dark with the toggle.
- **Its pages are as before:** a section a batch, in the drawing's order, each page its SVG or PNG (an embedded PDF when it has neither) linked to its PDF, with its PDF, SVG, PNG and EPS under it. The batches are the sidebar's contents; ← → move between them (`data-keys`); a batch's caption, clicked, sets its pages S, M or L (`data-figure`, remembered per page). Plot's own CSS is gone.
- **The sets' index** (`plots/index.html`, V164) is the same shell: each set drawn there, its `pages` and its `statistics` (its `summary.html`), as before.
- A set's gallery written before its set was measured does not link its summary until it is drawn again; the sets' index, written again after measuring, does.
- **The explorer's chain is in `heimdall.js`** (round 57 P6): `overCategories`, `overObjects` (the power means by their registry names: `linear`, `rms`, `cubic`, `geometric`, `harmonic`, `min`, `max`, `power`), `reweigh` (a set's losses again from its `costs.csv` and `explorer.json`, under new category and observable weights) and `rank` (the recorded order's rule and ties, vetoes as recorded). `tests/js/explorer.test.js` holds them to the chain: fixtures made by `test_documents_js` from chains ranked now (each mean, category and observable weights, a veto), the same order, ranks and losses to 1e-12 relative.

## No longer holds

- `plot.py` writes its two indexes as HTML strings with CSS of their own.

## Decisions

- **V601** Every page Heimdall writes is the one shell (D21): documents, galleries, the explorer. Gave up: each writer's own HTML and CSS.

## Stable pages need

- outputs: `plots/<set>/index.html` and `plots/index.html` in the one shell, the set's links over them.
