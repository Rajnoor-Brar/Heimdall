# Round 06: the model speaks v3

Stage 3, for an agent that cannot ask. Source: [the restructure audit](../../audits/restructure/00_Index.md), 8.7 and the rest of 6.1 (`v3.py`, `schema/v3.toml`, the second JSON schema), with the issues I-21 and I-91. Written 2026-11-16 against `fc70439`. Rounds 03 to 05 change `config.py`, `v3.py` and `schema.py` before this one, so each step names functions, and P1 measures the code as it stands at pickup. **Approved:** 2026-11-16 ([the index](../00_Index.md)). Built on the developer's order, after round 05's close.

## The gate

From the index:
- **Q6.1:** scorched earth.
- **G3:** the words.
- **G4:** `[errand] configuration`, which round 03 built.
- **G5:** the work-dir rewrite.

And the invariant on identity: **`record.identity_parts` and `record.seed_basis` hash the same things.** `tests/golden/identity_parts.json` is unchanged at every commit of this round, and it is never regenerated. This round is internal: if a step cannot keep the golden file, that is the stop rule, never an ask to regenerate.

## Found while planning (at `fc70439`)

- **v3 is read as v2:** `config._read` calls `v3.translate`, which turns each v3 table into the v2 tables `config.parse` (272 lines) reads. Neither file names keys with the user's words. `v3.py` is 421 lines.
  - **It renames:** `RUN_RENAMED`, `CFG_RENAMED`, `TOOL_RENAMED`, `QUANTITY_RENAMED` and their inverses `_V2_OF_*`.
  - **It does five pieces of real work,** which must survive its deletion:
    - an `events` list becomes one configuration per count, `<name>_<count>` in the folder `<folder>_<count>` (`_cfg`, `count_name`);
    - a quantity's `points` rows become its tags, labels, styles and values (`_quantity`);
    - `to = { target = key }` becomes v2's target and key (`_to`);
    - beams (`_beams`) and compound quantities (`_compounds`);
    - `seed` becomes `seed_type` and `manual_seed` (`_seed`).
  - **It marks the tables** with private keys (`MARK`, `FAMILY`, `KEEP`, `SILENT`), which `config._marks` strips. A dotted key in v3's names (`-D`, an import's `only` and `drop`) is translated by `v3.v2_path` (`config.py:1006`, `:1296`, `:1330`).
- **The model's fields hold v2's names:**
  - `Configuration`: `label`, `event_count`, `sweeps`, `tools`, `static`, `seed_type` and `manual_seed`;
  - `Errand`: `default_configuration` and `static`;
  - `Tool`: `tool`, `baseconfig` and `output_file`;
  - `Quantity`: `key`, `target` and `static`.

  A `grep -c` on 2026-11-16 finds reads in `framework/runner/` and `tests/`:

  | Name | Runner | Tests |
  |---|---|---|
  | `event_count` | 28 | 58 |
  | `sweeps` | 52 | 112 |
  | `seed_type` | 43 | 28 |
  | `manual_seed` | 29 | 21 |
  | `.label` | 36 | 35 |
  | `errand.cfgs` | 36 | 70 |

  The four dataclasses are plain `@dataclass`, so a stale attribute **write** makes a new attribute silently.
