# Round 62 · P8 · Progress, rate, ETA

Design 04, whole. Pure functions over the staff's own numbers, each returning its value with its `method` text (the developer's rule: every shown number says how it was made).

### P8a · Progress and weights (S)

- **Acceptance:**
  - `framework3/core/logging/progress.py` computes these, each a `Fraction(value, method)` (02's struct, from P6c's `state.py`, or defined here first and moved there):
    - a task's `P_j` from its state and its groups' counts;
    - compute's `C_j`: the minimum over a running group's counted tools, a group with no counts at 0 until it ends, all-zero weights counting equally;
    - a point with shards (the top `q` shards; 1 once merged);
    - a stage's `F_S`, weighted by events, with failed, spared and cancelled units out of both sums;
    - the run's `P`, absent stages renormalised.
  - `[errand.stage_weights]`, `[errand.task_weights]` and `[errand.chain_weights]` are in `framework3/schemas/run.toml` with 04's defaults. A weight table with a negative weight or a zero sum is refused at planning; an unknown key is refused naming the nearest. Each key has its line in `tests3/core/errand/added_keys.toml`. The graph's `group_weights` and the spec's `weights` come from them, no longer from `flash_fast` alone (`graph.py:179`).
  - 04's worked examples are cases:
    - 50.0 % at 500 of 1,000 under the defaults;
    - spares beyond the quorum add nothing;
    - a configuration without `pre` renormalises;
    - `pack` and `sync` weigh 0;
    - the `method` text names the weights used after renormalising.
- **Check:** `$T3 tests3/core/logging/test_progress.py tests3/core/errand`.
- **Files:** `framework3/core/logging/progress.py`, `framework3/schemas/run.toml`, `run.schema.json` (regenerated), `framework3/core/tools/graph.py`, `added_keys.toml`, the test.
- **Seam:** the functions; planning for the refusals.
- **Blocked by:** P6a.
- **Log:**
  - 2026-12-19, fdf20a05: `core/logging/progress.py`, the three weight tables in run.toml at `[errand]` and `[cfgs.*]` (six `added_keys` lines), `config.py` reading and refusing them, `graph.py` taking the spec's weights from them; run.schema.json regenerated. `$T3 tests3/core/logging/test_progress.py tests3/core/errand tests3/core/tools/test_graph.py`: 340 passed; `tests3/golden tests3/core/tools tests3/core/execution/test_initiator.py` 184 passed; lint-imports 3 kept. Off the plan: Note N14.

### P8b · Rate and ETA (S)

- **Acceptance:**
  - `framework3/core/logging/rate.py` holds 04's time-aware BEMA: `α_t = 1 − (1 − α)^{Δt/Δ_0}` with `α = [runs] rate_alpha` and `Δ_0 = beat_max`, bias-corrected by the product of `(1 − α_i)`. Below `rate_min_samples` there is no rate. Each value carries its method (`"BEMA α=0.10 over 2.0 s beats, 41 samples"`).
  - A task's ETA, and the run's tail-aware ETA (`max(W_left / R, the slowest running task's ETA)`), with `basis` `fleet`, `tail` or `unknown`. The method names the term that won, the foremen counted, and the later stages not estimated.
  - Cases:
    - at regular beats it equals the plain bias-corrected EMA to 1e-12;
    - ten beats crowded into one `beat_max` count as about one sample's worth of time, not ten;
    - a fleet with one straggler gives an ETA locked to the straggler (`basis = "tail"`);
    - no total, or too few samples, gives `unknown`.
- **Check:** `$T3 tests3/core/logging/test_rate.py`.
- **Files:** `framework3/core/logging/rate.py`, the test, `added_keys.toml` (`[runs] rate_alpha`, `rate_min_samples`).
- **Seam:** the functions.
- **Blocked by:** P8a.
- **Log:**
  - 2026-12-19, 575a8b2e: `core/logging/rate.py`, `[runs] rate_alpha` and `rate_min_samples` in `schemas/defaults/runs.toml` (not `added_keys`, by N6). `$T3 tests3/core/logging/test_rate.py`: 10 passed. Phase end: `$T3 tests3` 791 passed; lint-imports 3 kept; old-tree diff empty.
