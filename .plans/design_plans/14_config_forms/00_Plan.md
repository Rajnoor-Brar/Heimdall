# Config forms: the library's modes, one grammar for points, bundles, Run names, inert keys, runs as chains

Stage 2, the design plan. Source: the developer's eight suggestions of 2026-11-29, in chat ("lets review, vet and, explore below suggestions, and make design plan"). **Approved 2026-11-30** by the developer in chat, with the gate's answers below: Q5, Q7, Q8 and Q9 amended, the rest as recommended. Issue [I-201](../../Issues.md).

Each suggestion is a phase file. Each one is checked against the code at `7c8b36a`, with what it builds on, what it costs, and the questions it raises.

| # | Suggestion | Phase | Verdict | Size |
|---|---|---|---|---|
| 1 | `library = true \| false \| "fill_only" \| "existing_only"` | [P3](P3_library_modes.md) | sound; plots already skip points that are not there | M |
| 2 | `[plot] only_import_used` | [P6](P6_trimmed_document.md) | sound, with one catch: a document's `[plot]` is kept after its first write | S–M |
| 3 | one grammar for points: `{}` a product, `[]` a sum | [P5](P5_points_grammar.md) | sound; plot sets already use it; `vary`'s list must change key, not meaning | L |
| 4 | quantity bundles; `"all"` a reserved bundle | [P4](P4_values_and_bundles.md) | sound; it lands in one value resolver, and today there are two | M |
| 5 | `prefix` / `suffix`: a Run's folder named by its fixed values | [P7](P7_run_names.md) | sound; the defaults must give today's names; five parsers read `NN_` | M |
| 6 | an assignment need not match its config folder | [P2](P2_assignment.md) | sound; one check, and it clears most of I-181 | S |
| 7 | inert card keys: changing them changes no identity | [P8](P8_inert_keys.md) | sound but costly: an identity change for 82 % of work dir 1's points | M |
| 8 | a run as a chain of attempts, one id across pauses and reruns | [P1](P1_runs_as_chains.md) | sound; the chain exists (`resumed_by`), and the id should stay readable | M |

## Found while planning

Each was read in the code or the work dirs. The work dirs were only read; nothing in them was written.

- **Plot sets already speak the grammar of item 3.** A set filter is "one table is every combination of its quantities; a list is the union, in order" ([plots-sets](../../../docs/stable/guide/plots-sets.md), `sweep_sets.resolve`, `sweep_sets.py:473`). Item 3 brings `vary` to what sets already do. It does not invent a second dialect.
- **`vary`'s list is a product today.** `vary = ["pdf", "energies"]` is a 4 × 4 grid (`sweep.points`, `sweep.py:107`, `itertools.product`). Under item 3, a list is a sum. If one key's text changed meaning, old files would run other points with no error. Record snapshots are read again as configs (V158) and would do the same. So the new grammar needs a new key (Q5).
- **The general case already exists inside the sweep: `Listed`.** It holds listed rows, a row each, and may leave a quantity out (`sweep.py:39`, V154). `split_axes`, `group_key` and `group_tag` already page and name it. An expression from item 3 can expand to one `Listed` group of rows, so the code downstream is mostly reused.
- **Two value resolvers.** `quantities.select` (`quantities.py:159`) reads a tag, an exact value or `#N`, for `fixed` and `--points`. `sweep_sets.resolve` (`sweep_sets.py:473`) reads `all`, a tag, a glob, a number, a list or `!tag`, for sets. Bundles (item 4) need one resolver, so these merge first.
- **Two event-count tags that can disagree.** `config_model.count_name` (`config_model.py:37`) names a Run's folder `<folder>_<count>`. `plotdoc.count_tag` (`plotdoc.py:698`) tags `@events` across Runs. For 1,234,567 the first gives `1.23M` and the second `1234567`. Item 5 makes `events` a name part, so these become one function.
- **Five parsers read a Run's serial from its folder's leading digits:**
  - `tools_point.serials_taken` (`tools_point.py:199`);
  - `house_clean` (`house_clean.py:43`);
  - `session_plan` (`session_plan.py:183`);
  - `runs_recorder` (`runs_recorder.py:130`);
  - `plotdoc.run_label` (`plotdoc.py:686`).

  Item 5's `prefix = []` moves the serial out of the front, so these read it from the record instead.
