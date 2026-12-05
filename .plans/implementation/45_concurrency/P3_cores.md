# P3 · K3 and `core_weight`

**P3.1 K3: the cores this process may use** (S).
- `site.usable_cores()` returns `len(os.sched_getaffinity(0))`, else `os.cpu_count()`, at least 1. `draw/pool.py:57-59` calls it.
- It replaces `os.cpu_count()` at:
  - `execute.py:216`;
  - `session_plan.py:228`, `:236`, `:238` (the note says "of N usable cores");
  - `cli_runs.py:646-647`;
  - `cli.py:324`. On a login node it is `min(usable, login_cores)`; elsewhere usable.
- `threads = 0` stays `os.cpu_count()` (G2). `--plan` adds a note when a configuration has `threads = 0` and usable < `os.cpu_count()`: "threads = 0 is this machine's N cores; this process may use M (taskset)".
- Acceptance: the audit's closer. With `os.cpu_count` patched to 24 and the affinity to 2, `auto_parallelism`, `utils build`'s `-j` and the note all count 2. `threads = 0` resolves to 24, and the note says so.
- Check: `python -m pytest -q tests/runner/test_parallel.py tests/runner/test_site.py`.
- Files: `framework/runner/site.py`, `execute.py`, `session_plan.py`, `cli_runs.py`, `cli.py`, `framework/draw/pool.py`; the tests.
- Seam: the functions, with `os.sched_getaffinity` and `os.cpu_count` patched.
- Blocked by: —.
- Log:

**P3.2 `core_weight`: the key** (S).
- **Schema:** `[tool] core_weight` in a tool folder's `tool.toml` (the folder checker's keys, read where `produces_events` is read: `tools_folders.py`); and `[tool.core_weight]` on a chain table (`schema/run.toml`, beside `[tool.cores]` at `:667`, mind the other session's hunks). A float, ≥ 0, default 1. Doc: "the share of its per-instance cores a tool keeps busy, for scheduling only; never in an identity".
- **Shipped:** `rivet/tool.toml` 0.5, `yd2rt/tool.toml` 0.25, `merge/tool.toml` 0.25, each with a comment: "it waits on its producer most of the time".
- **Read:** a step's weight is its table's, else its folder's, else 1.
- Acceptance:
  - a table's weight wins over its folder's;
  - a negative weight is refused naming the table;
  - **the golden identity file is unchanged:** `python -m pytest -q tests/runner/test_identity_golden.py`. If it would change, stop (§ Stop rule).
- Check: the above, and `python -m pytest -q tests/runner/test_house.py`.
- Files: `framework/schema/run.toml` (and the generated `run.schema.json`), `framework/runner/config_model.py` (`Tool.core_weight`), the three `tool.toml`s, the folder checker.
- Seam: an errand file through `config.load`.
- Blocked by: —.
- Log:

**P3.3 `core_weight`: the counting** (M).
- `cores_parts` (`execute.py:183`) gives, per table of the busiest group: its instances (its copies' steps, counted by table), the per-instance count and why (as today), and its weight.
- `demand(plan, P)` = Σ over those tables of ⌈P × instances × count × weight⌉. `cores(plan)` = `demand(plan, 1)`, at least 1.
- `auto_parallelism` = the largest P ≥ 1 with max over the plans of `demand(plan, P)` ≤ `usable_cores()`.
- `session_plan`'s note and warning use `demand(plan, parallelism)` of the costliest plan.
- `cluster.cpus` uses `cores(busiest)`. Its line lists each table as `rivet ⌈1 × 1 × 0.5⌉ = 1 (one, weight 0.5)`.
- The Recorder's `point_cores` follows.
- Acceptance:
  - Pythia (threads 1) + Rivet (one, 0.5) at parallelism 2 needs 3 cores, not 4; at 1, it needs 2.
  - With 6 usable cores, `auto` gives P = 4 (4 + ⌈2⌉ = 6).
  - Rivet `shards = 4` beside Pythia at P = 1 needs 1 + ⌈4 × 0.5⌉ = 3.
  - Every weight 1 gives today's counts for every existing test.
  - `--plan`'s text names each table's terms.
- Check: `python -m pytest -q tests/runner/test_parallel.py tests/runner/test_cluster.py tests/runner/test_runs.py`.
- Files: `framework/runner/execute.py`, `session_plan.py`, `cluster.py`, `runs_recorder.py` (if it counts by itself); the tests.
- Seam: `PointPlan`s from the fixtures' errands (real types), parallelism given.
- Blocked by: P3.1, P3.2.
- Log:
