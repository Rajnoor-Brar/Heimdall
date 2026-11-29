# Round 03: scorched earth

Stage 3, for an agent that cannot ask. Source: [the restructure audit](../../audits/restructure/00_Index.md), file 06 § 6.1, with 2.1 (the stubs, `migrate`, `records`, `setup --project`), 2.7 (the start-up probes), 8.1 (v3's `[errand] run`), G4, and the issues I-20, I-25 (its 6.1 part) and I-26 (moot: there is no table of retired names left to build). Written 2026-11-16 against `fc70439`. **Approved:** 2026-11-16 ([the index](../00_Index.md)). Built only on the developer's order to build it, after round 02's close.

## The gate

From the index:
- **Q6.1:** old keys are unknown keys, with no rename table and no `migrate`, and `code.md`'s rule is replaced.
- **Q6.2 (a), G5, G6:** the work dirs' old files are rewritten once, by a script outside the package, dry run first.
- **G4:** v3's `[errand] run` becomes `configuration`.
- **Q2.1:** `score`, `deck`, `migrate` and `records` go, and `stats` stays gone until round 04 brings it back as a stage.
- **N1:** `tests/reference/v2_configs/` and the tests that read it are deleted.
- **N2:** the rewrite also covers report recipes and statistics tables of formats 1 and 2.
- **Assumptions:** the index's 1–3 stand.

## Found while planning

- **The fixtures are v3 already.** All 11 errand files under `tests/fixtures/work/configs/` have `[cfgs.…]` or a `chain` (`v3.is_v3`, `v3.py:66`), and none says `[file] schema`. I-21's "all 11 fixtures are v2" is stale. So dropping v2 *files* moves no fixture.
- **v3 is still read as v2.** `v3.translate` (`v3.py:325`) maps a v3 file onto the v2 tables the loader reads. This round removes v2 as an **input**. The v2 **model** stays until round 06. The tables in `v3.py:42-46` (`RUN_RENAMED`, `CFG_RENAMED`, `TOOL_RENAMED`, `QUANTITY_RENAMED`) do two jobs:
  - they translate (`translate`, `_cfg`, `_tool`, `_quantity`); this stays;
  - they refuse a v2 key in a v3 file (`_refuse_renamed`, `v3.py:75`); this goes, and the key becomes unknown.
- **What reads v2 or old names today:**
  - `config.renamed` (`config.py:686`), with its tables at `:579-646`, called by `plotdoc.load` (`plotdoc.py:681`, records) and `report._read` (`report.py:279`, recipes);
  - `LENIENT` (`config.py:553`) and every `strict` branch (18 in `config.py`);
  - `OLD_PLACEHOLDERS` (`:1875`), `REPLACED` (`:1837`) and `FIGURE_TABLES` (`:1723`) with `RETIRED_BACKENDS` (`:1957`);
  - `metrics.ALIASES` (`stats/metrics.py:73`) and `metrics.resolve` (`:120`);
  - `stats/table.py:147-185` (`OLD_TABLES`, `OLD_RANKING_KEYS`, `OLD_KEYS`, `upgraded`: sidecars of format 1 and 2);
  - `plotdoc.OLD_SOURCE` and `refuse_old_source` (`plotdoc.py:147-160`), `plotdoc.upgrade` (`:341`);
  - `v3.refuse_old_names` (`v3.py:56`) and `V2_TABLES` (`:39`);
  - `paths.RETIRED` and `check_retired` (`paths.py:53-66`);
  - `tools.EXPORT` (`tools.py:61`, `:724`), `{repo}` (`:309`) and `[tool] formerly` (`:268`);
  - `house.py:250` (`explain score`).
- **Hints that name `heimdall migrate`:** 50 in `cli.py` (15), `config.py` (17), `docs.py` (1), `plotdoc.py` (4), `record.py` (1), `tools.py` (3), `v3.py` (3) and `migrate.py` (6). `serials.py:142` names `heimdall records upgrade`.
- **`_main` probes old layouts on every command** (`cli.py:4197-4214`): `check_retired()`, `migrate.old_marker`, `output/`, `logs/` and `migrate.old_plots`. Besides them, `setupmod.expects_warning` warns about a newer Heimdall, which is not legacy and stays.
- **The test that proves v2 and v3 agree** (`tests/runner/test_v3.py:250`, `test_every_fixture_config_is_its_v2_text_in_v3`) reads `tests/reference/v2_configs/` through `migrate.errand_text` and `config.load(text=v2)`. So does the v2 half of `test_the_editor_schemas_take_the_fixture_and_catch_a_typo` (`:290`). With v2 refused, neither can run (N1).
- **A Run's snapshot** (`records/…/<R>/config/snapshot.toml`) holds each file's sha256 and its `--set` overrides (`record.write_snapshot`, `record.py:721`). Rewriting a snapshot's files therefore means rewriting its digests too: `migrate.snapshot_text` (`migrate.py:1633`) does this today.
- **The `[file] schema` key** is written by `migrate.v3_text` (`migrate.py:857`) and read by `v3.is_v3`. With one form, it goes: the rewrite deletes the line, and the schema no longer has the key.
- **A TLatex label check** (`config.py:1700`) refuses `#sigma` and says what to write in LaTeX. It is a check on a value a user types today, not on a retired key, so it stays, without its `heimdall migrate` hint.
- `migrate.py` is imported by `cli.py` (the `_main` probes, `cmd_migrate`, `cmd_records`) and by `tests/runner/test_migrate.py`, `test_v3.py`, `test_snapshot.py`, `test_runs.py`, `test_lifecycle.py`, `test_config.py`, `test_plan.py`, `test_context.py`, `test_ranking_settings.py`, `test_layers.py`, `test_report.py`, `test_plot.py` and `test_complete.py`. No non-legacy runner code imports it (`grep -rn "migrate" framework/runner/*.py`, 2026-11-16).

## The execution map

| Phase | Verified when | Blocked by | Size |
|---|---|---|---|
| [P1 the rewrite](P1_rewrite.md) | the dry-run report exists; after your word, every rewritten file loads strictly to what it loaded leniently before | round 02's close | M (⏸ if the report is non-empty) |
| [P2 one form](P2_one_form.md) | a file that is not v3 is refused; `[file] schema` is unknown; `[errand] run` is `configuration` | P1 | M |
| [P3 no rename layer](P3_no_renames.md) | no rename table in `runner/`, `stats/` or `plot/`; an old key is refused as unknown with `did_you_mean` | P2 | M |
| [P4 no retired forms](P4_no_retired.md) | the hint-only refusals and the start-up probes are gone | P3 | S |
| [P5 the commands](P5_commands.md) | `migrate`, `records`, `score`, `deck`, the `stats` stub and `setup --project` are gone; `migrate.py` is deleted | P4 | M |
| [P6 the rule and the sweep](P6_rule_sweep.md) | `code.md` says scorched earth; the closing greps print nothing; the work dirs check clean | P5 | S |

## How a step is done, the stop rule

As in [the index](../00_Index.md#how-a-step-is-done), with these:
- **The live doc** is `docs/live/scorched-earth.md` (`id: live-scorched-earth`, `affects: errand-file, failures, validation, glossary`, issue `I-20`).
- **Regenerate** at every step that changes the schema or the parser.
- **Fixtures** change only with the test that needs them (`invariants.md`).

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| When the work dirs are rewritten | first, in P1, before anything is deleted | the converters are `migrate.py`'s, and P5 deletes it (G6) |
| The rewrite's own check | each file loaded **leniently** before and **strictly** after (today's `strict=True`) gives the same tables; each snapshot's points plan to the same identities | today's strict load already refuses every old form, so it is the round's loader before the round is built |
| An old key after P3 | the schema's unknown-key error, with `did_you_mean` (`errors.did_you_mean`) among the table's keys; no "is now" | Q6.1: no rename table |
| A v2 file after P2 | refused: `not an errand file of this Heimdall: it has no [file], [cfgs] or chain`, `hint="docs: errand-file"` | scorched earth: no `migrate` to name |
| A statistics table of format 1 or 2 after P3 | refused: `statistics.json is format <n>; this Heimdall reads format 3`, `hint="heimdall plot <AER> --stats-only measures it again"` | a table is remade from its pages, which is its own way on and not a rewrite |
| A record with no snapshot (before V158) | refused, as today, without the `migrate --snapshot` hint: `hint="run it again: heimdall run <A>/<E> <configuration>"` | `migrate --snapshot` goes with `migrate.py` |
| The TLatex label check | kept, with the hint `write '<LaTeX>'` only | it checks a value, not a retired name (Found while planning) |
| `tests/reference/v2_configs/` | deleted with `test_every_fixture_config_is_its_v2_text_in_v3` and the v2 half of the editor-schema test | N1; the identity golden file is the standing proof that the fixtures plan as they did |
| `expects_warning` | kept | it warns about a newer Heimdall, which is not a legacy form |
| `migrate.py`'s non-legacy parts | none (Found while planning) | so it is deleted whole |

## Always / Never

- **Always:**
  - the identity golden test, `tests/runner/test_identity_golden.py`, passes at every phase's end;
  - a deletion is staged with `git rm <path>`, by path.
- **Never:**
  - keep an old name readable "for a while";
  - add a refusal that names an old key's new name (Q6.1: it is an unknown key);
  - touch `tests/reference/` beyond deleting `v2_configs/` (N1);
  - run the rewrite's step 4 without the developer's word in chat.

## Progress

| Phase | Status |
|---|---|
| P1 | done 2026-11-27 for the three work dirs (work dir 3 on the developer's word; three of its files stay unreadable, P1_rewrite.md) |
| P2 | done 2026-11-27 |
| P3 | done 2026-11-27 |
| P4 | done 2026-11-27 |
| P5 | done 2026-11-28 (e858fd3) |
| P6 | done 2026-11-28 (e858fd3); the slow suite runs with round 04's close |

## The ledger

| Audit item | Step |
|---|---|
| 06 6.1, the v2 dialect and `[file] schema` | P2.1, P2.2 |
| 06 6.1, `config.renamed` and its tables, `LENIENT`, `strict=False` | P3.1 |
| 06 6.1, `OLD_PLACEHOLDERS`, `REPLACED` | P3.2 |
| 06 6.1, `metrics.ALIASES`, `table.py`'s old formats | P3.3 |
| 06 6.1, `FIGURE_TABLES`, `RETIRED_BACKENDS`, `refuse_old_source`, `paths.RETIRED`, `check_retired`, `tools.EXPORT`, `{repo}`, `formerly` | P4.1 |
| 06 6.1, the old layouts probed on every command | P4.2 |
| 06 6.1, the rewriters: `migrate.py`, `records upgrade`, `plotdoc.upgrade` | P5.1, P5.2 |
| 06 6.1, the retired commands | P5.3 |
| 06 6.1, the contradiction with `code.md` | P6.1 |
| 06 6.1, the cost to old Runs (I-21) | P1 |
| 02 2.1, the stubs, `migrate`, `records`, `setup --project` | P5.1–P5.3 |
| 02 2.7, the start-up probes | P4.2 |
| 08 8.1, v3's `[errand] run` | P2.3 |
| 08 8.7, v2's words in messages | P3.1 (the "is now" texts); the rest is round 06 |
| 07 7.3, what is dead in practice | P6.2 |
| I-25, beyond 6.1: `machine.py adopt`, `recipes/build_by_hand.txt`, the shell's `quit`, `heimdall_status`, `heimdall_stash`, `heimdall_forge`, `heimdall_stack` | [Postponed](Postponed.md) |
| I-28, `format` in every record file | [Postponed](Postponed.md) |
