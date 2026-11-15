# 11 · Implementation method

One round. One concern a commit, the test failing first. Tests write only `forge/scratch/`.

### Step 1.1 · `serials.baseline_parts`, `baseline` (M) · closed 1.1
- **Acceptance:** P1's check: a swept value's card change gives one fingerprint; a base card, events or an exe change gives two; `[plot]`, a title or the file's path gives one.
- **Files:** new `framework/runner/serials.py`.
- **Test seam:** `tests/runner/test_serials.py`, from fixture configs copied and edited in scratch.
- **Check:** `pytest tests/runner/test_serials.py -q`
- **Blocked by:** none. **⏸** the parts list of a real config, printed in scratch, shown to the developer.

### Step 2.1 · `serial` as an integer or `{auto_mode}` (S) · closed 2.1
- **Acceptance:** both forms load; a bad mode is refused, listing the two; `[cfgs]` overrides `[errand]`.
- **Files:** `framework/schema/run.toml`; `config.py` (`:108-112`, `:1431-1432`); regenerated `docs/reference/`.
- **Check:** `pytest tests/runner/test_config.py -q -k serial`
- **Blocked by:** S8.

### Step 2.2 · `config/` (baseline, and a folder a point): the Run's own record (M) · closed 2.2
- **Acceptance:** a planned run writes `config/baseline.toml` and a folder a point before any point runs; a failed point has its folder; a pooled point's folder is the Run's, not a link; a run of its own snapshot still loads; two Runs' `config/` folders diff with `diff -r`.
- **Files:** `record.py` (`write_given`; `write_snapshot` writes them in its staging folder), `cli.py` (after `:490`).
- **Test seam:** `tests/runner/test_record.py`; `tests/integration/test_library_share.py` (a pooled point).
- **Check:** `pytest tests/runner/test_record.py tests/integration/test_library_share.py -q`
- **Blocked by:** 1.1, S11. **⏸** one point's file from a real config, in scratch, shown to the developer.

### Step 2.3 · `serials.choose`; S7 (M) · closed 3.1
- **Acceptance:** Functional §2's table, a test a row with real Runs in scratch: a match goes in and each complete point prints today's skip line; no match takes `append_last`'s and `occupy_first`'s numbers; a changed swept value reruns its points in place: a pooled one relinked (the old entry kept in the library), an own one overwritten; the line counts both.
- **Files:** `serials.py`, `cli.py` (`_numbered` removed; `build_plans` at `:483`; the run's start near `:1588`). The tests of `_numbered`, found by grep, are rewritten to the new rule, each change named in the commit.
- **Check:** `pytest tests/runner/test_serials.py tests/runner/test_cli.py -q -k "serial or numbered"`, then the slow suite alone.
- **Blocked by:** 2.1, 2.2, S7.

### Step 2.4 · The question, the flags, removal (M)
- **Acceptance:** Functional §2a: with a TTY (a pty in the test), `o`, `n` and `q` each do what the table says; a pipe without a flag takes a new serial and says so; `--overwrite` and `--new-serial` answer it; `--detach` asks before it detaches; a removed pooled point leaves its library entry and no mention in the Run; a removed own point leaves nothing; a Run changed after the answer is refused by the worker.
- **Files:** `serials.py` (`approve`, `remove_points`), `cli.py` (`cmd_run` at `:930`, the run parser's flags, `queue_run`, `queue_sweep`), `library.py` (`unlink`).
- **Test seam:** `tests/integration/test_detached_runs.py` (a real worker), `tests/integration/test_library_share.py` (removal of a pooled point), `tests/runner/test_serials.py`.
- **Check:** `pytest tests/runner/test_serials.py tests/integration/test_library_share.py -q`, then `tests/integration/test_detached_runs.py` alone.
- **Blocked by:** 2.3; 12's step 2.1 (`configure`). **⏸** the prompt on a real config, in scratch, shown to the developer.

### Step 2.5 · `records upgrade` writes the `config/` records of old Runs (S) · closed 3.2
- **Acceptance:** a fixture Run made with today's code, upgraded, is matched by a run of its config; a point with no identity left is counted.
- **Files:** `cli.py` (`records upgrade`), `record.py`.
- **Check:** `pytest tests/runner/test_records_upgrade.py -q` (or the file the grep of `upgrade` finds)
- **Blocked by:** 2.2, S12.

### Step 3.1 · Readers and `--why` (S)
- **Acceptance:** `plot`, `rank`, a compare sibling and `results.load` take the matching Run, else this file's last with the line; `results.load` of a no-serial configuration returns its points (finding #3's probe as a test); `--why` names the nearest Run's differing parts; `heimdall diff` compares a failed point from the Run's `config/`.
- **Files:** `cli.py` (`:2082`), `plotdoc.py` (`:94`), `results.py`, `diffcmd.py`, and each caller the grep finds, named in the commit.
- **Check:** `pytest tests/runner/test_results.py tests/runner/test_serials.py tests/integration/test_plot_stage.py -q`
- **Blocked by:** 2.3, S1, S2.

### Step 4.1 · `clean` (XS)
- **Acceptance:** an older serial of a planned label keeps its `logs/`; another label's are removed as today.
- **Files:** `house.py` (`:1164-1169`).
- **Check:** `pytest tests/runner -q -k clean`
- **Blocked by:** S5.
