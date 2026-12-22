# Round 67 · P2 · `hpc`, then `param`

L4 a, L5 a, L7 a, round 66's Q3 a. Each over `ssh`, each step on your word.

### P2a · `hpc` pulled and installed (M)

- **Acceptance:**
  - `squeue` shows none of your jobs, and `heimdall runs` there nothing live: a pull under a running job changes the code it runs.
  - The checkout's three untracked items moved to `~/Himinbjorg/forge/hpc-untracked-<date>/`, listed. Anything else untracked or changed: stop.
  - `main` pulled, fast-forward only.
  - The base: the dry solve only adds packages and downloads at most 400 MB; `pixi.toml` and `pixi.lock` backed up; installed. ⧗ The package list and what this PC's solve did: P12d.
  - App hashes equal before and after; `heimdall doctor` clean; the Demo's `jets single` through Slurm ends `done`.
- **The way back:** the checkout at `heimdall-2-final`, the two pixi files restored, `pixi install`.
- **Check:** the commands' output, in this log.
- **Blocked by:** P1c. ⧗ `hpc`'s drills passed: P7d2.
- **Log:**

### P2b · `hpc`'s work dirs (S)

- **Acceptance:** P1a to P1c for each work dir of `hpc`'s registry you name, by this PC's script unchanged; its sync tried once each way with this PC afterwards (A3 ends here). The drills' worktree and `venv3` removed.
- **Check:** as P1.
- **Blocked by:** P2a.
- **Log:**

### P2c · `param` (M)

- **Acceptance:**
  - As P2a, inside the image: `squeue` empty, the checkout pulled, the image's venv made on `param`'s disk and found by `~/bin/heimdall`. The image is not rebuilt, so its apps stay. ⧗ How the venv is made and found: P14a.
  - The Demo's `jets single` through Slurm, from the image, ends `done`.
  - Its work dirs as P2b; the drills' worktree removed.
- **The way back:** the checkout at `heimdall-2-final`; the venv is not read by the old tree.
- **Check:** as P2a.
- **Blocked by:** P2b. ⧗ `param`'s drills passed: P7d3.
- **Log:**
