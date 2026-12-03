# P6 On `hpc`

Design: [design 19 P1](../../design_plans/19_cluster/P1_hpc.md)'s milestone. After the pause and the developer's word. Each step's output goes into the round's Progress; a contradiction stops P6 (the stop rule in [00_Plan](00_Plan.md)).

## Steps

**P6.1 Heimdall there.** `git bundle create` of `main` on the lab PC (in the scratchpad), `scp` to `hpc:~/`, `git clone heimdall.bundle ~/Github/Heimdall` there. `sh recipes/bootstrap.sh -- --dry-run` (pixi fetched: gate 2 item 4(a)); its choice of Python said.
- Check: the bootstrap names pixi's Python 3.12 (the site has 3.6), and `build_stack.py --dry-run` lists the packages.
- Blocked by: the pause. Log: done 2026-12-02 (00_Plan Progress, P6.1)

**P6.2 The probe before the build.** A probe needs `heimdall` loaded: with no stack yet, `python -m runner.cluster_probe probe` is run by the bootstrap's Python, with `PYTHONPATH=~/Github/Heimdall/framework`, (`cluster_probe` imports only the standard library, `runner.paths` and `runner.errors`, which import nothing else; P5.1 keeps it that way, and a test imports it in a fresh interpreter with only `framework/` on its path), on a work dir made by hand (`mkdir ~/heimdall-probe-work`, with a `heimdall.toml` naming `[cluster] account = "gen"`, `partition = "day"`). If `flock` is node-local, the home not the nodes', or no network on a node: stop (the stop rule), and P4.3 decides on the network answer.
- Check: the table; every row `same` but CPUs, which differ by design.
- Blocked by: P6.1. Log: done 2026-12-02 (Progress, P6.2; V516)

**P6.3 The stack, built in a job.** `sh recipes/bootstrap.sh --slurm --partition day --time 23:00:00 --cpus 8 --account gen` (gate 2 item 5). Its log watched; a failure is a finding (its log's tail in `Implementation_Issues.md`), and the build resumes by its stamps.
- Check: the job ends `COMPLETED`; `source ~/Github/Heimdall/gjallarhorn.sh; heimdall utils check` on the login node.
- Blocked by: P6.2. Log: done 2026-12-03 after eight build jobs (Progress, P6.3; Implementation_Issues)

**P6.4 The probe through `heimdall`.** `heimdall setup ~/heimdall-demo --assignment Demo` (the template's Demo), its `heimdall.toml` given `[cluster] account`, `partition`, `time`; `heimdall cluster --probe` there.
- Check: the table as P6.2's, with the tools' hashes `same`.
- Blocked by: P6.3. Log: done 2026-12-03 (Progress, P6.4)

**P6.5 The Demo submitted.** `heimdall cluster Demo/jets --plan` (the CPU line read), then the submission; `--status` while it runs; a second submission refused by the guard; `--status` after an edit of the Demo's card; the finish job's plots.
- Check: 4 of 4 points complete by `--status`; the finish job `COMPLETED`; `heimdall status Demo/jets` on the login node agrees.
- Blocked by: P6.4. Log: done 2026-12-03 (Progress, P6.5)

**P6.6 What it proved,** in the live doc: the site's facts and the probe's table, replacing D4's "Proven so far" line in the stable page at crystallising (`Stable pages need`). Then `squeue -u $USER` shows nothing of this round's left.
- Check: `python -m pytest -q tests/runner/test_docs.py`; `ssh hpc squeue -h -u $USER` empty.
- Blocked by: P6.5. Log: done 2026-12-03 (Progress, P6.6; live-cluster-hpc-proven)
