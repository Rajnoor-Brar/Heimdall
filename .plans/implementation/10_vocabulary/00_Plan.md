# Round 10: one word, one meaning

Stage 3, for an agent that cannot ask. Source: [the restructure audit](../../audits/restructure/00_Index.md), 8.4 (the statistics' words) and 8.6 (tag, label, name, title), with the issue I-153 and the glossary lines no other round wrote. Written 2026-11-16 against `fc70439`. Every earlier round changes names, so the word table is a draft. P1 makes it exact against the code at pickup, then stops for the developer's word (N3). **Approved:** 2026-11-16 ([the index](../00_Index.md)). Built on the developer's order, after round 09's close.

## The gate

From the index:
- **N3:** a ⏸ after the word table;
- **G5:** a rewrite if a key moves.

8.6 says the keys move only where two keys mean one thing. Wording is the rest.

## Found while planning (at `fc70439`)

- **8.4, the statistics' words:**
  - the stage is `[stats]`, `[plot] statistics` and the folder `statistics/`;
  - its switches are `--stats-only`, `--no-stats` and `--restat`;
  - a metric is "a statistic" in `[plot.statistics]`'s doc and "metric" in `legend_metric`;
  - the pass is "measure" (`plot.measure`) and "the numbers" in help;
  - `[ranking]` was `[score]`, and its command is `rank`.

  Round 04 has since made `stats` a stage and `measure.py` a module.
- **8.6, `tag`, `label`, `name`, `title`:**
  - a configuration has `name`, `label` and `title` (`schema/run.toml:292-309`);
  - a Run has a tag and labels (`heimdall tag`);
  - a page has `titles` and `labels`;
  - a quantity has `tags` and `labels` (v3's `points` rows).
- **I-153, "tag" names three things:**
  - a Run's label (`heimdall tag`, `plotdoc.py:881`);
  - a curve's or merge entry's name, `tag = "pdf1"` (`sweep.py:248`, `:468`, `:839`, `plot.py:716`);
  - in a selector, a quantity's value, `quantity=tag` (`sweep.py:363`, `:496`, `:128`).

  `rank --baseline` asks for `quantity=value` where `[plot].sets` and `--points` say `quantity=tag` for the same thing.
- **The glossary:** `docs/stable/design/glossary.md` holds the words beyond the model's core, and `docs/stable/design/model.md` holds the core. Each earlier round wrote its own glossary rows into its live doc: AE and AER (05), configuration, chain, vary and fixed (06), stage (04), and job (01).

## The draft word table (P1 makes it exact)

| Word | Its one meaning | Today it also means | The change |
|---|---|---|---|
| **statistics** | the stage, its folder `statistics/`, and the table `[stats]` (`stats` the short form, in commands and keys) | "the numbers" in help | the help says statistics |
| **metric** | one quantity the statistics stage computes (`chi2_ndf`, …) | "a statistic" in docs | the docs say metric |
| **measure** | the verb: computing metrics | "the numbers" | the docs and help say measure |
| **rank** | reading the metrics in order (`heimdall rank`, `[ranking]`) | "score" in old text | the text says rank |
| **tag** | a quantity value's short name: a point's name part, `quantity=tag` in a selector | a Run's label; a curve's or merge entry's name | `rank --baseline` takes `quantity=tag`; a curve's and a merge entry's `tag` key becomes `name` (two keys, one meaning: `name` is the entry's identifier everywhere else) |
| **label** | the text shown for a thing in a legend or a list (a quantity value's `label`, a configuration's `label`, a curve's label) | a Run's mark (`heimdall tag`) | a Run's mark is a **mark**: `heimdall tag` becomes `heimdall mark`, its folder field `marks` |
| **name** | the identifier of a table entry (a configuration, a figure, a curve, a merge entry, a Run's `<label>` part of `NN_<label>`) | | the key `tag` of a curve or merge entry becomes `name` |
| **title** | the text above a page or a figure, and a configuration's `title` | | none |

## The execution map

| Phase | Verified when | Blocked by | Size |
|---|---|---|---|
| [P1 the word table](P1_table.md) | every use of the eight words in keys, help, messages and the schema's docs listed, each with its table meaning; ⏸ the developer's word | round 09's close | S |
| [P2 the words, the keys](P2_words.md) | the schema's docs, help and messages use the table's words; the keys the table moves are moved; the rewrite | P1 | M |
| [P3 the glossary, the doc](P3_glossary.md) | the glossary rows written for the crystallise; the live doc's last state | P2 | XS |

## How a step is done, the stop rule

As in [the index](../00_Index.md#how-a-step-is-done), with this: **the live doc** is `docs/live/vocabulary.md` (`id: live-vocabulary`, `affects: glossary, model, errand-file, everyday, plots-statistics, ranking`, issue `I-153`).

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| Keys move | only where two keys mean one thing (the table's last column), with the round's rewrite | 8.6 |
| `heimdall tag` | `heimdall mark`, and the whole family with it (D1) | "tag" keeps the quantity's meaning, the one a point's name is built from |
| A message's word | from the table, everywhere, with one sweep a word | I-153: "one word one meaning in messages" |

## Always / Never

- **Never:** change a quantity value's `tag` (it names the points' folders, and a rename would rename every point).
- **Never:** change what an identity hashes. A curve's `tag` → `name` must not reach `identity_parts`: `test_identity_golden.py` proves it.

## Progress

| Phase | Status |
|---|---|
| P1 | done 2026-11-29 (the word: decide alone, log each) |
| P2 | done 2026-11-29 |
| P3 | done 2026-11-29 |

## The ledger

| Audit item | Step |
|---|---|
| 08 8.4 statistics, metric, measure, rank | P1.1, P2.1 |
| 08 8.4 check: the schema's docs and the help use those four words only | P2.1 |
| 08 8.6 the word table | P1.1 |
| 08 8.6 the schema's docs rewritten to it; `explain` gives the table's word | P2.1 |
| 08 8.6 the keys moved where two mean one thing | P2.2 |
| I-153 "tag" | P1.1 (the key decided), P2.1 (messages), P2.2 (the key) |
| the glossary lines no other round wrote | P3.1 |
