# Audit · the cluster (2026-12-02)

Stage 1 (docs/rules/work.md § Auditing). Read from the code at `fed075e`: `framework/runner/cluster.py`, `image.py`, `cli.py:55-146`, `cli_parse.py:449-459`, `config_check.py:66-95`, `session_plan.py:45-80`, `runs.py`, `house_status.py`, `identity.py`, `tools_argv.py`, `config_chain.py`, `launch.sh`, `gjallarhorn.sh`, `env/heimdall_env.sh`, `recipes/platforms/container/heimdall.def`, the two cluster test files. No code changed, nothing run on a cluster: the developer has cluster access, and the first item is to use it.

## How it works today, in one paragraph

`heimdall cluster X` configures the Run on the login node exactly as `heimdall run` would (every refusal, its `config/`, its registry entry), then writes three scripts under `records/<A>/<E>/<R>/cluster/<stamp>/` and chains them with `sbatch`: a pre job, an array with one task per incomplete point (`afterok` on pre), and a finish job (combine, post, plot, stats; `afterany`). Each job sources `gjallarhorn.sh` and runs `heimdall run <A>/<E>/<R> --as-configured`, so it plans the point again on the node and runs it only if its identity matches the login node's. `--status` merges sacct and squeue per task; `--cancel` scancels. Nothing about the cluster enters an identity. The design is sound and small (438 lines). What is weak is everything around that core: identities that depend on the machine that plans, the submission's life in the usual views, and nothing ever run on a real site.

**Closed by round 38 (2026-12-02 to 03):** C1, C2's refusal (its fix is round 46's P12), C3, S2, C5, A9, F2, A1, C6, D1, D2, D3, D4. Open, homed in round 46: A2, A4, A5, A10, C4, S1, S3, S4, F1, F3, 06, 07. A6, A8 are design 19's later, on evidence.

## Findings, by score

Score = (impact + risk) × (6 − effort), the tech-debt scale; each file has the evidence.

| # | Finding | Sev | Verdict | Score | Overlaps |
|---|---|---|---|---|---|
| F1 | `param` (glibc 2.17): only an image runs there, planning included | P1 | confirmed | 32 | I-86 |
| A1 | `heimdall cluster --probe`: check the site from a node | P1 | — | 32 | I-87 |
| C2 | `[cluster] image` jobs hash other binaries: nothing runs | P1 | confirmed | 30 | I-86 |
| C1 | `threads = 0` from the planning machine's cores, in the identity | P2 | confirmed, and on `hpc` | 28 | — |
| S1 | `heimdall run --on slurm`; `cluster` folded into `run` | P2 | — | 24 | — |
| C3 | `--status`/`--cancel` re-plan the errand: an edit loses the jobs | P2 | plausible | 24 | — |
| A2 | cores from the allocation, not the node | P2 | confirmed on `hpc` | 24 | — |
| A9 | the CPUs a job asks for, per tool (`cores = 0`), the sum printed | P2 | confirmed | 24 | — |
| F2 | the open build needs Python 3.9+ before conda: `hpc` has 3.6, `param` none | P2 | confirmed | 24 | — |
| S2 | `--status` from the record, no plan | P2 | — | 20 | C3 |
| A10 | workers that pull points, in a mix the user sets (`cores`, `sizes`, `max_jobs`) | P1 | the developer's word; measured | 32 | supersedes A3 |
| A4 | the submission in `runs`, `-w`, `log`, `-s` | P2 | — | 20 | C4 |
| C6 | locks across nodes unproven | P2 | plausible | 20 | I-87 |
| C4 | a submission's row: `NULL/NULL`, never a verdict | P3 | confirmed | 16 | — |
| A5 | a login-node note | P3 | — | 15 | — |
| C5 | the double-submission guard fails open | P3 | confirmed | 12 | C6 |
| S5 / D2 | two places for module lines, the rule unwritten | P3 | confirmed | 12 | — |
| A6 | node-local scratch | P3 | plausible | 12 | — |
| A7 | Himinbjorg outside `$HOME` on a cluster | P3 | — | 12 | — |
| D3 | `threads=$SLURM_CPUS_PER_TASK` advice | P3 | confirmed | — | C1 |
| S3 | three squeue parsers | P4 | confirmed | 10 | — |
| S4 | `scheduler` has one value | P4 | confirmed | 8 | I-105 |
| A8 | the finish job notifies | P4 | — | 8 | I-144 |
| D1 | `heimdall image` in comments | P4 | confirmed | — | — |
| F3 | the image has no git: a record made inside names its revision? | P4 | plausible | — | — |
| S6 | five `[cluster]` layers | keep | — | — | — |

Files: [01 correctness](01_correctness.md) · [02 simplify](02_simplify.md) · [03 additions](03_additions.md) · [04 docs](04_docs.md) · [05 the two sites](05_sites.md) · [06 the image](06_image.md) · [07 the client](07_client.md).

## A suggested order

1. **Round A · safe on `hpc` (open build).** F2's bootstrap; C1's refusal (Q2), C2's refusal until round B (Q4), C3/S2 (status and cancel from the record), C5, A9 (Q6), D1–D3, A1's probe. Then the first real submission on `hpc`: the Demo, 4 points.
2. **Round B · `param` (image).** I-86: planning inside the image, `sbatch` on the host; an image built on the lab PC (a download of a few GB: asked then); F3 checked. Then the Demo on `param`.
3. **Round C · as easy as the lab PC.** S1 (`run --on slurm`, Q3), A4 and C4 (the submission in the usual views), A2, A5, S3, S4.
4. **A10 (workers)** with round A's C3/S2, since both reshape what `--status` reads: it goes in round A if the developer wants it on `hpc` first. **On evidence:** sizes from `sbatch --test-only`; A6 if A1 shows slow or FIFO-refusing records.

## Questions for the developer (each with a recommendation)

**Answered 2026-12-02:** every question here, in 06 and in 07, is decided in design plan 19's gate 1 ([00_Plan](../../design_plans/19_cluster/00_Plan.md), D1–D21); two departures (the client's folder, inputs by rsync) are its gate 2. The questions stay below as asked.

- **Q1 · How Heimdall gets onto a cluster.** The developer's rule (2026-12-02): we build what we can ourselves; a site's modules (Spack, `module load`) only bootstrap, our own Python after. So: the conda base wherever it solves: `hpc` (glibc 2.28) as it is, `param` (2.17) if a 2.17 floor solves (F1, to test); else the image built on the lab PC, with I-86. **Recommend:** that order, with the floor taken from the host's glibc (a `base_glibc` setting, default the host's), and the image kept first-class either way: it is the only stack that is the lab PC's own binaries.
- **Q2 · `threads = 0` on a cluster (C1).** (a) refuse it in `heimdall cluster`, naming `[cluster] cpus`; (b) resolve it from `[cluster] cpus` on the login node, so planning and the node agree; (c) take `threads` out of the identity (an identity change: ask-first, everything reruns). **Recommend (a)** now, (b) later if it is missed. Never (c) for this.
- **Q3 · Fold `cluster` into `run` (S1)?** (a) `heimdall run --on slurm`, plus `[run] on = "slurm"` in machine.toml as the machine's default, `heimdall cluster` a hidden alias; (b) keep `heimdall cluster`, but make `runs`, `log`, `-s` understand submissions (A4). **Recommend (a)**: the cluster is a place to run, not another command; (b)'s work is needed for (a) anyway.
- **Q4 · `[cluster] image` until I-86 is built (C2).** (a) refuse it; (b) leave it. **Recommend (a).**
- **Q5 · `[cluster] scheduler` (S4).** Remove until a second scheduler? **Recommend yes.**
- **Q6 · The CPUs a job asks for (A9).** (a) a tool's `cores = 0`, `[cluster] cpus = N` kept, the sum printed; (b) `[cluster] cpus = "threads"`, the generator's alone; (c) `cpus = N` only, as today. **Recommend (a).**
- **Q8 · The workers (A10).** (a) workers replace the array, the mix from `cores`, `sizes`, `max_jobs`; (b) both, the array kept for one size. **Recommend (a)**: one size is the mix `sizes = [c]`, so the array is a special case and goes.
- **Q8b · When 8 is "maxed" (A10). Answered 2026-12-02: (a), by the cap.** (a) by the cap, at submission: `max_jobs[8]` or `cores` reached; (b) by the queue: 4-core workers added while 8-core ones stay pending. **Recommend (a)** now: predictable, printed by `--plan`, no watcher; (b) once a few real submissions show 8s waiting while 4s would run.
- **Q7 · The bootstrap (F2).** (a) `recipes/bootstrap.sh`: a site Python ≥ 3.9 if one is found (`module load`, Spack's: a helper, by the rule), else pixi (static) and its Python, to run `build_stack.py` once; (b) require a site Python 3.11. **Recommend (a)**: `hpc` has 3.6 and no module, `param` has 3.11 only through Spack.

Assumptions standing until corrected: the clusters are `hpc` and `param` (05), both Slurm with sacct; the developer's studies are Pythia → Rivet chains of tens to hundreds of points, minutes each; one user, not a shared `$HEIMDALL`.

## What the cluster has to tell us

Run on the login node, and once inside `srun --pty -n1 -c2 -t 10 bash` on a compute node, and paste the output:

```bash
sinfo -s; scontrol show config | grep -E 'MaxArraySize|MaxJobCount|SLURM_VERSION|SelectType|TaskPlugin'
sacct -n -X -S now-1days | head -3                       # is accounting on?
cat /etc/os-release | head -2; ldd --version | head -1; nproc; python3 --version
command -v apptainer singularity module; module avail 2>&1 | grep -iE 'python|gcc|apptainer' | head
df -h ~ "$TMPDIR" /scratch* /project* 2>/dev/null; quota -s 2>/dev/null | head
mount | grep -E 'lustre|nfs|gpfs|beegfs' | sed 's/,/ /g' | grep -oE '^\S+ on \S+ type \S+|flock|localflock|noflock'
curl -sI https://pypi.org | head -1                      # network from here?
```
