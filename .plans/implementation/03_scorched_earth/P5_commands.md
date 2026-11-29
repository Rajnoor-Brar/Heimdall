# P5: the commands that only move or refuse

Verified when `heimdall --help` lists none of `migrate`, `records`, `score`, `deck` and `stats`, `setup` has no `--project`, and `framework/runner/migrate.py` is deleted.

## P5.1 `migrate` and `migrate.py` · M
- **Acceptance:**
  - deleted:
    - the `migrate` subparser;
    - `cmd_migrate`, `migrate_names`, `migrate_plot_docs`, `_record_config`, `migrate_snapshot` and `migrate_layout` (`cli.py:3463-3716`);
    - `framework/runner/migrate.py` (`git rm`);
    - `"migrate": 5` in `RANKS` (`runner/__init__.py`);
    - `tests/runner/test_migrate.py` (`git rm`);
  - each other test that imports `migrate`:
    - drops the import and the assertions it made with it;
    - or, where a migrated text was the fixture (`test_v3.py:257`), drops the whole test, with the reason in the commit;
  - `record.py:983`'s hint becomes the decision log's (`run it again: heimdall run <A>/<E> <configuration>`);
  - `complete.py`'s `migrate` rows (`:39`, `:43`, `:66`) are deleted;
  - `docs.py:227-231` (the generated "v2 names" section) is deleted, and the generated pages regenerated.
- **Files:** `framework/runner/cli.py`, `framework/runner/migrate.py`, `framework/runner/__init__.py`, `framework/runner/record.py`, `framework/runner/complete.py`, `framework/runner/docs.py`, `docs/reference/` (regenerated), and every test of `grep -rln "migrate" tests/runner/`: `test_migrate.py`, `test_plan.py`, `test_context.py`, `test_snapshot.py`, `test_ranking_settings.py`, `test_config.py`, `test_v3.py`, `test_complete.py`, `test_layers.py`, `test_report.py`, `test_plot.py`, `test_lifecycle.py`, `test_runs.py`. The text "migrate" in `tests/fixtures/work/README.md` is rewritten.
- **Check:** `test -e framework/runner/migrate.py || echo gone` prints `gone`; `grep -rn "migrate" framework/runner/*.py tests/runner/*.py` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`.
- **Seam:** the fast suite, plus `parser().parse_args(["migrate"])` raising `SystemExit` (argparse's unknown command).
- **Blocked by:** P4.2.
- **Log:**
  - 2026-11-28: done together with P5.2, since `cmd_records` called `migrate.format_files`, `upgrade_file` and the layout moves. Deleted: the `migrate` and `records` subparsers and dispatch, `cmd_migrate`, `migrate_names`, `migrate_plot_docs`, `migrate_snapshot`, `migrate_layout`, `cmd_records`, `given_upgrades`, `upgrade_given`; `migrate.py`, `test_migrate.py` and the generated `reference/legacy.md` (`docs.legacy_page`; the v2-names section was the whole page) by `git rm`; `"migrate": 5` in RANKS; complete.py's `migrate` and `records` rows. Deviation: `_record_config` is kept, snapshot only, because `heimdall plot <A>/<E>/<R>` writes a missing plot document through it, and that path always has a snapshot (`cli.opened` reads one). Its no-snapshot branch is gone. `record.py`'s no-snapshot hint is P4.1's (`run its errand file again: the Run it makes keeps one`), not the plan's wording. Tests: test_snapshot writes documents with a `documented(p)` helper (`cli.write_documents`), not `migrate_plot_docs`; migrate's own tests in test_snapshot, test_lifecycle (3), test_v3 (3: `v3_text` was the fixture) and test_complete deleted. Stable pages: housekeeping, runner, run-flow, plot-backends, provenance.


## P5.2 `records`, `plotdoc.upgrade` · S
- **Acceptance:** deleted:
  - the `records` subparser (`cli.py:232`), `cmd_records`, `given_upgrades` and `upgrade_given` (`:3355-3428`);
  - `plotdoc.upgrade` and `needs_upgrade` (`plotdoc.py:341` and its helper), and every call of them;
  - `serials.py:142`'s hint, which becomes `"its records have no format: run it again"`.

  A record file without its `format` key is refused where it is read today with a missing format, with no `records upgrade` hint.
- **Files:** `framework/runner/cli.py`, `framework/runner/plotdoc.py`, `framework/runner/serials.py`, `tests/runner/test_provenance.py`, `tests/runner/test_serials.py`, `tests/runner/test_plot.py` (`grep -rln "upgrade\|records upgrade" tests/runner/`).
- **Check:** `grep -rn "records upgrade\|def upgrade\|needs_upgrade" framework/runner/` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_serials.py tests/runner/test_provenance.py tests/runner/test_plot.py`.
- **Seam:** a scratch plot document written in the parallel-list form (the case `plotdoc.upgrade` rewrote) is refused by `plotdoc.load` as an unknown key, naming the key.
- **Blocked by:** P5.1.
- **Log:**
  - 2026-11-28: `plotdoc.upgrade` and `needs_upgrade` deleted; `_quantity_of` refuses any key of a document's quantity but `points`, `exclude`, `silent` (`QUANTITY_KEYS`), so the parallel lists are unknown keys; `_tags` reads points alone. `serials`' hint is `run it again`. A record with no `format` is refused by `record.check_format` (`this record has no format: it was made before records had one`, hint `run it again`). Before that, the work dirs' record files were counted read only: every one has a format (1 or 2). `_provenance_events` no longer checks an empty dict when a point has no provenance. The sweep found `plotdoc.from_manifest` (the no-snapshot writer) and `_config_name` unreferenced: deleted. Tests: hand-written documents in test_across, test_derived_axes, test_plot, test_report, test_report_build and test_rank_cli say `format`; test_why's no-format case is refused; the parallel-list test is the seam (`unknown key 'values'`, where `[quantities.pdf]`).


