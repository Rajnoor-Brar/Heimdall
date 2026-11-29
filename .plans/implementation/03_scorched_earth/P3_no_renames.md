# P3: no rename layer

Verified when no table maps an old name to a new one in `framework/runner/`, `framework/stats/` or `framework/plot/`, and an old key anywhere is refused by the schema as unknown, with `did_you_mean` among the table's own keys.

## P3.1 `config.renamed`, `LENIENT` and `strict` · M
- **Acceptance:**
  - deleted from `config.py`: `renamed` (`:686`), its tables `PAGE_KEYS`, `OLD_TITLES`, `FIGURE_KEYS`, `OLD_CLASSES`, `RANKING_TABLE`, `RANKING_KEYS`, `OLD_CATEGORIES` and `OLD_SECTIONS` (`:579-646`), `LENIENT` (`:553`), and the `strict` parameter with every branch on it (18 in `config.py`, 1 each in `cli.py`, `complete.py` and `schema.py`);
  - `plotdoc.load` (`plotdoc.py:681`) and `report._read` (`report.py:279`) read their file as written;
  - an old key in a config, a plot document or a recipe raises the schema's unknown-key error;
  - `complete.py`'s lenient load (TAB on a half-written file) becomes a `try` around the normal load, which completes nothing on an error;
  - the `swept` key's lenient read (`config.py:208`) goes.
