# P2: a full disk said, a floor kept, writes whole (I-198, I-199)

Live doc: `docs/live/disk.md` (`affects: live-runs, outputs`, `issues: I-198, I-199`). It holds:
- ENOSPC as one line;
- `[disk] free_gb`;
- the atomic writes and the stamp's order.

Its notes are V442 (ENOSPC said, not traced), V443 (the floor) and V444 (a set's stamp out first, in last).

## P2.1 ENOSPC is one line (S)
- **Acceptance:**
  - `cli._main` catches an `OSError` whose `errno` is `ENOSPC` or `EDQUOT`;
  - it prints a `HeimdallError`'s render: "no space left on the device: could not write <filename>", `where` the filename's folder, and a hint with its filesystem's free bytes (`shutil.disk_usage`, shown in GB) and "clear space and run again";
  - it exits 2. Any other `OSError` is raised as before.
  - A worker's `_main` is the same, so its log gets the one line.
- **Files:** `framework/runner/cli.py`; `tests/runner/test_cli_errors.py` (new, or the nearest file that tests `_main`'s errors).
- **Check:** `python -m pytest -q tests/runner/test_cli_errors.py`.
- **Seam:** `cli._main`, with a handler patched to raise `OSError(errno.ENOSPC, "No space left on device", "/x/.drawing.lock")`. Assert stderr has one `heimdall:` line, no `Traceback`, and exit 2. Before the change it raises.
- **Blocked by:** P0.
- **Log:**
  - 2026-11-29, `eee3634`: `cli.full_disk`; on the old code the three ENOSPC/EDQUOT tests failed (the OSError raised out of `_main`). Check: 4 passed.

## P2.2 The free-space floor (M)
- **Acceptance:**
  - `paths.disk_settings()` reads `machine.toml`'s `[disk]` over `DISK_DEFAULTS = {"free_gb": 1}`, as `watch_settings` does. `free_gb` is a number ≥ 0, `0` meaning off. An unknown key or a bad value is refused naming the file.
  - `paths.check_free(folders, what)` raises a `HeimdallError` naming each folder's filesystem that has less than the floor: its free GB, the floor, and the hint "clear space, or lower [disk] free_gb in machine.toml". A folder not yet made is measured at its nearest existing parent.
  - It is called by `heimdall run` before the configuration is committed (`session.run_command`'s path, before `configure.commit`), for the work dir's records and results roots and the registry.
  - It is called by `plot_configured` (`cli_plot.py`) before the drawing lock, for the results root.
  - It is not called under `--plan`.
  - `recipes/machine.template.toml` gains the commented `[disk]` table.
- **Files:** `framework/runner/paths.py`, `session.py` (or `configure.py`, wherever the commit is reached first), `cli_plot.py`, `recipes/machine.template.toml`; `tests/runner/test_paths.py`.
- **Check:** `python -m pytest -q tests/runner/test_paths.py tests/runner/test_flags.py`.
- **Seam:**
  - `paths.check_free` with `shutil.disk_usage` patched (it returns a `usage` named tuple: the real type);
  - one CLI test that `run` and `plot` refuse below the floor with nothing written;
  - `free_gb = 0` passes.
- **Blocked by:** P0.
- **Log:**
  - 2026-11-29, `df0723b`, `0277753`: `paths.disk_settings`, `check_free` (each filesystem once, by `st_dev`), called first in `configure.commit` (every run path: attached, queued, swept, detached, cluster) and in `cmd_plot`, `cmd_stats` before any drawing or measuring, here or in a job (not only `plot_configured`: Implementation_Notes). The CLI test (`test_snapshot.py`, a floor of 1e9 GB patched in, since the tests' machine.toml is the real one's) failed on the old code: the run ran. Check: 88 passed. The fast suite then found `recipes/build_stack.py`'s `MACHINE_TABLES` refusing an unknown `[disk]` (`test_the_templates_examples_…`): `disk` added, `0277753`.

## P2.3 Writes whole; a set's stamp out first, in last (M)
- **Acceptance:**
  - `plotdoc.write_across`, `stats/table.py`'s csv and `statistics.json`, `cluster.py`'s scripts, and `measure.py`'s stamp are each written through `record.write_atomic`, or the module's own `.partial`-then-rename, as `plotdoc`'s other writers are.
  - `measure` removes a set's `inputs.sha256` before it writes that set's files, and writes it last, as now.
- **Files:** `framework/runner/plotdoc.py`, `framework/stats/table.py`, `framework/runner/cluster.py`, `framework/runner/measure.py`; their tests.
- **Check:** `python -m pytest -q tests/runner/test_plot.py tests/runner/test_cluster.py` `tests/runner/test_stages.py tests/runner/test_statstable.py`, then `tests/integration/test_plot_stage.py -k 'unchanged or restat or kept'` (where a set's stamp is tested).
- **Seam:**
  - a test that kills nothing but patches the csv's writer to raise after the sidecar is written;
  - then the next drawing measures the set again, where before it said "unchanged: kept". It fails on the old code.
  - Each other writer: a test that `os.replace` is called (or that no `.partial` remains), not a mock of the file system.
- **Blocked by:** P0.
- **Log:**
  - 2026-11-29, `69ba9c4`: found, `plot._clear` already removes a set's folder, its stamp with it, before measuring, so the torn pair is kept on the old code only where `_clear` leaves the folder (a link, or outside results/). The seam test links the set's folder, patches `statstable.write_statistics` to raise once the pair is written, and `--restat`s: on the old code the stale stamp stayed (`assert not True`). Each other writer's test (`Path.replace` recorded for the pair; the across document, the cluster scripts and the stamp read from their source) failed on the old code. Check: 316 passed; integration `-k 'unchanged or restat or kept or torn'` 2 passed; the fast runner suite 2938 passed, 11 skipped, its one failure (`MACHINE_TABLES`) fixed in `0277753`.
