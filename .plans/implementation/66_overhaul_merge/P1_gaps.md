# Round 66 · P1 · What the switch left refused

Round 65's inventory (V696) refused these naming I-297 or I-296; a study uses them daily. Each is carried with its old tests' cases (from `heimdall-2-final`: `tests/runner/test_cli*.py`, `test_run_phases.py`, `test_sync.py`, the sweep's tests), and the inventory says `carried`.

### P1a · `run --keep`, `--restat`, `--redraw` (S)

- **Acceptance:**
  - The flags (and their `[heimdall]`/`[heimdall.run]` preferences: `keep`) reach the late stages: the initiator writes them into `work.db`'s run meta, and `heimdall stage stats|plot` read them as `u-res stats --restat` and `plot --redraw` do; `--keep` keeps what today's keeps (its old tests' cases say what).
  - The inventory's three entries say `carried`; `refuse_inventoried` no longer names I-297 for them.
- **Check:** `$T tests/core/cli/test_run.py tests/core/cli/test_inventory.py tests/core/cli/test_stage.py`.
- **Files:** `framework/core/cli/run.py`, `core/execution/initiator.py`, `core/cli/stage.py`, `core/cli/INVENTORY.toml`, tests.
- **Seam:** a launch's `work.db` meta; the stage subprocess.
- **Blocked by:** P0.
- **Log:**
  - 2026-12-22: done. New metadata/stage/parser regressions RED **3 failed**; the first GREEN focus exposed comma-separated keep words not flattened, corrected at both request adapters. Final focused acceptance including inherited flags, one-CLI, keep cases and golden **106 passed / 7.58s**. `run_options` in published meta carries effective keep words and late flags; worker replan restores keep words, stats/plot read force/redraw. Inventory carried. No full-suite repetition for these local fixes; phase gate remains after P1c.

### P1b · `sweep_runs` (M) · Q2 a

- **Acceptance:**
  - `heimdall run <A>/<E>` with `[errand].sweep_runs` (a list, or `true` for every swept configuration in file order, as `docs/stable/guide/sweeps.md` says) checks every configuration first (one bad starts nothing; `--points` refused, as today), then:
    - Slurm: every configuration's launch made (its `records/<AER>/`), its overseer job submitted with `--dependency=afterany:<the last's job>`; one line a configuration naming its job.
    - direct: each launched when the last ends; in the foreground by `run` itself; with `--detach`, by one detached chain process (`heimdall staff chain <A>/<E> --attempt …`, hidden), whose pid is in each Run's `attempts.jsonl` `begin` line.
  - A configuration failing does not stop the next (today's queue went on); the summary names each Run's verdict.
  - `runs` lists the chain's Runs as separate Runs; `runs -s` on the chain's next Run before it starts cancels it (Slurm: `scancel`; direct: the chain skips it), said.
- **Check:** `$T tests/core/cli/test_sweep_runs.py`; `$T -m slow tests/integration/test_sweep_runs_emulated.py` (the emulated Slurm, two configurations of the Demo).
- **Files:** `framework/core/cli/run.py`, `core/execution/slurm.py` (the dependency), a chain module in `core/execution/`, tests.
- **Seam:** the emulated Slurm's dependency (`tests/fake_slurm.py` learns `afterany`); a direct chain on two tiny configurations.
- **Blocked by:** P1a.
- **Log:**
  - 2026-12-22: done, `fd77a472`. Direct regressions RED 3 failed/1 passed; direct GREEN 4 passed. Every configuration preflighted before a staff starts; foreground chain and one detached hidden staff process, begin-line pid, failed-first continuation and queued direct stop covered. Emulator afterany RED on option parsing, then corrected to honour CLI dependency options and wait for ended predecessors. The first combined focus had a test-only wrong state-folder read (27 passed, 1 failed); corrected to `install()`'s returned `FAKE_SLURM`, failed scratch retained, owned-process guard zero. Pending Slurm stop RED on missing cancellation, implemented by cancelling pending jobs before any overseer and closing their attempt. Final focused acceptance with initiator/readers/golden **50 passed / 33.64s**. Named slow two-Demo check **1 passed / 14.60s**, no skips, 2,000 events per configuration. Import contracts **3 kept / 0 broken**, 285 files.

### P1c · `heimdall stage sync` (S) · I-296

- **Acceptance:**
  - Today's sync job (`[slurm] sync`, `[slurm.sync_job]`, `rsync --copy-links`, V583's line) is the `sync` stage: a run-level task after the late stages on a Slurm Run with `sync` set, placed as its own job (`[slurm.sync_job]`'s resources), round 64's A23.
  - Its old tests' cases (`test_sync.py` at `heimdall-2-final`) pass, the rsync's argv equal to today's.
- **Check:** `$T tests/core/cli/test_stage.py tests/core/tools/test_graph.py`; the emulated Slurm's sync case.
- **Files:** `framework/core/cli/stage.py`, `core/tools/graph.py`, `core/execution/slurm.py`, tests.
- **Seam:** the stage subprocess; the graph.
- **Blocked by:** P1b.
- **Log:**
  - 2026-12-22: focused implementation acceptance **130 passed / 3.65s** (stage, actual local rsync, retries, graph, workdb and overseer). RED proved missing stage, wrong sync-job resources, success-only dependencies and sync affecting verdict. Two initially malformed synthetic-row assertions were corrected before the semantic RED; no product fix from those setup errors. Emulated Slurm sync produced the actual delivered tree and done sync task on its own job, but its first assertion also matched the input config's filename; exact marker lookup corrected. Named slow final **1 passed / 3.56s**. Per-client outcomes and old rsync flags preserved. Remote discovery limitation filed in Implementation_Issues rather than expanding the transfer contract during this step. Entry/golden and phase suites next.

**Phase end:** the fast suite; the slow suite once, alone; `lint-imports`; golden.

- 2026-12-22: full root fast followed by full root slow started detached at `49fe9ce1`, each alone/light/capped; launcher PID 2969880. Logs `/tmp/heimdall-r66-p1-{fast,slow,gates}.log`, exit files alongside. No repeat cycle planned; preserve failures and record findings. Imports 3 kept/0 broken; golden included in the 15-check entry gate. Code stays at this commit until the phase gates finish.