- **Files:** `framework/runner/config.py`, `framework/runner/plotdoc.py`, `framework/runner/report.py`, `framework/runner/complete.py`, `framework/runner/schema.py`, `framework/runner/cli.py`, and the tests asserting a rename's message (`grep -rln "is now\|renamed:" tests/runner/`).
- **Check:** `grep -n "LENIENT\|strict\|def renamed\|OLD_" framework/runner/config.py` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_config.py tests/runner/test_plot.py tests/runner/test_layers.py tests/runner/test_report.py tests/runner/test_complete.py tests/runner/test_ranking_settings.py tests/runner/test_identity_golden.py`.
- **Seam:** one parametrised test, `test_an_old_key_is_an_unknown_key`. It writes each old key of the deleted tables (`[score]`, `legend_statistic`, `title_left`, `class = "statistic"`, `normalise` in `[ranking]`, `standings` as a section) into a scratch config, a scratch plot document and a scratch recipe. Each must be refused with an `HeimdallError` whose message says the key is unknown and names its place, and whose text has no "is now".
- **Blocked by:** P2.4.
- **Log:**
  - 2026-11-27: `renamed` and its tables, `_metric_ids`, `OLD_NAMES`, `LENIENT` and `load`'s `strict` are gone; every refusal only a strict load made is made always; the CLI's "read old names from the record" is gone. `plotdoc.load` and `load_recipe` read as written. Deviation: a plot document was never schema-checked, so an old key there would have been ignored, not refused. `plotdoc.load` now runs `check_plot`, `check_stats` and `check_ranking` on its tables. Of 206 plot documents in work dir 1 and the scratch, 3 of work dir 1's are refused now: one names `backend = "yoda"`, two a style key `color` (Implementation_Issues). `_shared_folders` read each import with `strict=False` to skip the used-check; `_load(used=False)` does that now. `complete.py` completes nothing on a file that does not load. Tests: the rename tests in test_ranking_settings, test_config, test_snapshot and test_report are deleted; `test_an_old_key_is_an_unknown_key` (errand file and plot document) and `test_a_section_standings_is_an_unknown_section` are new. migrate's four rename tests (six cases) are deleted. Check: the grep prints only `OLD_PLACEHOLDERS` (P3.2's); 401 passed. Commits `79e97ac`, then the migrate tests.

## P3.2 `OLD_PLACEHOLDERS`, `REPLACED`, `v3.refuse_old_names`, `_refuse_renamed` · S
- **Acceptance:**
  - `config.OLD_PLACEHOLDERS` (`:1875`) and `config.REPLACED` (`:1837`) and their uses are deleted; `{project}` and `{run}` in a title are unknown placeholders (the error `filler` gives today for any unknown one), and a section `top5` is an unknown section;
  - `v3.refuse_old_names` (`v3.py:56`) and `_refuse_renamed` (`:75`) and their calls are deleted. The `*_RENAMED` tables stay, because `translate` still reads them until round 06; each gets a comment saying that this is their only use;
  - `v3.NAMES_HINT` is deleted.
- **Files:** `framework/runner/config.py`, `framework/runner/v3.py`, the tests of those messages (`grep -rln "NAMES_HINT\|is now \[errand\]\|top5\|{project}" tests/runner/`).
- **Check:** `grep -n "refuse_old_names\|_refuse_renamed\|NAMES_HINT\|OLD_PLACEHOLDERS\|REPLACED" framework/runner/*.py` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_v3.py tests/runner/test_config.py tests/runner/test_report.py`.
- **Seam:** `[run]` in a scratch config is refused as an unknown table; `event_count` in a v3 `[errand]` is refused as an unknown key, its `did_you_mean` `events`. That suggestion comes from spelling, not from a table.
- **Blocked by:** P3.1.
- **Log:**
  - 2026-11-27: `OLD_PLACEHOLDERS`, `REPLACED`, `refuse_old_names`, `_refuse_renamed`, `NAMES_HINT`, `_parts`' and `apply_sets`' `run` refusals are gone. Deviation: the `*_RENAMED` tables were read only by `_refuse_renamed`, not by `translate`, so they are deleted too. Without them a v2 key in a v3 table would reach the v2 model and be accepted, so `v3._not_v3` refuses, as unknown, a key that v2's table has and v3's does not (from `schema.v3_entries`, no rename table). Seam: `[run]` → `unknown table [run]`; `event_count` → `unknown key 'event_count'`, but its hint is the known-keys list: difflib finds no `events` (the plan expected it). `{project}` in a report title is not refused when the report is planned (the plan said it was); that half of the test is dropped. `plotdoc.refuse_old_source` keeps a literal hint until P4.1. Check: the grep prints nothing; 943 passed.

## P3.3 `metrics.ALIASES` and the sidecar's old formats · S
- **Acceptance:**
  - `stats/metrics.py`'s `ALIASES` (`:73`) and `resolve` (`:120`) are deleted. Each caller uses the id as given, and an unknown id is refused by the registry's lookup, as an id that never existed is today;
  - `stats/table.py`'s `OLD_TABLES`, `OLD_RANKING_KEYS`, `OLD_KEYS` and `upgraded` (`:147-185`) are deleted. A sidecar whose `format` is not 3, or a `statistics.csv` with no sidecar, is refused with the decision log's text: `statistics.json is format <n>; this Heimdall reads format 3`, hint `heimdall plot <AER> --stats-only measures it again`;
  - `heimdall rank` on such a table says that and exits 2.
- **Files:** `framework/stats/metrics.py`, `framework/stats/table.py`, `framework/stats/ranking.py` and `framework/runner/rankcmd.py` (the callers of `resolve`: `grep -rn "resolve(" framework/stats framework/runner framework/plot`), `tests/runner/test_stats_ranking.py`, `test_stats_registry.py`, `test_ranking_settings.py`, `test_statstable.py`, `test_rank_cli.py`.
- **Check:** `grep -rn "ALIASES\|def resolve\|OLD_\|def upgraded" framework/stats/` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -k "rank or stat or metric"`.
- **Seam:** `table.read(...)` on a scratch sidecar of format 2 refused with that text; `rankcmd` on it exits 2 with the hint.
- **Note:** `stats/` code is in each set's stamp (`statstable.stamp_of`), so every set is measured again at its next drawing after this step. This is expected, and the live doc says it.
- **Blocked by:** P3.2.
- **Log:**
  - 2026-11-27: `ALIASES`, `resolve`, `OLD_TABLES`, `OLD_RANKING_KEYS`, `OLD_KEYS` and `upgraded` are gone, with `statstable`'s re-export; the callers in `ranking.py`, `metrics.py` and `report.detail_of` use the id as given. `table.sidecar` refuses a format other than 3, a csv with no sidecar being format 1, with the decision log's text; `table.read` calls it first. Tests: the alias tests and the format-1/format-2 read tests are deleted; `test_a_table_of_another_format_is_refused` is new (sidecar and read, format 1 and 2, the hint); a fixture writing `{"format": 2}` writes 3; a report test named `roughness` names `log_ratio_roughness`. Check: the grep prints nothing; `-k "rank or stat or metric"` 529 passed.
