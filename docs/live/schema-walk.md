---
id: live-schema-walk
summary: One walk of the schema checks every table of an errand file and a plot document because it is there; figure classes are data.
affects: errand-file, validation, plots-figures, extending
---

# One walk of the schema (live)

## Now holds

- `framework/schema/run.toml` holds the tree: `[tree.errand]` and `[tree.document]` place each table of an errand file and of a plot document, and `[tree.plot]`, `[tree.cluster]` and `[tree.report]` are mounted where those tables sit (`[plot]`, an errand file's and a configuration's `[cluster]`, `[report]` and each `[[report.section]]`'s `plot`). An entry names the schema table that checks it (`table`), a tree mounted there (`tree`), or the reader that checks it itself (`checked_by`: `[heimdall]` the CLI's, a document's `[source]`, `[axes]`, `[quantities]` and `[members]` plotdoc's). `*` is one name; `name[]` each entry of an array of tables.
- `schema.walk(data, tree, where)` checks every table of `data` at its place (an unknown key, a type, a bound) and refuses a table at no place: `unknown table [cfgs.pdf.typo]`, where the table that holds it is. `where` is a file, or a table in one (`machine.toml: [cluster]`) when `data` is that table alone. It returns each `extra` table's keys the schema does not know, by path: a tool's folder options, which `tools` checks when it plans the tool.
- `config.parse` walks the whole file once, after imports, vars and `-D`. The readers keep the rules across keys and values: `plot_rules`, `stats_rules`, `ranking_rules`, the cluster's and the report's. `check_plot`, `check_stats`, `check_ranking`, `check_cluster` and `check_report` are a table alone (a `--with` plot file, a work dir's or the machine's `[cluster]`, a report recipe): the walk of that table, then its rules.
- `plotdoc.load` walks a plot document (`[tree.document]`): its `[plot]` with its `data`, `across_from` and figures, `[stats]`, `[ranking]` and an errand's `[from]`, as an errand file's are.
- `schema.home_of` also looks in the look. An unknown `[plot]` or figure key that is a look key of Paint's `base.toml` is sent to its table: `'errors' belongs in [plot.curves]`; a plot table is never sent to a point row.
- Two shape checks stay outside the walk, each with its comment: a row of a quantity's `points` (an entry of a list, whose field values are the quantity's), and a set of `[plot].sets` (its ranking and page keys, in `sweep`).
- What a schema entry says replaced what code said: `seed` takes `min = 1` with its choices (`'seed' must be at least 1`; `seed must be one of identity, random, manual`), a configuration's `events` is `int|list` of counts from 1 (`min` holds for each entry of a list), and an entry's `hint` is what a value of the wrong type is told (`[errand].events is one count; a configuration's may be a list`).
- `framework/schema/figure_classes.toml` holds each figure class's rules (`only`, `own`, `refuses`, `pages_by`, `needs`, `values`, `objects`, `labels`), their messages' words, and its `--plan` line. `schema.figure_classes()` reads it (a field it does not know is refused); `config_check.check_figure` applies a class's rules in that order, and `plot._plan_outputs` formats its `plan`. The figure `class` key's choices are the file's tables (`choices = ["figure_classes"]` in `run.toml`).
- A message naming a class takes its article: "an overlay figure merges nothing".
- A drawing parses its figures once a `[plot]` table: `plot.figures` keeps the last few, each with a copy of the table it parsed, so a table changed in place or anew is parsed again. `plot.by_class(errand)` (and `plot_figures.group(figures)` for a list a drawing made) gives them by class, every class a list.
- The style files are parsed once a text: `plot_style._read_style` reads base.toml or a house style.toml at each call, which is cheap, and parses and checks it again only when its text changed (`_parsed_style`). The text is the key, since a file's mtime ticks every few ms and two writes can share one. `base_style` and `house_style` hand each caller its own copy. `cli_parse._options()`, the options [heimdall] may set, is built once a process.
- `plot_data._cached(target, stamp, digest, build)` is the one stamp-and-rebuild: the YODA→ROOT conversion, `merge`, and the scan, set, derived and merged-figure YODA files. A stamp holds what its target was made from, and is compared with its trailing newline trimmed.

## No longer holds

- Twenty `schema.check` calls by hand, one a table, in `config.py` and `plotdoc.py`: a table no caller handed over was not checked.
- `config._read_errand` and `config._check_seed`. "configurations are [cfgs.<name>] at the top level" is an unknown table, `[errand.cfgs]`.
- `[plot].legend is now part of the style`: `legend` under `[plot]` is an unknown key (V402).
- `check_plot`'s 25 `kind` branches and `plot.FIGURE_PLANS`.
- A table-valued key unknown to its table was "unknown key 'x'"; it is "unknown table [a.x]".

## Decisions

- **V421** Every table of a file is checked because the schema's tree places it, never because a caller remembered it. A table the tree does not place is refused where it is written.
- **V422** A tool table's unknown keys are its folder's options: the walk passes them to `tools`, which checks them when it plans the tool.

## Stable pages need

- done: `docs/stable/guide/validation.md`'s C1, and `docs/stable/internals/extending.md`'s figure class steps (this session may edit stable pages).
