# 02 · What can be simpler

## S1 · `heimdall cluster` as its own command, beside `heimdall run` · P2 · bold · score 24

`cluster` has its own parser (`cli_parse.py:449-459`), its own handler (`cli.py:104-146`), its own completion rows (`complete.py:34-68`), its own `KEEPS` row, and its own `--status`/`--cancel`, which half-duplicate `heimdall runs` and `heimdall runs -s` (`cli_runs.py:36-39` already points from one to the other). To the user it is the same act as `heimdall run`: run this configuration, here or on Slurm.

**Proposal:** `heimdall run <errand> [cfg] --on slurm` (or `[run] on = "slurm"` in machine.toml, so on the cluster a bare `heimdall run` submits), and the submission is a run like any other in `heimdall runs`, `runs -s` (→ `scancel`), `heimdall log`, `heimdall status`. `heimdall cluster` stays a hidden alias until the alias round (2027-01-01, `groups.py:3`). This is the main lever for "as easy as on the lab PC". It also closes C3 and C4 by construction: everything goes through the registry entry.

**Never:** a job's own `heimdall run --as-configured` changes; jobs stay ordinary runs.

## S2 · `--status` re-plans a whole configuration to read a TOML · P2 · score 20 · closed P2

`cmd_cluster` loads, imports and plans the errand (`cli.py:108-121`) to find `jobs.toml`. Reading the entry (or `records/…/cluster/<stamp>/jobs.toml`) is enough, and it also answers C3. The planned points are used only to say "complete" per point; `.complete` markers under the Run's folder give that without a plan.

## S3 · Two squeue parsers · P4 · score 10

`active` (`cluster.py:218-224`) and `_states` (`cluster.py:354-381`) each call `squeue -o %i|%T|%M|%R` and split it; `house_status._states` (`house_status.py:134-141`) splits `active`'s lines a third time. One `slurm.queue(ids) -> {(job, task): state}` serves all three.

## S4 · `[cluster] scheduler` has one value · P4 · score 8

`run.toml`'s `[cluster.scheduler]` (`schema/run.toml:1614`) accepts only `"slurm"`, and `jobs.toml` records it (`cluster.py:319`). HTCondor and PBS are an idea (I-105). Remove the key until a second scheduler exists. A key with one legal value is one more thing to read on the settings page.

## S5 · Two places for module lines · P3 · score 12 · closed P3.3

A cluster user's `module load …` can go in the stack's `setup_extra` (written to `<Himinbjorg>/machine.sh`, sourced by `gjallarhorn.sh` in every shell *and* every job: `heimdall_env.sh:282-284`) or `[cluster] setup` (job scripts only, before `gjallarhorn.sh`: `cluster.py:121`). `docs/stable/setup/cluster.md` says "Module lines go in `setup_extra`"; `docs/reference/settings/cluster.md` says `setup` is "what the nodes need that the login shell had". Both are right, for different lines, and neither page says which line goes where.

**Rule to write down, not code to change:** `setup_extra` for what every Heimdall shell needs (compilers' runtime, python); `[cluster] setup` only for what must come *before* Heimdall loads on a node (`module load apptainer` for an image job, which never sources machine.sh).

## S6 · Five layers of `[cluster]` · P4 · keep · score 6

machine.toml < heimdall.toml < errand < `[cfgs.x].cluster` < `-D`. Checked: each has a use (account and partition per machine, per work dir allocation, `time` per study, per configuration memory). Keep. `-D cluster.time=…` is the one a user types most; `heimdall utils explain` names it.
