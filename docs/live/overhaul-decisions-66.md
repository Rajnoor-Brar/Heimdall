---
id: live-overhaul-decisions-66
summary: the decisions made in round 66 (chains, sync, spares, foremen given up, migration, the base, the image, the clusters)
affects: runner, slurm, base
---

# Round 66 decisions

**Now holds:** what each decision below says, in the page it names. Rounds 61–65's: [61–62](overhaul-decisions.md), [63](overhaul-decisions-63.md), [64](overhaul-decisions-64.md), [65](overhaul-decisions-65.md).

**Decisions** (the implementer's, but where the developer is named):
- V709 · `--keep`, `--restat` and `--redraw` live in the launch's `meta.run_options`, replaced at each launch. `keep logs` raises the intensity to `verbose`, `keep journal` to `traces`. No identity or seed reads them.
- V710 · A sweep over runs is a chain: `heimdall staff chain` reads a manifest under `.cache/chains/`, begins every Run with its pid and start time, then starts them in order. A reused pid or a reboot is not taken for the chain. `runs` has the state `queued` for a Run its chain has not reached. On Slurm each overseer waits on the last by `afterany` ([overhaul-running](overhaul-running.md)).
- V711 · A sync's failure is not the Run's. A synced copy holds no key and no going-Run file; `stage sync` writes the copy's own `end` line from `work.db`. `retrieve` without `--logs` brings `logs/attempts.jsonl`, so `runs` finds the Run.
- V712 · Spares go last (the developer's request): with shards complete, the first unfinished ones the quorum still needs are needed and the rest wait; a failed or cancelled shard calls one up. `work.db` is schema 2, and schema 1 is still read ([overhaul-spares](overhaul-spares.md)).
- V713 · A foreman job is given up when those up hold as many workers as the work left wants, or when it is pending past `[slurm] retire_after` (30 min) while another is up, or when Slurm's reason says it can never start (the developer's request). A stage's job lost before its task is done is replaced up to `replace` times, then its task fails (`slurm.no_stage`).
- V714 · A Run's report is built once every point is finished: a completed record, whatever today's inputs are.
- V715 · The rewrite of old Runs keeps a pooled point's link into the library and never follows it; its working folder goes to `logs/000-imported/work/` (the developer's ruling). A point that is not what it plans to now, and was not stale before, leaves its whole Run as it is unless `--accept` names it. A Run that no longer plans is moved and said ([overhaul-old-runs](overhaul-old-runs.md)).
- V716 · The overseer plans the Run again in a thread, and sends Slurm nothing while it does. The workers' server is started before the overseer, so no worker inherits the planning's `HEIMDALL_CONFIGS`.
- V717 · No page says `N at once`: how many points run at once is a launch's, not the Run's.
- V718 · A setting nothing reads (`[run] log`'s `digests`, `full`, `worker_every`, `runs`, `compact`; `[watch] columns`) is accepted and said to be unread; the templates no longer offer it. A refusal names no plan and no round.
- V719 · Heimdall's own packages come as pinned PyPI wheels, `[base] pypi` in `recipes/config/base.toml`: from conda-forge they would have moved 45 of the base's packages. `env/overhaul.sh` makes a venv of the same list where the base may not change. `heimdall` runs on `$PY3`, else the base's Python, else exits 2 naming the build command.
- V720 · `[slurm] image` is accepted only inside the image it names. There, every Slurm command goes by the shim's relay and each job starts by the shim. `heimdall` finds `<Himinbjorg>/venv-image` by itself.
- V721 · A foreman Slurm ends (`SIGTERM`) hands its tasks back at no try, and the Run goes on.
- V722 · Below Linux 5.3 there is no pidfd: a thread waits on each process and closes a pipe.
- V723 · A size `sbatch` refuses for good, by Slurm's own words, is given up at once. A limit that only other jobs fill is waited for.
- V724 · The staff's sockets are in the first of `$XDG_RUNTIME_DIR`, `$TMPDIR` and `/tmp` that can be written on that host.
- V725 · With `[slurm] spread` the overseer is submitted off the nodes that hold a job of ours: one cluster ends a user's jobs on a node together ([overhaul-slurm](overhaul-slurm.md)).

**Stable pages need:** these decisions in the pages that own them.
