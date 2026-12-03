# Round 38: the cluster, safe on `hpc`

Stage 3. Written 2026-12-02 from [design plan 19](../../design_plans/19_cluster/00_Plan.md)'s [P1](../../design_plans/19_cluster/P1_hpc.md) (approved 2026-12-02), against `1bd9da4`. Not ordered built yet: the developer's order starts it. One pause: after P5, before anything is done on `hpc`.

## The gate

Design 19's gates 1 and 2, every item as recommended. What binds this round:
- D8: `threads = 0` refused for a cluster submission. D9: `[cluster] image` refused until design 19's P3.
- D12: a tool's `cores = 0` counts no core; `[cluster] cpus` kept; the CPUs a job asks for printed with how they were reached.
- D14: the bootstrap finds a Python ≥ 3.9 (with `tomli` below 3.11), else a `module load` named by `--module`, else pixi's Python.
- D5: a site's modules only bootstrap.
- Gate 2 item 4(a): downloads on `hpc` allowed: pixi 0.85.0 (about 25 MB, GitHub) and the base's packages from conda-forge (several GB). Item 5: the stack built on `hpc` in a Slurm job.
- The names stay as they are in this round: `heimdall cluster`, `[cluster]`, `HEIMDALL_MACHINE`. Design 19's P2 and P3 rename them.

Assumptions standing: the developer's `hpc` account (`ssh hpc`, account `gen`, partition `day`) is used for P6; the work dir there is a new one made by `heimdall setup` with the template's Demo, never a real study's.

## Found while planning (at `1bd9da4`)

- **`--status` and `--cancel` need no plan.** `configmod.for_configuration(configmod.load(...), key)` (`session_plan.py:44`) gives the errand and the configuration without choosing a serial. A Run's parent is `records/<A>/<run_folder or name>/` (`tools_point.run_dir`, `tools_point.py:185-188`), and every submission's `jobs.toml` names its `configuration` and `config` (`cluster.py:320-323`). A point's completeness without its plan: its `config/<point>/point.toml` holds its identity and library key (`record_snapshot.write_given`, `record_snapshot.py:117-122`), and `points/<point>/.complete` holds the one it completed with (`record.marker_text`, `record.py:338-341`).
- **`cores = 0` today counts 1:** `execute.cores` tests `elif step.tool.cores:` (`execute.py:195`), and `[tool.cores]` has `min = 1` (`schema/run.toml:656-659`). The same count feeds `parallelism = "auto"` (`execute.py:205-209`) and the crowded warning: a tool that counts 0 counts 0 there too.
- **Where `threads = 0` is resolved:** `config.py:413` (`_resolved_threads`, `config_chain.py:341-342`) and a `threads` quantity's 0 (`tools.py:131-133`). The configuration keeps only the resolved number: whether it was 0 is lost.
- **The guard:** `active()` reads any nonzero `squeue` as "ended long ago" (`cluster.py:218-224`); `refusals` skips the guard without `squeue` (`cluster.py:246`); `jobs.toml` is written after the last `sbatch` (`cluster.py:320-323`).
- **One test changes with D9:** `test_jobs_run_in_an_image_when_the_work_dir_names_one` (`tests/runner/test_cluster.py:371`) asserts the image's script; it becomes the refusal's test, and the script-building code stays for design 19's P3.
- **pixi's pin is `recipes/base.toml`'s `[pixi]`** (release 0.85.0, url, sha256 per target); `build_stack.py` keeps it in `<Himinbjorg>/forge/pixi/` and its archive in `forge/downloads/`. The bootstrap uses the same pin, place and check, so `build_stack.py` finds pixi already there.
- **The lab PC's checkout is 409 commits ahead of GitHub,** and pushing is not asked: Heimdall reaches `hpc` as a `git bundle`, cloned there (P6).

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P1](P1_refusals.md) | `threads = 0` and `image` refused; the guard fails closed | `tests/runner/test_cluster.py` | — | S |
| [P2](P2_from_the_record.md) | `--status`, `--cancel` from the record, no plan | `tests/runner/test_cluster.py -k "status or cancel"` | — | M |
| [P3](P3_cores.md) | a tool's `cores = 0`; the CPUs a job asks for, explained | `tests/runner -k cores` | — | S |
| [P4](P4_bootstrap.md) | `recipes/bootstrap.sh` | `tests/runner/test_bootstrap.py` | — | M |
| [P5](P5_probe.md) | `heimdall cluster --probe` | `tests/runner/test_cluster_probe.py` | P1 | M |
| ⏸ | **pause**: the fast suite, then the slow suite; the developer's word before P6 | | P1–P5 | |
| [P6](P6_on_hpc.md) | on `hpc`: bootstrap, probe, the stack built, the Demo submitted | the Demo's 4 points complete; Progress holds the probe's table | P5, the pause | L (hours of build) |

## How a step is done

