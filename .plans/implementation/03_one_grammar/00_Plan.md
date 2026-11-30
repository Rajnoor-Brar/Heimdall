# Round 03: one value resolver and bundles, one grammar for points, a trimmed plot document

Stage 3, for an agent that cannot ask. Written 2026-11-30 from the [config forms design plan](../../design_plans/14_config_forms/00_Plan.md), against `aa09b36`. It is the third of that plan's rounds 01–04. **Built only on the developer's order, after round 02's close.**

## The gate

These answers of the design plan apply:

- **Q4:** `[plot] only_import_used` (default true) trims looks and sets at each write. A value new to a kept `[plot]` takes its look from the config, and the run says so. A look already written is never changed. `[quantities]` values are not trimmed.
- **Q5:**
  - The new key is `points`, and `"<quantity>"` is always `<quantity> = "all"`.
  - `vary`, its `{ points = … }` rows and `exclude` are retired.
  - The work dirs are rewritten on order, dry run first.
- **Q6:**
  - A quantity a term leaves out takes its fixed value, and with none, the card's own.
  - A point is named by every quantity the expression names, in first-appearance order.
  - Two equal points are collapsed into the first, and `--plan` says so.
- **Q7:** the grammar is a sum of products of sums. A product holds no product.
- **Q8:**
  - A bundle is a list, or `{ tags, include }`.
  - `"all"` is reserved. A bundle named like a tag is refused, and so is a cycle.
  - I-133 drops the word `bundle`.
  - The design plan's decision log orders a bundle's values: its includes' first, then its tags; `"!tag"` removes.

**Assumptions written for this round** (each from the code, below):

1. **The grammar compiles to one `Listed` group.** `configuration.vary` becomes `[Listed(names, rows)]` for a configuration with `points`, and `[]` for one point. `names` is the expression's quantities in first-appearance order. `rows` is one `{quantity: index}` a point, with fixed values filled in (Q6).
   - Every reader of `configuration.vary` (13 sites, below) keeps working: a `Listed` is a list of names.
   - The attribute keeps its name `vary` inside the code, so the diff stays a parser's. The developer-facing key is `points`.
2. **The plot document needs no new form.** `plotdoc._sweeps` already writes a `Listed` as `{ listed, rows }` in `[axes].vary` (`plotdoc.py:152-160`), and documents of format 2 already read it. So `[axes]` and `format` are unchanged. This corrects the design plan's assumption of a format 3; the close corrects the plan.
3. **`together` excludes the grammar's group.** `tools.py:254` makes every member of a `list` entry "together" for V151's refusal (`quantities.consumer_table`). A `Listed` is a `list`, so one group of every quantity would silence V151. A compound quantity's fields keep their togetherness.
4. **`totality`** (`sweep_sets.py:310`) reads each quantity of a `Listed` group as an axis of its own, its count the distinct values among the members. The 4–7 rule is unchanged.
5. **The old forms are unknown keys**, refused by the schema like any other (code.md: "no rename table and no rewriter in the package"). The hint the schema gives names `points` and `docs/stable/guide/sweeps.md`. A file's computed equivalent is the rewrite script's, not the package's. Q5 asked for the equivalent in the hint; code.md forbids it, so code.md wins (see Found while planning).
6. **The rewrite script** is `forge/rewrites/cf03/rewrite.py`, outside the package and not committed (`forge/` is ignored). It follows `work.md`'s rules and round 04's script's shape (`forge/rewrites/04/rewrite.py`). It rewrites `configs/**/*.toml` and `records/*/*/*/config/**/*.toml` (each snapshot's digest recomputed), and no plot document, since `[axes]` is unchanged.
7. **The one resolver** is `framework/runner/values.py`, rank 1, beside `quantities` and `sweep`. It is added to `PLUGINS_MAY_IMPORT`, since `quantities` is in it, so no plugin loses a function.

## Found while planning (at `aa09b36`)

- **A contradiction:** Q5's "refused with the equivalent `points` in the hint" against code.md's "the old form is an unknown key, refused by the schema like any other, with no rename table and no rewriter in the package". This round follows code.md (assumption 5). It is written in `Implementation_Notes.md` at P2.1 for the developer's yes.
- **The parser:** `config_chain._sweeps` (`config_chain.py:276-306`) reads `vary`: strings, zips (equal counts) and `{ points }` rows (`_listed`). `config._axes` (`config.py:407-431`) checks `plot_points` and `combine` against it. `combine` must name "an axis of its own" (C14, `:422-426`).
- **The 13 readers of `configuration.vary`** (`grep -rn "\.vary\b" framework --include=*.py`):
  - `sweep.py:50`, `post.py:169`, `plot_data.py:204`, `serials.py:74`;
  - `report_plan.py:111`, `:366`;
  - `plotdoc.py:154`, `:417`;
  - `tools.py:254`, `session.py:257`, `config.py:148`, `config.py:410`, `config_model.py:275`.
