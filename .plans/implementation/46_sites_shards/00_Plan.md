# Round 46 · Sites and shards: designs 19 (P2–P5) and 22 (P0–P6), one round

Stage 3. Written 2026-12-05 against `f339de9`, at the developer's ask ("write a combined implementation plan for 19 and 22"). Sources:
- [design 19](../../design_plans/19_cluster/00_Plan.md), phases P2–P5. Its P1 was built by round 38, and the site's role by round 39.
- [design 22](../../design_plans/22_shards/00_Plan.md), phases P0–P6.

Their gates bind: 19's D1–D21 (D21 replaced by gate 3), gate 2 and gate 3; 22's gate 1, items 1–12. A phase file gives each step's acceptance and check. The design phase it names owns the design, which is not restated.

**Not ordered built.** It starts after [round 45](../45_concurrency/00_Plan.md) is built and reviewed (X1).

## The gate (2026-12-05, every item as recommended but X6)

- **X1 Round 45 first,** built and reviewed separately. This round builds on its K1 (a point re-checked under its lock), `site.usable_cores()` and `core_weight`'s `demand(plan, P)`.
- **X2 The renames in one phase, first** (P1): `shards` → `copies`, `[cluster]` → `[slurm]`, `heimdall cluster` → `run --with slurm`, `HEIMDALL_MACHINE` → `HIMINBJORG`. Each old name is read until 2027-01-01 and said once as retired. Every later phase writes only the new names.
- **X3 `hpc` first:** design 19's P4 (sites from the client) before its P3 (the image, `param`). P3 is the round's last site phase.
- **X4 Merges on Slurm:**
  - the worker that completes a point's last shard takes the point's lock, without blocking, and merges, then runs what runs once;
  - the finish job merges any point left unmerged.

  A local run does the same: the thread that ends a point's last shard merges it. One mechanism.
- **X5 Library links in a transfer.** A pooled point's folders in a Run are relative symlinks into `library/` (`library.link`, `library.py:63-77`). The sync (19 P5) and `retrieve` (19 P4) send the Run with `rsync --copy-unsafe-links`: a link out of the sent tree arrives as a real folder holding the entry's contents. The client never gets a library, as designed.
- **X6 Run through:** no pause at the site milestones. The round stops only at its end, for review. The downloads and the actions on `hpc` and the lab PC are approved by 19's gates 2 and 3, and are done as their steps say.
- **X7 One push:** at P10.2, the round runs `git push origin main` once, then the pull on `hpc`. Nothing else is pushed.
- **X8 Two pauses (the developer, 2026-12-06, over X6), removed by the developer the same day** ("Remove the gates … and go ahead finish up"): the round runs through, as X6 had it. They stood before P8.1 and before P12.

Assumptions standing (correct any):
- `hpc` is updated by rsync of `.git` and `git reset --hard` (as rounds 38 and 39 did) until P10 makes `git pull` the way.
- `hpc`'s `machine.toml` keeps its `[cluster]` (read as `[slurm]` until 2027-01-01). P1 says the old name; it is backed up and rewritten to `[slurm]` at P8.1, the round's first `hpc` step.
- A shard's lock is a `PointLock` on the shard's folder. Workers on nodes share locks (V516: across nodes, not with the login node). Round 45's K7 refuses a `--here` run on the login node beside live jobs.
- Design 22's golden identity change (gate 1 item 1) is approved. `tests/golden/identity_parts.json` changes once, at P3.3, for the combine fixtures only.

## Found while planning (at `f339de9`)

- **Pooled points are links** (X5): `library.link` makes `records/…/points/<name>` and `results/…/points/<name>` relative links (`../../../library/<key16>`). Design 19's P5 "never the library" would have sent broken links.
- **Design 19's P5 was written before the renames:**
  - `[cluster] sync` and `[cluster.sync]` become `[slurm] sync` and `[slurm.sync]`;
  - `heimdall cluster <A>/<E>/<R> --sync` becomes `heimdall run <A>/<E>/<R> --with slurm --sync`;
  - the sync job follows the finish job of P5's chain: pre → workers → finish → sync.