- **A document's `[plot]` is written once, then kept** (`plotdoc.write`, `plotdoc.py:466-475`). If item 2 trimmed it, a later run of the same folder that adds a value would find no look for it. The comparison that says "the config's [plot] differs" (`:468`) would also fire on every run. P6 handles both.
- **Item 6 is mostly one check**: `config.py:216`, "they must match". Bare paths already resolve from the file's folder (`config_imports._assignment_of`, `:258`). Work dir 1 has 12 config files in `eic2/`, `h1/` and `legacy/` that name another assignment, and they are refused today. This is most of I-181's "47 configurations … name another assignment".
- **Item 7 costs generations.** A tool's identity holds its final card's text (`tools_argv.py:126`). Of work dir 1's 5,810 recorded points, 4,749 hold Pythia display keys in their cards: `Init:showChangedSettings`, `Next:numberShowInfo`, `Next:numberShowEvent`, `Next:numberShowProcess` (4,749 each) and `Init:showMultipartonInteractions` (4,661). Dropping them from the identity gives each of those points a new identity and seed. Old Runs stay drawable (V158), but a new run of those configurations, or a library lookup, generates again. The argv has a precedent: `[command] display` (V156).
- **Item 8: runs already chain, but only one way.** `--resume` marks the paused entry `resumed_by` (`runs.py:141`), and the current list orders a resumed run by "its chain's first start" (`house_status.py:161`). `--again` leaves the old entry with no link (`cli_runs.again_run`, `:267`). The id is per launch, `<YYYYmmdd-HHMMSS>-<host>-<4 hex>` (`runs.py:64`, `:226`). It is not the PID, which is a separate field.
- **Overlaps:**
  - I-41 (round 14) retires `plot_points` for `[cfgs.x] plot = [...]`, so item 3 must not give `plot_points` a new life.
  - I-133 (round 17) proposes renaming `plotmerge` to `bundle`, a clash with item 4's word.
  - I-135 hashes `{prepared}` as a token "with the next identity change", and item 7 is one.
  - I-130 asks where a `"only"` Run's log lives, and item 1 renames `"only"`.
  - I-181 shrinks with item 6.

## The program

Four rounds, after the wrap-up's rounds 13–20 (Q1). Each is written at its pickup, decision-complete from this gate, and reviewed by another session.

| Round | Phases | Size | Ask-first inside |
|---|---|---|---|
| 21 runs and assignments | P1, P2 | M | none |
| 22 library modes | P3 | M | none |
| 23 one grammar | P4, P5, P6 | L | the work dirs' rewrite (Q5), on order, dry run first |
| 24 names and identity | P7, P8 (with I-135) | M | the identity change (Q12) |

P4 comes before P5 because the grammar's values are the one resolver's. P6 comes after P5 because "used" is decided against the points P5 makes. P8 goes last and alone, because a review should see the identity change with nothing else in the diff.

## Gate

Asked 2026-11-29, answered 2026-11-30. Nine answers took the recommendation. Q5, Q7, Q8 and Q9 are the developer's amendments; what this plan derived from those four is in the decision log.