- **What the identity hashes holds no model field name:**
  - the keys of `identity_parts` are the literals `threads`, `events`, `tools`, `groups`, `prelim`, `seeds`, `upstream` and `products`;
  - `seed_rule` gives the literals `"generator"`, `["manual", N]` and `"random"`;
  - a tool's parts are its own: `tag`, `tool`, `exe`, `flags`, `options`, `config_values` (the tool's native keys), `card` and `argv`;
  - `seed_basis` hashes `threads`, `events` and the generators' parts.

  So renaming the model changes no identity, so long as those literals stay. The golden test reaches the model through `config.load`, `errand.configurations`, `sweep.points` and `tools.plan_point` (`tests/runner/test_identity_golden.py`'s `collect`). If one of those is renamed, `collect` changes, and the JSON never does.
- **Two schemas:**
  - `schema/run.toml` (1,595 lines) holds the tables in v2's shape (`config`, `errand`, `configuration` = `[errand.cfgs.<cfg>]`, `prelim`, `quantity`, `tool`, …), and `schema/v3.toml` (126 lines) lays v3's renames, gone keys, own keys and words over it;
  - `schema.py` writes both `run.schema.json` (v2) and `run.v3.schema.json` (`json_schema`, `json_schema_v3`, `_v3_object`);
  - `docs.py` names `v3.toml` in `SOURCES` and writes a "legacy" page from it (`docs.py:225-227`, unless round 03 removed it), and `house.py:170` holds a table of v3's names.
- **Work dirs name the second schema:** `docs/stable/guide/errand-file.md:65` tells a user to put `#:schema <Heimdall>/framework/schema/run.v3.schema.json` on an errand file's first line. When that file is renamed, each such line points at nothing (an editor's check only; Heimdall ignores the line).
- **I-91:** the frozen fixture's `tests/fixtures/work/Makefile`, eight of its configs and `modules/Decay/README.md` say `hep run`, `setup.sh` and old doc cites. `test_docs.py:255` exempts `tests/fixtures`, marked "frozen, with I-91".

## The execution map