- **`HEIMDALL_MACHINE`:** 116 lines in 52 tracked files (`git grep -c`). That includes `env/heimdall_env.sh`, `gjallarhorn.sh`, `launch.sh`, the tests' `conftest.py` and docs. The rc blocks on the lab PC and `hpc` are not edited: the old name is read.
- **Today's combine and copies:**
  - `post.py:149-209` (`plan_combined`, `run_combined`);
  - `tools.py:137-215` (`_shard`);
  - `rivet/tool.toml`'s `[shard] merge`;
  - tests `test_combine.py`, `test_shards.py`, `tests/integration/test_cluster_emulated.py`.
- **`hpc`'s checkout** is at `466d228` or near it, `origin` is `~/heimdall.bundle`, and GitHub is readable from `hpc` (`git ls-remote`, 2026-12-05).
- **Other sessions' files:** `framework/schema/run.toml`, `run.schema.json`, `docs/reference/*` and `.plans/implementation/00_Index.md` held another session's uncommitted hunks at writing. A step stages only its own hunks (`git apply --cached` of its own diff).
- **Decision numbers:** after round 45's; read from `docs/` at P1's first live doc.

## The execution map

| Phase | Design | What | Verified when | Blocked by | Size |
|---|---|---|---|---|---|
| [P0](P0_audit.md) | 22 P0 | the shards audit, read only | `.plans/audits/shards/00_Index.md`; its grep sweep finds nothing unlisted | round 45 | S |
| [P1](P1_renames.md) | 22 P1, 19 P2 (D10, D11), 19 P3.2 | the four renames, the old names read and said | `python -m pytest -q tests/runner` (fast part); the golden identity file unchanged | P0 | M |
| [P2](P2_mergers.md) | 22 P2 | the `merger` category, `[shard]` in tool folders | `python -m pytest -q tests/runner/test_mergers.py tests/runner/test_house.py` | P1 | S |
| [P3](P3_planning.md) | 22 P3 | a point planned as shards and merges; the point's identity | `python -m pytest -q tests/runner/test_shards_plan.py tests/runner/test_combine.py tests/runner/test_identity_golden.py` | P2 | L |
| [P4](P4_running.md) | 22 P4, X4 | shards run, merged by whoever ends the last; resume; records | `python -m pytest -q tests/runner/test_shards_run.py tests/runner/test_combine.py tests/runner/test_library.py` | P3 | M |
| [P5](P5_workers.md) | 19 P2 | `run --with slurm`: workers in a mix, `spread`, the chain, D18's ending | `python -m pytest -q tests/runner/test_slurm_workers.py tests/runner/test_cluster.py`; `tests/integration/test_cluster_emulated.py` | P4 | L |
| [P6](P6_views.md) | 22 P5, 19 P2 views | merged points in plots and stats; `<point>/<shard>`; a submission in `runs`, `status`, `-w`, `log`, `-s`; old Runs | `python -m pytest -q tests/runner/test_shards_views.py tests/runner/test_runs.py tests/runner/test_live.py`; `tests/integration/test_plot_stage.py` | P5 | M |
| [P7](P7_delphes.md) | 22 P6 | `hadd`; Delphes's `[shard]` and `[copies]` | `python -m pytest -q tests/runner/test_mergers.py -k hadd` | P4 | S |
| [P8](P8_hpc_workers.md) | 19 P2 milestone | on `hpc`: the Demo as 4×8 + 16×2 workers, one configuration sharded | the milestone's checks, in Progress | P5, P6 | M (hours of queue) |
| [P9](P9_sync.md) | 19 P5 | `[clients]`, `[slurm] sync`, the sync job, the locked key; on `hpc` and the lab PC | `python -m pytest -q tests/runner/test_sync.py`; the Demo in the lab PC's inbox by itself | P8 | M |
| [P10](P10_update.md) | 19 P5 (gate 3 item 6) | `git pull --ff-only` as a site's update; the one push (X7) | `hpc` pulled to the pushed head | P9 | S |
| [P11](P11_sites.md) | 19 P4 | `[sites]`, ssh profiles and master, the twin, `run --on`, remote views, `retrieve` (from the inbox too), `unify` | `python -m pytest -q tests/runner/test_sites.py`; 07's closed-when from the lab PC | P10 | L |
| [P12](P12_image_param.md) | 19 P3 | the lab PC's stack on `hpc` (P12.0); the 2.17 floor tried; state and program roots apart; binds; shim; planning inside; the image built; `param` | `python -m pytest -q tests/runner/test_image.py tests/runner/test_roots.py`; the Demo on `param` | P11 | XL (downloads, an image build) |
| [P13](P13_close.md) | — | live docs, generated references, the fast suite, then the slow suite | `tests/runner/test_docs.py`; both suites | P0–P12 | S |