| Q | Phase | Asked | Answer |
|---|---|---|---|
| Q1 | all | where these rounds go | after round 20, as rounds 21–24 (the index's order). **Amended 2026-11-30:** rounds 01–04, built next, before the wrap-up's rounds 14–20, and written against today's code |
| Q2 | P3 | what becomes of `"only"` | refused, naming `"fill_only"`; work dirs rewritten on order |
| Q3 | P3 | what `existing_only` does with a point the library lacks | planned, never run, recorded "not in the library"; counted by `--plan` and `status`; skipped by plots as a failed point is |
| Q4 | P6 | what `only_import_used` trims, and when | looks and sets, at each write; a value that is new to a kept `[plot]` takes its look from the config, said |
| Q5 | P5 | the key, and the old forms | a new key `points`; `vary`, its listed rows and `exclude` refused with the equivalent in the hint; work dirs rewritten on order. **Amended:** `"<quantity>"` is parsed as `<quantity> = "all"` wherever an expression stands |
| Q6 | P5 | a quantity a term leaves out, and a point's name | its fixed value; named by every quantity the expression names, in first-appearance order; two equal points collapsed |
| Q7 | P5 | how deep the grammar nests | **Amended (a correction):** a sum of products of sums, `[{ <q> = [...] }, …]`, since a product's value for a quantity is itself a sum of that quantity's values. No product inside a product; product × zip written as a compound quantity |
| Q8 | P4 | bundles | **Amended:** a bundle may include others, `<bundle>.include = [<other bundles>]`; a cycle is refused; a bundle named like a tag is refused; a bare `"pdf"` is `{ pdf = "all" }`; I-133 drops `bundle` |
| Q9 | P7 | what `prefix` / `suffix` build | names only; a Run axis stays an idea; a varying quantity is skipped and said. **Amended:** `prefix` and `suffix` are a Run's **appendixes** (the official umbrella term). A quantity is in one of them or in neither, never both: named in both, `suffix` wins. `serial` is optional like any other: left out when the developer sets `prefix = []` and `suffix` does not name it |
| Q10 | P2 | `assignment` | optional, defaulting to the config's folder; any other name allowed |
| Q11 | P1 | the run's id | its first attempt's id (no UUID); `--resume` and `--again` both add attempts; old entries chained when read |
| Q12 | P8 | inert keys: build, and when | build in round 04 with I-135: those points rerun only when next run or looked up, and old Runs stay drawable |
| Q13 | P8 | where inert keys are declared, and Pythia's list | `tool.toml [card] inert`, fnmatch patterns; Pythia `Init:*`, `Next:*`, `Print:*`, `Stat:*`, checked against Pythia's settings index at the phase |

### Assumptions that stand

- The key names are the developer's: `library`'s two words, `[plot] only_import_used`, `points`, `[quantities.<q>.bundles]`, `prefix`, `suffix`, `[card] inert`.
- No part of P1–P7 changes an identity or a seed. Each phase's check runs the golden identities (`tests/golden/identity_parts.json`) unchanged. P8 changes them on purpose, and only after Q12.
- `heimdall plot` reads old documents and old Runs as they are. **Corrected while writing round 03:** `[axes]` needs no new form, since `plotdoc._sweeps` already writes the grammar's single `Listed` group as `{ listed, rows }` in format 2. `format` is unchanged.
- `runs/` is live state, never rewritten (invariants). Old entries are read as they are.

## Not yet specified

Each is a precise question for its phase, or fog to research then:

- P5: how `totality` chooses its curve axis when the points are not a grid (`sweep_sets.totality`, `:310`, picks an axis whose value count is in 4–7). The research is to run it on a sum-of-products fixture and say what it picks.
- P5: whether `[ranking]`'s marginals over a non-grid point set need anything. Today they already meet holes, from failed points.
- P6: what a set naming a quantity the Run holds, but none of whose values it uses, does today when drawn. Read `check_set` and probe it at the phase.
- P8: whether any `Stat:*` key changes what App_Pythia writes into the YODA or the sidecar. Read App_Pythia's source at the phase.

## Decision log

- 2026-11-29: the eight suggestions are taken as one design plan. P1 to P8 are ordered by dependency, not by the suggestions' numbers.
- 2026-11-30, derived from Q8: a bundle is a list (its tags) or a table `{ tags, include }`. Its values are its includes' in the order named, then its own tags; duplicates are kept once; a `"!tag"` among its tags removes that value from what the includes gave; `"all"` may be included, so `{ include = ["all"], tags = ["!x"] }` is every value but `x`. Where: [P4](P4_values_and_bundles.md).
- 2026-11-30, derived from Q9: a configuration whose appendixes leave `serial` out has one Run folder. It behaves as a set serial does: the folder is the developer's, auto-serial never numbers a new one, and a run that would overwrite points made from other inputs is refused, with the hint to name `serial` in an appendix, unless `--rerun` or `--overwrite` says so. `suffix` winning over `prefix` is said by `--plan` only when the configuration itself names the quantity in both (an `[errand]` default overridden is no news). Where: [P7](P7_run_names.md).

## Always / Never

- **Always:** today's forms reach today's points, names and folders once rewritten. The proof is a test per phase that plans an old file's rewrite and compares point names, folders and identities with the old plan's.
- **Never:** the identity or the seed changes outside P8. A work dir is written without the developer's order. `runs/` is rewritten.

## Progress

- 2026-11-29: written, gate open.
- 2026-11-30: gate answered, plan approved. Rounds 01–04 written, in [implementation](../../implementation/00_Index.md). Next: round 01, on the developer's order.