| Phase | Verified when | Blocked by | Size |
|---|---|---|---|
| [P1 the inventory](P1_inventory.md) | the name table holds every v2 field found at pickup; the golden test is green at the start | round 05's close | XS |
| [P2 the model's fields](P2_fields.md) | every field that holds one key's value has that key's v3 name; golden unchanged | P1 | M |
| [P3 parse reads v3](P3_parse.md) | `v3.py` deleted; `config.parse` reads v3's tables; golden unchanged | P2 | L (four steps, M at most) |
| [P4 one schema](P4_schema.md) | `schema/run.toml` in v3's tables and names; `v3.toml` and `run.v3.schema.json` gone | P3 | M |
| [P5 the messages](P5_messages.md) | every `where` and hint names the file's own key path | P4 | S |
| [P6 the fixture, the rewrite, the doc](P6_close.md) | I-91 done; work dirs' `#:schema` lines rewritten; the live doc's last state | P5 | S |

## How a step is done, the stop rule

As in [the index](../00_Index.md#how-a-step-is-done), with these:
- **Every step runs** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_identity_golden.py tests/runner/test_library_key.py tests/runner/test_v3.py tests/runner/test_plan.py` before its full fast suite. `test_v3.py` is renamed in P3.4.
- **The stop rule,** first: a golden or library-key failure is a stop. Write the first differing key (the test names it) to `Implementation_Issues.md` and stop: it is the developer's (`invariants.md`, "Changing what an identity or seed hashes").
- **The live doc** is `docs/live/v3-model.md` (`id: live-v3-model`, `affects: errand-file, model, glossary, data-model/identity`, issue `I-21`).

## The name table

The rule: **a model field that holds one key's value takes that key's v3 name.** A field the loader derives from several keys, or infers, keeps its name, and its comment says what it is derived from. From `v3.py`'s tables at `fc70439`, with round 03's G4:

| Class | Today | v3 name | Note |
|---|---|---|---|
| `Errand` | `default_configuration` | `configuration` | `[errand] configuration` (G4) |
| `Errand` | `static` | `fixed` | the quantities' `fixed` |
| `Configuration` | `label` | `folder` | |
| `Configuration` | `event_count` | `events` | one count. A list became a family in the loader |
| `Configuration` | `sweeps` | `vary` | |
| `Configuration` | `tools` | `chain` | |
| `Configuration` | `static` | `fixed` | |
| `Configuration` | `seed_type`, `manual_seed` | `seed` | the value as written: `"identity"`, `"random"` or an integer. `tools.plan_point` gives the plan its `seed_type` and `manual_seed`, which are the plan's own words, so `seed_rule`'s literals are unchanged |
| `Tool` | `tool` | `uses` | always filled: the table's name when not written |
| `Tool` | `baseconfig` | `card` | |
| `Tool` | `output_file` | `output` | |
| `Quantity` | `static` | `fixed` | |

These keep their names:
- **Derived fields:** `Configuration.prelim` and `Errand.prelim` (inferred from the chain and `[errand] commands`, and the identity's literal `prelim`), and `Quantity.tags`, `labels`, `styles`, `key` and `target` (the columns of `points` and the pairs of `to`);
- **The noun** `Errand.configurations`, the model's word (G4);
- **Every `PointPlan` field.**

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| The order | fields first (P2, with the translation still in place), then the reader (P3), so each phase is a small diff with the golden test between | a field rename and a reader rewrite in one diff hide each other's mistakes |
| The stale-name net | `@dataclass(slots=True)` on the four classes in P2.1, before any rename, so a stale write raises `AttributeError` | without it, `conf.event_count = …` after the rename makes a second attribute silently |
| Where `v3.py`'s work goes | into `config.py` as one reader per table: `_read_errand`, `_read_cfg`, `_read_tool`, `_read_quantity`, with `_to`, `_beams`, `_compounds`, `_seed` and `count_name`, keeping their logic and their errors | they build the model. `config.py`'s size is round 11's (7.1) |
| `Errand.raw` | v3's tables as read, after imports, vars and `-D` | every reader of `raw` then reads the file's own shape |
| The one schema | `schema/run.toml` in v3's tables: `file`, `errand`, `cfg` (`[cfgs.<name>]`), `tool`, `quantity`, `plot`, `figure`, `data`, `across_from`, `cluster`, `stats`, `ranking`, `report`; v3.toml's `words` become each key's `doc` | one file, the file's own shape |
| The JSON schema | `run.schema.json` is today's v3 tree, written by `json_schema`; `run.v3.schema.json` is deleted | one schema, the stable name |
| A work dir's `#:schema …/run.v3.schema.json` | rewritten to `…/run.schema.json` by P6's rewrite | the editor's check keeps working; a work-dir write is the rewrite's |

## Always / Never

- **Always:**
  - run the golden test before and after each commit;
  - re-point a test's attribute read in the commit that renames the field.
- **Never:**
  - touch `tests/golden/` or `tests/reference/`;
  - change a literal in `record.identity_parts`, `seed_rule` or `seed_basis`;
  - rename a `PointPlan` field;
  - keep a v2 name as an alias, a property or a fallback.

## Progress

| Phase | Status |
|---|---|
| P1 | done (P1.1 logged) |
| P2 | done (a98d698…42066f1) |
| P3 | done (cb03a1f, a1cd417, 756db8c) |
| P4 | done (1364802) |
| P5 | done (021c7e8; 30e56e0 a P2 regression found on the way) |
| P6 | done (ed06939, fb57b73; the rewrite: nothing to rewrite). Fast suite 2798 passed, 11 skipped; slow 180 passed, 2 xfailed. Golden and library-key green throughout. Round 06 done; then 8db84ce (the live view's headings, on the developer's word) |

## The ledger

| Audit item | Step |
|---|---|
| 06 6.1, `runner/v3.py` | P3.4 |
| 06 6.1, `schema/v3.toml` and `run.v3.schema.json` | P4.1, P4.2 |
| 06 6.1, the "legacy" generated page | P4.2 (if round 03's P6.2 sweep left it) |
| 08 8.7 v2's words in a v3 user's messages | P2, P3, P5 |
| 08 8.8 `event_count` beside `events` | P2.2 (the rest of 8.8 is round 09's) |
| I-21 v3 as the form and the model | P2–P5. Its "fixtures to v3" was done before this round (the fixtures are v3 at `fc70439`); its snapshot question was round 03's (G5, G6); its "`config.parse` split after" is round 11's |
| I-91 the frozen fixture's stale text | P6.1 |