## P5.3 The stubs and `setup --project` · XS
- **Acceptance:**
  - deleted: the `stats`, `score` and `deck` subparsers (`cli.py:136-140` and their neighbours), and `cmd_stats_retired`, `cmd_score_retired` and `cmd_deck` (`:2500-2512`, `:2155`);
  - `complete.py:28`'s list of retired stubs is deleted;
  - `setup`'s `--project` (`old_project`) and its refusal (`cli.py:4219-4221`) are deleted;
  - `heimdall --help` lists no command whose help says "retired";
  - `cmd_stats` (`cli.py:2478`, the function `plot --stats-only` calls) stays, because round 04 makes it the `stats` stage.
- **Files:** `framework/runner/cli.py`, `framework/runner/complete.py`, `docs/reference/commands.md` (regenerated), `tests/runner/test_one_cli.py`, `tests/runner/test_complete.py`, `tests/runner/test_setup.py` (`grep -rln "retired\|score\b\|deck\|--project" tests/runner/`).
- **Check:** `framework/bin/run --help | grep -ci retired` prints `0`; `grep -n "def cmd_deck\|_retired" framework/runner/cli.py` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_one_cli.py tests/runner/test_complete.py tests/runner/test_setup.py tests/runner/test_docs.py`.
- **Seam:** a test that parses `["score"]`, `["deck"]`, `["stats"]` and `["setup", "x", "--project", "p"]` and finds each refused by argparse.
- **Blocked by:** P5.2.
- **Log:**
  - 2026-11-28: the `stats`, `score` and `deck` subparsers, dispatch and `cmd_stats_retired`, `cmd_score_retired`, `cmd_deck` deleted; complete.py's `RETIRED` and `old_project` row; setup's `--project` and its refusal. `cmd_stats` stays. Seam: `test_the_retired_commands_and_project_are_argparses_unknowns` (test_setup). Tests of the stubs deleted (test_one_cli, test_rank_cli's half). plots-statistics' "`heimdall stats` is retired" sentence removed.
