---
id: live-vocabulary
summary: Round 10: one word, one meaning; a Run's tag is its mark, a tool table's tag its name; the glossary rows for the crystallise.
affects: glossary, model, errand-file, everyday, plots-statistics, ranking, plots-across, plots-sets, watching, provenance
---

# One word, one meaning (live)

## Now holds

- **The words** (the glossary rows the crystallise writes):
  - **statistics**: the stage, its folder `statistics/` and its tables (`statistics.csv`); `stats` is the short form in commands and keys (`[stats]`, `--no-stats`, a stats section).
  - **metric**: one quantity the statistics stage computes (`chi2_ndf`, …). A figure of them is a metric figure.
  - **measure**: the verb, computing metrics.
  - **rank**: reading the metrics in order (`heimdall rank`, `[ranking]`); never "score".
  - **number**: a numeric value. "How the numbers are made" keeps its name: it says how every shown number is made, the weights, means, normalisation and gates with the metrics.
  - **tag**: a quantity value's short name, and only that: a point's name part, `quantity=tag` in a selector (and `rank --baseline`), a value's look `{ tag = … }`, a derived axis's `tag` format, a merge entry's `tag` (the merged value's, its part of the merged point's name).
  - **mark**: a Run's short name, kept with it, never hashed (was its tag).
  - **label**: the text shown for a thing: a value's, a configuration's, a curve's, and a Run's labels (`key=value`, an across page's `@key`).
  - **name**: the identifier of a table entry: a configuration, a figure, a set, a tool table (`[tools.<name>]`, was "its tag" in the text).
  - **title**: the text above a page or a figure, and a configuration's `title`.
- **A Run's mark:** `[errand].mark` and a configuration's `mark` give it; `heimdall run --mark NAME` gives one for a job; `heimdall mark <A>/<E>/<R> [WORD | key=value | key=] [--clear]` shows or changes it and the labels. It is kept in `records/<A>/<E>/<R>/mark` (`format = 1`, `[labels]`, `mark` one of them; an empty file is a cleared Run) and the plot document's `[source].mark`. Across Runs it is the axis `@mark`; a Run without one is `unmarked`.
- Kept as storage under their old word, as no user writes them: the registry's `configuration_tags` (`runs/`, live state), an event's `tag`, a failure log's `tag` header, and a point record's provenance `tools[].tag`. The code's `Tool.tag` and a step's `tag` are a tool table's name, and `identity_parts` hashes them by that key, so they are not renamed.
- The rounds' live docs that hold glossary rows of their own, for the crystallise to take together: round 01's job (live-job-queue), 04's stage (live-stages), 05's AE and AER (live-cli-shape), 06's configuration, chain, vary and fixed (live-v3-model).
- `forge/rewrites/10/rewrite.py` moves the keys in a work dir; at this round's write, no work dir had one.

## No longer holds

- `heimdall tag`, `--tag`, `[errand].tag`, a configuration's `tag`, the record's `tag` file, `[source].tag`, `@tag` and `untagged` (watching, plots-across, provenance, errand-file).
- "a statistic" for a metric, "the numbers" for the metrics, "scores" for ranks (plots-statistics, ranking).
- `rank --baseline q=value` (ranking): it is `q=tag`.

## Decisions

- **V428** One word, one meaning: the word table above, applied to every key, help and message.
- **V429** A Run's tag is its **mark**, keys, command, file and axis together, so `tag` keeps the one meaning a point's name is built from.
- **V430** A merge entry keeps `tag`: the merged curve is a new value of its quantity, and the tag is that value's.

## Stable pages need

- done: watching, plots-across, provenance, ranking, plots-statistics (this session may edit stable pages); the glossary's rows wait for the crystallise.
