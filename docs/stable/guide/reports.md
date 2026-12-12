---
id: reports
summary: heimdall u-res report: an A4 report of Runs' pages and numbers; recipes, sections, what it draws for itself, where it is built
code: framework/runner/report.py, framework/schema/report.toml, framework/runner/report_fill.py, framework/documents/presets/report.toml
---

# Reports

A **report** is a quick, informal account of Runs' pages and numbers, the kind you send a colleague after a job: one A4 PDF, a page to browse, and every figure in its own folder. It is made only when you ask. Every key: [report settings](../../reference/settings/report.md).

```bash
heimdall u-res report Demo/validation/02_pdf          # its report.toml: what its config asks for
heimdall u-res report Demo/validation                           # the default report of the errand's Runs
heimdall u-res report Demo/weekly.toml                               # a recipe of its own, over its from
heimdall u-res report Demo/weekly.toml 'Demo/validation/0[2-4]_*' # the recipe over other sources
heimdall u-res report Demo/validation/02_pdf --plan   # what it would hold; nothing written
heimdall u-res report Demo/weekly.toml --init Demo/validation/02_pdf   # write that recipe, once
```

A recipe is always named with its `.toml`; anything else is a source.

| File | What it is |
|---|---|
| `report.pdf` | a front page (sources, where they came from, flags) and contents; what was run; how the numbers are made; the results |
| `report.tex` | its LaTeX, naming only files in the folder: it compiles there, or on Overleaf |
| `figures/` | every page it shows, as PDF and PNG, with its curves' bins as CSV |
| `stats/` | the numbers of the statistics it shows, typeset in the report |
| `tools/` | what each tool was given: `<tag>.baseline.<ext>`, `<tag>.varied.csv` |
| `index.html` | the same to browse, its sources up front |

A rebuild makes only what changed, and removes what no section shows any more. Up front, for each source: its address, configuration, when drawn and by which Heimdall, points complete of all, events, what it is compared against. It flags incomplete points, and points newer than their pages.

## Where it is built

`reports/` mirrors `results/`: one Run's in `reports/<A>/<E>/<R>/`, an errand's in `reports/<A>/<E>/`, several errands' where their addresses meet. `output` or `-o DIR` builds elsewhere, never into `results/`; sources of two assignments need one.

**The default report** is the default preset's four sections ([errand-file](errand-file.md#presets)): `Tools` (`tools = ["*"]`), `Leaderboard` (the statistics' headline, with no `set`: the leaderboard, the `duet` and `strata` views, the categories, the baseline and the head to head), `Marginals` and `Pages: {set}` (`set = "*"`), each optional. A report with no sections of its own (a recipe naming none, or a folder with no `report.toml`) takes its sources' presets' sections, the default when a source's document names none. With `presets = false` and no sections it is refused: `no report sections: [file] presets = false and no [[report.section]]`. A scan of many points makes many pages: `--plan` says how many.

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

Tools sections come first, then **How the numbers are made**, whenever it shows statistics: how a page is compared, each category and metric (a formula where it has one, its note for the rest), the head to head, and **How points are ranked**, the [method record](ranking.md#the-method-record) of each source's ranking, a stage a paragraph with its formulas set after it. Then every other section in the recipe's order. `context = "last"` moves these to an appendix, and `method = false` drops the second, each statistics part then keeping its own notes.

## Its look

Set once in the preamble every typeset document shares, a set's summary too (`typeset.PREAMBLE`): TeX Gyre Heros, Latin Modern Typewriter for code, A4, a running header, sections starting a page. `[report]` changes a little: `density` (the five levels of [the summary's](plots-summary.md#density); it also sets a grid's columns), `font = "serif"`, `size`, `accent`, `columns`, `contents = false`. `size` and `columns`, when given, each win over the density for itself.

A report is not a talk or a paper. Take what it made into your own tools: vector PDFs from `figures/`, numbers from `stats/`, `report.tex` as a start.
