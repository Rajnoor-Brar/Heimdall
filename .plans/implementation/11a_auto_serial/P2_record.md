# Phase 2 · The key and the Run's own record

### Step 2.1 · `serial` as an integer or `{auto_mode}` (S)
- **Acceptance:** R2. Both forms load; `[cfgs.<name>] serial` overrides `[errand] serial`, either form; a bad mode is refused listing the two; a table in a v2 file is refused; the reference regenerated.
- **Files:** `framework/schema/run.toml` (`:130-134`), `framework/runner/config.py` (`Configuration` `:108-112`, `:1431-1432`), `docs/reference/` (generated), `docs/live/auto-serial.md`; `tests/runner/test_config.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_config.py -k serial`
- **Blocked by:** 0.1.

### Step 2.2 · `record.write_given`: `config/` before any point (M) ⏸
- **Acceptance:** R3–R6. A planned run writes `config/baseline.toml`, `<tag>.base.<ext>` and a folder a point before any point runs and before any library link; a point that then fails has its folder; a pooled point's folder is a folder of the Run, not a link; two Runs' `config/` diff by `diff -r` alone; a run of its own snapshot loads and updates `config/` in place (R5); a clashing name is refused (R6); `--plan` writes nothing.
- **Files:** `framework/runner/record.py` (`write_snapshot` `:723`, `write_given`), `framework/runner/cli.py` (the run path: the snapshot before `pool_points`, `:1655-1671`), `docs/live/auto-serial.md`; `tests/runner/test_record.py` (or the file `grep -rln write_snapshot tests` finds), `tests/integration/test_library_share.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_record.py tests/runner/test_identity_golden.py`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_library_share.py`
- **Blocked by:** 1.1.
- **⏸** A2's configuration planned in scratch (`--plan` writes nothing, so a planned-only run into a scratch work dir with `HEIMDALL_*` roots under `forge/scratch/11a/`, no point run: `--points` of none, or the writer called from a script): one point's `point.toml` and its `pythia.cmnd`, their paths in this log.

## Log
- **2.1 done.** R2: `[errand.serial]` and `[configuration.serial]` are `int|table` (the second was `int` too, found by the test: a configuration's table was refused); `config._serial(value, form, where)` gives `(serial, mode)`: an integer as before; a table, its one key `auto_mode`, one of `config.SERIAL_MODES` (`append_last`, `occupy_first`), else refused listing both; another key refused; a table in a v2 file refused. `Configuration.serial_mode = "append_last"`; `serial_auto` is a v3 file with no integer serial (a table or none). `Errand.serial` keeps the integer only. Schema JSON, `reference/keys.md`, `reference/settings/errand.md` regenerated. Tests: `test_config.py::test_serial_is_an_integer_or_a_table_of_its_auto_mode_and_a_configuration_overrides_either`, `::test_a_bad_serial_auto_mode_is_refused_listing_both_and_a_table_in_a_v2_file_is_refused`; on the old code the first fails at the load (`'serial' must be an integer`). Live doc: V323. Check: `test_config.py -k serial` 2 passed; with `test_v3.py` and `test_docs.py`, the 2 baseline failures only.
