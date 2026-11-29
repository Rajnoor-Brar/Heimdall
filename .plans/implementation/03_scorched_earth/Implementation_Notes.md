# Round 03: implementation notes

## P1.1: the seam is the built scratch work, not the plain fixture
2026-11-25. The plain `tests/fixtures/work` copy has no builds, so 8 of its 11 errand files could not be planned (an exe not built, a Rivet analysis with no `.info`), and the comparison would have proved little. The seam copies `forge/scratch/work`, the fixture as the test sessions build it. Where: P1.1's log.

## P1.1: the unseeded fixture is not free of changes
2026-11-25. The plan expected no diff with no seed. migrate's old-name rules (`names_changes`) rewrite 12 of the fixture's comment lines (`hep run` → `heimdall run`). Every identity is equal. The fixture is left as it is: no test needs a change to it.

## P1.1: an errand file that cannot be read is listed, not fatal
2026-11-25. `migrate.plan` stops at the first file it cannot load. Import fragments (vars given by their importers), files whose assignment does not match their folder, and files older than migrate's forms are unreadable today too. The script plans one file at a time. A file it cannot convert is listed as `not converted`, and a file unread before is listed and not compared. A file unread before that reads after is listed as `readable after only`, with its point count. Only a key read both before and after can differ. Where: the report, the work dirs' sections.

## P1.1: the tables compared are config.renamed's, not plotdoc.load's
2026-11-25. `plotdoc.load` also reads each member's record (its `.complete`), which the mirror does not copy. A document's `plot`, `stats` and `ranking` tables are what `load` takes from `renamed`, so the script compares those: lenient before, refusing old names after.

## P1.1: --verify's tampered value is `events`, not a vary's first value
2026-11-25. The seeded file's only vary names a quantity, not values; `events` 10 → 11 changes every one of its points' identities, which is the same proof.

## P1.1: three work dirs, not two
2026-11-25. `workdirs.toml` lists three. The report and these files call them work dirs 1–3, in its order (the index's assumption 1, widened).

## P2.1: an old table's hint may be a closeness guess
2026-11-27. The plan said `did_you_mean` is empty for `[static]`; difflib finds `stats`, so the hint is `did you mean 'stats'?`. That is the unknown-table rule, not a rename, so it stands; the test asserts that no message names v2 or `fixed`.

## P2.2: the fixtures were not all v3; about 90 tests wrote v2 files
2026-11-27. The plan said dropping v2 moved no fixture. The fixture configs are v3, but the tests that build a file from `helpers.raw()` wrote it with `tomli_w.dumps`, as v2. They now write `helpers.file_text(data)`: `as_file` turns the model dict into the v3 file that reads to it (`[file]`, `[cfgs]`, `chain`, `vary`, `uses`, `points`, `fixed`, `to`; prelim's interfaces left out, its commands `[errand]`'s), and marks a file of v3 tables with `[file]`. It goes when round 06 makes the model v3. Inline v2 texts (test_cluster, test_pause, test_context, test_tool_path, test_lifecycle, test_layers_of_a_study, test_plot_stage) are v3 text.

## P2.2: Run folders are numbered now in the tests
2026-11-27. A v3 configuration without a serial writes `NN_<folder>`: tests that named `<E>/<label>` name `01_<label>` (test_run_tags, test_pause; test_cluster sets `serial = 1`, see Implementation_Issues).

## P2.2: tests deleted as v2-only
2026-11-27. `test_c6_a_fifo_across_groups_is_refused` (only an explicit `[prelim]` could say one), `test_a_configurations_prelim_replaces_the_files_whole` (the same), the compare-folder half of `test_a_reserved_name_is_refused` with the check itself (`_own_folders`: a numbered folder is never `compare`), and six test_migrate tests whose migrated text is v2 and no longer loads (P5.1 deletes the file).

## P2.2: two messages leaked v3's marker; `only` named v2 paths
2026-11-27. A preset with `[errand]` was refused as holding `[_v3]`, and `only`'s hint listed `_v3` among the sections: both now leave the marker out. `only = ["cfgs.tow"]` was refused as `'errand.cfgs.tow'`; the refusal names what the file wrote. The other v2 names in messages (`[config]`, `[errand.cfgs.<name>]`) are round 06 P5's.

## P2.2: test_runs' --jobs test ignores SIGUSR2 itself
2026-11-27. It passed only after an earlier test had installed the handler; alone it was killed. The test ignores the signal around `cli.main` and restores it.

## P2.2: `serial_auto` is now `serial is None`
2026-11-27. Every `not serial_auto` branch with no serial is dead (`config.py`'s folder line, `serials.py`, `cli.py`, `house.py`, `results.py`, `plotdoc.py`). They are left for round 06's model, which drops the field.

- P4 (2026-11-27): `Configuration.swept` (config.py) is always true since `swept` became an unknown key; `runs(None)`'s filter and `parse`'s "names none" check read it. Round 06 deletes it with the v2 model.