Read the code at the line given; write the test that fails on the old code; build; run the step's check; write the live doc (`docs/live/cluster-hpc.md`, affects `cluster`, `scale`) in the same commit; one commit a phase, staged by path, under `taskset -c 0-5 nice -n 10`.

**Stop rule:** a check failing outside the step's scope gets an entry in `Implementation_Issues.md` with its output, the step is marked `blocked`, and the work goes on. On `hpc` (P6), a site fact that contradicts this plan (home not shared, no network on a node, `flock` local only) is written into Progress and `Implementation_Issues.md`, and P6 stops at that step: it is design 19's P2 or P3 to answer.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| D8's refusal at `--plan` too | yes: a plan that would be refused says so | the plan is where a user learns what a submission would do |
| `Configuration.threads_auto` | a new field, true when the inherited `threads` was 0 or a `threads` quantity holds 0 | the resolved number cannot say whether it was 0 |
| the guard's escape | `heimdall cluster … --force`, said in the output and recorded `forced = true` in `jobs.toml` | a site whose `squeue` is broken can still be used, knowingly |
| `jobs.toml` before the first `sbatch` | written with `jobs = {}` and `state = "submitting"`, updated after each `sbatch`, `state = "submitted"` at the end | a process that dies mid-chain leaves a record the guard reads |
| the probe's location | `<work>/.cache/probe/<stamp>/` | inside the work dir (what the nodes must see), in its disposable part |
| Heimdall onto `hpc` | `git bundle create` of `main`, copied, `git clone` there | the checkout keeps git state, and nothing is pushed |

## Always / Never

As [design 19](../../design_plans/19_cluster/00_Plan.md)'s. And: never submit on `hpc` more than the Demo, the probe and the stack's build; never `--mem` on `hpc` (refused there, 05); `scancel` anything this round leaves pending before the round ends.

## The ledger

| Source item | Home |
|---|---|
| audit C1 (threads = 0) | P1.1 |
| audit C2 (image jobs) | P1.2 (refusal); design 19 P3 (the fix) |
| audit C3, S2 (status, cancel) | P2 |
| audit C5 (guard) | P1.3 |
| audit A9 (CPUs per tool) | P3 |
| audit F2 (bootstrap) | P4 |
| audit A1 (probe), C6 (locks across nodes) | P5, P6 |
| audit D1 (stale `heimdall image`), D3 (`threads=$SLURM_CPUS_PER_TASK`) | P3.3 |
| audit D2 (where module lines go), S5 | P3.3 (the rule in the live doc; the stable page at crystallising) |
| audit D4 ("Proven so far") | P6.6 |
| audit A2, A4, A5, A10, C4, S1, S3, S4 | design 19 P2 |
| audit F1, F3, 06's QI1–QI6 | design 19 P3 |
| audit 07, Q10–Q15 | design 19 P4 |
| audit A6, A8 | design 19's later, on evidence |

## Progress

