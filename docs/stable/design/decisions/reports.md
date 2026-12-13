---
id: decisions-reports
summary: why heimdall u-res report and the documents engine work as they do: one tree, two renderers, latexmk, the one shell
---

# Decisions: reports

The full account of each is at tag `docs/pre-rebuild`, in `docs/07_Record.md`.

- **V103** `heimdall deck`: blocks collected. Retired by V212.
- **V133** Deck sources, datasets, the template; a work dir in a git repository.
- **V206** Plot and stats made modular for the report, their outputs unchanged.
- **V207** `heimdall u-res report`: a source is a result folder holding a `plot.toml`.
- **V208** It builds under `reports/`, never under `results/` or a source.
- **V209** The run writes its folders' `report.toml`; reports mirror results.
- **V210** A report shows what each tool was given: baseline and varied options.
- **V211** A report draws for itself what a source has not drawn, since it shows vectors.
- **V212** `heimdall deck` retired: one deck was ever made.
- **V214** `reports/` is a run's output like the others.
- **V215** A report's look: one look, set once, in `report.tex`'s preamble.
- **V216** A report's statistics are typeset: a third renderer of one document.
- **V218** A report opens with context: what was run, how the numbers are made.
- **V371** One preamble for every document Heimdall typesets, the report's and a set's summary's. Replaced by V598: each document's own `heimdall.sty`, from one template.
- **V372** A set's summary is typeset in the set's working folder under the cache (`summary/` in the folder its page configs share), copied into `results/`: `results/` holds outputs, and a TeX error leaves its `.tex` and `.log` where they can be read.
- **V373** The summary's PNG and SVG pages are made from its PDF by poppler (`pdftoppm`, `pdftocairo`), a call a page: one source of pages, and no new dependency.
- **V374** Density is a level, not lengths: `[report] density` and `[stats.summary] density`, five levels in one table (`latex.toml`'s `[density]`) for both documents; `[stats.summary]` is plot-only, in no identity.
- **V375** A report's `size` and `columns` given beside `density` each win for themselves: a user who names a length keeps it.
- **V376** Without pdflatex a summary is its web page and a line, and the drawing does not fail: the numbers and their web page need no TeX. A TeX error fails the set as a failed page does (exit 1, its line naming the log), and keeps everything else it wrote.
- **V377** A formula belongs to its choice in the record, written twice, LaTeX and plain: every document renders the record, so none restates it, and the web pages need no MathJax.
- **V378** A page Paint failed on is drawn by mpl when Paint read it, and named and left out when it did not: one failed page no longer costs the report, and the reader is told which page is not Paint's or is missing.
- **V597** A document is one tree built from TOML presets and walked by two renderers, TeX and HTML; the summary and (round 57) the report are presets of it. Gave up: two pipelines, each walking a structure of its own.
- **V598** latexmk is the one typesetter; lualatex by default, pdflatex an option; a document's TeX is a project of named files, and Heimdall writes only its manifest's. Gave up: pdflatex called directly, as many times as each caller guessed; one generated .tex file nobody could keep notes in.
- **V600** The report is a preset of the documents engine, results first; its sources, recipes and drawing stay the report command's. Gave up: the report's own model, placer and two writers (`report_place`, `report_tex`, `report_html`), its tools first and its leaderboard a table of its own.
- **V601** Every page Heimdall writes is the one shell (D21): documents, galleries, the explorer. Gave up: each writer's own HTML and CSS.
