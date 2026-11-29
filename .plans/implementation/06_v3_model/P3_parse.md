# P3: `config.parse` reads v3's tables

Verified when `framework/runner/v3.py` is deleted, `config.parse` reads the file's own tables, and the golden file is unchanged.

## P3.1 The readers move into `config` · M
- **Acceptance:**
  - `v3._run`, `_cfg`, `_tool` and `_quantity` become `config._read_errand`, `_read_cfg`, `_read_tool` and `_read_quantity`, with `_to`, `_beams`, `_compounds`, `_seed` and `count_name` beside them;
  - each reads one v3 table and returns the values the model is built from, in v3's names, not v2 tables:
    - `_read_cfg(name, table, where) -> dict[str, dict]` keeps the family expansion: an `events` list gives `<name>_<count>` configurations, folder `<folder>_<count>`, each marked with its family name in a returned field, not a private key;
  - their error texts and `where`s are kept as they are, because they already name v3's keys;
  - `translate` is still the caller in this step. It calls the moved readers and maps their output into v2 tables, so the step is a move and nothing else.
- **Files:** `framework/runner/v3.py`, `framework/runner/config.py`, `tests/runner/test_v3.py`.
- **Check:** the round's identity checks; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_v3.py tests/runner/test_config.py`, then the fast suite.
- **Seam:** `test_v3.py`'s translation tests, re-pointed at the readers. An `events = [1000, 2000]` configuration gives two, named `<name>_1k` and `<name>_2k`.
- **Blocked by:** P2.3.
- **Log:** done with P3.2 in cb03a1f (one step, a deviation: the move and the new parse together, since the readers' output in the model's names is what parse reads). The readers return each table checked and in v3's names; translate was never kept as their caller.

## P3.2 `parse` builds the model from the readers · M
- **Acceptance:**
  - `config.parse` takes v3's tables (`file`, `errand`, `cfgs`, `tools`, `quantities`, `plot`, `stats`, `ranking`, `report`, `cluster`, `heimdall`) and builds the model through the P3.1 readers. Nothing builds a v2 table;
  - the private marks go: `v3.MARK`, `FAMILY`, `KEEP` and `SILENT`, and `config._marks`. A tool's `keep`, a quantity's `silent` and a configuration's family are fields the readers return;
  - `config._over` (the layering of imports and presets) merges v3's tables key by key, as its v3 branch does today, and its v2 branch is deleted.
- **Files:** `framework/runner/config.py`, `framework/runner/v3.py` (the marks), with their tests.
- **Check:**
  - `grep -n "v3\.MARK\|v3\.FAMILY\|v3\.KEEP\|v3\.SILENT\|_marks" framework/runner/` prints nothing;
  - the round's identity checks;
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_layers.py tests/runner/test_sweeps.py tests/runner/test_v3.py`.
- **Seam:** the golden test over every fixture config.
- **Blocked by:** P3.1.
- **Log:** done (cb03a1f). parse checks each table by `schema.keys("v3.<table>")`, a view over v3_entries P4 folds away; the marks and _marks are gone; _over merges tools and quantities key by key, cfgs whole, [errand] keys one by one. Tests: helpers.parse and parse_at read raw() through as_file; as_file now merges a key and a target into one `to`. A v2-only case gone: a styles list of the wrong length (v3 has a style per row). Messages that became v3's here, ahead of P5: unknown table, the seed's, `[file.vars]`, `[cfgs.<k>]` in folder clashes, hints from v3's keys. Fast suite 2784 passed.

## P3.3 `raw` and `origins` speak v3 · S
- **Acceptance:**
  - `Errand.raw` holds v3's tables after imports, vars and `-D`. Each reader of `raw` that P1.1 listed reads v3's shape;
  - `origins` (what `run --show-config` prints, "where each came from") names v3 key paths: `cfgs.<name>.vary`, not `errand.cfgs.<name>.sweeps`.
- **Files:** `framework/runner/config.py`, and each reader of `errand.raw` and `origins` (P1.1's list), with their tests.
- **Check:**
  - `grep -n "v3\.\|errand\.cfgs\|\"config\"\]\|\[\"prelim\"\]" framework/runner/config.py` prints nothing;
  - the round's identity checks;
  - the fast suite;
  - then the slow suite alone (`taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`), because the integration gates plan real chains.
- **Seam:** `run --show-config` on `Demo/jets` in the fixture names only v3 paths (a test on its output).
- **Blocked by:** P3.2.
- **Log:** done (cb03a1f, a1cd417). raw is the file's tables; show_config reads v3 names and places (origins are v3's); a seam on Demo/jets. The check's grep still finds `"v3.<table>"` view names in config.py: P4.1 renames them.

## P3.4 Dotted keys, then `v3.py` goes · S
- **Acceptance:**
  - a dotted key (`-D`, an import's `only` and `drop`, `[file.vars]`) is resolved on v3's tables directly: `cfgs.pdf.vary`, `errand.events`, `file.vars.x`. `v3.v2_path` and the `own_names` branches (`config.py`, around `_imports` and `with_vars`) are deleted;
  - `framework/runner/v3.py` is deleted, and its rank is removed from `RANKS`;
  - `tests/runner/test_v3.py` becomes `tests/runner/test_errand_file.py`. It loses the tests of the translation's v2 output and keeps the tests of the readers;
  - `grep -rn "v2\b" framework/runner/*.py` lists no reader of a v2 form. Each hit is read and is either gone or about something else (a version, a Python name), written to the log.
- **Files:** `framework/runner/config.py`, `framework/runner/__init__.py`, `framework/runner/v3.py` (deleted), `tests/runner/test_v3.py` (renamed), and each importer of `v3` (`grep -rln "v3" framework/runner/ tests/`).
- **Check:** `test -e framework/runner/v3.py` fails; `grep -rn "from .v3\|import v3\|runner.v3" framework/ tests/` prints nothing; the round's identity checks; the fast suite.
- **Seam:** `-D cfgs.default.vary.x=1,2` on a scratch v3 file plans two points, and `-D errand.event_count=5` is refused with the nearest key, `errand.events`.
- **Blocked by:** P3.3.
- **Log:** done (756db8c). v3.py deleted, its rank gone; test_v3 is test_errand_file; test_docs uses config.is_errand_file. home_of in a v3 view names the file's tables. Seam: -D cfgs.pdf.vary=[] plans one point, -D errand.event_count=5 is unknown with events in the hint. Stable pages: runner.md's rows, data-model.md's fields, errand-file.md's code line. Fast suite 2786 passed.
