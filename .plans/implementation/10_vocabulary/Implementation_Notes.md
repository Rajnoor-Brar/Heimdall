# Round 10: implementation notes

## 2026-11-29, P1.1, the word table made exact (the developer: "decide alone, log each")

`forge/scratch/10/words.py` lists every use, by word: the schema's TOML (keys, docs, comments), `cli.parser()`'s helps, metavars and option strings, each `…Error(` call's text and hint in `framework/runner/` and `framework/plot/` (from the AST, so a Python name is never a use), and base.toml's comments. Counts at `b9ace3b` (schema, help, error, base.toml): statistics 24/2/2/0, stats 30/12/13/0, metric 30/1/3/0, measure 10/7/6/0, number 32/2/24/1, rank 34/8/1/0, score 1/0/0/0, tag 50/9/43/0, label 48/7/22/6, name 121/28/140/4, title 26/7/13/7. The seam holds: `run.toml:814`, the first `grep -nw metric`, is listed under metric; a `def name(` is not.

| Word | Its one meaning | Uses against it, found | The change |
|---|---|---|---|
| **statistics** | the stage, its folder `statistics/`, its tables (`statistics.csv`, "a statistics table"); `stats` the short form in commands and keys (`[stats]`, `--no-stats`, a stats section) | none | none |
| **metric** | one quantity the statistics stage computes (`chi2_ndf`, …) | "a statistic figure" (`run.toml`, `sort`'s doc), "each statistic shown" (`report.toml`'s method section) | metric |
| **measure** | the verb: computing metrics | none | none |
| **rank** | reading the metrics in order (`heimdall rank`, `[ranking]`) | "`[ranking].metrics` scores a metric" (`run.toml:1088`) | ranks |
| **number** (new row) | a numeric value (`a whole number`, `a number or "default"`) | "the numbers", "its numbers", "the numbers measured", for metrics: `run.toml`'s `[plot.statistics]` docs, report.toml's stats and bars sections, report.py's and config.py's messages | the metrics, where metrics are meant; the method record keeps "numbers" (D6) |
| **tag** | a quantity value's short name: a point's name part, `quantity=tag` in a selector, a value's look `{ tag = … }`, a derived axis's `tag` format | a tool table's name (`[tools.<tag>]`, "a tool tag", in docs and messages); a Run's tag (`[errand].tag`, `[cfg].tag`, `--tag`, `heimdall tag`, the record's `tag` file, `[source].tag`, `@tag`, "untagged"); a merge entry's `tag` | a tool's is its **name** (wording); a Run's is its **mark** (keys, command, file, axis); a merge entry's `tag` is its merged value's tag, right as it is (D2) |
| **label** | the text shown for a thing: a value's, a configuration's, a curve's; a Run's labels (`key=value`, shown as an across page's curve text, `@key`) | none: a Run's labels are shown text, so they keep the word | none |
| **name** | the identifier of a table entry: a configuration, a figure, a set, a tool table, a point's | none | none |
| **title** | the text above a page or a figure; a configuration's `title` | none | none |

### The keys that move (old → new)

- `[errand].tag` → `[errand].mark`; `[cfg].tag` → `[cfg].mark`;
- `heimdall run --tag` → `--mark`; `heimdall tag` → `heimdall mark`;
- the record's `tag` file → `mark`; in it, `[labels].tag` → `[labels].mark`;
- the plot document's `[source].tag` → `[source].mark`;
- the across axis `@tag` → `@mark`, and an unmarked Run's value `untagged` → `unmarked`.

### Decisions, each with its evidence

- **D1 `heimdall tag` → `heimdall mark`, kept from the draft, and the whole family moves with it.** Renaming the command alone would leave `heimdall mark` writing a key called `tag`. That is the two-meanings defect again, one level down. A Run's mark is never hashed (`run.toml`'s `[errand.tag]` doc: "never part of a point's identity"), so no point reruns.
- **D2 a merge entry's `tag` stays: the draft's row is dropped.** The merged curve is a new value of its quantity. Its tag is that value's part of the merged point's name (`sweep.py:699-704`, `"_".join(parts)`), and it is refused when it is one of the quantity's own value tags (`:913-917`). That is `tag`'s one meaning.
- **D3 a Run's labels stay labels.** The draft had them under a Run's "mark". The code shows them as curve text on an across page (`test_the_runs_together_by_their_tags`: "nlo, 20 events"), the label's meaning.
- **D4 a tool's "tag" is wording only.** `[tools.<tag>]` is a placeholder in docs and messages, not a key. The record's provenance field `tag` (`record.provenance`) is kept: every Run's record has it, and no reader takes it as a word.
- **D5 kept as they are, as storage:** the registry's `configuration_tags` field (`runs.py`) is live state under `runs/`, which nothing may rewrite (invariants). It is read under its own name, and no user writes it. A failure log's `tag` header line (`plot.failure_log`) is the same.
- **D6 "the numbers" → "the metrics" only where it means the metrics.** The method record, "How the numbers are made" (V295, `bars.METHOD`), keeps its title: it says how every shown number is made (the weights, the means, the normalisation, the gates), not only the metrics. A rank's `--method` record is that record, so its help keeps "numbers" too.
- **Found: `[plot.statistics]`'s docs (`run.toml:1062-1080`) still name round 09's old paths** (`[plot].normalise`, `[plot].void_empty`, …). Fixed in P2.1 with the words.
