# Round 65 · P0 · Round 64's review defects

From round 64's review (its record in `.plans/Notes.md`, the issues I-290, I-291). Each fix comes with its proof as a test that fails first. Names (`T3` …) are [00_Plan § How a step is done](00_Plan.md#how-a-step-is-done)'s.

### P0a · A sharded point's attempts are its merge's (XS)

The defect (I-290): `core/watcher/record.py` `attempts` took every try of a point's `points` and `combine` tasks, so a clean point of two shards read as `3 attempt(s)` in `show AER`, `show AER/point` and `log AER/point`, where `main` says 1.
- **Acceptance:** a point's attempts are its own task's tries (`tasks.shard IS NULL`: an unsharded point's task, a sharded point's merge); `show`'s tries line still counts the shards'. A `test_readers_a` case on a Run of two shards, against `main`'s.
- **Check:** `$T3 tests3/core/cli/test_readers_a.py tests3/core/watcher`.
- **Log:** 2026-12-21 done, `f1ffff21`. `test_a_sharded_point_has_todays_attempts_its_shards_tries_after` failed on the old reader (`3 attempt(s)` against `1 attempt(s)`), passes; 23 passed. `docs/live/overhaul-readers.md` says it.

### P0b · `clean --yes` takes a `.partial` in a point's folder (XS)

The defect (I-291): `core/cli/rec.py:172` counted any target under `records/<A>/<E>/<R>/points/` as a record folder, asked for on a terminal only, so a `.partial` leftover in a point's folder (its `{out}` since G14 a) blocked `clean --yes`.
- **Acceptance:** only a folder or a link under `points/` is asked for; a `.partial` file goes with `--yes`. A test of both in `tests3/utilities/test_records.py`.
- **Check:** `$T3 tests3/utilities tests3/core/cli/test_readers_b.py`.
- **Log:** 2026-12-21 done, `b7bba001`. `test_clean_yes_takes_a_partial_in_a_points_folder_and_still_asks_for_a_record_folder` failed on the old gate (`1 record folders to remove: not deleted`), passes; 45 passed.
