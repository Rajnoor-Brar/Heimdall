# P7 · hpc: two pdf sweeps, sharded with spares

The study work dir on hpc: `~/Github/<study>` (workdirs.toml there, recognised 2026-12-07), the one holding
`configs/zeus/` and `configs/h1/`. It is the developer's: only the two appends below, each after its backup.

**Before**
- The developer said yes to the push (P6), and it is done.
- `ssh hpc 'squeue -u $USER -h'` lists no `heimdall-` job. If one is listed, stop: this phase is `blocked`, and the
  log says which jobs.

**Steps**
1. `cd ~/Github/Heimdall && git pull --ff-only` on hpc; `heimdall u-env where` names the new revision.
2. Back up `configs/zeus/sh_cfgs.toml` and `configs/h1/py_cfgs.toml` as `<file>.bak-<date>`.
3. Append to `configs/zeus/sh_cfgs.toml`:
   ```toml

   # Proton × electron PDFs at 10M a curve, the standard split: 20 shards of 500k merged, 5 spare. The first 20
   # complete are merged, the rest stopped, so a slow or stuck seed holds nothing. Seeds follow from the setup.
   [cfgs.shard_pdf]
   title        = "Sherpa 3: proton × electron PDFs, sharded with spares"
   description  = "Proton and electron (resolved photon) PDFs for HERA photoproduction against ZEUS 2012, 10M events a curve as 20 shards of 500k, 5 spare"
   points       = { pdf = "all", epdf = "all", jet_ptmin = "all" }
   events       = 10_000_000
   shard_events = 500_000
   spares       = 5
   ```
4. Append to `configs/h1/py_cfgs.toml`:
   ```toml

   # The proton's PDF at 10M a point, the standard split: 10 shards of 1M merged, 2 spare; the rest as one_point.
   [cfgs.shard_pdf]
   title        = "Pythia 8 diffraction: proton PDFs, sharded with spares"
   description  = "Pythia 8 at HERA against H1 2015 diffractive dijets: the proton's PDF at 10M events a point as 10 shards of 1M, 2 spare; pT-hat min 3.5 GeV, pT0Ref 3.2 GeV, Pomeron H1 Fit B LO, sampleType 4, lepton PDF on, its QED shower off"
   points       = "pdf"
   fixed        = { ptmin = "pth35", ptref = "pt32", pomset = "fitBlo", sampletype = "st4", leptonpdf = "lpdfon", qedl = "qedLoff" }
   draw         = ["totality", "pdf_curves"]
   events       = 10_000_000
   shard_events = 1_000_000
   spares       = 2
   ```
5. In the work dir, plan each without running anything:
   ```
   heimdall run zeus/sh_errand shard_pdf --plan
   ```
   ```
   heimdall run h1/errand_pythia shard_pdf --plan
   ```
   Each plan must:
   - show the tree's head `20 of 25 shards (5 spare)` (h1: `10 of 12 shards (2 spare)`);
   - give each shard its own seed;
   - give the Slurm mix line;
   - raise no error.

   The commands go through the errands' imports: check that `[file] import` already pulls `sh_cfgs` and `py_cfgs`.

**Never:** submit (`--with slurm`), run, or touch another file in the work dir.

**Verified when:** both plans are clean on hpc and their heads are quoted in the log. Then report to the developer
with the two submit commands, for them to run.

Blocked by: P6, the push, hpc having no Heimdall job running

## Log
- 2026-12-13 (the developer's yes: pull and plan): no `heimdall-` job on hpc. `git pull --ff-only` 320e2640 → b5d8c250 (a stale empty `.git/index.lock` removed first, on the developer's word); `heimdall u-env where` names `b5d8c250aa1d`. Backups `configs/zeus/sh_cfgs.toml.bak-20261213`, `configs/h1/py_cfgs.toml.bak-20261213`; the two tables appended as written; both errands import their cfgs file. Plans:
  - `heimdall run zeus/sh_errand shard_pdf --plan`: 6 points (150 shards); each point `10,000,000 events, 25 shards (append shard), 20 of them merged: the first 20 complete of 25 (5 spare)`, each shard its own seed; `cores: 30 of 40 usable (parallelism 20)`; no error. `--with slurm --plan`: `workers: 30 × 8 CPUs (5 shard(s) at once each)`, 0 × 2, finish 1 CPU, exit 0.
  - `heimdall run h1/errand_pythia shard_pdf --plan`: 4 points (48 shards); each `10,000,000 events, 12 shards (append shard), 10 of them merged: the first 10 complete of 12 (2 spare)`, own seeds; no error. `--with slurm --plan` refused: `heimdall run --with slurm needs each job's time limit` (the h1 errand sets no `[slurm] time`): give `-D 'slurm.time="HH:MM:SS"'` at submission.
  - The zeus Slurm dry runs wrote `records/zeus/sherpa/01_shard_pdf/` (`.dry`, two `cluster/<stamp>/` script folders: I-187, a `--plan` that writes); it held nothing else and was removed, so the work dir holds only the two appends.
  - To submit (the developer's): `heimdall run zeus/sh_errand shard_pdf --with slurm`, and `heimdall run h1/errand_pythia shard_pdf --with slurm -D 'slurm.time="…"'`. **P7 done.**
