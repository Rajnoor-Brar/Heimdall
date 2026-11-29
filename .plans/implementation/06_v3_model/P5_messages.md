# P5: the messages name the file's keys

Verified when every error and hint the loader and the planner raise names a key path that exists in v3's schema, and a test proves it over the fixture.

## P5.1 The sweep of `where` and hints · S
- **Acceptance:**
  - every `where=` and `hint=` string, and each f-string that builds one, in `config.py`, `tools.py`, `sweep.py`, `quantities.py`, `cards.py`, `record.py`, `plotdoc.py` and `session.py` names v3's paths, as `[cfgs.<name>].vary` and `[errand].events`. None names `[errand.cfgs.…]`, `event_count`, `sweeps`, `static`, `[prelim]`, `seed_type`, `manual_seed`, `baseconfig`, `output_file` or `[config]`;
  - the candidates come from `grep -rnE "errand\.cfgs|event_count|sweeps|\bstatic\b|\[prelim\]|seed_type|manual_seed|baseconfig|output_file|\[config\]" framework/runner/*.py`. Each hit is read: a message is rewritten, and an internal name (a `PointPlan` field, an identity literal) is left, with the reason in the log;
  - a key path in a message is built from one helper, `config.key_path(table, name=None, key=None) -> str`, giving `[cfgs.pdf].vary`, `[tools.rivet].card` or `[errand].events`, so the shape is written once.
- **Files:** those modules, and their tests where a test asserts a message's text.
- **Check:** `grep -rnE "errand\.cfgs|event_count|\bsweeps\b|seed_type|manual_seed|baseconfig|output_file" framework/runner/*.py` lists only internal names, each one in the log's list; the fast suite.
- **Seam:** a new test, `tests/runner/test_messages_v3.py`. For a table of bad scratch v3 files (one wrong value under each of `[errand]`, `[cfgs.x]`, `[tools.x]`, `[quantities.x]` and `[file]`), the `HeimdallError`'s `where` names a path whose table and key are in `run.toml` (read through `schema`), and its text holds no name from the list above.
- **Blocked by:** P4.2.
- **Log:** done (021c7e8). Deviation: the helper is `schema.key_path`, not `config.key_path`: sweep and quantities share config's rank and config imports them, so they cannot import it; schema is rank 0. The card's path root `"baseconfig"` (paths.ROOTS, BESIDE, run.toml's `path`) is now `"card"`, and the shipped tool plugins' wheres say `[tools.<tag>].card`. Left, internal: `PointPlan.seed_type`/`manual_seed` (a PointPlan field, never renamed), `serials.STORED` and the baseline's `seed_type`/`manual_seed` (stored Runs), record's `"seeds"`, a tool folder's `[outputs] event_count` (tool.toml's contract key), `doc:sweeps` (a page id), `config.V2_TOOL_KEYS` and `house.OLD_TABLES` (they name the old keys to refuse them), `Errand.prelim` (the points' interfaces, internal) and record's state "[prelim] failed" (the stage, beside prelim.log). Fast suite 2797 passed.
