---
id: reports
summary: heimdall u-res report: an A4 report of Runs' pages and numbers, the documents engine's report preset; recipes, sections, what it draws for itself, where it is built, its look
code: framework/reports/report.py, framework/schemas/report.toml, framework/reports/report_fill.py, framework/documents/presets/report.toml
---

# Reports

A **report** is a quick, informal account of Runs' pages and numbers, the kind you send a colleague after a job: one A4 PDF, a page to browse, and every figure in its own folder. It is made only when you ask. Every key: [report settings](../../reference/settings/report.md).

**On this page:** [Where it is built](#where-it-is-built) · [A recipe](#a-recipe) · [Drawn for itself](#drawn-for-itself) · [What comes first](#what-comes-first) · [Its look](#its-look)

```bash
heimdall u-res report Demo/validation/02_pdf          # its report.toml: what its config asks for
heimdall u-res report Demo/validation                           # the default report of the errand's Runs
heimdall u-res report Demo/weekly.toml                               # a recipe of its own, over its from
heimdall u-res report Demo/weekly.toml 'Demo/validation/0[2-4]_*' # the recipe over other sources
heimdall u-res report Demo/validation/02_pdf --plan   # what it would hold; nothing written
heimdall u-res report Demo/weekly.toml --init Demo/validation/02_pdf   # write that recipe, once
```

A recipe is always named with its `.toml`; anything else is a source. `--init` with `--plan` is refused before anything is written: one writes, the other never does.

| File | What it is |
|---|---|
| `index.html` | the report as one page in the shell, its sources up front |
| `report.pdf` | the same, typeset by latexmk from `tex/` |
| `tex/` | its TeX project (`main.tex` and its files, `figures` a link to `figures/`): it compiles there, or on Overleaf |
| `figures/` | every page it shows, as PDF and PNG, with its curves' bins as CSV |
| `stats/` | the numbers of the statistics it shows, typeset in the report |
| `tools/` | what each tool was given: `<tag>.baseline.<ext>`, `<tag>.varied.csv` |

A rebuild makes only what changed, and removes what no section shows any more. Up front, for each source: its address, configuration, when drawn and by which Heimdall, points complete of all, events, what it is compared against. It flags incomplete points, and points newer than their pages.

## Where it is built

`reports/` mirrors `results/`: one Run's in `reports/<A>/<E>/<R>/`, an errand's in `reports/<A>/<E>/`, several errands' where their addresses meet. `output` or `-o DIR` builds elsewhere, never into `results/`; sources of two assignments need one.

A report is the documents engine's `report` preset ([documents](../internals/documents.md)): an **Overview** (the tiles, what was run), then **Results**, **Pages**, **Compare** and **Tools** as parts, the method record and your files as appendices, numbered `part.section`, no title page. A recipe's section goes in the part its kind belongs to: `tools` in Tools, `files` in the appendix, the rest in Results, in the recipe's order.

**A report with no sections of its own** (a recipe naming none, or a folder with no `report.toml`) takes its sources' presets' sections ([errand-file](errand-file.md#presets)); when they name none, **the default report**, the preset's own: Results the summary's `overview`, `marginals` and `best-by-value` sections of each measured set (`include`, each section's ids and tables prefixed by its source, its tiles left to the Overview), each drawn set's pages, the compare figures, then the tools, last; every one optional.

With `presets = false` and no sections it is refused: `no report sections: [file] presets = false and no [[report.section]]`. A scan of many points makes many pages: `--plan` says how many.

## A recipe

```toml
# configs/Demo/weekly.toml
[report]
title    = "ZEUS photoproduction: {configuration}"
subtitle = "for the group, 30 Oct 2026"
from     = ["Demo/validation/02_pdf"]

[[report.section]]
title = "Leaderboard"
stats = ["leaderboard", "marginals", "chi2_sigma"]

[[report.section]]
title = "Spectra"
pages = ["d01-*", "d02-*"]

[[report.section]]
title  = "Run by run"
from   = ["Demo/validation/0[2-4]_pdf"]
pages  = ["d01-x01-y01"]
layout = "sources"
```

A section shows one kind of item:

- **`pages`:** globs of a set's page names. `layout = "pages"` shows each source's in turn; `"sources"` side by side, a panel per source, labelled by folder or `label = "events"`.
- **`compare`:** a compare figure's pages.
- **`stats`:** parts of the [summary](plots-summary.md), `leaderboard`, `marginals`, `category:<c>`, `baseline`, `head-to-head`, a metric (`chi2_sigma`: its ranking, strata against curves and table) or one part of it (`chi2_sigma:ranking`, `:crossed`, `:table`); and a stat set's views by id (`duet`, `strata`, …: [the catalogue](../../reference/views.md)), each a grid of its figures as the stats stage drew them. `leaderboard` and `marginals` are a view and a table both. A view the set did not draw is refused, naming those it has; a view takes no part. What has nothing to show is left out without a word. A `stats` section with no `set` takes the first set measured, and is left out when none is. A report ranks a source's csv with the `[ranking]` its run did; `--head-to-head PAGE|all` adds matches. The old names (`standings`, `purpose:<p>`, `top5*`, `scoreboard*`) are refused in a recipe, naming the new.
- **`bars`:** globs of observables: the set's `strata` view's figures for them.
- **`files`:** your own PDF or PNG files, relative to the recipe.
- **`tools`:** tool tags or globs, `"*"` every tool given a card or options; `hide` leaves varied lines out by key.
- **`set = "*"`:** the section is shown once for each set its sources draw, in order, `{set}` in its title filled in. **`batches`:** globs of a set's batches (`18x275`), to take only those.
- **`optional = true`:** a source that neither has the set nor can draw it is passed over.
- **`plot = { … }`:** `[plot]` keys over each source's own, so that section is drawn for the report.

`{assignment}`, `{errand}`, `{configuration}`, `{title}` in a title are filled in. Sources on the command line replace `[report].from`, so one recipe serves many Runs. Refused: a set a source neither drew nor can draw, a glob naming nothing, two side-by-side panels of one label, an unknown key.

**What the tools were given** is read from the source's records, never today's `configs/`: the card lines every point had, its options, and what varied point by point. A point whose record is gone is named, not guessed.

**The errand file's own.** Its `[report]` says what its Runs' reports show, and `template` names a shared recipe its keys are laid over, or a preset (`heimdall:<name>`, its `[report]` alone). Each time a job writes a Run's `plot.toml`, it writes `report.toml` beside it, rewritten from the config every time. To change a Run's report, change the config, or copy `report.toml` into `configs/` as a recipe.

## Drawn for itself

A report draws, with the same code, when a source has not drawn a set a section shows, drew it as PNG alone, has not measured the numbers shown, or a section has `plot = { … }`:

```toml
[[report.section]]
title = "Shapes"
set   = "all_few"
pages = ["d0[1-4]-*"]
plot  = { normalise = "area" }
```

It goes to `.cache/<A>/reports/<its place>/.drawn/…`. **The source is only read.** Its drawings run as one pass of jobs, and its typesetting too. It is done again only when the source, the section's keys, the looks (stats' and the house `style.toml`'s) or the drawing's code changed; its stamp is written only when the pass is whole, and a job whose own stamp holds is kept. `--plan` and the front page say what was drawn and why.

**A page the report's own drawing fails on** is said with why, as in a Run's drawing, and the build is refused, naming how many figures or parts were not drawn; there is no rescue drawing. A statistics part with no CSV refuses the build alike.

## What comes first

What was run (the tools sections) and **How the numbers are made** come first, whenever it shows statistics: how a page is compared, each category and metric (a formula where it has one, its note for the rest), the head to head, and **How points are ranked**, the [method record](ranking.md#the-method-record) of each source's ranking. Then every other section in the recipe's order. `context = "last"` moves them after the results, as the default report has them (results first); `method = false` drops the second, each statistics part then keeping its own notes.

## Its look

`[report.layout]` is the documents' `[layout]` over the report preset's ([documents keys](../../reference/documents.md): `font`, `size`, `density`, `contents_depth`, `paper`, `margins`, `engine`, …; the five densities are [the summary's](plots-summary.md#density)), and two of its own: `accent` (`#rrggbb`, palettes.toml's `[report]` accent by default) and `figure_columns` (a grid's when its section names none, the density's by default).

`[report]`'s old `font`, `size`, `accent`, `density`, `columns` and `contents` are refused, each naming its new key (`contents = false` is `contents_depth = 0`); `forge/rewrites/stats_forms.py` moves them. The report's statistics keep palettes.toml's `[report]` colours. Typeset by latexmk, lualatex by default, pdflatex when lualatex's TeX is missing, said; without either, `index.html` alone, said.

A rebuild with the same files, engine and stamps typesets nothing.

A report is not a talk or a paper. Take what it made into your own tools: vector PDFs from `figures/`, numbers from `stats/`, `tex/` as a start.
