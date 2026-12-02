# P1 Refusals, and the guard fails closed

Design: [design 19 P1](../../design_plans/19_cluster/P1_hpc.md), items 3 and 5.

## Steps

**P1.1 `threads = 0` refused** (D8). `config.py:413` sets `threads_auto` on the `Configuration` (`config_model.py`) when the inherited `threads` is 0, or when a `threads` quantity of the errand holds a 0 value. `cluster.identity_refusals(planned)`, called by `cmd_cluster` for `--plan` as well as for a submission, raises: `threads = 0 means every core of the machine that plans; on a cluster that is the login node's count, not a job's, and threads is in each point's identity` with hint `set threads to a number, and [cluster] cpus to match it`. `heimdall run` is unchanged.
- Check: `python -m pytest -q tests/runner/test_cluster.py -k threads`: the errand's `threads = 0` refused, at `--plan` too; a `threads` quantity `[0, 2]` refused; `threads = 2` submitted.
- Blocked by: —. Log: done 2026-12-02; the check passes.

**P1.2 `[cluster] image` refused** (D9), in `identity_refusals`: `[cluster] image: a job in an image runs the image's binaries, but this plan hashed this machine's, so every point would be refused as changed`, hint `run on the image's own login shell (gjallarhorn --image NAME), or leave [cluster] image out`. `script()`'s image branch stays (design 19 P3). `test_jobs_run_in_an_image_when_the_work_dir_names_one` becomes `test_an_image_is_refused_until_planning_runs_inside_it`.
- Check: `python -m pytest -q tests/runner/test_cluster.py -k image`.
- Blocked by: —. Log: done 2026-12-02; the check passes.

**P1.3 The guard fails closed** (C5).
- `active(ids)`: a nonzero `squeue` whose output says `Invalid job id` is "ended"; any other nonzero raises `HeimdallError("squeue failed: <its output>")`, hint `heimdall cluster … --force submits anyway`.
- `refusals`: with a previous submission whose `jobs` is not empty and no `squeue` on PATH, refused the same way.
- `submit`: `jobs.toml` written before the first `sbatch` (`state = "submitting"`, `jobs = {}`), rewritten after each `sbatch` with the ids so far, `state = "submitted"` at the end; a chain cancelled after a failed `sbatch` is `state = "failed"`.
- `--force` (parser: `heimdall cluster`, beside `--rerun`) skips the guard, prints `--force: the previous submission's jobs were not checked`, and records `forced = true`.
- Check: `python -m pytest -q tests/runner/test_cluster.py -k "guard or second or force"`: the `squeue` stub exits 1 with `slurm_load_jobs error: Socket timed out` → refused; with `Invalid job id specified` → submitted; no `squeue` on PATH with a previous submission → refused; `--force` → submitted and recorded; an `sbatch` stub failing on the second job leaves `jobs.toml` with the first id and `state = "failed"`.
- Blocked by: —. Log: done 2026-12-02; the check passes.