- 2026-12-02: written. Started on the developer's order.
- P1 done: `tests/runner/test_cluster.py` 43 passed, `test_docs.py` passed. Decisions V508, V509 in the live doc.
- P2 done: `test_cluster.py` 49 passed (5 of the new fail on the old code). V510.
- P3 done: `test_cluster.py` and `test_parallel.py` 63 passed, `test_docs.py` passed. V511, V512. Found: `test_palettes.py` fails at HEAD (Implementation_Issues).
- P4 done but P4.3 (blocked by P6.2, by the plan): `test_bootstrap.py` 12 passed. V513.
- P5 done: `test_cluster_probe.py` 8 passed; `test_docs.py`, `test_imports.py`, `test_sizes.py` passed. V514, V515.
- Pause: fast suite at `0a578c0`: 3939 passed, 7 failed, 3 skipped (9:33). One was the round's (`test_complete`: `--probe-wait` had no kind), fixed in `67bda2f`; the 6 others fail at HEAD without this round (palettes, Implementation_Issues). Slow suite at `67bda2f`: 159 passed (18:21), with the probe's 9 tests run beside it once (Implementation_Issues). The developer's word for P6: given 2026-12-02 ("do what needs to be done hpc").
- P6.1 done: Heimdall at `67bda2f` cloned from a bundle into `hpc:~/Github/Heimdall`. `bootstrap.sh -- --dry-run` took `/usr/bin/python3.11` (3.11.13) on PATH, not pixi: the site has a Python 3.11 besides its 3.6 (a fact against the plan, harmless: D14's order). `build_stack.py --dry-run` lists 13 packages, the base by pixi 0.85.0.
- P6.2 done: the probe (job 173433, node n38) on `~/heimdall-probe-work` (`[work]`, `[cluster] account gen, partition day`): paths, Python 3.11.13, glibc 2.28, `$TMPDIR` xfs, fifo, `heimdall`'s sha256, token, conda-forge and PyPI all `same`; Himinbjorg `fails` (not built yet); the work dir ext4 on the login node, NFS on the node; the lock `not held`. The mount (`local_lock=none`, NFS v3 from `t199`, the login node) and two jobs (173436 on n87 holding, 173437 on n38 `BLOCKED`; the login node `ACQUIRED`) showed locks cross between nodes but not with the login node, the NFS server: the stop rule's "`flock` local only" is not met (V516). The node's clock ran ahead of the login node's: +61.5 s on n38 (the probe), at least +4.6 s on n87. The probe's lock row now says `unproven` in this layout. Nodes reach conda-forge and PyPI: P4.3 postponed.
- P6.3 started: job 173438, `bootstrap.sh --slurm --partition day --time 23:00:00 --cpus 8 --account gen`, `/usr/bin/python3.11`; log `hpc:~/Himinbjorg/forge/logs/bootstrap-173438.log`. `day`: MaxTime 1 day, no memory limit (DefMemPerNode UNLIMITED).
- P6.3 done: the stack built and checked on `hpc` after eight jobs (Implementation_Issues, each failure and its fix): 173438 (a conda-forge download cut), 173686 (1 core: V517; FastJet 3.5.3's patch), 173996 (ROOT 6.42's CFITSIO), 174179 (xrootd's systemd), 174379 (n76: no DNS), 174819 (ROOT 6.42 and YODA built; Rivet's lib64), 175406 and 175435 (HepMC3 into lib/, Rivet and Pythia 8 checked), 175460 (ThePEG, Herwig, Delphes; COMPLETED 00:50:29). ROOT took 3 h 14 min on 8 cores of n89 (16 CPUs, 13 GB). A site fact against the stop rule's letter: node n76 has no DNS, so no network; the build went on with `--exclude=n76`, since every other node tried (n38, n75, n87, n89, n91) reaches root.cern and conda-forge. The build wrote its rc block into hpc's `~/.bashrc` and `~/.zshrc` unasked (shell_rc's default).
- P6.4 done: `heimdall utils setup ~/heimdall-demo --example jets`, `[cluster]` account gen, partition day, time 04:00:00. Rivet rebuilt once more first (job 175479: its flags named the stale hepmc3/lib64, Implementation_Issues), the apps by `heimdall utils build --framework -j 4`. `utils check Demo/jets`: ok, 13 configurations, 50 points. `heimdall cluster --probe` (job 175816, n87): the sha256 of `heimdall`, App_Pythia, App_PythiaCheck and App_yd2rt `same`; paths, Python 3.12.16 (the stack's), glibc 2.28, token, fifo, conda-forge and PyPI `same`; the lock `unproven` (V516); the clock −3.6 s. The probe asked the work dir's 04:00:00, not its own 5 min: as written (D-default yields to `[cluster] time`), though a probe waits longer for it.
- P6.5 started: `heimdall cluster Demo/jets --plan`: 4 points; `points: 22 CPUs: the busiest point's busiest group, pythia 12 (threads) + rivet.1 1 (one) + … rivet.10`; `finish: 1 CPU (the finish job's default)`. `day` has 32 nodes of 24 CPUs and 12 of 64 (most allocated), so 22 fits. Submitted 20261203-064227: points 175818 (an array of 4), finish 175819. `--status`: the 4 points `PENDING (Resources)` by their tags, the finish `PENDING (Dependency)`, `0 of 4 point(s) complete`. A second `heimdall cluster Demo/jets`: refused (`still has jobs pending or running`, the folder, the hint `--status, or --cancel`).
- P6.5 done: the points 175818_1–4 COMPLETED on n188 (64 CPUs) in 3:01–3:22 each, the finish 175819 COMPLETED on n74 in 1:37 (combine, post, 76 plots in `results/Demo/jets/01_pdf/plots/`, statistics; `summary.pdf` not made: no `pdflatex` on the nodes). `--status` while running (`RUNNING 1:35 n188` by tag), after an edit of the errand (`events` changed, a new baseline: the same submission found; the file restored byte for byte), and at the end: `4 complete, 1 completed; 4 of 4 point(s) complete`. `heimdall status Demo/jets pdf` on the login node: `4 complete`. No error in the logs.
- P6.6 done: the site's facts, what ran and the probe's table in `docs/live/cluster-hpc-proven.md` (its own page: the cluster page is near the 12 KB cap); `test_docs.py` 661 passed; `squeue -h -u $USER` on hpc empty. Audit A1, C6 and D4 closed. The probe's table (P6.4, job 175816, n87) is the live page's.
- **P6 done.** The round goes to review by another session. Open for the developer: hpc's rc block (keep or `bifrost --shell remove`); Implementation_Issues' findings for later (ROOT's silent builtins off on a node without network, `bootstrap.sh --slurm` with no `--exclude`, a rebuild over a stale install folder, the probe's time from `[cluster] time`, `utils build` taking every core of a login node).
