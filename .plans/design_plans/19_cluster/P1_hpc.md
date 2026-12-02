# P1 · `hpc`, as it is

Make today's `heimdall cluster` safe and run it on a real site, before anything is reshaped: what `hpc` teaches goes into P2. Audit items: F2, A1, C1, C2, C3/S2, C5, A9, D1–D3.

## Context, from the code at `fed075e`

- **The bootstrap is missing.** `build_stack.py` wants Python 3.11, or older with `tomli` (`build_stack.py:59-60`), and uses `:=` and `str.removeprefix` (3.9+). `hpc` has 3.6.8, no modules. pixi is fetched as a static musl binary (`build_stack.py:615`), which runs anywhere.
- **`threads = 0`** becomes `os.cpu_count()` where the plan is made (`config_chain.py:342`, `tools.py:131-133`), and `threads` is in the identity. Measured on `hpc`: a program counts the whole node (8, 16, 24, 48), never the allocation. The login node's count and a node's differ: every point `changed`.
- **`[cluster] image`** wraps the job in `apptainer exec` (`cluster.py:122-131`), but the login node planned with the host's binaries: `exe_sha256` differs (C2).
- **`--status` and `--cancel` plan the errand again** (`cli.py:104-136`) to find the latest submission: an edited config can lose it (C3).
- **The guard fails open:** `active()` reads a nonzero `squeue` as "ended long ago" (`cluster.py:222-223`); `refusals()` skips the guard when `squeue` is missing (`cluster.py:246`).
- **CPUs asked for:** `cpus` or the busiest point's `cores()` (`cluster.py:268-285`; `execute.py:183-202`): a generator counts its threads, a table its `cores` (min 1, `schema/run.toml:656-659`), every other tool 1. No tool can count 0.
- **Stale words:** `heimdall image` in `heimdall.def:3-4,9`, `launch.sh:9,40`; the `threads=$SLURM_CPUS_PER_TASK` advice (D3).

## The work

1. **`recipes/bootstrap.sh`** (D14): POSIX sh; looks for `python3.{13..9}` on PATH, then `module load` of a python module named in `[machine] bootstrap_module` (none by default); else fetches pixi (named, D4 of gate 2) into `$HIMINBJORG/forge/bin/` and runs `pixi exec python=3.12 -- python build_stack.py "$@"`. `--slurm` writes and submits the same as a batch job (`[slurm]` partition, time from a flag), for a build that takes hours. Found the fog: whether `hpc`'s nodes reach conda-forge (the probe answers); if not, the fetch on the login node and the build on a node, two steps.
2. **The probe** (A1): `heimdall cluster --probe` now, `run --with slurm --probe` after P2. One 1-CPU job of 2 min that answers, in a table: Heimdall loads on a node; the work dir is the same folder (a token written on the login node read there); `flock` holds across nodes (the login node holds a lock, the node tries it; and the reverse); the node's clock against the login node's; network (conda-forge, PyPI); CPUs seen vs allocated; `$TMPDIR` and its free space; glibc. The answers decide D19's fallback (P2) and the build's two steps.
3. **Refusals:** `threads = 0` (D8), naming `[cluster] cpus` and `threads`; `[cluster] image` (D9), naming I-86 and P3.
4. **Status and cancel from the record** (C3, S2): the latest submission found by its folder under the Run, as `jobs.toml` names it, no plan; an Assignment/Errand/Run argument as well as a config.
5. **The guard fails closed** (C5): a nonzero `squeue` that is not "invalid job id" refuses the submission with its output; `--force` to submit anyway.
6. **CPUs per tool** (D12, A9): a tool's `cores = 0` counts none, `schema/run.toml`'s minimum 0; `--plan` prints the sum per job and where it came from (transparent numbers).
7. **Docs** D1–D3, in the same commits.

## Checks

- Fast suite as in work.md; the refusals and the guard by tests that fail on today's code first.
- On `hpc` (the developer's account, gate 2 items 4–5): the probe's table; the bootstrap from a bare home; the stack built in a job; then `heimdall cluster` of the Demo (4 points), `--status` while it runs, `--cancel` of a second submission.

## Milestone

The Demo's 4 points complete on `hpc`, `--status` reads them from the record, and the probe's answers are written into this plan's Progress. **Pause here:** P2's worker design takes the probe's `flock` answer.

## Not yet specified

- Whether `hpc`'s home is the nodes' home (the probe). If not: `[slurm] work_root` on a shared file system, or `hpc` is a route-B site.
- Whether the stack's build fits one `day` job (1 day). If not: the build resumes, which `build_stack.py` does by its own stamps (to verify at the phase).
