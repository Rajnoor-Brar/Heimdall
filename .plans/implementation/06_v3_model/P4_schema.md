# P4: one schema

Verified when `framework/schema/run.toml` holds the file's own tables and names, `v3.toml` and `run.v3.schema.json` are deleted, and `heimdall explain` and the generated reference speak v3.

## P4.1 `run.toml` in v3's shape · M
- **Acceptance:**
  - `run.toml`'s tables are v3's:
    - `file`, from `config`;
    - `errand`, without `cfgs`;
    - `cfg`, from `configuration`, for `[cfgs.<name>]`;
    - `tool`, `quantity`, `plot`, `figure`, `data`, `across_from`, `cluster`, `stats`, `ranking` and `report`;
    - `prelim` is gone (v3 has none);
  - each key has its v3 name, from `v3.toml`'s `renamed`. The keys in `v3.toml`'s `gone` are deleted, and those in its `own` are added;
  - each key's `doc` is `v3.toml`'s `words` entry where it has one, else the key's current `doc`;
  - `schema.check` and `config.parse` find each table by its new name. Each `schema.check(..., "<table>", …)` call site is listed with `grep -n 'schema.check' framework/runner/*.py`, and each one is updated;
  - `framework/schema/v3.toml` is deleted, and `schema.py`'s v3 overlay (`_v3_object`, the reader of `v3.toml`, the `#: v3's own keys` table) with it;
  - the header comment of `run.toml` names the tables as they now are.
- **Files:** `framework/schema/run.toml`, `framework/schema/v3.toml` (deleted), `framework/runner/schema.py`, `framework/runner/config.py`, `framework/runner/sweep.py` and `framework/runner/plotdoc.py` (their `schema.check` calls), `tests/runner/test_v3.py` (its schema tests), `tests/runner/test_plot.py`, `tests/runner/test_stats_ranking.py`, `tests/runner/test_ranking_settings.py` and `tests/runner/test_docs.py` (each calls `schema.`; `grep -rln "schema\." tests/runner/`).
- **Check:** `test -e framework/schema/v3.toml` fails; `grep -n "v3" framework/runner/schema.py` prints nothing; `(cd framework && python3 -m runner.schema)`, then the round's identity checks and the fast suite.
- **Seam:** `heimdall explain cfgs.vary`, `explain errand.events` and `explain tools.card` each print their key. `explain errand.event_count` is refused with the nearest, `errand.events` (a test through `cli.parse` and the handler).
- **Blocked by:** P3.4.
- **Log:** done (1364802, with P4.2: `json_schema` had to change with the tables). run.toml's first tables were generated from `v3_entries` (a script; plot onward kept as written, checked equal table by table), so the reference moved only where meant. Deviations: a `point` table (a row of `points`: tag, value, label, style) keeps v2's labels/styles notes and checks each row's types, which the v2 `quantity` check of the read form did; that check, and `[prelim]`'s, are gone. `[errand]` writes the keys it gives configurations (no `RUN_GIVES`). The seed has `choices` (identity, random, manual), and `_check_seed` runs before the schema, so a float seed reads `seed is "identity", "random" or an integer, not 2.5` (test_seeds updated). `[sections].order` is the file's tables, and `config.TABLES` reads it. `house.V3_NAMES` went here (it read v2 tables); `explain` titles a key by its table as written, refuses `config.*`, `errand.cfgs.*`, `static`, `prelim` with what they are now. `'vary' belongs in [errand] (or a configuration)` now, since [errand] has vary. Fast suite 2791 passed; golden and library-key green.

## P4.2 One JSON schema, the generated pages · S
- **Acceptance:**
  - `schema.json_schema()` writes today's v3 tree into `framework/schema/run.schema.json`;
  - `json_schema_v3` and the writing of `run.v3.schema.json` are deleted, and `framework/schema/run.v3.schema.json` is deleted;
  - `docs.py`'s `SOURCES` names `framework/schema/run.toml` alone for the errand. Its "legacy" page (`docs.py`, `_head("legacy", …)`) is deleted with its output file, if round 03 left it (`grep -n "legacy" framework/runner/docs.py`);
  - `house.py`'s table of v3's names (`#: v3's names (runner/v3.py)`) is deleted, with whatever reads it;
  - `test_v3.py`'s schema test (now in `test_errand_file.py`) checks one file: every fixture config validates against `run.schema.json`, as it did against both;
  - the guide's `#:schema` line (`docs/stable/guide/errand-file.md:65`) is a stable page, so the live doc's **No longer holds** names it.
- **Files:** `framework/runner/schema.py`, `framework/schema/run.schema.json` (regenerated), `framework/schema/run.v3.schema.json` (deleted), `framework/runner/docs.py`, `framework/runner/house.py`, `docs/reference/` and `docs/MAP.md` (regenerated), `tests/runner/test_errand_file.py`, `tests/runner/test_docs.py`.
- **Check:** `(cd framework && python3 -m runner.schema) && (cd framework && python3 -m runner.docs)`; `git status --short docs/reference framework/schema` shows only the expected files; `grep -rn "run.v3.schema\|v3.toml" framework/ docs/reference/ Makefile` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_errand_file.py tests/runner/test_docs.py`.
- **Seam:** the schema at the editor's end:
  - `test_errand_file.py`'s schema test: every fixture config validates against `run.schema.json`, and a copy with `zz_unknown = 1` under `[errand]` does not (the negative case is added here if the test has none);
  - `test_docs.py`'s `test_the_editor_schema_is_current` (`:148`) and `test_the_generated_pages_are_current` (`:144`).
- **Blocked by:** P4.1.
- **Log:** done (1364802). One `json_schema()`: the file's tables, `tools` closed per shipped folder, a points row typed; `[heimdall]` an open table. No legacy page existed. The schema test checks one file, a typo in a closed tool table and `zz_unknown` under [errand]. The guide's `#:schema` line is edited on the stable page itself (this session may).
