---
id: validation
summary: every rule checked at plan time, C1–C14, with an example message
code: framework/core/errand/config.py, framework/core/tools/tools.py, framework/core/errand/quantities.py, framework/core/errand/sweep.py
---

# Validation rules

All are checked at plan time. Every error names the file and key and gives a hint; a misspelt name gets the nearest spelling. `heimdall run` exits 2 on any, before anything runs. `heimdall utils check` runs them over every config and runs nothing.

| # | Rule | Example |
|---|---|---|
| **C1** | An unknown table or key is an error, at any depth of an errand file or a plot document: every table is checked where the schema's tree (`run.toml`'s `[tree]`) places it, and a table it does not place is an unknown table. A tool-specific key is checked against its folder's `[options]`; a look key in the wrong table is sent to its own (`'errors' belongs in [plot.curves]`). | `unknown key 'min_entry'` · `did you mean 'min_entries'?` · `unknown table [cfgs.pdf.typo]` |
| **C2** | `[errand].run`, and a configuration named on the command line, must name a `[cfgs.<name>]`. | `no configuration 'energy-pdf'` |
| **C3** | Every name in `points` is a declared quantity, and a product holds no product. | `a product holds no product: write the quantities that move together as a compound quantity` |
| **C4** | `plot_points` names only quantities varied here. | `plot_points names 'mpi', which is not swept here` |
| **C5** | Every `chain` entry, and each tool of its `{ before }` and `{ after }`, is a tool table; `{ before }` only first and `{ after }` only last; groups nest one level; an `@q` entry's values make a valid chain. | `'pythya' is not a [tools.<tag>] table` |
| **C6** | Connections: a FIFO within one group, one reader, a writer for every FIFO, none into a non-streamable tool; every input made or on disk; one writer per output. | `'delphes' cannot read a FIFO` |
| **C7** | Every active quantity has a consumer in the chain. | `[quantities.lepton] is set but no tool in this chain consumes it` |
| **C8** | A tool that reads its card in any order (`order = "free"`) has each key once in one card; across cards the later source wins. Configuration checks the cards of a covering set of points; any other point's at its start. | `'PDF:pSet' is set twice in one card` |
| **C9** | A Rivet analysis has a `.info`, and every option given is declared there. | `'photo_eic' does not declare the option RADIUS` |
| **C10** | Providers: a named PDF set is installed; base configs exist; executables are built; files a folder needs exist. | `the PDF set 'CT14lo' is not installed` |
| **C11** | Point directory names are unique. | `these points would share a directory: …` |
| **C12** | Paths: no `../`; a missing file is reported under its root. | `'../cards/x.cmnd' climbs out of its root` |
| **C13** | `generate_cards` names tool tables, and `"<tag>:<product>"` a product that folder makes. | `pythia makes no product 'run'` |
| **C14** | `combine` names quantities varied here as their own axes, none in `plot_points`. | `'replica' is both combined and a page axis` |
| **C15** | Every configuration has an errand folder: `[errand] name`, or its own `name`. | `errand.cfgs.scan_c has no errand folder` |
| **C16** | A preset named exists and holds `[stats]`, `[ranking]`, `[report]`, `[plot]` alone; an old name (`[score]`, a purpose, an old metric id) is refused, naming the new. | `no preset 'heimdall:defualt'` |
| **C17** | An old form is refused as the file is read, naming its new form: `[ranking] over_pages` (`over_objects`), `[stats] sets` naming a plot set (`[stats.sets.<n>] like = "plot:<n>"`), a `weights` glob keyed by a plot set's page, `[stats] bars` (the strata view), a `metric` figure class (a `+metric:` view), a report's `cells` (`batches`), `{cell}` (`{batch}`). Each stats form's hint names `forge/rewrites/stats_forms.py`, which rewrites a work dir's files. So is each older name (`[cluster]`, `shards` on a tool table, a tool folder's `[shard] merge`, `pre`/`post`), its hint naming `forge/rewrites/old_names.py`. | `weights 'NNPDF*/d02*' is keyed by a page: a weight is an observable's` |

The plot checks have the same shape: an unknown format, gutter, data, figure or style key; a data file without a map; a style key the drawer cannot honour, or a value no drawing can use; a band or `over` that is not a curve axis; a figure's class rules; a TLatex label; a page text citing what the points lack; a quantity with two roles in a set (`where` and `pages`, `curves` or `merge`); a derived axis whose source has no list values.
