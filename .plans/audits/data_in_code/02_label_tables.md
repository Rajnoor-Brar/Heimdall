# Label tables: words, titles, notes, columns

<a id="b1"></a>
## B1 · The statistics' words are code, in five files · P2 · confirmed

One metric is described in six places, none a data file:

| What | Where |
|---|---|
| its function, category, polarity, scale, **thresholds** (good, bad), floor, `why`, `note` | `framework/stats/metrics.py:622` `REGISTRY`, 27 `Metric(...)` rows with `thresholds=` |
| its short title | `metrics.py:57` `TITLES` (28 entries) |
| its formula (LaTeX) | `metrics.py:112` `FORMULAS` (5 of them) |
| its category's name and question | `metrics.py:29` `CATEGORIES`, `:41` `QUESTIONS` (8 each) |
| its polarity's glyph, ASCII form, header, phrase | `metrics.py:76` `FORMS` |
| the cost, category, page, point and effect formulas (LaTeX and plain) and their notes | `framework/stats/ranking.py:561` `COST_NOTES`, `:574` `COST_FORMULAS`, `:578-588` five `*_FORMULA`, `:590` `OPTIN_NOTES`, `:434` `Method.TITLES`, `:403-407` headers |
| their column shortenings | `framework/runner/rankcmd.py:235` `SHORT` |

Most of it is prose a reader of the report sees (the "How the numbers are made" section), so a wording change today is a Python edit and a code review. The thresholds are numbers: they set every ranking. They are already user-overridable (`[ranking.thresholds]`, `run.toml:1317`), so their *defaults* are data in the same sense as `base.toml`'s.

**Move to:** `framework/stats/metrics.toml` (`[chi2_ndf] category, polarity, thresholds = [1.0, 3.0], title, why, note, formula`), `categories.toml` (name, question), and `method.toml` (stage titles, notes, the five formulas with their plain form). The Python keeps `fn` (the name → function map) and the dataclasses.
**Stays:** the functions, `EPS`, `TAU`, `TAU0` (`metrics.py:24-26`: they are inputs of `log_dev_shrunk` and `tilt`, so they move only if the metric rows carry parameters).
**Overlap:** design plan 20 rewrites `metrics.REGISTRY`'s keying; do B1 inside it, not before.
**Closes when:** `REGISTRY`'s names, thresholds and categories equal the TOML's (a test that fails on a metric with no row, and a row with no function); a measured fixture's `stats` output is byte-identical; the stats stamp (V353) is unchanged by the move (**check before, not assumed**: whether the stamp hashes `thresholds`).

<a id="b2"></a>
## B2 · A metric has two label tables · P3 · confirmed

`framework/runner/plot.py:47` `METRIC_LABELS` (8 entries, LaTeX labels: `"chi2_ndf": "$\\chi^{2}$/ndf"`) overrides `metrics.TITLES` (`"chi2_ndf": "χ²/ndf"`) through `metric_label` (`:51`): the same metric is `χ²/ndf` in a table and `$\chi^{2}$/ndf` after a legend entry, from two dicts. `I-200` ("placed wrong") notes `metric_label` is the stats stage's.
**Move to:** `metrics.toml` (B1) as `title` and `label_tex`.
**Closes when:** `plot.METRIC_LABELS` is gone and `metric_label` reads one source.

<a id="b3"></a>
## B3 · Listing columns: eight tables of one shape · P3 · confirmed

`(key, title)` pairs that are also the `--json` key contract: `house_status.py:449` `RUNS_COLUMNS` (21), `:752` `STATUS_COLUMNS`, `library.py:287` `LIST_COLUMNS`, `house.py:75` `LS_COLUMNS`, `doctor.py:73` `STACK_COLUMNS`, `tools_folders.py:117` `FOLDER_COLUMNS`, `statstable.py:247` `FIT_COLUMNS`, `stats/table.py:24` `STATISTIC_COLUMNS`. Each sits beside the function that builds its rows, so they are not wrong where they are; the repeat is that a column's *title* is only a spelling of its key (`points_completed` → `done`).
**Verdict:** low value. If moved, one `framework/runner/listings.toml` (`[runs] number = "#"`) read by `house_render.render`; the row builders stay. Do it only with another change to `house_render`.
**Closes when:** `render(rows, columns=…)` takes a listing's name and no `*_COLUMNS` list is left in code.