A test file named in a check that does not exist yet is new, made by the first step that names it.

**Milestones** (checkpoints, not pauses, X6; X8's pauses removed). Their state is written in Progress:
- P8: workers and shards on `hpc`;
- P9: synced by itself;
- P10: `hpc` updated by `git pull`;
- P11: from the lab PC;
- P12: `param`.

## How a step is done

1. Read the code at the lines given, and the design phase's section the step names.
2. Write the test that fails on today's code, and see it fail.
3. Build.
4. Run the step's check under `taskset -c 0-5 nice -n 10`, with the stack loaded (`source gjallarhorn.sh`), pytest directly, one session at a time.

The live docs:
- `docs/live/shards.md` (new; `affects: scale, chains, identity, errand-file`) for design 22;
- `docs/live/cluster-hpc.md` (existing) and `docs/live/sites.md` (new; `affects: cluster, scale`) for design 19.

Each is written in the step's commit. One concern a commit, staged by path; never `git add -A` or `commit -a`; nothing pushed but X7's one push.

**On a site:**
- never `--mem` on `hpc`;
- keep `sbatch = ["--exclude=n76"]`;
- never touch `hpc:~/cpu_test`, `Documents`, `scd`, `wd` (but `Documents/Sherpa`, the developer's one-off of 2026-12-06, outside the round);
- submit nothing beyond the step's own jobs;
- `scancel` whatever a step leaves pending before it ends;
- back up any live file before changing it (`machine.toml`, `~/.ssh/config`, `authorized_keys`).

Work dirs used on sites: `~/heimdall-demo`, `~/heimdall-probe-work`, and new ones under `~/heimdall-*`, never a real study's.

**Stop rule:**
- A check that fails outside the step's scope goes to `Implementation_Issues.md` with its output. The step is `blocked`, and the work goes on with the next step that does not need it.
- **A site fact against a step** (a lock, a network path, a limit) is written in Progress and Issues. That step stops, and the round goes on with the phases that do not need it.
- P12's 2.17 solve failing is not a stop: it chooses the image route (19 P3 step 1).
- If the golden identity file would change anywhere but P3.3's combine fixtures, the step stops and the cause goes to Issues.

## Decision log

- 2026-12-05: X1–X7, the developer's.
- 2026-12-05: the lab PC's whole stack on both sites, `hpc`'s scheduled with `param`'s at P12 (P12.0), not before (the developer: "Install all the current stack", "schedule hpc with param as well").
- 2026-12-05, made in writing, open to correction:
  - the sync job and a worker's merge both run `heimdall run <A>/<E>/<R> --as-configured …` forms, so a job is still an ordinary `heimdall run` (design 19's Always);
  - `<point>/<shard>` (22 P5) addresses a shard on the client as on the site: `hpc:A/E/R` for a fetched Run, then `<point>/<shard>`;
  - P7 (Delphes) goes before the `hpc` milestone, because it is code only and needs nothing of a site.

## Always / Never

As designs 19's and 22's. And:
- **Always** a shard is exactly a point of today: its identity, seed, records and library entry.
- **Always** a submission's record (`jobs.toml`) is read for what it did, never a new plan.
- **Never** rebuild `App_Pythia`, `App_yd2rt`, a module program or a Rivet plugin, on any machine. P12's image is a new stack, approved by gate 2.
- **Never** edit an rc block, `recipes.toml`, `toolkits/` or `tools/` of Himinbjorg, on any machine.
- **Never** name a real study in the repo.

## The ledger

| Source item | Home |
|---|---|
| 22 P0 | P0 |
| 22 P1 (copies; gate 1 item 3) | P1.1 |
| 22 P2 (mergers; items 5) | P2 |
| 22 P3 (planning; items 1, 2, 9, 10, 11) | P3 |
| 22 P4 (running; item 6), X4 | P4 |
| 22 P5 (views, migration; items 4, 12) | P6.1–P6.3 |
| 22 P6 (Delphes; item 7) | P7 |
| 22 item 8 (the generic dealer) | Postponed |
| 19 P2: D10, D11 | P1.2 |
| 19 P2: workers, mix, spread, chain, D4, D13, D18, D19; audit A10, A2's allocation | P5 |
| 19 P2: views; audit A4, C4, S3, S4, A5 | P6.4, P6.5 |
| 19 P2 milestone | P8 |
| 19 P2 "not yet specified": `O_EXCL` locks if `flock` fails across nodes | not needed (V516: nodes share locks); kept as a stop if P8 shows otherwise |
| 19 P3.2 (D6 rename) | P1.3 |
| 19 P3 steps 1, 3–10; audit F1, F3, C2, I-85, I-86 | P12 |
| 19 P4: D1–D3, D7, D17, D20; gate 2 items 1–3; audit 07 | P11 |
| 19 P5: gate 3 items 1–5, 7 | P9 |
| 19 P5: gate 3 item 6 | P10 |
| 19 "later, on evidence" (A6, A8, I-144, I-145, sizes by queue, `--test-only`, quotas, Docker, HTCondor/PBS) | Postponed |

## Progress

- 2026-12-05: written; gate X1–X7 answered. Not ordered built. Waits on round 45.
- 2026-12-06: ordered built with round 45 ("Implement … 45, 46 rounds"; X1 not met, Notes). P0–P7 built and committed: P0 `00c6f49`; P1 `13d5b79`, `5f269b9`, `147c4cf`; P2 `cfb9091`; P3 `27dc3da`, `98d7866`; P4 `0384915`; P5 `992d7b1`; P6 `8797ef2`; P7 `3f0ef3c` (each phase's log in its file; decisions off the plan in Implementation_Notes).
- 2026-12-06: **⏸ X8, stopped before P8.1.** Heimdall on `hpc` is untouched (`751b3ec`): the developer's 60 Sherpa jobs in `~/Documents/Sherpa` source `hpc:~/Github/Heimdall` (`gjallarhorn.sh`, `prepare.py`), and 40 run, 2 wait (the None points, to be resubmitted with the cards' fix). P8.1 (rsync of `.git`, `machine.toml`'s `[cluster]` → `[slurm]` with its backup) waits for the developer's word, and should wait for those jobs to end. Nothing of P8–P13 is begun; nothing is pushed (X7 is P10.2).

- 2026-12-06: P12.1's downloads, named before they run (gate 2 item 4b): on `param`, the solve fetches conda-forge's repodata for linux-64 and noarch (about 100 MB, from conda.anaconda.org, into a scratch cache under `~/heimdall-p12/`); pixi 0.85.0 (static, 25 MB) is copied from the lab PC's `forge/downloads/`, not fetched. Nothing is installed.
- 2026-12-06 22:30: **state reached** (X8's pauses removed; the round runs on). Built and committed: P9.1–P9.2 `62885a8`, P9.3 `e11c9cc` (the key, write-only from 10.8.1.19), P10.1 `49c161d`, P11.1–P11.4 `fa1fcdc` with fixes `e78d554`, `b5093ab`, the build reading `[clients]`/`[sites]` `c372f4f`, P12.1 `8cc8d26`. **X7's push ran once:** `git push origin main`, `fc70439..fa1fcdc` (by gh's credential helper; plain https had no credentials). `hpc` set to it: `git pull --ff-only` to `fa1fcdc`, `heimdall utils check Demo/jets` ok (P10.2).
  - On `hpc`'s queue, all PENDING (34 nodes of `day` stuck completing; a 2-CPU job waits on Resources beside nodes with idle CPUs): P8.2's `p8_seeds` 178775_[1-2] → 178776 and `p8_split` 178777 → 178778 (submitted 21:32; held 22:16–22:30 to let the small ones pass, then released); P9.4's `p9_sync` 178796 → 178797 → sync 178798 (`[slurm] sync = ["lab"]` in the demo's heimdall.toml, `site = "hpc"` in machine.toml, both backed up `.bak-20261206-sync`/`-site`); P11.5's `single` from the lab PC by `run --on hpc` 178800 → 178801 (twin `hpc:~/heimdall-sites-demo`, the lab PC's `[sites.hpc]` with `machine.toml.bak-20261206-sites`, work dir `~/Himinbjorg/forge/scratch/sites-demo/`). Each milestone's checks wait for these.
  - P11.5's Tailscale try: `hpc` is not on the tailnet (`tailscale status` lists no hpc), and `hpc-2` (10.8.15.40) has no known host key here: written, not tried.
  - Blocked: P12.0 (hpc's stack build) by `c372f4f`, which `hpc` lacks and only a second push gives (the developer's). P12.2–P12.6, P13 and Brookhaven on `hpc`/`param` are not begun: P12.1 says `param` solves natively, so its stack (native or the image, a few GB to download) is the developer's choice to confirm.
- 2026-12-06: the developer chose the image for `param` ("We already have native on hpc, lets try image on param and see how that turns out"). P12.2 `5538676`, P12.3–P12.4 `e0571eb` (V583), P12.5 `d6a9bc8` (V584), the build's cache bind `5795c31`; each with its tests failing on the code before it.
- 2026-12-06: **P12.6's downloads, named before they run** (gate 2 item 4c). The image is `@lab-conda` with hepmc2, qd, blackhat, openloops, collier, recola, openmpi and madanalysis5: every package of the lab PC's stack. ROOT, Geant4, Rivet, YODA, Pythia, Herwig, Sherpa, Delphes, LHAPDF, FastJet and ONNX Runtime come ready-made from conda-forge; the rest is built. It is built on the lab PC from a clean worktree of HEAD, with the lab PC's `forge/downloads/` bound in (`5795c31`), so what is cached is not fetched. What is fetched:
  - Ubuntu 24.04's image from Docker Hub (about 30 MB), and its apt packages python3, ca-certificates, bzip2, xz-utils and curl from Ubuntu's archive (about 40 MB);
  - 318 conda-forge packages the cache lacks, 2.59 GB, from conda.anaconda.org (of 449 in the lock, 2.89 GB; Geant4's data is 1.6 GB of it, `geant4-data-ndl` 1.1 GB alone), written into the lab PC's `forge/downloads/conda/`;
  - madanalysis5 1.11.3 (GitHub) and whizard 3.2.0 (hepforge): tens of MB each, the servers give no size;
  - OpenLoops' `ppllj` process library from OpenLoops' server (about 15 MB);
  - the 21 PDF sets of `pdf_sets` from LHAPDF's server (1.0 GB unpacked on the lab PC).
  - In all about 3.5–4 GB. The lab PC has 34 GB free; the build's sandbox goes in `forge/image-tmp/` (`/tmp` is a 7.5 GB tmpfs), the image to `~/Himinbjorg/images/lab.sif`.
- 2026-12-06 23:40: P11.5's milestone holds (P11's log). P9.4's Run reached the lab PC's inbox by its sync job; its finish job failed on `hpc`'s missing scipy (P12.0 gives it). P8.2 found the sharded snapshot's missing card, fixed in `3a689de`; it waits on `hpc` for a second push. The image's build runs on the lab PC (`forge/logs/image-lab.log`).
- 2026-12-07: **[slurm] partitions** (V586, `df5f579`), the developer's ask: a site's machine.toml names its partitions and their limits, and a job with no `partition` goes to the shortest that holds its time; a `partition` given anywhere wins. hpc's machine.toml: `partitions = { day, week, infinite }` (its fixed `partition = "day"` dropped), `sizes = [8, 2]`, `cores = 240`, `max_jobs = 50` (backup `machine.toml.bak-20261207`); the Demo's own `partition = "day"` dropped there too. Checked on hpc: a 2-day plan puts the finish job on `week`, the sync job on `day`. param keeps `partition = "standard"` (10 days), as its image (`1a4ff54`) predates the key.
- 2026-12-07: **Brookhaven on the sites.** The lab PC's machine.toml gains `[sites.param]` (`route = "image"`, `heimdall = "~/bin/heimdall"`; backup `machine.toml.bak-20261207`); Brookhaven's heimdall.toml `[sites.hpc]` and `[sites.param]` `work = "~/Github/Brookhaven"` (Brookhaven `4487576`, not pushed). Cloned on param (`da2521e`, as hpc's clone). `heimdall utils sites`: hpc 0.4 s, param 1.0 s (`hpc-2`: host key verification failed, its known_hosts entry missing). `site init hpc`, `site init param`: configs, modules and heimdall.toml sent. `site do <site> -- utils build`: 1 module program and 2 Rivet plugins on each, hpc's in `build/`, param's in `build-images/1a4ff54d8e4c/`. param has no `[clients.lab]`: a Run there is not pushed to the lab PC until the developer's key is set up for it.
- 2026-12-07: **P13.1** the docs check: `docs/MAP.md` was stale (sites.md's size), regenerated `874c7cf`; `tests/runner/test_docs.py` 787 passed.
- 2026-12-07: **P13.2, the fast suite at `874c7cf`**: 14 failed, 4724 passed, 6 skipped, 170 deselected, 16:57 (log `<Himinbjorg>/forge/logs/suite-fast-r46.log`). Six were this round's, fixed: `test_flags` ×2 and `test_one_cli` ×2 (P11's `site`, `sites`, `retrieve`, `unify` and run's `--on`, `--via`, `--overwrite-twin`, `--sync` never put in the CLI's lists; `--via` now the profile, so a file's old `via` lost its `[run] with` hint; `cmd_run`'s getattrs over the cap) `06d8416`; `test_encoding` (`cluster_probe`'s `ssh -G`) `b0f6c78`; `test_groups` (image-route.md's bare `heimdall explain`) `38430ed`; 948 passed after. Eight are carried from outside the round, named, not fixed: `test_palettes` ×4, `test_mpl_drawing`'s twelve colours and `test_plot`'s line styles when the palette wraps (the palettes as committed 2026-12-03 to 12-06, `f815a66` the developer's); `test_plot_stage`'s runs drawn together ×2 (`statistics/by_events/` not written: the stats views of round 44, `044c8b8`–`e221a53`, another session's).
- 2026-12-07: **P13.2, the slow suite at `000b293`**: 170 passed, 4744 deselected, 22:25 (log `suite-slow-r46.log`). **The fast suite again at `000b293`**: 8 failed, 4730 passed, 6 skipped, 24:52 (log `suite-fast-r46b.log`): the seven carried from outside the round as named above (`test_plot_stage`'s by-their-marks passed this time), and `test_sizes`' one job a file, `cli_parse.py` at 803 lines from `06d8416`, this round's: two entries put on one line each `5585324` (800 lines); `test_sizes`, `test_flags`, `test_one_cli` 42 passed after. Not a third whole fast run for that two-line change.
- 2026-12-07: P8.2 and P9.4 wait for hpc's build job 179214 (the base is re-solved under it): then P8.2's sharded Runs again at `df5f579`+ (with `3a689de`), and P9.4's finish job with the base's scipy.
- 2026-12-13: **P8.2 and P9.4 done on `hpc`**, the developer's yes of 2026-12-13. `hpc` pulled to `b5d8c250` first (a stale, empty `.git/index.lock` of 2026-12-12 19:30 removed, by the developer's word; no git running). Its stack is whole since build 179259 (scipy 1.18.1 imports). In `~/heimdall-demo`, `--with slurm --plan`: p8_seeds 4 points, 8 shards, 5 × 8-CPU workers; p8_split 1 point, 4 shards, 4 workers; each point 6 CPUs (pythia ⌈1⌉ + rivet ⌈10 × 0.5⌉). Submitted 13:16: p8_split workers 184939_[1-4], finish 184940, sync 184941; p8_seeds workers 184942_[1-5], finish 184950, sync 184951. **184939_3 scancelled on n173 at 0:51 while it held shard3**; another worker took the shard within the same submission, so step 4's second `run --with slurm` had nothing left to run. Everything else COMPLETED (n42, n172, n175, n184, n187; finish and sync on n95), 13:16–13:24; `squeue -u $USER` empty. `heimdall runs`: `24_p8_seeds` done 4/4, `25_p8_split` done 1/1. In the lab PC's inbox by the sync jobs (`~/Himinbjorg/inbox/hpc/heimdall-demo/records/Demo/jets/24_p8_seeds`, `25_p8_split`): `25_p8_split`'s merge.json merges shard1–4, 199,981 events summed; shard3's `attempts.jsonl` 2 lines, the others' 1; each of p8_seeds' four points merges s1, s2, 199,974–199,977 events. The finish jobs, which failed on missing scipy in P9.4, now pass. **P8 and P9 done; nothing of the round is left but its review.**