- **The baseline:** `serials._swept` (`serials.py:73-74`) is the swept names in order, part of the auto-serial baseline (`baseline_parts`, `:77-87`). A rewrite that keeps the names' order keeps every Run's baseline, so auto-serial finds the same Runs.
- **Names and order:** `sweep.points` (`sweep.py:107-131`) builds rows by `itertools.product` over the axes, the first slowest, and a name of the present members' tags (`:117-118`). A `Listed` row that leaves a quantity out today has no tag for it.
- **`exclude`** is read at `config.py:255-267` and applied by `sweep.kept` (`:92-104`).
- **Two resolvers:** `quantities.select` (`quantities.py:159-176`) and `sweep_sets.resolve` (`sweep_sets.py:473-508`).
- **`check_set`** refuses "a set names {q}, which no point of the configuration sets" (`sweep_sets.py:775`). So under `only_import_used`, trimming such a set from a Run's document also keeps that Run's drawing from refusing it. This answers the design plan's open question for P6.
- **The plot document's `[plot]`** is chosen by `plotdoc.chosen_of` (`:388-409`), kept or compared in `write` (`:445-481`), and replaced by `write_chosen` (`:484`) for `--keep style`.
- **Fixtures:** 8 files under `tests/fixtures/` hold `vary`, and none holds `exclude`. They are rewritten by the script in P2.5, and the golden identities (`tests/golden/identity_parts.json`) must not move.
- **Work dirs** (read only, 2026-11-29): work dir 1 has one config with listed rows and four with `exclude`; work dir 2 has none.
- **The V151 hint** names `vary = [{ points = … }]` (`quantities.py:266-268`).

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P1](P1_values_bundles.md) | one value resolver; bundles | sets, `fixed` and `--points` resolve through `values.resolve`; `lo`, `qed` and `nnpdf` resolve as written | none | M |
| [P2](P2_points_grammar.md) | the `points` grammar; the old forms retired; the rewrite | the example's 10 points with their names; every rewritten fixture plans the same names, order and identities | P1 | L |
| [P3](P3_trimmed_document.md) | `only_import_used` | 8 looks in the config, 4 used, 4 written; a fifth value adds its look; no false "differs" note | P2 | M |

⏸ **One pause, at P2.6:** the dry run over the developer's work dirs is reported, and the write waits for the developer's order. Then P2.7 and P3 go on; P2.7 needs the order, P3 does not.

## How a step is done

As [round 01's](../01_runs_assignments/00_Plan.md#how-a-step-is-done). Besides: a fixture changes only with the test that needs the change (invariants), and the rewrite's fixture pass is P2.5's own commit.

## The stop rule

As round 01's. A step whose check shows a moved identity (`tests/runner/test_identity_golden.py`) is `blocked` at once, and nothing after it that touches the sweep runs.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| the representation | one `Listed` group | the downstream code already pages, names and combines one; no second path |
| `[axes]` | unchanged, format 2 | `{ listed, rows }` is already written and read |
| the old forms' hint | the schema's own | code.md: no rename table in the package |
| a bundle's order | includes first, then tags, `!tag` removing | the design plan's derived rule |
| a set's trim | when its filters, resolved against the document's `[quantities]`, select no member | the same test `check_set` refuses by |

## Always / Never

- **Always:**
  - every fixture, rewritten, plans the same point names, order, identities and baselines as before (P2.5's test);
  - the rewrite's dry run first, its record named by its time.
- **Never:**
  - change an identity or a seed;
  - write a work dir before the developer's order at P2.6;
  - rewrite a plot document;
  - put a converter from `vary` to `points` in the package.

Round 01's Never list holds besides.

## The ledger

| Source item | Home |
|---|---|
| design plan P4 (suggestion 4), Q8 and its derived order | P1.1–P1.4 |
| design plan P5 (suggestion 3), Q5–Q7, its open questions (totality, `[errand] points`, ranking marginals) | P2.1–P2.8 |
| design plan P6 (suggestion 2), Q4 and its open question | P3.1–P3.3 |
| I-133's word `bundle` | P1.4: a line in I-133 at the close |
| I-41 (`plot_points`) | not this round's: `plot_points` stays as it is and is checked against the group's names, as today against `vary`'s |

## Progress

- 2026-11-30: written, not started.
- 2026-11-30: P1 built (01204a3). Fast 3229 passed, 3 skipped; slow 183 passed, 1 failed (I-202, open). P2.5's script written and its fixture dry run taken at 01204a3, the commit before P2.1: `forge/scratch/cf03/before-20261130-094155-1.json` (names and baselines of 44 configurations; identities where the fixtures plan outside pytest, the rest the golden test's).
- 2026-11-30: P2 built (af57940, 90b6bc8), the work dirs written on the developer's order (P2.7, 7943a27), P3 built (a5ab0c3). The round's suites at a5ab0c3: fast 3238 passed, 3 skipped (and the trimmed-document test, whose Run folder an earlier session left, passing once it starts fresh); slow 184 passed, 1 failed, I-202's `test_p_at_a_live_drawing_pauses_nothing_and_says_so` (open, older than this round). Closed but for the review.
